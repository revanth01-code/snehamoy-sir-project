import { useState } from "react";
import { EquationEditor } from "../components/equation_editor/EquationEditor";
import { DerivationViewer } from "../components/derivation_viewer/DerivationViewer";
import { PlotViewer } from "../components/plot_viewer/PlotViewer";

export function WorkspacePage() {
  const [latexInput, setLatexInput] = useState("");

  return (
    <main className="workspace-grid">
      <div className="workspace-column">
        <EquationEditor value={latexInput} onChange={setLatexInput} />
        <DerivationViewer />
      </div>
      <div className="workspace-column">
        <PlotViewer />
      </div>
    </main>
  );
}
