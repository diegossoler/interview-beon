# interview-api

    python -m venv .venv && .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload
    pytest

POST /echo  {"text": "hi"}

LLM: copy .env.example to .env, set ANTHROPIC_API_KEY, then `from app.llm import ask`.
