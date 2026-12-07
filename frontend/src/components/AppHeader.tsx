import { ShieldIcon } from "./Icons";

const STEPS = ["Dosyalar", "Analiz", "Sonuçlar"];

export function AppHeader({ onHome, step }: { onHome?: () => void; step: 1 | 2 | 3 }) {
  return (
    <header className="bg-chrome text-white">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
        <button type="button" onClick={onHome} className="flex items-center gap-2.5 rounded" aria-label="SameQ ana sayfa">
          <span className="flex h-7 w-7 items-center justify-center rounded-md bg-white/10 text-sm font-bold ring-1 ring-white/20">S</span>
          <span className="text-[15px] font-semibold tracking-tight">SameQ</span>
          <span className="hidden border-l border-white/20 pl-2.5 text-xs text-chrome-text md:inline">Tekrar eden soru tespiti</span>
        </button>

        <ol className="flex items-center gap-1 text-xs sm:gap-2" aria-label="Adımlar">
          {STEPS.map((s, i) => {
            const n = i + 1;
            const state = n < step ? "done" : n === step ? "current" : "todo";
            return (
              <li key={s} className="flex items-center gap-1 sm:gap-2" aria-current={state === "current" ? "step" : undefined}>
                {i > 0 && <span aria-hidden className="h-px w-3 bg-white/25 sm:w-6" />}
                <span
                  className={`flex h-5 w-5 items-center justify-center rounded-full text-[11px] font-semibold ${
                    state === "current" ? "bg-white text-chrome" : state === "done" ? "bg-white/25 text-white" : "text-chrome-text ring-1 ring-white/25"
                  }`}
                >
                  {n}
                </span>
                <span className={`hidden sm:inline ${state === "current" ? "font-medium text-white" : "text-chrome-text"}`}>{s}</span>
              </li>
            );
          })}
        </ol>

        <span className="hidden items-center gap-1.5 text-xs text-chrome-text lg:flex">
          <ShieldIcon className="h-3.5 w-3.5" />
          Yerel çalışır, dosyalar dışarı gönderilmez
        </span>
      </div>
    </header>
  );
}

export function AppFooter() {
  return (
    <footer className="mx-auto max-w-6xl px-4 py-8 text-xs text-ink-3 sm:px-6">
      SameQ 0.1 · Benzerlik skoru incelemeye yardımcı bir bulgudur, kesin hüküm değildir.
    </footer>
  );
}
