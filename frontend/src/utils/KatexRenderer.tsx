import katex from "katex";
import "katex/dist/katex.min.css";
import { useMemo } from "react";

interface KatexRendererProps {
  latex: string;
  displayMode?: boolean;
  className?: string;
}

export function KatexRenderer({
  latex,
  displayMode = false,
  className = "",
}: KatexRendererProps) {
  const rendered = useMemo(() => {
    const trimmed = latex.trim();
    if (!trimmed) {
      return { html: "", error: false };
    }
    try {
      const html = katex.renderToString(trimmed, {
        displayMode,
        throwOnError: false,
        strict: false,
        trust: false,
      });
      return { html, error: false };
    } catch {
      return { html: "", error: true };
    }
  }, [latex, displayMode]);

  if (!latex.trim()) {
    return <span className={`katex-empty ${className}`}>—</span>;
  }

  if (rendered.error || !rendered.html) {
    return <code className={`katex-fallback ${className}`}>{latex}</code>;
  }

  return (
    <span
      className={`katex-wrap ${displayMode ? "katex-block" : "katex-inline"} ${className}`}
      dangerouslySetInnerHTML={{ __html: rendered.html }}
    />
  );
}
