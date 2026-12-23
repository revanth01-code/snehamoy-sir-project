import type { ReactNode } from "react";

interface WelcomeScreenProps {
  composer: ReactNode;
  onSelectSuggestion: (promptText: string, targetEqId?: string) => void;
}

const SUGGESTIONS: Array<{ label: string; prompt: string; targetEqId?: string }> = [
  {
    label: "Derive M1 governing equations (6)–(7)",
    prompt:
      "Derive the Medium 1 governing equations (6) and (7) from equilibrium and nonlocal constitutive relations.",
    targetEqId: "PAPER_EQ_006",
  },
  {
    label: "Analyze M1 characteristic equations (9)–(12)",
    prompt:
      "Check the Medium 1 harmonic displacement formulation and characteristic equations (9)–(12).",
    targetEqId: "PAPER_EQ_009",
  },
  {
    label: "Check Eq. (18) displacement solution",
    prompt:
      "Can we derive the Medium 1 displacement solution Eq. (18), or are any corrections blocking it?",
    targetEqId: "PAPER_EQ_018",
  },
];

export function WelcomeScreen({ composer, onSelectSuggestion }: WelcomeScreenProps) {
  return (
    <div className="welcome-container">
      <div className="welcome-hero">
        <span className="welcome-brand">Rayleigh AI</span>
        <h2>What would you like to derive in Medium 1?</h2>
      </div>

      <div className="welcome-composer-wrap">{composer}</div>

      <div className="welcome-suggestions">
        {SUGGESTIONS.map((s) => (
          <button
            key={s.label}
            type="button"
            className="suggestion-pill"
            onClick={() => onSelectSuggestion(s.prompt, s.targetEqId)}
          >
            {s.label}
          </button>
        ))}
      </div>
    </div>
  );
}
