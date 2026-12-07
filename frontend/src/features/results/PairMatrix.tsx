import type { AnalysisResult, FileInfo } from "../../services/api";

// Dosya çiftlerindeki eşleşme sayılarını üst üçgen matris olarak gösterir.
export function PairMatrix({ files, pairs }: { files: FileInfo[]; pairs: AnalysisResult["file_pairs"] }) {
  const count = new Map<string, number>();
  for (const p of pairs) count.set(`${p.file_a}|${p.file_b}`, p.match_count);
  const max = Math.max(1, ...pairs.map((p) => p.match_count));
  const get = (a: string, b: string) => count.get(`${a}|${b}`) ?? count.get(`${b}|${a}`);

  return (
    <div className="overflow-x-auto px-5 py-4">
      <table className="text-xs">
        <thead>
          <tr>
            <th className="sr-only">Dosya</th>
            {files.map((f, j) => (
              <th key={f.id} scope="col" className="w-11 pb-1.5 text-center font-medium text-ink-3" title={f.name}>
                D{j + 1}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {files.map((fa, i) => (
            <tr key={fa.id}>
              <th scope="row" className="max-w-[180px] truncate pr-3 text-left font-normal text-ink-2" title={fa.name}>
                <span className="mr-1.5 font-medium text-ink-3">D{i + 1}</span>
                {fa.name}
              </th>
              {files.map((fb, j) => {
                if (j <= i) return <td key={fb.id} className="p-0.5"><div className="h-9 w-10" /></td>;
                const n = get(fa.id, fb.id) ?? 0;
                const alpha = n === 0 ? 0 : 0.18 + 0.82 * (n / max);
                return (
                  <td key={fb.id} className="p-0.5">
                    <div
                      className={`flex h-9 w-10 items-center justify-center rounded text-[13px] font-semibold tabular-nums ${
                        n === 0 ? "bg-subtle text-ink-3 ring-1 ring-line ring-inset" : alpha > 0.55 ? "text-white" : "text-accent"
                      }`}
                      style={n ? { backgroundColor: `rgba(15, 76, 92, ${alpha})` } : undefined}
                      title={`${fa.name} ↔ ${fb.name}: ${n} eşleşme`}
                    >
                      {n}
                    </div>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
