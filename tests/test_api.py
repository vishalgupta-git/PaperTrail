from fastapi.testclient import TestClient

from api import app

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_extract_rejects_non_image():
    resp = client.post("/extract", files={"file": ("x.txt", b"not an image", "text/plain")})
    assert resp.status_code == 400
