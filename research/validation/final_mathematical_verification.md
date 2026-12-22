# Final Mathematical Verification Report (Phase 2.2)

**Foundation Paper:** *Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure*, N. Pradhan, S. Saha, S. K. Samal, S. Pramanik, *Eur. Phys. J. Plus* (2023) 138:410.

This report documents the independent symbolic derivations (verified with SymPy) of the characteristic polynomials $F_1..F_5$ and $J_1..J_5$, the lower-layer shear traction interface coefficients, the classical isotropic half-space limit, and all 36 entries of the $6\times 6$ dispersion matrix $|\Delta_{ij}|_{6\times 6} = 0$.

---

## 1. Independent Re-derivation of $F_1$–$F_5$ (Upper Stratum $M_1$)

Starting from Eqs. (9) and (11) (pp. 4–5) for the $+ks$ branch ($A_1, D_1$):
$$
M^{(1)}_{11} A_1 + M^{(1)}_{12} D_1 = 0, \qquad M^{(1)}_{21} A_1 + M^{(1)}_{22} D_1 = 0,
$$
where:
- $M^{(1)}_{11} = -2B'_{22} + (B'_{22}-B'_{23})s^2 + (B'_{22}-B'_{23})\frac{a}{k}s + 2\rho'_1 c^2\{1 + k^2\epsilon_1^2(1-s^2)\}$
- $M^{(1)}_{12} = (B'_{22}+B'_{23})is + (B'_{22}-B'_{23})\frac{a}{k}i$
- $M^{(1)}_{21} = (B'_{22}+B'_{23})is + 2B'_{23}\frac{a}{k}i$
- $M^{(1)}_{22} = -(B'_{22}-B'_{23}) + 2B'_{33}s^2 + 2B'_{33}\frac{a}{k}s + 2\rho'_1 c^2\{1 + k^2\epsilon_1^2(1-s^2)\}$

Using $\rho'_1 c^2 = B'_{22}(c/\beta_1)^2$ (with $\beta_1 = \sqrt{B'_{22}/\rho'_1}$ for longitudinal normalization, p. 9) and scaling $\det(M^{(1)})$ by $\frac{k^2 H^2}{2}$:

### Derived Coefficients vs. Appendix A (p. 15)
- **$F_1$ ($s^4$):**
  - **Derived:** $2 B_{22}^{\prime 2} H^2 (c/\beta_1)^4 \epsilon_1^4 k^6 - B_{22}^{\prime 2} H^2 (c/\beta_1)^2 \epsilon_1^2 k^4 + B'_{22} B'_{23} H^2 (c/\beta_1)^2 \epsilon_1^2 k^4 - 2 B'_{22} B'_{33} H^2 (c/\beta_1)^2 \epsilon_1^2 k^4 + B'_{22} B'_{33} H^2 k^2 - B'_{23} B'_{33} H^2 k^2$.
  - **Paper (App. A):** $B'_{22} B'_{33} k^2 H^2 - 2 B'_{23} B'_{33} k^2 H^2 - 2 B_{22}^{\prime 2} k^2 H^2 (c/\beta_1)^2 \epsilon_1^2 + 2 B'_{22} B'_{23} k^2 H^2 (c/\beta_1)^2 \epsilon_1^2 - 4 B'_{22} B'_{33} k^2 H^2 (c/\beta_1)^2 \epsilon_1^2 + 4 B_{22}^{\prime 2} k^2 H^2 (c/\beta_1)^4 \epsilon_1^4$.
  - **Discrepancy:** Not mathematically equivalent. Appendix A prints $-2 B'_{23} B'_{33}$ (should be $-B'_{23} B'_{33}$ relative to $B'_{22} B'_{33}$), doubles the $\epsilon_1^2$ and $\epsilon_1^4$ coefficients, and omits $k^2$ / $k^4$ factors on $\epsilon_1^2$ and $\epsilon_1^4$ (treating $k\epsilon_1$ as if $k^2 H^2$ factored out).
- **$F_2$ ($s^3$):**
  - **Derived:** $a k H^2 \big[ 2(B'_{22} - B'_{23})B'_{33} - (B_{22}^{\prime 2} - B'_{22}B'_{23} + 2B'_{22}B'_{33})(c/\beta_1)^2 \epsilon_1^2 k^2 \big]$.
  - **Paper (App. A):** $4 a B'_{22} B'_{33} k H - 4 a B'_{23} B'_{33} k H - 2 a B_{22}^{\prime 2} k H (c/\beta_1)^2 \epsilon_1^2 + 2 a B'_{22} B'_{23} k H (c/\beta_1)^2 \epsilon_1^2 - 4 a B'_{22} B'_{33} k H (c/\beta_1)^2 \epsilon_1^2$.
  - **Discrepancy:** Not mathematically equivalent (factor of 2 difference, $H$ instead of $H^2$, and missing $k^2$ on $\epsilon_1^2$ terms).
- **$F_3, F_4, F_5$ ($s^2, s^1, s^0$):**
  - **Discrepancy:** Same systematic differences: Appendix A drops powers of $H$ on $a$-terms and powers of $k$ on $\epsilon_1$-terms, and $F_3$ in Appendix A prints `- 4 B'_{22} B'_{22} k^2 H^2` (and `- 2 B'_{22} B_{33}^{\prime 2}` instead of `- 2 B'_{22} B'_{23}`), plus repeated `- 8 B_{22}^{\prime 2} k^2 H^2 (c/\beta_1)^4 \epsilon_1^4` twice.
  - **Conclusion:** For Phase 4 solver implementation, the quartic roots $s_1, s_2$ **must** be computed directly from the determinant of Eqs. (9) & (11) (or the SymPy-derived $F_1..F_5$), not from the printed Appendix A $F_1..F_5$ formulas, pending domain-expert sign-off.

---

## 2. Independent Re-derivation of $J_1$–$J_5$ (Lower Substrate $M_2$)

Starting from Eqs. (24) and (26) (p. 6) for the $+kq$ branch ($L_1, R_1$) and substituting $\rho'_2 c^2 = (\rho'_2/\rho'_1) B'_{22} (c/\beta_1)^2$, we scale $-\det(M^{(2)})$ by $k^2 H^2 \rho_1^{\prime 2}$:

- **$J_1$ ($q^4$):**
  - **Derived:** $(C_{34}^{\prime 2} - C'_{33} C'_{44}) H^2 k^2 \rho_1^{\prime 2} + B'_{22}(C'_{33} + C'_{44}) H^2 k^4 (c/\beta_1)^2 \epsilon_2^2 \rho'_1 \rho'_2 - B_{22}^{\prime 2} H^2 k^6 (c/\beta_1)^4 \epsilon_2^4 \rho_2^{\prime 2}$.
  - **Comparison with App. A:** Term signs and elastic/density coefficients match $J_1$ on p. 15, except Appendix A writes $k^2 H^2$ instead of $k^4 H^2$ on $\epsilon_2^2$ terms and $k^2 H^2$ instead of $k^6 H^2$ on $\epsilon_2^4$ terms.
- **$J_2$ ($q^3$):**
  - **Comparison with App. A:** Elastic and density terms match, except Appendix A writes $k H$ instead of $k H^2$ on $\log b$ terms and $k^2 H^2$ instead of $k^4 H^2$ on $\epsilon_2^2$ terms.
- **$J_3$ ($q^2$):**
  - **Comparison with App. A:** Confirms `C22` in Appendix A $J_3$ is a formatting typo for `C'_{22}`. Same $k, H$ power omissions on $\epsilon_2^2, \epsilon_2^4, \log b$ terms.
- **$J_4$ ($q^1$):**
  - **Comparison with App. A:** Same $k, H$ power omissions on $\epsilon_2^2, \log b$ terms.
- **$J_5$ ($q^0$):**
  - **Comparison with App. A:** The independent derivation of $J_5$ has **no** $q^4$ dependence. The `+ q^4(...)` parenthetical printed inside $J_5$ on p. 16 is confirmed to be an extraneous typesetting/copy-paste artifact equal to $-q^4 J_1$.

---

## 3. Resolution of the Shear Traction Factor (`CORR_005`)

Starting from Eq. (19) (p. 5) for the lower monoclinic substrate $M_2$:
$$
(1 - \epsilon_2^2 \nabla^2)\sigma_{23} = C_{14} e_{11} + C_{24} e_{22} + C_{34} e_{33} + C_{44} e_{23}.
$$
At the interface $z = 0$, $C_{ij} = C'_{ij} b^0 = C'_{ij}$ (Eq. 20). Using Eq. (1) ($v_1 = 0, \partial/\partial x \equiv 0 \implies e_{11} = 0$) and substituting Eq. (36):
$$
v_2(y,z,t) = (\eta_3 R_{21} e^{-k q_1 z} + \eta_4 R_{22} e^{-k q_2 z}) e^{ik(y-ct)}, \qquad v_3(y,z,t) = (R_{21} e^{-k q_1 z} + R_{22} e^{-k q_2 z}) e^{ik(y-ct)},
$$
the spatial derivatives evaluated at $z = 0$ (omitting the common $e^{ik(y-ct)}$ factor) are:
- $\frac{\partial v_2}{\partial y}\big|_{z=0} = ik(\eta_3 R_{21} + \eta_4 R_{22})$
- $\frac{\partial v_3}{\partial z}\big|_{z=0} = -k(q_1 R_{21} + q_2 R_{22})$
- $\frac{\partial v_2}{\partial z}\big|_{z=0} = -k(q_1 \eta_3 R_{21} + q_2 \eta_4 R_{22})$
- $\frac{\partial v_3}{\partial y}\big|_{z=0} = ik(R_{21} + R_{22})$
- $e_{23}\big|_{z=0} = \left(\frac{\partial v_2}{\partial z} + \frac{\partial v_3}{\partial y}\right)\Big|_{z=0} = k\left[(i - q_1 \eta_3) R_{21} + (i - q_2 \eta_4) R_{22}\right] e^{ik(y-ct)}$.

Using the $M_2$ diagonal strain convention implied by Eqs. (21)–(22) ($e_{22} = \partial v_2/\partial y$, $e_{33} = \partial v_3/\partial z$, since Eqs. 21–22 have $1\cdot C'_{22}$ and $1\cdot C'_{33}$, unlike $M_1$ Eqs. 6–7 which have $2 B'_{22}$ and $2 B'_{33}$ from Eq. 4's $e_{ii} = 2\partial u_i/\partial x_i$), applying the nonlocal operator $(1 - \epsilon_2^2 \nabla^2)$ to $\sigma_{23}$ at $z=0$ yields:
$$
(1 - \epsilon_2^2 \nabla^2)\sigma_{23}\big|_{z=0} = -k \left[ C'_{34} q_1 - (C'_{24} i - C'_{44} q_1)\eta_3 - C'_{44} i \right] R_{21} e^{ik(y-ct)} - k \left[ C'_{34} q_2 - (C'_{24} i - C'_{44} q_2)\eta_4 - C'_{44} i \right] R_{22} e^{ik(y-ct)}.
$$
Substituting this and $(1-\epsilon_1^2\nabla^2)\tau_{23}|_{z=0} = k(B'_{22}-B'_{23})[(s_1\gamma_1+i)D_{11} + (s_2\gamma_2+i)D_{12} + (i-s_1\gamma_3)D_{21} + (i-s_2\gamma_4)D_{22}]e^{ik(y-ct)}$ into interface condition Eq. (41) gives **no leading factor of `2`** on the $R_{21}, R_{22}$ coefficients.

**Decision (`human_review_required`):** Both Eq. (45) and Appendix A $\Delta_{35}, \Delta_{36}$ print a leading `2[...]`. Note also that in the isotropic limit, $B_{22}-B_{23} = 2\mu$ in Eq. (3) whereas $C_{44} = \mu$ in Eq. (19), creating a factor-of-2 normalization difference between $M_1$ and $M_2$ shear moduli. Because the paper does not explicitly document a factor-of-2 rescaling, `CORR_005` cannot be resolved without domain-expert approval and remains `human_review_required` (`needs_review`).

---

## 4. Independent Re-derivation of the Classical Limit (`CORR_007`, `CORR_008`)

Setting $H = 0$, $C_{24} = C_{34} = 0$, $a = 0 = \log b$, $\epsilon_1 = 0 = \epsilon_2$, and isotropic stiffnesses $C_{22} = C_{33} = \lambda + 2\mu$, $C_{23} = \lambda$, $C_{44} = \mu$:
1. The M2 quartic (29) factors into $(q^2 - q_1^2)(q^2 - q_2^2) = 0$ with $q_1 = \sqrt{1 - c^2/c_\alpha^2}$ and $q_2 = \sqrt{1 - c^2/c_\beta^2}$, where $c_\alpha = \sqrt{(\lambda+2\mu)/\rho_2} = \sqrt{C_{22}/\rho_2}$ and $c_\beta = \sqrt{\mu/\rho_2} = \sqrt{C_{44}/\rho_2}$.
2. From Eq. (32), $\eta_3 = -i/q_1$ and $\eta_4 = -i q_2$.
3. The $2\times 2$ determinant from rows 3 and 4, columns 5 and 6 of $\Delta_{ij}$ (with $C_{34} = C_{24} = 0$) is:
   $$
   \widetilde{\Delta}_{35} = q_1\eta_3 - i = -2i, \quad \widetilde{\Delta}_{36} = q_2\eta_4 - i = -i\left(2 - \frac{c^2}{c_\beta^2}\right),
   $$
   $$
   \widetilde{\Delta}_{45} = C_{33}q_1 - C_{23}i\eta_3 = +\frac{\mu}{q_1}\left(2 - \frac{c^2}{c_\beta^2}\right), \quad \widetilde{\Delta}_{46} = C_{33}q_2 - C_{23}i\eta_4 = 2\mu q_2.
   $$
4. Setting $\widetilde{\Delta}_{35}\widetilde{\Delta}_{46} - \widetilde{\Delta}_{36}\widetilde{\Delta}_{45} = 0$ (verified in SymPy) gives:
   $$
   (-2i)(2\mu q_2) - \left[-i\left(2 - \frac{c^2}{c_\beta^2}\right)\right]\left[+\frac{\mu}{q_1}\left(2 - \frac{c^2}{c_\beta^2}\right)\right] = \frac{i\mu}{q_1}\left[\left(2 - \frac{c^2}{c_\beta^2}\right)^2 - 4 q_1 q_2\right] = 0,
   $$
   which yields the classical Rayleigh wave velocity equation:
   $$
   \left(2 - \frac{c^2}{c_\beta^2}\right)^2 = 4\sqrt{1 - \frac{c^2}{c_\beta^2}}\sqrt{1 - \frac{c^2}{c_\alpha^2}}.
   $$
   This equation is invariant under any consistent row or column sign convention (multiplying a row or column by $-1$ only negates the determinant, leaving $|\widetilde{\Delta}| = 0$ unchanged).
**Comparison with PDF p. 9:**
- The text below Eq. (53) misprints $\widetilde{\Delta}_{45}$ twice (omitting $\widetilde{\Delta}_{46}$) and drops $\eta_{3,4}$ in $C_{23}i\eta_{3,4}$ (`CORR_007`).
- Eq. (54) prints $c_\alpha^2$ on the LHS instead of $c_\beta^2$, and defines $c_\beta = \sqrt{C_{23}/\rho_2}$ instead of $\sqrt{C_{44}/\rho_2}$ (`CORR_008`).

---

## 5. Complete $6\times 6$ Dispersion Matrix Verification

Unknown vector: $[D_{11}, D_{12}, D_{21}, D_{22}, R_{21}, R_{22}]^T$.

- **Row 1 (Eq. 43 — Shear traction-free at $z=-H$):** $\Delta_{11..16}$ — All 6 elements **verified** against Eq. (3), Eq. (18), Eq. (37), and Eq. (43).
- **Row 2 (Eq. 44 — Normal traction-free at $z=-H$):** $\Delta_{21,22,25,26}$ **verified**; $\Delta_{23,24}$ have justified sign correction (`+ B'_{33} s_{1,2}` in App. A $\to$ `- B'_{33} s_{1,2}` matching Eq. 44, `CORR_004`).
- **Row 3 (Eq. 45 — Shear traction continuity at $z=0$):** $\Delta_{31..34}$ **verified**; $\Delta_{35,36}$ flagged `human_review_required` (`CORR_005` factor of `2`).
- **Row 4 (Eq. 46 — Normal traction continuity at $z=0$):** $\Delta_{41,42,45,46}$ **verified**; $\Delta_{43,44}$ have justified sign correction (`+ B'_{33} s_{1,2}` in App. A $\to$ `- B'_{33} s_{1,2}` matching Eq. 46, `CORR_006`).
- **Row 5 (Eq. 47 — $y$-displacement continuity at $z=0$):** $\Delta_{51..56}$ — All 6 elements **verified**.
- **Row 6 (Eq. 48 — $z$-displacement continuity at $z=0$):** $\Delta_{61..66}$ — All 6 elements **verified**.

---

## 6. Mathematical Readiness Assessment
- **Structurally valid:** All 56 equation records, 36 matrix elements, 93 symbols, 16 assumptions, and 56 dependency graph nodes pass schema and cross-reference validation.
- **Ready with dual representation (`correction_justified`):** `CORR_001`, `CORR_002`, `CORR_003`, `CORR_004`, `CORR_006`, `CORR_011`.
- **Blocked pending domain-expert approval (`human_review_required`):**
  1. `CORR_005`: Leading factor of `2` in Eq. (45) & $\Delta_{35}, \Delta_{36}$.
  2. `CORR_007` & `CORR_008`: Classical isotropic reduction text & Eq. (54) LHS/definitions.
  3. `CORR_009` & `CORR_010` (`F1–F5`, `J1–J5`): Whether Phase 4 should compute $s_{1,2}, q_{1,2}$ directly from the $2\times 2$ systems (9)/(11) and (24)/(26) rather than the printed Appendix A $F_1..F_5, J_1..J_5$ expressions.
  4. `CORR_012` (Phase 2.7 finding): Swapped $C'_{33}$ and $C'_{34}$ in the $\log b$ terms of Eqs. (26)–(28) relative to Eq. (22).
