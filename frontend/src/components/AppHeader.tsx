export function AppHeader({ onHome }: { onHome?: () => void }) {
  return (
    <header className="border-b border-line bg-surface">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 sm:px-6">
        <button
          type="button"
          onClick={onHome}
          className="flex items-baseline gap-2 rounded text-left"
          aria-label="SameQ ana sayfa"
        >
          <span className="text-lg font-semibold tracking-tight text-ink">SameQ</span>
          <span className="hidden text-sm text-ink-3 sm:inline">Tekrar eden soru tespiti</span>
        </button>
        <span className="hidden text-xs text-ink-3 sm:inline">Yerel çalışma · dosyalar dışarı gönderilmez</span>
      </div>
    </header>
  );
}
