import { useState } from "react";
import type { ChatResponsePayload } from "../../types/api";
import { KatexRenderer } from "../../utils/KatexRenderer";

export interface ChatTurnItem {
  id: string;
  role: "user" | "assistant";
  text: string;
  response?: ChatResponsePayload;
}

interface ChatAssistantPanelProps {
  turns: ChatTurnItem[];
  conversationId: string | null;
  loading: boolean;
  error: string | null;
  onSendMessage: (message: string) => void;
  onConfirmExtraction: (candidateId: string) => void;
  onRejectExtraction: (candidateId: string) => void;
  onNewConversation: () => void;
}

export function ChatAssistantPanel({
  turns,
  conversationId,
  loading,
  error,
  onSendMessage,
  onConfirmExtraction,
  onRejectExtraction,
  onNewConversation,
}: ChatAssistantPanelProps) {
  const [draft, setDraft] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = draft.trim();
    if (!trimmed && !loading) {
      return;
    }
    onSendMessage(trimmed);
    setDraft("");
  };

  return (
    <section className="panel" aria-label="M1 Conversational Mathematical Assistant">
      <div className="panel-header-row">
        <div>
          <h2>M1 Conversational Assistant</h2>
          <p className="panel-subtitle">
            Ask for Medium 1 derivations in natural language or LaTeX, attach equations/notes, and
            answer clarification prompts turn by turn.
          </p>
        </div>
        <div className="inline-actions">
          {conversationId && (
            <span className="badge badge-neutral" title={conversationId}>
              Session Active
            </span>
          )}
          <button
            type="button"
            className="btn btn-outline btn-xs"
            onClick={onNewConversation}
            disabled={loading}
          >
            New Conversation
          </button>
        </div>
      </div>

      <div className="chat-thread" role="log" aria-live="polite">
        {turns.length === 0 ? (
          <div className="placeholder-box">
            <p>
              Start a conversation by typing a request (for example:{" "}
              <code>Derive PAPER_EQ_006</code>) or selecting equations and attachments below, then
              click <strong>Send to Assistant</strong>.
            </p>
          </div>
        ) : (
          turns.map((turn) => (
            <div
              key={turn.id}
              className={`chat-bubble ${
                turn.role === "user" ? "chat-bubble-user" : "chat-bubble-assistant"
              }`}
            >
              <div className="chat-bubble-header">
                <strong>{turn.role === "user" ? "You" : "Rayleigh Wave AI"}</strong>
                {turn.response && (
                  <span
                    className={`badge ${
                      turn.response.is_verified_derivation
                        ? "badge-success"
                        : turn.response.status === "blocked" || turn.response.status === "invalid"
                          ? "badge-danger"
                          : "badge-info"
                    }`}
                  >
                    {turn.response.is_verified_derivation
                      ? "Executed & Verified"
                      : turn.response.status === "ready_plan"
                        ? "Validated Plan (Not Executed / Not Verified)"
                        : turn.response.status}
                  </span>
                )}
              </div>

              <p>{turn.text}</p>

              {turn.response && turn.response.clarification_questions.length > 0 && (
                <div className="sub-block">
                  <strong>Clarification Needed:</strong>
                  <ul className="compact-list">
                    {turn.response.clarification_questions.map((q, idx) => (
                      <li key={idx}>{q}</li>
                    ))}
                  </ul>
                </div>
              )}

              {turn.response && turn.response.pending_extractions.length > 0 && (
                <div className="sub-block">
                  <strong>Extracted Equations Awaiting Confirmation:</strong>
                  {turn.response.pending_extractions.map((item) => (
                    <div key={item.candidate_id} className="eq-ref-box">
                      <div className="math-scroll-box">
                        <KatexRenderer latex={item.latex} displayMode />
                      </div>
                      {item.ambiguous_symbols.length > 0 && (
                        <p className="muted-small">
                          Ambiguous symbols: {item.ambiguous_symbols.join(", ")}
                        </p>
                      )}
                      <div className="inline-actions">
                        <button
                          type="button"
                          className="btn btn-primary btn-xs"
                          onClick={() => onConfirmExtraction(item.candidate_id)}
                        >
                          Confirm Equation
                        </button>
                        <button
                          type="button"
                          className="btn btn-outline btn-xs"
                          onClick={() => onRejectExtraction(item.candidate_id)}
                        >
                          Reject
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {turn.response?.plan && turn.response.plan.steps.length > 0 && (
                <div className="sub-block">
                  <strong>
                    Ordered Derivation Plan ({turn.response.plan.steps.length} steps):
                  </strong>
                  <ol className="compact-list">
                    {turn.response.plan.steps.map((step) => (
                      <li key={step.step_id}>
                        <code>{step.operation}</code>:{" "}
                        {step.input_equation_ids.length > 0
                          ? `${step.input_equation_ids.join(" + ")} → `
                          : ""}
                        <strong>{step.output_equation_id}</strong> (
                        {step.provenance.original_equation_number}, p. {step.provenance.source_page})
                      </li>
                    ))}
                  </ol>
                </div>
              )}

              {turn.response?.execution_result?.final_latex && (
                <div className="final-eq-box">
                  <strong>Final Expression:</strong>
                  <div className="math-scroll-box">
                    <KatexRenderer
                      latex={turn.response.execution_result.final_latex}
                      displayMode
                    />
                  </div>
                </div>
              )}

              {turn.response && turn.response.limitations.length > 0 && (
                <p className="muted-small">{turn.response.limitations.join(" ")}</p>
              )}
            </div>
          ))
        )}
      </div>

      {error && (
        <div className="alert alert-danger" role="alert">
          {error}
        </div>
      )}

      <form className="composer-submit-row" onSubmit={handleSubmit}>
        <input
          type="text"
          className="text-input"
          aria-label="Chat message to M1 assistant"
          placeholder="Type a derivation request, follow-up parameter (e.g., a = 0.1 1/m), or assumption (e.g., ASM_006)..."
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          disabled={loading}
        />
        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? "Thinking..." : "Send to Assistant"}
        </button>
      </form>
    </section>
  );
}
