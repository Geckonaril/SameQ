import { useCallback, useState } from "react";
import { AppFooter, AppHeader } from "./components/AppHeader";
import { ProgressView } from "./features/progress/ProgressView";
import { ResultsView } from "./features/results/ResultsView";
import { UploadView } from "./features/upload/UploadView";
import { deleteAnalysis, type Analysis } from "./services/api";

type View = { name: "upload" } | { name: "progress"; analysis: Analysis } | { name: "results"; analysis: Analysis };

export default function App() {
  const [view, setView] = useState<View>({ name: "upload" });

  const reset = useCallback(() => {
    if (view.name !== "upload") deleteAnalysis(view.analysis.id).catch(() => undefined);
    setView({ name: "upload" });
  }, [view]);

  const onDone = useCallback((analysis: Analysis) => setView({ name: "results", analysis }), []);

  return (
    <div className="flex min-h-screen flex-col">
      <AppHeader onHome={reset} step={view.name === "upload" ? 1 : view.name === "progress" ? 2 : 3} />
      <main className="flex-1">
        {view.name === "upload" && <UploadView onStarted={(analysis) => setView({ name: "progress", analysis })} />}
        {view.name === "progress" && <ProgressView initial={view.analysis} onDone={onDone} onCancel={reset} />}
        {view.name === "results" && <ResultsView analysis={view.analysis} onNew={reset} />}
      </main>
      <AppFooter />
    </div>
  );
}
