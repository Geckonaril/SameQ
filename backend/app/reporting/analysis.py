"""Analiz işlem hattı: çıkarım -> ayrıştırma -> karşılaştırma -> raporlama."""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Callable

from rapidfuzz import process
from rapidfuzz.distance import Levenshtein

from app.extraction.extractor import extract_document
from app.models import ParsedDocument, Question
from app.parsing.question_parser import parse_document
from app.similarity.diff import word_diff
from app.similarity.scorer import REPORT_THRESHOLD, MatchScore, level_for, prepare, score_pair

# Ön eleme: kök metinleri bu kadar uzak olan çiftler ayrıntılı skorlanmaz.
PREFILTER_THRESHOLD = 0.5

ProgressFn = Callable[..., None]  # (aşama, oran[, ayrıntı])


@dataclass
class InputFile:
    file_id: str
    file_name: str
    data: bytes


@dataclass
class Match:
    id: str
    file_a: str
    file_b: str
    question_a: Question
    question_b: Question
    score: MatchScore
    level: str
    group_id: int = 0


@dataclass
class AnalysisResult:
    documents: list[ParsedDocument]
    matches: list[Match]
    file_pairs: list[dict] = field(default_factory=list)
    groups: list[dict] = field(default_factory=list)


def run_analysis(files: list[InputFile], progress: ProgressFn | None = None) -> AnalysisResult:
    report = progress or (lambda stage, frac, detail="": None)

    parsed: list[ParsedDocument] = []
    for i, f in enumerate(files):
        report("extracting", i / len(files))

        def on_page(page: int, total: int, is_ocr: bool, i: int = i, name: str = f.file_name) -> None:
            detail = f"{name}: taranmış sayfa {page}/{total} OCR ile okunuyor" if is_ocr else ""
            report("ocr" if is_ocr else "extracting", (i + page / max(total, 1)) / len(files), detail)

        doc = extract_document(f.file_id, f.file_name, f.data, on_page=on_page)
        report("parsing", i / len(files))
        parsed.append(parse_document(doc))

    prepared = {p.document.file_id: [prepare(q) for q in p.questions] for p in parsed}
    pairs = list(itertools.combinations([p.document.file_id for p in parsed], 2))

    matches: list[Match] = []
    file_pairs: list[dict] = []
    for k, (fa, fb) in enumerate(pairs):
        report("comparing", k / max(len(pairs), 1))
        qa, qb = prepared[fa], prepared[fb]
        pair_matches = 0
        if qa and qb:
            # Ön eleme: yalnızca soru kökleri yeterince benzeyen çiftler ayrıntılı puanlanır.
            # (process.cdist numpy gerektirir; numpy'nin güncel Mac paketleri eski macOS'ta
            # çalışmadığı için satır satır process.extract kullanılır.)
            choices = [q.stem_norm for q in qb]
            candidates = [
                (i, j)
                for i, q in enumerate(qa)
                for j in sorted(
                    idx
                    for _, _, idx in process.extract(
                        q.stem_norm,
                        choices,
                        scorer=Levenshtein.normalized_similarity,
                        score_cutoff=PREFILTER_THRESHOLD,
                        limit=None,
                    )
                )
            ]
            for i, j in candidates:
                ms = score_pair(qa[i], qb[j])
                if ms.total >= REPORT_THRESHOLD:
                    matches.append(
                        Match(
                            id=f"m{len(matches) + 1}",
                            file_a=fa,
                            file_b=fb,
                            question_a=qa[i].question,
                            question_b=qb[j].question,
                            score=ms,
                            level=level_for(ms.total),
                        )
                    )
                    pair_matches += 1
        file_pairs.append({"file_a": fa, "file_b": fb, "match_count": pair_matches})

    matches.sort(key=lambda m: m.score.total, reverse=True)
    groups = _group_matches(matches)
    report("done", 1.0)
    return AnalysisResult(documents=parsed, matches=matches, file_pairs=file_pairs, groups=groups)


def _group_matches(matches: list[Match]) -> list[dict]:
    """Aynı sorunun birden çok dosyadaki tekrarlarını tek grupta toplar (union-find)."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for m in matches:
        a, b = find(m.question_a.key), find(m.question_b.key)
        if a != b:
            parent[a] = b

    group_ids: dict[str, int] = {}
    members: dict[int, dict[str, Question]] = {}
    for m in matches:
        root = find(m.question_a.key)
        gid = group_ids.setdefault(root, len(group_ids) + 1)
        m.group_id = gid
        bucket = members.setdefault(gid, {})
        bucket[m.question_a.key] = m.question_a
        bucket[m.question_b.key] = m.question_b

    groups = []
    for gid, qs in members.items():
        gm = [m for m in matches if m.group_id == gid]
        groups.append(
            {
                "id": gid,
                "max_score": max(m.score.total for m in gm),
                "match_ids": [m.id for m in gm],
                "questions": [
                    {"file_id": q.file_id, "number": q.number, "page": q.page_start} for q in qs.values()
                ],
            }
        )
    groups.sort(key=lambda g: g["max_score"], reverse=True)
    return groups


def match_diff(m: Match) -> dict:
    stem_a, stem_b = word_diff(m.question_a.stem, m.question_b.stem)
    options = []
    opt_a = {o.label: o.text for o in m.question_a.options}
    opt_b = {o.label: o.text for o in m.question_b.options}
    for p in m.score.option_pairs:
        da, db = word_diff(opt_a.get(p.label_a, ""), opt_b.get(p.label_b, ""))
        options.append({"label_a": p.label_a, "label_b": p.label_b, "score": p.score, "a": da, "b": db})
    return {"stem_a": stem_a, "stem_b": stem_b, "options": options}
