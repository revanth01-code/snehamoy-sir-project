# Phase 2.8 Task A — Strain Convention Audit

**Source Equations:** Eq. (4) [p. 4], Eqs. (3), (5)–(7) [p. 4], Eqs. (19)–(22) [pp. 5–6], Eqs. (37)–(48) [pp. 7–8].

## 1. Literal Eq. (4) vs. Standard Diagonal Strain

Eq. (4) defines:
$$e_{ij} = \frac{\partial u_i}{\partial x_j} + \frac{\partial u_j}{\partial x_i},$$
which gives $e_{ii} = 2\frac{\partial u_i}{\partial x_i}$ on the diagonal and $e_{23} = \frac{\partial u_2}{\partial z} + \frac{\partial u_3}{\partial y}$ off the diagonal.

### Symbolic Residual Table (Verified in `audit_phase_2_8.py`)

| Layer & Equations | Literal Eq. (4) ($e_{ii} = 2\partial_i u_i$) | Standard Diagonal ($e_{ii} = \partial_i u_i$) | Conclusion |
|---|---|---|---|
| **$M_1$ Governing Eqs. (6)–(7)** | **`(0, 0)`** (exact match) | Non-zero residuals ($-B'_{22}\partial_{yy}u_2$, $-B'_{33}\partial_{zz}u_3$, etc.) | Eqs. (6)–(7) use **literal Eq. (4)** ($e_{ii}=2\partial_i u_i$). |
| **$M_1$ Normal Traction Eqs. (44), (46)** | Non-zero factor-of-2 difference ($2 B'_{23}i\gamma_k \pm 2 B'_{33}s_k$ vs printed $1\cdot$) | **`0`** (matches printed $B'_{23}i\gamma_k \pm B'_{33}s_k$ up to sign `CORR_004/006`) | Eqs. (44), (46) drop the `2` from $e_{ii}=2\partial_i u_i$. |
| **$M_2$ Governing Eqs. (21)–(22)** | Non-zero residuals ($C'_{22}\partial_{yy}v_2$, $C'_{33}\partial_{zz}v_3$, etc.) | **`(0, 0)`** (exact match on all spatial terms) | Eqs. (21)–(22) use **standard diagonal strain** ($e_{ii}=\partial_i v_i$). |
| **$M_2$ Normal Traction $\Delta_{45}, \Delta_{46}$** | Non-zero factor-of-2 difference on $C'_{23}, C'_{33}$ | **`0`** (matches App. A $\Delta_{45}, \Delta_{46}$ identically) | $\Delta_{45}, \Delta_{46}$ use **standard diagonal strain**. |
| **$M_2$ Shear Traction Eq. (45) / $\Delta_{35}, \Delta_{36}$** | Does not match `2[...]` ($C'_{44}e_{23}$ has no `2`) | Gives `1[...]` (exact half of printed `2[...]`) | `CORR_005` remains **`human_review_required`**. |

## 2. Explanation
The paper writes Eq. (4) once, applies its literal diagonal factor of `2` in $M_1$ governing equations (6)–(7), drops the diagonal `2` in $M_1$ boundary/interface equations (44) & (46), and uses standard $e_{ii} = \partial_i v_i$ throughout $M_2$ Eqs. (21)–(22) and $\Delta_{45}, \Delta_{46}$. Because this convention shift is undocumented in the paper, both interpretations are documented and `CORR_005` remains blocked for human sign-off.
