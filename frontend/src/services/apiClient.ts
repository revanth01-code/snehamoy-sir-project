import type {
  AnalyzeProblemRequest,
  AnalyzeProblemResponse,
  AttachmentUploadResponse,
  ChatRequestPayload,
  ChatResponsePayload,
  EquationRecord,
  EquationStatusResponse,
  ExtractionResponse,
  HealthResponse,
  ModelInfoResponse,
  SymbolRecord,
} from "../types/api";

export class ApiClientError extends Error {
  readonly status: number;
  readonly details?: unknown;

  constructor(message: string, status: number, details?: unknown) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.details = details;
  }
}

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL as string | undefined;
  return (configured && configured.trim() ? configured : "http://127.0.0.1:8000").replace(
    /\/+$/,
    "",
  );
}

interface RequestOptions {
  signal?: AbortSignal;
  timeoutMs?: number;
  retries?: number;
}

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  options: RequestOptions = {},
): Promise<T> {
  const baseUrl = getApiBaseUrl();
  const timeoutMs = options.timeoutMs ?? 15000;
  const maxRetries = options.retries ?? 0;

  let attempt = 0;
  while (true) {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), timeoutMs);
    const onExternalAbort = () => controller.abort();
    if (options.signal) {
      if (options.signal.aborted) {
        window.clearTimeout(timer);
        throw new ApiClientError("Request cancelled.", 0);
      }
      options.signal.addEventListener("abort", onExternalAbort, { once: true });
    }

    try {
      const response = await fetch(`${baseUrl}${path}`, {
        ...init,
        signal: controller.signal,
        headers: {
          Accept: "application/json",
          ...(init.body && !(init.body instanceof FormData)
            ? { "Content-Type": "application/json" }
            : {}),
          ...init.headers,
        },
      });

      window.clearTimeout(timer);
      if (options.signal) {
        options.signal.removeEventListener("abort", onExternalAbort);
      }

      if (!response.ok) {
        let detail: unknown = undefined;
        let msg = `HTTP ${response.status} ${response.statusText}`;
        try {
          detail = await response.json();
          if (
            detail &&
            typeof detail === "object" &&
            "detail" in detail &&
            typeof (detail as { detail: unknown }).detail === "string"
          ) {
            msg = (detail as { detail: string }).detail;
          }
        } catch {
          // ignore non-JSON error bodies
        }
        throw new ApiClientError(msg, response.status, detail);
      }

      return (await response.json()) as T;
    } catch (err) {
      window.clearTimeout(timer);
      if (options.signal) {
        options.signal.removeEventListener("abort", onExternalAbort);
      }

      const isAbort = err instanceof DOMException && err.name === "AbortError";
      const isNetwork = err instanceof TypeError;
      if ((isNetwork || isAbort) && attempt < maxRetries && !options.signal?.aborted) {
        attempt += 1;
        await new Promise((r) => window.setTimeout(r, 300 * attempt));
        continue;
      }

      if (err instanceof ApiClientError) {
        throw err;
      }
      if (isAbort) {
        throw new ApiClientError("Request timed out or was cancelled.", 0);
      }
      throw new ApiClientError(
        err instanceof Error ? err.message : "Backend network request failed.",
        0,
      );
    }
  }
}

export const apiClient = {
  getHealth(options?: RequestOptions): Promise<HealthResponse> {
    return requestJson<HealthResponse>("/api/v1/health", { method: "GET" }, { retries: 1, ...options });
  },

  getModelInfo(options?: RequestOptions): Promise<ModelInfoResponse> {
    return requestJson<ModelInfoResponse>("/api/v1/model-info", { method: "GET" }, { retries: 1, ...options });
  },

  listEquations(
    params?: { q?: string; category?: string; layer?: string },
    options?: RequestOptions,
  ): Promise<EquationRecord[]> {
    const search = new URLSearchParams();
    if (params?.q) search.set("q", params.q);
    if (params?.category) search.set("category", params.category);
    if (params?.layer) search.set("layer", params.layer);
    const qs = search.toString();
    return requestJson<EquationRecord[]>(
      `/api/v1/knowledge/equations${qs ? `?${qs}` : ""}`,
      { method: "GET" },
      options,
    );
  },

  getEquationStatus(equationId: string, options?: RequestOptions): Promise<EquationStatusResponse> {
    return requestJson<EquationStatusResponse>(
      `/api/v1/knowledge/equations/${encodeURIComponent(equationId)}/status`,
      { method: "GET" },
      options,
    );
  },

  listSymbols(
    params?: { q?: string; layer?: string },
    options?: RequestOptions,
  ): Promise<SymbolRecord[]> {
    const search = new URLSearchParams();
    if (params?.q) search.set("q", params.q);
    if (params?.layer) search.set("layer", params.layer);
    const qs = search.toString();
    return requestJson<SymbolRecord[]>(
      `/api/v1/knowledge/symbols${qs ? `?${qs}` : ""}`,
      { method: "GET" },
      options,
    );
  },

  analyzeProblem(
    payload: AnalyzeProblemRequest,
    options?: RequestOptions,
  ): Promise<AnalyzeProblemResponse> {
    return requestJson<AnalyzeProblemResponse>(
      "/api/v1/problems/analyze",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      options,
    );
  },

  uploadAttachments(
    files: File[],
    onProgress?: (percent: number) => void,
    signal?: AbortSignal,
  ): Promise<AttachmentUploadResponse> {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      const formData = new FormData();
      files.forEach((f) => formData.append("files", f));

      xhr.open("POST", `${getApiBaseUrl()}/api/v1/attachments`);
      xhr.setRequestHeader("Accept", "application/json");

      const abortHandler = () => xhr.abort();
      if (signal) {
        if (signal.aborted) {
          reject(new ApiClientError("Upload cancelled.", 0));
          return;
        }
        signal.addEventListener("abort", abortHandler, { once: true });
      }

      xhr.upload.onprogress = (evt) => {
        if (evt.lengthComputable && onProgress) {
          onProgress(Math.round((evt.loaded / evt.total) * 100));
        }
      };

      xhr.onload = () => {
        if (signal) signal.removeEventListener("abort", abortHandler);
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            resolve(JSON.parse(xhr.responseText) as AttachmentUploadResponse);
          } catch {
            reject(new ApiClientError("Invalid JSON response from upload endpoint.", xhr.status));
          }
        } else {
          let msg = `Upload failed (HTTP ${xhr.status})`;
          try {
            const parsed = JSON.parse(xhr.responseText) as { detail?: string };
            if (parsed.detail) msg = parsed.detail;
          } catch {
            // ignore
          }
          reject(new ApiClientError(msg, xhr.status));
        }
      };

      xhr.onerror = () => {
        if (signal) signal.removeEventListener("abort", abortHandler);
        reject(new ApiClientError("Network error while uploading files.", 0));
      };

      xhr.onabort = () => {
        if (signal) signal.removeEventListener("abort", abortHandler);
        reject(new ApiClientError("File upload cancelled.", 0));
      };

      xhr.send(formData);
    });
  },

  extractAttachment(attachmentId: string, options?: RequestOptions): Promise<ExtractionResponse> {
    return requestJson<ExtractionResponse>(
      `/api/v1/attachments/${encodeURIComponent(attachmentId)}/extract`,
      { method: "POST" },
      options,
    );
  },

  deleteAttachment(attachmentId: string, options?: RequestOptions): Promise<{ deleted: boolean }> {
    return requestJson<{ deleted: boolean }>(
      `/api/v1/attachments/${encodeURIComponent(attachmentId)}`,
      { method: "DELETE" },
      options,
    );
  },

  getAttachmentPreviewUrl(attachmentId: string): string {
    return `${getApiBaseUrl()}/api/v1/attachments/${encodeURIComponent(attachmentId)}/preview`;
  },

  sendChat(
    payload: ChatRequestPayload,
    options?: RequestOptions,
  ): Promise<ChatResponsePayload> {
    return requestJson<ChatResponsePayload>(
      "/api/v1/chat",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      options,
    );
  },

  resetChat(
    conversationId: string,
    options?: RequestOptions,
  ): Promise<{ conversation_id: string; cleared: boolean }> {
    return requestJson<{ conversation_id: string; cleared: boolean }>(
      `/api/v1/chat/${encodeURIComponent(conversationId)}`,
      { method: "DELETE" },
      options,
    );
  },
};
