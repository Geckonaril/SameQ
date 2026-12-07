import { useEffect, useRef, useState } from "react";
import { Button } from "../../components/Button";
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
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6 sm:py-14">
      <h1 className="text-2xl font-semibold tracking-tight sm:text-[28px]">Sınavlar arasında tekrar eden soruları bulun</h1>
      <p className="mt-2 max-w-2xl text-[15px] leading-relaxed text-ink-2">
        {limits.min_files}–{limits.max_files} PDF sınav dosyası yükleyin. SameQ her dosya çiftindeki soruları karşılaştırır ve
        boşluk, satır sonu ya da küçük yazım farkları dışında aynı olan soruları skorlarıyla listeler. Konu veya soru tipi
        benzerliği aranmaz.
      </p>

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
        className={`mt-8 rounded-lg border border-dashed px-6 py-10 text-center transition-colors ${
          dragging ? "border-accent bg-accent-soft" : "border-line-strong bg-surface"
        }`}
      >
        <p className="text-sm text-ink-2">PDF dosyalarını buraya sürükleyin</p>
        <p className="my-2 text-xs text-ink-3">veya</p>
        <Button variant="secondary" onClick={() => inputRef.current?.click()}>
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
        <p className="mt-4 text-xs text-ink-3">
          Dosya başına en fazla {limits.max_file_mb} MB ve {limits.max_pages} sayfa. Metni seçilebilir PDF'ler desteklenir;
          taranmış PDF'ler (OCR) bu sürümde desteklenmez.
        </p>
      </div>

      {localErrors.length > 0 && (
        <ul className="mt-4 space-y-1 rounded-md border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger" role="alert">
          {localErrors.map((e) => (
            <li key={e}>{e}</li>
          ))}
        </ul>
      )}

      {files.length > 0 && (
        <section className="mt-6" aria-label="Seçilen dosyalar">
          <div className="flex items-baseline justify-between">
            <h2 className="text-sm font-medium text-ink">
              Seçilen dosyalar <span className="text-ink-3">({files.length}/{limits.max_files})</span>
            </h2>
            {files.length >= 2 && <span className="text-xs text-ink-3">{pairCount} dosya çifti karşılaştırılacak</span>}
          </div>
          <ul className="mt-2 divide-y divide-line rounded-md border border-line bg-surface">
            {files.map((f, i) => (
              <li key={`${f.name}-${f.size}`} className="flex items-center justify-between gap-4 px-4 py-2.5">
                <div className="min-w-0">
                  <p className="truncate text-sm text-ink">{f.name}</p>
                  <p className="text-xs text-ink-3">{fileSize(f.size)}</p>
                </div>
                <Button variant="ghost" className="h-8 px-2 text-xs" onClick={() => removeFile(i)} aria-label={`${f.name} dosyasını kaldır`}>
                  Kaldır
                </Button>
              </li>
            ))}
          </ul>
        </section>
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

      <div className="mt-6 flex items-center gap-4">
        <Button onClick={start} disabled={!ready || submitting}>
          {submitting ? "Yükleniyor…" : "Analizi başlat"}
        </Button>
        {!ready && <span className="text-sm text-ink-3">Başlamak için en az {limits.min_files} PDF seçin.</span>}
      </div>
    </div>
  );
}
