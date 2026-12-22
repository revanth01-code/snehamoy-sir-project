import { useCallback, useEffect, useState } from "react";
import type { WorkspaceEquationItem } from "../components/equation_editor/MultiEquationEditor";
import { EquationLibrary } from "../components/knowledge/EquationLibrary";
import { SymbolLibrary } from "../components/knowledge/SymbolLibrary";
import { VerificationCorrectionPanel } from "../components/scope_status/VerificationCorrectionPanel";
import { SettingsPanel } from "../components/settings/SettingsPanel";
import { DerivationViewer } from "../components/derivation_viewer/DerivationViewer";
import type { TargetSelectionState } from "../components/workspace/TargetSelector";
import { DEV_DERIVATION_FIXTURE } from "../fixtures/devFixtures";
import { WorkspacePage } from "../pages/WorkspacePage";
import { apiClient } from "../services/apiClient";
import type {
  DerivationResultContract,
  EquationRecord,
  HealthResponse,
  ModelInfoResponse,
  SymbolRecord,
} from "../types/api";
import "./App.css";

type NavView = "workspace" | "equations" | "symbols" | "verification" | "settings";

export function App() {
  const [activeView, setActiveView] = useState<NavView>("workspace");
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [darkMode, setDarkMode] = useState(false);
  const [devFixturesEnabled, setDevFixturesEnabled] = useState(false);

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [modelInfo, setModelInfo] = useState<ModelInfoResponse | null>(null);
  const [backendError, setBackendError] = useState<string | null>(null);

  const [equations, setEquations] = useState<EquationRecord[]>([]);
  const [equationsLoading, setEquationsLoading] = useState(true);
  const [equationsError, setEquationsError] = useState<string | null>(null);

  const [symbols, setSymbols] = useState<SymbolRecord[]>([]);
  const [symbolsLoading, setSymbolsLoading] = useState(true);
  const [symbolsError, setSymbolsError] = useState<string | null>(null);

  const [inputEquations, setInputEquations] = useState<WorkspaceEquationItem[]>([
    {
      localId: "init_1",
      expression: "",
      inputFormat: "latex",
    },
  ]);

  const [target, setTarget] = useState<TargetSelectionState>({
    mode: "kb_equation",
    equationId: "",
    naturalLanguageTarget: "",
    customLatexTarget: "",
  });

  const [standaloneDerivation, setStandaloneDerivation] =
    useState<DerivationResultContract | null>(null);

  const loadBackendData = useCallback(async () => {
    setBackendError(null);
    setEquationsLoading(true);
    setSymbolsLoading(true);
    setEquationsError(null);
    setSymbolsError(null);

    try {
      const [h, m] = await Promise.all([apiClient.getHealth(), apiClient.getModelInfo()]);
      setHealth(h);
      setModelInfo(m);
    } catch (err) {
      setBackendError(err instanceof Error ? err.message : "Backend connection failed.");
    }

    try {
      const eqs = await apiClient.listEquations();
      setEquations(eqs);
    } catch (err) {
      setEquationsError(
        err instanceof Error ? err.message : "Failed to load knowledge-base equations.",
      );
    } finally {
      setEquationsLoading(false);
    }

    try {
      const syms = await apiClient.listSymbols();
      setSymbols(syms);
    } catch (err) {
      setSymbolsError(
        err instanceof Error ? err.message : "Failed to load registered symbols.",
      );
    } finally {
      setSymbolsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadBackendData();
  }, [loadBackendData]);

  const handleAddInputEquationFromKb = (eq: EquationRecord) => {
    const latex = eq.computational_latex ?? eq.latex;
    const filtered = inputEquations.filter((item) => item.expression.trim() !== "");
    setInputEquations([
      ...filtered,
      {
        localId: `kb_${eq.id}_${Date.now()}`,
        expression: latex,
        inputFormat: "latex",
        sourceLabel: `${eq.id} (Eq. ${eq.original_equation_number})`,
      },
    ]);
    setActiveView("workspace");
  };

  const handleSelectTargetFromKb = (eq: EquationRecord) => {
    setTarget({
      ...target,
      mode: "kb_equation",
      equationId: eq.id,
    });
    setActiveView("workspace");
  };

  const navItems: Array<{ id: NavView; label: string; count?: number }> = [
    { id: "workspace", label: "Research Workspace" },
    { id: "equations", label: "Equation Library", count: equations.length || undefined },
    { id: "symbols", label: "Symbol Library", count: symbols.length || undefined },
    { id: "verification", label: "Verification & Corrections" },
    { id: "settings", label: "Settings & Status" },
  ];

  return (
    <div className={`app-shell ${darkMode ? "theme-dark" : "theme-light"}`}>
      <header className="app-header">
        <div className="header-left">
          <button
            type="button"
            className="btn btn-ghost btn-sm mobile-menu-btn"
            aria-label="Toggle navigation menu"
            aria-expanded={mobileNavOpen}
            onClick={() => setMobileNavOpen((prev) => !prev)}
          >
            ☰
          </button>
          <div>
            <h1>Rayleigh Wave AI</h1>
            <p className="app-subtitle">
              Deterministic Mathematical Research Assistant • Pradhan et al. (2023)
            </p>
          </div>
        </div>

        <div className="header-status-group">
          <span className="badge badge-info">Scope: Medium 1 (M1)</span>
          <span className={`badge ${backendError ? "badge-danger" : "badge-success"}`}>
            {backendError ? "Backend: Offline" : "Backend: Connected"}
          </span>
          <span className="badge badge-neutral">
            AI/OCR: {health?.components?.ocr_extraction ?? "unconfigured"}
          </span>
        </div>
      </header>

      <div className="app-body">
        <aside className={`sidebar ${mobileNavOpen ? "sidebar-open" : ""}`} aria-label="Main navigation">
          <nav className="nav-list">
            {navItems.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`nav-item ${activeView === item.id ? "nav-item-active" : ""}`}
                onClick={() => {
                  setActiveView(item.id);
                  setMobileNavOpen(false);
                }}
              >
                <span>{item.label}</span>
                {item.count !== undefined && <span className="nav-count">{item.count}</span>}
              </button>
            ))}
          </nav>

          <div className="sidebar-footer">
            <div className="sidebar-scope-card">
              <strong>Active Scope</strong>
              <p>M1 Nonlocal FGTI Layer (Eqs. 1–18). M2 &amp; Eq. (49) dispersion disabled.</p>
            </div>
          </div>
        </aside>

        <main className="main-content">
          {backendError && (
            <div className="alert alert-error global-banner" role="alert">
              <div>
                <strong>Backend Unavailable:</strong> {backendError}
              </div>
              <button
                type="button"
                className="btn btn-secondary btn-xs"
                onClick={() => void loadBackendData()}
              >
                Retry
              </button>
            </div>
          )}

          {activeView === "workspace" && (
            <WorkspacePage
              equations={equations}
              inputEquations={inputEquations}
              onInputEquationsChange={setInputEquations}
              target={target}
              onTargetChange={setTarget}
              devFixturesEnabled={devFixturesEnabled}
            />
          )}

          {activeView === "equations" && (
            <EquationLibrary
              equations={equations}
              loading={equationsLoading}
              error={equationsError}
              onRetry={() => void loadBackendData()}
              onAddInputEquation={handleAddInputEquationFromKb}
              onSelectTargetEquation={handleSelectTargetFromKb}
            />
          )}

          {activeView === "symbols" && (
            <SymbolLibrary
              symbols={symbols}
              loading={symbolsLoading}
              error={symbolsError}
              onRetry={() => void loadBackendData()}
            />
          )}

          {activeView === "verification" && (
            <div className="workspace-stack">
              <VerificationCorrectionPanel equations={equations} />
              <DerivationViewer
                result={standaloneDerivation}
                devFixturesEnabled={devFixturesEnabled}
                onLoadDevFixture={() => setStandaloneDerivation(DEV_DERIVATION_FIXTURE)}
                onClearFixture={() => setStandaloneDerivation(null)}
              />
            </div>
          )}

          {activeView === "settings" && (
            <SettingsPanel
              health={health}
              modelInfo={modelInfo}
              backendError={backendError}
              darkMode={darkMode}
              onToggleDarkMode={() => setDarkMode((d) => !d)}
              devFixturesEnabled={devFixturesEnabled}
              onToggleDevFixtures={() => setDevFixturesEnabled((f) => !f)}
              onRefreshBackend={() => void loadBackendData()}
            />
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
