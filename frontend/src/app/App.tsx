import { WorkspacePage } from "../pages/WorkspacePage";
import "./App.css";

export function App() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <h1>Rayleigh Wave AI</h1>
          <p className="app-subtitle">
            Research-paper-based mathematical analysis environment (Phase 1 Shell)
          </p>
        </div>
        <span className="status-badge">Phase 1: Initialized</span>
      </header>
      <WorkspacePage />
    </div>
  );
}

export default App;
