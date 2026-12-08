from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import FeatureUnion

from app.ingestion import load_policy_sections


QUERY_EXPANSIONS = {
    "international trip": "international travel departure booking",
    "overseas trip": "international travel departure booking",
    "lost laptop": "lost stolen device loss report IT Support incident",
    "lost my work laptop": "lost stolen device loss report IT Support incident",
    "lost my laptop": "lost stolen device loss report IT Support incident",
    "stolen laptop": "lost stolen device loss report IT Support incident",
    "missing laptop": "lost stolen device loss report IT Support incident",
    "work laptop": "company laptop device equipment",
    "expense claim deadline": "submitting claims within days expense",
    "office attendance": "hybrid working model anchor days office",
}


def expand_query(question: str) -> str:
    """Add relevant policy vocabulary to common employee expressions."""
    expanded_terms = []

    normalized_question = question.lower()

    for phrase, expansion in QUERY_EXPANSIONS.items():
        if phrase in normalized_question:
            expanded_terms.append(expansion)

    return " ".join([question, *expanded_terms])


class PolicyRetriever:
    """Search company policy sections using combined TF-IDF features."""

    def __init__(self, sections: list[dict]):
        if not sections:
            raise ValueError("Cannot build a retriever without policy sections.")

        self.sections = sections

        # Include document and section metadata in searchable content.
        searchable_texts = [
            (
                f"{section['doc_id'].replace('_', ' ')} "
                f"{section['title']} "
                f"{section['text']}"
            )
            for section in sections
        ]

        self.vectorizer = FeatureUnion(
            [
                (
                    "word",
                    TfidfVectorizer(
                        lowercase=True,
                        stop_words="english",
                        ngram_range=(1, 2),
                        sublinear_tf=True,
                    ),
                ),
                (
                    "character",
                    TfidfVectorizer(
                        analyzer="char_wb",
                        lowercase=True,
                        ngram_range=(3, 5),
                        min_df=1,
                        sublinear_tf=True,
                    ),
                ),
            ],
            transformer_weights={
                "word": 1.0,
                "character": 0.5,
            },
        )

        self.document_vectors = self.vectorizer.fit_transform(
            searchable_texts
        )

    def retrieve(
        self,
        question: str,
        top_k: int = 3,
        min_score: float = 0.01,
    ) -> list[dict]:
        """Return relevant policy sections, excluding weak zero-score matches."""

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        if not 0 <= min_score <= 1:
            raise ValueError("min_score must be between 0 and 1.")

        expanded_question = expand_query(question)

        question_vector = self.vectorizer.transform(
            [expanded_question]
        )

        scores = cosine_similarity(
            question_vector,
            self.document_vectors,
        ).flatten()

        ranked_indices = scores.argsort()[::-1]

        results = []

        for index in ranked_indices:
            score = float(scores[index])

            if score < min_score:
                continue

            results.append({
                **self.sections[index],
                "score": round(score, 4),
            })

            if len(results) >= top_k:
                break

        return results


def build_retriever(
    policy_dir: str = "documents/policies",
) -> PolicyRetriever:
    """Load policy documents and build a searchable retriever."""

    sections = load_policy_sections(policy_dir)

    return PolicyRetriever(sections)
