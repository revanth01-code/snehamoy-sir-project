import { getApiBaseUrl } from "../../services/apiClient";
import type { HealthResponse, ModelInfoResponse } from "../../types/api";

interface SettingsPanelProps {
  health: HealthResponse | null;
  modelInfo: ModelInfoResponse | null;
  backendError: string | null;
  darkMode: boolean;
  onToggleDarkMode: () => void;
  devFixturesEnabled: boolean;
  onToggleDevFixtures: () => void;
  onRefreshBackend: () => void;
}

export function SettingsPanel({
  health,
  modelInfo,
  backendError,
  darkMode,
  onToggleDarkMode,
  devFixturesEnabled,
  onToggleDevFixtures,
  onRefreshBackend,
}: SettingsPanelProps) {
  return (
    <section className="panel">
      <div className="panel-header-row">
        <div>
          <h2>Settings &amp; System Status</h2>
          <p className="panel-subtitle">
            Runtime configuration, backend connectivity, and team-module integration status.
          </p>
        </div>
        <button type="button" className="btn btn-secondary btn-sm" onClick={onRefreshBackend}>
          Refresh Connection
        </button>
      </div>

      <div className="settings-grid">
        <div className="info-card">
          <h3>Backend API Configuration</h3>
          <dl className="kv-list">
            <dt>Configured API Base URL</dt>
            <dd>
              <code>{getApiBaseUrl()}</code>
            </dd>
            <dt>API Status</dt>
            <dd>{backendError ? `Unavailable (${backendError})` : health?.status ?? "Checking..."}</dd>
            <dt>Knowledge Base</dt>
            <dd>{health?.components?.knowledge_base ?? "Unavailable"}</dd>
            <dt>AI Reasoning Model (Member 2)</dt>
            <dd>{health?.components?.ai_model ?? "not_configured"}</dd>
            <dt>OCR / Vision Extraction (Member 2)</dt>
            <dd>{health?.components?.ocr_extraction ?? "unconfigured"}</dd>
          </dl>
        </div>

        <div className="info-card">
          <h3>Foundation Paper &amp; Active Scope</h3>
          {modelInfo ? (
            <dl className="kv-list">
              <dt>Paper</dt>
              <dd>{modelInfo.title} ({modelInfo.publication_year})</dd>
              <dt>Journal</dt>
              <dd>{modelInfo.journal}</dd>
              <dt>Active Prototype Scope</dt>
              <dd>Medium 1 (M1) — Upper nonlocal functionally graded transversely isotropic layer, Eqs. (1)–(18)</dd>
              <dt>KB Counts</dt>
              <dd>
                {modelInfo.counts.equations} equations, {modelInfo.counts.symbols} symbols,{" "}
                {modelInfo.counts.assumptions} assumptions, {modelInfo.counts.corrections} corrections
              </dd>
            </dl>
          ) : (
            <p className="muted-text">Model metadata unavailable while backend is disconnected.</p>
          )}
        </div>

        <div className="info-card">
          <h3>Interface Preferences</h3>
          <div className="toggle-row">
            <div>
              <strong>Dark Theme</strong>
              <p className="muted-small">Toggle comfortable low-glare dark mode.</p>
            </div>
            <button type="button" className="btn btn-outline btn-sm" onClick={onToggleDarkMode}>
              {darkMode ? "Switch to Light" : "Switch to Dark"}
            </button>
          </div>
        </div>

        <div className="info-card">
          <h3>Independent Development Fixtures (Member 3)</h3>
          <div className="toggle-row">
            <div>
              <strong>Enable Development UI Fixtures</strong>
              <p className="muted-small">
                Allows previewing clearly labelled non-production OCR extraction and derivation UI
                states while Members 1 &amp; 2 modules are still in progress. Never enters
                production calculations.
              </p>
            </div>
            <button
              type="button"
              className={`btn btn-sm ${devFixturesEnabled ? "btn-primary" : "btn-outline"}`}
              onClick={onToggleDevFixtures}
            >
              {devFixturesEnabled ? "Fixtures Enabled" : "Enable Fixtures"}
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
