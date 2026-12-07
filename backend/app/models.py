"""Alan (domain) veri yapıları.

API şemalarından bağımsızdır; iş mantığı bu sınıflarla çalışır.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Line:
    """PDF'den çıkarılan tek bir metin satırı (okuma sırasına göre sıralı)."""

    page: int  # 1'den başlar
    x0: float
    y0: float
    x1: float
    y1: float
    text: str


@dataclass
class PageInfo:
    number: int
    has_text: bool
    image_boxes: list[tuple[float, float, float, float]] = field(default_factory=list)


@dataclass
class ExtractedDocument:
    file_id: str
    file_name: str
    page_count: int
    lines: list[Line]
    pages: list[PageInfo]


@dataclass
class Option:
    label: str  # "A", "B", ...
    text: str  # orijinal metin (etiket hariç)


@dataclass
class Question:
    file_id: str
    number: int
    page_start: int
    page_end: int
    stem: str  # orijinal soru kökü metni (numara hariç)
    options: list[Option] = field(default_factory=list)
    options_status: str = "none"  # "parsed" | "none" | "partial"
    warnings: list[str] = field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.file_id}:{self.number}:{self.page_start}"


@dataclass
class ParseIssue:
    page: int
    message: str
    text: str = ""
    severity: str = "warning"  # "warning" | "info"


@dataclass
class ParsedDocument:
    document: ExtractedDocument
    questions: list[Question]
    issues: list[ParseIssue]
