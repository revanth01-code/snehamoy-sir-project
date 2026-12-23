import { getApiBaseUrl } from "../../services/apiClient";
import type { HealthResponse } from "../../types/api";

interface SettingsModalProps {
  open: boolean;
  onClose: () => void;
  health: HealthResponse | null;
  backendError: string | null;
  darkMode: boolean;
  onToggleDarkMode: () => void;
  devFixturesEnabled: boolean;
  onToggleDevFixtures: () => void;
  onRefreshBackend: () => void;
}

export function SettingsModal({
  open,
  onClose,
  health,
  backendError,
  darkMode,
  onToggleDarkMode,
  devFixturesEnabled,
  onToggleDevFixtures,
  onRefreshBackend,
}: SettingsModalProps) {
  if (!open) return null;

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Settings and Diagnostics">
      <div className="modal-card modal-card-sm">
        <div className="modal-header">
          <h3>Settings &amp; Diagnostics</h3>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
            Close
          </button>
        </div>

        <div className="settings-modal-body">
          <div className="info-card">
            <div className="panel-header-row">
              <strong>System Connection</strong>
              <button type="button" className="btn btn-secondary btn-xs" onClick={onRefreshBackend}>
                Refresh
              </button>
            </div>
            <dl className="kv-list">
              <dt>API Base URL</dt>
              <dd>
                <code>{getApiBaseUrl()}</code>
              </dd>
              <dt>Backend</dt>
              <dd>{backendError ? `Unavailable (${backendError})` : health?.status ?? "Checking..."}</dd>
              <dt>Active Scope</dt>
              <dd>Medium 1 (M1) — Eqs. (1)–(18)</dd>
              <dt>AI Planner (Member 2)</dt>
              <dd>{health?.components?.ai_model ?? "not_configured"}</dd>
              <dt>OCR Extraction (Member 2)</dt>
              <dd>{health?.components?.ocr_extraction ?? "unconfigured"}</dd>
            </dl>
          </div>

          <div className="info-card toggle-row">
            <div>
              <strong>Dark Theme</strong>
              <p className="muted-small">Low-glare dark mode for extended reading.</p>
            </div>
            <button type="button" className="btn btn-outline btn-xs" onClick={onToggleDarkMode}>
              {darkMode ? "Light" : "Dark"}
            </button>
          </div>

          <div className="info-card toggle-row">
            <div>
              <strong>Development-Only UI Fixtures</strong>
              <p className="muted-small">
                Preview OCR confirmation and derivation UI contracts while Members 1 &amp; 2
                services are pending. Never used in production calculations.
              </p>
            </div>
            <button
              type="button"
              className={`btn btn-xs ${devFixturesEnabled ? "btn-primary" : "btn-outline"}`}
              onClick={onToggleDevFixtures}
            >
              {devFixturesEnabled ? "Enabled" : "Disabled"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
