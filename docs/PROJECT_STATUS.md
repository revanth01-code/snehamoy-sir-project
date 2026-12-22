# Rayleigh Wave AI — Project Status Summary

**Current Phase:** Post–Phase 4.1 (Safe Symbolic Engine Implemented; Ready for Phase 4.2 & Domain-Expert Sign-Off)  
**Detailed Report:** [PROJECT_HANDOVER.md](file:///b:/Snehamoy%20sir%20project/docs/PROJECT_HANDOVER.md)

---

## Implemented Features
- **Monorepo & Environment (Phase 1):** Python 3.12 `.venv` (`FastAPI`, `SymPy`, `NumPy`, `SciPy`, `Pydantic`, `pytest`, `ruff`) and React + TypeScript + Vite (`MathLive`, `KaTeX`, `Plotly.js`).
- **Curated Knowledge Base (Phases 2–2.8.2):** 56 equation records (`(1)`–`(54)` + App. A `F1–F5`, `J1–J5`), 36/36 dispersion matrix elements, 93 symbols (`component_patterns`), 6 aliases, 16 assumptions, 2 material models (`M1`, `M2`), 56-node derivation graph, `scope_rules` in `paper_metadata.yaml`, and `CORR_001`–`CORR_013` in `correction_registry.md`.
- **Input, Scope & Blocking Pipeline (Phases 3–3.2):**
  - Dynamic YAML/JSON loader with cycle detection and cross-reference validation ([loader.py](file:///b:/Snehamoy%20sir%20project/backend/app/knowledge/loader.py)).
  - Safe LaTeX/plain normalizer and structural parser without `eval` ([latex_parser.py](file:///b:/Snehamoy%20sir%20project/backend/app/input_pipeline/latex_parser.py)).
  - Symbol extraction, family component resolution, and parameter/unit/layer/assumption validation without silent defaults ([input_validator.py](file:///b:/Snehamoy%20sir%20project/backend/app/input_pipeline/input_validator.py)).
  - Scope gate & correction-status blocker ([classifier.py](file:///b:/Snehamoy%20sir%20project/backend/app/scope/classifier.py), [registry.py](file:///b:/Snehamoy%20sir%20project/backend/app/knowledge/registry.py)).
  - REST endpoints: `/`, `/health`, `/api/v1/health`, `/api/v1/model-info`, `/api/v1/knowledge/equations`, `/api/v1/knowledge/symbols`, `/api/v1/problems/analyze`.

- **Safe Symbolic Mathematics Engine (Phase 4.1):** Allowlisted LaTeX-to-SymPy parser (`expression_parser.py`), distinct indexed/primed symbol identity (`symbol_identity.py`), `SymbolicEngine` with dependency-closure correction blocking and domain restriction tracking (`symbolic_engine.py`), `TransformationStep` provenance (`provenance.py`), and `check_symbolic_equivalence()` (`symbolic_checks.py`).

## Current Validation & Test Results
- `scripts/validate_knowledge_base.py`: **STRUCTURAL VALIDATION PASSED** (`56` equations: `43` `verified`, `13` `needs_review`, `0` `unresolved`; `36/36` matrix elements: `30` `verified`, `6` `needs_review`, `0` `unresolved`).
- `pytest backend/tests -v`: **59 passed**, 0 failed (1 `StarletteDeprecationWarning` on `httpx`).
- `ruff check backend`: **All checks passed!**.

## Mathematical Blockers
1. **Domain-Expert Sign-Off Required ([domain_expert_review.md](file:///b:/Snehamoy%20sir%20project/research/validation/domain_expert_review.md)):** `CORR_005` (factor of 2 in $M_2$ shear traction), `CORR_007`–`008` (classical limit Eqs. 53–54), `CORR_009`–`010` (App. A $F_1..F_5, J_1..J_5$), `CORR_012` ($C'_{33}/C'_{34}$ swap in Eqs. 26–28), `CORR_013` (Eq. 21 inertia sign + $\nabla^2(b^z)$ commutation), and promotion of `CORR_001`–`004`, `CORR_006`.
*(Note: The Phase 3.3 sync of `PAPER_EQ_021` and `PAPER_EQ_026`–`028` is complete and automatically enforced by `load_knowledge_base()` and `validate_knowledge_base.py`.)*

## Unimplemented Features
- Equation-to-equation derivation planner (Phase 4.2), 6×6 determinant evaluator, numerical root-finder, verification runner, `/api/v1/problems/derive|solve|validate`, Hugging Face inference, frontend API wiring, and database persistence.

## Immediate Recommended Next Step
1. Review [domain_expert_review.md](file:///b:/Snehamoy%20sir%20project/research/validation/domain_expert_review.md) with the faculty/domain expert and record approvals alongside Phase 4.2 derivation planner planning.
