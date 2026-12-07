import { useEffect, useState } from "react";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { CheckIcon, FileIcon } from "../../components/Icons";
import { getAnalysis, type Analysis } from "../../services/api";

const STAGES = [
  { key: "extracting", label: "PDF metinleri çıkarılıyor" },
  { key: "parsing", label: "Sorular ayrıştırılıyor" },
  { key: "comparing", label: "Sorular karşılaştırılıyor" },
];

interface Props {
  initial: Analysis;
  onDone: (analysis: Analysis) => void;
  onCancel: () => void;
}

export function ProgressView({ initial, onDone, onCancel }: Props) {
  const [analysis, setAnalysis] = useState(initial);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    let timer: number | undefined;
    const poll = async () => {
      try {
        const a = await getAnalysis(initial.id);
        if (!alive) return;
        setAnalysis(a);
        if (a.status === "done") return onDone(a);
        if (a.status === "failed") return setError(a.error ?? "Analiz başarısız oldu.");
      } catch (e) {
        if (alive) setError(e instanceof Error ? e.message : "Analiz durumu alınamadı.");
        return;
      }
      timer = window.setTimeout(poll, 400);
    };
    poll();
    return () => {
      alive = false;
      window.clearTimeout(timer);
    };
  }, [initial.id, onDone]);

  const stageKey = analysis.stage === "ocr" ? "extracting" : analysis.stage;
  const currentIndex = STAGES.findIndex((s) => s.key === stageKey);
  const pct = Math.round(analysis.progress * 100);

  return (
    <div className="mx-auto max-w-xl px-4 py-12 sm:px-6">
      <Card label="Analiz durumu">
        <div className="px-6 pt-6">
          <div className="flex items-baseline justify-between">
            <h1 className="text-lg font-semibold">Analiz sürüyor</h1>
            <span className="text-sm tabular-nums text-ink-2">%{pct}</span>
          </div>
          <p className="mt-1 text-sm text-ink-2">{analysis.files.length} dosya işleniyor. Bu işlem genellikle birkaç saniye sürer; taranmış sayfalar varsa sayfa başına birkaç saniye daha eklenir.</p>
          <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-line" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} aria-label="Analiz ilerlemesi">
            <div className="h-full bg-accent transition-[width] duration-300" style={{ width: `${Math.max(4, pct)}%` }} />
          </div>
        </div>

        <ol className="space-y-3 px-6 py-5" aria-live="polite">
          {STAGES.map((s, i) => {
            const state = currentIndex > i || analysis.status === "done" ? "done" : currentIndex === i ? "active" : "pending";
            return (
              <li key={s.key} className="flex items-center gap-3 text-sm">
                <span
                  aria-hidden
                  className={`flex h-5 w-5 items-center justify-center rounded-full text-[11px] font-semibold ${
                    state === "done" ? "bg-accent text-white" : state === "active" ? "text-accent ring-2 ring-accent" : "text-ink-3 ring-1 ring-line-strong"
                  }`}
                >
                  {state === "done" ? <CheckIcon className="h-3 w-3" /> : i + 1}
                </span>
                <span className={state === "pending" ? "text-ink-3" : "font-medium text-ink"}>
                  {s.label}
                  {state === "active" && analysis.stage_detail && (
                    <span className="mt-0.5 block text-xs font-normal text-ink-2">{analysis.stage_detail}</span>
                  )}
                </span>
              </li>
            );
          })}
        </ol>

        <ul className="divide-y divide-line border-t border-line text-sm">
          {analysis.files.map((f) => (
            <li key={f.id} className="flex items-center gap-3 px-6 py-2.5">
              <FileIcon className="h-4 w-4 shrink-0 text-ink-3" />
              <span className="min-w-0 flex-1 truncate">{f.name}</span>
              <span className="shrink-0 text-xs text-ink-3">{f.pages} sayfa</span>
            </li>
          ))}
        </ul>

        {error && (
          <div className="border-t border-danger/30 bg-danger-soft px-6 py-4 text-sm text-danger" role="alert">
            {error}
            <div className="mt-3">
              <Button variant="secondary" onClick={onCancel}>
                Yeni analiz
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
