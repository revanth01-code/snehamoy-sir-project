import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { ManagedAttachment } from "../components/attachments/AttachmentDropzone";
import { ChatComposer } from "../components/chat/ChatComposer";
import { ChatMessageItem } from "../components/chat/ChatMessageItem";
import { EquationPickerModal } from "../components/chat/EquationPickerModal";
import { SettingsModal } from "../components/chat/SettingsModal";
import { WelcomeScreen } from "../components/chat/WelcomeScreen";
import { buildDevOcrFixture, DEV_DERIVATION_FIXTURE } from "../fixtures/devFixtures";
import { apiClient, ApiClientError } from "../services/apiClient";
import { runChatTurn } from "../services/chatService";
import type {
  EquationRecord,
  HealthResponse,
  MissingInputInfo,
  SymbolRecord,
} from "../types/api";
import type { ChatEquationItem, ChatMessage, Conversation } from "../types/chat";
import "./App.css";

function createEmptyConversation(): Conversation {
  const now = new Date().toISOString();
  return {
    id: `conv_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
    title: "New conversation",
    createdAt: now,
    updatedAt: now,
    messages: [],
    context: {
      confirmedEquations: [],
      parameters: {},
      assumptions: [],
      activeTargetEquationId: null,
    },
  };
}

export function App() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [darkMode, setDarkMode] = useState(false);
  const [devFixturesEnabled, setDevFixturesEnabled] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [equationPickerOpen, setEquationPickerOpen] = useState(false);

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [backendError, setBackendError] = useState<string | null>(null);
  const [equations, setEquations] = useState<EquationRecord[]>([]);
  const [equationsLoading, setEquationsLoading] = useState(true);
  const [symbols, setSymbols] = useState<SymbolRecord[]>([]);

  const [conversations, setConversations] = useState<Conversation[]>(() => [
    createEmptyConversation(),
  ]);
  const [activeConvId, setActiveConvId] = useState<string>(() => conversations[0].id);

  // Composer state
  const [draftText, setDraftText] = useState("");
  const [draftEquations, setDraftEquations] = useState<ChatEquationItem[]>([]);
  const [draftAttachments, setDraftAttachments] = useState<ManagedAttachment[]>([]);
  const [draftTargetId, setDraftTargetId] = useState<string | null>(null);
  const [isSending, setIsSending] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const activeConversation = useMemo(
    () => conversations.find((c) => c.id === activeConvId) ?? conversations[0],
    [conversations, activeConvId],
  );

  const selectedTargetRecord = useMemo(
    () => equations.find((e) => e.id === draftTargetId) ?? null,
    [equations, draftTargetId],
  );

  const loadBackendMetadata = useCallback(async () => {
    setBackendError(null);
    setEquationsLoading(true);
    try {
      const h = await apiClient.getHealth();
      setHealth(h);
    } catch (err) {
      setBackendError(err instanceof Error ? err.message : "Backend unavailable.");
    }

    try {
      const [eqs, syms] = await Promise.all([
        apiClient.listEquations(),
        apiClient.listSymbols(),
      ]);
      setEquations(eqs);
      setSymbols(syms);
    } catch {
      // Errors surfaced via backendError / empty states
    } finally {
      setEquationsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadBackendMetadata();
  }, [loadBackendMetadata]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [activeConversation?.messages.length]);

  const handleNewChat = () => {
    abortRef.current?.abort();
    const fresh = createEmptyConversation();
    setConversations((prev) => [fresh, ...prev]);
    setActiveConvId(fresh.id);
    setDraftText("");
    setDraftEquations([]);
    setDraftAttachments([]);
    setDraftTargetId(null);
    setIsSending(false);
  };

  const handleDeleteConversation = (id: string) => {
    setConversations((prev) => {
      const remaining = prev.filter((c) => c.id !== id);
      if (remaining.length === 0) {
        const fresh = createEmptyConversation();
        setActiveConvId(fresh.id);
        return [fresh];
      }
      if (activeConvId === id) {
        setActiveConvId(remaining[0].id);
      }
      return remaining;
    });
  };

  const sendMessage = async (
    overrideText?: string,
    overrideTargetId?: string | null,
    overrideEquations?: ChatEquationItem[],
    overrideContext?: Conversation["context"],
  ) => {
    const textToSend = (overrideText ?? draftText).trim();
    const eqsToSend = overrideEquations ?? draftEquations;
    const uploadedItems = draftAttachments
      .filter((a) => a.status === "uploaded" && a.serverItem)
      .map((a) => a.serverItem!);
    const targetId = overrideTargetId !== undefined ? overrideTargetId : draftTargetId;

    if (
      !textToSend &&
      eqsToSend.length === 0 &&
      uploadedItems.length === 0 &&
      !targetId
    ) {
      return;
    }

    const convId = activeConversation.id;
    const now = new Date().toISOString();
    const userMsg: ChatMessage = {
      id: `msg_u_${Date.now()}`,
      role: "user",
      createdAt: now,
      text: textToSend,
      equations: eqsToSend.length > 0 ? eqsToSend : undefined,
      attachments:
        uploadedItems.length > 0
          ? uploadedItems.map((u) => ({
              attachmentId: u.attachment_id,
              filename: u.sanitized_filename,
              mimeType: u.mime_type,
              sizeBytes: u.size_bytes,
              kind: u.kind,
              previewUrl:
                u.kind === "image"
                  ? apiClient.getAttachmentPreviewUrl(u.attachment_id)
                  : undefined,
              pageCount: u.page_count,
            }))
          : undefined,
      targetEquationId: targetId ?? undefined,
    };

    const loadingAssistantId = `msg_a_${Date.now() + 1}`;
    const loadingMsg: ChatMessage = {
      id: loadingAssistantId,
      role: "assistant",
      createdAt: now,
      text: "",
      isLoading: true,
    };

    const nextTitle =
      activeConversation.messages.length === 0
        ? (textToSend || `Derivation (${eqsToSend.length || 1} eq)`).slice(0, 44)
        : activeConversation.title;

    setConversations((prev) =>
      prev.map((c) =>
        c.id === convId
          ? {
              ...c,
              title: nextTitle,
              updatedAt: now,
              messages: [...c.messages, userMsg, loadingMsg],
            }
          : c,
      ),
    );

    if (overrideText === undefined) setDraftText("");
    if (overrideEquations === undefined) setDraftEquations([]);
    setDraftAttachments([]);
    if (overrideTargetId === undefined) setDraftTargetId(null);

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setIsSending(true);

    try {
      const turn = await runChatTurn({
        userText: textToSend,
        userEquations: eqsToSend,
        uploadedAttachments: uploadedItems,
        targetEquationId: targetId,
        context: overrideContext ?? activeConversation.context,
        allEquations: equations,
        signal: controller.signal,
      });

      setConversations((prev) =>
        prev.map((c) =>
          c.id === convId
            ? {
                ...c,
                updatedAt: new Date().toISOString(),
                context: turn.updatedContext,
                messages: c.messages.map((m) =>
                  m.id === loadingAssistantId
                    ? {
                        ...m,
                        isLoading: false,
                        text: turn.assistantText,
                        analysis: turn.analysis,
                        targetStatus: turn.targetStatus,
                        extractionResults: turn.extractionResults,
                      }
                    : m,
                ),
              }
            : c,
        ),
      );
    } catch (err) {
      const errMsg =
        err instanceof ApiClientError && err.status === 0 && controller.signal.aborted
          ? "Request cancelled."
          : err instanceof Error
            ? err.message
            : "Failed to process mathematical request.";

      setConversations((prev) =>
        prev.map((c) =>
          c.id === convId
            ? {
                ...c,
                messages: c.messages.map((m) =>
                  m.id === loadingAssistantId
                    ? {
                        ...m,
                        isLoading: false,
                        text: "",
                        error: errMsg,
                      }
                    : m,
                ),
              }
            : c,
        ),
      );
    } finally {
      setIsSending(false);
    }
  };

  const handleConfirmExtractedEquations = (
    confirmed: Array<{ latex: string; sourceLabel: string }>,
  ) => {
    const newEqs: ChatEquationItem[] = confirmed.map((c, idx) => ({
      localId: `ext_${Date.now()}_${idx}`,
      latex: c.latex,
      inputFormat: "latex",
      sourceLabel: c.sourceLabel,
    }));
    void sendMessage(
      `Confirmed ${newEqs.length} extracted equation(s) for validation.`,
      null,
      newEqs,
    );
  };

  const handleLoadDevOcrFixture = (messageId: string, attachmentId: string) => {
    const fixture = buildDevOcrFixture(attachmentId);
    setConversations((prev) =>
      prev.map((c) =>
        c.id === activeConversation.id
          ? {
              ...c,
              messages: c.messages.map((m) =>
                m.id === messageId && m.extractionResults
                  ? {
                      ...m,
                      extractionResults: m.extractionResults.map((er) =>
                        er.attachment.attachment_id === attachmentId
                          ? { ...er, extraction: fixture }
                          : er,
                      ),
                    }
                  : m,
              ),
            }
          : c,
      ),
    );
  };

  const handleProvideParameter = (
    missing: MissingInputInfo,
    rawValue: string,
    unit: string,
  ) => {
    const num = Number(rawValue);
    const updatedCtx: Conversation["context"] = {
      ...activeConversation.context,
      parameters: {
        ...activeConversation.context.parameters,
        [missing.symbol]: {
          value: !Number.isNaN(num) && rawValue !== "" ? num : rawValue,
          unit,
          layer: missing.layer,
          symbolic: Number.isNaN(num),
          source: "user_supplied",
        },
      },
    };
    void sendMessage(
      `Provided parameter ${missing.symbol} = ${rawValue} (${unit}).`,
      null,
      [],
      updatedCtx,
    );
  };

  const handleConfirmAssumption = (assumption: string) => {
    const updatedAssumptions = activeConversation.context.assumptions.includes(assumption)
      ? activeConversation.context.assumptions
      : [...activeConversation.context.assumptions, assumption];
    const updatedCtx: Conversation["context"] = {
      ...activeConversation.context,
      assumptions: updatedAssumptions,
    };
    void sendMessage(`Confirmed assumption: ${assumption}.`, null, [], updatedCtx);
  };

  const handlePreviewDevDerivation = (messageId: string) => {
    setConversations((prev) =>
      prev.map((c) =>
        c.id === activeConversation.id
          ? {
              ...c,
              messages: c.messages.map((m) =>
                m.id === messageId ? { ...m, derivation: DEV_DERIVATION_FIXTURE } : m,
              ),
            }
          : c,
      ),
    );
  };

  const composerElement = (isLarge: boolean) => (
    <ChatComposer
      text={draftText}
      onTextChange={setDraftText}
      equations={draftEquations}
      onEquationsChange={setDraftEquations}
      attachments={draftAttachments}
      onAttachmentsChange={setDraftAttachments}
      selectedTarget={selectedTargetRecord}
      onClearTarget={() => setDraftTargetId(null)}
      onOpenEquationPicker={() => setEquationPickerOpen(true)}
      onSend={() => void sendMessage()}
      onCancel={() => abortRef.current?.abort()}
      isSending={isSending}
      large={isLarge}
    />
  );

  return (
    <div className={`chat-app ${darkMode ? "theme-dark" : "theme-light"}`}>
      <aside className={`chat-sidebar ${sidebarOpen ? "open" : "closed"}`} aria-label="Conversations">
        <div className="sidebar-top">
          <button type="button" className="btn btn-primary new-chat-btn" onClick={handleNewChat}>
            + New Chat
          </button>
        </div>

        <div className="conv-list">
          {conversations.map((conv) => (
            <div
              key={conv.id}
              className={`conv-item ${conv.id === activeConversation.id ? "conv-active" : ""}`}
            >
              <button
                type="button"
                className="conv-select-btn"
                onClick={() => setActiveConvId(conv.id)}
              >
                {conv.title}
              </button>
              <button
                type="button"
                className="conv-delete-btn"
                aria-label={`Delete ${conv.title}`}
                onClick={() => handleDeleteConversation(conv.id)}
              >
                ×
              </button>
            </div>
          ))}
        </div>

        <div className="sidebar-bottom">
          <button
            type="button"
            className="btn btn-ghost btn-sm sidebar-settings-btn"
            onClick={() => setSettingsOpen(true)}
          >
            Settings &amp; Diagnostics
          </button>
        </div>
      </aside>

      <div className="chat-main-wrap">
        <header className="chat-header">
          <div className="chat-header-left">
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              aria-label="Toggle sidebar"
              aria-expanded={sidebarOpen}
              onClick={() => setSidebarOpen((o) => !o)}
            >
              ☰
            </button>
            <span className="brand-title">Rayleigh Wave AI</span>
            <span className="scope-pill">Medium 1</span>
          </div>

          <div className="chat-header-right">
            {backendError && (
              <span className="badge badge-danger">Backend Offline</span>
            )}
            <button type="button" className="btn btn-outline btn-xs" onClick={handleNewChat}>
              New Chat
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-xs"
              aria-label="Open settings"
              onClick={() => setSettingsOpen(true)}
            >
              Settings
            </button>
          </div>
        </header>

        <main className="chat-viewport">
          {activeConversation.messages.length === 0 ? (
            <WelcomeScreen
              composer={composerElement(true)}
              onSelectSuggestion={(promptText, targetId) => {
                void sendMessage(promptText, targetId ?? null);
              }}
            />
          ) : (
            <div className="chat-conversation-layout">
              <div className="chat-messages-scroll" role="log" aria-label="Conversation messages">
                <div className="chat-messages-inner">
                  {activeConversation.messages.map((msg) => (
                    <ChatMessageItem
                      key={msg.id}
                      message={msg}
                      allEquations={equations}
                      allSymbols={symbols}
                      devFixturesEnabled={devFixturesEnabled}
                      onConfirmExtractedEquations={handleConfirmExtractedEquations}
                      onLoadDevOcrFixture={handleLoadDevOcrFixture}
                      onProvideParameter={handleProvideParameter}
                      onConfirmAssumption={handleConfirmAssumption}
                      onPreviewDevDerivation={handlePreviewDevDerivation}
                    />
                  ))}
                  <div ref={messagesEndRef} />
                </div>
              </div>

              <div className="chat-bottom-composer">{composerElement(false)}</div>
            </div>
          )}
        </main>
      </div>

      <EquationPickerModal
        open={equationPickerOpen}
        equations={equations}
        loading={equationsLoading}
        selectedTargetId={draftTargetId}
        onClose={() => setEquationPickerOpen(false)}
        onInsertEquation={(eq) =>
          setDraftEquations((prev) => [
            ...prev,
            {
              localId: `kb_${eq.id}_${Date.now()}`,
              latex: eq.computational_latex ?? eq.latex,
              inputFormat: "latex",
              sourceLabel: `Eq. ${eq.original_equation_number}`,
            },
          ])
        }
        onSelectTarget={(eq) => setDraftTargetId(eq.id)}
      />

      <SettingsModal
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        health={health}
        backendError={backendError}
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode((d) => !d)}
        devFixturesEnabled={devFixturesEnabled}
        onToggleDevFixtures={() => setDevFixturesEnabled((f) => !f)}
        onRefreshBackend={() => void loadBackendMetadata()}
      />
    </div>
  );
}

export default App;
