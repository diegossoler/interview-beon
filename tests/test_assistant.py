import json

import pytest

from app import assistant
from app.llm import NoAnswerError


@pytest.fixture
def reply(monkeypatch):
    monkeypatch.setattr(assistant, "search", lambda question: ["some context"])

    def install(text):
        calls = []

        def fake_ask(prompt, system, schema):
            calls.append((prompt, system))
            return text

        monkeypatch.setattr(assistant, "ask", fake_ask)
        return calls

    return install


@pytest.mark.parametrize(
    "status, text, expected",
    [
        ("answered", "It is X.", "It is X."),
        ("greeting", "Hello!", "Hello!"),
        ("answered", " ", assistant.NO_INFORMATION),
        ("no_information", "Maybe it is Y?", assistant.NO_INFORMATION),
        ("cannot_do_action", "Sorry!", assistant.CANNOT_DO_ACTION),
    ],
)
def test_reply_by_status(reply, status, text, expected):
    calls = reply(json.dumps({"status": status, "answer": text}))
    assert assistant.answer("hi") == expected
    prompt, system = calls[0]
    assert prompt == "hi"
    assert "some context" in system


@pytest.mark.parametrize(
    "status, text, expected",
    [
        ("answered", "Paris.", assistant.NO_INFORMATION),
        ("greeting", "Hello!", "Hello!"),
        ("cannot_do_action", "", assistant.CANNOT_DO_ACTION),
    ],
)
def test_reply_when_search_finds_nothing(reply, monkeypatch, status, text, expected):
    reply(json.dumps({"status": status, "answer": text}))
    monkeypatch.setattr(assistant, "search", lambda question: [])
    assert assistant.answer("hi") == expected


@pytest.mark.parametrize("text", ["not json", "{}", "[]"])
def test_malformed_reply_raises(reply, text):
    reply(text)
    with pytest.raises(NoAnswerError):
        assistant.answer("hi")
