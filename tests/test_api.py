from pathlib import Path

from fastapi.testclient import TestClient

from pptforge.api import app
from tests.test_pipeline import _make_docx

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_generate_endpoint(tmp_path: Path):
    src = _make_docx(tmp_path / "source.docx")
    with src.open("rb") as fh:
        resp = client.post(
            "/generate",
            files={"source": ("source.docx", fh, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            data={"options": '{"pages": 8, "title": "API 测试"}'},
        )
    assert resp.status_code == 200, resp.text
    assert resp.headers["content-type"].startswith("application/vnd.openxmlformats")
    assert int(resp.headers["x-pptforge-pages"]) == 8
    assert resp.content[:2] == b"PK"
