import "mathlive";
import { useEffect, useRef } from "react";

interface EquationEditorProps {
  value: string;
  onChange: (latex: string) => void;
}

export function EquationEditor({ value, onChange }: EquationEditorProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mathFieldRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const mf = document.createElement("math-field") as HTMLElement & {
      value: string;
    };
    mf.value = value;
    mf.style.width = "100%";
    mf.style.fontSize = "1.15rem";
    mf.style.padding = "0.65rem 0.75rem";
    mf.style.border = "1px solid #cbd5e1";
    mf.style.borderRadius = "8px";
    mf.style.backgroundColor = "#ffffff";

    const handleInput = () => {
      onChange(mf.value);
    };

    mf.addEventListener("input", handleInput);
    container.innerHTML = "";
    container.appendChild(mf);
    mathFieldRef.current = mf;

    return () => {
      mf.removeEventListener("input", handleInput);
      container.innerHTML = "";
      mathFieldRef.current = null;
    };
  }, []);

  useEffect(() => {
    const mf = mathFieldRef.current as (HTMLElement & { value: string }) | null;
    if (mf && mf.value !== value) {
      mf.value = value;
    }
  }, [value]);

  return (
    <section className="panel">
      <h2>Equation Input</h2>
      <p className="panel-subtitle">
        Enter a LaTeX expression using MathLive (solver not yet connected).
      </p>
      <div ref={containerRef} aria-label="Equation editor" />
      <div className="latex-preview">
        <span className="label">LaTeX:</span>{" "}
        <code>{value || "(empty)"}</code>
      </div>
    </section>
  );
}
