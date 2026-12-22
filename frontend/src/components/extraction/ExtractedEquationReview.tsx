import { useEffect, useState } from "react";
import type { AttachmentUploadItem, ExtractionResponse } from "../../types/api";
import { KatexRenderer } from "../../utils/KatexRenderer";
import { EquationEditor } from "../equation_editor/EquationEditor";

interface ExtractedEquationReviewProps {
  attachment: AttachmentUploadItem | null;
  extraction: ExtractionResponse | null;
  loading: boolean;
  error: string | null;
  devFixturesEnabled: boolean;
  onLoadDevFixture: () => void;
  onConfirmEquations: (confirmed: Array<{ latex: string; sourceLabel: string }>) => void;
  onClose: () => void;
}

interface EditableCandidate {
  candidateId: string;
  originalLatex: string;
  editedLatex: string;
  selected: boolean;
  confidence: number | null;
  sourcePage: number | null;
  sourceRegion: string | null;
  ambiguousSymbols: string[];
  warnings: string[];
}

export function ExtractedEquationReview({
  attachment,
  extraction,
  loading,
  error,
  devFixturesEnabled,
  onLoadDevFixture,
  onConfirmEquations,
  onClose,
}: ExtractedEquationReviewProps) {
  const [candidates, setCandidates] = useState<EditableCandidate[]>([]);
  const [editingId, setEditingId] = useState<string | null>(null);

  useEffect(() => {
    if (!extraction) {
      setCandidates([]);
      return;
    }
    setCandidates(
      extraction.candidates.map((c) => ({
        candidateId: c.candidate_id,
        originalLatex: c.latex,
        editedLatex: c.latex,
        selected: true,
        confidence: c.confidence,
        sourcePage: c.source_page,
        sourceRegion: c.source_region,
        ambiguousSymbols: c.ambiguous_symbols,
        warnings: c.warnings,
      })),
    );
    setEditingId(null);
  }, [extraction]);

  if (!attachment && !extraction && !loading && !error) {
    return null;
  }

  const selectedCount = candidates.filter((c) => c.selected && c.editedLatex.trim()).length;

  return (
    <section className="panel review-panel" aria-label="Extracted Equation Review">
      <div className="panel-header-row">
        <div>
          <h3>Extracted Equation Review</h3>
          {attachment && (
            <p className="muted-small">
              Source attachment: <strong>{attachment.sanitized_filename}</strong> ({attachment.mime_type})
            </p>
          )}
        </div>
        <button type="button" className="btn btn-ghost btn-xs" onClick={onClose}>
          Close Review
        </button>
      </div>

      {loading && <p className="muted-text">Running extraction request...</p>}

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      {extraction && extraction.status === "unavailable" && (
        <div className="alert alert-info">
          <p>
            <strong>Extraction Service Unavailable ({extraction.provider}):</strong>{" "}
            {extraction.message}
          </p>
          {devFixturesEnabled && (
            <button
              type="button"
              className="btn btn-outline btn-xs"
              onClick={onLoadDevFixture}
            >
              Preview Dev-Only OCR Fixture (Non-Production)
            </button>
          )}
        </div>
      )}

      {extraction && extraction.status === "failed" && (
        <div className="alert alert-error" role="alert">
          <strong>Extraction Failed:</strong> {extraction.message}
        </div>
      )}

      {extraction && extraction.status === "completed" && (
        <div className="extraction-body">
          <div className="alert alert-warning compact-alert">
            <strong>Confirmation Required:</strong> Review and correct OCR transcriptions below
            before adding them to the workspace. Extracted content is treated as untrusted data.
          </div>

          {extraction.extracted_text && (
            <details className="extracted-text-box">
              <summary>Extracted Source Text (Read-Only)</summary>
              <pre className="untrusted-pre">{extraction.extracted_text}</pre>
            </details>
          )}

          {candidates.length === 0 ? (
            <div className="empty-state">No candidate equations were detected.</div>
          ) : (
            <div className="candidate-list">
              {candidates.map((cand) => (
                <div key={cand.candidateId} className="candidate-card">
                  <div className="candidate-header">
                    <label className="checkbox-label">
                      <input
                        type="checkbox"
                        checked={cand.selected}
                        onChange={(e) =>
                          setCandidates((prev) =>
                            prev.map((item) =>
                              item.candidateId === cand.candidateId
                                ? { ...item, selected: e.target.checked }
                                : item,
                            ),
                          )
                        }
                      />
                      <span>Include in Workspace</span>
                    </label>
                    <div className="candidate-badges">
                      {cand.confidence !== null && (
                        <span className="meta-chip">
                          Confidence: {Math.round(cand.confidence * 100)}%
                        </span>
                      )}
                      {cand.sourcePage !== null && (
                        <span className="meta-chip">Page {cand.sourcePage}</span>
                      )}
                      {cand.sourceRegion && (
                        <span className="meta-chip">{cand.sourceRegion}</span>
                      )}
                      <button
                        type="button"
                        className="btn btn-outline btn-xs"
                        onClick={() =>
                          setEditingId(editingId === cand.candidateId ? null : cand.candidateId)
                        }
                      >
                        {editingId === cand.candidateId ? "Done Editing" : "Edit in MathLive"}
                      </button>
                    </div>
                  </div>

                  <div className="math-scroll-box">
                    <KatexRenderer latex={cand.editedLatex} displayMode />
                  </div>

                  {cand.editedLatex !== cand.originalLatex && (
                    <div className="muted-small">
                      <strong>Original OCR LaTeX:</strong> <code>{cand.originalLatex}</code>
                    </div>
                  )}

                  {cand.ambiguousSymbols.length > 0 && (
                    <div className="alert alert-warning compact-alert">
                      <strong>Ambiguous symbols:</strong> {cand.ambiguousSymbols.join(", ")}
                    </div>
                  )}

                  {cand.warnings.length > 0 && (
                    <div className="muted-small">
                      <strong>Warnings:</strong> {cand.warnings.join(" | ")}
                    </div>
                  )}

                  {editingId === cand.candidateId && (
                    <div className="candidate-editor">
                      <EquationEditor
                        value={cand.editedLatex}
                        onChange={(next) =>
                          setCandidates((prev) =>
                            prev.map((item) =>
                              item.candidateId === cand.candidateId
                                ? { ...item, editedLatex: next }
                                : item,
                            ),
                          )
                        }
                        label={`Edit extracted equation ${cand.candidateId}`}
                        compact
                      />
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          <div className="confirm-row">
            <button
              type="button"
              className="btn btn-primary"
              disabled={selectedCount === 0}
              onClick={() => {
                const confirmed = candidates
                  .filter((c) => c.selected && c.editedLatex.trim())
                  .map((c) => ({
                    latex: c.editedLatex.trim(),
                    sourceLabel: attachment
                      ? `Extracted (${attachment.sanitized_filename})`
                      : "Extracted Equation",
                  }));
                onConfirmEquations(confirmed);
              }}
            >
              Confirm &amp; Add {selectedCount} Equation{selectedCount === 1 ? "" : "s"} to Workspace
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
