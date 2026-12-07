import { useEffect, useRef, useState } from "react";
import { Button } from "../../components/Button";
import { Card, CardHeader, PageHeader } from "../../components/Card";
import { AlertIcon, FileIcon, ShieldIcon, UploadIcon, XIcon } from "../../components/Icons";
import { ApiError, createAnalysis, fetchLimits, type Analysis, type Limits } from "../../services/api";
import { fileSize } from "../../services/format";

const DEFAULT_LIMITS: Limits = { min_files: 2, max_files: 5, max_file_mb: 30, max_pages: 100 };

interface Props {
  onStarted: (analysis: Analysis) => void;
}

export function UploadView({ onStarted }: Props) {
  const [limits, setLimits] = useState<Limits>(DEFAULT_LIMITS);
  const [files, setFiles] = useState<File[]>([]);
  const [localErrors, setLocalErrors] = useState<string[]>([]);
  const [serverError, setServerError] = useState<ApiError | null>(null);
  const [dragging, setDragging] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    fetchLimits().then(setLimits).catch(() => undefined);
  }, []);

  function addFiles(list: FileList | File[]) {
    const errors: string[] = [];
    const next = [...files];
    for (const f of Array.from(list)) {
      const isPdf = f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf");
      if (!isPdf) {
        errors.push(`${f.name}: yalnızca PDF dosyaları kabul edilir.`);
        continue;
      }
      if (f.size > limits.max_file_mb * 1024 * 1024) {
        errors.push(`${f.name}: dosya ${limits.max_file_mb} MB sınırını aşıyor.`);
        continue;
      }
      if (next.some((x) => x.name === f.name && x.size === f.size)) continue;
      if (next.length >= limits.max_files) {
        errors.push(`En fazla ${limits.max_files} dosya seçebilirsiniz.`);
        break;
      }
      next.push(f);
    }
    setFiles(next);
    setLocalErrors(errors);
    setServerError(null);
  }

  function removeFile(index: number) {
    setFiles(files.filter((_, i) => i !== index));
    setLocalErrors([]);
    setServerError(null);
  }

  async function start() {
    setSubmitting(true);
    setServerError(null);
    try {
      onStarted(await createAnalysis(files));
    } catch (e) {
      setServerError(e instanceof ApiError ? e : new ApiError("Beklenmeyen bir hata oluştu."));
    } finally {
      setSubmitting(false);
    }
  }

  const ready = files.length >= limits.min_files && files.length <= limits.max_files;
  const pairCount = (files.length * (files.length - 1)) / 2;

  return (
    <>
      <PageHeader
        title="Yeni analiz"
        description={
          <>
            {limits.min_files}–{limits.max_files} PDF sınav dosyası yükleyin. SameQ her dosya çiftindeki soruları karşılaştırır ve boşluk, satır
            sonu ya da küçük yazım farkları dışında aynı olan soruları listeler.
          </>
        }
      />

      <div className="mx-auto grid max-w-6xl grid-cols-1 gap-6 px-4 py-6 sm:px-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <Card label="Sınav dosyaları">
          <CardHeader title="Sınav dosyaları" hint={`${files.length} / ${limits.max_files} dosya seçildi`}>
            {files.length >= 2 && (
              <span className="rounded-full bg-accent-soft px-2.5 py-0.5 text-xs font-medium text-accent">{pairCount} dosya çifti karşılaştırılacak</span>
            )}
          </CardHeader>

          <div className="p-5">
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragging(false);
                addFiles(e.dataTransfer.files);
              }}
              className={`flex flex-col items-center rounded-md border-2 border-dashed px-6 py-9 text-center transition-colors ${
                dragging ? "border-accent bg-accent-soft" : "border-line-strong bg-subtle"
              }`}
            >
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-surface text-accent shadow-[var(--shadow-card)] ring-1 ring-line">
                <UploadIcon className="h-5 w-5" />
              </span>
              <p className="mt-3 text-sm font-medium text-ink">PDF dosyalarını buraya sürükleyin</p>
              <p className="mt-0.5 text-xs text-ink-3">ya da bilgisayarınızdan seçin</p>
              <Button variant="secondary" className="mt-4" onClick={() => inputRef.current?.click()}>
                Dosya seç
              </Button>
              <input
                ref={inputRef}
                type="file"
                accept="application/pdf,.pdf"
                multiple
                className="sr-only"
                aria-label="PDF dosyası seç"
                onChange={(e) => {
                  if (e.target.files) addFiles(e.target.files);
                  e.target.value = "";
                }}
              />
            </div>

            {localErrors.length > 0 && (
              <ul className="mt-4 space-y-1 rounded-md border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger" role="alert">
                {localErrors.map((e) => (
                  <li key={e} className="flex gap-2">
                    <AlertIcon className="mt-0.5 h-4 w-4 shrink-0" />
                    {e}
                  </li>
                ))}
              </ul>
            )}

            {files.length > 0 && (
              <ul className="mt-4 divide-y divide-line rounded-md border border-line" aria-label="Seçilen dosyalar">
                {files.map((f, i) => (
                  <li key={`${f.name}-${f.size}`} className="flex items-center gap-3 px-3 py-2.5">
                    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded bg-danger-soft text-danger">
                      <FileIcon className="h-4 w-4" />
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium text-ink">{f.name}</p>
                      <p className="text-xs text-ink-3">PDF · {fileSize(f.size)}</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => removeFile(i)}
                      className="rounded p-1.5 text-ink-3 hover:bg-canvas hover:text-ink"
                      aria-label={`${f.name} dosyasını kaldır`}
                    >
                      <XIcon className="h-4 w-4" />
                    </button>
                  </li>
                ))}
              </ul>
            )}

            {serverError && (
              <div className="mt-4 rounded-md border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger" role="alert">
                <p className="font-medium">{serverError.message}</p>
                {serverError.details.length > 0 && (
                  <ul className="mt-1 space-y-0.5">
                    {serverError.details.map((d) => (
                      <li key={d.file + d.message}>
                        <span className="font-medium">{d.file}:</span> {d.message}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 rounded-b-lg border-t border-line bg-subtle px-5 py-3">
            <span className="text-xs text-ink-3">{ready ? "Analize hazır." : `Başlamak için en az ${limits.min_files} PDF seçin.`}</span>
            <Button onClick={start} disabled={!ready || submitting}>
              {submitting ? "Yükleniyor…" : "Analizi başlat"}
            </Button>
          </div>
        </Card>

        <div className="space-y-6">
          <Card label="Nasıl çalışır">
            <CardHeader title="Nasıl çalışır" />
            <ol className="space-y-3 px-5 py-4 text-sm text-ink-2">
              {[
                ["Sorular ayrıştırılır", "Her PDF'deki soru numaraları, soru kökleri ve şıklar ayrı ayrı çıkarılır."],
                ["Çiftler karşılaştırılır", "Her dosyadaki sorular diğer dosyalardaki sorularla karşılaştırılır. Şık sırası önemsenmez."],
                ["Bulgular listelenir", "Eşleşmeler skorlarıyla listelenir. Farklı kelimeler yan yana görünümde vurgulanır."],
              ].map(([t, d], i) => (
                <li key={t} className="flex gap-3">
                  <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-accent-soft text-[11px] font-semibold text-accent">{i + 1}</span>
                  <div>
                    <p className="font-medium text-ink">{t}</p>
                    <p className="text-xs leading-relaxed">{d}</p>
                  </div>
                </li>
              ))}
            </ol>
          </Card>

          <Card label="Sınırlar">
            <CardHeader title="Sınırlar" />
            <dl className="divide-y divide-line px-5 text-sm">
              {[
                ["Dosya sayısı", `${limits.min_files}–${limits.max_files} PDF`],
                ["Dosya boyutu", `en fazla ${limits.max_file_mb} MB`],
                ["Sayfa sayısı", `en fazla ${limits.max_pages}`],
                ["PDF türü", "metinli veya taranmış (OCR)"],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between gap-4 py-2">
                  <dt className="text-ink-3">{k}</dt>
                  <dd className="text-right font-medium text-ink">{v}</dd>
                </div>
              ))}
            </dl>
            <p className="flex gap-2 rounded-b-lg border-t border-line bg-subtle px-5 py-3 text-xs text-ink-2">
              <ShieldIcon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent" />
              Dosyalar bilgisayarınızdan çıkmaz ve analiz bitince bellekten silinir.
            </p>
          </Card>
        </div>
      </div>
    </>
  );
}
