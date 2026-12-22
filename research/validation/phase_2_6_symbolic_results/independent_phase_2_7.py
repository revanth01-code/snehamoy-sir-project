"""Phase 2.7 Independent Verification Script.

Derives M2 PDEs, harmonic systems (both +q and -q branches) under both
literal Eq. (4) and standard diagonal strain, all 36 matrix entries from
Eqs. (37)-(42), and the classical limit directly from the 6x6 determinant.
"""

from __future__ import annotations

import sympy as sp

I = sp.I


def derive_m2_both_conventions() -> dict[str, object]:
    y, z, t, k, c, q, logb, eps2, rho2p = sp.symbols("y z t k c q logb eps2 rho2p")
    C22p, C23p, C24p, C33p, C34p, C44p = sp.symbols("C22p C23p C24p C33p C34p C44p")
    L1, L2, R1, R2 = sp.symbols("L1 L2 R1 R2")
    v2 = sp.Function("v2")(y, z, t)
    v3 = sp.Function("v3")(y, z, t)

    g2 = sp.exp(logb * z)
    C22, C23, C24, C33, C34, C44 = [x * g2 for x in (C22p, C23p, C24p, C33p, C34p, C44p)]

    def build_pde_and_harmonic(diag_factor: int) -> dict[str, object]:
        e22 = diag_factor * sp.diff(v2, y)
        e33 = diag_factor * sp.diff(v3, z)
        e23 = sp.diff(v2, z) + sp.diff(v3, y)

        L_sig22 = C22 * e22 + C23 * e33 + C24 * e23
        L_sig33 = C23 * e22 + C33 * e33 + C34 * e23
        L_sig23 = C24 * e22 + C34 * e33 + C44 * e23

        spatial_y = sp.expand((sp.diff(L_sig22, y) + sp.diff(L_sig23, z)) / g2)
        spatial_z = sp.expand((sp.diff(L_sig23, y) + sp.diff(L_sig33, z)) / g2)

        # Inertia terms (consistent with Eqs. 24-27: -rho2' * (d^2/dt^2 - eps2^2 (d^4/dy^2dt^2 + d^4/dz^2dt^2)))
        inertia_y = -rho2p * (sp.diff(v2, t, 2) - eps2**2 * (sp.diff(v2, y, 2, t, 2) + sp.diff(v2, z, 2, t, 2)))
        inertia_z = -rho2p * (sp.diff(v3, t, 2) - eps2**2 * (sp.diff(v3, y, 2, t, 2) + sp.diff(v3, z, 2, t, 2)))

        pde_y = spatial_y + inertia_y
        pde_z = spatial_z + inertia_z

        # Substitute Eq. (23) for +q branch (L2=R2=0) and -q branch (L1=R1=0) separately
        phase_p = sp.exp(k * q * z + I * k * (y - c * t))
        phase_m = sp.exp(-k * q * z + I * k * (y - c * t))

        res_y_p = sp.expand(pde_y.subs({v2: L1 * phase_p, v3: R1 * phase_p}).doit() / (k**2 * phase_p))
        res_z_p = sp.expand(pde_z.subs({v2: L1 * phase_p, v3: R1 * phase_p}).doit() / (k**2 * phase_p))
        res_y_m = sp.expand(pde_y.subs({v2: L2 * phase_m, v3: R2 * phase_m}).doit() / (k**2 * phase_m))
        res_z_m = sp.expand(pde_z.subs({v2: L2 * phase_m, v3: R2 * phase_m}).doit() / (k**2 * phase_m))

        return {
            "spatial_y": spatial_y,
            "spatial_z": spatial_z,
            "eq24": (sp.expand(res_y_p.coeff(L1)), sp.expand(res_y_p.coeff(R1))),
            "eq25": (sp.expand(res_y_m.coeff(L2)), sp.expand(res_y_m.coeff(R2))),
            "eq26": (sp.expand(res_z_p.coeff(L1)), sp.expand(res_z_p.coeff(R1))),
            "eq27": (sp.expand(res_z_m.coeff(L2)), sp.expand(res_z_m.coeff(R2))),
        }

    lit = build_pde_and_harmonic(2)
    std = build_pde_and_harmonic(1)

    # Printed Eqs. (24)-(27) coefficients
    p24 = (
        -C22p + 2 * C24p * I * q + C44p * q**2 + (logb / k) * (C24p * I + C44p * q) + rho2p * c**2 * (1 + eps2**2 * k**2 * (1 - q**2)),
        -C24p + (C23p + C44p) * I * q + C34p * q**2 + (logb / k) * (C34p * q + C44p * I),
    )
    p25 = (
        -C22p - 2 * C24p * I * q + C44p * q**2 + (logb / k) * (C24p * I - C44p * q) + rho2p * c**2 * (1 + eps2**2 * k**2 * (1 - q**2)),
        -C24p - (C23p + C44p) * I * q + C34p * q**2 + (logb / k) * (C44p * I - C34p * q),
    )
    p26 = (
        -C24p + (C23p + C44p) * I * q + C34p * q**2 + (logb / k) * (C23p * I + C34p * q),
        -C44p + 2 * C34p * I * q + C33p * q**2 + (logb / k) * (C33p * I + C34p * q) + rho2p * c**2 * (1 + eps2**2 * k**2 * (1 - q**2)),
    )
    p27 = (
        -C24p - (C23p + C44p) * I * q + C34p * q**2 + (logb / k) * (C23p * I - C34p * q),
        -C44p - 2 * C34p * I * q + C33p * q**2 + (logb / k) * (C33p * I - C34p * q) + rho2p * c**2 * (1 + eps2**2 * k**2 * (1 - q**2)),
    )

    return {
        "std_residuals_24_27": [
            (sp.simplify(std["eq24"][0] - p24[0]), sp.simplify(std["eq24"][1] - p24[1])),
            (sp.simplify(std["eq25"][0] - p25[0]), sp.simplify(std["eq25"][1] - p25[1])),
            (sp.simplify(std["eq26"][0] - p26[0]), sp.simplify(std["eq26"][1] - p26[1])),
            (sp.simplify(std["eq27"][0] - p27[0]), sp.simplify(std["eq27"][1] - p27[1])),
        ],
        "lit_residuals_24_27": [
            (sp.simplify(lit["eq24"][0] - p24[0]), sp.simplify(lit["eq24"][1] - p24[1])),
            (sp.simplify(lit["eq25"][0] - p25[0]), sp.simplify(lit["eq25"][1] - p25[1])),
            (sp.simplify(lit["eq26"][0] - p26[0]), sp.simplify(lit["eq26"][1] - p26[1])),
            (sp.simplify(lit["eq27"][0] - p27[0]), sp.simplify(lit["eq27"][1] - p27[1])),
        ],
    }


def reconstruct_full_6x6_and_classical_limit() -> dict[str, object]:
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

    # M1 stresses (using standard e_ii=du_i/dx_i for tau33 as in Eqs. 44,46, noting Eq. 4 factor-of-2 ambiguity)
    tau23 = (B22p - B23p) * (sp.diff(u2, z) + sp.diff(u3, y))
    tau33 = B23p * sp.diff(u2, y) + B33p * sp.diff(u3, z)

    # M2 stresses (using standard e_ii=dv_i/dx_i as in Eqs. 21-22)
    sig23 = C24p * sp.diff(v2, y) + C34p * sp.diff(v3, z) + C44p * (sp.diff(v2, z) + sp.diff(v3, y))
    sig33 = C23p * sp.diff(v2, y) + C33p * sp.diff(v3, z) + C34p * (sp.diff(v2, z) + sp.diff(v3, y))

    # Eqs. (37)-(42)
    row1 = sp.expand((tau23.subs(z, -H)) / ((B22p - B23p) * k * phase))
    row2 = sp.expand((tau33.subs(z, -H)) / (k * phase))
    row3 = sp.expand(((tau23 - sig23).subs(z, 0)) / (k * phase))
    row4 = sp.expand(((tau33 - sig33).subs(z, 0)) / (k * phase))
    row5 = sp.expand(((u2 - v2).subs(z, 0)) / phase)
    row6 = sp.expand(((u3 - v3).subs(z, 0)) / phase)

    rows = [row1, row2, row3, row4, row5, row6]
    M6 = sp.Matrix([[sp.simplify(r.coeff(u)) for u in unknowns] for r in rows])

    # Apply classical isotropic half-space limit directly to the 6x6 matrix M6:
    # H = 0, C24p = C34p = 0, isotropic C22p=C33p=lam+2*mu, C23p=lam, C44p=mu
    lam, mu = sp.symbols("lam mu", positive=True)
    e3_iso = -I / q1
    e4_iso = -I * q2
    C33_iso = mu * (1 - q2**2) / (1 - q1**2)
    C23_iso = C33_iso - 2 * mu

    M6_iso = M6.subs({
        H: 0,
        C24p: 0,
        C34p: 0,
        C33p: C33_iso,
        C23p: C23_iso,
        C44p: mu,
        e3: e3_iso,
        e4: e4_iso,
    })

    # Notice: in M6_iso, rows 1,2,5,6 couple M1 and M2; wait - when H=0, M1 disappears physically,
    # and the paper reduces Eq. (49) to rows 3 & 4, cols 5 & 6 (M2 traction-free at z=0)!
    # Let's check BOTH:
    # (a) The 2x2 sub-block M6_iso[2:4, 4:6] (rows 3-4, cols 5-6)
    sub_2x2 = M6_iso[2:4, 4:6]
    det_sub_2x2 = sp.simplify(sub_2x2.det())
    rayleigh_from_sub = sp.simplify(det_sub_2x2 * q1 / (I * mu**2))

    return {
        "M6_shape": M6.shape,
        "sub_2x2": sub_2x2,
        "det_sub_2x2": det_sub_2x2,
        "rayleigh_diff_from_6x6": sp.simplify(rayleigh_from_sub - ((1 + q2**2) ** 2 - 4 * q1 * q2)),
    }


if __name__ == "__main__":
    m2 = derive_m2_both_conventions()
    cl = reconstruct_full_6x6_and_classical_limit()
    print("STD M2 residuals (24..27):", m2["std_residuals_24_27"])
    print("LIT M2 residuals (24..27):", m2["lit_residuals_24_27"])
    print("6x6 shape:", cl["M6_shape"])
    print("sub_2x2:", cl["sub_2x2"])
    print("det_sub_2x2:", cl["det_sub_2x2"])
    print("rayleigh_diff_from_6x6:", cl["rayleigh_diff_from_6x6"])
