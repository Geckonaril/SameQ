import { useMemo, useState } from "react";
import { Button } from "../../components/Button";
import { Card, CardHeader, PageHeader } from "../../components/Card";
import { AlertIcon } from "../../components/Icons";
import { LevelBadge } from "../../components/LevelBadge";
import { ScoreBar } from "../../components/ScoreBar";
import type { Analysis, FileInfo, Level } from "../../services/api";
import { LEVEL_LABEL, percent } from "../../services/format";
import { MatchDetail } from "./MatchDetail";
import { PairMatrix } from "./PairMatrix";

type Filter = "all" | Level;

interface Props {
  analysis: Analysis;
  onNew: () => void;
}

export function ResultsView({ analysis, onNew }: Props) {
  const result = analysis.result!;
  const files = useMemo(() => Object.fromEntries(analysis.files.map((f) => [f.id, f])) as Record<string, FileInfo>, [analysis.files]);
  const fileIndex = useMemo(() => Object.fromEntries(analysis.files.map((f, i) => [f.id, i + 1])) as Record<string, number>, [analysis.files]);
  const [filter, setFilter] = useState<Filter>("all");
  const [selected, setSelected] = useState<string | null>(null);
  const [showInfo, setShowInfo] = useState(false);

  const counts = useMemo(() => {
    const c: Record<string, number> = { all: result.matches.length };
    for (const m of result.matches) c[m.level] = (c[m.level] ?? 0) + 1;
    return c;
  }, [result.matches]);

  const visible = filter === "all" ? result.matches : result.matches.filter((m) => m.level === filter);
  const warnings = result.issues.filter((i) => i.severity === "warning");
  const infos = result.issues.filter((i) => i.severity === "info");
  const totalQuestions = analysis.files.reduce((s, f) => s + (f.question_count ?? 0), 0);

  if (selected) {
    const idx = visible.findIndex((m) => m.id === selected);
    const match = visible[idx];
    if (match) {
      return (
        <MatchDetail
          match={match}
          files={files}
          position={`${idx + 1} / ${visible.length}`}
          onBack={() => setSelected(null)}
          onPrev={idx > 0 ? () => setSelected(visible[idx - 1].id) : undefined}
          onNext={idx < visible.length - 1 ? () => setSelected(visible[idx + 1].id) : undefined}
        />
      );
    }
  }

  const filters: Filter[] = ["all", "neredeyse_birebir", "guclu", "olasi"];
  const stats = [
    { label: "Dosya", value: analysis.files.length },
    { label: "Ayrıştırılan soru", value: totalQuestions },
    { label: "Karşılaştırılan çift", value: result.file_pairs.length },
    { label: "Eşleşme", value: result.matches.length },
    { label: "Tekrar grubu", value: result.groups.length },
  ];

  return (
    <>
      <PageHeader
        title="Analiz sonuçları"
        description="Aşağıdaki eşleşmeler, metin olarak örtüşen soru çiftleridir. Ayrıntı için bir satıra tıklayın."
      >
        <Button variant="secondary" onClick={onNew}>
          Yeni analiz
        </Button>
      </PageHeader>

      <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
        <Card label="Özet">
          <dl className="grid grid-cols-2 divide-line sm:grid-cols-5 sm:divide-x">
            {stats.map((s) => (
              <div key={s.label} className="px-5 py-4">
                <dt className="text-xs text-ink-3">{s.label}</dt>
                <dd className="mt-1 text-2xl font-semibold tabular-nums text-ink">{s.value}</dd>
              </div>
            ))}
          </dl>
        </Card>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
          <Card label="Dosyalar">
            <CardHeader title="Dosyalar" />
            <table className="w-full table-fixed text-sm">
              <colgroup>
                <col />
                <col className="w-[72px]" />
                <col className="w-[72px]" />
              </colgroup>
              <thead>
                <tr className="border-b border-line bg-subtle text-left text-xs text-ink-3">
                  <th className="px-5 py-2 font-medium">Dosya</th>
                  <th className="px-5 py-2 text-right font-medium">Sayfa</th>
                  <th className="px-5 py-2 text-right font-medium">Soru</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {analysis.files.map((f, i) => (
                  <tr key={f.id}>
                    <td className="truncate px-5 py-2.5" title={f.name}>
                      <span className="mr-2 text-xs font-medium text-ink-3">D{i + 1}</span>
                      {f.name}
                    </td>
                    <td className="px-5 py-2.5 text-right tabular-nums">
                      {f.pages}
                      {(f.ocr_pages ?? 0) > 0 && (
                        <span className="block text-[11px] text-ink-3" title="Taranmış sayfalar OCR ile okundu">
                          ({f.ocr_pages} OCR)
                        </span>
                      )}
                    </td>
                    <td className={`px-5 py-2.5 text-right tabular-nums ${f.question_count === 0 ? "font-medium text-danger" : ""}`}>{f.question_count ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>

          <Card label="Dosya çiftleri">
            <CardHeader title="Dosya çiftleri" hint="Hücrelerde iki dosya arasındaki eşleşme sayısı" />
            <PairMatrix files={analysis.files} pairs={result.file_pairs} />
          </Card>
        </div>

        {(warnings.length > 0 || infos.length > 0) && (
          <section className="rounded-lg border border-possible/25 bg-warn-soft px-5 py-3 text-sm" aria-label="Analiz uyarıları">
            <div className="flex items-center justify-between gap-4">
              <p className="flex items-center gap-2 font-medium text-possible">
                <AlertIcon className="h-4 w-4" />
                {warnings.length > 0
                  ? `${warnings.length} uyarı: bazı içerikler ayrıştırılamamış ve analiz dışında kalmış olabilir.`
                  : `${infos.length} bilgi notu`}
              </p>
              <button type="button" className="text-xs font-medium text-ink-2 underline underline-offset-2" onClick={() => setShowInfo(!showInfo)} aria-expanded={showInfo}>
                {showInfo ? "Gizle" : "Ayrıntıları göster"}
              </button>
            </div>
            {showInfo && (
              <ul className="mt-2 space-y-1.5 text-ink-2">
                {[...warnings, ...infos].map((i, k) => (
                  <li key={k}>
                    <span className="font-medium text-ink">{files[i.file_id]?.name}</span>, sayfa {i.page}: {i.message}
                    {i.text && <span className="block truncate text-xs text-ink-3">“{i.text}”</span>}
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}

        <Card label="Eşleşmeler">
          <CardHeader title="Eşleşmeler" hint={`%${Math.round(result.thresholds.report * 100)} altındaki çiftler listelenmez`}>
            <div className="inline-flex rounded-md border border-line bg-subtle p-0.5" role="tablist" aria-label="Seviyeye göre filtrele">
              {filters.map((f) => (
                <button
                  key={f}
                  type="button"
                  role="tab"
                  aria-selected={filter === f}
                  onClick={() => setFilter(f)}
                  className={`rounded px-3 py-1 text-xs font-medium ${filter === f ? "bg-surface text-ink shadow-[var(--shadow-card)] ring-1 ring-line" : "text-ink-2 hover:text-ink"}`}
                >
                  {f === "all" ? "Tümü" : LEVEL_LABEL[f]} <span className="tabular-nums text-ink-3">{counts[f] ?? 0}</span>
                </button>
              ))}
            </div>
          </CardHeader>

          {visible.length === 0 ? (
            <div className="px-5 py-12 text-center text-sm text-ink-2">
              {result.matches.length === 0 ? "Rapor eşiğinin üzerinde tekrar eden soru bulunamadı." : "Bu seviyede eşleşme yok."}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[780px] table-fixed text-sm">
                <colgroup>
                  <col className="w-[150px]" />
                  <col />
                  <col />
                  <col className="w-[64px]" />
                  <col className="w-[64px]" />
                  <col className="w-[180px]" />
                </colgroup>
                <thead>
                  <tr className="border-b border-line bg-subtle text-left text-xs text-ink-3">
                    <th className="px-5 py-2 font-medium">Benzerlik</th>
                    <th className="px-4 py-2 font-medium">Dosya A</th>
                    <th className="px-4 py-2 font-medium">Dosya B</th>
                    <th className="px-4 py-2 text-right font-medium">Kök</th>
                    <th className="px-4 py-2 text-right font-medium">Şık</th>
                    <th className="px-4 py-2 font-medium">Not</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {visible.map((m) => (
                    <tr
                      key={m.id}
                      tabIndex={0}
                      onClick={() => setSelected(m.id)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          setSelected(m.id);
                        }
                      }}
                      className="cursor-pointer align-top transition-colors hover:bg-subtle focus-visible:bg-subtle"
                      aria-label={`Eşleşme ayrıntısı: ${percent(m.score)}`}
                    >
                      <td className="px-5 py-3">
                        <div className="flex items-baseline justify-between gap-2">
                          <span className="text-base font-semibold tabular-nums">{percent(m.score)}</span>
                        </div>
                        <ScoreBar score={m.score} level={m.level} className="mt-1.5 w-24" />
                        <div className="mt-2">
                          <LevelBadge level={m.level} />
                        </div>
                      </td>
                      {[m.question_a, m.question_b].map((q, k) => (
                        <td key={k} className="max-w-0 px-4 py-3">
                          <p className="truncate font-medium" title={files[q.file_id]?.name}>
                            <span className="mr-1.5 text-xs font-medium text-ink-3">D{fileIndex[q.file_id]}</span>
                            {files[q.file_id]?.name}
                          </p>
                          <p className="text-xs text-ink-2">
                            Sayfa {q.page_start} · Soru {q.number}
                          </p>
                          <p className="mt-1 line-clamp-2 text-xs text-ink-3">{q.stem}</p>
                        </td>
                      ))}
                      <td className="px-4 py-3 text-right tabular-nums">{percent(m.stem_score)}</td>
                      <td className="px-4 py-3 text-right tabular-nums">{percent(m.options_score)}</td>
                      <td className="px-4 py-3 text-xs text-ink-2">{m.notes.length ? m.notes.join(" ") : <span className="text-ink-3">Fark yok</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>
    </>
  );
}
