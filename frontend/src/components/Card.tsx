import type { ReactNode } from "react";

export function Card({ children, className = "", label }: { children: ReactNode; className?: string; label?: string }) {
  return (
    <section aria-label={label} className={`rounded-lg border border-line bg-surface shadow-[var(--shadow-card)] ${className}`}>
      {children}
    </section>
  );
}

export function CardHeader({ title, children, hint }: { title: string; hint?: string; children?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-3">
      <div>
        <h2 className="text-sm font-semibold text-ink">{title}</h2>
        {hint && <p className="text-xs text-ink-3">{hint}</p>}
      </div>
      {children}
    </div>
  );
}

export function PageHeader({ title, description, children, above }: { title: string; description?: ReactNode; children?: ReactNode; above?: ReactNode }) {
  return (
    <div className="border-b border-line bg-surface">
      <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
        {above}
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="min-w-0">
            <h1 className="text-xl font-semibold tracking-tight text-ink sm:text-2xl">{title}</h1>
            {description && <div className="mt-1.5 max-w-3xl text-sm leading-relaxed text-ink-2">{description}</div>}
          </div>
          {children}
        </div>
      </div>
    </div>
  );
}
