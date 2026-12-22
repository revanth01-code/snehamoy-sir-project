# Phase 2.8 Task D — Full $6\times 6$ Dispersion Matrix Audit

**Source Equations:** Eqs. (37)–(42) [pp. 7–8], Eqs. (43)–(48) [p. 8], Appendix A $\Delta_{ij}$ [p. 16].  
**Unknown Vector:** $[D_{11}, D_{12}, D_{21}, D_{22}, R_{21}, R_{22}]^T$.

## Row-by-Row Derivation & Residual Summary

1. **Row 1 — Eq. (37) Shear Traction-Free at $z=-H$:**
   - Derived from $(1-\epsilon_1^2\nabla^2)\tau_{23}|_{z=-H} = 0$ with Eq. (3) and Eq. (18) (`CORR_002`).
   - $\Delta_{11}=(s_1\gamma_1+i)e^{-ks_1 H}$, $\Delta_{12}=(s_2\gamma_2+i)e^{-ks_2 H}$, $\Delta_{13}=(i-s_1\gamma_3)e^{ks_1 H}$, $\Delta_{14}=(i-s_2\gamma_4)e^{ks_2 H}$, $\Delta_{15}=\Delta_{16}=0$.
   - **Residual vs Eq. (43) & App. A:** `0` across all 6 entries. Status: **Verified**.

2. **Row 2 — Eq. (38) Normal Traction-Free at $z=-H$ (`CORR_003`, `CORR_004`):**
   - Eq. (38) prints $\epsilon_2^2$ instead of $\epsilon_1^2$ (`CORR_003`: `confirmed`).
   - Under standard diagonal strain in $\tau_{33}$ (matching Eqs. 44, 46): $\Delta_{21}=(B'_{23}i\gamma_1+B'_{33}s_1)e^{-ks_1 H}$, $\Delta_{22}=(B'_{23}i\gamma_2+B'_{33}s_2)e^{-ks_2 H}$, $\Delta_{23}=(B'_{23}i\gamma_3-B'_{33}s_1)e^{ks_1 H}$, $\Delta_{24}=(B'_{23}i\gamma_4-B'_{33}s_2)e^{ks_2 H}$, $\Delta_{25}=\Delta_{26}=0$.
   - **Residual vs Eq. (44):** `0`. **Residual vs App. A:** $\Delta_{23}, \Delta_{24}$ have $+2 B'_{33}s_{1,2}e^{ks_{1,2}H}$ (`CORR_004`: `confirmed` sign typo in App. A). Note also that literal Eq. (4) would multiply Row 2 by `2`.

3. **Row 3 — Eq. (41) Shear Traction Continuity at $z=0$ (`CORR_005`):**
   - $M_1$ columns 1–4: $(B'_{22}-B'_{23})(s_1\gamma_1+i)$, $(B'_{22}-B'_{23})(s_2\gamma_2+i)$, $(B'_{22}-B'_{23})(i-s_1\gamma_3)$, $(B'_{22}-B'_{23})(i-s_2\gamma_4)$. **Residual vs Eq. (45) & App. A:** `0`.
   - $M_2$ columns 5–6: Under Eq. (19) and $M_2$ strain convention of Eqs. (21)–(22), derived entries are $C'_{34}q_k - (C'_{24}i - C'_{44}q_k)\eta_{k+2} - C'_{44}i$ (factor `1`), whereas printed Eq. (45) and App. A $\Delta_{35}, \Delta_{36}$ print `2[...]` (residual = `1 * [...]`). **Status:** `human_review_required` (`CORR_005`).

4. **Row 4 — Eq. (42) Normal Traction Continuity at $z=0$ (`CORR_006`):**
   - $M_1$ columns 1–4 (standard diagonal strain, matching Eq. 46): $B'_{23}i\gamma_1+B'_{33}s_1$, $B'_{23}i\gamma_2+B'_{33}s_2$, $B'_{23}i\gamma_3-B'_{33}s_1$, $B'_{23}i\gamma_4-B'_{33}s_2$. App. A $\Delta_{43}, \Delta_{44}$ have $+B'_{33}s_{1,2}$ (`CORR_006`: `confirmed`).
   - $M_2$ columns 5–6: Derived entries match App. A $\Delta_{45}, \Delta_{46}$ (`C'_{33}q_k - (C'_{23}i - C'_{34}q_k)\eta_{k+2} - C'_{34}i`) with **`0` residual**, whereas printed Eq. (46) repeated Eq. (45)'s $M_2$ bracket (`CORR_006`: `confirmed`).

5. **Row 5 — Eq. (39) $y$-Displacement Continuity at $z=0$:**
   - $\Delta_{51..54} = \gamma_{1..4}$, $\Delta_{55}=-\eta_3$, $\Delta_{56}=-\eta_4$. **Residual vs Eq. (47) & App. A:** `0`. Status: **Verified**.

6. **Row 6 — Eq. (40) $z$-Displacement Continuity at $z=0$:**
   - $\Delta_{61..64} = 1$, $\Delta_{65}=\Delta_{66}=-1$. **Residual vs Eq. (48) & App. A:** `0`. Status: **Verified**.

## Conclusion on Internal Consistency
The full $6\times 6$ matrix is **not** yet internally consistent for production solving because `CORR_005` (factor of `2` in $\Delta_{35}, \Delta_{36}$ vs standard $M_2$ strain) and the $M_1$ diagonal-strain factor-of-2 convention between Eqs. (6)–(7) and Eqs. (44), (46) remain unresolved without domain-expert sign-off.
