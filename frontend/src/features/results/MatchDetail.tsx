import { Button } from "../../components/Button";
import { LevelBadge } from "../../components/LevelBadge";
import type { FileInfo, Match, QuestionOut, Segment } from "../../services/api";
import { pageLabel, percent } from "../../services/format";
import { DiffText } from "./DiffText";

interface Props {
  match: Match;
  files: Record<string, FileInfo>;
  onBack: () => void;
  onPrev?: () => void;
  onNext?: () => void;
  position: string;
}

function Source({ q, files, side }: { q: QuestionOut; files: Record<string, FileInfo>; side: "A" | "B" }) {
  return (
    <div className="border-b border-line px-5 py-3">
      <p className="text-xs font-medium uppercase tracking-wide text-ink-3">Dosya {side}</p>
      <p className="mt-0.5 truncate text-sm font-medium text-ink" title={files[q.file_id]?.name}>
        {files[q.file_id]?.name ?? q.file_id}
      </p>
      <p className="text-xs text-ink-2">
        {pageLabel(q.page_start, q.page_end)} · Soru {q.number}
      </p>
    </div>
  );
}

function StemBlock({ segments }: { segments: Segment[] }) {
  return <p className="whitespace-pre-wrap px-5 py-4 text-[15px] leading-relaxed text-ink">{segments.length ? <DiffText segments={segments} /> : <em className="text-ink-3">Soru kökü bulunamadı</em>}</p>;
}

export function MatchDetail({ match, files, onBack, onPrev, onNext, position }: Props) {
  const { question_a: qa, question_b: qb, diff } = match;
  const pairedA = new Set(diff.options.map((o) => o.label_a));
  const pairedB = new Set(diff.options.map((o) => o.label_b));
  const unpairedA = qa.options.filter((o) => !pairedA.has(o.label));
  const unpairedB = qb.options.filter((o) => !pairedB.has(o.label));
  const warnings = [...qa.warnings.map((w) => `A: ${w}`), ...qb.warnings.map((w) => `B: ${w}`)];

  return (
    <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Button variant="ghost" className="-ml-2 px-2" onClick={onBack}>
          ← Sonuç listesine dön
        </Button>
        <div className="flex items-center gap-2">
          <span className="text-xs text-ink-3">{position}</span>
          <Button variant="secondary" className="h-8 px-3" onClick={onPrev} disabled={!onPrev} aria-label="Önceki eşleşme">
            Önceki
          </Button>
          <Button variant="secondary" className="h-8 px-3" onClick={onNext} disabled={!onNext} aria-label="Sonraki eşleşme">
            Sonraki
          </Button>
        </div>
      </div>

      <section className="mt-4 rounded-lg border border-line bg-surface">
        <div className="flex flex-wrap items-center gap-x-8 gap-y-3 px-5 py-4">
          <div>
            <p className="text-xs text-ink-3">Benzerlik skoru</p>
            <p className="text-2xl font-semibold tabular-nums">{percent(match.score)}</p>
          </div>
          <div>
            <p className="text-xs text-ink-3">Soru kökü</p>
            <p className="text-base font-medium tabular-nums">{percent(match.stem_score)}</p>
          </div>
          <div>
            <p className="text-xs text-ink-3">Şıklar</p>
            <p className="text-base font-medium tabular-nums">{percent(match.options_score)}</p>
          </div>
          <LevelBadge level={match.level} />
        </div>
        {(match.notes.length > 0 || match.numeric_mismatch) && (
          <ul className="space-y-1 border-t border-line px-5 py-3 text-sm text-ink-2">
            {match.notes.map((n) => (
              <li key={n}>• {n}</li>
            ))}
            {match.numeric_mismatch && (
              <li className="text-danger">
                Sayılar: A [{match.numbers_a.join(", ") || "yok"}] · B [{match.numbers_b.join(", ") || "yok"}]
              </li>
            )}
          </ul>
        )}
        {warnings.length > 0 && (
          <ul className="space-y-1 border-t border-line bg-warn-soft px-5 py-3 text-sm text-possible">
            {warnings.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        )}
      </section>

      <p className="mt-3 text-xs text-ink-3">
        Sarı vurgu, iki metin arasında farklı olan kelimeleri gösterir. Boşluk ve satır sonu farkları vurgulanmaz.
      </p>

      <section className="mt-3 grid overflow-hidden rounded-lg border border-line bg-surface md:grid-cols-2" aria-label="Soruların yan yana karşılaştırması">
        <div className="md:border-r md:border-line">
          <Source q={qa} files={files} side="A" />
          <StemBlock segments={diff.stem_a} />
        </div>
        <div className="border-t border-line md:border-t-0">
          <Source q={qb} files={files} side="B" />
          <StemBlock segments={diff.stem_b} />
        </div>
      </section>

      {(diff.options.length > 0 || unpairedA.length > 0 || unpairedB.length > 0) && (
        <section className="mt-4 rounded-lg border border-line bg-surface" aria-label="Şık karşılaştırması">
          <h2 className="border-b border-line px-5 py-3 text-sm font-medium">
            Şıklar <span className="font-normal text-ink-3">(sıra bağımsız eşleştirildi)</span>
          </h2>
          <table className="w-full text-sm">
            <thead className="sr-only">
              <tr>
                <th>Dosya A şıkkı</th>
                <th>Dosya B şıkkı</th>
                <th>Benzerlik</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {diff.options.map((o) => (
                <tr key={o.label_a + o.label_b} className="align-top">
                  <td className="w-[45%] px-5 py-2.5">
                    <span className="mr-2 font-medium text-ink-2">{o.label_a})</span>
                    <DiffText segments={o.a} />
                  </td>
                  <td className="w-[45%] px-5 py-2.5">
                    <span className={`mr-2 font-medium ${o.label_a !== o.label_b ? "text-accent" : "text-ink-2"}`}>{o.label_b})</span>
                    <DiffText segments={o.b} />
                  </td>
                  <td className="px-5 py-2.5 text-right tabular-nums text-ink-2">{percent(o.score)}</td>
                </tr>
              ))}
              {unpairedA.map((o) => (
                <tr key={"a" + o.label}>
                  <td className="px-5 py-2.5">
                    <span className="mr-2 font-medium text-ink-2">{o.label})</span>
                    {o.text}
                  </td>
                  <td className="px-5 py-2.5 text-ink-3">Karşılığı yok</td>
                  <td />
                </tr>
              ))}
              {unpairedB.map((o) => (
                <tr key={"b" + o.label}>
                  <td className="px-5 py-2.5 text-ink-3">Karşılığı yok</td>
                  <td className="px-5 py-2.5">
                    <span className="mr-2 font-medium text-ink-2">{o.label})</span>
                    {o.text}
                  </td>
                  <td />
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}
