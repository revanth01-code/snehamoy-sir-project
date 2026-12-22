import { useRef, useState } from "react";
import { apiClient, ApiClientError } from "../../services/apiClient";
import type { AttachmentUploadItem, EquationRecord, RejectedAttachmentItem } from "../../types/api";
import type { ChatEquationItem } from "../../types/chat";
import { KatexRenderer } from "../../utils/KatexRenderer";
import { EquationEditor } from "../equation_editor/EquationEditor";
import type { ManagedAttachment } from "../attachments/AttachmentDropzone";

interface ChatComposerProps {
  text: string;
  onTextChange: (next: string) => void;
  equations: ChatEquationItem[];
  onEquationsChange: (next: ChatEquationItem[]) => void;
  attachments: ManagedAttachment[];
  onAttachmentsChange: (updater: (prev: ManagedAttachment[]) => ManagedAttachment[]) => void;
  selectedTarget: EquationRecord | null;
  onClearTarget: () => void;
  onOpenEquationPicker: () => void;
  onSend: () => void;
  onCancel?: () => void;
  isSending: boolean;
  large?: boolean;
}

const ACCEPTED_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp", ".pdf", ".txt", ".md", ".docx"];
const MAX_FILE_BYTES = 10 * 1024 * 1024;

function getExtension(name: string): string {
  const dot = name.lastIndexOf(".");
  return dot >= 0 ? name.slice(dot).toLowerCase() : "";
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function ChatComposer({
  text,
  onTextChange,
  equations,
  onEquationsChange,
  attachments,
  onAttachmentsChange,
  selectedTarget,
  onClearTarget,
  onOpenEquationPicker,
  onSend,
  onCancel,
  isSending,
  large = false,
}: ChatComposerProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [showMathEditor, setShowMathEditor] = useState(false);
  const [draftLatex, setDraftLatex] = useState("");
  const [isDragging, setIsDragging] = useState(false);

  const uploadBatch = async (files: File[]) => {
    const validFiles: File[] = [];
    const localErrors: ManagedAttachment[] = [];

    for (const file of files) {
      const ext = getExtension(file.name);
      if (!ACCEPTED_EXTENSIONS.includes(ext)) {
        localErrors.push({
          localId: `err_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
          file,
          status: "error",
          progress: 0,
          errorMessage: `Unsupported format '${ext || "(none)"}'.`,
        });
        continue;
      }
      if (file.size === 0) {
        localErrors.push({
          localId: `err_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
          file,
          status: "error",
          progress: 0,
          errorMessage: "File is empty.",
        });
        continue;
      }
      if (file.size > MAX_FILE_BYTES) {
        localErrors.push({
          localId: `err_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
          file,
          status: "error",
          progress: 0,
          errorMessage: `Exceeds ${formatBytes(MAX_FILE_BYTES)} limit.`,
        });
        continue;
      }
      validFiles.push(file);
    }

    if (localErrors.length > 0) {
      onAttachmentsChange((prev) => [...prev, ...localErrors]);
    }
    if (validFiles.length === 0) return;

    const pendingItems: ManagedAttachment[] = validFiles.map((file) => ({
      localId: `up_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
      file,
      localPreviewUrl: file.type.startsWith("image/") ? URL.createObjectURL(file) : undefined,
      status: "uploading",
      progress: 0,
    }));

    onAttachmentsChange((prev) => [...prev, ...pendingItems]);

    try {
      const resp = await apiClient.uploadAttachments(validFiles, (pct) => {
        const pendingIds = new Set(pendingItems.map((p) => p.localId));
        onAttachmentsChange((prev) =>
          prev.map((item) => (pendingIds.has(item.localId) ? { ...item, progress: pct } : item)),
        );
      });

      const uploadedByName = new Map<string, AttachmentUploadItem>();
      resp.attachments.forEach((a) => uploadedByName.set(a.original_filename, a));
      const rejectedByName = new Map<string, RejectedAttachmentItem>();
      resp.rejected.forEach((r) => rejectedByName.set(r.filename, r));

      onAttachmentsChange((prev) =>
        prev.map((item) => {
          const match = pendingItems.find((p) => p.localId === item.localId);
          if (!match || !item.file) return item;
          const serverOk = uploadedByName.get(item.file.name);
          if (serverOk) {
            return { ...item, status: "uploaded", progress: 100, serverItem: serverOk };
          }
          const serverRej = rejectedByName.get(item.file.name);
          return {
            ...item,
            status: "error",
            progress: 0,
            errorMessage: serverRej?.reason ?? "Upload rejected by server validation.",
          };
        }),
      );
    } catch (err) {
      const msg = err instanceof ApiClientError ? err.message : "Upload failed.";
      const pendingIds = new Set(pendingItems.map((p) => p.localId));
      onAttachmentsChange((prev) =>
        prev.map((item) =>
          pendingIds.has(item.localId)
            ? { ...item, status: "error", progress: 0, errorMessage: msg }
            : item,
        ),
      );
    }
  };

  const handleRemoveAttachment = async (target: ManagedAttachment) => {
    if (target.localPreviewUrl) URL.revokeObjectURL(target.localPreviewUrl);
    if (target.serverItem) {
      try {
        await apiClient.deleteAttachment(target.serverItem.attachment_id);
      } catch {
        // ignore cleanup error
      }
    }
    onAttachmentsChange((prev) => prev.filter((a) => a.localId !== target.localId));
  };

  const handleRetryAttachment = async (target: ManagedAttachment) => {
    if (!target.file) return;
    onAttachmentsChange((prev) => prev.filter((a) => a.localId !== target.localId));
    await uploadBatch([target.file]);
  };

  const handlePaste = (evt: React.ClipboardEvent<HTMLDivElement>) => {
    const files: File[] = [];
    for (const item of Array.from(evt.clipboardData.items)) {
      if (item.kind === "file") {
        const f = item.getAsFile();
        if (f) {
          const named =
            f.name && f.name !== "image.png"
              ? f
              : new File([f], `pasted-image-${Date.now()}.png`, { type: f.type || "image/png" });
          files.push(named);
        }
      }
    }
    if (files.length > 0) {
      evt.preventDefault();
      void uploadBatch(files);
    }
  };

  const handleAddDraftEquation = () => {
    const trimmed = draftLatex.trim();
    if (!trimmed) return;
    onEquationsChange([
      ...equations,
      {
        localId: `ceq_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
        latex: trimmed,
        inputFormat: "latex",
      },
    ]);
    setDraftLatex("");
    setShowMathEditor(false);
  };

  const hasUploading = attachments.some((a) => a.status === "uploading");
  const canSend =
    !isSending &&
    !hasUploading &&
    (text.trim().length > 0 ||
      equations.length > 0 ||
      attachments.some((a) => a.status === "uploaded") ||
      Boolean(selectedTarget));

  return (
    <div
      className={`chat-composer ${large ? "chat-composer-large" : ""} ${
        isDragging ? "composer-dragging" : ""
      }`}
      onPaste={handlePaste}
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragging(true);
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setIsDragging(false);
        const dropped = Array.from(e.dataTransfer.files);
        if (dropped.length > 0) void uploadBatch(dropped);
      }}
    >
      {(selectedTarget || equations.length > 0 || attachments.length > 0) && (
        <div className="composer-chips">
          {selectedTarget && (
            <div className="composer-chip chip-target">
              <span>Target: Eq. {selectedTarget.original_equation_number}</span>
              <button
                type="button"
                className="chip-remove"
                aria-label="Clear target equation"
                onClick={onClearTarget}
              >
                ×
              </button>
            </div>
          )}

          {equations.map((eq, idx) => (
            <div key={eq.localId} className="composer-chip chip-equation">
              <KatexRenderer latex={eq.latex} />
              <button
                type="button"
                className="chip-remove"
                aria-label={`Remove equation ${idx + 1}`}
                onClick={() =>
                  onEquationsChange(equations.filter((item) => item.localId !== eq.localId))
                }
              >
                ×
              </button>
            </div>
          ))}

          {attachments.map((att) => {
            const name = att.serverItem?.sanitized_filename ?? att.file?.name ?? "Attachment";
            const previewUrl =
              att.serverItem?.kind === "image"
                ? att.localPreviewUrl ?? apiClient.getAttachmentPreviewUrl(att.serverItem.attachment_id)
                : att.localPreviewUrl;
            return (
              <div
                key={att.localId}
                className={`composer-attachment-pill ${
                  att.status === "error" ? "pill-error" : ""
                }`}
              >
                {previewUrl && (
                  <img src={previewUrl} alt={`Preview of ${name}`} className="pill-thumb" />
                )}
                <div className="pill-info">
                  <span className="pill-name">{name}</span>
                  {att.status === "uploading" && (
                    <span className="muted-small">Uploading {att.progress}%</span>
                  )}
                  {att.status === "error" && (
                    <span className="error-text" role="alert">
                      {att.errorMessage}
                    </span>
                  )}
                </div>
                {att.status === "error" && att.file && (
                  <button
                    type="button"
                    className="btn btn-ghost btn-xs"
                    onClick={() => void handleRetryAttachment(att)}
                  >
                    Retry
                  </button>
                )}
                <button
                  type="button"
                  className="chip-remove"
                  aria-label={`Remove ${name}`}
                  onClick={() => void handleRemoveAttachment(att)}
                >
                  ×
                </button>
              </div>
            );
          })}
        </div>
      )}

      {showMathEditor && (
        <div className="composer-math-popover">
          <div className="popover-header">
            <strong>MathLive Equation Input</strong>
            <button
              type="button"
              className="btn btn-ghost btn-xs"
              onClick={() => setShowMathEditor(false)}
            >
              Close
            </button>
          </div>
          <EquationEditor
            value={draftLatex}
            onChange={setDraftLatex}
            label="Compose equation"
            compact
          />
          <div className="popover-actions">
            <button
              type="button"
              className="btn btn-primary btn-xs"
              disabled={!draftLatex.trim()}
              onClick={handleAddDraftEquation}
            >
              Attach Equation to Message
            </button>
          </div>
        </div>
      )}

      <textarea
        className="composer-textarea"
        rows={large ? 3 : 2}
        aria-label="Message Rayleigh Wave AI"
        placeholder="Ask what to derive, enter equations, or drop images / PDFs (Enter to send, Shift+Enter for new line)..."
        value={text}
        onChange={(e) => onTextChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            if (canSend) onSend();
          }
        }}
      />

      <input
        ref={fileInputRef}
        type="file"
        multiple
        accept={ACCEPTED_EXTENSIONS.join(",")}
        className="sr-only"
        aria-label="Upload attachments"
        onChange={(e) => {
          const selected = e.target.files ? Array.from(e.target.files) : [];
          if (selected.length > 0) void uploadBatch(selected);
          e.target.value = "";
        }}
      />

      <div className="composer-toolbar">
        <div className="composer-tools-left">
          <button
            type="button"
            className="btn btn-secondary btn-xs"
            onClick={() => fileInputRef.current?.click()}
          >
            + Attach File
          </button>
          <button
            type="button"
            className={`btn btn-xs ${showMathEditor ? "btn-primary" : "btn-secondary"}`}
            onClick={() => setShowMathEditor((prev) => !prev)}
          >
            Σ Equation
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-xs"
            onClick={onOpenEquationPicker}
          >
            Paper Eq
          </button>
        </div>

        <div className="composer-tools-right">
          {isSending && onCancel && (
            <button type="button" className="btn btn-outline btn-xs" onClick={onCancel}>
              Stop
            </button>
          )}
          <button
            type="button"
            className="btn btn-primary btn-sm"
            disabled={!canSend}
            onClick={onSend}
          >
            {isSending ? "Thinking..." : "Send"}
          </button>
        </div>
      </div>
    </div>
  );
}
