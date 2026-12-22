# Phase 2.8 Task B — Nonlocal Inertia Term Audit

**Source Equations:** Eqs. (19)–(22) [pp. 5–6], Eqs. (24)–(27) [p. 6].

## 1. Derivation of Nonlocal Inertia in $M_2$
Applying $(1 - \epsilon_2^2 \nabla^2)$ to the equilibrium equations $\partial_y \sigma_{22} + \partial_z \sigma_{23} = \rho_2 \partial_{tt} v_2$ and $\partial_y \sigma_{23} + \partial_z \sigma_{33} = \rho_2 \partial_{tt} v_3$ with $\rho_2 = \rho'_2 e^{(\log b)z}$ (Eq. 20):
- **Exact product rule:** $\nabla^2(e^{(\log b)z} \partial_{tt} v_i) = e^{(\log b)z}[\partial_{yytt} v_i + \partial_{zztt} v_i + 2(\log b)\partial_{ztt} v_i + (\log b)^2 \partial_{tt} v_i]$. The extra $2(\log b)\partial_{ztt}v_i + (\log b)^2\partial_{tt}v_i$ terms (`exact_vs_commuted_diff != 0`) are **absent** from Eqs. (21)–(22) and Eqs. (24)–(27), showing the paper implicitly commutes $(1-\epsilon_2^2\nabla^2)$ past $b^z$.
- **Commuted LHS inertia (as used in Eqs. 22, 24–27):** Moving the inertia term to the LHS and dividing by $b^z$ yields:
$$\text{Derived LHS inertia} = -\rho'_2 \left[ \frac{\partial^2 v_i}{\partial t^2} - \epsilon_2^2 \left( \frac{\partial^4 v_i}{\partial y^2 \partial t^2} + \frac{\partial^4 v_i}{\partial z^2 \partial t^2} \right) \right] = -\rho'_2 \frac{\partial^2 v_i}{\partial t^2} + \rho'_2 \epsilon_2^2 \left( \frac{\partial^4 v_i}{\partial y^2 \partial t^2} + \frac{\partial^4 v_i}{\partial z^2 \partial t^2} \right).$$

## 2. Comparison Against Printed Eqs. (21)–(22) & Eqs. (24)–(27)
- **Eq. (21) [p. 6]:** Prints $-\rho'_2 \frac{\partial^2 v_2}{\partial t^2} - \rho'_2 \epsilon_2^2 \left(\frac{\partial^4 v_2}{\partial y^2\partial t^2} + \frac{\partial^4 v_2}{\partial z^2\partial t^2}\right)$ — **sign discrepancy** (`-` instead of `+`, residual $-2\rho'_2 \epsilon_2^2 (\partial_{yytt} v_2 + \partial_{zztt} v_2)$).
- **Eq. (22) [p. 6]:** Prints $-\rho'_2 \frac{\partial^2 v_3}{\partial t^2} + \rho'_2 \epsilon_2^2 \left(\frac{\partial^4 v_3}{\partial y^2\partial t^2} + \frac{\partial^4 v_3}{\partial z^2\partial t^2}\right)$ — **exact match** (`0` residual).
- **Harmonic Substitution (Eq. 23):** Substituting $v_i \sim e^{\pm kqz + ik(y-ct)}$ into the **derived** inertia term gives $+\rho'_2 c^2 \{1 + \epsilon_2^2 k^2 (1 - q^2)\}$ — which **matches all four printed Eqs. (24)–(27)** identically.
- **New Correction Candidate (`CORR_013`):** Eq. (21) has a typographical `-` sign on the $\rho'_2 \epsilon_2^2$ term, while Eqs. (22) and (24)–(27) are consistent with `+`.
