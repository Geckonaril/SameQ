"""HTTP uç noktaları."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.api.schemas import AnalysisOut
from app.config import LIMITS
from app.jobs import STAGE_LABELS, Job, store
from app.pdf.validation import PdfValidationError, safe_display_name, validate_file_count, validate_pdf
from app.reporting.analysis import InputFile, match_diff
from app.similarity import scorer

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/limits")
def limits() -> dict:
    return {
        "min_files": LIMITS.min_files,
        "max_files": LIMITS.max_files,
        "max_file_mb": LIMITS.max_file_bytes // (1024 * 1024),
        "max_pages": LIMITS.max_pages,
    }


@router.post("/analyses", status_code=202, response_model=AnalysisOut)
async def create_analysis(files: list[UploadFile] = File(...)):
    errors: list[dict] = []
    try:
        validate_file_count(len(files))
    except PdfValidationError as e:
        return JSONResponse(status_code=400, content={"detail": e.message, "errors": []})

    inputs: list[InputFile] = []
    meta: list[dict] = []
    for index, upload in enumerate(files):
        name = safe_display_name(upload.filename, index)
        # Sınırın bir bayt fazlasını oku: büyük dosyayı tamamen belleğe almadan reddet
        data = await upload.read(LIMITS.max_file_bytes + 1)
        await upload.close()
        try:
            validated = validate_pdf(name, data)
        except PdfValidationError as e:
            errors.append({"file": name, "message": e.message})
            continue
        file_id = f"f{index + 1}"
        inputs.append(InputFile(file_id=file_id, file_name=name, data=validated.data))
        meta.append({"id": file_id, "name": name, "pages": validated.page_count, "size": len(data)})

    if errors:
        return JSONResponse(
            status_code=400,
            content={"detail": "Bazı dosyalar kabul edilmedi.", "errors": errors},
        )

    job = store.submit(inputs, meta)
    return _serialize(job)


@router.get("/analyses/{job_id}", response_model=AnalysisOut)
def get_analysis(job_id: str):
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Analiz bulunamadı veya süresi doldu.")
    return _serialize(job)


@router.delete("/analyses/{job_id}", status_code=204)
def delete_analysis(job_id: str):
    if not store.delete(job_id):
        raise HTTPException(status_code=404, detail="Analiz bulunamadı.")


def _question(q) -> dict:
    return {
        "file_id": q.file_id,
        "number": q.number,
        "page_start": q.page_start,
        "page_end": q.page_end,
        "stem": q.stem,
        "options": [{"label": o.label, "text": o.text} for o in q.options],
        "options_status": q.options_status,
        "warnings": q.warnings,
        "context": q.context,
    }


def _serialize(job: Job) -> dict:
    out: dict = {
        "id": job.id,
        "status": job.status,
        "stage": job.stage,
        "stage_label": STAGE_LABELS.get(job.stage, job.stage),
        "stage_detail": job.detail,
        "progress": job.progress,
        "error": job.error,
        "files": [dict(f) for f in job.files],
        "result": None,
    }
    r = job.result
    if r is None:
        return out
    counts = {p.document.file_id: len(p.questions) for p in r.documents}
    ocr_counts = {p.document.file_id: sum(1 for pg in p.document.pages if pg.ocr) for p in r.documents}
    for f in out["files"]:
        f["question_count"] = counts.get(f["id"])
        f["ocr_pages"] = ocr_counts.get(f["id"], 0)
    out["result"] = {
        "matches": [
            {
                "id": m.id,
                "group_id": m.group_id,
                "level": m.level,
                "score": m.score.total,
                "stem_score": m.score.stem,
                "options_score": m.score.options,
                "option_order_changed": m.score.option_order_changed,
                "numeric_mismatch": m.score.numeric_mismatch,
                "numbers_a": m.score.numbers_a,
                "numbers_b": m.score.numbers_b,
                "notes": m.score.notes,
                "question_a": _question(m.question_a),
                "question_b": _question(m.question_b),
                "diff": match_diff(m),
            }
            for m in r.matches
        ],
        "issues": [
            {"file_id": p.document.file_id, "page": i.page, "message": i.message, "text": i.text, "severity": i.severity}
            for p in r.documents
            for i in p.issues
        ]
        + [
            {
                "file_id": q.file_id,
                "page": q.page_start,
                "message": f"{q.number}. soru: {w}",
                "text": "",
                "severity": "warning",
            }
            for p in r.documents
            for q in p.questions
            for w in q.warnings
        ],
        "file_pairs": r.file_pairs,
        "groups": r.groups,
        "thresholds": {
            "report": scorer.REPORT_THRESHOLD,
            "levels": [{"min": t, "level": name} for t, name in scorer.LEVEL_THRESHOLDS],
        },
    }
    return out
