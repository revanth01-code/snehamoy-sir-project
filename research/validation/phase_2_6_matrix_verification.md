# Phase 2.6 — Complete 6×6 Dispersion Matrix Verification

**Equation:** Eq. (49), $|\Delta_{ij}|_{6\times 6} = 0$, unknown vector $[D_{11}, D_{12}, D_{21}, D_{22}, R_{21}, R_{22}]^T$.

| Row | Boundary / Interface Condition | Cols 1–4 ($M_1$) | Cols 5–6 ($M_2$) | Status & Correction IDs |
|---|---|---|---|---|
| **1** | Eq. (37) $\to$ Eq. (43): Shear traction-free at $z=-H$ | $\Delta_{11..14}$ match Eq. (43) & direct derivation | $\Delta_{15}=\Delta_{16}=0$ | **All 6 Verified** |
| **2** | Eq. (38) $\to$ Eq. (44): Normal traction-free at $z=-H$ | $\Delta_{21..22}$ match; $\Delta_{23..24}$ App. A prints $+B'_{33}s_{1,2}$ vs Eq. (44) $-B'_{33}s_{1,2}$ | $\Delta_{25}=\Delta_{26}=0$ | **4 Verified; 2 `needs_review`** (`CORR_004` on $\Delta_{23}, \Delta_{24}$: `correction_justified`) |
| **3** | Eq. (41) $\to$ Eq. (45): Shear traction continuity at $z=0$ | $\Delta_{31..34}$ match Eq. (45) & direct derivation | $\Delta_{35..36}$ print `2[...]` (direct derivation has factor `1`) | **4 Verified; 2 `needs_review`** (`CORR_005` on $\Delta_{35}, \Delta_{36}$: `human_review_required`) |
| **4** | Eq. (42) $\to$ Eq. (46): Normal traction continuity at $z=0$ | $\Delta_{41..42}$ match; $\Delta_{43..44}$ App. A prints $+B'_{33}s_{1,2}$ vs Eq. (46) $-B'_{33}s_{1,2}$ | $\Delta_{45..46}$ App. A matches direct derivation (Eq. 46 repeated Eq. 45's bracket) | **4 Verified; 2 `needs_review`** (`CORR_006` on $\Delta_{43}, \Delta_{44}$: `correction_justified`) |
| **5** | Eq. (39) $\to$ Eq. (47): $y$-displacement continuity at $z=0$ | $\Delta_{51..54} = \gamma_{1..4}$ | $\Delta_{55}=-\eta_3, \Delta_{56}=-\eta_4$ | **All 6 Verified** |
| **6** | Eq. (40) $\to$ Eq. (48): $z$-displacement continuity at $z=0$ | $\Delta_{61..64} = 1$ | $\Delta_{65}=\Delta_{66}=-1$ | **All 6 Verified** |

**Summary:** `30/36` elements verified; `4/36` (`Delta_23, Delta_24, Delta_43, Delta_44`) have `correction_justified` (`needs_review` pending sign-off); `2/36` (`Delta_35, Delta_36`) remain `human_review_required` (`CORR_005`). *(See also `phase_2_7_independent_audit.md` for full independent $6\times 6$ reconstruction from Eqs. 37–42.)*
