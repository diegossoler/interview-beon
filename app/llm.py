import logging

import anthropic
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

MODEL = "claude-sonnet-5-5"
FALLBACK_MODEL = "claude-haiku-5-5"

# (model, timeout in seconds per attempt, retries). The SDK does the retrying, with
# backoff, on timeouts, connection errors, 408, 409, 429 and 5xx.
ATTEMPTS = [
    (MODEL, 15.0, 2),
    (FALLBACK_MODEL, 10.0, 1),
]

# Failures another model may survive. Others (bad key, bad request) fail right away.
FALLBACK_ERRORS = (
    anthropic.APIConnectionError,  # includes APITimeoutError
    anthropic.RequestTimeoutError,
    anthropic.RateLimitError,
    anthropic.InternalServerError,
)

MAX_RETRY_WAIT = 5  # seconds


def skip_long_waits(response) -> None:
    """Don't retry when the API asks for a long wait: the SDK would sleep that long."""
    wait = response.headers.get("retry-after", "")
    if wait.isdigit() and int(wait) > MAX_RETRY_WAIT:
        response.headers["x-should-retry"] = "false"


EVENT_HOOKS = {"response": [skip_long_waits]}

client = anthropic.Anthropic(  # reads ANTHROPIC_API_KEY
    http_client=anthropic.DefaultHttpxClient(event_hooks=EVENT_HOOKS)
)


class NoAnswerError(anthropic.AnthropicError):
    """The model replied without usable text."""


def ask(
    prompt: str, system: str = "", max_tokens: int = 4096, schema: dict | None = None
) -> str:
    """Return the model's reply; with a JSON schema, the reply is JSON matching it."""
    output_config = {"effort": "low"}  # quick answers, to fit the timeout
    if schema:
        output_config["format"] = {"type": "json_schema", "schema": schema}

    for i, (model, timeout, retries) in enumerate(ATTEMPTS):
        try:
            msg = client.with_options(timeout=timeout, max_retries=retries).messages.create(
                model=model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": prompt}],
                output_config=output_config,
            )
        except FALLBACK_ERRORS as e:
            logger.warning("LLM model %s failed: %s", model, type(e).__name__)
            if i == len(ATTEMPTS) - 1:
                raise
            continue
        text = "".join(block.text for block in msg.content if block.type == "text")
        if msg.stop_reason == "refusal" or not text:
            raise NoAnswerError(f"No answer from {model} (stop_reason={msg.stop_reason})")
        return text
