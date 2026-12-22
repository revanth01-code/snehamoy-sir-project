# Phase 2.4.1 — Derivation of $M_2$ Governing Equations & Shear Traction from Constitutive Relations

**Foundation Paper:** *Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure*, N. Pradhan, S. Saha, S. K. Samal, S. Pramanik, *Eur. Phys. J. Plus* (2023) 138:410.

---

## 1. Source Equations Inspected (Original PDF High-Resolution)
- **Eq. (4) [p. 4]:** $e_{ij} = \frac{\partial u_i}{\partial x_j} + \frac{\partial u_j}{\partial x_i}$.
- **Eq. (19) [p. 5]:**
  - $(1 - \epsilon_2^2 \nabla^2)\sigma_{22} = C_{12} e_{11} + C_{22} e_{22} + C_{23} e_{33} + C_{24} e_{23}$
  - $(1 - \epsilon_2^2 \nabla^2)\sigma_{33} = C_{23} e_{11} + C_{23} e_{22} + C_{33} e_{33} + C_{34} e_{23}$
  - $(1 - \epsilon_2^2 \nabla^2)\sigma_{23} = C_{14} e_{11} + C_{24} e_{22} + C_{34} e_{33} + C_{44} e_{23}$
- **Eq. (20) [p. 6]:** $C_{ij} = C'_{ij} b^z = C'_{ij} e^{(\log b)z}$, $\rho_2 = \rho'_2 b^z = \rho'_2 e^{(\log b)z}$.
- **Eqs. (21)–(22) [p. 6]:** Printed $M_2$ equations of motion.
- **Eq. (36) [p. 7], Eq. (41) [p. 8], Eq. (45) [p. 8], Appendix A $\Delta_{35}, \Delta_{36}$ [p. 16].**

---

## 2. Derivation of $M_2$ Governing Equations from Eq. (4) and Eq. (19)

Applying equilibrium without body forces in $M_2$:
$$
\frac{\partial \sigma_{22}}{\partial y} + \frac{\partial \sigma_{23}}{\partial z} = \rho_2 \frac{\partial^2 v_2}{\partial t^2}, \qquad
\frac{\partial \sigma_{23}}{\partial y} + \frac{\partial \sigma_{33}}{\partial z} = \rho_2 \frac{\partial^2 v_3}{\partial t^2},
$$
and applying $(1 - \epsilon_2^2 \nabla^2)$ to both sides (with $v_1 = 0, \partial/\partial x \equiv 0 \implies e_{11} = 0$):

### Case A: Literal Eq. (4) ($e_{22} = 2\frac{\partial v_2}{\partial y},\; e_{33} = 2\frac{\partial v_3}{\partial z},\; e_{23} = \frac{\partial v_2}{\partial z} + \frac{\partial v_3}{\partial y}$)
Substituting into Eq. (19) and Eq. (20), then dividing by $b^z$, SymPy yields the spatial operator:
- **$y$-equation:** $2 C'_{22}\frac{\partial^2 v_2}{\partial y^2} + 3 C'_{24}\frac{\partial^2 v_2}{\partial y\partial z} + C'_{44}\frac{\partial^2 v_2}{\partial z^2} + \log b\left(2 C'_{24}\frac{\partial v_2}{\partial y} + C'_{44}\frac{\partial v_2}{\partial z}\right) + C'_{24}\frac{\partial^2 v_3}{\partial y^2} + (2 C'_{23} + C'_{44})\frac{\partial^2 v_3}{\partial y\partial z} + 2 C'_{34}\frac{\partial^2 v_3}{\partial z^2} + \log b\left(C'_{44}\frac{\partial v_3}{\partial y} + 2 C'_{34}\frac{\partial v_3}{\partial z}\right)$.
- **Symbolic difference (`Derived (Literal Eq. 4) - Printed Eq. (21)`):**
  $$C'_{22}\frac{\partial^2 v_2}{\partial y^2} + C'_{23}\frac{\partial^2 v_3}{\partial y\partial z} + C'_{24}\log b\,\frac{\partial v_2}{\partial y} + C'_{24}\frac{\partial^2 v_2}{\partial y\partial z} + C'_{34}\log b\,\frac{\partial v_3}{\partial z} + C'_{34}\frac{\partial^2 v_3}{\partial z^2} \neq 0.$$
- **Symbolic difference (`Derived (Literal Eq. 4) - Printed Eq. (22)`):**
  $$C'_{23}\log b\,\frac{\partial v_2}{\partial y} + C'_{23}\frac{\partial^2 v_2}{\partial y\partial z} + C'_{24}\frac{\partial^2 v_2}{\partial y^2} + C'_{33}\log b\,\frac{\partial v_3}{\partial z} + C'_{33}\frac{\partial^2 v_3}{\partial z^2} + C'_{34}\frac{\partial^2 v_3}{\partial y\partial z} \neq 0.$$

### Case B: Standard Diagonal Strain ($e_{22} = \frac{\partial v_2}{\partial y},\; e_{33} = \frac{\partial v_3}{\partial z},\; e_{23} = \frac{\partial v_2}{\partial z} + \frac{\partial v_3}{\partial y}$)
Substituting into Eq. (19) and Eq. (20) and dividing by $b^z$:
- **Symbolic difference (`Derived (Standard) - Printed Eq. (21)`) = `0`** (exact term-by-term match for all second-order and $\log b$ first-order terms).
- **Symbolic difference (`Derived (Standard) - Printed Eq. (22)`) = `0`** (exact term-by-term match for all second-order and $\log b$ first-order terms).

*(Note: On the inertia side, Eq. 21 prints $-\rho'_2 \epsilon_2^2(\dots)$ whereas Eq. 22 prints $+\rho'_2 \epsilon_2^2(\dots)$, yet Eqs. 24–27 all use $+\rho'_2 c^2\{1 + \epsilon_2^2 k^2(1-q^2)\}$.)*

---

## 3. Reconstruction of $M_2$ Shear Traction from Eq. (19) & Eq. (36)

Using the $M_2$ strain convention that reproduces Eqs. (21)–(22) ($e_{22} = \partial v_2/\partial y, e_{33} = \partial v_3/\partial z, e_{23} = \partial v_2/\partial z + \partial v_3/\partial y$) at $z = 0$ ($C_{ij} = C'_{ij}$):
- **$C'_{24}$ contribution:** $C'_{24} e_{22}|_{z=0} = k \left( i C'_{24}\eta_3 R_{21} + i C'_{24}\eta_4 R_{22} \right) e^{ik(y-ct)}$.
- **$C'_{34}$ contribution:** $C'_{34} e_{33}|_{z=0} = k \left( -C'_{34} q_1 R_{21} - C'_{34} q_2 R_{22} \right) e^{ik(y-ct)}$.
- **$C'_{44}$ contribution:** $C'_{44} e_{23}|_{z=0} = k \left[ C'_{44}(i - q_1\eta_3) R_{21} + C'_{44}(i - q_2\eta_4) R_{22} \right] e^{ik(y-ct)}$.

Moving $-(1 - \epsilon_2^2 \nabla^2)\sigma_{23}|_{z=0}$ to the LHS of Eq. (41) and dividing by $k e^{ik(y-ct)}$:
- **Derived $R_{21}$ coefficient:** $C'_{34}q_1 - (C'_{24}i - C'_{44}q_1)\eta_3 - C'_{44}i$.
- **Derived $R_{22}$ coefficient:** $C'_{34}q_2 - (C'_{24}i - C'_{44}q_2)\eta_4 - C'_{44}i$.
- **Symbolic difference (`Printed Eq. (45) / Delta_35 - Derived`):**
  $$-i C'_{24}\eta_3 + C'_{34}q_1 + C'_{44}\eta_3 q_1 - i C'_{44} \neq 0,$$
  because the printed Eq. (45) and Appendix A $\Delta_{35}, \Delta_{36}$ contain an extra factor of `2` (`Printed = 2 * Derived`).

---

## 4. Comparison of $M_1$ and $M_2$ Normalizations
- The paper writes Eq. (4) once ($e_{ij} = \partial u_i/\partial x_j + \partial u_j/\partial x_i$) without stating a separate strain definition for $M_2$.
- In $M_1$: Eq. (3) uses $(B_{22}-B_{23})e_{23}$; Eqs. (6)–(7) have $2B'_{22}, 2B'_{33}$ (from $e_{ii}=2\partial u_i/\partial x_i$), yet Eqs. (44) and (46) drop the `2` on $\tau_{33}$.
- In $M_2$: Eq. (19) uses $C_{44}e_{23}$; Eqs. (21)–(22) and $\Delta_{45}, \Delta_{46}$ use $e_{ii}=\partial v_i/\partial x_i$ (factor `1`), yet Eq. (45) and $\Delta_{35}, \Delta_{36}$ print a leading `2`.
- No explicit stiffness or strain rescaling between $M_1$ and $M_2$ is documented in the paper.

---

## 5. Final Outcome: **Outcome C**

> **Outcome C — The paper does not provide enough information to determine the intended normalization; domain-expert clarification remains necessary.**

`CORR_005` (`PAPER_EQ_045`, `Delta_35`, `Delta_36`) remains `human_review_required` (`needs_review`).
