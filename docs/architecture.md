# Architecture Overview

## System Design Principles
1. **Deterministic Mathematical Authority**: All equations, derivations, and numerical evaluations are executed by deterministic Python engines (SymPy, NumPy, SciPy) backed by a verified knowledge base.
2. **AI as Assistant, Not Authority**: Future Hugging Face / LLM integration (`backend/app/reasoning/`) is restricted to natural-language problem interpretation, equation matching, derivation planning, and explanation. It never invents equations or computes final numerical results.
3. **No Hardcoded Mathematical Logic**: All paper equations, material constants, symbols, assumptions, and correction statuses are loaded dynamically from `knowledge_base/` and `research/extraction/correction_registry.md`.

## Implemented Phase 3 Pipeline (`backend/app/`)
- **Knowledge Loader & Registry (`app/knowledge/`)**: Dynamically discovers `knowledge_base/equations/*.yaml` and `materials/*.yaml`, loads `scope_rules` from `paper_metadata.yaml` and `component_patterns` from `symbols.yaml`, validates cross-references and graph acyclicity, preserves `source_latex` vs `computational_latex`, and enforces correction-status blocking.
- **Input Pipeline (`app/input_pipeline/`)**: Normalizes expressions, safely parses LaTeX/plain math without `eval`, extracts and resolves symbols against `symbols.yaml` and `aliases.yaml`, and validates parameters/units/layers/assumptions without silent defaults.
- **Scope Gate (`app/scope/`)**: Classifies requests into `DIRECT_PAPER`, `PAPER_DERIVED`, `SPECIAL_CASE`, `AMBIGUOUS`, or `OUT_OF_SCOPE`.
- **API & Service (`app/api/v1_routes.py`, `app/services/analyze_service.py`)**: Exposes `/api/v1/health`, `/api/v1/model-info`, `/api/v1/knowledge/*`, and `/api/v1/problems/analyze`.

## Deferred to Later Phases
- Phase 4: SymPy/NumPy/SciPy deterministic solver and 6×6 determinant evaluation (blocked on domain-expert sign-off for `CORR_005`, `CORR_007`–`CORR_010`).
- Phase 5–7: Verification layer, Hugging Face LLM integration, and full frontend workflow.
