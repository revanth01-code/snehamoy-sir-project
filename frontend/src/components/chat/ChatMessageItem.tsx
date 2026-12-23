import { useMemo, useState } from "react";
import type {
  EquationRecord,
  MissingInputInfo,
  SymbolRecord,
} from "../../types/api";
import type { ChatMessage } from "../../types/chat";
import { KatexRenderer } from "../../utils/KatexRenderer";
import { DerivationViewer } from "../derivation_viewer/DerivationViewer";
import { EquationEditor } from "../equation_editor/EquationEditor";

interface ChatMessageItemProps {
  message: ChatMessage;
  allEquations: EquationRecord[];
  allSymbols: SymbolRecord[];
  devFixturesEnabled: boolean;
  onConfirmExtraction: (candidateId: string, editedLatex?: string) => void;
  onRejectExtraction: (candidateId: string) => void;
  onProvideParameter: (missing: MissingInputInfo, value: string, unit: string) => void;
  onConfirmAssumption: (assumption: string) => void;
  onPreviewDevDerivation: (messageId: string) => void;
}

function getStatusBadge(status: string, isVerified: boolean): { label: string; cls: string } {
  if (isVerified) return { label: "Executed & Verified", cls: "badge-success" };
  switch (status) {
    case "ready_plan":
      return { label: "Validated Plan (Not Executed)", cls: "badge-info" };
    case "executed_unverified":
      return { label: "Executed (Unverified)", cls: "badge-warning" };
    case "blocked":
      return { label: "Blocked by Correction", cls: "badge-danger" };
    case "not_implemented":
      return { label: "Outside M1 Scope", cls: "badge-neutral" };
    case "needs_clarification":
      return { label: "Clarification Needed", cls: "badge-warning" };
    case "needs_confirmation":
      return { label: "Confirmation Required", cls: "badge-warning" };
    case "invalid":
      return { label: "Invalid Request", cls: "badge-danger" };
    default:
      return { label: status, cls: "badge-neutral" };
  }
}

export function ChatMessageItem({
  message,
  allEquations,
  allSymbols,
  devFixturesEnabled,
  onConfirmExtraction,
  onRejectExtraction,
  onProvideParameter,
  onConfirmAssumption,
  onPreviewDevDerivation,
}: ChatMessageItemProps) {
  const [copied, setCopied] = useState(false);
  const [paramDrafts, setParamDrafts] = useState<Record<string, string>>({});
  const [editingCandidateId, setEditingCandidateId] = useState<string | null>(null);
  const [candidateEdits, setCandidateEdits] = useState<Record<string, string>>({});

  const resp = message.chatResponse ?? null;
  const plan = resp?.plan ?? null;

  const matchedEquations = useMemo(() => {
    const ids = plan?.ordered_equation_ids ?? [];
    return ids
      .map((id) => allEquations.find((eq) => eq.id === id))
      .filter((eq): eq is EquationRecord => Boolean(eq));
  }, [plan, allEquations]);

  const contextualSymbols = useMemo(() => {
    const symIds = new Set<string>();
    matchedEquations.forEach((eq) => eq.symbols.forEach((s) => symIds.add(s)));
    plan?.missing_inputs.forEach((m) => symIds.add(m.symbol));
    return allSymbols.filter((s) => symIds.has(s.id) || symIds.has(s.canonical_symbol));
  }, [matchedEquations, plan, allSymbols]);

  const handleCopyText = async () => {
    try {
      await navigator.clipboard.writeText(message.text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      // ignore clipboard errors in headless environments
    }
  };

  if (message.role === "user") {
    return (
      <div className="chat-row chat-row-user">
        <div className="chat-bubble chat-bubble-user">
          {message.targetEquationId && (
            <div className="msg-target-tag">
              Target:{" "}
              {allEquations.find((e) => e.id === message.targetEquationId)
                ?.original_equation_number ?? message.targetEquationId}
            </div>
          )}
          {message.text && <p className="msg-text">{message.text}</p>}
          {message.equations && message.equations.length > 0 && (
            <div className="msg-equations">
              {message.equations.map((eq) => (
                <div key={eq.localId} className="msg-eq-box">
                  <KatexRenderer latex={eq.latex} displayMode />
                </div>
              ))}
            </div>
          )}
          {message.attachments && message.attachments.length > 0 && (
            <div className="msg-attachments">
              {message.attachments.map((att) => (
                <div key={att.attachmentId} className="msg-att-chip">
                  {att.previewUrl && (
                    <img src={att.previewUrl} alt={att.filename} className="msg-att-thumb" />
                  )}
                  <span>{att.filename}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    );
  }

  const badge = resp ? getStatusBadge(resp.status, resp.is_verified_derivation) : null;

  return (
    <div className="chat-row chat-row-assistant">
      <div className="chat-bubble chat-bubble-assistant">
        <div className="assistant-header">
          <div className="inline-actions">
            <span className="assistant-avatar">Rayleigh AI</span>
            {badge && <span className={`badge ${badge.cls}`}>{badge.label}</span>}
          </div>
          {!message.isLoading && message.text && (
            <button
              type="button"
              className="btn btn-ghost btn-xs"
              onClick={() => void handleCopyText()}
            >
              {copied ? "Copied" : "Copy"}
            </button>
          )}
        </div>

        {message.isLoading ? (
          <p className="muted-text" aria-busy="true">
            Planning and validating against the Medium 1 knowledge base...
          </p>
        ) : (
          <>
            {message.error && (
              <div className="alert alert-error" role="alert">
                {message.error}
              </div>
            )}

            {message.text && <div className="assistant-prose">{message.text}</div>}

            {resp && resp.clarification_questions.length > 0 && (
              <div className="msg-subblock missing-prompt-box">
                <strong>Clarification Questions:</strong>
                <ul className="compact-list">
                  {resp.clarification_questions.map((q, idx) => (
                    <li key={idx}>{q}</li>
                  ))}
                </ul>
              </div>
            )}

            {resp && resp.pending_extractions.length > 0 && (
              <div className="msg-subblock">
                <strong>Extracted Equations Pending Confirmation:</strong>
                <div className="candidate-list">
                  {resp.pending_extractions.map((cand) => {
                    const currentLatex = candidateEdits[cand.candidate_id] ?? cand.latex;
                    const isEditing = editingCandidateId === cand.candidate_id;
                    return (
                      <div key={cand.candidate_id} className="info-card">
                        <div className="panel-header-row">
                          <span className="muted-small">
                            Attachment: <code>{cand.attachment_id}</code>
                            {cand.confidence !== null
                              ? ` • Confidence: ${Math.round(cand.confidence * 100)}%`
                              : ""}
                          </span>
                          <div className="inline-actions">
                            <button
                              type="button"
                              className="btn btn-outline btn-xs"
                              onClick={() =>
                                setEditingCandidateId(isEditing ? null : cand.candidate_id)
                              }
                            >
                              {isEditing ? "Done Editing" : "Edit in MathLive"}
                            </button>
                            <button
                              type="button"
                              className="btn btn-primary btn-xs"
                              onClick={() =>
                                onConfirmExtraction(
                                  cand.candidate_id,
                                  candidateEdits[cand.candidate_id],
                                )
                              }
                            >
                              Confirm Equation
                            </button>
                            <button
                              type="button"
                              className="btn btn-ghost btn-xs"
                              onClick={() => onRejectExtraction(cand.candidate_id)}
                            >
                              Reject
                            </button>
                          </div>
                        </div>

                        <div className="math-scroll-box">
                          <KatexRenderer latex={currentLatex} displayMode />
                        </div>

                        {cand.ambiguous_symbols.length > 0 && (
                          <div className="alert alert-warning compact-alert">
                            Ambiguous symbols: {cand.ambiguous_symbols.join(", ")}
                          </div>
                        )}

                        {isEditing && (
                          <EquationEditor
                            value={currentLatex}
                            onChange={(val) =>
                              setCandidateEdits((prev) => ({
                                ...prev,
                                [cand.candidate_id]: val,
                              }))
                            }
                            label={`Edit extracted candidate ${cand.candidate_id}`}
                            compact
                          />
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {plan && plan.blocking_corrections.length > 0 && (
              <div className="alert alert-warning msg-subblock">
                <strong>Blocked by Unapproved Correction:</strong>{" "}
                {plan.blocking_corrections[0].reason}
                <details className="msg-details">
                  <summary>View correction &amp; dependency details</summary>
                  <ul className="compact-list">
                    {plan.blocking_corrections.map((b, idx) => (
                      <li key={idx}>
                        <strong>{b.correction_id ?? b.affected_record_id}</strong> ({b.record_type}):{" "}
                        {b.reason}
                      </li>
                    ))}
                  </ul>
                </details>
              </div>
            )}

            {plan && plan.missing_inputs.length > 0 && (
              <div className="msg-subblock missing-prompt-box">
                <strong>Missing Mathematical Parameters:</strong>
                <div className="missing-prompt-list">
                  {plan.missing_inputs.map((m) => {
                    const key = `${m.symbol}-${m.layer}`;
                    return (
                      <div key={key} className="missing-prompt-row">
                        <span>
                          <code>{m.symbol}</code> ({m.layer}, unit: <code>{m.expected_unit}</code>)
                        </span>
                        <div className="inline-input-row">
                          <input
                            type="text"
                            className="text-input input-sm"
                            placeholder={`Value for ${m.symbol}`}
                            aria-label={`Value for ${m.symbol}`}
                            value={paramDrafts[key] ?? ""}
                            onChange={(e) =>
                              setParamDrafts((prev) => ({ ...prev, [key]: e.target.value }))
                            }
                          />
                          <button
                            type="button"
                            className="btn btn-secondary btn-xs"
                            onClick={() => {
                              const val = (paramDrafts[key] ?? "").trim();
                              if (!val) return;
                              onProvideParameter(m, val, m.expected_unit);
                            }}
                          >
                            Apply
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {plan && plan.missing_assumptions.length > 0 && (
              <div className="msg-subblock missing-prompt-box">
                <strong>Required Assumptions:</strong>
                <div className="chip-row">
                  {plan.missing_assumptions.map((a) => (
                    <button
                      key={a}
                      type="button"
                      className="btn btn-outline btn-xs"
                      onClick={() => onConfirmAssumption(a)}
                    >
                      + Confirm {a}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {plan && plan.steps.length > 0 && (
              <details className="msg-details msg-subblock" open={resp?.status === "ready_plan"}>
                <summary>
                  Ordered Derivation Plan ({plan.steps.length} step{plan.steps.length === 1 ? "" : "s"})
                </summary>
                <div className="details-body">
                  {plan.steps.map((step) => (
                    <div key={step.step_id} className="step-card">
                      <div>
                        <strong>Step {step.step_index}:</strong>{" "}
                        <span className="badge badge-info">{step.operation}</span>{" "}
                        <code>{step.output_equation_id}</code> (Eq.{" "}
                        {step.provenance.original_equation_number}, p.{" "}
                        {step.provenance.source_page})
                      </div>
                      <div className="muted-small">
                        Inputs: {step.input_equation_ids.join(", ") || "None"} • Verification:{" "}
                        {step.provenance.verification_status}
                      </div>
                    </div>
                  ))}
                </div>
              </details>
            )}

            {resp?.execution_result && (
              <div className="msg-subblock info-card">
                <div className="panel-header-row">
                  <strong>Symbolic Execution Result</strong>
                  <span
                    className={`badge ${
                      resp.execution_result.verified ? "badge-success" : "badge-warning"
                    }`}
                  >
                    {resp.execution_result.verified ? "Verified" : "Unverified"}
                  </span>
                </div>
                {resp.execution_result.final_latex && (
                  <div className="math-scroll-box">
                    <KatexRenderer latex={resp.execution_result.final_latex} displayMode />
                  </div>
                )}
                {resp.execution_result.error_message && (
                  <div className="error-text">{resp.execution_result.error_message}</div>
                )}
              </div>
            )}

            {(matchedEquations.length > 0 || contextualSymbols.length > 0) && (
              <details className="msg-details msg-subblock">
                <summary>
                  Source Equations &amp; Symbol Definitions ({matchedEquations.length} eqs,{" "}
                  {contextualSymbols.length} symbols)
                </summary>
                <div className="details-body">
                  {matchedEquations.map((eq) => (
                    <div key={eq.id} className="context-eq-item">
                      <div>
                        <strong>Eq. {eq.original_equation_number}</strong> (p. {eq.source_page}) —{" "}
                        {eq.description}
                      </div>
                      <div className="math-scroll-box">
                        <KatexRenderer latex={eq.computational_latex ?? eq.latex} displayMode />
                      </div>
                    </div>
                  ))}
                  {contextualSymbols.length > 0 && (
                    <div className="context-sym-list">
                      <strong>Contextual Symbols:</strong>
                      <ul className="compact-list">
                        {contextualSymbols.map((sym) => (
                          <li key={sym.id}>
                            <KatexRenderer latex={sym.latex} /> — {sym.description} (
                            <code>{sym.unit}</code>, {sym.layer})
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </details>
            )}

            {resp && resp.limitations.length > 0 && (
              <details className="msg-details msg-subblock">
                <summary>
                  System Availability &amp; Notes (AI: {resp.ai_provider_status}, OCR:{" "}
                  {resp.ocr_provider_status}, Executor: {resp.executor_status})
                </summary>
                <ul className="compact-list">
                  {resp.limitations.map((lim, idx) => (
                    <li key={idx} className="muted-small">
                      {lim}
                    </li>
                  ))}
                </ul>
              </details>
            )}

            {message.derivation ? (
              <div className="msg-subblock">
                <DerivationViewer
                  result={message.derivation}
                  devFixturesEnabled={false}
                  onLoadDevFixture={() => {}}
                  onClearFixture={() => {}}
                />
              </div>
            ) : (
              devFixturesEnabled &&
              resp && (
                <div className="msg-subblock">
                  <button
                    type="button"
                    className="btn btn-outline btn-xs"
                    onClick={() => onPreviewDevDerivation(message.id)}
                  >
                    Preview Dev-Only Derivation Fixture (Non-Production)
                  </button>
                </div>
              )
            )}
          </>
        )}
      </div>
    </div>
  );
}
