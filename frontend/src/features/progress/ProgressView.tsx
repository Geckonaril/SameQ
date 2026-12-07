import { useEffect, useState } from "react";
import { Button } from "../../components/Button";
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

  const currentIndex = STAGES.findIndex((s) => s.key === analysis.stage);

  return (
    <div className="mx-auto max-w-xl px-4 py-14 sm:px-6">
      <h1 className="text-xl font-semibold">Analiz sürüyor</h1>
      <p className="mt-1 text-sm text-ink-2">{analysis.files.length} dosya işleniyor. Bu işlem genellikle birkaç saniye sürer.</p>

      <div
        className="mt-6 h-1.5 overflow-hidden rounded-full bg-line"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(analysis.progress * 100)}
        aria-label="Analiz ilerlemesi"
      >
        <div className="h-full bg-accent transition-[width] duration-300" style={{ width: `${Math.max(4, analysis.progress * 100)}%` }} />
      </div>

      <ol className="mt-6 space-y-3" aria-live="polite">
        {STAGES.map((s, i) => {
          const state = currentIndex > i || analysis.status === "done" ? "done" : currentIndex === i ? "active" : "pending";
          return (
            <li key={s.key} className="flex items-center gap-3 text-sm">
              <span
                aria-hidden
                className={`flex h-5 w-5 items-center justify-center rounded-full border text-[11px] ${
                  state === "done"
                    ? "border-accent bg-accent text-white"
                    : state === "active"
                      ? "border-accent text-accent"
                      : "border-line-strong text-ink-3"
                }`}
              >
                {state === "done" ? "✓" : i + 1}
              </span>
              <span className={state === "pending" ? "text-ink-3" : "text-ink"}>{s.label}</span>
            </li>
          );
        })}
      </ol>

      <ul className="mt-8 divide-y divide-line rounded-md border border-line bg-surface text-sm">
        {analysis.files.map((f) => (
          <li key={f.id} className="flex justify-between gap-4 px-4 py-2">
            <span className="truncate">{f.name}</span>
            <span className="shrink-0 text-ink-3">{f.pages} sayfa</span>
          </li>
        ))}
      </ul>

      {error && (
        <div className="mt-6 rounded-md border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger" role="alert">
          {error}
          <div className="mt-3">
            <Button variant="secondary" onClick={onCancel}>
              Yeni analiz
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
