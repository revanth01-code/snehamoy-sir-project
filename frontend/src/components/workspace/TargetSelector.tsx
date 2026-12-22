import { useEffect, useMemo, useState } from "react";
import { apiClient, ApiClientError } from "../../services/apiClient";
import type { EquationRecord, EquationStatusResponse } from "../../types/api";
import { KatexRenderer } from "../../utils/KatexRenderer";
import { EquationEditor } from "../equation_editor/EquationEditor";

export type TargetMode = "kb_equation" | "natural_language" | "custom_latex";

export interface TargetSelectionState {
  mode: TargetMode;
  equationId: string;
  naturalLanguageTarget: string;
  customLatexTarget: string;
}

interface TargetSelectorProps {
  equations: EquationRecord[];
  target: TargetSelectionState;
  onChange: (next: TargetSelectionState) => void;
}

export function TargetSelector({ equations, target, onChange }: TargetSelectorProps) {
  const [statusInfo, setStatusInfo] = useState<EquationStatusResponse | null>(null);
  const [statusLoading, setStatusLoading] = useState(false);
  const [statusError, setStatusError] = useState<string | null>(null);

  const sortedEquations = useMemo(() => {
    // Prioritize M1 equations first, then others clearly marked outside M1 scope
    return [...equations].sort((a, b) => {
      const aM1 = a.layer === "M1" ? 0 : 1;
      const bM1 = b.layer === "M1" ? 0 : 1;
      if (aM1 !== bM1) return aM1 - bM1;
      return a.id.localeCompare(b.id);
    });
  }, [equations]);

  const selectedEq = useMemo(
    () => equations.find((eq) => eq.id === target.equationId) ?? null,
    [equations, target.equationId],
  );

  useEffect(() => {
    if (target.mode !== "kb_equation" || !target.equationId) {
      setStatusInfo(null);
      setStatusError(null);
      return;
    }

    const controller = new AbortController();
    setStatusLoading(true);
    setStatusError(null);

    apiClient
      .getEquationStatus(target.equationId, { signal: controller.signal })
      .then((res) => {
        setStatusInfo(res);
        setStatusLoading(false);
      })
      .catch((err) => {
        if (err instanceof ApiClientError && err.status === 0 && controller.signal.aborted) {
          return;
        }
        setStatusError(
          err instanceof Error ? err.message : "Failed to inspect target equation status.",
        );
        setStatusLoading(false);
      });

    return () => controller.abort();
  }, [target.mode, target.equationId]);

  return (
    <div className="target-selector">
      <div className="section-sub-header">
        <div>
          <h3>Target Equation / Derivation Goal</h3>
          <p className="muted-small">
            Prioritize Medium 1 (M1) targets such as Eqs. (6)–(7), (9)–(12), or (18). Availability
            is determined dynamically from backend verification &amp; correction metadata.
          </p>
        </div>
      </div>

      <div className="tab-pills" role="tablist" aria-label="Target selection mode">
        <button
          type="button"
          role="tab"
          aria-selected={target.mode === "kb_equation"}
          className={`btn btn-xs ${target.mode === "kb_equation" ? "btn-primary" : "btn-outline"}`}
          onClick={() => onChange({ ...target, mode: "kb_equation" })}
        >
          Paper Equation
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={target.mode === "natural_language"}
          className={`btn btn-xs ${
            target.mode === "natural_language" ? "btn-primary" : "btn-outline"
          }`}
          onClick={() => onChange({ ...target, mode: "natural_language" })}
        >
          Natural Language Goal
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={target.mode === "custom_latex"}
          className={`btn btn-xs ${target.mode === "custom_latex" ? "btn-primary" : "btn-outline"}`}
          onClick={() => onChange({ ...target, mode: "custom_latex" })}
        >
          Custom Target LaTeX
        </button>
      </div>

      {target.mode === "kb_equation" && (
        <div className="target-kb-box">
          <select
            className="select-input full-width"
            aria-label="Select target equation"
            value={target.equationId}
            onChange={(e) => onChange({ ...target, equationId: e.target.value })}
          >
            <option value="">-- Select a target equation --</option>
            {sortedEquations.map((eq) => {
              const scopeLabel = eq.layer === "M1" ? "M1" : `${eq.layer ?? "Other"} - Unavailable`;
              return (
                <option key={eq.id} value={eq.id}>
                  [{scopeLabel}] Eq. {eq.original_equation_number} ({eq.id}) — {eq.description.slice(0, 72)}
                </option>
              );
            })}
          </select>

          {selectedEq && (
            <div className="math-scroll-box">
              <KatexRenderer latex={selectedEq.computational_latex ?? selectedEq.latex} displayMode />
            </div>
          )}

          {statusLoading && <p className="muted-small">Checking backend target availability...</p>}
          {statusError && (
            <div className="alert alert-error compact-alert">{statusError}</div>
          )}
          {statusInfo && (
            <div
              className={`alert compact-alert ${
                statusInfo.executable
                  ? "alert-success"
                  : !statusInfo.in_m1_scope
                    ? "alert-neutral"
                    : "alert-warning"
              }`}
            >
              <strong>
                {statusInfo.executable
                  ? "Target Verified & Eligible (M1):"
                  : !statusInfo.in_m1_scope
                    ? "Unavailable in M1 Prototype:"
                    : "Target Blocked by Correction Status:"}
              </strong>{" "}
              {statusInfo.reason}
            </div>
          )}
        </div>
      )}

      {target.mode === "natural_language" && (
        <textarea
          className="text-area"
          rows={2}
          aria-label="Describe target equation in natural language"
          placeholder="e.g. Derive the governing equations of motion (6) and (7) for the upper nonlocal graded layer M1..."
          value={target.naturalLanguageTarget}
          onChange={(e) => onChange({ ...target, naturalLanguageTarget: e.target.value })}
        />
      )}

      {target.mode === "custom_latex" && (
        <EquationEditor
          value={target.customLatexTarget}
          onChange={(val) => onChange({ ...target, customLatexTarget: val })}
          label="Custom target equation"
          compact
        />
      )}
    </div>
  );
}
