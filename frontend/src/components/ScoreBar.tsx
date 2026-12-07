import type { Level } from "../services/api";

const color: Record<Level, string> = {
  neredeyse_birebir: "bg-exact",
  guclu: "bg-strong",
  olasi: "bg-possible",
  dusuk: "bg-ink-3",
};

export function ScoreBar({ score, level, className = "" }: { score: number; level: Level; className?: string }) {
  return (
    <div className={`h-1 overflow-hidden rounded-full bg-line ${className}`} aria-hidden>
      <div className={`h-full ${color[level]}`} style={{ width: `${Math.round(score * 100)}%` }} />
    </div>
  );
}
