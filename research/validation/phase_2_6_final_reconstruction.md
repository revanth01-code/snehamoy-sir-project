# Phase 2.6 — Independent Mathematical Reconstruction & Final Verification

**Foundation Paper:** *Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure* (Pradhan et al., *Eur. Phys. J. Plus*, 2023, 138:410)  
**Symbolic Evidence:** [reconstruct_all.py](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_6_symbolic_results/reconstruct_all.py) and [symbolic_output.txt](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_6_symbolic_results/symbolic_output.txt)

---

## 1. Upper Layer $M_1$ Reconstruction
- **Starting Equations:** Eq. (1) [p. 3], Eq. (2) [p. 3], Eq. (3) [p. 4], Eq. (4) [p. 4], Eq. (5) [p. 4].
- **Governing PDEs (6)–(7):** Using $e_{22}=2\partial u_2/\partial y, e_{33}=2\partial u_3/\partial z, e_{23}=\partial u_2/\partial z + \partial u_3/\partial y$ (literal Eq. 4) in Eq. (3) and Eq. (5) reproduces the spatial operators of Eqs. (6) and (7) with **zero symbolic residual** (`diff_eq6_spatial = 0`, `diff_eq7_spatial = 0`).
- **Harmonic System (9)–(12):** Substituting Eq. (8) into Eqs. (6)–(7) reproduces Eqs. (9)–(12) with **zero symbolic residual** (`diff_eq9 = (0, 0)`, `diff_eq11 = (0, 0)`).
- **Amplitude Ratio Eq. (13) (`CORR_001`):** Confirmed that Eq. (13)'s second equality misprints $(B'_{22}-B'_{23})is$ in the denominator (should be $(B'_{22}+B'_{23})is$) and $-2B'_{33}(a/k)s$ in the numerator (should be $+2B'_{33}(a/k)s$).
- **Quartic $F_1$–$F_5$ (`CORR_009`):** Independently expanding $\det(M^{(1)}) = 0$ from Eqs. (9) & (11) confirms that Appendix A $F_1..F_5$ (p. 15) are **not** algebraically equivalent (missing $k, H$ powers and coefficient mismatches in $F_1, F_3$). In Phase 4, $s_{1,2}$ should be computed directly from Eqs. (9) & (11) (pending domain-expert sign-off).
- **Displacement Coupling Eq. (18) (`CORR_002`):** Confirmed $D_{12}, D_{21}$ indices were swapped in $u_2$ relative to Eqs. (15)–(16) and Eqs. (43)–(48).

---

## 2. Lower Layer $M_2$ Reconstruction
- **Starting Equations:** Eq. (19) [p. 5], Eq. (20) [p. 6].
- **Governing PDEs (21)–(22):** Reproducing the spatial operators of Eqs. (21)–(22) from Eq. (19) requires $e_{22}=\partial v_2/\partial y, e_{33}=\partial v_3/\partial z, e_{23}=\partial v_2/\partial z+\partial v_3/\partial y$ (**zero symbolic residual**: `diff_eq21_spatial = 0`, `diff_eq22_spatial = 0`; literal Eq. 4 gives non-zero residuals).
- **Quartic $J_1$–$J_5$ (`CORR_010`):** Independently expanding $\det(M^{(2)}) = 0$ from Eqs. (24) & (26) confirms `C22` typo in $J_3$, extraneous $-q^4 J_1$ artifact in $J_5$, and omitted $k, H$ powers on $\epsilon_2, \log b$ terms. In Phase 4, $q_{1,2}$ should be computed directly from Eqs. (24) & (26) (pending domain-expert sign-off).

---

## 3. Boundary, Interface & Matrix Summary
- See [phase_2_6_matrix_verification.md](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_6_matrix_verification.md) for all 36 elements.
- **Confirmed justified corrections:** `CORR_001`, `CORR_002`, `CORR_003`, `CORR_004`, `CORR_006`, `CORR_011`.
- **Contradicted previous corrections:** None (the Phase 2.3 sign fix on $\widetilde{\Delta}_{45}$ was already corrected in Phase 2.3 and re-confirmed here).
- **Remaining unresolved ambiguities:**
  - `CORR_005` (`PAPER_EQ_045`, $\Delta_{35}, \Delta_{36}$): Factor of `2` in $M_2$ shear traction (both interpretations retained; `human_review_required`).
  - `CORR_007`–`CORR_008` (`PAPER_EQ_053`, `PAPER_EQ_054`): Classical limit prose & LHS typos (`human_review_required`).
  - `CORR_009`–`CORR_010` (`PAPER_EQ_APP_A_F`, `PAPER_EQ_APP_A_J`): Computing $s_{1,2}, q_{1,2}$ directly from Eqs. (9)/(11) and (24)/(26) (`human_review_required`).
  - `CORR_012` (Phase 2.7 finding, Eqs. 26–28): Swapped $C'_{33}, C'_{34}$ in $\log b$ terms relative to Eq. (22) (`human_review_required`).

---

## 4. Phase 4 Readiness Assessment
- **Safe to enter Phase 4:** All `47` `verified` equation records and `30` `verified` matrix elements.
- **Must remain blocked:** Any calculation depending on `CORR_005` (`PAPER_EQ_049`, `PAPER_EQ_045`, `PAPER_EQ_050`–`052` via dependency closure), `CORR_007`–`CORR_008` (`PAPER_EQ_053`, `PAPER_EQ_054`), or `CORR_009`–`CORR_010` (`PAPER_EQ_APP_A_F`, `PAPER_EQ_APP_A_J`) until domain-expert sign-off.
