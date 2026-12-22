import "mathlive";
import { useEffect, useRef, useState } from "react";

interface EquationEditorProps {
  value: string;
  onChange: (latex: string) => void;
  label?: string;
  placeholder?: string;
  compact?: boolean;
}

const QUICK_PALETTE: Array<{ label: string; snippet: string; title: string }> = [
  { label: "a/b", snippet: "\\frac{#0}{#?}", title: "Fraction" },
  { label: "x^n", snippet: "^{#0}", title: "Superscript / Power" },
  { label: "x_i", snippet: "_{#0}", title: "Subscript" },
  { label: "x'", snippet: "'", title: "Prime notation" },
  { label: "√x", snippet: "\\sqrt{#0}", title: "Square root" },
  { label: "∂/∂z", snippet: "\\frac{\\partial #0}{\\partial z}", title: "Partial derivative" },
  { label: "∫", snippet: "\\int_{#0}^{#?} ", title: "Integral" },
  { label: "[2×2]", snippet: "\\begin{bmatrix} #0 & #? \\\\ #? & #? \\end{bmatrix}", title: "Matrix" },
  { label: "e^x", snippet: "e^{#0}", title: "Exponential" },
  { label: "σ", snippet: "\\sigma", title: "Sigma" },
  { label: "ε", snippet: "\\varepsilon", title: "Epsilon" },
  { label: "ω", snippet: "\\omega", title: "Omega" },
  { label: "ρ", snippet: "\\rho", title: "Rho" },
  { label: "i", snippet: "i", title: "Imaginary unit i" },
];

type MathFieldElement = HTMLElement & {
  value: string;
  insert?: (s: string) => void;
  focus?: () => void;
};

export function EquationEditor({
  value,
  onChange,
  label = "Equation",
  placeholder = "Enter LaTeX or use visual editor...",
  compact = false,
}: EquationEditorProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mathFieldRef = useRef<MathFieldElement | null>(null);
  const onChangeRef = useRef(onChange);
  onChangeRef.current = onChange;

  const [mode, setMode] = useState<"visual" | "raw">("visual");

  useEffect(() => {
    const container = containerRef.current;
    if (!container || mode !== "visual") return;

    const mf = document.createElement("math-field") as MathFieldElement;
    mf.value = value;
    mf.setAttribute("aria-label", label);
    mf.style.width = "100%";
    mf.style.fontSize = compact ? "1rem" : "1.12rem";
    mf.style.padding = "0.55rem 0.75rem";
    mf.style.border = "1px solid var(--border-strong, #cbd5e1)";
    mf.style.borderRadius = "8px";
    mf.style.backgroundColor = "var(--surface-input, #ffffff)";
    mf.style.color = "var(--text-primary, #0f172a)";

    const handleInput = () => {
      onChangeRef.current(mf.value);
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
  }, [mode, label, compact]);

  useEffect(() => {
    const mf = mathFieldRef.current;
    if (mf && mf.value !== value) {
      mf.value = value;
    }
  }, [value]);

  const handleInsertSnippet = (snippet: string) => {
    if (mode === "visual" && mathFieldRef.current?.insert) {
      mathFieldRef.current.insert(snippet);
      mathFieldRef.current.focus?.();
      onChangeRef.current(mathFieldRef.current.value);
    } else {
      const cleaned = snippet.replace(/#0|#\?/g, "");
      onChangeRef.current(`${value}${cleaned}`);
    }
  };

  return (
    <div className="math-editor-wrapper">
      <div className="editor-toolbar">
        <div className="palette-row" role="toolbar" aria-label="Mathematical symbol palette">
          {QUICK_PALETTE.map((item) => (
            <button
              key={item.title}
              type="button"
              className="palette-btn"
              title={item.title}
              onClick={() => handleInsertSnippet(item.snippet)}
            >
              {item.label}
            </button>
          ))}
        </div>
        <div className="mode-toggle">
          <button
            type="button"
            className={`btn btn-xs ${mode === "visual" ? "btn-primary" : "btn-ghost"}`}
            onClick={() => setMode("visual")}
          >
            Visual
          </button>
          <button
            type="button"
            className={`btn btn-xs ${mode === "raw" ? "btn-primary" : "btn-ghost"}`}
            onClick={() => setMode("raw")}
          >
            Raw LaTeX
          </button>
        </div>
      </div>

      {mode === "visual" ? (
        <div ref={containerRef} />
      ) : (
        <textarea
          className="raw-latex-input"
          aria-label={`${label} raw LaTeX`}
          rows={compact ? 2 : 3}
          placeholder={placeholder}
          value={value}
          onChange={(e) => onChange(e.target.value)}
        />
      )}

      <div className="latex-preview">
        <span className="label">LaTeX:</span>{" "}
        <code>{value || "(empty)"}</code>
      </div>
    </div>
  );
}
