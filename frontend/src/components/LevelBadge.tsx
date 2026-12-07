import type { Level } from "../services/api";
import { LEVEL_LABEL } from "../services/format";

const tone: Record<Level, string> = {
  neredeyse_birebir: "text-exact border-exact/30 bg-accent-soft",
  guclu: "text-strong border-strong/30 bg-[#ebf3ee]",
  olasi: "text-possible border-possible/30 bg-warn-soft",
  dusuk: "text-ink-3 border-line bg-canvas",
};

export function LevelBadge({ level }: { level: Level }) {
  return (
    <span className={`inline-flex items-center rounded border px-1.5 py-0.5 text-xs font-medium whitespace-nowrap ${tone[level]}`}>
      {LEVEL_LABEL[level]}
    </span>
  );
}
