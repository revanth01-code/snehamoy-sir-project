# Phase 2.8 — Final Mathematical Consistency Audit Report

**Foundation Paper:** *Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure* (Pradhan et al., *Eur. Phys. J. Plus*, 2023, 138:410)  
**SymPy Verification Script:** [audit_phase_2_8.py](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_8/audit_phase_2_8.py)

---

## 1. Summary of Findings Across Tasks A–F

1. **Confirmed Mathematically:**
   - `CORR_001` (Eq. 13), `CORR_002` (Eq. 18), `CORR_003` (Eq. 38), `CORR_004` ($\Delta_{23}, \Delta_{24}$), `CORR_006` (Eq. 46 & $\Delta_{43}, \Delta_{44}$), `CORR_011` (App. C $\Delta''_{51}$).
   - Full $6\times 6$ determinant factorization in the $H=0$ classical isotropic limit (`full_det_equals_product = 0`, `rayleigh_diff = 0`) in [classical_limit_reduction.md](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_8/classical_limit_reduction.md).
2. **Contradicted / Replaced:**
   - Appendix A $F_1..F_5$ (`CORR_009`) and $J_1..J_5$ (`CORR_010`) are **not** algebraically equivalent to Eqs. (9)/(11) and (24)/(26) (omitted powers of $k, H$ and coefficient/paste errors).
3. **Newly Discovered Discrepancy (`CORR_013`):**
   - **Eq. (21) [p. 6] Nonlocal Inertia Sign:** Eq. (21) prints $-\rho'_2 \epsilon_2^2(\partial_{yytt} v_2 + \partial_{zztt} v_2)$ (`-` sign), whereas Eq. (22) and all four harmonic Eqs. (24)–(27) use `+` (`pde_21_inertia_diff != 0`, `pde_22_inertia_diff = 0`). See [inertia_term_audit.md](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_8/inertia_term_audit.md).
4. **Remaining Ambiguities Requiring Domain-Expert Sign-Off:**
   - `CORR_005` (factor of `2` in Eq. 45 & $\Delta_{35}, \Delta_{36}$ amid $M_1$/$M_2$ strain-convention differences).
   - `CORR_007` & `CORR_008` (Eq. 53 prose & Eq. 54 LHS/$c_\beta$ definition).
   - `CORR_009` & `CORR_010` (computing $s_{1,2}, q_{1,2}$ directly from Eqs. 9/11 and 24/26).
   - `CORR_012` (swapped $C'_{33}, C'_{34}$ in $\log b$ terms of Eqs. 26–28 relative to Eq. 22).
   - `CORR_013` (inertia sign typo in Eq. 21).

---

## 2. Phase 4 Readiness Decision
- **Not yet ready for unrestricted Phase 4 solver implementation:** The full $6\times 6$ dispersion matrix and characteristic root solvers remain **blocked** until domain-expert sign-off is provided on `CORR_005`, `CORR_007`–`CORR_010`, `CORR_012`, `CORR_013`, and promotion of `CORR_001`–`CORR_004`, `CORR_006`.
