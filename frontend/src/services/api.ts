// Backend API istemcisi ve tipleri

export type Level = "neredeyse_birebir" | "guclu" | "olasi" | "dusuk";

export interface Segment {
  text: string;
  changed: boolean;
}

export interface OptionOut {
  label: string;
  text: string;
}

export interface QuestionOut {
  file_id: string;
  number: number;
  page_start: number;
  page_end: number;
  stem: string;
  options: OptionOut[];
  options_status: "parsed" | "none" | "partial";
  warnings: string[];
  context: string;
}

export interface OptionDiff {
  label_a: string;
  label_b: string;
  score: number;
  a: Segment[];
  b: Segment[];
}

export interface Match {
  id: string;
  group_id: number;
  level: Level;
  score: number;
  stem_score: number;
  options_score: number | null;
  option_order_changed: boolean;
  numeric_mismatch: boolean;
  numbers_a: string[];
  numbers_b: string[];
  notes: string[];
  question_a: QuestionOut;
  question_b: QuestionOut;
  diff: { stem_a: Segment[]; stem_b: Segment[]; options: OptionDiff[] };
}

export interface Issue {
  file_id: string;
  page: number;
  message: string;
  text: string;
  severity: "warning" | "info";
}

export interface FileInfo {
  id: string;
  name: string;
  pages: number;
  size: number;
  question_count: number | null;
  ocr_pages?: number;
}

export interface AnalysisResult {
  matches: Match[];
  issues: Issue[];
  file_pairs: { file_a: string; file_b: string; match_count: number }[];
  groups: { id: number; max_score: number; match_ids: string[] }[];
  thresholds: { report: number; levels: { min: number; level: Level }[] };
}

export interface Analysis {
  id: string;
  status: "queued" | "running" | "done" | "failed";
  stage: string;
  stage_label: string;
  stage_detail?: string;
  progress: number;
  error: string | null;
  files: FileInfo[];
  result: AnalysisResult | null;
}

export interface Limits {
  min_files: number;
  max_files: number;
  max_file_mb: number;
  max_pages: number;
}

export class ApiError extends Error {
  details: { file: string; message: string }[];
  constructor(message: string, details: { file: string; message: string }[] = []) {
    super(message);
    this.details = details;
  }
}

async function handle<T>(res: Response): Promise<T> {
  if (res.ok) return (await res.json()) as T;
  let body: { detail?: unknown; errors?: { file: string; message: string }[] } = {};
  try {
    body = await res.json();
  } catch {
    /* gövde yok */
  }
  const detail = typeof body.detail === "string" ? body.detail : "Sunucuya ulaşılamadı veya istek başarısız oldu.";
  throw new ApiError(detail, body.errors ?? []);
}

export async function fetchLimits(): Promise<Limits> {
  return handle<Limits>(await fetch("/api/limits"));
}

export async function createAnalysis(files: File[]): Promise<Analysis> {
  const form = new FormData();
  files.forEach((f) => form.append("files", f, f.name));
  let res: Response;
  try {
    res = await fetch("/api/analyses", { method: "POST", body: form });
  } catch {
    throw new ApiError("Sunucuya ulaşılamadı. Backend'in çalıştığından emin olun.");
  }
  return handle<Analysis>(res);
}

export async function getAnalysis(id: string): Promise<Analysis> {
  return handle<Analysis>(await fetch(`/api/analyses/${encodeURIComponent(id)}`));
}

export async function deleteAnalysis(id: string): Promise<void> {
  await fetch(`/api/analyses/${encodeURIComponent(id)}`, { method: "DELETE" });
}
