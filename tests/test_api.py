from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_annual_leave_question_returns_citation():
    response = client.post(
        "/ask",
        json={
            "question": "How many days of annual leave do I get after my probation ends?"
        },
    )

    data = response.json()

    assert response.status_code == 200
    assert data["answered"] is True
    assert "20 working days" in data["answer"]
    assert len(data["citations"]) > 0
    assert data["citations"][0]["doc_id"] == "01_annual_leave_policy"
    assert data["citations"][0]["section"] == "3"


def test_unknown_question_is_refused():
    response = client.post(
        "/ask",
        json={"question": "Can I bring my dog to the office?"},
    )

    data = response.json()

    assert response.status_code == 200
    assert data["answered"] is False
    assert data["citations"] == []


def test_empty_question_returns_422():
    response = client.post("/ask", json={"question": ""})

    assert response.status_code == 422
    assert "error" in response.json()


def test_missing_question_returns_422():
    response = client.post("/ask", json={})

    assert response.status_code == 422
    assert "error" in response.json()


def test_question_over_1000_characters_returns_422():
    response = client.post(
        "/ask",
        json={"question": "A" * 1001},
    )

    assert response.status_code == 422
    assert "error" in response.json()
