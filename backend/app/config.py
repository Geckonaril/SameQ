"""Uygulama genelindeki sınırlar ve ayarlar."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Limits:
    min_files: int = 2
    max_files: int = 5
    max_file_bytes: int = 30 * 1024 * 1024  # 30 MB
    max_pages: int = 100
    job_ttl_seconds: int = 60 * 60  # analiz sonuçları bellekte 1 saat tutulur


LIMITS = Limits()
