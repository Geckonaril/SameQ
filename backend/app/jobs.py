"""Bellek içi analiz işleri.

Yerel ilk sürüm için veritabanı yoktur. Yüklenen PDF baytları yalnızca analiz
süresince bellekte tutulur ve analiz biter bitmez bırakılır; diske yazılmaz.
Sonuçlar `LIMITS.job_ttl_seconds` sonra bellekten silinir.
"""

from __future__ import annotations

import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from app.config import LIMITS
from app.reporting.analysis import AnalysisResult, InputFile, run_analysis

STAGE_LABELS = {
    "queued": "Sırada",
    "extracting": "PDF metinleri çıkarılıyor",
    "ocr": "Taranmış sayfalar okunuyor (OCR)",
    "parsing": "Sorular ayrıştırılıyor",
    "comparing": "Sorular karşılaştırılıyor",
    "done": "Tamamlandı",
    "failed": "Hata",
}


@dataclass
class Job:
    id: str
    files: list[dict]  # [{"id", "name", "pages", "size"}]
    status: str = "queued"  # queued | running | done | failed
    stage: str = "queued"
    progress: float = 0.0
    detail: str = ""  # aşamaya dair ayrıntı (ör. OCR yapılan sayfa)
    error: str | None = None
    result: AnalysisResult | None = None
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    finished_at: float | None = None


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="sameq")

    def submit(self, inputs: list[InputFile], file_meta: list[dict]) -> Job:
        self._cleanup()
        job = Job(id=uuid.uuid4().hex, files=file_meta)
        with self._lock:
            self._jobs[job.id] = job
        self._executor.submit(self._run, job, inputs)
        return job

    def get(self, job_id: str) -> Job | None:
        self._cleanup()
        with self._lock:
            return self._jobs.get(job_id)

    def delete(self, job_id: str) -> bool:
        with self._lock:
            return self._jobs.pop(job_id, None) is not None

    def _run(self, job: Job, inputs: list[InputFile]) -> None:
        job.status = "running"
        job.started_at = time.time()
        weights = {"extracting": (0.0, 0.3), "ocr": (0.0, 0.3), "parsing": (0.0, 0.3), "comparing": (0.3, 0.7), "done": (1.0, 0.0)}

        def progress(stage: str, frac: float, detail: str = "") -> None:
            job.stage = stage
            job.detail = detail
            base, span = weights.get(stage, (0.0, 0.0))
            job.progress = round(min(1.0, base + span * frac), 3)

        try:
            job.result = run_analysis(inputs, progress)
            job.status = "done"
            job.stage = "done"
            job.progress = 1.0
        except Exception:  # pragma: no cover - beklenmeyen hatalar
            job.status = "failed"
            job.stage = "failed"
            job.error = "Analiz sırasında beklenmeyen bir hata oluştu."
        finally:
            inputs.clear()  # PDF baytlarını bırak
            job.finished_at = time.time()

    def _cleanup(self) -> None:
        now = time.time()
        with self._lock:
            expired = [k for k, j in self._jobs.items() if now - j.created_at > LIMITS.job_ttl_seconds]
            for k in expired:
                del self._jobs[k]


store = JobStore()
