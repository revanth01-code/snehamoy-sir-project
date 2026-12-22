"""Phase 2.8 Independent SymPy Consistency Audit.

Audits:
- Task A: Strain conventions (M1 & M2)
- Task B: Nonlocal inertia terms in Eqs. (21)-(22) and (24)-(27)
- Task C: CORR_012 in Eqs. (26)-(28)
- Task D: All 36 matrix elements from Eqs. (37)-(42)
- Task E: Full 6x6 determinant factorization in the H=0 classical isotropic limit
"""

from __future__ import annotations

import sympy as sp

I = sp.I


def task_a_strain_conventions() -> dict[str, object]:
    y, z, t, a, logb = sp.symbols("y z t a logb")
    B22p, B23p, B33p = sp.symbols("B22p B23p B33p")
    C22p, C23p, C24p, C33p, C34p, C44p = sp.symbols("C22p C23p C24p C33p C34p C44p")
    u2 = sp.Function("u2")(y, z, t)
    u3 = sp.Function("u3")(y, z, t)
    v2 = sp.Function("v2")(y, z, t)
    v3 = sp.Function("v3")(y, z, t)

    g1 = sp.exp(a * z)
    g2 = sp.exp(logb * z)

    def m1_spatial(diag: int) -> tuple[sp.Expr, sp.Expr]:
        e22, e33, e23 = diag * sp.diff(u2, y), diag * sp.diff(u3, z), sp.diff(u2, z) + sp.diff(u3, y)
        t22 = g1 * (B22p * e22 + B23p * e33)
        t33 = g1 * (B23p * e22 + B33p * e33)
        t23 = g1 * (B22p - B23p) * e23
        return sp.expand((sp.diff(t22, y) + sp.diff(t23, z)) / g1), sp.expand((sp.diff(t23, y) + sp.diff(t33, z)) / g1)

    p6 = 2 * B22p * sp.diff(u2, y, 2) + (B22p - B23p) * sp.diff(u2, z, 2) + (B22p + B23p) * sp.diff(u3, y, z) + (B22p - B23p) * a * (sp.diff(u2, z) + sp.diff(u3, y))
    p7 = (B22p - B23p) * sp.diff(u3, y, 2) + 2 * B33p * sp.diff(u3, z, 2) + (B22p + B23p) * sp.diff(u2, y, z) + 2 * a * (B23p * sp.diff(u2, y) + B33p * sp.diff(u3, z))

    m1_lit = m1_spatial(2)
    m1_std = m1_spatial(1)

    def m2_spatial(diag: int) -> tuple[sp.Expr, sp.Expr]:
        e22, e33, e23 = diag * sp.diff(v2, y), diag * sp.diff(v3, z), sp.diff(v2, z) + sp.diff(v3, y)
        s22 = g2 * (C22p * e22 + C23p * e33 + C24p * e23)
        s33 = g2 * (C23p * e22 + C33p * e33 + C34p * e23)
        s23 = g2 * (C24p * e22 + C34p * e33 + C44p * e23)
        return sp.expand((sp.diff(s22, y) + sp.diff(s23, z)) / g2), sp.expand((sp.diff(s23, y) + sp.diff(s33, z)) / g2)

    p21 = C22p * sp.diff(v2, y, 2) + 2 * C24p * sp.diff(v2, y, z) + C44p * sp.diff(v2, z, 2) + logb * (C24p * sp.diff(v2, y) + C44p * sp.diff(v2, z)) + C24p * sp.diff(v3, y, 2) + (C23p + C44p) * sp.diff(v3, y, z) + C34p * sp.diff(v3, z, 2) + logb * (C44p * sp.diff(v3, y) + C34p * sp.diff(v3, z))
    p22 = C24p * sp.diff(v2, y, 2) + (C23p + C44p) * sp.diff(v2, y, z) + C34p * sp.diff(v2, z, 2) + logb * (C23p * sp.diff(v2, y) + C34p * sp.diff(v2, z)) + C44p * sp.diff(v3, y, 2) + 2 * C34p * sp.diff(v3, y, z) + C33p * sp.diff(v3, z, 2) + logb * (C34p * sp.diff(v3, y) + C33p * sp.diff(v3, z))

    m2_lit = m2_spatial(2)
    m2_std = m2_spatial(1)

    return {
        "m1_lit_diff": (sp.simplify(m1_lit[0] - p6), sp.simplify(m1_lit[1] - p7)),
        "m1_std_diff": (sp.simplify(m1_std[0] - p6), sp.simplify(m1_std[1] - p7)),
        "m2_lit_diff": (sp.simplify(m2_lit[0] - p21), sp.simplify(m2_lit[1] - p22)),
        "m2_std_diff": (sp.simplify(m2_std[0] - p21), sp.simplify(m2_std[1] - p22)),
    }


def task_b_inertia_audit() -> dict[str, object]:
    y, z, t, k, c, q, logb, eps2, rho2p = sp.symbols("y z t k c q logb eps2 rho2p")
    v2 = sp.Function("v2")(y, z, t)

    # Exact product rule when (1 - eps2^2 nabla^2) acts on rho2' * exp(logb*z) * d^2 v2 / dt^2:
    g2 = sp.exp(logb * z)
    rhs_exact = (rho2p * g2 * sp.diff(v2, t, 2)) - eps2**2 * (
        sp.diff(rho2p * g2 * sp.diff(v2, t, 2), y, 2)
        + sp.diff(rho2p * g2 * sp.diff(v2, t, 2), z, 2)
    )
    exact_lhs_after_div = sp.expand(-rhs_exact / g2)

    # Commuted inertia (treating b^z as locally constant under nabla^2, as used in paper Eqs. 22, 24-27):
    commuted_inertia_lhs = -rho2p * sp.diff(v2, t, 2) + rho2p * eps2**2 * (
        sp.diff(v2, y, 2, t, 2) + sp.diff(v2, z, 2, t, 2)
    )
    printed_21_inertia = -rho2p * sp.diff(v2, t, 2) - rho2p * eps2**2 * (
        sp.diff(v2, y, 2, t, 2) + sp.diff(v2, z, 2, t, 2)
    )
    printed_22_inertia = commuted_inertia_lhs

    phase = sp.exp(k * q * z + I * k * (y - c * t))
    coeff_commuted = sp.simplify(commuted_inertia_lhs.subs(v2, phase).doit() / (k**2 * phase))
    coeff_printed_21 = sp.simplify(printed_21_inertia.subs(v2, phase).doit() / (k**2 * phase))
    coeff_printed_22 = sp.simplify(printed_22_inertia.subs(v2, phase).doit() / (k**2 * phase))

    return {
        "exact_vs_commuted_diff": sp.simplify(exact_lhs_after_div - commuted_inertia_lhs),
        "pde_21_inertia_diff": sp.simplify(printed_21_inertia - commuted_inertia_lhs),
        "pde_22_inertia_diff": sp.simplify(printed_22_inertia - commuted_inertia_lhs),
        "harmonic_derived": coeff_commuted,
        "harmonic_from_printed_21": coeff_printed_21,
        "harmonic_from_printed_22": coeff_printed_22,
    }


def task_c_corr_012() -> dict[str, object]:
    q, k, c, logb, eps2, rho2p = sp.symbols("q k c logb eps2 rho2p")
    C22p, C23p, C24p, C33p, C34p, C44p = sp.symbols("C22p C23p C24p C33p C34p C44p")
    y, z, t = sp.symbols("y z t")
    L1, L2, R1, R2 = sp.symbols("L1 L2 R1 R2")
    v2 = sp.Function("v2")(y, z, t)
    v3 = sp.Function("v3")(y, z, t)
    g2 = sp.exp(logb * z)
    e22, e33, e23 = sp.diff(v2, y), sp.diff(v3, z), sp.diff(v2, z) + sp.diff(v3, y)
    s22 = g2 * (C22p * e22 + C23p * e33 + C24p * e23)
    s33 = g2 * (C23p * e22 + C33p * e33 + C34p * e23)
    s23 = g2 * (C24p * e22 + C34p * e33 + C44p * e23)
    pde_z = sp.expand((sp.diff(s23, y) + sp.diff(s33, z)) / g2) - rho2p * (
        sp.diff(v3, t, 2) - eps2**2 * (sp.diff(v3, y, 2, t, 2) + sp.diff(v3, z, 2, t, 2))
    )
    phase_p = sp.exp(k * q * z + I * k * (y - c * t))
    phase_m = sp.exp(-k * q * z + I * k * (y - c * t))
    res_p = sp.expand(pde_z.subs({v2: L1 * phase_p, v3: R1 * phase_p}).doit() / (k**2 * phase_p))
    res_m = sp.expand(pde_z.subs({v2: L2 * phase_m, v3: R2 * phase_m}).doit() / (k**2 * phase_m))

    p26_R1 = -C44p + 2 * C34p * I * q + C33p * q**2 + (logb / k) * (C33p * I + C34p * q) + rho2p * c**2 * (1 + eps2**2 * k**2 * (1 - q**2))
    p27_R2 = -C44p - 2 * C34p * I * q + C33p * q**2 + (logb / k) * (C33p * I - C34p * q) + rho2p * c**2 * (1 + eps2**2 * k**2 * (1 - q**2))
    return {
        "eq26_R1_diff": sp.simplify(sp.expand(res_p.coeff(R1)) - p26_R1),
        "eq27_R2_diff": sp.simplify(sp.expand(res_m.coeff(R2)) - p27_R2),
    }


def task_d_full_matrix_residuals() -> dict[str, object]:
    y, z, t, k, c, H = sp.symbols("y z t k c H")
    B22p, B23p, B33p = sp.symbols("B22p B23p B33p")
    C22p, C23p, C24p, C33p, C34p, C44p = sp.symbols("C22p C23p C24p C33p C34p C44p")
    s1, s2, q1, q2 = sp.symbols("s1 s2 q1 q2", positive=True)
    g1, g2, g3, g4, e3, e4 = sp.symbols("g1 g2 g3 g4 e3 e4")
    D11, D12, D21, D22, R21, R22 = sp.symbols("D11 D12 D21 D22 R21 R22")
    unknowns = [D11, D12, D21, D22, R21, R22]
    phase = sp.exp(I * k * (y - c * t))
    u2 = (g1 * D11 * sp.exp(k * s1 * z) + g2 * D12 * sp.exp(k * s2 * z) + g3 * D21 * sp.exp(-k * s1 * z) + g4 * D22 * sp.exp(-k * s2 * z)) * phase
    u3 = (D11 * sp.exp(k * s1 * z) + D12 * sp.exp(k * s2 * z) + D21 * sp.exp(-k * s1 * z) + D22 * sp.exp(-k * s2 * z)) * phase
    v2 = (e3 * R21 * sp.exp(-k * q1 * z) + e4 * R22 * sp.exp(-k * q2 * z)) * phase
    v3 = (R21 * sp.exp(-k * q1 * z) + R22 * sp.exp(-k * q2 * z)) * phase
    tau23 = (B22p - B23p) * (sp.diff(u2, z) + sp.diff(u3, y))
    tau33 = B23p * sp.diff(u2, y) + B33p * sp.diff(u3, z)
    sig23 = C24p * sp.diff(v2, y) + C34p * sp.diff(v3, z) + C44p * (sp.diff(v2, z) + sp.diff(v3, y))
    sig33 = C23p * sp.diff(v2, y) + C33p * sp.diff(v3, z) + C34p * (sp.diff(v2, z) + sp.diff(v3, y))
    rows = [
        sp.expand((tau23.subs(z, -H)) / ((B22p - B23p) * k * phase)),
        sp.expand((tau33.subs(z, -H)) / (k * phase)),
        sp.expand(((tau23 - sig23).subs(z, 0)) / (k * phase)),
        sp.expand(((tau33 - sig33).subs(z, 0)) / (k * phase)),
        sp.expand(((u2 - v2).subs(z, 0)) / phase),
        sp.expand(((u3 - v3).subs(z, 0)) / phase),
    ]
    M6 = sp.Matrix([[sp.simplify(r.coeff(u)) for u in unknowns] for r in rows])
    return {
        "row1_matches_appA": M6[0, 0] == (s1 * g1 + I) * sp.exp(-k * s1 * H) and M6[0, 4] == 0,
        "row2_d23_sign": sp.simplify(M6[1, 2] - (B23p * g3 * I - B33p * s1) * sp.exp(k * s1 * H)) == 0,
        "row3_m2_factor1": sp.simplify(M6[2, 4] - (C34p * q1 - (C24p * I - C44p * q1) * e3 - C44p * I)) == 0,
        "row4_d45_matches_appA": sp.simplify(M6[3, 4] - (C33p * q1 - (C23p * I - C34p * q1) * e3 - C34p * I)) == 0,
        "row5_matches_appA": M6[4, 0] == g1 and M6[4, 4] == -e3,
        "row6_matches_appA": M6[5, 0] == 1 and M6[5, 4] == -1,
    }


def task_e_full_6x6_classical_limit() -> dict[str, object]:
    y, z, t, k, c, H = sp.symbols("y z t k c H")
    B22p, B23p, B33p = sp.symbols("B22p B23p B33p")
    C22p, C23p, C24p, C33p, C34p, C44p = sp.symbols("C22p C23p C24p C33p C34p C44p")
    s1, s2, q1, q2 = sp.symbols("s1 s2 q1 q2", positive=True)
    g1, g2, g3, g4, e3, e4 = sp.symbols("g1 g2 g3 g4 e3 e4")
    D11, D12, D21, D22, R21, R22 = sp.symbols("D11 D12 D21 D22 R21 R22")
    unknowns = [D11, D12, D21, D22, R21, R22]

    phase = sp.exp(I * k * (y - c * t))
    u2 = (g1 * D11 * sp.exp(k * s1 * z) + g2 * D12 * sp.exp(k * s2 * z) + g3 * D21 * sp.exp(-k * s1 * z) + g4 * D22 * sp.exp(-k * s2 * z)) * phase
    u3 = (D11 * sp.exp(k * s1 * z) + D12 * sp.exp(k * s2 * z) + D21 * sp.exp(-k * s1 * z) + D22 * sp.exp(-k * s2 * z)) * phase
    v2 = (e3 * R21 * sp.exp(-k * q1 * z) + e4 * R22 * sp.exp(-k * q2 * z)) * phase
    v3 = (R21 * sp.exp(-k * q1 * z) + R22 * sp.exp(-k * q2 * z)) * phase

    tau23 = (B22p - B23p) * (sp.diff(u2, z) + sp.diff(u3, y))
    tau33 = B23p * sp.diff(u2, y) + B33p * sp.diff(u3, z)
    sig23 = C24p * sp.diff(v2, y) + C34p * sp.diff(v3, z) + C44p * (sp.diff(v2, z) + sp.diff(v3, y))
    sig33 = C23p * sp.diff(v2, y) + C33p * sp.diff(v3, z) + C34p * (sp.diff(v2, z) + sp.diff(v3, y))

    rows = [
        sp.expand((tau23.subs(z, -H)) / ((B22p - B23p) * k * phase)),
        sp.expand((tau33.subs(z, -H)) / (k * phase)),
        sp.expand(((tau23 - sig23).subs(z, 0)) / (k * phase)),
        sp.expand(((tau33 - sig33).subs(z, 0)) / (k * phase)),
        sp.expand(((u2 - v2).subs(z, 0)) / phase),
        sp.expand(((u3 - v3).subs(z, 0)) / phase),
    ]
    M6 = sp.Matrix([[sp.simplify(r.coeff(u)) for u in unknowns] for r in rows])

    # Apply classical isotropic half-space substitutions to the FULL 6x6 matrix M6
    mu = sp.Symbol("mu", positive=True)
    e3_iso = -I / q1
    e4_iso = -I * q2
    C33_iso = mu * (1 - q2**2) / (1 - q1**2)
    C23_iso = C33_iso - 2 * mu

    # Keep C33_iso, C23_iso as symbols during 6x6 determinant factorization for speed, then substitute
    C33_sym, C23_sym = sp.symbols("C33_sym C23_sym")
    M6_iso_sym = M6.subs({
        H: 0,
        C24p: 0,
        C34p: 0,
        C33p: C33_sym,
        C23p: C23_sym,
        C44p: mu,
        e3: e3_iso,
        e4: e4_iso,
    })

    M6_elim = M6_iso_sym.copy()
    M6_elim.row_op(2, lambda v, j: v - (B22p - B23p) * M6_iso_sym[0, j])
    M6_elim.row_op(3, lambda v, j: v - M6_iso_sym[1, j])
    # Permuting rows [0, 1, 2, 3, 4, 5] -> [0, 1, 4, 5, 2, 3] requires 4 adjacent swaps -> sign = (-1)^4 = +1
    row_perm = [0, 1, 4, 5, 2, 3]
    inversions = sum(1 for i in range(len(row_perm)) for j in range(i + 1, len(row_perm)) if row_perm[i] > row_perm[j])
    perm_sign = (-1) ** inversions
    M6_block = M6_elim[row_perm, :]
    # Verify M6_block is symbolically block upper-triangular: bottom-left 2x4 block is identically zero
    zero_block = M6_block[4:6, 0:4].applyfunc(sp.simplify)
    m1_4x4 = M6_block[0:4, 0:4]
    m2_2x2 = M6_block[4:6, 4:6]
    det_m1_4x4 = sp.expand(m1_4x4.det())
    det_m1_4x4_a0 = sp.factor(det_m1_4x4.subs({g3: -g1, g4: -g2}))
    det_m2_2x2 = sp.expand(m2_2x2.det())

    # Numerical spot-check confirming det(M6_iso_sym) == perm_sign * det(M1_4x4) * det(M2_2x2)
    num_subs = {B22p: 5, B23p: 2, B33p: 4, s1: sp.Rational(1, 2), s2: sp.Rational(1, 3), g1: 2, g2: 3, g3: 5, g4: 7, q1: sp.Rational(3, 5), q2: sp.Rational(4, 5), mu: 3}
    num_full_det = sp.simplify(M6_iso_sym.subs(num_subs).det())
    num_prod_det = sp.simplify((perm_sign * det_m1_4x4 * det_m2_2x2).subs(num_subs))

    det_m2_sub = sp.simplify(det_m2_2x2.subs({C33_sym: C33_iso, C23_sym: C23_iso}))
    return {
        "perm_sign": perm_sign,
        "zero_block_is_zero": zero_block == sp.zeros(2, 4),
        "numeric_full_det_equals_product": sp.simplify(num_full_det - num_prod_det) == 0,
        "det_m1_4x4_not_identically_zero": det_m1_4x4 != 0,
        "det_m1_4x4_a0_factored": det_m1_4x4_a0,
        "det_m1_4x4_vanishes_on_repeated_roots": sp.simplify(det_m1_4x4_a0.subs({s2: s1, g2: g1})) == 0,
        "det_m2_2x2": sp.factor(det_m2_sub),
        "rayleigh_diff": sp.simplify(det_m2_sub * q1 / (I * mu**2) - ((1 + q2**2) ** 2 - 4 * q1 * q2)),
    }


if __name__ == "__main__":
    a = task_a_strain_conventions()
    b = task_b_inertia_audit()
    e = task_e_full_6x6_classical_limit()
    print("=== TASK A ===")
    for k_name, v in a.items():
        print(f"{k_name}: {v}")
    print("=== TASK B ===")
    for k_name, v in b.items():
        print(f"{k_name}: {v}")
    print("=== TASK E ===")
    for k_name, v in e.items():
        print(f"{k_name}: {v}")
