import { useMemo, useState } from "react";
import type { EquationRecord } from "../../types/api";
import { KatexRenderer } from "../../utils/KatexRenderer";

interface EquationLibraryProps {
  equations: EquationRecord[];
  loading: boolean;
  error: string | null;
  onRetry: () => void;
  onAddInputEquation: (eq: EquationRecord) => void;
  onSelectTargetEquation: (eq: EquationRecord) => void;
}

export function EquationLibrary({
  equations,
  loading,
  error,
  onRetry,
  onAddInputEquation,
  onSelectTargetEquation,
}: EquationLibraryProps) {
  const [search, setSearch] = useState("");
  const [layerFilter, setLayerFilter] = useState<string>("M1");
  const [categoryFilter, setCategoryFilter] = useState<string>("all");
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const categories = useMemo(() => {
    const set = new Set<string>();
    equations.forEach((eq) => set.add(eq.category));
    return ["all", ...Array.from(set).sort()];
  }, [equations]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return equations.filter((eq) => {
      if (layerFilter !== "all" && (eq.layer ?? "unspecified") !== layerFilter) {
        return false;
      }
      if (categoryFilter !== "all" && eq.category !== categoryFilter) {
        return false;
      }
      if (!q) return true;
      return (
        eq.id.toLowerCase().includes(q) ||
        eq.original_equation_number.toLowerCase().includes(q) ||
        eq.description.toLowerCase().includes(q) ||
        eq.latex.toLowerCase().includes(q) ||
        eq.category.toLowerCase().includes(q)
      );
    });
  }, [equations, layerFilter, categoryFilter, search]);

  if (loading) {
    return (
      <section className="panel" aria-busy="true">
        <h2>Knowledge-Base Equation Library</h2>
        <p className="muted-text">Loading equations from backend knowledge base...</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="panel">
        <h2>Knowledge-Base Equation Library</h2>
        <div className="alert alert-error" role="alert">
          <p>{error}</p>
          <button type="button" className="btn btn-secondary btn-sm" onClick={onRetry}>
            Retry loading equations
          </button>
        </div>
      </section>
    );
  }

  return (
    <section className="panel">
      <div className="panel-header-row">
        <div>
          <h2>Knowledge-Base Equation Library</h2>
          <p className="panel-subtitle">
            Dynamically loaded from the verified YAML knowledge base. Active prototype scope:
            <strong> Medium 1 (M1)</strong>, Eqs. (1)–(18).
          </p>
        </div>
        <span className="count-pill">{filtered.length} shown / {equations.length} total</span>
      </div>

      <div className="filter-bar">
        <input
          type="search"
          className="text-input"
          aria-label="Search equations"
          placeholder="Search by number (e.g. (6)), ID, description, or LaTeX..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          className="select-input"
          aria-label="Filter by medium layer"
          value={layerFilter}
          onChange={(e) => setLayerFilter(e.target.value)}
        >
          <option value="M1">Medium 1 (M1) — Active Scope</option>
          <option value="M2">Medium 2 (M2) — Unavailable in M1 Prototype</option>
          <option value="interface">Interface / Dispersion — Unavailable in M1 Prototype</option>
          <option value="all">All Layers</option>
        </select>
        <select
          className="select-input"
          aria-label="Filter by category"
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
        >
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {cat === "all" ? "All Categories" : cat.replace(/_/g, " ")}
            </option>
          ))}
        </select>
      </div>

      {filtered.length === 0 ? (
        <div className="empty-state">
          No equations match the current filter criteria.
        </div>
      ) : (
        <div className="card-list">
          {filtered.map((eq) => {
            const isM1 = eq.layer === "M1";
            const needsReview = eq.verification_status !== "verified";
            const isExpanded = expandedId === eq.id;
            const displayLatex = eq.computational_latex ?? eq.latex;

            return (
              <article
                key={eq.id}
                className={`kb-card ${!isM1 ? "kb-card-muted" : ""}`}
              >
                <div className="kb-card-top">
                  <div className="kb-card-title-group">
                    <span className="eq-number-badge">Eq. {eq.original_equation_number}</span>
                    <span className="mono-id">{eq.id}</span>
                    <span className={`badge ${isM1 ? "badge-info" : "badge-neutral"}`}>
                      {eq.layer ?? "unspecified"}
                    </span>
                    <span
                      className={`badge ${
                        needsReview ? "badge-warning" : "badge-success"
                      }`}
                    >
                      {eq.verification_status}
                    </span>
                    {eq.review_status && eq.review_status !== "approved" && (
                      <span className="badge badge-warning">{eq.review_status}</span>
                    )}
                    <span className="meta-chip">p. {eq.source_page}</span>
                    <span className="meta-chip">{eq.category.replace(/_/g, " ")}</span>
                  </div>
                  <div className="kb-card-actions">
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => onAddInputEquation(eq)}
                    >
                      + Add to Input
                    </button>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      onClick={() => onSelectTargetEquation(eq)}
                    >
                      Set as Target
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() => setExpandedId(isExpanded ? null : eq.id)}
                      aria-expanded={isExpanded}
                    >
                      {isExpanded ? "Hide Details" : "Details"}
                    </button>
                  </div>
                </div>

                <p className="kb-card-desc">{eq.description}</p>

                <div className="math-scroll-box">
                  <KatexRenderer latex={displayLatex} displayMode />
                </div>

                {!isM1 && (
                  <p className="inline-note">
                    Outside active M1 prototype scope; M2 and full dispersion calculations are currently disabled.
                  </p>
                )}

                {eq.correction_reason && (
                  <div className="alert alert-warning compact-alert">
                    <strong>Correction / Audit Note:</strong> {eq.correction_reason}
                  </div>
                )}

                {isExpanded && (
                  <div className="kb-card-details">
                    <div>
                      <strong>Dependencies:</strong>{" "}
                      {eq.dependencies.length > 0 ? eq.dependencies.join(", ") : "None"}
                    </div>
                    <div>
                      <strong>Symbols:</strong>{" "}
                      {eq.symbols.length > 0 ? eq.symbols.join(", ") : "None"}
                    </div>
                    <div>
                      <strong>Assumptions:</strong>{" "}
                      {eq.assumptions.length > 0 ? eq.assumptions.join(", ") : "None"}
                    </div>
                    {eq.source_latex && eq.computational_latex && (
                      <div className="source-vs-comp">
                        <div>
                          <strong>Original Source LaTeX:</strong>{" "}
                          <code>{eq.source_latex}</code>
                        </div>
                        <div>
                          <strong>Computational LaTeX:</strong>{" "}
                          <code>{eq.computational_latex}</code>
                        </div>
                      </div>
                    )}
                    {eq.notes && (
                      <div>
                        <strong>Notes:</strong> {eq.notes}
                      </div>
                    )}
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
