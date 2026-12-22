# Phase 2.6 — Classical Isotropic Half-Space Limit Verification

**Source Equations:** Eq. (53) & Eq. (54) [p. 9]  
**Related Corrections:** `CORR_007`, `CORR_008`

## 1. Limiting Substitutions
Setting $H=0$, $C_{24}=C_{34}=0$, $a=0=\log b$, $\epsilon_1=0=\epsilon_2$, and isotropic moduli $C_{22}=C_{33}=\lambda+2\mu$, $C_{23}=\lambda$, $C_{44}=\mu$:
- $c_\alpha = \sqrt{\frac{\lambda+2\mu}{\rho_2}} = \sqrt{\frac{C_{22}}{\rho_2}}$, $\quad c_\beta = \sqrt{\frac{\mu}{\rho_2}} = \sqrt{\frac{C_{44}}{\rho_2}}$.
- $q_1 = \sqrt{1 - c^2/c_\alpha^2}$, $\quad q_2 = \sqrt{1 - c^2/c_\beta^2}$.
- From Eq. (32): $\eta_3 = -\frac{i}{q_1}$, $\quad \eta_4 = -i q_2$.

## 2. Reduced $2\times 2$ Matrix Entries & Determinant (SymPy Verified)
- $\widetilde{\Delta}_{35} = q_1 \eta_3 - i = -2i$
- $\widetilde{\Delta}_{36} = q_2 \eta_4 - i = -i(1 + q_2^2) = -i\left(2 - \frac{c^2}{c_\beta^2}\right)$
- $\widetilde{\Delta}_{45} = C_{33} q_1 - C_{23} i \eta_3 = +\frac{\mu}{q_1}(1 + q_2^2) = +\frac{\mu}{q_1}\left(2 - \frac{c^2}{c_\beta^2}\right)$
- $\widetilde{\Delta}_{46} = C_{33} q_2 - C_{23} i \eta_4 = 2\mu q_2$

Determinant expansion (`rayleigh_diff = 0` in `symbolic_output.txt`):
$$
\widetilde{\Delta}_{35}\widetilde{\Delta}_{46} - \widetilde{\Delta}_{36}\widetilde{\Delta}_{45}
= \frac{i\mu}{q_1}\left[\left(2 - \frac{c^2}{c_\beta^2}\right)^2 - 4 q_1 q_2\right] = 0
\implies \left(2 - \frac{c^2}{c_\beta^2}\right)^2 = 4\sqrt{1 - \frac{c^2}{c_\beta^2}}\sqrt{1 - \frac{c^2}{c_\alpha^2}}.
$$

## 3. Comparison with Printed Paper
- **Eq. (53) prose (`CORR_007`):** Misprints $\widetilde{\Delta}_{45}$ twice (omitting $\widetilde{\Delta}_{46}$) and omits $\eta_{3,4}$ in $C_{23} i \eta_{3,4}$.
- **Eq. (54) (`CORR_008`):** Prints $c_\alpha^2$ on the LHS instead of $c_\beta^2$, and defines $c_\beta = \sqrt{C_{23}/\rho_2}$ instead of $\sqrt{C_{44}/\rho_2}$.
- Both remain `needs_review` (`human_review_required`) until domain-expert sign-off. *(Verified directly from the full reconstructed $6\times 6$ matrix in `phase_2_7_independent_audit.md` with `rayleigh_diff_from_6x6 = 0`.)*
