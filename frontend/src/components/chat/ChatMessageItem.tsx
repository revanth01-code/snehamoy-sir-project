import { useMemo, useState } from "react";
import type {
  EquationRecord,
  MissingInputInfo,
  SymbolRecord,
} from "../../types/api";
import type { ChatMessage } from "../../types/chat";
import { KatexRenderer } from "../../utils/KatexRenderer";
import { DerivationViewer } from "../derivation_viewer/DerivationViewer";
import { ExtractedEquationReview } from "../extraction/ExtractedEquationReview";

interface ChatMessageItemProps {
  message: ChatMessage;
  allEquations: EquationRecord[];
  allSymbols: SymbolRecord[];
  devFixturesEnabled: boolean;
  onConfirmExtractedEquations: (confirmed: Array<{ latex: string; sourceLabel: string }>) => void;
  onLoadDevOcrFixture: (messageId: string, attachmentId: string) => void;
  onProvideParameter: (missing: MissingInputInfo, value: string, unit: string) => void;
  onConfirmAssumption: (assumption: string) => void;
  onPreviewDevDerivation: (messageId: string) => void;
}

export function ChatMessageItem({
  message,
  allEquations,
  allSymbols,
  devFixturesEnabled,
  onConfirmExtractedEquations,
  onLoadDevOcrFixture,
  onProvideParameter,
  onConfirmAssumption,
  onPreviewDevDerivation,
}: ChatMessageItemProps) {
  const [copied, setCopied] = useState(false);
  const [paramDrafts, setParamDrafts] = useState<Record<string, string>>({});

  const matchedEquations = useMemo(() => {
    const ids = message.analysis?.compatibility.evidence_equation_ids ?? [];
    return ids
      .map((id) => allEquations.find((eq) => eq.id === id))
      .filter((eq): eq is EquationRecord => Boolean(eq));
  }, [message.analysis, allEquations]);

  const contextualSymbols = useMemo(() => {
    const resolvedIds = new Set<string>();
    message.analysis?.resolved_symbols.forEach((r) =>
      r.symbol_ids.forEach((id) => resolvedIds.add(id)),
    );
    return allSymbols.filter((s) => resolvedIds.has(s.id));
  }, [message.analysis, allSymbols]);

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
              Target: {allEquations.find((e) => e.id === message.targetEquationId)?.original_equation_number ?? message.targetEquationId}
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

  return (
    <div className="chat-row chat-row-assistant">
      <div className="chat-bubble chat-bubble-assistant">
        <div className="assistant-header">
          <span className="assistant-avatar">Rayleigh AI</span>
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
            Analyzing mathematical input against the verified knowledge base...
          </p>
        ) : (
          <>
            {message.error && (
              <div className="alert alert-error" role="alert">
                {message.error}
              </div>
            )}

            {message.text && <div className="assistant-prose">{message.text}</div>}

            {message.extractionResults &&
              message.extractionResults.map((res) => (
                <div key={res.attachment.attachment_id} className="msg-subblock">
                  <ExtractedEquationReview
                    attachment={res.attachment}
                    extraction={res.extraction}
                    loading={false}
                    error={null}
                    devFixturesEnabled={devFixturesEnabled}
                    onLoadDevFixture={() =>
                      onLoadDevOcrFixture(message.id, res.attachment.attachment_id)
                    }
                    onConfirmEquations={onConfirmExtractedEquations}
                    onClose={() => {}}
                  />
                </div>
              ))}

            {message.analysis && message.analysis.blocking_corrections.length > 0 && (
              <div className="alert alert-warning msg-subblock">
                <strong>Blocked by Unapproved Correction:</strong>{" "}
                {message.analysis.blocking_corrections[0].reason}
                <details className="msg-details">
                  <summary>View correction &amp; dependency details</summary>
                  <ul className="compact-list">
                    {message.analysis.blocking_corrections.map((b, idx) => (
                      <li key={idx}>
                        <strong>{b.correction_id ?? b.affected_record_id}</strong> ({b.record_type}):{" "}
                        {b.reason}
                      </li>
                    ))}
                  </ul>
                </details>
              </div>
            )}

            {message.analysis && message.analysis.missing_inputs.length > 0 && (
              <div className="msg-subblock missing-prompt-box">
                <strong>Missing Mathematical Parameters:</strong>
                <div className="missing-prompt-list">
                  {message.analysis.missing_inputs.map((m) => {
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

            {message.analysis && message.analysis.missing_assumptions.length > 0 && (
              <div className="msg-subblock missing-prompt-box">
                <strong>Required Assumptions:</strong>
                <div className="chip-row">
                  {message.analysis.missing_assumptions.map((a) => (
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
              message.analysis && (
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
