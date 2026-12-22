import { useState } from "react";
import type { ParameterInputPayload } from "../../types/api";

export interface UserParameterEntry {
  symbol: string;
  data: ParameterInputPayload;
}

interface ParameterAssumptionEditorProps {
  parameters: UserParameterEntry[];
  onParametersChange: (next: UserParameterEntry[]) => void;
  assumptions: string[];
  onAssumptionsChange: (next: string[]) => void;
}

export function ParameterAssumptionEditor({
  parameters,
  onParametersChange,
  assumptions,
  onAssumptionsChange,
}: ParameterAssumptionEditorProps) {
  const [newAssumption, setNewAssumption] = useState("");

  const handleAddParam = () => {
    onParametersChange([
      ...parameters,
      {
        symbol: "",
        data: {
          value: null,
          unit: "",
          layer: "M1",
          symbolic: true,
          source: "user_supplied",
        },
      },
    ]);
  };

  const handleUpdateParam = (
    idx: number,
    patch: Partial<UserParameterEntry> | { dataPatch: Partial<ParameterInputPayload> },
  ) => {
    onParametersChange(
      parameters.map((entry, i) => {
        if (i !== idx) return entry;
        if ("dataPatch" in patch) {
          return { ...entry, data: { ...entry.data, ...patch.dataPatch } };
        }
        return { ...entry, ...patch };
      }),
    );
  };

  const handleRemoveParam = (idx: number) => {
    onParametersChange(parameters.filter((_, i) => i !== idx));
  };

  const handleAddAssumption = () => {
    const trimmed = newAssumption.trim();
    if (!trimmed) return;
    if (!assumptions.includes(trimmed)) {
      onAssumptionsChange([...assumptions, trimmed]);
    }
    setNewAssumption("");
  };

  return (
    <div className="param-assumption-grid">
      <div className="sub-panel">
        <div className="section-sub-header">
          <div>
            <h3>Parameters (Optional / User-Supplied)</h3>
            <p className="muted-small">
              Missing parameters are never defaulted to zero. Leave numeric value blank if symbolic.
            </p>
          </div>
          <button type="button" className="btn btn-secondary btn-xs" onClick={handleAddParam}>
            + Add Parameter
          </button>
        </div>

        {parameters.length === 0 ? (
          <p className="muted-small">No user parameters added yet.</p>
        ) : (
          <div className="param-list">
            {parameters.map((param, idx) => (
              <div key={idx} className="param-row">
                <input
                  type="text"
                  className="text-input input-sm"
                  placeholder="Symbol (e.g. a, k, rho_1)"
                  aria-label={`Parameter ${idx + 1} symbol`}
                  value={param.symbol}
                  onChange={(e) => handleUpdateParam(idx, { symbol: e.target.value })}
                />
                <input
                  type="text"
                  className="text-input input-sm"
                  placeholder={param.data.symbolic ? "Symbolic" : "Numeric value"}
                  aria-label={`Parameter ${idx + 1} value`}
                  disabled={param.data.symbolic}
                  value={param.data.value === null ? "" : String(param.data.value)}
                  onChange={(e) => {
                    const raw = e.target.value.trim();
                    const num = raw === "" ? null : Number(raw);
                    handleUpdateParam(idx, {
                      dataPatch: { value: raw !== "" && !Number.isNaN(num) ? num : raw || null },
                    });
                  }}
                />
                <input
                  type="text"
                  className="text-input input-sm"
                  placeholder="Unit (e.g. Pa, m^-1)"
                  aria-label={`Parameter ${idx + 1} unit`}
                  value={param.data.unit ?? ""}
                  onChange={(e) =>
                    handleUpdateParam(idx, { dataPatch: { unit: e.target.value || null } })
                  }
                />
                <select
                  className="select-xs"
                  aria-label={`Parameter ${idx + 1} layer`}
                  value={param.data.layer ?? "M1"}
                  onChange={(e) =>
                    handleUpdateParam(idx, { dataPatch: { layer: e.target.value } })
                  }
                >
                  <option value="M1">M1</option>
                  <option value="shared">shared</option>
                  <option value="M2">M2</option>
                </select>
                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={param.data.symbolic}
                    onChange={(e) =>
                      handleUpdateParam(idx, {
                        dataPatch: {
                          symbolic: e.target.checked,
                          value: e.target.checked ? null : param.data.value,
                        },
                      })
                    }
                  />
                  <span>Symbolic</span>
                </label>
                <button
                  type="button"
                  className="btn btn-danger-ghost btn-xs"
                  onClick={() => handleRemoveParam(idx)}
                >
                  ×
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="sub-panel">
        <div className="section-sub-header">
          <div>
            <h3>Mathematical Assumptions</h3>
            <p className="muted-small">
              Explicitly declare active assumptions (e.g. ASSUMP_001).
            </p>
          </div>
        </div>
        <div className="inline-input-row">
          <input
            type="text"
            className="text-input input-sm"
            placeholder="Assumption ID or statement (e.g. ASSUMP_001)"
            aria-label="Add mathematical assumption"
            value={newAssumption}
            onChange={(e) => setNewAssumption(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                handleAddAssumption();
              }
            }}
          />
          <button type="button" className="btn btn-secondary btn-xs" onClick={handleAddAssumption}>
            Add
          </button>
        </div>

        {assumptions.length > 0 && (
          <div className="chip-row">
            {assumptions.map((a) => (
              <span key={a} className="assumption-chip">
                {a}
                <button
                  type="button"
                  className="chip-remove"
                  aria-label={`Remove assumption ${a}`}
                  onClick={() => onAssumptionsChange(assumptions.filter((x) => x !== a))}
                >
                  ×
                </button>
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
