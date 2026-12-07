import time

import pytest
from fastapi.testclient import TestClient

from app.config import LIMITS
from app.main import app
from tests.pdf_factory import make_pdf, question_lines

OPTS = ["birinci seçenek", "ikinci seçenek", "üçüncü seçenek", "dördüncü seçenek", "beşinci seçenek"]
client = TestClient(app)


def _exam(stems: list[str]) -> bytes:
    lines = []
    for n, s in enumerate(stems, 1):
        lines += question_lines(f"{n}.", s, OPTS)
    return make_pdf([lines])


def _wait(job_id: str) -> dict:
    for _ in range(100):
        body = client.get(f"/api/analyses/{job_id}").json()
        if body["status"] in ("done", "failed"):
            return body
        time.sleep(0.05)
    raise AssertionError("analiz zamanında bitmedi")


def test_full_analysis_flow():
    a = _exam(["Fotosentezde açığa çıkan gaz hangisidir?", "Kenar uzunluğu 6 cm olan karenin alanı kaçtır?"])
    b = _exam(["Kenar uzunluğu 6 cm olan karenin alanı kaçtır?", "Osmanlı'da Yeniçeri Ocağı hangi yıl kaldırıldı?"])
    c = _exam(["Kenar uzunluğu 8 cm olan karenin alanı kaçtır?", "Fotosentezde  açığa çıkan gaz\nhangisidir?"])
    files = [("files", (n, d, "application/pdf")) for n, d in [("a.pdf", a), ("b.pdf", b), ("c.pdf", c)]]
    r = client.post("/api/analyses", files=files)
    assert r.status_code == 202
    body = _wait(r.json()["id"])
    assert body["status"] == "done"
    result = body["result"]
    assert len(result["file_pairs"]) == 3
    found = {(m["question_a"]["file_id"], m["question_a"]["number"], m["question_b"]["file_id"], m["question_b"]["number"]) for m in result["matches"]}
    assert ("f1", 2, "f2", 1) in found  # birebir
    assert ("f1", 1, "f3", 2) in found  # boşluk farkı
    assert not any(m["numeric_mismatch"] and m["score"] > 0.65 for m in result["matches"])
    m = result["matches"][0]
    assert {"stem_a", "stem_b", "options"} <= set(m["diff"])
    assert client.delete(f"/api/analyses/{body['id']}").status_code == 204
    assert client.get(f"/api/analyses/{body['id']}").status_code == 404


@pytest.mark.parametrize("count", [1, 6])
def test_file_count_limits(count):
    pdf = _exam(["Soru?"])
    r = client.post("/api/analyses", files=[("files", (f"{i}.pdf", pdf, "application/pdf")) for i in range(count)])
    assert r.status_code == 400
    assert "en az 2" in r.json()["detail"]


def test_rejects_non_pdf_and_reports_file_name():
    pdf = _exam(["Soru?"])
    r = client.post(
        "/api/analyses",
        files=[("files", ("gercek.pdf", pdf, "application/pdf")), ("files", ("sahte.pdf", b"bu bir pdf degil", "application/pdf"))],
    )
    assert r.status_code == 400
    assert r.json()["errors"] == [{"file": "sahte.pdf", "message": "Dosya geçerli bir PDF değil."}]


def test_rejects_oversized_file(monkeypatch):
    import app.api.routes as routes
    import app.pdf.validation as validation

    small = type(LIMITS)(max_file_bytes=100)
    monkeypatch.setattr(routes, "LIMITS", small)
    monkeypatch.setattr(validation, "LIMITS", small)
    pdf = _exam(["Soru?"])
    r = client.post("/api/analyses", files=[("files", (f"{i}.pdf", pdf, "application/pdf")) for i in range(2)])
    assert r.status_code == 400
    assert "sınırını aşıyor" in r.json()["errors"][0]["message"]


def test_path_like_file_names_are_sanitized():
    pdf = _exam(["Soru?"])
    r = client.post(
        "/api/analyses",
        files=[("files", ("../../etc/passwd.pdf", pdf, "application/pdf")), ("files", ("..\\x\\b.pdf", pdf, "application/pdf"))],
    )
    assert r.status_code == 202
    assert [f["name"] for f in r.json()["files"]] == ["passwd.pdf", "b.pdf"]


def test_scanned_file_is_read_with_ocr_via_api():
    from app.extraction import ocr
    from tests.pdf_factory import make_scanned_pdf

    if not ocr.ocr_available():
        pytest.skip("OCR dil verisi yok")
    a = _exam(["Kenar uzunluğu 6 cm olan karenin alanı kaçtır?"])
    files = [("files", ("asil.pdf", a, "application/pdf")), ("files", ("tarama.pdf", make_scanned_pdf(a), "application/pdf"))]
    r = client.post("/api/analyses", files=files)
    assert r.status_code == 202
    body = None
    for _ in range(300):
        body = client.get(f"/api/analyses/{r.json()['id']}").json()
        assert "stage_detail" in body
        if body["status"] in ("done", "failed"):
            break
        time.sleep(0.05)
    assert body["status"] == "done"
    assert [f["ocr_pages"] for f in body["files"]] == [0, 1]
    assert len(body["result"]["matches"]) == 1
