# Company Policy Q&A Assistant

It's a retrieval-augmented generation (RAG) application that answers an employee questions using the supplied policy documents for Kestrel Nova Ltd.

The assistant provides evidence-based answers, cites supporting policy sections, and refuses questions that cannot be answered from the available documents.

## Project Overview

**Company:** Kestrel Nova Ltd.
**Framework:** FastAPI
**Language:** Python
**Retrieval:** TF-IDF (term frequency–inverse document frequency) with word and character features.
**Document format:** Markdown

### Features

- Loads and processes Markdown policy documents.
- Splits policies into numbered sections.
- Retrieves relevant sections using TF-IDF (term frequency–inverse document frequency).
- Generates answers from retrieved policy evidence.
- Provides document IDs, section numbers, and exact supporting quotations.
- Refuses unsupported questions instead of guessing.
- Exposes functionality through a REST API.
- Includes automated API tests and an evaluation script.

## Architecture

The application follows a retrieval-based RAG workflow:

1. **Ingestion:** Loads Markdown policy documents and extracts numbered sections.
2. **Indexing:** Converts policy sections into TF-IDF word and character features.
3. **Retrieval:** Finds relevant policy sections for an employee's question.
4. **Evidence validation:** Checks that supporting quotations exist in the original policy section.
5. **Answer generation:** Builds a plain-language answer from retrieved evidence.
6. **Citation:** Returns the source document, section number, and supporting quotation.
7. **Refusal:** Returns an unsupported-answer response when sufficient evidence is unavailable.

This implementation uses extractive, evidence-based answer generation rather than an external LLM. No external API key is required.

## Project Structure

```text
company-policy-assistant/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── ingestion.py
│   ├── retrieval.py
│   ├── generator.py
│   └── main.py
├── documents/
│   └── policies/
│       ├── 01_annual_leave_policy.md
│       ├── 02_sick_leave_policy.md
│       ├── 03_remote_and_hybrid_work_policy.md
│       ├── 04_business_travel_policy.md
│       ├── 05_expense_reimbursement_policy.md
│       ├── 06_it_equipment_and_security_policy.md
│       ├── 07_learning_and_development_policy.md
│       ├── 08_parental_leave_policy.md
│       ├── 09_code_of_conduct_gifts_policy.md
│       └── 10_working_hours_and_overtime_policy.md
├── evaluation/
│   └── run_evaluation.py
├── tests/
│   └── test_api.py
├── .env.example
├── .gitignore
├── requirements.txt
├── results.csv
└── README.md

## Requirements

- Python 3.10 or newer
- pip

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

Copy `.env.example` to `.env` to configure the application. The `.env` file is excluded from Git.

| Variable | Default | Description |
|---|---|---|
| PORT | 8000 | API port |
| POLICY_DIR | documents/policies | Policy directory |
| TOP_K | 5 | Maximum retrieved sections |
| MIN_RETRIEVAL_SCORE | 0.05 | Minimum retrieval score |


## Running the API

Start the server:

    uvicorn app.main:app --host 127.0.0.1 --port 8000

API base URL: http://127.0.0.1:8000

Interactive API documentation: http://127.0.0.1:8000/docs

## API Endpoints

### Health Check

GET /health

Example:

    curl http://127.0.0.1:8000/health

Expected response:

    {"status": "ok"}

### Ask a Policy Question

POST /ask

Request body:

    {"question": "How many days of annual leave do I get after my probation ends?"}

The response includes the original question, answer, an answered boolean, and citations containing the source document ID, section number, and supporting quotation.

### Unsupported Questions

When the supplied policies do not contain sufficient information, the assistant refuses to guess. It returns answered=false and an empty citations list.

### Request Validation

- Questions must contain between 1 and 1000 characters.
- Blank or missing questions are rejected.
- Invalid requests return HTTP 422.
- Internal errors return HTTP 500.

## Testing

Run the automated tests:

    python -m pytest -v

The tests cover:
- Health endpoint behaviour.
- Successful policy answers and citations.
- Unsupported question refusal.
- Empty, missing, and oversized question validation.

## Evaluation

Run the evaluation script:

    python evaluation/run_evaluation.py

The script evaluates 15 questions and saves the results to results.csv.

### Evaluation Results

| Metric | Result |
|---|---:|
| Total questions | 15 |
| Correct answers | 12 |
| Correct refusals | 3 |
| Partially correct | 0 |
| Incorrect answers | 0 |
| Wrong refusals | 0 |
| Missed refusals | 0 |
| Overall correct outcomes | 15/15 |

The assistant correctly refuses questions about pension contribution percentages, office pet rules, and employee stock-option vesting because the supplied policies do not contain those details.

### Evaluation Report

results.csv contains the question, answer, answerability, citations, outcome, and notes. Citations use the format doc_id#section.

## Limitations and Future Improvements

- Retrieval uses TF-IDF rather than semantic embeddings.
- Answer generation is extractive and rule-assisted rather than powered by a large language model.
- Question-specific rules support calculations and questions requiring evidence from multiple policies.
- Future improvements could include semantic embeddings, a vector database, and an LLM with strict citation validation.

## Security

- No external API keys are required.
- Environment files and virtual environments are excluded from version control.
- Incoming questions are validated.
- Answers are grounded in the supplied policy documents.

## License

This project was developed as a practical engineering assignment. The supplied policy documents are fictional materials for Kestrel Nova Ltd.

