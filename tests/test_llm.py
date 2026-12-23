import json
import time

import anthropic
import httpx2
import pytest

from app import llm


def reply(*content, stop_reason="end_turn"):
    return httpx2.Response(
        200,
        json={
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "test",
            "content": list(content),
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        },
    )


def error(status, headers=None):
    return httpx2.Response(
        status,
        headers=headers,
        json={"type": "error", "error": {"type": "error", "message": "x"}},
    )


OK = {"type": "text", "text": "hello"}
THINKING = {"type": "thinking", "thinking": "", "signature": "s"}


@pytest.fixture
def api(monkeypatch):
    """Fake the API with a handler(model, call_number); returns the models called."""
    monkeypatch.setattr(time, "sleep", lambda seconds: None)

    def install(handler):
        calls = []

        def transport(request):
            calls.append(json.loads(request.content)["model"])
            result = handler(calls[-1], len(calls))
            if isinstance(result, Exception):
                raise result
            return result

        http_client = anthropic.DefaultHttpxClient(
            transport=httpx2.MockTransport(transport), event_hooks=llm.EVENT_HOOKS
        )
        monkeypatch.setattr(
            llm, "client", anthropic.Anthropic(api_key="test", http_client=http_client)
        )
        return calls

    return install


def test_retries_then_succeeds(api):
    calls = api(lambda model, n: error(529) if n == 1 else reply(OK))
    assert llm.ask("hi") == "hello"
    assert calls == [llm.MODEL] * 2


@pytest.mark.parametrize("failure", [httpx2.ReadTimeout("slow"), error(429), error(503)])
def test_falls_back_when_main_model_keeps_failing(api, failure):
    calls = api(lambda model, n: failure if model == llm.MODEL else reply(OK))
    assert llm.ask("hi") == "hello"
    assert calls == [llm.MODEL] * 3 + [llm.FALLBACK_MODEL]


def test_long_rate_limit_wait_goes_straight_to_fallback(api):
    limited = error(429, {"retry-after": "60"})
    calls = api(lambda model, n: limited if model == llm.MODEL else reply(OK))
    assert llm.ask("hi") == "hello"
    assert calls == [llm.MODEL, llm.FALLBACK_MODEL]


def test_raises_timeout_when_both_models_time_out(api):
    calls = api(lambda model, n: httpx2.ReadTimeout("slow"))
    with pytest.raises(anthropic.APITimeoutError):
        llm.ask("hi")
    assert calls == [llm.MODEL] * 3 + [llm.FALLBACK_MODEL] * 2


def test_bad_key_fails_without_retry_or_fallback(api):
    calls = api(lambda model, n: error(401))
    with pytest.raises(anthropic.AuthenticationError):
        llm.ask("hi")
    assert calls == [llm.MODEL]


def test_skips_thinking_blocks(api):
    api(lambda model, n: reply(THINKING, OK))
    assert llm.ask("hi") == "hello"


def test_no_text_raises(api):
    api(lambda model, n: reply(THINKING, stop_reason="max_tokens"))
    with pytest.raises(llm.NoAnswerError):
        llm.ask("hi")
