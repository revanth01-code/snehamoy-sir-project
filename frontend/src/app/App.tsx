import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { ManagedAttachment } from "../components/attachments/AttachmentDropzone";
import { ChatComposer } from "../components/chat/ChatComposer";
import { ChatMessageItem } from "../components/chat/ChatMessageItem";
import { EquationPickerModal } from "../components/chat/EquationPickerModal";
import { SettingsModal } from "../components/chat/SettingsModal";
import { WelcomeScreen } from "../components/chat/WelcomeScreen";
import { DEV_DERIVATION_FIXTURE } from "../fixtures/devFixtures";
import { apiClient, ApiClientError } from "../services/apiClient";
import { clearServerConversation, runChatTurn } from "../services/chatService";
import type {
  EquationRecord,
  HealthResponse,
  MissingInputInfo,
  ParameterInputPayload,
  SymbolRecord,
} from "../types/api";
import type { ChatEquationItem, ChatMessage, Conversation } from "../types/chat";
import "./App.css";

function createEmptyConversation(): Conversation {
  const now = new Date().toISOString();
  return {
    id: `conv_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
    serverConversationId: null,
    title: "New conversation",
    createdAt: now,
    updatedAt: now,
    messages: [],
    serverContext: null,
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
    const target = conversations.find((c) => c.id === id);
    if (target?.serverConversationId) {
      void clearServerConversation(target.serverConversationId);
    }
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

  const sendMessage = async (opts?: {
    overrideText?: string;
    overrideTargetId?: string | null;
    overrideEquations?: ChatEquationItem[];
    parameters?: Record<string, ParameterInputPayload>;
    assumptions?: string[];
    confirmExtractionIds?: string[];
    rejectExtractionIds?: string[];
  }) => {
    const textToSend = (opts?.overrideText ?? draftText).trim();
    const eqsToSend = opts?.overrideEquations ?? draftEquations;
    const uploadedItems = draftAttachments
      .filter((a) => a.status === "uploaded" && a.serverItem)
      .map((a) => a.serverItem!);
    const targetId =
      opts?.overrideTargetId !== undefined ? opts.overrideTargetId : draftTargetId;

    const hasActions =
      Boolean(opts?.parameters && Object.keys(opts.parameters).length > 0) ||
      Boolean(opts?.assumptions && opts.assumptions.length > 0) ||
      Boolean(opts?.confirmExtractionIds && opts.confirmExtractionIds.length > 0) ||
      Boolean(opts?.rejectExtractionIds && opts.rejectExtractionIds.length > 0);

    if (
      !textToSend &&
      eqsToSend.length === 0 &&
      uploadedItems.length === 0 &&
      !targetId &&
      !hasActions
    ) {
      return;
    }

    const convId = activeConversation.id;
    const serverConvId = activeConversation.serverConversationId;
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

    if (opts?.overrideText === undefined) setDraftText("");
    if (opts?.overrideEquations === undefined) setDraftEquations([]);
    setDraftAttachments([]);
    if (opts?.overrideTargetId === undefined) setDraftTargetId(null);

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setIsSending(true);

    try {
      const chatResp = await runChatTurn({
        serverConversationId: serverConvId,
        userText: textToSend,
        userEquations: eqsToSend,
        uploadedAttachments: uploadedItems,
        targetEquationId: targetId,
        parameters: opts?.parameters,
        assumptions: opts?.assumptions,
        confirmExtractionIds: opts?.confirmExtractionIds,
        rejectExtractionIds: opts?.rejectExtractionIds,
        signal: controller.signal,
      });

      setConversations((prev) =>
        prev.map((c) =>
          c.id === convId
            ? {
                ...c,
                serverConversationId: chatResp.conversation_id,
                serverContext: chatResp.context,
                updatedAt: new Date().toISOString(),
                messages: c.messages.map((m) =>
                  m.id === loadingAssistantId
                    ? {
                        ...m,
                        isLoading: false,
                        text: chatResp.assistant_message,
                        chatResponse: chatResp,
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

  const handleConfirmExtraction = (candidateId: string, editedLatex?: string) => {
    const editedEqs: ChatEquationItem[] =
      editedLatex && editedLatex.trim()
        ? [
            {
              localId: `edited_${candidateId}`,
              latex: editedLatex.trim(),
              inputFormat: "latex",
              sourceLabel: `confirmed_edit:${candidateId}`,
            },
          ]
        : [];
    void sendMessage({
      overrideText: `Confirmed extracted equation (${candidateId}).`,
      overrideEquations: editedEqs,
      confirmExtractionIds: editedLatex ? [] : [candidateId],
      rejectExtractionIds: editedLatex ? [candidateId] : [],
    });
  };

  const handleRejectExtraction = (candidateId: string) => {
    void sendMessage({
      overrideText: `Rejected extracted equation (${candidateId}).`,
      rejectExtractionIds: [candidateId],
    });
  };

  const handleProvideParameter = (
    missing: MissingInputInfo,
    rawValue: string,
    unit: string,
  ) => {
    const num = Number(rawValue);
    const param: ParameterInputPayload = {
      value: !Number.isNaN(num) && rawValue !== "" ? num : rawValue,
      unit,
      layer: missing.layer,
      symbolic: Number.isNaN(num),
      source: "user_supplied",
    };
    void sendMessage({
      overrideText: `Provided parameter ${missing.symbol} = ${rawValue} (${unit}).`,
      parameters: { [missing.symbol]: param },
    });
  };

  const handleConfirmAssumption = (assumption: string) => {
    void sendMessage({
      overrideText: `Confirmed assumption ${assumption}.`,
      assumptions: [assumption],
    });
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
            {backendError && <span className="badge badge-danger">Backend Offline</span>}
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
                void sendMessage({
                  overrideText: promptText,
                  overrideTargetId: targetId ?? null,
                });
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
                      onConfirmExtraction={handleConfirmExtraction}
                      onRejectExtraction={handleRejectExtraction}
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
