from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_echo():
    r = client.post("/echo", json={"text": "hi"})
    assert r.status_code == 200
    assert r.json() == {"received": "hi", "length": 2}
