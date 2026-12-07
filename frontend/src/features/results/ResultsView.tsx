import { useMemo, useState } from "react";
import { Button } from "../../components/Button";
import { LevelBadge } from "../../components/LevelBadge";
import type { Analysis, FileInfo, Level } from "../../services/api";
import { LEVEL_LABEL, percent } from "../../services/format";
import { MatchDetail } from "./MatchDetail";

type Filter = "all" | Level;

interface Props {
  analysis: Analysis;
  onNew: () => void;
}

export function ResultsView({ analysis, onNew }: Props) {
  const result = analysis.result!;
  const files = useMemo(() => Object.fromEntries(analysis.files.map((f) => [f.id, f])) as Record<string, FileInfo>, [analysis.files]);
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

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold">Analiz sonuçları</h1>
          <p className="mt-1 text-sm text-ink-2">
            {analysis.files.length} dosya, {result.file_pairs.length} dosya çifti karşılaştırıldı. {result.matches.length} eşleşme,{" "}
            {result.groups.length} tekrar grubu bulundu.
          </p>
        </div>
        <Button variant="secondary" onClick={onNew}>
          Yeni analiz
        </Button>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <section className="rounded-lg border border-line bg-surface" aria-label="Dosyalar">
          <h2 className="border-b border-line px-4 py-2.5 text-sm font-medium">Dosyalar</h2>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-ink-3">
                <th className="px-4 py-2 font-normal">Dosya</th>
                <th className="px-4 py-2 text-right font-normal">Sayfa</th>
                <th className="px-4 py-2 text-right font-normal">Soru</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {analysis.files.map((f) => (
                <tr key={f.id}>
                  <td className="max-w-0 truncate px-4 py-2" title={f.name}>
                    {f.name}
                  </td>
                  <td className="px-4 py-2 text-right tabular-nums">{f.pages}</td>
                  <td className={`px-4 py-2 text-right tabular-nums ${f.question_count === 0 ? "text-danger" : ""}`}>{f.question_count ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section className="rounded-lg border border-line bg-surface" aria-label="Dosya çiftleri">
          <h2 className="border-b border-line px-4 py-2.5 text-sm font-medium">Dosya çiftleri</h2>
          <ul className="divide-y divide-line text-sm">
            {result.file_pairs.map((p) => (
              <li key={p.file_a + p.file_b} className="flex items-center justify-between gap-3 px-4 py-2">
                <span className="min-w-0 truncate">
                  {files[p.file_a]?.name} <span className="text-ink-3">↔</span> {files[p.file_b]?.name}
                </span>
                <span className={`shrink-0 tabular-nums ${p.match_count ? "font-medium text-ink" : "text-ink-3"}`}>{p.match_count} eşleşme</span>
              </li>
            ))}
          </ul>
        </section>
      </div>

      {(warnings.length > 0 || infos.length > 0) && (
        <section className="mt-4 rounded-lg border border-possible/30 bg-warn-soft px-4 py-3 text-sm" aria-label="Analiz uyarıları">
          <div className="flex items-center justify-between gap-4">
            <p className="font-medium text-possible">
              {warnings.length > 0
                ? `${warnings.length} uyarı: bazı içerikler ayrıştırılamamış ve analiz dışında kalmış olabilir.`
                : `${infos.length} bilgi notu`}
            </p>
            <button type="button" className="text-xs text-ink-2 underline underline-offset-2" onClick={() => setShowInfo(!showInfo)} aria-expanded={showInfo}>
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

      <section className="mt-6" aria-label="Eşleşmeler">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-semibold">Eşleşmeler</h2>
          <div className="inline-flex rounded-md border border-line bg-surface p-0.5" role="tablist" aria-label="Seviyeye göre filtrele">
            {filters.map((f) => (
              <button
                key={f}
                type="button"
                role="tab"
                aria-selected={filter === f}
                onClick={() => setFilter(f)}
                className={`rounded px-3 py-1 text-xs font-medium ${filter === f ? "bg-accent text-white" : "text-ink-2 hover:text-ink"}`}
              >
                {f === "all" ? "Tümü" : LEVEL_LABEL[f]} <span className="tabular-nums opacity-75">{counts[f] ?? 0}</span>
              </button>
            ))}
          </div>
        </div>

        {visible.length === 0 ? (
          <div className="mt-3 rounded-lg border border-line bg-surface px-5 py-10 text-center text-sm text-ink-2">
            {result.matches.length === 0
              ? "Rapor eşiğinin üzerinde tekrar eden soru bulunamadı."
              : "Bu seviyede eşleşme yok."}
          </div>
        ) : (
          <div className="mt-3 overflow-x-auto rounded-lg border border-line bg-surface">
            <table className="w-full min-w-[760px] table-fixed text-sm">
              <colgroup>
                <col className="w-[132px]" />
                <col />
                <col />
                <col className="w-[64px]" />
                <col className="w-[64px]" />
                <col className="w-[180px]" />
              </colgroup>
              <thead>
                <tr className="border-b border-line text-left text-xs text-ink-3">
                  <th className="px-4 py-2.5 font-normal">Skor</th>
                  <th className="px-4 py-2.5 font-normal">Dosya A</th>
                  <th className="px-4 py-2.5 font-normal">Dosya B</th>
                  <th className="px-4 py-2.5 text-right font-normal">Kök</th>
                  <th className="px-4 py-2.5 text-right font-normal">Şık</th>
                  <th className="px-4 py-2.5 font-normal">Not</th>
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
                    className="cursor-pointer align-top hover:bg-canvas focus-visible:bg-canvas"
                    aria-label={`Eşleşme ayrıntısı: ${percent(m.score)}`}
                  >
                    <td className="px-4 py-3">
                      <div className="text-base font-semibold tabular-nums">{percent(m.score)}</div>
                      <div className="mt-1">
                        <LevelBadge level={m.level} />
                      </div>
                    </td>
                    <td className="max-w-0 px-4 py-3">
                      <p className="truncate font-medium" title={files[m.question_a.file_id]?.name}>
                        {files[m.question_a.file_id]?.name}
                      </p>
                      <p className="text-xs text-ink-2">
                        Sayfa {m.question_a.page_start} · Soru {m.question_a.number}
                      </p>
                      <p className="mt-1 line-clamp-2 text-xs text-ink-3">{m.question_a.stem}</p>
                    </td>
                    <td className="max-w-0 px-4 py-3">
                      <p className="truncate font-medium" title={files[m.question_b.file_id]?.name}>
                        {files[m.question_b.file_id]?.name}
                      </p>
                      <p className="text-xs text-ink-2">
                        Sayfa {m.question_b.page_start} · Soru {m.question_b.number}
                      </p>
                      <p className="mt-1 line-clamp-2 text-xs text-ink-3">{m.question_b.stem}</p>
                    </td>
                    <td className="px-4 py-3 text-right tabular-nums">{percent(m.stem_score)}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{percent(m.options_score)}</td>
                    <td className="px-4 py-3 text-xs text-ink-2">
                      {m.notes.length ? m.notes.join(" ") : <span className="text-ink-3">—</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="mt-3 text-xs text-ink-3">
          Benzerlik skoru, iki sorunun metin olarak ne kadar örtüştüğünü gösterir; kesin hüküm değildir. Skor
          %{Math.round(result.thresholds.report * 100)} altındaki çiftler listelenmez. Eşikler ilk sürüm için başlangıç değerleridir.
        </p>
      </section>
    </div>
  );
}
