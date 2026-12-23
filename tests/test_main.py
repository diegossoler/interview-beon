import anthropic
import httpx2
import pytest
from fastapi.testclient import TestClient

from app import main
from app.llm import NoAnswerError

client = TestClient(main.app)


def test_echo_returns_answer(monkeypatch):
    monkeypatch.setattr(main, "answer", lambda question: f"answer to {question}")
    r = client.post("/echo", json={"text": "hi"})
    assert r.status_code == 200
    assert r.json() == {"received": "hi", "length": 2, "response": "answer to hi"}


def test_chat_page():
    r = client.get("/chat")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert "BEON.tech assistant" in r.text


REQUEST = httpx2.Request("POST", "http://test")


@pytest.mark.parametrize(
    "error, status",
    [
        (anthropic.APITimeoutError(request=REQUEST), 504),
        (
            anthropic.RateLimitError(
                "busy", response=httpx2.Response(429, request=REQUEST), body=None
            ),
            503,
        ),
        (anthropic.APIConnectionError(request=REQUEST), 502),
        (NoAnswerError("empty"), 502),
    ],
)
def test_echo_llm_failure_status(monkeypatch, error, status):
    def failing_answer(question):
        raise error

    monkeypatch.setattr(main, "answer", failing_answer)
    r = client.post("/echo", json={"text": "hi"})
    assert r.status_code == status
