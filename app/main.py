from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Item(BaseModel):
    text: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/echo")
def echo(item: Item):
    return {"received": item.text, "length": len(item.text)}
