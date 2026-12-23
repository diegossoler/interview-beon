# interview-api

    python -m venv .venv && .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload
    pytest

POST /echo  {"text": "hi"}

LLM: copy .env.example to .env, set ANTHROPIC_API_KEY, then `from app.llm import ask`.

#request test
    Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/echo -ContentType application/json -Body '{"text":"hi"}'

LLM reliability (settings in `app/llm.py`): each model has a timeout and retries. If the main model keeps failing, the fallback model answers. If both fail, `/echo` returns 504 (timeout), 503 (rate limited) or 502 (other errors).

Answers come only from the dataset in `app/knowledge.py`, using lines within `MAX_DISTANCE` (cosine) of the question. Otherwise `/echo` replies "I don't have this information." or "I can't do this action." (texts in `app/assistant.py`).

`pytest` runs offline. `pytest -m live -s` asks the real AI the questions in `tests/questions.py` (needs an API key, costs money).

Chat page: http://127.0.0.1:8000/chat (with uvicorn running).
