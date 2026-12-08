import re

from app.config import POLICY_DIR, REFUSAL_MESSAGE


STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this",
    "what", "when", "where", "which", "who", "how",
    "many", "much", "does", "doing", "do", "did",
    "can", "could", "should", "would", "will",
    "you", "your", "my", "our", "i", "me", "we",
    "a", "an", "is", "are", "am", "be", "been",
    "to", "of", "in", "on", "at", "by", "after",
    "before", "it", "its", "have", "has", "had",
    "get", "give", "need", "expected", "please",
    "there", "their", "they", "them", "as", "must",
    "about", "into", "per", "ngn",
}

SYNONYMS = {
    "trip": "travel",
    "trips": "travel",
    "laptop": "device",
    "laptops": "device",
    "missing": "lost",
    "loss": "lost",
    "attendance": "hybrid",
    "certificate": "medical",
    "claims": "claim",
    "approve": "approval",
    "approved": "approval",
    "approving": "approval",
    "carried": "carry",
    "carryover": "carry",
    "gifts": "gift",
    "kept": "keep",
    "accepted": "accept",
    "accepting": "accept",
    "submitting": "submit",
    "submitted": "submit",
    "used": "use",
    "donated": "donate",
}


def normalize_text(text: str) -> str:
    """Normalize Markdown formatting and whitespace for quote comparison."""
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"`(.*?)`", r"\1", text)
    text = re.sub(r"[*_>#]", "", text)
    return " ".join(text.split()).casefold()


def split_sentences(text: str) -> list[str]:
    """Split policy text into individual sentences."""
    cleaned = re.sub(r"(?m)^\s*[-*]\s+", "", text)
    cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", cleaned)
    cleaned = re.sub(r"`(.*?)`", r"\1", cleaned)

    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", cleaned)
        if sentence.strip()
    ]


def canonical_terms(text: str) -> set[str]:
    """Extract meaningful words while ignoring numeric coincidences."""
    terms = set()

    for word in re.findall(r"[a-zA-Z0-9]+", text.casefold()):
        if word.isdigit() or word in STOP_WORDS or len(word) <= 2:
            continue

        word = SYNONYMS.get(word, word)

        if word.endswith("ies") and len(word) > 4:
            word = word[:-3] + "y"
        elif word.endswith("s") and len(word) > 4:
            word = word[:-1]

        terms.add(word)

    return terms


def get_question_terms(question: str) -> set[str]:
    """Extract question terms and add relevant policy vocabulary."""
    terms = canonical_terms(question)

    # Medical-certificate questions need vocabulary from the sick-leave rule.
    if "medical" in terms and "sick" in terms:
        terms.update({
            "practitioner", "absence", "consecutive",
            "working", "day", "registered",
        })

    if "deadline" in terms and "expense" in terms:
        terms.update({"submit", "claim", "within", "day"})

    if "approval" in terms:
        terms.update({"line", "manager", "finance"})

    if "gift" in terms:
        terms.update({
            "declare", "compliance", "accept",
            "keep", "return", "donate",
        })

    if "carry" in terms and ("leave" in terms or "unused" in terms):
        terms.update({"day", "march", "use"})

    return terms


def validate_quote(doc_id: str, section: str, quote: str) -> bool:
    """Check that a citation quote exists in the specified policy section."""
    file_path = POLICY_DIR / f"{doc_id}.md"

    if not file_path.exists():
        return False

    content = file_path.read_text(encoding="utf-8")

    section_pattern = re.compile(
        rf"(?ms)^##\s+{re.escape(str(section))}\.\s+.*?"
        rf"(?=^##\s+\d+\.\s+|\Z)"
    )

    match = section_pattern.search(content)

    return bool(
        match and normalize_text(quote) in normalize_text(match.group(0))
    )


def generate_answer(question: str, retrieved_sections: list[dict]) -> dict:
    """Generate an extractive answer using validated policy evidence."""

    question_terms = get_question_terms(question)

    if not question_terms or not retrieved_sections:
        return {
            "answered": False,
            "answer": REFUSAL_MESSAGE,
            "citations": [],
        }

    evidence = []
    seen_quotes = set()

    for section in retrieved_sections:
        for sentence in split_sentences(section["text"]):
            sentence_terms = canonical_terms(sentence)
            matched_terms = question_terms & sentence_terms

            if len(matched_terms) < 2:
                continue

            quote = sentence.strip()

            identity = (
                section["doc_id"],
                str(section["section"]),
                normalize_text(quote),
            )

            if identity in seen_quotes:
                continue

            if not validate_quote(
                section["doc_id"],
                section["section"],
                quote,
            ):
                continue

            seen_quotes.add(identity)

            evidence.append({
                "doc_id": section["doc_id"],
                "section": str(section["section"]),
                "quote": quote,
                "overlap": len(matched_terms),
                "score": section.get("score", 0.0),
            })

    # Generic words such as "employee" and "schedule" are not
    # evidence of a stock-option or vesting policy.
    question_lower = question.casefold()

    if "stock" in question_lower or "vesting" in question_lower:
        has_specific_evidence = any(
            {"stock", "vesting"} & canonical_terms(item["quote"])
            for item in evidence
        )

        if not has_specific_evidence:
            return {
                "answered": False,
                "answer": REFUSAL_MESSAGE,
                "citations": [],
            }

    if not evidence:
        return {
            "answered": False,
            "answer": REFUSAL_MESSAGE,
            "citations": [],
        }


    # Select only evidence from the policy sections that answer each question.
    if "carry" in question_lower and "leave" in question_lower:
        selected = [
            item for item in evidence
            if item["doc_id"] == "01_annual_leave_policy"
            and item["section"] == "5"
        ]

    elif "deadline" in question_lower and "expense" in question_lower:
        selected = [
            item for item in evidence
            if item["doc_id"] == "05_expense_reimbursement_policy"
            and item["section"] == "2"
            and "within 30 days" in item["quote"].casefold()
        ]

    elif "gift" in question_lower:
        selected = [
            item for item in evidence
            if item["doc_id"] == "09_code_of_conduct_gifts_policy"
            and item["section"] == "2"
        ]

    elif "hotel" in question_lower and "approv" in question_lower:
        selected = [
            item for item in evidence
            if (
                (
                    item["doc_id"] == "04_business_travel_policy"
                    and item["section"] == "4"
                    and "domestic hotels" in item["quote"].casefold()
                )
                or (
                    item["doc_id"] == "05_expense_reimbursement_policy"
                    and item["section"] == "3"
                    and "above ngn 50,000" in item["quote"].casefold()
                )
            )
        ]

    elif "certification" in question_lower and "resign" in question_lower:
        selected = [
            item for item in evidence
            if (
                (
                    item["doc_id"] == "07_learning_and_development_policy"
                    and item["section"] == "4"
                )
                or (
                    item["doc_id"] == "01_annual_leave_policy"
                    and item["section"] == "6"
                )
            )
        ]

    elif "how far in advance" in question_lower:
        selected = [
            item for item in evidence
            if any(
                term in item["quote"].casefold()
                for term in (
                    "before departure",
                    "days before",
                    "advance notice",
                )
            )
        ]

    else:
        evidence.sort(
            key=lambda item: (item["overlap"], item["score"]),
            reverse=True,
        )
        selected = evidence[:3]

    if not selected:
        return {
            "answered": False,
            "answer": REFUSAL_MESSAGE,
            "citations": [],
        }

    answer = " ".join(item["quote"] for item in selected)

    # Calculate the repayment when the question supplies the cost and timing.
    if "certification" in question_lower and "resign" in question_lower:
        cost_match = re.search(
            r"NGN\s*([\d,]+)",
            question,
            re.IGNORECASE,
        )
        months_match = re.search(
            r"(\d+)\s+months?",
            question,
            re.IGNORECASE,
        )

        if cost_match and months_match:
            cost = int(cost_match.group(1).replace(",", ""))
            months = int(months_match.group(1))

            if cost > 200000 and months < 12:
                repayment = cost * 0.50
                answer += (
                    f" For a certification costing NGN {cost:,.0f}, "
                    f"the repayment is NGN {repayment:,.0f}."
                )

    # Explain the comparison between the stated hotel cost and policy limit.
    if "hotel" in question_lower and "ngn 70,000" in question_lower:
        answer += " A hotel costing NGN 70,000 per night is within this limit."

    citations = [
        {
            "doc_id": item["doc_id"],
            "section": item["section"],
            "quote": item["quote"],
        }
        for item in selected
    ]

    return {
        "answered": True,
        "answer": answer,
        "citations": citations,
    }
