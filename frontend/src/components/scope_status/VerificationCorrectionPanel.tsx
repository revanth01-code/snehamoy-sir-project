import type { EquationRecord } from "../../types/api";
import { KatexRenderer } from "../../utils/KatexRenderer";

interface VerificationCorrectionPanelProps {
  equations: EquationRecord[];
}

export function VerificationCorrectionPanel({
  equations,
}: VerificationCorrectionPanelProps) {
  const verifiedCount = equations.filter((e) => e.verification_status === "verified").length;
  const reviewRequired = equations.filter((e) => e.verification_status !== "verified");
  const withCorrectionNotes = equations.filter(
    (e) => e.correction_reason || (e.source_latex && e.computational_latex),
  );

  return (
    <section className="panel">
      <div className="panel-header-row">
        <div>
          <h2>Verification &amp; Correction Governance</h2>
          <p className="panel-subtitle">
            Authoritative verification statuses and correction-blocking transparency from the
            knowledge base. Correction statuses cannot be promoted or bypassed from the frontend.
          </p>
        </div>
        <div className="status-badge-group">
          <span className="badge badge-success">{verifiedCount} Verified</span>
          <span className="badge badge-warning">{reviewRequired.length} Needs Review / Blocked</span>
        </div>
      </div>

      {reviewRequired.length > 0 && (
        <div className="sub-block">
          <h3>Records Requiring Human / Domain-Expert Review</h3>
          <div className="card-list">
            {reviewRequired.map((eq) => (
              <article key={eq.id} className="kb-card">
                <div className="kb-card-top">
                  <div className="kb-card-title-group">
                    <span className="eq-number-badge">Eq. {eq.original_equation_number}</span>
                    <span className="mono-id">{eq.id}</span>
                    <span className="badge badge-info">{eq.layer ?? "unspecified"}</span>
                    <span className="badge badge-warning">{eq.verification_status}</span>
                    {eq.review_status && (
                      <span className="badge badge-danger">{eq.review_status}</span>
                    )}
                  </div>
                </div>
                <p className="kb-card-desc">{eq.description}</p>
                {eq.correction_reason && (
                  <div className="alert alert-warning compact-alert">
                    <strong>Reason:</strong> {eq.correction_reason}
                  </div>
                )}
              </article>
            ))}
          </div>
        </div>
      )}

      {withCorrectionNotes.length > 0 && (
        <div className="sub-block">
          <h3>Source vs. Computational LaTeX Audit Trail</h3>
          <div className="card-list">
            {withCorrectionNotes.map((eq) => (
              <article key={`${eq.id}-audit`} className="kb-card">
                <div className="kb-card-title-group">
                  <span className="eq-number-badge">Eq. {eq.original_equation_number}</span>
                  <span className="mono-id">{eq.id}</span>
                  <span
                    className={`badge ${
                      eq.verification_status === "verified" ? "badge-success" : "badge-warning"
                    }`}
                  >
                    {eq.verification_status}
                  </span>
                </div>
                {eq.source_latex && (
                  <div className="source-vs-comp">
                    <strong>Original Source LaTeX:</strong>
                    <div className="math-scroll-box">
                      <KatexRenderer latex={eq.source_latex} displayMode />
                    </div>
                  </div>
                )}
                {eq.computational_latex && (
                  <div className="source-vs-comp">
                    <strong>Computational LaTeX:</strong>
                    <div className="math-scroll-box">
                      <KatexRenderer latex={eq.computational_latex} displayMode />
                    </div>
                  </div>
                )}
              </article>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
