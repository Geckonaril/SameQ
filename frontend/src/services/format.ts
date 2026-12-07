import type { Level } from "./api";

export const LEVEL_LABEL: Record<Level, string> = {
  neredeyse_birebir: "Neredeyse birebir",
  guclu: "Güçlü benzerlik",
  olasi: "Olası benzerlik",
  dusuk: "Düşük benzerlik",
};

export function percent(score: number | null | undefined): string {
  if (score === null || score === undefined) return "—";
  return `%${Math.round(score * 100)}`;
}

export function fileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1).replace(".", ",")} MB`;
}

export function pageLabel(start: number, end: number): string {
  return start === end ? `Sayfa ${start}` : `Sayfa ${start}–${end}`;
}
