# Equation Inventory — Pradhan et al. (2023)

Source: *Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure*, Eur. Phys. J. Plus (2023) 138:410.

Every numbered equation (1)–(54) and unnumbered Appendix A–D definition is inventoried below with original equation numbering preserved.

| Eq. # | Page | Category | Description | Verification | Notes / Uncertainties |
|---|---|---|---|---|---|
| (1) | 3 | kinematics | Rayleigh-type wave displacement assumptions ($u=0, v(y,z,t), w(y,z,t), \partial/\partial x \equiv 0$) | verified | Clear in PDF |
| (2) | 3 | governing | Stress equations of motion without body force in $M_1$ | verified | Uses $u_1, u_2, u_3$ and $\tau_{ij}$ |
| (3) | 4 | constitutive | Nonlocal stress-strain relations in transversely isotropic $M_1$ | verified | Clear in PDF |
| (4) | 4 | kinematics | Engineering strain-displacement relation $e_{ij} = \partial u_i/\partial x_j + \partial u_j/\partial x_i$ | verified | No $1/2$ factor; matches (3) and (19) |
| (5) | 4 | functional_grading | Exponential grading in $M_1$: $B_{ij} = B'_{ij} e^{az}$, $\rho_1 = \rho'_1 e^{az}$ | verified | $a$ has dimension $1/\text{length}$ |
| (6) | 4 | governing | $y$-direction equation of motion in $M_1$ in terms of $u_2, u_3$ | verified | Clear in PDF |
| (7) | 4 | governing | $z$-direction equation of motion in $M_1$ in terms of $u_2, u_3$ | verified | Clear in PDF |
| (8) | 4 | displacement_solution | Harmonic trial solution for $u_2, u_3$ in $M_1$ with $e^{\pm ksz} e^{ik(y-ct)}$ | verified | Clear in PDF |
| (9) | 4 | algebraic_system | $M_1$ $u_2$-equation coefficient of $e^{ksz}$ | verified | Clear in PDF |
| (10) | 4 | algebraic_system | $M_1$ $u_2$-equation coefficient of $e^{-ksz}$ | verified | Clear in PDF |
| (11) | 5 | algebraic_system | $M_1$ $u_3$-equation coefficient of $e^{ksz}$ | verified | Clear in PDF |
| (12) | 5 | algebraic_system | $M_1$ $u_3$-equation coefficient of $e^{-ksz}$ | verified | Clear in PDF |
| (13) | 5 | characteristic | Amplitude ratio $A_1 / D_1$ in $M_1$ | needs_review | Denominator of second fraction has $(B'_{22}-B'_{23})is$ whereas Eq. (11) has $(B'_{22}+B'_{23})is$ |
| (14) | 5 | characteristic | Quartic characteristic equation $\sum F_m s^{5-m} = 0$ in $M_1$ | verified | Coefficients $F_1..F_5$ in Appendix A |
| (15) | 5 | displacement_solution | $M_1$ general solution with two positive real roots $s_1, s_2$ | verified | Clear in PDF |
| (16) | 5 | displacement_solution | $M_1$ amplitude coupling $A_{ij} = \gamma_k D_{ij}$ | verified | Clear in PDF |
| (17) | 5 | characteristic | Explicit expressions for $\gamma_{1,2}$ and $\gamma_{3,4}$ | verified | Clear in PDF |
| (18) | 5 | displacement_solution | $M_1$ displacement components in terms of $D_{11}, D_{12}, D_{21}, D_{22}$ | needs_review | PDF prints $\gamma_2 D_{21} e^{ks_2 z} + \gamma_3 D_{12} e^{-ks_1 z}$ (swapped $D_{21}/D_{12}$ indices relative to Eq. (15)-(16) and (43)-(48)) |
| (19) | 5 | constitutive | Nonlocal stress-strain relations in monoclinic $M_2$ | verified | Clear in PDF |
| (20) | 6 | functional_grading | Grading in $M_2$: $C_{ij} = C'_{ij} b^z$, $\rho_2 = \rho'_2 b^z$ | verified | Clear in PDF |
| (21) | 6 | governing | $y$-direction equation of motion in $M_2$ in terms of $v_2, v_3$ | verified | Clear in PDF |
| (22) | 6 | governing | $z$-direction equation of motion in $M_2$ in terms of $v_2, v_3$ | verified | Clear in PDF |
| (23) | 6 | displacement_solution | Harmonic trial solution for $v_2, v_3$ in $M_2$ with $e^{\pm kqz} e^{ik(y-ct)}$ | verified | Clear in PDF |
| (24) | 6 | algebraic_system | $M_2$ $v_2$-equation coefficient of $e^{kqz}$ | verified | Clear in PDF |
| (25) | 6 | algebraic_system | $M_2$ $v_2$-equation coefficient of $e^{-kqz}$ | verified | Clear in PDF |
| (26) | 6 | algebraic_system | $M_2$ $v_3$-equation coefficient of $e^{kqz}$ | verified | Clear in PDF |
| (27) | 6 | algebraic_system | $M_2$ $v_3$-equation coefficient of $e^{-kqz}$ | verified | Clear in PDF |
| (28) | 7 | characteristic | Amplitude ratio $L_1 / R_1$ in $M_2$ | verified | Clear in PDF |
| (29) | 7 | characteristic | Quartic characteristic equation $\sum J_m q^{5-m} = 0$ in $M_2$ | verified | Coefficients $J_1..J_5$ in Appendix A |
| (30) | 7 | displacement_solution | $M_2$ general solution with two positive real roots $q_1, q_2$ | verified | Clear in PDF |
| (31) | 7 | displacement_solution | $M_2$ amplitude coupling $L_{ij} = \eta_k R_{ij}$ | verified | Clear in PDF |
| (32) | 7 | characteristic | Explicit expressions for $\eta_{1,2}$ and $\eta_{3,4}$ | verified | Clear in PDF |
| (33) | 7 | displacement_solution | $M_2$ displacement components in terms of $R_{ij}$ | verified | Clear in PDF |
| (34) | 7 | boundary | Decay condition $\lim_{z\to\infty} v_2 = 0$ | verified | Clear in PDF |
| (35) | 7 | boundary | Decay condition $\lim_{z\to\infty} v_3 = 0$ | verified | Clear in PDF |
| (36) | 7 | displacement_solution | Decaying $M_2$ displacement components in terms of $R_{21}, R_{22}$ | verified | Clear in PDF |
| (37) | 7 | boundary | Traction-free shear stress at $z = -H$: $(1-\epsilon_1^2 \nabla^2)\tau_{23} = 0$ | verified | Clear in PDF |
| (38) | 7 | boundary | Traction-free normal stress at $z = -H$: $(1-\epsilon_2^2 \nabla^2)\tau_{33} = 0$ | needs_review | PDF prints $\epsilon_2^2$ instead of $\epsilon_1^2$ for $M_1$ upper surface |
| (39) | 8 | interface | Continuity of $y$-displacement at $z = 0$: $u_2 = v_2$ | verified | Clear in PDF |
| (40) | 8 | interface | Continuity of $z$-displacement at $z = 0$: $u_3 = v_3$ | verified | Clear in PDF |
| (41) | 8 | interface | Continuity of nonlocal shear traction at $z = 0$ | verified | Clear in PDF |
| (42) | 8 | interface | Continuity of nonlocal normal traction at $z = 0$ | verified | Clear in PDF |
| (43) | 8 | algebraic_system | Expanded boundary condition from (37) | verified | Clear in PDF |
| (44) | 8 | algebraic_system | Expanded boundary condition from (38) | verified | Clear in PDF |
| (45) | 8 | algebraic_system | Expanded interface condition from (41) | needs_review | Check factor of 2 and $C'_{34}q_1$ vs $C'_{34}i$ in $M_2$ terms against (19) |
| (46) | 8 | algebraic_system | Expanded interface condition from (42) | needs_review | Check factor of 2 and $C'_{33}q_1$ vs $C'_{34}q_1$ in $M_2$ terms against Appendix A $\Delta_{45}, \Delta_{46}$ |
| (47) | 8 | algebraic_system | Expanded interface condition from (39) | verified | Clear in PDF |
| (48) | 8 | algebraic_system | Expanded interface condition from (40) | verified | Clear in PDF |
| (49) | 8 | dispersion | General $6\times 6$ dispersion determinant $|\Delta_{ij}|_{6\times 6} = 0$ | verified | Entries in Appendix A |
| (50) | 8 | special_case | Subcase I (local: $\epsilon_1 = \epsilon_2 = 0$): $|\Delta'_{ij}|_{6\times 6} = 0$ | verified | Entries in Appendix B |
| (51) | 8 | special_case | Subcase II (gradient-free nonlocal: $a = 0, \log b = 0$): $|\Delta''_{ij}|_{6\times 6} = 0$ | verified | Entries in Appendix C |
| (52) | 9 | special_case | Subcase III (local gradient-free): $|\Delta'''_{ij}|_{6\times 6} = 0$ | verified | Entries in Appendix D |
| (53) | 9 | validation | Classical isotropic half-space $2\times 2$ determinant reduction | needs_review | PDF prints $\widetilde{\Delta}_{45} = C_{33}q_1 - C_{23}i$ twice instead of $\widetilde{\Delta}_{46}$ |
| (54) | 9 | validation | Classical Rayleigh wave velocity equation | needs_review | PDF prints $(2 - c^2/c_\alpha^2)^2$ on LHS; classical Rayleigh equation has $c_\beta^2$ |
| App. A | 15-16 | auxiliary / dispersion | Definitions of $F_1..F_5$, $J_1..J_5$, and $\Delta_{ij}$ ($i,j=1..6$) | needs_review | $J_3$ has `C22` typo; $J_5$ has `+ q^4(...)` artifact; $\Delta_{ij}$ entries are clear |
| App. B | 16-17 | special_case | Definitions of $\gamma'_{1..4}, \eta'_{3..4}, \Delta'_{ij}$ for Subcase I | verified | Clear in PDF |
| App. C | 17 | special_case | Definitions of $\gamma''_{1..4}, \eta''_{3..4}, \Delta''_{ij}$ for Subcase II | needs_review | PDF prints $\Delta''_{51} = \gamma_1$ (missing double prime) |
| App. D | 17-18 | special_case | Definitions of $\gamma'''_{1..4}, \eta'''_{3..4}, \Delta'''_{ij}$ for Subcase III | verified | Clear in PDF |
