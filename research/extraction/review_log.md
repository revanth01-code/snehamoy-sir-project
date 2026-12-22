# Equation Transcription Review Log

All equations were transcribed directly from the PDF page images (`research/source/Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure.pdf`) and visually verified at high resolution.

## Phase 2.3 Consistency Audit Summary
- **Total equation records:** 56 (`(1)`–`(54)` + 2 Appendix A coefficient blocks `F1–F5`, `J1–J5`) — `47` `verified`, `9` `needs_review`, `0` `unresolved`.
- **Total dispersion matrix elements:** 36 (`Delta_11`–`Delta_66`) — `30` `verified`, `6` `needs_review`, `0` `unresolved`.
- **Registered symbols:** 93 | **Assumptions:** 16 | **Derivation graph nodes:** 56.
- **Audit outcomes:**
  - `verified`: Visually and algebraically consistent.
  - `correction_justified`: Original source transcription preserved in `source_latex`; traceable algebraic correction recorded in `computational_latex` with `supporting_equations` (see `correction_registry.md`).
  - `needs_review` / `human_review_required`: Ambiguity or suspected shared typo that requires domain-expert approval before Phase 4 solver implementation.
  - `unresolved`: 0

## Issues With Justified Corrections (`correction_justified` — Preserved Alongside Original Source)
1. **`CORR_001` — Eq. (13) [p. 5]:** Second denominator prints `(B'_{22}-B'_{23})is` instead of `(B'_{22}+B'_{23})is` from Eq. (11), and second numerator prints `-2B'_{33}(a/k)s` instead of `+2B'_{33}(a/k)s`.
2. **`CORR_002` — Eq. (18) [p. 5]:** Swapped subscripts `D_{21}` and `D_{12}` in $u_2$ relative to Eqs. (15)–(16) and (43)–(48).
3. **`CORR_003` — Eq. (38) [p. 7]:** Prints `\epsilon_2^2` instead of `\epsilon_1^2` at upper surface $z = -H$ of $M_1$.
4. **`CORR_004` — Appendix A $\Delta_{23}, \Delta_{24}$ [p. 16]:** Prints `+ B'_{33} s_{1,2}` instead of `- B'_{33} s_{1,2}` as derived in Eq. (44).
5. **`CORR_006` — Eq. (46) & Appendix A $\Delta_{43}, \Delta_{44}$ [pp. 8, 16]:** $\Delta_{43}, \Delta_{44}$ in Appendix A print `+ B'_{33} s_{1,2}` instead of `- B'_{33} s_{1,2}` (Eq. 46); Eq. (46) repeats the $M_2$ bracket from Eq. (45) instead of Appendix A's $\Delta_{45}, \Delta_{46}$.
6. **`CORR_011` — Appendix C $\Delta''_{51}$ [p. 17]:** Prints `\gamma_1` instead of `\gamma''_1`.

## Issues Requiring Domain-Expert Approval (`human_review_required`)
1. **`CORR_005` — Eq. (45) & Appendix A $\Delta_{35}, \Delta_{36}$ [pp. 8, 16]:** Phase 2.4.1 derivation (`phase_2_4_1_m2_constitutive_derivation.md`) proves Eqs. (21)–(22) follow from Eq. (19) with $e_{ii}=\partial v_i/\partial x_i$ (exact `0` residual; literal Eq. 4 fails), and that convention yields no factor of `2` in Eq. (41)/(45). Because $M_1$ vs $M_2$ normalizations are not explicitly documented, **Outcome C** stands: domain-expert clarification is required.
2. **`CORR_007` — Eq. (53) [p. 9]:** Text below Eq. (53) prints $\widetilde{\Delta}_{45}$ twice (omitting $\widetilde{\Delta}_{46}$) and omits $\eta_{3,4}$ in $C_{23} i \eta_{3,4}$.
3. **`CORR_008` — Eq. (54) [p. 9]:** Prints $(2 - c^2/c_\alpha^2)^2$ on the LHS (standard classical Rayleigh equation uses $c_\beta^2$) and defines $c_\beta = \sqrt{C_{23}/\rho_2}$ instead of $\sqrt{C_{44}/\rho_2}$.
4. **`CORR_009` — Appendix A ($F_1$–$F_5$) [p. 15]:** Phase 2.2 SymPy re-derivation from Eqs. (9) & (11) shows $F_1$ has a 1:1 ratio $(B'_{22}-B'_{23})B'_{33}$ (not $1:-2$), and $F_1..F_5$ omit powers of $k$ on $\epsilon_1$-terms and $H$ on $a$-terms. Recommend computing $s_{1,2}$ directly from Eqs. (9) & (11).
5. **`CORR_010` — Appendix A ($J_1$–$J_5$) [pp. 15–16]:** Phase 2.2 SymPy re-derivation from Eqs. (24) & (26) confirms `C22` typo in $J_3$, extraneous `-q^4 J_1` paste artifact in $J_5$, and omitted powers of $k, H$ on $\epsilon_2$ and $\log b$ terms. Recommend computing $q_{1,2}$ directly from Eqs. (24) & (26).
6. **`CORR_012` — Eqs. (26)–(28) [pp. 6–7]:** Swapped $C'_{33}$ and $C'_{34}$ in $\log b$ terms relative to Eq. (22).
7. **`CORR_013` — Eq. (21) [p. 6]:** Nonlocal inertia term prints `-` instead of `+` (unlike Eq. 22 and Eqs. 24–27).
