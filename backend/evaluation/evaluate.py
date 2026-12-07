"""Benzerlik motorunu etiketli sentetik çiftlerde değerlendirir.

Çalıştırma (backend klasöründe):  python -m evaluation.evaluate
"""

from __future__ import annotations

from collections import defaultdict

from app.models import Option, Question
from app.similarity.scorer import LEVEL_THRESHOLDS, REPORT_THRESHOLD, prepare, score_pair
from evaluation.labeled_pairs import LabeledPair, Q, build_pairs


def to_question(q: Q, file_id: str) -> Question:
    opts = [Option(label=chr(65 + i), text=t) for i, t in enumerate(q.options)]
    return Question(file_id=file_id, number=1, page_start=1, page_end=1, stem=q.stem, options=opts,
                    options_status="parsed" if opts else "none")


def score(p: LabeledPair) -> float:
    return score_pair(prepare(to_question(p.a, "a")), prepare(to_question(p.b, "b"))).total


def metrics(results: list[tuple[LabeledPair, float]], threshold: float) -> dict:
    tp = fp = fn = tn = 0
    for p, s in results:
        if p.label == "review":
            continue
        predicted = s >= threshold
        actual = p.label == "repeat"
        tp += predicted and actual
        fp += predicted and not actual
        fn += (not predicted) and actual
        tn += (not predicted) and not actual
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": precision, "recall": recall, "f1": f1}


def main() -> None:
    pairs = build_pairs()
    results = [(p, score(p)) for p in pairs]

    by_cat: dict[str, list[float]] = defaultdict(list)
    for p, s in results:
        by_cat[f"{p.category} ({p.label})"].append(s)
    print("Kategori bazında skorlar (min / ort / maks):")
    for cat in sorted(by_cat):
        vals = by_cat[cat]
        print(f"  {cat:40s} n={len(vals):3d}  {min(vals):.3f} / {sum(vals) / len(vals):.3f} / {max(vals):.3f}")

    print("\nEşiklere göre sonuçlar:")
    thresholds = sorted({REPORT_THRESHOLD, *(t for t, _ in LEVEL_THRESHOLDS)})
    for t in thresholds:
        m = metrics(results, t)
        print(
            f"  eşik {t:.2f}: precision={m['precision']:.3f} recall={m['recall']:.3f} f1={m['f1']:.3f} "
            f"(TP={m['tp']} FP={m['fp']} FN={m['fn']} TN={m['tn']})"
        )

    errors = [(p, s) for p, s in results if p.label != "review" and (s >= REPORT_THRESHOLD) != (p.label == "repeat")]
    if errors:
        print("\nRapor eşiğinde hatalı sınıflanan çiftler:")
        for p, s in errors:
            print(f"  [{p.category}/{p.label}] skor={s:.3f}  A: {p.a.stem[:60]!r}  B: {p.b.stem[:60]!r}")


if __name__ == "__main__":
    main()
