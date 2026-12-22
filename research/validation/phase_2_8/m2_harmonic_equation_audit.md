# Phase 2.8 Task C — $M_2$ Harmonic Equation Audit (`CORR_012`)

**Source Equations:** Eq. (22) [p. 6], Eqs. (24)–(28) [pp. 6–7].

## 1. Independent Derivation of Eqs. (24)–(27) from Eqs. (21)–(22)
Substituting Eq. (23) ($v_2 = (L_1 e^{kqz} + L_2 e^{-kqz})e^{ik(y-ct)}$, $v_3 = (R_1 e^{kqz} + R_2 e^{-kqz})e^{ik(y-ct)}$) into the derived $M_2$ PDEs (using standard diagonal strain $e_{ii}=\partial_i v_i$ and derived inertia $+\rho'_2 c^2\{1+\epsilon_2^2 k^2(1-q^2)\}$):

- **Eq. (24) ($+q$, $y$-direction):** `(0, 0)` residual against printed Eq. (24).
- **Eq. (25) ($-q$, $y$-direction):** `(0, 0)` residual against printed Eq. (25).
- **Eq. (26) ($+q$, $z$-direction):**
  - $L_1$ coefficient: `0` residual.
  - $R_1$ coefficient: Eq. (22) contains $\log b\left(C'_{34}\frac{\partial v_3}{\partial y} + C'_{33}\frac{\partial v_3}{\partial z}\right)$, which upon substituting $e^{kqz + ik(y-ct)}$ gives $\frac{\log b}{k}(C'_{34} i + C'_{33} q)$. Printed Eq. (26) instead prints $\frac{\log b}{k}(C'_{33} i + C'_{34} q)$, swapping $C'_{33}$ and $C'_{34}$.
  - **Exact symbolic residual (`Derived - Printed`):** $\frac{\log b}{k}(C'_{33} q - i C'_{33} - C'_{34} q + i C'_{34})$.
- **Eq. (27) ($-q$, $z$-direction):**
  - $L_2$ coefficient: `0` residual.
  - $R_2$ coefficient: Same $C'_{33}/C'_{34}$ swap.
  - **Exact symbolic residual (`Derived - Printed`):** $\frac{\log b}{k}(-C'_{33} q - i C'_{33} + C'_{34} q + i C'_{34})$.

## 2. Assessment of `CORR_012`
The $C'_{33}/C'_{34}$ swap in printed Eqs. (26)–(28) is **mathematically confirmed** as a discrepancy relative to Eq. (22). Both the original source expressions and the derived expressions are preserved; `CORR_012` remains `human_review_required` pending domain-expert approval.
