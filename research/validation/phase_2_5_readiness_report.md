# Phase 2.5 — Specification Hardening & Knowledge Base Readiness Report

**Project:** Rayleigh Wave AI  
**Foundation Paper:** *Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure* (Pradhan et al., *Eur. Phys. J. Plus*, 2023, 138:410)

---

## 1. Audit Summary & Classifications

| Audit Area | Classification | Summary |
|---|---|---|
| 1. Specification Compliance (`SPEC.md`) | **PASS** | `SPEC.md` (1592 lines) includes Sections 1–19 and the appended *Mandatory Project-Wide Rule — No Hardcoded Mathematical Logic or Assumptions*. |
| 2. No-Hardcoding Compliance | **PASS** | No paper equations, material constants, defaults, or solver logic exist in `backend/app/` or `frontend/src/`. All mathematical knowledge resides in `knowledge_base/`. |
| 3. Knowledge-Base Structural Integrity | **PASS** | `scripts/validate_knowledge_base.py` passes all JSON schema, YAML syntax, unique ID, symbol/assumption/dependency cross-reference, and 36/36 dispersion matrix slot checks. |
| 4. Source vs. Computational Separation | **PASS** | Original PDF LaTeX is preserved verbatim in `latex` / `source_latex`; justified corrections are stored separately in `computational_latex` with `correction_reason` and `supporting_equations`. |
| 5. Parameter Provenance, Units & Defaults | **PASS** | All 93 symbols in `symbols.yaml` have `unit`, `role`, `layer`, and `equations` provenance. Unspecified paper units are explicitly marked `unspecified` (no invented units or zero defaults). |
| 6. Derivation Graph Integrity | **PASS** | `derivation_graph.yaml` has 56 nodes; every `id` and `depends_on` target resolves to a valid equation record in `knowledge_base/equations/`. |
| 7. Correction Status & Solver Blocking | **BLOCKED** | 9 equation records and 6 dispersion matrix elements remain `needs_review`; `CORR_005`, `CORR_007`, `CORR_008`, `CORR_009`, `CORR_010` require domain-expert sign-off before Phase 4 solver execution. |
| 8. Mathematical Regression & KB Test Coverage | **FAIL (Expected at Phase 2.5)** | `backend/tests/unit/test_health.py` (2 tests) passes, but `backend/tests/knowledge_base/`, `backend/tests/integration/`, and `backend/tests/regression/` currently have no test files yet (deferred to Phases 3–4). |

---

## 2. Detailed Findings

### 2.1 Specification & No-Hardcoding Compliance (`PASS`)
- `SPEC.md` explicitly enforces:
  - Knowledge base as single source of truth (no duplicated equations/constants in application code).
  - No silent defaults for missing parameters, tolerances, boundary conditions, or normalization conventions.
  - Unresolved corrections (`CORR_005`, etc.) must block affected calculations until approved.
  - Model independence (AI/LLM assists interpretation only; SymPy/NumPy/SciPy perform deterministic math).
- Inspection of `backend/app/` and `frontend/src/` confirms only Phase 1 application skeleton and health/info placeholders exist.

### 2.2 Knowledge-Base Integrity & Validation Results (`PASS` structural / `BLOCKED` mathematical)
Executed `backend\.venv\Scripts\python.exe scripts/validate_knowledge_base.py`:
- **Structural validation:** `PASSED`
- **Equation records:** `56` (`47` `verified`, `9` `needs_review`, `0` `unresolved`)
- **Dispersion matrix elements:** `36/36` (`30` `verified`, `6` `needs_review`, `0` `unresolved`)
- **Registered symbols:** `93` (0 missing `unit` field, 0 missing `equations` references)
- **Registered assumptions:** `16` (`ASM_001`–`ASM_016`)
- **Derivation graph nodes:** `56`

### 2.3 Missing Tests (`FAIL` — to be implemented in Phases 3–4)
Executed `backend\.venv\Scripts\pytest.exe backend/tests -v`: `2 passed` (`test_root_endpoint`, `test_health_endpoint_honest_readiness`).
The following test suites specified in `SPEC.md` Section 12 and the Mandatory No-Hardcoding Rule Section 8 do not yet exist:
1. **Knowledge-base pytest suite (`backend/tests/knowledge_base/`):** Automated pytest checks for KB loading, `needs_review` blocking, and correction-registry gating.
2. **Input/Scope pipeline tests (`backend/tests/unit/`, `backend/tests/integration/`):** LaTeX parsing, symbol resolution, missing-parameter clarification (no zero defaults), and out-of-scope rejection.
3. **Mathematical regression tests (`backend/tests/regression/`):**
   - M1 and M2 governing equation reproduction.
   - Characteristic root reproduction ($s_{1,2}, q_{1,2}$).
   - 6×6 dispersion determinant Eq. (49) assembly.
   - Special cases: Subcase I Eq. (50), Subcase II Eq. (51), Subcase III Eq. (52).
   - Classical isotropic half-space reduction Eqs. (53)–(54).

---

## 3. Remaining Domain-Expert Decisions & Blockers

1. **`CORR_005` (`PAPER_EQ_045`, `Delta_35`, `Delta_36`) — `BLOCKED`:** Decide whether to retain or remove the leading factor of `2` on the $M_2$ shear-traction terms in Row 3 (Outcome C from Phase 2.4.1).
2. **`CORR_007` & `CORR_008` (`PAPER_EQ_053`, `PAPER_EQ_054`) — `BLOCKED`:** Approve using the verified classical Rayleigh equation $(2 - c^2/c_\beta^2)^2 = 4\sqrt{1 - c^2/c_\beta^2}\sqrt{1 - c^2/c_\alpha^2}$ with $c_\beta = \sqrt{C_{44}/\rho_2}$ for classical validation tests.
3. **`CORR_009` & `CORR_010` (`PAPER_EQ_APP_A_F`, `PAPER_EQ_APP_A_J`) — `BLOCKED`:** Approve computing $s_{1,2}$ directly from Eqs. (9) & (11) and $q_{1,2}$ directly from Eqs. (24) & (26) instead of Appendix A's printed $F_1..F_5, J_1..J_5$.
4. **Sign-off on `CORR_001`–`CORR_004`, `CORR_006` — `BLOCKED`:** Approve promoting their `computational_latex` expressions for Phase 4 solver use.

### Phase 3 Readiness Verdict
- **Phase 3 (Input & Scope Pipeline, Knowledge Loader, and KB Tests):** Can begin once approved, as it does not execute numerical dispersion calculations and must enforce `needs_review` / `human_review_required` blocking.
- **Phase 4 (Deterministic Solver / Dispersion Determinant Evaluation):** **BLOCKED** for affected calculations until the domain-expert decisions above are resolved.
