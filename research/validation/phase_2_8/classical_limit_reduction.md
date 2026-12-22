# Phase 2.8 Task E — Full $6\times 6$ Classical-Limit Reduction

**Source Equations:** Eq. (49) [p. 8], Eqs. (53)–(54) [p. 9].  
**SymPy Verification:** `task_e_full_6x6_classical_limit()` in [audit_phase_2_8.py](file:///b:/Snehamoy%20sir%20project/research/validation/phase_2_8/audit_phase_2_8.py).

## 1. Exact Algebraic Elimination on the Full $6\times 6$ Matrix

Starting from the complete reconstructed $6\times 6$ matrix $M_6$ and applying $H = 0$, $C'_{24} = C'_{34} = 0$, $a = 0 = \log b$, $\epsilon_1 = \epsilon_2 = 0$, and isotropic moduli $C'_{22} = C'_{33} = \lambda + 2\mu$, $C'_{23} = \lambda$, $C'_{44} = \mu$:

1. At $H = 0$, the exponential factors $e^{\pm k s_{1,2} H} \to 1$ in Rows 1 and 2, so Row 1 becomes identical to the $M_1$ part (columns 1–4) of Row 3 up to the scalar $(B'_{22}-B'_{23})$, and Row 2 becomes identical to the $M_1$ part (columns 1–4) of Row 4.
2. Performing exact elementary row operations (which preserve $\det M_6$ identically):
   - $\text{Row } 3 \leftarrow \text{Row } 3 - (B'_{22} - B'_{23})\,\text{Row } 1$
   - $\text{Row } 4 \leftarrow \text{Row } 4 - \text{Row } 2$
   zeros out the entire $2\times 4$ $M_1$ block in Rows 3–4 (`zero_block_is_zero = True`). Permuting rows $[0,1,2,3,4,5] \to [0,1,4,5,2,3]$ (4 adjacent swaps, `perm_sign = +1`) places the matrix in block upper-triangular form.
3. Consequently, by Laplace block-triangular expansion, the full $6\times 6$ determinant factors **symbolically and identically** into:
   $$\det(M_{6,\text{iso}}) = (+1)\cdot \det(M_{1,\,4\times 4}) \cdot \det(M_{2,\,2\times 2}),$$
   where $M_{2,\,2\times 2}$ is the $2\times 2$ lower-substrate traction block:
   $$M_{2,\,2\times 2} = \begin{pmatrix} -\mu(q_1\eta_3 - i) & -\mu(q_2\eta_4 - i) \\ -(C'_{33}q_1 - C'_{23}i\eta_3) & -(C'_{33}q_2 - C'_{23}i\eta_4) \end{pmatrix}.$$
4. **Conditional Non-Degeneracy of $\det(M_{1,\,4\times 4})$:**
   In the $a = 0$ limit ($\gamma_3 = -\gamma_1$, $\gamma_4 = -\gamma_2$ from Eq. 17), $\det(M_{1,\,4\times 4})$ factors symbolically as:
   $$\det(M_{1,\,4\times 4})\big|_{a=0} = 4 B'_{33}(\gamma_1 s_1 - \gamma_2 s_2)(\gamma_2 s_1 - \gamma_1 s_2).$$
   Thus $\det(M_{1,\,4\times 4})$ is not identically zero, **but it can vanish** if $B'_{33} = 0$, $\gamma_1 s_1 = \gamma_2 s_2$, or $\gamma_2 s_1 = \gamma_1 s_2$ (e.g., repeated roots $s_1 = s_2, \gamma_1 = \gamma_2$). Therefore, $\det(M_{6,\text{iso}}) = 0 \iff \det(M_{2,\,2\times 2}) = 0$ is a **conditional equivalence**, valid provided the non-degeneracy condition $\det(M_{1,\,4\times 4}) \neq 0$ holds.
5. Under $\det(M_{1,\,4\times 4}) \neq 0$, evaluating $\det(M_{2,\,2\times 2}) = 0$ with $\eta_3 = -i/q_1$, $\eta_4 = -i q_2$, $q_1^2 = 1 - c^2/c_\alpha^2$, $q_2^2 = 1 - c^2/c_\beta^2$, $c_\alpha = \sqrt{(\lambda+2\mu)/\rho_2} = \sqrt{C'_{22}/\rho_2}$, and $c_\beta = \sqrt{\mu/\rho_2} = \sqrt{C'_{44}/\rho_2}$ yields:
   $$\det(M_{2,\,2\times 2}) = \frac{i\mu^2}{q_1}\left[\left(2 - \frac{c^2}{c_\beta^2}\right)^2 - 4 q_1 q_2\right] = 0 \quad (\text{`rayleigh_diff = 0`}).$$

## 2. Comparison with Printed Eqs. (53)–(54)
- **Eq. (53) (`CORR_007`):** Prose misprints $\widetilde{\Delta}_{45}$ twice (omitting $\widetilde{\Delta}_{46}$) and drops $\eta_{3,4}$ in $C_{23}i\eta_{3,4}$.
- **Eq. (54) (`CORR_008`):** Prints $(2 - c^2/c_\alpha^2)^2$ on the LHS instead of $c_\beta^2$, and defines $c_\beta = \sqrt{C_{23}/\rho_2}$ instead of $\sqrt{C_{44}/\rho_2}$.
- Both remain `human_review_required` until domain-expert sign-off.
