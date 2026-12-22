# Phase 2.8.1 — Audit Integrity Review and Reproducibility Report

**Objective:** Independently verify the Phase 2.8 audit implementation, distinguish symbolic proofs from numerical spot checks, re-examine nonlocal inertia with exact product-rule differentiation of $\rho_2 = \rho'_2 b^z$, and map every Task A–F conclusion to reproducible code and tests.

---

## 1. Determinant Factorization Review (`classical_limit_reduction.md` & `audit_phase_2_8.py`)

- **Symbolic Proof (Rigorous):**
  1. Starting from the full $6\times 6$ matrix $M_{6,\text{iso}}$, the elementary row operations $\text{Row }3 \leftarrow \text{Row }3 - (B'_{22}-B'_{23})\text{Row }1$ and $\text{Row }4 \leftarrow \text{Row }4 - \text{Row }2$ preserve $\det(M_{6,\text{iso}})$ identically.
  2. Permuting rows $[0,1,2,3,4,5] \to [0,1,4,5,2,3]$ requires 4 adjacent swaps (`perm_sign = (-1)^4 = +1`).
  3. In the permuted matrix $M_{6,\text{block}}$, the bottom-left $2\times 4$ block $M_{6,\text{block}}[4:6, 0:4]$ is **symbolically identically zero** (`zero_block_is_zero = True`).
  4. By Laplace block-triangular determinant expansion, $\det(M_{6,\text{iso}}) = (+1)\cdot\det(M_{1,\,4\times 4})\cdot\det(M_{2,\,2\times 2})$ holds **as an exact symbolic identity** for all parameter values.
  5. $\det(M_{1,\,4\times 4})$ is not identically zero, and in the $a=0$ limit ($\gamma_3=-\gamma_1, \gamma_4=-\gamma_2$) it factors as $4B'_{33}(\gamma_1 s_1 - \gamma_2 s_2)(\gamma_2 s_1 - \gamma_1 s_2)$. Thus the equivalence $\det(M_{6,\text{iso}})=0 \iff \det(M_{2,\,2\times 2})=0$ is **conditional** on $\det(M_{1,\,4\times 4}) \neq 0$ (i.e., $B'_{33}\neq 0$ and distinct non-degenerate roots). Under that condition, $\det(M_{2,\,2\times 2}) = 0$ reduces symbolically to $(2 - c^2/c_\beta^2)^2 - 4 q_1 q_2 = 0$ (`rayleigh_diff = 0`).
- **Numerical Spot Check (Auxiliary):**
  - `numeric_full_det_equals_product` evaluates $\det(M_{6,\text{iso}}) = \det(M_{1,\,4\times 4})\cdot\det(M_{2,\,2\times 2})$ at one rational point as a sanity check; the general proof rests on the symbolic block-triangular theorem above, **not** on the single numerical point.

---

## 2. Re-examination of Nonlocal Inertia Terms (`inertia_term_audit.md`)

Applying $(1 - \epsilon_2^2 \nabla^2)$ to the RHS of equilibrium $\rho_2 \partial_{tt} v_i$ with $\rho_2 = \rho'_2 e^{(\log b)z}$ (Eq. 20) reveals **two** distinct issues:
1. **Unstated Product-Rule Approximation (`exact_vs_commuted_diff != 0`):**
   - Exact differentiation gives $\nabla^2(e^{(\log b)z}\partial_{tt} v_i) = e^{(\log b)z}[\partial_{yytt}v_i + \partial_{zztt}v_i + 2(\log b)\partial_{ztt}v_i + (\log b)^2\partial_{tt}v_i]$, introducing $2(\log b)\partial_{ztt}v_i + (\log b)^2\partial_{tt}v_i$ terms that do **not** appear in Eqs. (21)–(22) or Eqs. (24)–(27).
   - The paper implicitly commutes $(1 - \epsilon_2^2\nabla^2)$ past $b^z$ (treating $\nabla^2$ as acting only on $v_i$).
2. **Sign Discrepancy in Eq. (21) (`CORR_013`):**
   - Under the paper's commuted inertia convention, moving the RHS to the LHS gives $-\rho'_2 \partial_{tt} v_i + \rho'_2 \epsilon_2^2(\partial_{yytt}v_i + \partial_{zztt}v_i)$ (`+` sign), matching Eq. (22) and Eqs. (24)–(27), whereas Eq. (21) prints `-`.

---

## 3. Traceability & Reproducibility Table (Tasks A–F)

| Task | Description | Implementation File & Function | Regression Test (`backend/tests/regression/`) | Verification Status |
|---|---|---|---|---|
| **Task A** | Strain conventions ($M_1$ literal Eq. 4 vs $M_2$ standard) | [audit_phase_2_8.py](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_8/audit_phase_2_8.py) → `task_a_strain_conventions()` | `test_task_a_strain_convention_residuals` | **Proven symbolically** |
| **Task B** | Nonlocal inertia signs & product-rule check | [audit_phase_2_8.py](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_8/audit_phase_2_8.py) → `task_b_inertia_audit()` | `test_task_b_nonlocal_inertia_sign_discrepancy` | **Proven symbolically** (`exact_vs_commuted_diff != 0`, `CORR_013`) |
| **Task C** | $M_2$ harmonic Eqs. (26)–(27) `CORR_012` | [audit_phase_2_8.py](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_8/audit_phase_2_8.py) → `task_c_corr_012()` *(added in 2.8.1)* | `test_task_c_corr_012_residuals` *(added in 2.8.1)* | **Proven symbolically** |
| **Task D** | Full $6\times 6$ matrix reconstruction from Eqs. (37)–(42) | [audit_phase_2_8.py](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_8/audit_phase_2_8.py) → `task_d_full_matrix_residuals()` *(added in 2.8.1)* | `test_task_d_full_matrix_consistency` *(added in 2.8.1)* | **Proven symbolically** (`CORR_005` remains ambiguous) |
| **Task E** | Full $6\times 6$ classical-limit factorization | [audit_phase_2_8.py](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_8/audit_phase_2_8.py) → `task_e_full_6x6_classical_limit()` | `test_task_e_full_6x6_classical_limit_factorization` | **Proven symbolically** (block-triangular + `perm_sign=+1`) |
| **Task F** | Correction registry & blocking (`CORR_001`–`CORR_013`) | [correction_registry.md](file:///b:/Snehamoy%20sir%20project/research/extraction/correction_registry.md), [registry.py](file:///b:/Snehamoy%20sir%20project/backend/app/knowledge/registry.py) | `test_correction_registry_preserves_corr_005_and_corr_013` | **Verified** |

---

## 4. Corrections Still Requiring Domain-Expert Approval & Phase 4 Readiness
- **Still requiring domain-expert sign-off:** `CORR_005` (factor `2` in Eq. 45 & $\Delta_{35}, \Delta_{36}$), `CORR_007`–`CORR_008` (classical limit Eqs. 53–54), `CORR_009`–`CORR_010` (App. A $F_1..F_5, J_1..J_5$), `CORR_012` ($C'_{33}/C'_{34}$ swap in Eqs. 26–28), `CORR_013` (Eq. 21 inertia sign + unstated $\nabla^2(b^z)$ commutation), and promotion of `CORR_001`–`CORR_004`, `CORR_006`.
- **Phase 4 Readiness:** **NOT READY** for dispersion/characteristic/classical-limit solver implementation until domain-expert sign-off is provided.
