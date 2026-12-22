# Phase 2.4 — Independent Audit of the $M_2$ Shear-Traction Convention (`CORR_005`)

**Foundation Paper:** *Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure*, N. Pradhan, S. Saha, S. K. Samal, S. Pramanik, *Eur. Phys. J. Plus* (2023) 138:410.

---

## 1. Examination of the Strain Convention Across the Paper

1. **Eq. (4) (p. 4):** Defines $e_{ij} = \frac{\partial u_i}{\partial x_j} + \frac{\partial u_j}{\partial x_i}$.
   - For $i \neq j$, this is the engineering shear strain $e_{23} = \frac{\partial u_2}{\partial z} + \frac{\partial u_3}{\partial y}$.
   - For $i = j$, literal evaluation gives $e_{22} = 2\frac{\partial u_2}{\partial y}$ and $e_{33} = 2\frac{\partial u_3}{\partial z}$.
2. **$M_1$ Governing Equations (6)–(7) (p. 4):** Have $2 B'_{22} \frac{\partial^2 u_2}{\partial y^2}$ and $2 B'_{33} \frac{\partial^2 u_3}{\partial z^2}$, consistent with $e_{ii} = 2\frac{\partial u_i}{\partial x_i}$ in Eq. (3). However, Eqs. (44) and (46) write $(B'_{23}i\gamma_1 + B'_{33}s_1)$ (without a factor of 2).
3. **$M_2$ Governing Equations (21)–(22) (p. 6):** Have $1 \cdot C'_{22} \frac{\partial^2 v_2}{\partial y^2}$ and $1 \cdot C'_{33} \frac{\partial^2 v_3}{\partial z^2}$, and Appendix A $\Delta_{45}, \Delta_{46}$ (from $\sigma_{33}$) have $C'_{33} q_{1,2} - (C'_{23} i - C'_{34} q_{1,2})\eta_{3,4} - C'_{34} i$ (without a factor of 2). This establishes that $M_2$ uses $e_{22} = \frac{\partial v_2}{\partial y}$, $e_{33} = \frac{\partial v_3}{\partial z}$, and $e_{23} = \frac{\partial v_2}{\partial z} + \frac{\partial v_3}{\partial y}$.

---

## 2. Independent Derivation of $M_2$ Shear Traction

Starting from Eq. (19) (p. 5):
$$
(1 - \epsilon_2^2 \nabla^2)\sigma_{23} = C_{14} e_{11} + C_{24} e_{22} + C_{34} e_{33} + C_{44} e_{23}.
$$
At $z = 0$, $C_{ij} = C'_{ij} b^0 = C'_{ij}$ (Eq. 20), and by Eq. (1), $v_1 = 0, \partial/\partial x \equiv 0 \implies e_{11} = 0$.
Substituting Eq. (36) ($v_2, v_3$):
- **Contribution from $e_{22} = \frac{\partial v_2}{\partial y}$ at $z=0$:**
  $$C'_{24} e_{22}\big|_{z=0} = k \left( C'_{24} i \eta_3 R_{21} + C'_{24} i \eta_4 R_{22} \right) e^{ik(y-ct)}.$$
- **Contribution from $e_{33} = \frac{\partial v_3}{\partial z}$ at $z=0$:**
  $$C'_{34} e_{33}\big|_{z=0} = k \left( -C'_{34} q_1 R_{21} - C'_{34} q_2 R_{22} \right) e^{ik(y-ct)}.$$
- **Contribution from $e_{23} = \frac{\partial v_2}{\partial z} + \frac{\partial v_3}{\partial y}$ at $z=0$:**
  $$C'_{44} e_{23}\big|_{z=0} = k \left[ C'_{44}(i - q_1 \eta_3) R_{21} + C'_{44}(i - q_2 \eta_4) R_{22} \right] e^{ik(y-ct)}.$$

Summing all three contributions gives:
$$
(1 - \epsilon_2^2 \nabla^2)\sigma_{23}\big|_{z=0} = -k \left[ C'_{34} q_1 - (C'_{24} i - C'_{44} q_1)\eta_3 - C'_{44} i \right] R_{21} e^{ik(y-ct)} - k \left[ C'_{34} q_2 - (C'_{24} i - C'_{44} q_2)\eta_4 - C'_{44} i \right] R_{22} e^{ik(y-ct)}.
$$

*(Note: Even if literal Eq. 4 $e_{ii} = 2\partial v_i/\partial x_i$ were applied to $e_{22}, e_{33}$ only, $C'_{44}e_{23}$ would still lack a factor of 2, yielding $2C'_{34}q_1 - 2C'_{24}i\eta_3 + C'_{44}(q_1\eta_3 - i)$, which still does not match the printed $2[\dots]$.)*

---

## 3. Independent Derivation of $M_1$ Shear Traction

From Eq. (3) (p. 4): $(1 - \epsilon_1^2 \nabla^2)\tau_{23} = (B_{22} - B_{23}) e_{23}$. At $z = 0$, $B_{ij} = B'_{ij} e^0 = B'_{ij}$ (Eq. 5).
Substituting Eq. (18) (with `CORR_002` pairing $D_{12} e^{ks_2 z}, D_{21} e^{-ks_1 z}$) into $e_{23} = \frac{\partial u_2}{\partial z} + \frac{\partial u_3}{\partial y}$ at $z = 0$ gives:
- Coefficient of $D_{11}$: $k (B'_{22} - B'_{23})(s_1 \gamma_1 + i) e^{ik(y-ct)}$
- Coefficient of $D_{12}$: $k (B'_{22} - B'_{23})(s_2 \gamma_2 + i) e^{ik(y-ct)}$
- Coefficient of $D_{21}$: $k (B'_{22} - B'_{23})(i - s_1 \gamma_3) e^{ik(y-ct)}$
- Coefficient of $D_{22}$: $k (B'_{22} - B'_{23})(i - s_2 \gamma_4) e^{ik(y-ct)}$

---

## 4. Reconstruction of Eq. (41) and SymPy Comparison

Combining $(1-\epsilon_1^2\nabla^2)\tau_{23}\big|_{z=0} - (1-\epsilon_2^2\nabla^2)\sigma_{23}\big|_{z=0} = 0$ and dividing by $k e^{ik(y-ct)}$:
$$
(B'_{22} - B'_{23})(s_1 \gamma_1 + i) D_{11} + (B'_{22} - B'_{23})(s_2 \gamma_2 + i) D_{12} + (B'_{22} - B'_{23})(i - s_1 \gamma_3) D_{21} + (B'_{22} - B'_{23})(i - s_2 \gamma_4) D_{22} \\
+ \left[ C'_{34} q_1 - (C'_{24} i - C'_{44} q_1)\eta_3 - C'_{44} i \right] R_{21} + \left[ C'_{34} q_2 - (C'_{24} i - C'_{44} q_2)\eta_4 - C'_{44} i \right] R_{22} = 0.
$$

- **SymPy verification:**
  - $M_1$ coefficients match $\Delta_{31}..\Delta_{34}$ identically.
  - Derived $M_2$ coefficients equal **exactly $1/2$** of the printed Eq. (45) and Appendix A $\Delta_{35}, \Delta_{36}$ (`Printed - 2 * Derived = 0`).
  - **Impact on determinant:** Scaling only columns 5–6 of Row 3 by `2` (while leaving columns 1–4 unscaled) alters the $6\times 6$ determinant $|\Delta_{ij}|_{6\times 6} = 0$ and shifts the dispersion roots $c(k)$ (though it cancels in the $H=0$ half-space limit Eq. 53).

---

## 5. Final Decision: **Outcome C**

> **Outcome C — The paper is internally inconsistent and domain-expert approval is necessary.**

**Evidence:**
1. Direct derivation from Eq. (19) and Eq. (41) using the $M_2$ strain convention of Eqs. (21)–(22) and $\Delta_{45}, \Delta_{46}$ produces **no factor of `2`**.
2. However, the paper's $M_1$ constitutive law (Eq. 3: $\tau_{23} = (B_{22}-B_{23})e_{23}$) vs. $M_2$ constitutive law (Eq. 19: $\sigma_{23} = C_{44}e_{23}$) and $M_1$ normal stress reduction (Eq. 44/46 dropping the `2` from $e_{ii} = 2\partial u_i/\partial x_i$) already exhibit an undocumented factor-of-2 convention mismatch, and **both** Eq. (45) and Appendix A $\Delta_{35}, \Delta_{36}$ consistently print the leading `2`.
3. Therefore, `CORR_005` (`PAPER_EQ_045`, `Delta_35`, `Delta_36`) remains `human_review_required` (`needs_review`) until the domain expert confirms whether to retain or remove the factor of `2`.
