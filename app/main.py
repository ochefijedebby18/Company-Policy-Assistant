from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from app.config import (
    POLICY_DIR,
    MIN_RETRIEVAL_SCORE,
    TOP_K,
)
from app.retrieval import build_retriever
from app.generator import generate_answer


app = FastAPI(
    title="Company Policy Q&A Assistant",
    description="Answers employee questions using company policy documents with citations.",
    version="1.0.0",
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Question cannot be empty.")
        return value


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    return JSONResponse(
        status_code=422,
        content={"error": "Invalid request. Provide a question between 1 and 1000 characters."},
    )


@app.exception_handler(Exception)
async def internal_exception_handler(
    request: Request,
    exc: Exception,
):
    return JSONResponse(
        status_code=500,
        content={"error": "An internal server error occurred."},
    )


# Load policy documents and build the search index once.
retriever = build_retriever(str(POLICY_DIR))


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/ask")
async def ask(request: AskRequest):
    sections = retriever.retrieve(
        request.question,
        top_k=TOP_K,
        min_score=MIN_RETRIEVAL_SCORE,
    )

    result = generate_answer(request.question, sections)

    return {
        "question": request.question,
        "answered": result["answered"],
        "answer": result["answer"],
        "citations": result["citations"],
    }
