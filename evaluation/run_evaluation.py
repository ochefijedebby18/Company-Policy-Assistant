import csv
import sys
from pathlib import Path

# Add the project root so Python can import the app package.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.config import POLICY_DIR, MIN_RETRIEVAL_SCORE, TOP_K
from app.retrieval import build_retriever
from app.generator import generate_answer


QUESTIONS = [
    {
        "id": 1,
        "question": "How many days of annual leave do I get after my probation ends?",
        "answered": True,
        "required": ["20 working days"],
        "citations": ["01_annual_leave_policy#3"],
    },
    {
        "id": 2,
        "question": "How many unused leave days can I carry over into next year, and when do I have to use them?",
        "answered": True,
        "required": ["5 unused days", "31 march"],
        "citations": ["01_annual_leave_policy#5"],
    },
    {
        "id": 3,
        "question": "When do I need a medical certificate for sick leave?",
        "answered": True,
        "required": ["more than 2 consecutive working days"],
        "citations": ["02_sick_leave_policy#3"],
    },
    {
        "id": 4,
        "question": "Which days am I expected to be in the office?",
        "answered": True,
        "required": ["2 days per week", "tuesday and thursday"],
        "citations": ["03_remote_and_hybrid_work_policy#1"],
    },
    {
        "id": 5,
        "question": "How far in advance do I need to request an international trip?",
        "answered": True,
        "required": ["21 days before departure"],
        "citations": ["04_business_travel_policy#2"],
    },
    {
        "id": 6,
        "question": "What is the deadline for submitting an expense claim?",
        "answered": True,
        "required": ["30 days"],
        "citations": ["05_expense_reimbursement_policy#2"],
    },
    {
        "id": 7,
        "question": "I lost my work laptop. What should I do?",
        "answered": True,
        "required": ["within 24 hours"],
        "citations": ["06_it_equipment_and_security_policy#2"],
    },
    {
        "id": 8,
        "question": "What is my yearly budget for training and courses?",
        "answered": True,
        "required": ["ngn 400,000"],
        "citations": ["07_learning_and_development_policy#1"],
    },
    {
        "id": 9,
        "question": "How much paternity leave do I get?",
        "answered": True,
        "required": ["10 working days"],
        "citations": ["08_parental_leave_policy#2"],
    },
    {
        "id": 10,
        "question": "A supplier sent me a gift worth NGN 25,000. Can I keep it?",
        "answered": True,
        "required": ["ngn 15,000", "5 working days"],
        "citations": ["09_code_of_conduct_gifts_policy#2"],
    },
    {
        "id": 11,
        "question": "I stayed in a hotel costing NGN 70,000 per night on a domestic work trip. Is that within the limit, and who needs to approve my claim?",
        "answered": True,
        "required": ["ngn 80,000", "line manager", "finance"],
        "citations": [
            "04_business_travel_policy#4",
            "05_expense_reimbursement_policy#3",
        ],
    },
    {
        "id": 12,
        "question": "The company paid NGN 300,000 for my certification. If I resign 8 months after finishing it, what do I owe, and what happens to my unused annual leave?",
        "answered": True,
        "required": ["50%", "12 months", "basic daily rate"],
        "citations": [
            "07_learning_and_development_policy#4",
            "01_annual_leave_policy#6",
        ],
    },
    {
        "id": 13,
        "question": "What percentage of my salary does the company contribute to my pension?",
        "answered": False,
        "required": [],
        "citations": [],
    },
    {
        "id": 14,
        "question": "Can I bring my dog to the office?",
        "answered": False,
        "required": [],
        "citations": [],
    },
    {
        "id": 15,
        "question": "What is the vesting schedule for employee stock options?",
        "answered": False,
        "required": [],
        "citations": [],
    },
]


def evaluate_result(expected, result):
    actual_answered = result["answered"]

    if expected["answered"] and not actual_answered:
        return "wrong_refusal", "The assistant refused a question covered by the policies."

    if not expected["answered"] and actual_answered:
        return "missed_refusal", "The assistant answered a question not covered by the policies."

    if not expected["answered"] and not actual_answered:
        return "correct_refusal", ""

    answer = result["answer"].casefold()
    missing_phrases = [
        phrase for phrase in expected["required"]
        if phrase not in answer
    ]

    actual_citations = {
        f'{item["doc_id"]}#{item["section"]}'
        for item in result["citations"]
    }
    missing_citations = [
        citation for citation in expected["citations"]
        if citation not in actual_citations
    ]

    if not missing_phrases and not missing_citations:
        return "correct", ""

    notes = []
    if missing_phrases:
        notes.append("Missing answer details: " + ", ".join(missing_phrases))
    if missing_citations:
        notes.append("Missing citations: " + ", ".join(missing_citations))

    if actual_citations.intersection(expected["citations"]):
        return "partially_correct", "; ".join(notes)

    return "incorrect", "; ".join(notes)


def main():
    retriever = build_retriever(str(POLICY_DIR))
    output_path = Path("results.csv")

    rows = []

    for item in QUESTIONS:
        sections = retriever.retrieve(
            item["question"],
            top_k=TOP_K,
            min_score=MIN_RETRIEVAL_SCORE,
        )

        result = generate_answer(item["question"], sections)
        outcome, notes = evaluate_result(item, result)

        citations = ";".join(
            f'{citation["doc_id"]}#{citation["section"]}'
            for citation in result["citations"]
        )

        rows.append({
            "id": item["id"],
            "question": item["question"],
            "answered": result["answered"],
            "answer": result["answer"],
            "citations": citations,
            "outcome": outcome,
            "notes": notes,
        })

        print(f'\nQ{item["id"]}: {item["question"]}')
        print("Answered:", result["answered"])
        print("Outcome:", outcome)
        print("Answer:", result["answer"])
        print("Citations:", citations or "None")
        if notes:
            print("Notes:", notes)

    columns = [
        "id",
        "question",
        "answered",
        "answer",
        "citations",
        "outcome",
        "notes",
    ]

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    counts = {}
    for row in rows:
        counts[row["outcome"]] = counts.get(row["outcome"], 0) + 1

    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)
    print("Total questions:", len(rows))
    print("Correct answers:", counts.get("correct", 0))
    print("Correct refusals:", counts.get("correct_refusal", 0))
    print("Partially correct:", counts.get("partially_correct", 0))
    print("Incorrect:", counts.get("incorrect", 0))
    print("Wrong refusals:", counts.get("wrong_refusal", 0))
    print("Missed refusals:", counts.get("missed_refusal", 0))
    print("\nResults saved to:", output_path.resolve())


if __name__ == "__main__":
    main()
