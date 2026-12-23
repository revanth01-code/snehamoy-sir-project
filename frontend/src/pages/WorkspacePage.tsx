import { useRef, useState } from "react";
import { AttachmentDropzone, type ManagedAttachment } from "../components/attachments/AttachmentDropzone";
import { ChatAssistantPanel, type ChatTurnItem } from "../components/chat/ChatAssistantPanel";
import { DerivationViewer } from "../components/derivation_viewer/DerivationViewer";
import {
  MultiEquationEditor,
  type WorkspaceEquationItem,
} from "../components/equation_editor/MultiEquationEditor";
import { ExtractedEquationReview } from "../components/extraction/ExtractedEquationReview";
import { AnalysisResultPanel } from "../components/scope_status/AnalysisResultPanel";
import {
  ParameterAssumptionEditor,
  type UserParameterEntry,
} from "../components/workspace/ParameterAssumptionEditor";
import {
  TargetSelector,
  type TargetSelectionState,
} from "../components/workspace/TargetSelector";
import { buildDevOcrFixture, DEV_DERIVATION_FIXTURE } from "../fixtures/devFixtures";
import { apiClient, ApiClientError } from "../services/apiClient";
import type {
  AnalyzeProblemRequest,
  AnalyzeProblemResponse,
  AttachmentUploadItem,
  DerivationResultContract,
  EquationRecord,
  ExtractionResponse,
  MissingInputInfo,
} from "../types/api";

interface WorkspacePageProps {
  equations: EquationRecord[];
  inputEquations: WorkspaceEquationItem[];
  onInputEquationsChange: (next: WorkspaceEquationItem[]) => void;
  target: TargetSelectionState;
  onTargetChange: (next: TargetSelectionState) => void;
  devFixturesEnabled: boolean;
}

export function WorkspacePage({
  equations,
  inputEquations,
  onInputEquationsChange,
  target,
  onTargetChange,
  devFixturesEnabled,
}: WorkspacePageProps) {
  const [instructions, setInstructions] = useState("");
  const [parameters, setParameters] = useState<UserParameterEntry[]>([]);
  const [assumptions, setAssumptions] = useState<string[]>([]);
  const [attachments, setAttachments] = useState<ManagedAttachment[]>([]);

  const [reviewAttachment, setReviewAttachment] = useState<AttachmentUploadItem | null>(null);
  const [extraction, setExtraction] = useState<ExtractionResponse | null>(null);
  const [extractLoading, setExtractLoading] = useState(false);
  const [extractError, setExtractError] = useState<string | null>(null);

  const [analysis, setAnalysis] = useState<AnalyzeProblemResponse | null>(null);
  const [analyzeLoading, setAnalyzeLoading] = useState(false);
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);
  const analyzeAbortRef = useRef<AbortController | null>(null);

  const [derivationResult, setDerivationResult] = useState<DerivationResultContract | null>(null);

  const [conversationId, setConversationId] = useState<string | null>(null);
  const [chatTurns, setChatTurns] = useState<ChatTurnItem[]>([]);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);

  const sendChatTurn = async (opts: {
    message: string;
    confirmIds?: string[];
    rejectIds?: string[];
    newConversation?: boolean;
  }) => {
    setChatLoading(true);
    setChatError(null);

    if (opts.message) {
      setChatTurns((prev) => [
        ...prev,
        { id: `u_${Date.now()}`, role: "user", text: opts.message },
      ]);
    }

    const validEqs = inputEquations
      .filter((eq) => eq.expression.trim().length > 0)
      .map((eq) => ({
        input_format: eq.inputFormat,
        expression: eq.expression.trim(),
      }));

    const paramMap: AnalyzeProblemRequest["parameters"] = {};
    for (const p of parameters) {
      const key = p.symbol.trim();
      if (key) {
        paramMap[key] = p.data;
      }
    }

    const uploadedAttachmentIds = attachments
      .filter((a) => a.status === "uploaded" && a.serverItem)
      .map((a) => a.serverItem!.attachment_id);

    try {
      const res = await apiClient.sendChat({
        conversation_id: opts.newConversation ? null : conversationId,
        new_conversation: Boolean(opts.newConversation),
        message: opts.message,
        equations: validEqs,
        target_equation_id:
          target.mode === "kb_equation" && target.equationId ? target.equationId : null,
        parameters: paramMap,
        assumptions,
        attachment_ids: uploadedAttachmentIds,
        confirm_extraction_ids: opts.confirmIds ?? [],
        reject_extraction_ids: opts.rejectIds ?? [],
      });
      setConversationId(res.conversation_id);
      setChatTurns((prev) => [
        ...prev,
        {
          id: `a_${Date.now()}`,
          role: "assistant",
          text: res.assistant_message,
          response: res,
        },
      ]);
    } catch (err) {
      setChatError(
        err instanceof ApiClientError ? err.message : "Failed to reach /api/v1/chat.",
      );
    } finally {
      setChatLoading(false);
    }
  };

  const handleNewConversation = () => {
    const prevId = conversationId;
    setConversationId(null);
    setChatTurns([]);
    setChatError(null);
    setAnalysis(null);
    setDerivationResult(null);
    if (prevId) {
      void apiClient.resetChat(prevId).catch(() => {});
    }
  };

  const handleRequestExtract = async (item: AttachmentUploadItem) => {
    setReviewAttachment(item);
    setExtraction(null);
    setExtractError(null);
    setExtractLoading(true);
    try {
      const res = await apiClient.extractAttachment(item.attachment_id);
      setExtraction(res);
    } catch (err) {
      setExtractError(
        err instanceof ApiClientError ? err.message : "Extraction request failed.",
      );
    } finally {
      setExtractLoading(false);
    }
  };

  const handleConfirmExtracted = (
    confirmed: Array<{ latex: string; sourceLabel: string }>,
  ) => {
    const newItems: WorkspaceEquationItem[] = confirmed.map((c, idx) => ({
      localId: `ext_${Date.now()}_${idx}`,
      expression: c.latex,
      inputFormat: "latex",
      sourceLabel: c.sourceLabel,
    }));
    onInputEquationsChange([...inputEquations, ...newItems]);
    setReviewAttachment(null);
    setExtraction(null);
  };

  const buildAnalyzePayload = (): AnalyzeProblemRequest => {
    const validEqs = inputEquations
      .filter((eq) => eq.expression.trim().length > 0)
      .map((eq) => ({
        input_format: eq.inputFormat,
        expression: eq.expression.trim(),
      }));

    const targetDesc =
      target.mode === "kb_equation" && target.equationId
        ? `Target equation: ${target.equationId}`
        : target.mode === "natural_language" && target.naturalLanguageTarget.trim()
          ? `Target goal: ${target.naturalLanguageTarget.trim()}`
          : target.mode === "custom_latex" && target.customLatexTarget.trim()
            ? `Target expression: ${target.customLatexTarget.trim()}`
            : "";

    const combinedDesc = [instructions.trim(), targetDesc].filter(Boolean).join("\n");

    const paramMap: AnalyzeProblemRequest["parameters"] = {};
    for (const p of parameters) {
      const key = p.symbol.trim();
      if (key) {
        paramMap[key] = p.data;
      }
    }

    const requestedOutputs: string[] = [];
    if (target.mode === "kb_equation" && target.equationId) {
      requestedOutputs.push(target.equationId);
    }

    return {
      problem: {
        description: combinedDesc,
        equations: validEqs,
        task: "analyze",
        requested_outputs: requestedOutputs,
      },
      model: {
        upper_medium: "nonlocal_fg_transversely_isotropic",
        lower_medium: null,
        locality: "nonlocal",
        grading: "exponential",
      },
      parameters: paramMap,
      assumptions,
      conditions: [],
    };
  };

  const handleAnalyze = async () => {
    if (analyzeAbortRef.current) {
      analyzeAbortRef.current.abort();
    }
    const controller = new AbortController();
    analyzeAbortRef.current = controller;

    setAnalyzeLoading(true);
    setAnalyzeError(null);
    try {
      const payload = buildAnalyzePayload();
      const res = await apiClient.analyzeProblem(payload, { signal: controller.signal });
      setAnalysis(res);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 0 && controller.signal.aborted) {
        return;
      }
      setAnalyzeError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to analyze problem against backend.",
      );
    } finally {
      setAnalyzeLoading(false);
    }
  };

  const handleAddMissingParameter = (missing: MissingInputInfo) => {
    if (parameters.some((p) => p.symbol.trim() === missing.symbol)) return;
    setParameters([
      ...parameters,
      {
        symbol: missing.symbol,
        data: {
          value: null,
          unit: missing.expected_unit,
          layer: missing.layer,
          symbolic: false,
          source: "user_supplied",
        },
      },
    ]);
  };

  const handleAddMissingAssumption = (assumption: string) => {
    if (!assumptions.includes(assumption)) {
      setAssumptions([...assumptions, assumption]);
    }
  };

  return (
    <div className="workspace-stack">
      <ChatAssistantPanel
        turns={chatTurns}
        conversationId={conversationId}
        loading={chatLoading}
        error={chatError}
        onSendMessage={(msg) => void sendChatTurn({ message: msg })}
        onConfirmExtraction={(cid) =>
          void sendChatTurn({ message: "Confirmed extracted equation.", confirmIds: [cid] })
        }
        onRejectExtraction={(cid) =>
          void sendChatTurn({ message: "Rejected extracted equation.", rejectIds: [cid] })
        }
        onNewConversation={handleNewConversation}
      />

      <section className="panel">
        <div className="panel-header-row">
          <div>
            <h2>M1 Multimodal Research Composer</h2>
            <p className="panel-subtitle">
              Combine natural-language instructions, MathLive equations, knowledge-base equations,
              and uploaded notes/documents for deterministic M1 analysis.
            </p>
          </div>
          <span className="badge badge-info">Active Medium: M1 (Eqs. 1–18)</span>
        </div>

        <div className="composer-block">
          <label htmlFor="nl-instructions" className="field-label">
            Natural-Language Mathematical Instructions
          </label>
          <textarea
            id="nl-instructions"
            className="text-area"
            rows={2}
            placeholder="Describe what you want to analyze or derive in Medium 1 (e.g., Derive M1 governing equations (6)–(7) from equilibrium and nonlocal constitutive relations)..."
            value={instructions}
            onChange={(e) => setInstructions(e.target.value)}
          />
        </div>

        <div className="composer-block">
          <MultiEquationEditor
            equations={inputEquations}
            onChange={onInputEquationsChange}
          />
        </div>

        <div className="composer-block">
          <TargetSelector
            equations={equations}
            target={target}
            onChange={onTargetChange}
          />
        </div>

        <div className="composer-block">
          <ParameterAssumptionEditor
            parameters={parameters}
            onParametersChange={setParameters}
            assumptions={assumptions}
            onAssumptionsChange={setAssumptions}
          />
        </div>

        <div className="composer-block">
          <AttachmentDropzone
            attachments={attachments}
            onChange={setAttachments}
            onRequestExtract={handleRequestExtract}
          />
        </div>

        <div className="composer-submit-row">
          <button
            type="button"
            className="btn btn-primary"
            disabled={analyzeLoading}
            onClick={() => void handleAnalyze()}
          >
            {analyzeLoading ? "Analyzing..." : "Analyze Input & Scope"}
          </button>
          {analyzeLoading && (
            <button
              type="button"
              className="btn btn-outline"
              onClick={() => analyzeAbortRef.current?.abort()}
            >
              Cancel
            </button>
          )}
          <span className="muted-small">
            {attachments.filter((a) => a.status === "uploaded").length} attachment(s) ready •{" "}
            {inputEquations.filter((e) => e.expression.trim()).length} equation(s)
          </span>
        </div>
      </section>

      <ExtractedEquationReview
        attachment={reviewAttachment}
        extraction={extraction}
        loading={extractLoading}
        error={extractError}
        devFixturesEnabled={devFixturesEnabled}
        onLoadDevFixture={() => {
          if (reviewAttachment) {
            setExtraction(buildDevOcrFixture(reviewAttachment.attachment_id));
          }
        }}
        onConfirmEquations={handleConfirmExtracted}
        onClose={() => {
          setReviewAttachment(null);
          setExtraction(null);
          setExtractError(null);
        }}
      />

      <div className="results-two-col">
        <AnalysisResultPanel
          analysis={analysis}
          loading={analyzeLoading}
          error={analyzeError}
          onAddMissingParameter={handleAddMissingParameter}
          onAddMissingAssumption={handleAddMissingAssumption}
        />

        <DerivationViewer
          result={derivationResult}
          devFixturesEnabled={devFixturesEnabled}
          onLoadDevFixture={() => setDerivationResult(DEV_DERIVATION_FIXTURE)}
          onClearFixture={() => setDerivationResult(null)}
        />
      </div>
    </div>
  );
}
