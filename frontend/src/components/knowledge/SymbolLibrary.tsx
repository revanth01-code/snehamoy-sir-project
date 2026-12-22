import { useMemo, useState } from "react";
import type { SymbolRecord } from "../../types/api";
import { KatexRenderer } from "../../utils/KatexRenderer";

interface SymbolLibraryProps {
  symbols: SymbolRecord[];
  loading: boolean;
  error: string | null;
  onRetry: () => void;
}

export function SymbolLibrary({
  symbols,
  loading,
  error,
  onRetry,
}: SymbolLibraryProps) {
  const [search, setSearch] = useState("");
  const [layerFilter, setLayerFilter] = useState("all");

  const layers = useMemo(() => {
    const set = new Set<string>();
    symbols.forEach((s) => set.add(s.layer));
    return ["all", ...Array.from(set).sort()];
  }, [symbols]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return symbols.filter((sym) => {
      if (layerFilter !== "all" && sym.layer !== layerFilter) {
        return false;
      }
      if (!q) return true;
      return (
        sym.id.toLowerCase().includes(q) ||
        sym.canonical_symbol.toLowerCase().includes(q) ||
        sym.description.toLowerCase().includes(q) ||
        sym.role.toLowerCase().includes(q) ||
        sym.unit.toLowerCase().includes(q) ||
        sym.component_patterns.some((p) => p.toLowerCase().includes(q))
      );
    });
  }, [symbols, layerFilter, search]);

  if (loading) {
    return (
      <section className="panel" aria-busy="true">
        <h2>Symbol Library</h2>
        <p className="muted-text">Loading registered symbols from backend...</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="panel">
        <h2>Symbol Library</h2>
        <div className="alert alert-error" role="alert">
          <p>{error}</p>
          <button type="button" className="btn btn-secondary btn-sm" onClick={onRetry}>
            Retry loading symbols
          </button>
        </div>
      </section>
    );
  }

  return (
    <section className="panel">
      <div className="panel-header-row">
        <div>
          <h2>Symbol Library</h2>
          <p className="panel-subtitle">
            Registered mathematical symbols, units, roles, and indexed component patterns
            (distinct indices and prime notation are preserved).
          </p>
        </div>
        <span className="count-pill">{filtered.length} shown / {symbols.length} total</span>
      </div>

      <div className="filter-bar">
        <input
          type="search"
          className="text-input"
          aria-label="Search symbols"
          placeholder="Search symbol ID, description, unit, role, or indexed pattern..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          className="select-input"
          aria-label="Filter symbols by layer"
          value={layerFilter}
          onChange={(e) => setLayerFilter(e.target.value)}
        >
          {layers.map((layer) => (
            <option key={layer} value={layer}>
              {layer === "all" ? "All Layers" : `Layer: ${layer}`}
            </option>
          ))}
        </select>
      </div>

      {filtered.length === 0 ? (
        <div className="empty-state">No registered symbols match your query.</div>
      ) : (
        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th>Symbol</th>
                <th>ID &amp; Patterns</th>
                <th>Description</th>
                <th>Unit</th>
                <th>Layer</th>
                <th>Role</th>
                <th>Equations</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((sym) => (
                <tr key={sym.id}>
                  <td className="symbol-cell">
                    <KatexRenderer latex={sym.latex} />
                  </td>
                  <td>
                    <div className="mono-id">{sym.id}</div>
                    {sym.component_patterns.length > 0 && (
                      <div className="pattern-list">
                        Patterns: {sym.component_patterns.join(", ")}
                      </div>
                    )}
                  </td>
                  <td>
                    <div>{sym.description}</div>
                    {sym.restrictions && (
                      <div className="muted-small">Restriction: {sym.restrictions}</div>
                    )}
                  </td>
                  <td>
                    <code>{sym.unit}</code>
                  </td>
                  <td>
                    <span className="badge badge-info">{sym.layer}</span>
                  </td>
                  <td>{sym.role}</td>
                  <td className="eq-ref-cell">
                    {sym.equations.length > 0 ? sym.equations.join(", ") : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
