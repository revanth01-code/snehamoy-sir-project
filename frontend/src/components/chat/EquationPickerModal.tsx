import { useMemo, useState } from "react";
import type { EquationRecord } from "../../types/api";
import { KatexRenderer } from "../../utils/KatexRenderer";

interface EquationPickerModalProps {
  open: boolean;
  equations: EquationRecord[];
  loading: boolean;
  selectedTargetId: string | null;
  onClose: () => void;
  onInsertEquation: (eq: EquationRecord) => void;
  onSelectTarget: (eq: EquationRecord) => void;
}

export function EquationPickerModal({
  open,
  equations,
  loading,
  selectedTargetId,
  onClose,
  onInsertEquation,
  onSelectTarget,
}: EquationPickerModalProps) {
  const [search, setSearch] = useState("");
  const [layerFilter, setLayerFilter] = useState("M1");

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return equations.filter((eq) => {
      if (layerFilter !== "all" && (eq.layer ?? "unspecified") !== layerFilter) {
        return false;
      }
      if (!q) return true;
      return (
        eq.original_equation_number.toLowerCase().includes(q) ||
        eq.description.toLowerCase().includes(q) ||
        eq.latex.toLowerCase().includes(q) ||
        eq.id.toLowerCase().includes(q)
      );
    });
  }, [equations, layerFilter, search]);

  if (!open) return null;

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Paper Equations">
      <div className="modal-card">
        <div className="modal-header">
          <div>
            <h3>Paper Equations (Medium 1)</h3>
            <p className="muted-small">
              Insert an equation from Pradhan et al. (2023) into your message or set it as your
              derivation target.
            </p>
          </div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
            Close
          </button>
        </div>

        <div className="picker-filters">
          <input
            type="search"
            className="text-input"
            placeholder="Search by number (e.g. (6)), description, or LaTeX..."
            aria-label="Search paper equations"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <select
            className="select-input"
            aria-label="Filter paper equations by medium"
            value={layerFilter}
            onChange={(e) => setLayerFilter(e.target.value)}
          >
            <option value="M1">Medium 1 (M1)</option>
            <option value="M2">Medium 2 (Unavailable in M1)</option>
            <option value="interface">Interface / Dispersion (Unavailable)</option>
            <option value="all">All Layers</option>
          </select>
        </div>

        <div className="picker-list">
          {loading ? (
            <p className="muted-text">Loading equations...</p>
          ) : filtered.length === 0 ? (
            <div className="empty-state">No matching equations found.</div>
          ) : (
            filtered.map((eq) => {
              const isM1 = eq.layer === "M1";
              const isTarget = selectedTargetId === eq.id;
              return (
                <div key={eq.id} className={`picker-item ${!isM1 ? "picker-item-muted" : ""}`}>
                  <div className="picker-item-top">
                    <div className="picker-item-title">
                      <strong>Eq. {eq.original_equation_number}</strong>
                      <span className={`badge ${isM1 ? "badge-info" : "badge-neutral"}`}>
                        {eq.layer ?? "other"}
                      </span>
                      <span
                        className={`badge ${
                          eq.verification_status === "verified" ? "badge-success" : "badge-warning"
                        }`}
                      >
                        {eq.verification_status === "verified" ? "Verified" : "Needs review"}
                      </span>
                      <span className="muted-small">p. {eq.source_page}</span>
                    </div>
                    <div className="picker-item-actions">
                      <button
                        type="button"
                        className="btn btn-secondary btn-xs"
                        onClick={() => {
                          onInsertEquation(eq);
                          onClose();
                        }}
                      >
                        + Insert
                      </button>
                      <button
                        type="button"
                        className={`btn btn-xs ${isTarget ? "btn-primary" : "btn-outline"}`}
                        onClick={() => {
                          onSelectTarget(eq);
                          onClose();
                        }}
                      >
                        {isTarget ? "Selected Target" : "Set Target"}
                      </button>
                    </div>
                  </div>
                  <p className="picker-item-desc">{eq.description}</p>
                  <div className="math-scroll-box">
                    <KatexRenderer latex={eq.computational_latex ?? eq.latex} displayMode />
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
