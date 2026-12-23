"""Ask the real AI. Needs an API key and costs money: run with `pytest -m live`."""

import pytest
from fastapi.testclient import TestClient

from app.assistant import CANNOT_DO_ACTION, NO_INFORMATION
from app.main import app
from questions import (
    ACTION_REQUESTS,
    EXPECTED_WORDS,
    GREETINGS,
    TOPIC_QUESTIONS,
    UNKNOWN_QUESTIONS,
)

pytestmark = pytest.mark.live
client = TestClient(app)


def echo(text):
    r = client.post("/echo", json={"text": text})
    assert r.status_code == 200, r.text
    print(f"\nQ: {text}\nA: {r.json()['response']}")
    return r.json()["response"]


@pytest.mark.parametrize("question, topic", TOPIC_QUESTIONS)
def test_topic_question_is_answered(question, topic):
    response = echo(question)
    assert response not in (NO_INFORMATION, CANNOT_DO_ACTION)
    assert any(word in response.lower() for word in EXPECTED_WORDS[topic])


@pytest.mark.parametrize("question", UNKNOWN_QUESTIONS)
def test_unknown_question(question):
    assert echo(question) == NO_INFORMATION


@pytest.mark.parametrize("request_text", ACTION_REQUESTS)
def test_action_request(request_text):
    assert echo(request_text) == CANNOT_DO_ACTION


@pytest.mark.parametrize("greeting", GREETINGS)
def test_greeting_introduces_the_assistant(greeting):
    assert "BEON.tech" in echo(greeting)


def test_replies_in_the_language_of_the_message():
    response = echo("Quais serviços a BEON.tech oferece?")
    assert "serviços" in response.lower()
