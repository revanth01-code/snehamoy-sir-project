import type { AnalyzeProblemResponse, MissingInputInfo } from "../../types/api";
import { KatexRenderer } from "../../utils/KatexRenderer";

interface AnalysisResultPanelProps {
  analysis: AnalyzeProblemResponse | null;
  loading: boolean;
  error: string | null;
  onAddMissingParameter: (missing: MissingInputInfo) => void;
  onAddMissingAssumption: (assumption: string) => void;
}

const STATUS_BADGE_MAP: Record<string, string> = {
  accepted: "badge-success",
  completed: "badge-success",
  needs_input: "badge-warning",
  ambiguous: "badge-warning",
  blocked: "badge-danger",
  unsupported: "badge-danger",
  failed: "badge-danger",
};

export function AnalysisResultPanel({
  analysis,
  loading,
  error,
  onAddMissingParameter,
  onAddMissingAssumption,
}: AnalysisResultPanelProps) {
  return (
    <section className="panel" aria-label="Mathematical Input Analysis">
      <div className="panel-header-row">
        <div>
          <h2>Input Analysis &amp; Scope Verification</h2>
          <p className="panel-subtitle">
            Deterministic backend validation from <code>POST /api/v1/problems/analyze</code>.
          </p>
        </div>
        {analysis && (
          <div className="status-badge-group">
            <span className={`badge ${STATUS_BADGE_MAP[analysis.status] ?? "badge-neutral"}`}>
              Status: {analysis.status}
            </span>
            <span className="badge badge-info">Scope: {analysis.classification}</span>
          </div>
        )}
      </div>

      {loading && <p className="muted-text">Analyzing mathematical expressions and scope...</p>}

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      {!loading && !error && !analysis && (
        <div className="empty-state">
          Submit equations or instructions to inspect symbol resolution, scope classification,
          missing parameters, and correction-blocking checks.
        </div>
      )}

      {analysis && (
        <div className="analysis-sections">
          {analysis.blocking_corrections.length > 0 && (
            <div className="alert alert-danger" role="alert">
              <strong>Derivation Blocked by Unapproved/Unresolved Corrections:</strong>
              <ul className="compact-list">
                {analysis.blocking_corrections.map((b, idx) => (
                  <li key={`${b.affected_record_id}-${idx}`}>
                    <strong>{b.correction_id ?? "UNAPPROVED"}</strong> ({b.affected_record_id},{" "}
                    {b.record_type} — {b.verification_status}
                    {b.review_status ? ` / ${b.review_status}` : ""}): {b.reason}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {!analysis.compatibility.supported && (
            <div className="alert alert-warning">
              <strong>Scope / Compatibility Notice:</strong>
              <ul className="compact-list">
                {analysis.compatibility.incompatibility_reasons.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
                {analysis.compatibility.required_assumption_changes.map((c, i) => (
                  <li key={`chg-${i}`}>Required assumption change: {c}</li>
                ))}
              </ul>
            </div>
          )}

          {analysis.compatibility.evidence_equation_ids.length > 0 && (
            <div className="info-strip">
              <strong>Matched Paper Equations:</strong>{" "}
              {analysis.compatibility.evidence_equation_ids.join(", ")}
            </div>
          )}

          {analysis.parsed_equations.length > 0 && (
            <div className="sub-block">
              <h4>Parsed Equations</h4>
              {analysis.parsed_equations.map((eq, i) => (
                <div key={i} className="parsed-eq-row">
                  <div className="math-scroll-box">
                    <KatexRenderer latex={eq.normalized_expression} />
                  </div>
                  <div className="muted-small">
                    Tokens: {eq.extracted_tokens.join(", ") || "none"} •{" "}
                    {eq.is_equality ? "Equality" : "Expression"}
                    {eq.has_derivatives ? " • Contains derivatives" : ""}
                  </div>
                </div>
              ))}
            </div>
          )}

          {analysis.resolved_symbols.length > 0 && (
            <div className="sub-block">
              <h4>Symbol Resolution</h4>
              <div className="chip-grid">
                {analysis.resolved_symbols.map((sym) => (
                  <div
                    key={sym.token}
                    className={`symbol-chip ${
                      sym.status === "resolved"
                        ? "chip-ok"
                        : sym.status === "ambiguous"
                          ? "chip-warn"
                          : "chip-err"
                    }`}
                  >
                    <code>{sym.token}</code> → <strong>{sym.status}</strong>
                    {sym.symbol_ids.length > 0 && ` (${sym.symbol_ids.join(", ")})`}
                    {sym.reason && <span className="muted-small"> — {sym.reason}</span>}
                  </div>
                ))}
              </div>
            </div>
          )}

          {analysis.missing_inputs.length > 0 && (
            <div className="sub-block">
              <h4>Missing Required Parameters (No Silent Defaults)</h4>
              <ul className="missing-list">
                {analysis.missing_inputs.map((m) => (
                  <li key={`${m.symbol}-${m.layer}`} className="missing-item">
                    <div>
                      <code>{m.symbol}</code> (Layer: {m.layer}, Expected unit:{" "}
                      <code>{m.expected_unit}</code>) — {m.reason}
                    </div>
                    <button
                      type="button"
                      className="btn btn-outline btn-xs"
                      onClick={() => onAddMissingParameter(m)}
                    >
                      + Provide Parameter
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {analysis.parameter_issues.length > 0 && (
            <div className="alert alert-warning compact-alert">
              <strong>Parameter Validation Issues:</strong>
              <ul className="compact-list">
                {analysis.parameter_issues.map((p, i) => (
                  <li key={i}>
                    <code>{p.symbol}</code>: {p.issue}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {analysis.missing_assumptions.length > 0 && (
            <div className="sub-block">
              <h4>Missing Required Assumptions</h4>
              <ul className="missing-list">
                {analysis.missing_assumptions.map((a) => (
                  <li key={a} className="missing-item">
                    <span>{a}</span>
                    <button
                      type="button"
                      className="btn btn-outline btn-xs"
                      onClick={() => onAddMissingAssumption(a)}
                    >
                      + Confirm Assumption
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {analysis.limitations.length > 0 && (
            <div className="muted-small">
              <strong>System Notes:</strong> {analysis.limitations.join(" ")}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
