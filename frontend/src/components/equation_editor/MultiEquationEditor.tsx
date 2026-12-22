import { EquationEditor } from "./EquationEditor";

export interface WorkspaceEquationItem {
  localId: string;
  expression: string;
  inputFormat: "latex" | "plain";
  sourceLabel?: string;
}

interface MultiEquationEditorProps {
  equations: WorkspaceEquationItem[];
  onChange: (next: WorkspaceEquationItem[]) => void;
}

export function MultiEquationEditor({
  equations,
  onChange,
}: MultiEquationEditorProps) {
  const handleAdd = () => {
    onChange([
      ...equations,
      {
        localId: `eq_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
        expression: "",
        inputFormat: "latex",
      },
    ]);
  };

  const handleUpdate = (localId: string, expression: string) => {
    onChange(
      equations.map((eq) => (eq.localId === localId ? { ...eq, expression } : eq)),
    );
  };

  const handleFormatChange = (localId: string, inputFormat: "latex" | "plain") => {
    onChange(
      equations.map((eq) => (eq.localId === localId ? { ...eq, inputFormat } : eq)),
    );
  };

  const handleRemove = (localId: string) => {
    onChange(equations.filter((eq) => eq.localId !== localId));
  };

  const handleMove = (index: number, direction: -1 | 1) => {
    const target = index + direction;
    if (target < 0 || target >= equations.length) return;
    const copy = [...equations];
    const [moved] = copy.splice(index, 1);
    copy.splice(target, 0, moved);
    onChange(copy);
  };

  return (
    <div className="multi-eq-container">
      <div className="section-sub-header">
        <div>
          <h3>Input Mathematical Equations</h3>
          <p className="muted-small">
            Add, edit, or reorder equations. Parseable syntax is checked against the backend scope
            and knowledge base before execution.
          </p>
        </div>
        <button type="button" className="btn btn-secondary btn-sm" onClick={handleAdd}>
          + Add Equation
        </button>
      </div>

      {equations.length === 0 ? (
        <div className="empty-state">
          No input equations yet. Click &ldquo;+ Add Equation&rdquo; or insert one from the Equation Library.
        </div>
      ) : (
        <div className="eq-item-list">
          {equations.map((eq, idx) => (
            <div key={eq.localId} className="eq-item-card">
              <div className="eq-item-header">
                <div className="eq-item-title">
                  <span className="eq-number-badge">Input #{idx + 1}</span>
                  {eq.sourceLabel && (
                    <span className="badge badge-info">{eq.sourceLabel}</span>
                  )}
                </div>
                <div className="eq-item-controls">
                  <select
                    className="select-xs"
                    aria-label={`Input ${idx + 1} format`}
                    value={eq.inputFormat}
                    onChange={(e) =>
                      handleFormatChange(eq.localId, e.target.value as "latex" | "plain")
                    }
                  >
                    <option value="latex">LaTeX</option>
                    <option value="plain">Plain</option>
                  </select>
                  <button
                    type="button"
                    className="btn btn-ghost btn-xs"
                    disabled={idx === 0}
                    onClick={() => handleMove(idx, -1)}
                    aria-label={`Move equation ${idx + 1} up`}
                  >
                    ↑
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost btn-xs"
                    disabled={idx === equations.length - 1}
                    onClick={() => handleMove(idx, 1)}
                    aria-label={`Move equation ${idx + 1} down`}
                  >
                    ↓
                  </button>
                  <button
                    type="button"
                    className="btn btn-danger-ghost btn-xs"
                    onClick={() => handleRemove(eq.localId)}
                    aria-label={`Remove equation ${idx + 1}`}
                  >
                    Remove
                  </button>
                </div>
              </div>

              <EquationEditor
                value={eq.expression}
                onChange={(val) => handleUpdate(eq.localId, val)}
                label={`Input equation ${idx + 1}`}
                compact
              />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
