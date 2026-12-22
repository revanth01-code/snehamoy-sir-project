import { useRef, useState } from "react";
import { apiClient, ApiClientError } from "../../services/apiClient";
import type { AttachmentUploadItem, RejectedAttachmentItem } from "../../types/api";

export interface ManagedAttachment {
  localId: string;
  file?: File;
  localPreviewUrl?: string;
  serverItem?: AttachmentUploadItem;
  status: "uploading" | "uploaded" | "error";
  progress: number;
  errorMessage?: string;
}

interface AttachmentDropzoneProps {
  attachments: ManagedAttachment[];
  onChange: (updater: (prev: ManagedAttachment[]) => ManagedAttachment[]) => void;
  onRequestExtract: (item: AttachmentUploadItem) => void;
  maxFileSizeBytes?: number;
}

const ACCEPTED_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp", ".pdf", ".txt", ".md", ".docx"];
const DEFAULT_MAX_FILE_BYTES = 10 * 1024 * 1024;

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function getExtension(name: string): string {
  const dot = name.lastIndexOf(".");
  return dot >= 0 ? name.slice(dot).toLowerCase() : "";
}

export function AttachmentDropzone({
  attachments,
  onChange,
  onRequestExtract,
  maxFileSizeBytes = DEFAULT_MAX_FILE_BYTES,
}: AttachmentDropzoneProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [clientNotice, setClientNotice] = useState<string | null>(null);

  const uploadBatch = async (files: File[]) => {
    setClientNotice(null);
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
          errorMessage: `Unsupported format '${ext || "(none)"}'. Allowed: ${ACCEPTED_EXTENSIONS.join(", ")}.`,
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
      if (file.size > maxFileSizeBytes) {
        localErrors.push({
          localId: `err_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
          file,
          status: "error",
          progress: 0,
          errorMessage: `File size (${formatBytes(file.size)}) exceeds limit (${formatBytes(maxFileSizeBytes)}).`,
        });
        continue;
      }
      validFiles.push(file);
    }

    if (localErrors.length > 0) {
      onChange((prev) => [...prev, ...localErrors]);
    }
    if (validFiles.length === 0) return;

    const pendingItems: ManagedAttachment[] = validFiles.map((file) => ({
      localId: `up_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
      file,
      localPreviewUrl: file.type.startsWith("image/") ? URL.createObjectURL(file) : undefined,
      status: "uploading",
      progress: 0,
    }));

    onChange((prev) => [...prev, ...pendingItems]);

    try {
      const resp = await apiClient.uploadAttachments(validFiles, (pct) => {
        const pendingIds = new Set(pendingItems.map((p) => p.localId));
        onChange((prev) =>
          prev.map((item) =>
            pendingIds.has(item.localId) ? { ...item, progress: pct } : item,
          ),
        );
      });

      const uploadedByName = new Map<string, AttachmentUploadItem>();
      resp.attachments.forEach((a) => uploadedByName.set(a.original_filename, a));
      const rejectedByName = new Map<string, RejectedAttachmentItem>();
      resp.rejected.forEach((r) => rejectedByName.set(r.filename, r));

      onChange((prev) =>
        prev.map((item) => {
          const match = pendingItems.find((p) => p.localId === item.localId);
          if (!match || !item.file) return item;

          const serverOk = uploadedByName.get(item.file.name);
          if (serverOk) {
            return {
              ...item,
              status: "uploaded",
              progress: 100,
              serverItem: serverOk,
            };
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
      const msg =
        err instanceof ApiClientError ? err.message : "Upload failed due to network error.";
      const pendingIds = new Set(pendingItems.map((p) => p.localId));
      onChange((prev) =>
        prev.map((item) =>
          pendingIds.has(item.localId)
            ? { ...item, status: "error", progress: 0, errorMessage: msg }
            : item,
        ),
      );
    }
  };

  const handleRetry = async (target: ManagedAttachment) => {
    if (!target.file) return;
    onChange((prev) => prev.filter((item) => item.localId !== target.localId));
    await uploadBatch([target.file]);
  };

  const handleRemove = async (target: ManagedAttachment) => {
    if (target.localPreviewUrl) {
      URL.revokeObjectURL(target.localPreviewUrl);
    }
    if (target.serverItem) {
      try {
        await apiClient.deleteAttachment(target.serverItem.attachment_id);
      } catch {
        // Best-effort server cleanup
      }
    }
    onChange((prev) => prev.filter((item) => item.localId !== target.localId));
  };

  const handlePaste = (evt: React.ClipboardEvent<HTMLDivElement>) => {
    const clipboardFiles: File[] = [];
    for (const item of Array.from(evt.clipboardData.items)) {
      if (item.kind === "file") {
        const f = item.getAsFile();
        if (f) {
          const namedFile =
            f.name && f.name !== "image.png"
              ? f
              : new File([f], `pasted-image-${Date.now()}.png`, { type: f.type || "image/png" });
          clipboardFiles.push(namedFile);
        }
      }
    }
    if (clipboardFiles.length > 0) {
      evt.preventDefault();
      void uploadBatch(clipboardFiles);
    }
  };

  return (
    <div className="attachment-section" onPaste={handlePaste}>
      <div className="section-sub-header">
        <div>
          <h3>Attachments (Notes, Screenshots &amp; Documents)</h3>
          <p className="muted-small">
            Supports JPG, JPEG, PNG, WebP, PDF, TXT, MD, DOCX (max {formatBytes(maxFileSizeBytes)}).
            Drag &amp; drop, browse, or paste an image from clipboard.
          </p>
        </div>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={() => fileInputRef.current?.click()}
        >
          Browse Files
        </button>
      </div>

      <input
        ref={fileInputRef}
        type="file"
        multiple
        accept={ACCEPTED_EXTENSIONS.join(",")}
        className="sr-only"
        aria-label="Upload attachments"
        onChange={(e) => {
          const selected = e.target.files ? Array.from(e.target.files) : [];
          if (selected.length > 0) {
            void uploadBatch(selected);
          }
          e.target.value = "";
        }}
      />

      <div
        className={`dropzone ${isDragging ? "dropzone-active" : ""}`}
        tabIndex={0}
        role="region"
        aria-label="File drop and clipboard paste area"
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          const dropped = Array.from(e.dataTransfer.files);
          if (dropped.length > 0) {
            void uploadBatch(dropped);
          }
        }}
      >
        <p className="dropzone-text">
          Drop images or research documents here, or click <strong>Browse Files</strong>, or press{" "}
          <kbd>Ctrl+V</kbd> to paste a screenshot.
        </p>
      </div>

      {clientNotice && <div className="alert alert-warning">{clientNotice}</div>}

      {attachments.length > 0 && (
        <div className="attachment-list">
          {attachments.map((att) => {
            const name = att.serverItem?.sanitized_filename ?? att.file?.name ?? "Attachment";
            const size = att.serverItem?.size_bytes ?? att.file?.size ?? 0;
            const previewUrl =
              att.serverItem?.kind === "image"
                ? att.localPreviewUrl ?? apiClient.getAttachmentPreviewUrl(att.serverItem.attachment_id)
                : att.localPreviewUrl;

            return (
              <div key={att.localId} className="attachment-card">
                <div className="attachment-thumb">
                  {previewUrl ? (
                    <img src={previewUrl} alt={`Preview of ${name}`} />
                  ) : (
                    <span className="doc-badge">
                      {att.serverItem?.extension?.replace(".", "").toUpperCase() ?? "DOC"}
                    </span>
                  )}
                </div>
                <div className="attachment-meta">
                  <div className="attachment-name">{name}</div>
                  <div className="muted-small">
                    {formatBytes(size)}
                    {att.serverItem?.page_count ? ` • ${att.serverItem.page_count} page(s)` : ""}
                  </div>
                  {att.status === "uploading" && (
                    <div className="progress-bar" aria-label={`Uploading ${name}`}>
                      <div className="progress-fill" style={{ width: `${att.progress}%` }} />
                    </div>
                  )}
                  {att.status === "error" && (
                    <div className="error-text" role="alert">
                      {att.errorMessage}
                    </div>
                  )}
                  {att.serverItem?.warnings.map((w, i) => (
                    <div key={i} className="muted-small">
                      Note: {w}
                    </div>
                  ))}
                </div>
                <div className="attachment-actions">
                  {att.status === "uploaded" && att.serverItem && (
                    <button
                      type="button"
                      className="btn btn-outline btn-xs"
                      onClick={() => onRequestExtract(att.serverItem!)}
                    >
                      Extract Equations
                    </button>
                  )}
                  {att.status === "error" && att.file && (
                    <button
                      type="button"
                      className="btn btn-secondary btn-xs"
                      onClick={() => void handleRetry(att)}
                    >
                      Retry
                    </button>
                  )}
                  <button
                    type="button"
                    className="btn btn-danger-ghost btn-xs"
                    onClick={() => void handleRemove(att)}
                  >
                    Remove
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
