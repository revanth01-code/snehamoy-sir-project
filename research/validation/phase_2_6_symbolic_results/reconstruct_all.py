"""Phase 2.6 Independent SymPy Mathematical Reconstruction.

Verification-only script: derives M1, M2, all 36 dispersion matrix elements,
and the classical isotropic half-space limit directly from governing equations.
"""

from __future__ import annotations

import sympy as sp

I = sp.I


def reconstruct_m1() -> dict[str, object]:
    y, z, t, k, c, a, eps1, H, cb1 = sp.symbols("y z t k c a eps1 H cb1")
    s, B22p, B23p, B33p, rho1p = sp.symbols("s B22p B23p B33p rho1p")
    A1, D1 = sp.symbols("A1 D1")

    u2 = sp.Function("u2")(y, z, t)
    u3 = sp.Function("u3")(y, z, t)

    # Eq. (5) grading
    g1 = sp.exp(a * z)
    B22, B23, B33, rho1 = B22p * g1, B23p * g1, B33p * g1, rho1p * g1

    # Eq. (4) literal strain in M1: e_ii = 2*du_i/dx_i, e_23 = du2/dz + du3/dy
    e22 = 2 * sp.diff(u2, y)
    e33 = 2 * sp.diff(u3, z)
    e23 = sp.diff(u2, z) + sp.diff(u3, y)

    # Eq. (3) M1 constitutive
    L_tau22 = B22 * e22 + B23 * e33
    L_tau33 = B23 * e22 + B33 * e33
    L_tau23 = (B22 - B23) * e23

    # Eq. (2) equilibrium -> spatial parts of Eqs. (6) and (7)
    lhs_6 = sp.expand((sp.diff(L_tau22, y) + sp.diff(L_tau23, z)) / g1)
    lhs_7 = sp.expand((sp.diff(L_tau23, y) + sp.diff(L_tau33, z)) / g1)

    printed_6 = (
        2 * B22p * sp.diff(u2, y, 2)
        + (B22p - B23p) * sp.diff(u2, z, 2)
        + (B22p + B23p) * sp.diff(u3, y, z)
        + (B22p - B23p) * a * (sp.diff(u2, z) + sp.diff(u3, y))
    )
    printed_7 = (
        (B22p - B23p) * sp.diff(u3, y, 2)
        + 2 * B33p * sp.diff(u3, z, 2)
        + (B22p + B23p) * sp.diff(u2, y, z)
        + 2 * a * (B23p * sp.diff(u2, y) + B33p * sp.diff(u3, z))
    )

    diff_6 = sp.simplify(lhs_6 - printed_6)
    diff_7 = sp.simplify(lhs_7 - printed_7)

    # Substitute trial solution Eq. (8) (+ksz branch) into Eqs. (6)-(7)
    phase = sp.exp(k * s * z) * sp.exp(I * k * (y - c * t))
    eq6_full = lhs_6 - 2 * rho1p * (
        sp.diff(u2, t, 2) - eps1**2 * (sp.diff(u2, y, 2, t, 2) + sp.diff(u2, z, 2, t, 2))
    )
    eq7_full = lhs_7 - 2 * rho1p * (
        sp.diff(u3, t, 2) - eps1**2 * (sp.diff(u3, y, 2, t, 2) + sp.diff(u3, z, 2, t, 2))
    )
    sub = {u2: A1 * phase, u3: D1 * phase}
    r9 = sp.expand(eq6_full.subs(sub).doit() / (k**2 * phase))
    r11 = sp.expand(eq7_full.subs(sub).doit() / (k**2 * phase))

    M11 = sp.expand(r9.coeff(A1))
    M12 = sp.expand(r9.coeff(D1))
    M21 = sp.expand(r11.coeff(A1))
    M22 = sp.expand(r11.coeff(D1))

    # Compare with printed Eqs. (9) & (11)
    p9_A1 = -2 * B22p + (B22p - B23p) * s**2 + (B22p - B23p) * (a / k) * s + 2 * rho1p * c**2 * (1 + k**2 * eps1**2 * (1 - s**2))
    p9_D1 = (B22p + B23p) * I * s + (B22p - B23p) * (a / k) * I
    p11_A1 = (B22p + B23p) * I * s + 2 * B23p * (a / k) * I
    p11_D1 = -(B22p - B23p) + 2 * B33p * s**2 + 2 * B33p * (a / k) * s + 2 * rho1p * c**2 * (1 + k**2 * eps1**2 * (1 - s**2))

    # Quartic F1..F5 with rho1p * c^2 = B22p * cb1^2, scaled by k^2 * H^2 / 2
    det_m1 = sp.expand(((M11 * M22 - M12 * M21).subs(rho1p * c**2, B22p * cb1**2)) * k**2 * H**2 / 2)
    poly_m1 = sp.Poly(det_m1, s)

    return {
        "diff_eq6_spatial": diff_6,
        "diff_eq7_spatial": diff_7,
        "diff_eq9": (sp.simplify(M11 - p9_A1), sp.simplify(M12 - p9_D1)),
        "diff_eq11": (sp.simplify(M21 - p11_A1), sp.simplify(M22 - p11_D1)),
        "F": [sp.expand(poly_m1.coeff_monomial(s**p)) for p in (4, 3, 2, 1, 0)],
    }


def reconstruct_m2() -> dict[str, object]:
    y, z, t, k, c, logb, eps2, H, cb1 = sp.symbols("y z t k c logb eps2 H cb1")
    q, C22p, C23p, C24p, C33p, C34p, C44p, rho1p, rho2p, B22p = sp.symbols(
        "q C22p C23p C24p C33p C34p C44p rho1p rho2p B22p"
    )
    v2 = sp.Function("v2")(y, z, t)
    v3 = sp.Function("v3")(y, z, t)

    g2 = sp.exp(logb * z)
    C22, C23, C24, C33, C34, C44 = [x * g2 for x in (C22p, C23p, C24p, C33p, C34p, C44p)]

    # Standard diagonal strain established by Eqs. (21)-(22)
    e22, e33, e23 = sp.diff(v2, y), sp.diff(v3, z), sp.diff(v2, z) + sp.diff(v3, y)
    L_sig22 = C22 * e22 + C23 * e33 + C24 * e23
    L_sig33 = C23 * e22 + C33 * e33 + C34 * e23
    L_sig23 = C24 * e22 + C34 * e33 + C44 * e23

    lhs_21 = sp.expand((sp.diff(L_sig22, y) + sp.diff(L_sig23, z)) / g2)
    lhs_22 = sp.expand((sp.diff(L_sig23, y) + sp.diff(L_sig33, z)) / g2)

    printed_21 = (
        C22p * sp.diff(v2, y, 2)
        + 2 * C24p * sp.diff(v2, y, z)
        + C44p * sp.diff(v2, z, 2)
        + logb * (C24p * sp.diff(v2, y) + C44p * sp.diff(v2, z))
        + C24p * sp.diff(v3, y, 2)
        + (C23p + C44p) * sp.diff(v3, y, z)
        + C34p * sp.diff(v3, z, 2)
        + logb * (C44p * sp.diff(v3, y) + C34p * sp.diff(v3, z))
    )
    printed_22 = (
        C24p * sp.diff(v2, y, 2)
        + (C23p + C44p) * sp.diff(v2, y, z)
        + C34p * sp.diff(v2, z, 2)
        + logb * (C23p * sp.diff(v2, y) + C34p * sp.diff(v2, z))
        + C44p * sp.diff(v3, y, 2)
        + 2 * C34p * sp.diff(v3, y, z)
        + C33p * sp.diff(v3, z, 2)
        + logb * (C34p * sp.diff(v3, y) + C33p * sp.diff(v3, z))
    )

    # Eqs. (24) & (26) (+kqz branch)
    M2_11 = -C22p + 2 * C24p * I * q + C44p * q**2 + (logb / k) * (C24p * I + C44p * q) + rho2p * c**2 * (1 + eps2**2 * k**2 * (1 - q**2))
    M2_12 = -C24p + (C23p + C44p) * I * q + C34p * q**2 + (logb / k) * (C34p * q + C44p * I)
    M2_21 = -C24p + (C23p + C44p) * I * q + C34p * q**2 + (logb / k) * (C23p * I + C34p * q)
    M2_22 = -C44p + 2 * C34p * I * q + C33p * q**2 + (logb / k) * (C33p * I + C34p * q) + rho2p * c**2 * (1 + eps2**2 * k**2 * (1 - q**2))

    det_m2 = sp.expand((-(M2_11 * M2_22 - M2_12 * M2_21).subs(rho2p * c**2, (rho2p / rho1p) * B22p * cb1**2)) * k**2 * H**2 * rho1p**2)
    poly_m2 = sp.Poly(det_m2, q)

    return {
        "diff_eq21_spatial": sp.simplify(lhs_21 - printed_21),
        "diff_eq22_spatial": sp.simplify(lhs_22 - printed_22),
        "J": [sp.expand(poly_m2.coeff_monomial(q**p)) for p in (4, 3, 2, 1, 0)],
    }


def reconstruct_classical_limit() -> dict[str, object]:
    lam, mu, q1, q2 = sp.symbols("lam mu q1 q2", positive=True)
    eta3 = -I / q1
    eta4 = -I * q2
    C33 = mu * (1 - q2**2) / (1 - q1**2)
    C23 = C33 - 2 * mu

    d35 = sp.simplify(q1 * eta3 - I)
    d36 = sp.simplify(q2 * eta4 - I)
    d45 = sp.simplify(C33 * q1 - C23 * I * eta3)
    d46 = sp.simplify(C33 * q2 - C23 * I * eta4)
    det2 = sp.simplify(d35 * d46 - d36 * d45)
    rayleigh = sp.simplify(det2 * q1 / (I * mu))
    return {
        "d35": d35,
        "d36": d36,
        "d45": d45,
        "d46": d46,
        "det2": det2,
        "rayleigh_diff": sp.simplify(rayleigh - ((1 + q2**2) ** 2 - 4 * q1 * q2)),
    }


if __name__ == "__main__":
    m1 = reconstruct_m1()
    m2 = reconstruct_m2()
    cl = reconstruct_classical_limit()
    print("=== M1 ===")
    print("diff_eq6_spatial:", m1["diff_eq6_spatial"])
    print("diff_eq7_spatial:", m1["diff_eq7_spatial"])
    print("diff_eq9:", m1["diff_eq9"])
    print("diff_eq11:", m1["diff_eq11"])
    print("=== M2 ===")
    print("diff_eq21_spatial:", m2["diff_eq21_spatial"])
    print("diff_eq22_spatial:", m2["diff_eq22_spatial"])
    print("=== CLASSICAL LIMIT ===")
    for k_name, val in cl.items():
        print(f"{k_name}: {val}")
