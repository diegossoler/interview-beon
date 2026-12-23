import logging
from pathlib import Path

import anthropic
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.assistant import answer

logger = logging.getLogger(__name__)

CHAT_PAGE = Path(__file__).parent / "static" / "chat.html"

app = FastAPI()


class Item(BaseModel):
    text: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/chat", include_in_schema=False)
def chat():
    return FileResponse(CHAT_PAGE)


@app.post("/echo")
def echo(item: Item):
    try:
        response = answer(item.text)
    except (anthropic.APITimeoutError, anthropic.RequestTimeoutError) as e:
        raise HTTPException(status_code=504, detail="LLM request timed out") from e
    except anthropic.RateLimitError as e:
        raise HTTPException(status_code=503, detail="LLM is busy, try again later") from e
    except anthropic.AnthropicError as e:
        logger.error("LLM request failed: %s", e)
        raise HTTPException(status_code=502, detail="LLM request failed") from e
    return {"received": item.text, "length": len(item.text), "response": response}
