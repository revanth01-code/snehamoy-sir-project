import { useState } from "react";
import type { DerivationResultContract } from "../../types/api";
import { KatexRenderer } from "../../utils/KatexRenderer";

interface DerivationViewerProps {
  result: DerivationResultContract | null;
  devFixturesEnabled: boolean;
  onLoadDevFixture: () => void;
  onClearFixture: () => void;
}

export function DerivationViewer({
  result,
  devFixturesEnabled,
  onLoadDevFixture,
  onClearFixture,
}: DerivationViewerProps) {
  const [expandedSteps, setExpandedSteps] = useState<Record<number, boolean>>({ 1: true });
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const handleCopy = async (key: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(key);
      window.setTimeout(() => setCopiedKey(null), 1500);
    } catch {
      // Clipboard API unavailable in non-secure/headless test environments
    }
  };

  const toggleStep = (idx: number) => {
    setExpandedSteps((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  return (
    <section className="panel" aria-label="Mathematical Derivation Results">
      <div className="panel-header-row">
        <div>
          <h2>Derivation Results &amp; Verification</h2>
          <p className="panel-subtitle">
            Structured symbolic derivation trace, domain restrictions, and verification checks.
          </p>
        </div>
        {devFixturesEnabled && (
          <div className="inline-actions">
            {result?.is_development_fixture ? (
              <button type="button" className="btn btn-ghost btn-xs" onClick={onClearFixture}>
                Clear Dev Fixture
              </button>
            ) : (
              <button type="button" className="btn btn-outline btn-xs" onClick={onLoadDevFixture}>
                Load Dev Fixture (Non-Production)
              </button>
            )}
          </div>
        )}
      </div>

      {!result ? (
        <div className="placeholder-box">
          <p>
            <strong>Derivation Execution Service Not Yet Connected:</strong> Backend Phase 4.1
            symbolic primitives are ready, while Member 1 &amp; Member 2 derivation planning and
            execution endpoints (<code>POST /api/v1/problems/derive</code>) are still in progress.
          </p>
          <p className="muted-small">
            You can validate inputs, scope, and correction blockers using{" "}
            <strong>Analyze Input</strong> above.
          </p>
        </div>
      ) : (
        <div className="derivation-content">
          {result.is_development_fixture && (
            <div className="alert alert-warning" role="status">
              <strong>Development-Only UI Fixture (Non-Production):</strong> Displayed for UI
              contract verification only. Not produced by the live backend solver.
            </div>
          )}

          <div className="derivation-status-bar">
            <span
              className={`badge ${
                result.status === "completed"
                  ? "badge-success"
                  : result.status === "blocked"
                    ? "badge-danger"
                    : "badge-warning"
              }`}
            >
              Derivation Status: {result.status}
            </span>
            {result.target_equation_id && (
              <span className="mono-id">Target: {result.target_equation_id}</span>
            )}
          </div>

          {result.message && <p className="muted-text">{result.message}</p>}

          {result.blocking_corrections.length > 0 && (
            <div className="alert alert-danger" role="alert">
              <strong>Blocked by Corrections:</strong>
              <ul className="compact-list">
                {result.blocking_corrections.map((b, i) => (
                  <li key={i}>
                    {b.correction_id ?? b.affected_record_id}: {b.reason}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {result.initial_equations.length > 0 && (
            <div className="sub-block">
              <h4>Initial Input Equations</h4>
              {result.initial_equations.map((eq, i) => (
                <div key={i} className="eq-ref-box">
                  <div className="eq-ref-header">
                    <span>{eq.label}</span>
                    <button
                      type="button"
                      className="btn btn-ghost btn-xs"
                      onClick={() => void handleCopy(`init-${i}`, eq.latex)}
                    >
                      {copiedKey === `init-${i}` ? "Copied" : "Copy LaTeX"}
                    </button>
                  </div>
                  <div className="math-scroll-box">
                    <KatexRenderer latex={eq.latex} displayMode />
                  </div>
                </div>
              ))}
            </div>
          )}

          {result.supporting_equations.length > 0 && (
            <div className="sub-block">
              <h4>Retrieved Supporting Equations</h4>
              <ul className="compact-list">
                {result.supporting_equations.map((s) => (
                  <li key={s.id}>
                    <strong>{s.id}</strong> (Eq. {s.equation_number}
                    {s.source_page ? `, p. ${s.source_page}` : ""})
                  </li>
                ))}
              </ul>
            </div>
          )}

          {result.assumptions.length > 0 && (
            <div className="sub-block">
              <h4>Active Mathematical Assumptions</h4>
              <ul className="compact-list">
                {result.assumptions.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ul>
            </div>
          )}

          {result.steps.length > 0 && (
            <div className="sub-block">
              <h4>Ordered Derivation Steps ({result.steps.length})</h4>
              <div className="steps-list">
                {result.steps.map((step) => {
                  const open = Boolean(expandedSteps[step.step_index]);
                  return (
                    <div key={step.step_index} className="step-card">
                      <button
                        type="button"
                        className="step-toggle"
                        aria-expanded={open}
                        onClick={() => toggleStep(step.step_index)}
                      >
                        <span>
                          <strong>Step {step.step_index}:</strong>{" "}
                          <span className="badge badge-info">{step.operation}</span>{" "}
                          {step.description ?? ""}
                        </span>
                        <span>{open ? "▾" : "▸"}</span>
                      </button>

                      {open && (
                        <div className="step-body">
                          <div className="step-expr">
                            <span className="muted-small">Input:</span>
                            <div className="math-scroll-box">
                              <KatexRenderer latex={step.input_latex} displayMode />
                            </div>
                          </div>
                          <div className="step-expr">
                            <div className="eq-ref-header">
                              <span className="muted-small">Output:</span>
                              <button
                                type="button"
                                className="btn btn-ghost btn-xs"
                                onClick={() =>
                                  void handleCopy(`step-${step.step_index}`, step.output_latex)
                                }
                              >
                                {copiedKey === `step-${step.step_index}` ? "Copied" : "Copy LaTeX"}
                              </button>
                            </div>
                            <div className="math-scroll-box">
                              <KatexRenderer latex={step.output_latex} displayMode />
                            </div>
                          </div>
                          <div className="step-meta">
                            <span>
                              Sources: {step.source_equation_ids.join(", ") || "user_input"}
                            </span>
                            <span>Verification: {step.verification_status}</span>
                            {step.domain_restrictions.length > 0 && (
                              <span>
                                Domain restrictions: {step.domain_restrictions.join("; ")}
                              </span>
                            )}
                            {step.correction_ids.length > 0 && (
                              <span>Corrections: {step.correction_ids.join(", ")}</span>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {result.final_equation_latex && (
            <div className="final-eq-box">
              <div className="eq-ref-header">
                <h4>Final Derived Equation</h4>
                <button
                  type="button"
                  className="btn btn-outline btn-xs"
                  onClick={() => void handleCopy("final", result.final_equation_latex!)}
                >
                  {copiedKey === "final" ? "Copied" : "Copy LaTeX"}
                </button>
              </div>
              <div className="math-scroll-box">
                <KatexRenderer latex={result.final_equation_latex} displayMode />
              </div>
            </div>
          )}

          {result.verification_checks.length > 0 && (
            <div className="sub-block">
              <h4>Verification Results</h4>
              {result.verification_checks.map((chk, i) => (
                <div key={i} className="verify-row">
                  <span
                    className={`badge ${
                      chk.status === "equivalent" || chk.status === "passed"
                        ? "badge-success"
                        : chk.status === "inconclusive"
                          ? "badge-warning"
                          : "badge-danger"
                    }`}
                  >
                    {chk.check_name}: {chk.status}
                  </span>
                  <span className="muted-small">{chk.details}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
