import { Button } from "../../components/Button";
import { Card, CardHeader, PageHeader } from "../../components/Card";
import { AlertIcon, ArrowLeftIcon } from "../../components/Icons";
import { LevelBadge } from "../../components/LevelBadge";
import { ScoreBar } from "../../components/ScoreBar";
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
    <div className="border-b border-line bg-subtle px-5 py-3">
      <p className="text-xs font-semibold uppercase tracking-wide text-ink-3">Dosya {side}</p>
      <p className="mt-0.5 truncate text-sm font-medium text-ink" title={files[q.file_id]?.name}>
        {files[q.file_id]?.name ?? q.file_id}
      </p>
      <p className="text-xs text-ink-2">
        {pageLabel(q.page_start, q.page_end)} · Soru {q.number}
      </p>
    </div>
  );
}

function ContextBlock({ text }: { text: string }) {
  if (!text) return null;
  return (
    <details className="border-b border-line px-5 py-3 text-sm text-ink-2">
      <summary className="cursor-pointer text-xs font-medium text-ink-3">Ortak metin (karşılaştırmaya dahil değil)</summary>
      <p className="mt-2 whitespace-pre-wrap leading-relaxed">{text}</p>
    </details>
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
    <>
      <PageHeader
        title={`Eşleşme ayrıntısı`}
        description="İki soru yan yana gösterilir. Sarı vurgu, iki metin arasında farklı olan kelimeleri gösterir; boşluk ve satır sonu farkları vurgulanmaz."
        above={
          <button type="button" onClick={onBack} className="-ml-1 mb-3 inline-flex items-center gap-1.5 rounded px-1 text-sm text-ink-2 hover:text-ink">
            <ArrowLeftIcon className="h-4 w-4" />
            Sonuç listesine dön
          </button>
        }
      >
        <div className="flex items-center gap-2">
          <span className="text-xs tabular-nums text-ink-3">{position}</span>
          <Button variant="secondary" className="h-8 px-3" onClick={onPrev} disabled={!onPrev} aria-label="Önceki eşleşme">
            Önceki
          </Button>
          <Button variant="secondary" className="h-8 px-3" onClick={onNext} disabled={!onNext} aria-label="Sonraki eşleşme">
            Sonraki
          </Button>
        </div>
      </PageHeader>

    <div className="mx-auto max-w-6xl space-y-4 px-4 py-6 sm:px-6">
      <Card label="Skorlar">
        <div className="grid divide-line sm:grid-cols-[1.3fr_1fr_1fr_auto] sm:divide-x">
          <div className="px-5 py-4">
            <p className="text-xs text-ink-3">Benzerlik skoru</p>
            <p className="mt-0.5 text-3xl font-semibold tabular-nums">{percent(match.score)}</p>
            <ScoreBar score={match.score} level={match.level} className="mt-2" />
          </div>
          <div className="px-5 py-4">
            <p className="text-xs text-ink-3">Soru kökü</p>
            <p className="mt-0.5 text-xl font-semibold tabular-nums">{percent(match.stem_score)}</p>
          </div>
          <div className="px-5 py-4">
            <p className="text-xs text-ink-3">Şıklar</p>
            <p className="mt-0.5 text-xl font-semibold tabular-nums">{percent(match.options_score)}</p>
          </div>
          <div className="flex items-center px-5 py-4">
            <LevelBadge level={match.level} />
          </div>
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
          <ul className="space-y-1 rounded-b-lg border-t border-line bg-warn-soft px-5 py-3 text-sm text-possible">
            {warnings.map((w) => (
              <li key={w} className="flex gap-2">
                <AlertIcon className="mt-0.5 h-4 w-4 shrink-0" />
                {w}
              </li>
            ))}
          </ul>
        )}
      </Card>

      <section className="grid overflow-hidden rounded-lg border border-line bg-surface shadow-[var(--shadow-card)] md:grid-cols-2" aria-label="Soruların yan yana karşılaştırması">
        <div className="md:border-r md:border-line">
          <Source q={qa} files={files} side="A" />
          <ContextBlock text={qa.context} />
          <StemBlock segments={diff.stem_a} />
        </div>
        <div className="border-t border-line md:border-t-0">
          <Source q={qb} files={files} side="B" />
          <ContextBlock text={qb.context} />
          <StemBlock segments={diff.stem_b} />
        </div>
      </section>

      {(diff.options.length > 0 || unpairedA.length > 0 || unpairedB.length > 0) && (
        <Card label="Şık karşılaştırması">
          <CardHeader title="Şıklar" hint="Sıra bağımsız eşleştirildi; farklı harfle eşleşen şıklar vurgulu harfle gösterilir." />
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
        </Card>
      )}
    </div>
    </>
  );
}
