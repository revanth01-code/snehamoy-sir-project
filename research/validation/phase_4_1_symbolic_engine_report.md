# Phase 4.1 — Safe, Data-Driven Symbolic Mathematics Engine Report

**Project:** Rayleigh Wave AI  
**Status:** Complete (Phase 4.2 derivation planner and dispersion solver not started)

---

## 1. Files Created & Modified
- **Created:**
  - [expression_parser.py](file:///b:/Snehamoy%20sir%20project/backend/app/input_pipeline/expression_parser.py) — Safe allowlisted lexer + recursive-descent parser (`ParserLimits`, `ExprNode` AST, zero `eval`/`exec`/`sympify`/`parse_expr`).
  - [symbol_identity.py](file:///b:/Snehamoy%20sir%20project/backend/app/mathematics/symbol_identity.py) — `ResolvedSymbolIdentity`, distinct component naming (`B_prime_22` vs `B_prime_23` vs `B_prime_ij`), KB lookup without collapsing tensor indices or inferring undeclared assumptions.
  - [expression_builder.py](file:///b:/Snehamoy%20sir%20project/backend/app/mathematics/expression_builder.py) — Controlled AST-to-SymPy converter (`ast_to_sympy`).
  - [provenance.py](file:///b:/Snehamoy%20sir%20project/backend/app/mathematics/provenance.py) — `TransformationStep` and `DerivationTrace` models.
  - [symbolic_engine.py](file:///b:/Snehamoy%20sir%20project/backend/app/mathematics/symbolic_engine.py) — `SymbolicEngine` with dependency-closure blocking (`BlockedDerivationError`), domain restriction tracking, and generic transformations.
  - [symbolic_checks.py](file:///b:/Snehamoy%20sir%20project/backend/app/verification/symbolic_checks.py) — `check_symbolic_equivalence` returning `equivalent`, `not_equivalent`, or `inconclusive`.
  - [test_symbolic_engine.py](file:///b:/Snehamoy%20sir%20project/backend/tests/unit/test_symbolic_engine.py) — Comprehensive Phase 4.1 test suite.

---

## 2. Implemented Mathematical Operations & Syntax
- **Operations (`SymbolicEngine`):** `parse_to_sympy`, `load_kb_equation`, `substitute`, `expand`, `simplify`, `factor`, `differentiate`, `collect_coefficients`, `rearrange_to_residual`, `solve_for`, plus `check_symbolic_equivalence`.
- **Supported Syntax:** `+`, `-`, `*` (explicit & implicit), `/`, `\frac{...}{...}`, `^`, `\sqrt{...}`, `()`, `[]`, `{}`, Greek commands, indexed & primed symbols (`B'_{22}`, `\tau_{23}`, `\rho'_1`), `e^{...}` / `\exp`, `\log` / `\ln`, imaginary unit `i`, `=`, `\equiv`, partial derivatives (`\frac{\partial^n u}{\partial y^a \partial z^b}`), and multivariable functions (`u_2(y,z,t)`).
- **Explicitly Rejected Syntax:** `\int`, `\sum`, `\lim`, `\begin{vmatrix}` / `|...|`, arbitrary Python calls (`__import__`, `eval`, `exec`), unbalanced delimiters, derivative order mismatches, and expressions exceeding `ParserLimits`.

---

## 3. Symbol Identity, Domain Restrictions, Blocking & Provenance
- **Symbol Identities:** `make_sympy_symbol_name()` preserves base name, prime (`_prime`), and indices (`_22`, `_23`) so distinct tensor components never collapse into one SymPy symbol. Unknown/ambiguous symbols raise `SymbolIdentityError`. No undeclared positivity/reality assumptions are inferred.
- **Domain Restrictions:** `_extract_domain_restrictions()` automatically records non-zero denominator constraints (`base != 0`), `log` argument constraints, and even-denominator fractional power branch constraints.
- **Correction Blocking:** `assert_equations_unblocked()` traverses `KnowledgeRegistry.get_blocking_corrections()` across the full dependency closure before loading or transforming any paper equation, raising `BlockedDerivationError` with correction IDs.
- **Provenance:** Every transformation returns a `TransformationStep` recording operation, arguments, input/output LaTeX, source equation IDs, assumptions, and domain restrictions.

---

## 4. Verified Paper-Based Demonstration
- Dynamically loaded verified `PAPER_EQ_005` ($B_{ij} = B'_{ij} e^{az}$) via `SymbolicEngine`, confirmed `ASM_006` provenance, substituted $z = 0$ (common interface), simplified to $B_{ij} = B'_{ij}$, and verified equivalence with `check_symbolic_equivalence()` (`status == "equivalent"`).

---

## 5. Remaining Limitations & Readiness for Phase 4.2
- Multi-equation comma-separated strings (e.g. `PAPER_EQ_005` having two equations separated by `,`) are parsed one equation at a time; a multi-equation splitter/planner belongs to Phase 4.2.
- Determinant/matrix notation (`|\Delta_{ij}| = 0`) and production dispersion solving remain intentionally excluded until domain-expert sign-off.
- **Ready for Phase 4.2** (generic equation-to-equation derivation planner over verified equations).
