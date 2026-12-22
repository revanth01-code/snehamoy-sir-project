# Domain-Expert Mathematical Review Document

**Foundation Paper:** *Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure*  
**Authors:** N. Pradhan, S. Saha, S. K. Samal, S. Pramanik — *The European Physical Journal Plus* (2023) 138:410  
**Purpose:** Obtain explicit mathematical sign-off on all typographical discrepancies, convention ambiguities, and Appendix expressions before enabling the deterministic dispersion and characteristic-root solvers.

---

## Part I — Critical Decisions Blocking Dispersion & Characteristic Solvers

### 1. `CORR_005` — Factor of `2` in Lower-Layer ($M_2$) Shear-Traction Interface Condition
- **Paper Location:** Eq. (45) [p. 8] and Appendix A $\Delta_{35}, \Delta_{36}$ [p. 16].
- **Original Printed Expression:**
  $$2\big[C'_{34}q_1 - (C'_{24}i - C'_{44}q_1)\eta_3 - C'_{44}i\big] R_{21} + 2\big[C'_{34}q_2 - (C'_{24}i - C'_{44}q_2)\eta_4 - C'_{44}i\big] R_{22}$$
- **Independently Derived Expression:**
  $$\big[C'_{34}q_1 - (C'_{24}i - C'_{44}q_1)\eta_3 - C'_{44}i\big] R_{21} + \big[C'_{34}q_2 - (C'_{24}i - C'_{44}q_2)\eta_4 - C'_{44}i\big] R_{22} \quad (\text{no leading } 2)$$
- **Supporting Equations & Reasoning:**
  - Eq. (41) [p. 8] equates $(1-\epsilon_1^2\nabla^2)\tau_{23} = (1-\epsilon_2^2\nabla^2)\sigma_{23}$ at $z=0$.
  - Eq. (3) [p. 4] gives $(1-\epsilon_1^2\nabla^2)\tau_{23} = (B_{22}-B_{23})e_{23}$.
  - Eq. (19) [p. 5] gives $(1-\epsilon_2^2\nabla^2)\sigma_{23} = C_{14}e_{11} + C_{24}e_{22} + C_{34}e_{33} + C_{44}e_{23}$.
  - Eqs. (21)–(22) [p. 6] and Appendix A $\Delta_{45}, \Delta_{46}$ [p. 16] establish that $M_2$ uses $e_{22} = \partial v_2/\partial y$, $e_{33} = \partial v_3/\partial z$, $e_{23} = \partial v_2/\partial z + \partial v_3/\partial y$ (no factor of `2`).
- **What Remains Ambiguous:** Both Eq. (45) and Appendix A $\Delta_{35}, \Delta_{36}$ consistently print the leading `2`. Note also that in the isotropic limit, $B_{22}-B_{23} = 2\mu$ in Eq. (3) whereas $C_{44} = \mu$ in Eq. (19), yet the paper does not state a factor-of-2 rescaling.
- **Decision Required:** Should $\Delta_{35}, \Delta_{36}$ and Eq. (45) use **factor `1`** (direct consequence of Eqs. 19 and 41) or **factor `2`** (as printed in Eq. 45 and Appendix A)?
- **Solver Consequences:** Scaling only columns 5–6 of Row 3 by `2` (while leaving columns 1–4 unscaled) changes the $6\times 6$ determinant $|\Delta_{ij}|_{6\times 6} = 0$ and shifts the computed phase velocity $c(k)$ and attenuation curves.

---

### 2. `CORR_007` & `CORR_008` — Classical Isotropic Half-Space Limit
- **Paper Location:** Section 3.4, Eqs. (53)–(54) [p. 9].
- **Original Printed Expressions:**
  - Below Eq. (53): $\widetilde{\Delta}_{35} = q_1\eta_3 - i,\; \widetilde{\Delta}_{36} = q_2\eta_4 - i,\; \widetilde{\Delta}_{45} = C_{33}q_1 - C_{23}i,\; \widetilde{\Delta}_{45} = C_{33}q_1 - C_{23}i$.
  - Eq. (54): $\left(2 - \frac{c^2}{c_\alpha^2}\right)^2 = 4\sqrt{1 - \frac{c^2}{c_\beta^2}}\sqrt{1 - \frac{c^2}{c_\alpha^2}}$, with $c_\alpha = \sqrt{\frac{C_{22}}{\rho_2}}$ and $c_\beta = \sqrt{\frac{C_{23}}{\rho_2}}$.
- **Independently Derived Expressions (from full $6\times 6$ matrix at $H=0$, conditional on $\det(M_{1,4\times 4})\neq 0$):**
  - $\widetilde{\Delta}_{45} = C_{33}q_1 - C_{23}i\eta_3$, $\quad \widetilde{\Delta}_{46} = C_{33}q_2 - C_{23}i\eta_4$.
  - $\left(2 - \frac{c^2}{c_\beta^2}\right)^2 = 4\sqrt{1 - \frac{c^2}{c_\beta^2}}\sqrt{1 - \frac{c^2}{c_\alpha^2}}$, with $c_\alpha = \sqrt{\frac{C_{22}}{\rho_2}}$ and $c_\beta = \sqrt{\frac{C_{44}}{\rho_2}}$.
- **What Remains Ambiguous:** Whether the printed $c_\alpha^2$ on the LHS of Eq. (54) and $c_\beta = \sqrt{C_{23}/\rho_2}$ are purely typographical errors in the published manuscript.
- **Decision Required:** Approve replacing the printed Eq. (54) LHS and $c_\beta$ definition with the derived classical isotropic Rayleigh equation and $c_\beta = \sqrt{C_{44}/\rho_2}$ for classical-limit validation tests.
- **Solver Consequences:** Using the printed Eq. (54) or $c_\beta = \sqrt{C_{23}/\rho_2}$ would fail to reproduce the classical isotropic Rayleigh wave speed.

---

### 3. `CORR_009` — Upper-Layer ($M_1$) Characteristic Polynomial Coefficients $F_1$–$F_5$
- **Paper Location:** Eq. (14) [p. 5] and Appendix A ($F_1$–$F_5$) [p. 15].
- **Original Printed Expression:** $F_1 = B'_{22} B'_{33} k^2 H^2 - 2 B'_{23} B'_{33} k^2 H^2 - 2 B_{22}^{\prime 2} k^2 H^2 (c/\beta_1)^2 \epsilon_1^2 + \dots$ (and $F_2$–$F_5$ on p. 15).
- **Independently Derived Expression:** Expanding $\det(M^{(1)}) = 0$ directly from Eqs. (9) and (11) [pp. 4–5] yields $F_1 \propto (B'_{22}-B'_{23})B'_{33} k^2 H^2 + \dots$ (1:1 ratio instead of 1:-2), retains $k^2/k^4$ factors on $\epsilon_1$-terms and $H^2$ on $a$-terms, and avoids typos in $F_3$ (`B'_{22}B'_{22}`, `B'_{33}{}^2`).
- **Decision Required:** Approve computing the characteristic roots $s_1, s_2$ directly from the $2\times 2$ system of Eqs. (9) and (11) (or its exact symbolic expansion) rather than the printed Appendix A $F_1$–$F_5$ formulas.
- **Solver Consequences:** Using the printed Appendix A $F_1$–$F_5$ formulas produces incorrect roots $s_1, s_2$ whenever $a \neq 0$ or $\epsilon_1 \neq 0$.

---

### 4. `CORR_010` — Lower-Layer ($M_2$) Characteristic Polynomial Coefficients $J_1$–$J_5$
- **Paper Location:** Eq. (29) [p. 7] and Appendix A ($J_1$–$J_5$) [pp. 15–16].
- **Original Printed Expression:** $J_3$ prints `C22 C'_{33} k^2 H^2 \rho_1'^2` (missing prime/subscript); $J_5$ includes an extraneous `+ q^4(C_{34}^{\prime 2} k^2 H^2 \rho_1^{\prime 2} - \dots)` block; $J_1$–$J_5$ omit powers of $k$ on $\epsilon_2$-terms and $H$ on $\log b$-terms.
- **Independently Derived Expression:** Exact expansion of $\det(M^{(2)}) = 0$ from Eqs. (24) and (26) [p. 6].
- **Decision Required:** Approve computing the characteristic roots $q_1, q_2$ directly from the $2\times 2$ system of Eqs. (24) and (26) rather than the printed Appendix A $J_1$–$J_5$ formulas.
- **Solver Consequences:** Using the printed Appendix A $J_5$ (with the extra $q^4$ block) or omitted $k, H$ powers produces incorrect roots $q_1, q_2$.

---

### 5. `CORR_012` — Swapped $C'_{33}$ and $C'_{34}$ in $\log b$ Terms of Eqs. (26)–(28)
- **Paper Location:** Eqs. (26)–(27) [p. 6] and Eq. (28) [p. 7].
- **Original Printed Expression:** $\frac{\log b}{k}(C'_{33} i \pm C'_{34} q)$ multiplying $R_1, R_2$.
- **Independently Derived Expression (from Eq. 22 [p. 6]):** $\frac{\log b}{k}(C'_{34} i \pm C'_{33} q)$.
- **Decision Required:** Confirm whether the $z$-equation harmonic reduction should use $\frac{\log b}{k}(C'_{34} i \pm C'_{33} q)$ derived from Eq. (22), or retain the printed Eqs. (26)–(28).
- **Solver Consequences:** Affects $q_1, q_2$ and $\eta_3, \eta_4$ whenever the substrate is graded ($\log b \neq 0$).

---

### 6. `CORR_013` — Nonlocal Inertia Sign in Eq. (21) & Implicit $\nabla^2(b^z)$ Commutation
- **Paper Location:** Eqs. (21)–(22) [p. 6].
- **Original Printed Expression:** Eq. (21) prints $-\rho'_2 \frac{\partial^2 v_2}{\partial t^2} - \rho'_2 \epsilon_2^2 \left(\frac{\partial^4 v_2}{\partial y^2 \partial t^2} + \frac{\partial^4 v_2}{\partial z^2 \partial t^2}\right)$, whereas Eq. (22) and Eqs. (24)–(27) use $+ \rho'_2 \epsilon_2^2(\dots)$.
- **Additional Observation:** Applying $(1 - \epsilon_2^2 \nabla^2)$ to $\rho_2 \partial_{tt} v_i$ with $\rho_2 = \rho'_2 b^z$ via the product rule would also generate $2(\log b)\partial_{ztt} v_i + (\log b)^2 \partial_{tt} v_i$ terms, which are omitted in Eqs. (21)–(27).
- **Decision Required:** Confirm (a) that Eq. (21)'s `-` sign is a typo for `+` (matching Eq. 22 and Eqs. 24–27), and (b) whether the solver should follow the paper's commuted inertia convention ($+\rho'_2 c^2\{1+\epsilon_2^2 k^2(1-q^2)\}$ in Eqs. 24–27).
- **Solver Consequences:** Determines the exact inertia term in $M_2$ for all nonlocal graded runs ($\epsilon_2 \neq 0, \log b \neq 0$).

---

## Part II — Algebraically Justified Corrections Awaiting Sign-Off

The following corrections have **zero-residual algebraic derivations** from the paper's own equations and are stored in `computational_latex` alongside the untouched `source_latex`:

| Correction ID | Paper Location | Original Printed Expression | Derived Computational Expression | Supporting Equations |
|---|---|---|---|---|
| `CORR_001` | Eq. (13), p. 5 | 2nd denom: `(B'_{22}-B'_{23})is + 2B'_{23}\frac{a}{k}i`; 2nd num: `-2B'_{33}\frac{a}{k}s` | 2nd denom: `(B'_{22}+B'_{23})is + 2B'_{23}\frac{a}{k}i`; 2nd num: `+2B'_{33}\frac{a}{k}s` | Eqs. (9), (11) [pp. 4–5] |
| `CORR_002` | Eq. (18), p. 5 | `...\gamma_2 D_{21} e^{ks_2 z} + \gamma_3 D_{12} e^{-ks_1 z}...` | `...\gamma_2 D_{12} e^{ks_2 z} + \gamma_3 D_{21} e^{-ks_1 z}...` | Eqs. (15), (16), (43)–(48) |
| `CORR_003` | Eq. (38), p. 7 | `(1 - \epsilon_2^2 \nabla^2)\tau_{33} = 0` at $z=-H$ | `(1 - \epsilon_1^2 \nabla^2)\tau_{33} = 0` at $z=-H$ | Eqs. (3), (37) [pp. 4, 7] |
| `CORR_004` | App. A $\Delta_{23}, \Delta_{24}$, p. 16 | `(B'_{23}\gamma_{3,4}i + B'_{33}s_{1,2})e^{ks_{1,2}H}` | `(B'_{23}\gamma_{3,4}i - B'_{33}s_{1,2})e^{ks_{1,2}H}` | Eqs. (3), (18), (38), (44) |
| `CORR_006` | Eq. (46) & App. A $\Delta_{43..46}$, pp. 8, 16 | Eq. (46) repeats Eq. (45)'s $M_2$ bracket; App. A $\Delta_{43,44}$ print `+ B'_{33} s_{1,2}` | $\Delta_{43,44}$ use `- B'_{33} s_{1,2}` (Eq. 46); Eq. (46) $M_2$ uses $\Delta_{45,46}$ (`C'_{33}q_{1,2} - (C'_{23}i - C'_{34}q_{1,2})\eta_{3,4} - C'_{34}i`) | Eqs. (3), (18), (19), (36), (42) |
| `CORR_011` | App. C $\Delta''_{51}$, p. 17 | `\Delta''_{51} = \gamma_1` | `\Delta''_{51} = \gamma''_1` | App. C $\Delta''_{52..54}$ [p. 17] |

**Decision Required for Part II:** Confirm that `CORR_001`–`CORR_004`, `CORR_006`, and `CORR_011` may be promoted from `needs_review` to approved computational expressions for Phase 4.
