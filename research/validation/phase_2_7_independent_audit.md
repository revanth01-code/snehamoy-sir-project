# Phase 2.7 — Independent Verification Audit Report

**Foundation Paper:** *Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure* (Pradhan et al., *Eur. Phys. J. Plus*, 2023, 138:410)  
**Symbolic Verification Script:** [independent_phase_2_7.py](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_6_symbolic_results/independent_phase_2_7.py)

---

## Task 1 & Task 2 — $M_2$ Strain Convention & Independent Harmonic Equations (24)–(27)

Deriving the $M_2$ governing PDEs directly from Eq. (19) and Eq. (20) and substituting Eq. (23) ($+q$ and $-q$ branches):

1. **Under literal Eq. (4) ($e_{22} = 2\partial_y v_2,\; e_{33} = 2\partial_z v_3,\; e_{23} = \partial_z v_2 + \partial_y v_3$):**
   - Produces **non-zero residuals** against every single equation (24)–(27) on both $L_{1,2}$ and $R_{1,2}$ coefficients (e.g., $-C'_{22} + i C'_{24} q + i C'_{24}\frac{\log b}{k}$ in Eq. 24).
2. **Under standard diagonal strain ($e_{22} = \partial_y v_2,\; e_{33} = \partial_z v_3,\; e_{23} = \partial_z v_2 + \partial_y v_3$):**
   - **Eqs. (24) & (25):** Exact **`(0, 0)`** residual on both $L_{1,2}$ and $R_{1,2}$.
   - **Eqs. (26) & (27) — New Finding (`CORR_012`):**
     - $L_1, L_2$ coefficients: exact **`0`** residual.
     - $R_1$ coefficient in Eq. (26): residual $\frac{\log b}{k}(C'_{33} q - i C'_{33} - C'_{34} q + i C'_{34})$ because Eq. (22) gives $\frac{\log b}{k}(C'_{34} i + C'_{33} q)$ whereas printed Eq. (26) swaps $C'_{33}$ and $C'_{34}$ to $\frac{\log b}{k}(C'_{33} i + C'_{34} q)$.
     - $R_2$ coefficient in Eq. (27): residual $\frac{\log b}{k}(-C'_{33} q - i C'_{33} + C'_{34} q + i C'_{34})$ from the same swap.
     - *(Note: On the inertia side, Eq. 21 prints $-\rho'_2\epsilon_2^2(\dots)$ while Eq. 22 prints $+\rho'_2\epsilon_2^2(\dots)$, yet Eqs. 24–27 all use $+\rho'_2 c^2\{1+\epsilon_2^2 k^2(1-q^2)\}$.)*

---

## Task 3 — Independent $6\times 6$ Dispersion Matrix Reconstruction

Starting directly from Eqs. (37)–(42) and Eqs. (3), (18), (19), (36) (without copying Appendix A):
- **Row 1 (Eq. 37):** Matches Eq. (43) & Appendix A $\Delta_{11..16}$ identically.
- **Row 2 (Eq. 38, `CORR_003`):** Matches Eq. (44) identically; Appendix A $\Delta_{23}, \Delta_{24}$ have `+ B'_{33} s_{1,2}` instead of `- B'_{33} s_{1,2}` (`CORR_004`). Also, Eq. (44) omits the factor of `2` from literal Eq. (4) $e_{ii} = 2\partial u_i/\partial x_i$.
- **Row 3 (Eq. 41, `CORR_005`):** $M_1$ cols 1–4 match $\Delta_{31..34}$ identically; $M_2$ cols 5–6 give factor `1` under standard strain whereas printed Eq. (45) & Appendix A $\Delta_{35}, \Delta_{36}$ print `2[...]`. Both interpretations are retained (`human_review_required`).
- **Row 4 (Eq. 42, `CORR_006`):** Matches Eq. (46) on $M_1$ cols 1–4 (`- B'_{33} s_{1,2}`, vs App. A `+ B'_{33} s_{1,2}`) and matches Appendix A $\Delta_{45}, \Delta_{46}$ on $M_2$ cols 5–6 (Eq. 46 repeated Eq. 45's bracket).
- **Row 5 (Eq. 39) & Row 6 (Eq. 40):** Match Eqs. (47)–(48) and $\Delta_{51..66}$ identically.

---

## Task 4 — Classical Limit from Full $6\times 6$ Matrix

Starting from the full $6\times 6$ matrix $M_6$ and applying $H=0$, $C'_{24}=C'_{34}=0$, $a=0=\log b$, $\epsilon_1=\epsilon_2=0$, $C'_{22}=C'_{33}=\lambda+2\mu$, $C'_{23}=\lambda$, $C'_{44}=\mu$:
- The $2\times 2$ $M_2$ free-surface traction sub-block `M6_iso[2:4, 4:6]` has determinant:
  $$\frac{i\mu^2}{q_1}\left[(1 + q_2^2)^2 - 4 q_1 q_2\right] = 0 \implies \left(2 - \frac{c^2}{c_\beta^2}\right)^2 = 4\sqrt{1 - \frac{c^2}{c_\beta^2}}\sqrt{1 - \frac{c^2}{c_\alpha^2}},$$
  with **`rayleigh_diff_from_6x6 = 0`**.
- **Printed Eq. (54) discrepancies (`CORR_008`):** Prints $(2 - c^2/c_\alpha^2)^2$ on the LHS (instead of $c_\beta^2$) and defines $c_\beta = \sqrt{C_{23}/\rho_2}$ (instead of $\sqrt{C_{44}/\rho_2}$). Both remain `human_review_required`.

---

## Task 5 — Phase 4 Readiness Decision

- **Structural & symbolic verification:** Complete (`29` + `3` new regression tests = `32` tests passing).
- **Phase 4 Solver Readiness:** **BLOCKED** for dispersion, characteristic-root, and classical-limit calculations until domain-expert sign-off on:
  - `CORR_005` (factor of `2` in $M_2$ shear traction)
  - `CORR_007`–`CORR_008` (classical limit Eqs. 53–54)
  - `CORR_009`–`CORR_010` (App. A $F_1..F_5, J_1..J_5$ vs Eqs. 9/11 & 24/26)
  - `CORR_012` (newly identified $\log b$ swap in Eqs. 26–28)
  - Sign-off on justified corrections `CORR_001`–`CORR_004`, `CORR_006`.
