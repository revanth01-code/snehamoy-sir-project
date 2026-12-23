# Member 1 — Reconstruction & Symbolic Verification of Equation (49)

**Foundation Paper:** *Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure*, N. Pradhan, S. Saha, S. K. Samal, S. Pramanik, *Eur. Phys. J. Plus* (2023) 138:410.  
**Implementation:** [derivation_pipeline.py](file:///c:/Users/shree/Desktop/Snehamoy%20sir%20project/snehamoy-sir-project/backend/app/mathematics/derivation_pipeline.py)  
**Regression Tests:** [test_eq49_derivation.py](file:///c:/Users/shree/Desktop/Snehamoy%20sir%20project/snehamoy-sir-project/backend/tests/regression/test_eq49_derivation.py)

---

## 1. Complete Input-to-Output Dependency Graph (P0)

### Selected User Inputs
- **Upper layer $M_1$:** `PAPER_EQ_001` (Eq. 1), `PAPER_EQ_002` (Eq. 2), `PAPER_EQ_005` (Eq. 5)
- **Lower substrate $M_2$:** `PAPER_EQ_019` (Eq. 19), `PAPER_EQ_020` (Eq. 20)
- **Free-surface boundary conditions:** `PAPER_EQ_037` (Eq. 37), `PAPER_EQ_038` (Eq. 38)

### Required Supporting & Intermediate Equations (from `derivation_graph.yaml`)
The selected inputs alone are **not** sufficient to skip intermediate steps. The complete transitive closure to `PAPER_EQ_049` (50 nodes) requires:
- **Supporting definitions:** `PAPER_EQ_003` (M1 constitutive), `PAPER_EQ_004` (strain-displacement)
- **M1 chain:** `PAPER_EQ_006`–`018`, `PAPER_EQ_APP_A_F`
- **M2 chain:** `PAPER_EQ_021`–`036`, `PAPER_EQ_APP_A_J`
- **Interface continuity conditions:** `PAPER_EQ_039`–`042`
- **Assembled algebraic boundary/interface system:** `PAPER_EQ_043`–`048` $\to$ `PAPER_EQ_049` ($|\Delta_{ij}|_{6\times 6} = 0$)

```mermaid
flowchart TD
    EQ1["Eq. (1) Kinematics"] --> EQ6["Eqs. (6)-(7) M1 PDEs"]
    EQ2["Eq. (2) M1 EOM"] --> EQ6
    EQ4["Eq. (4) Strain"] --> EQ3["Eq. (3) M1 Constitutive"] --> EQ6
    EQ5["Eq. (5) M1 Grading"] --> EQ6
    EQ6 --> EQ8["Eq. (8) M1 Ansatz"] --> EQ9["Eqs. (9)-(12)"]
    EQ9 --> EQ13["Eqs. (13)-(17) M1 Roots & gamma"] --> EQ18["Eq. (18) M1 Displacements"]

    EQ4 --> EQ19["Eq. (19) M2 Constitutive"] --> EQ21["Eqs. (21)-(22) M2 PDEs"]
    EQ20["Eq. (20) M2 Grading"] --> EQ21
    EQ21 --> EQ23["Eq. (23) M2 Ansatz"] --> EQ24["Eqs. (24)-(27)"]
    EQ24 --> EQ28["Eqs. (28)-(33) M2 Roots & eta"] --> EQ36["Eq. (36) Decaying M2 Displacements"]
    EQ34["Eqs. (34)-(35) Decay"] --> EQ36

    EQ3 --> EQ37["Eqs. (37)-(38) Free Surface"] --> EQ43["Eqs. (43)-(44)"]
    EQ18 --> EQ43
    EQ18 --> EQ45["Eqs. (45)-(48)"]
    EQ36 --> EQ45
    EQ39["Eqs. (39)-(42) Interface"] --> EQ45
    EQ43 --> EQ49["Eq. (49) 6x6 Dispersion Determinant = 0"]
    EQ45 --> EQ49
```

---

## 2. Source-to-Derived-Equation Trace

| Stage | Source Equations | Operation | Derived Target | Symbolic Verification |
|---|---|---|---|---|
| **M1 PDEs** | `(1),(2),(3),(4),(5)` | Strain-displacement + grading + divergence | `(6),(7)` | Spatial parts: **`equivalent`** (`0` residual). Inertia: conditional on paper's `2\rho'_1` & commuted $\nabla^2(e^{az})$. |
| **M1 Harmonic** | `(6),(7),(8)` | Substitute harmonic ansatz, extract $e^{\pm ksz}$ | `(9)–(12)` | **`equivalent`** (`0` residual across all 4 equations). |
| **M1 Characteristic & Ratios** | `(9)–(12)` | $2\times 2$ elimination & $\det(M^{(1)})=0$ | `(13),(14),(17)` | `Eq. (17)` $\gamma_1$: **`equivalent`**. `Eq. (13)` matches first branch; 2nd branch has `CORR_001`. `Eq. (14)` quartic derived directly (`App. A` `CORR_009` not equivalent). |
| **M1 Solution** | `(15),(16)` | Substitute $A_{ij}=\gamma_k D_{ij}$ | `(18)` | Matches `computational_latex` (`CORR_002` fixes $D_{12}/D_{21}$ swap). |
| **M2 PDEs & Harmonic** | `(1),(4),(19),(20),(23)` | Standard $e_{ii}=\partial_i v_i$ + $b^z$ + ansatz | `(21)–(27)` | `(24),(25)`: **`equivalent`** (`0` residual). `(26),(27)`: **`not_equivalent`** to printed (`CORR_012`). |
| **M2 Characteristic & Decay** | `(24)–(27),(34),(35)` | $\det(M^{(2)})=0$, $\eta_{1..4}$, $\text{Re}(q_{1,2})>0$ | `(28)–(36)` | `(32)` $\eta_3$: **`equivalent`**. `App. A` $J_1..J_5$ has `CORR_010`. |
| **Boundary & Interface** | `(3),(18),(19),(36),(37)–(42)` | Evaluate at $z=-H$ and $z=0$ | `(43)–(48)` | `(43),(44),(47),(48)`: **`equivalent`**. `(46)`: **`equivalent`** to `computational_latex` (`CORR_006`). `(45)`: **`not_equivalent`** (`CORR_005` factor `1` vs `2`). |
| **Dispersion Matrix** | `(43)–(48)` | Coefficient extraction on $[D_{11},D_{12},D_{21},D_{22},R_{21},R_{22}]^T$ | `(49)` | 30/36 verified **`equivalent`**; 4/36 (`CORR_004`,`CORR_006`) **`equivalent`** to `computational_latex`; 2/36 (`CORR_005`) **`not_equivalent`** (`human_review_required`). |

---

## 3. Critical Discrepancy & Correction Audit

1. **Eq. (19) $M_2$ Constitutive Relations:**
   - *Observation:* Last two lines print $2 B_{55} e_{13} + 2 B_{46} e_{12}$ and $2 B_{56} e_{13} + 2 B_{66} e_{12}$ (using $B$ instead of $C$), and line 3 prints $C_{23} e_{11} + C_{23} e_{22} + C_{33} e_{33} + C_{34} e_{23}$ (repeated $C_{23}$ for $e_{11}$ and $e_{22}$).
   - *Impact:* Under Eq. (1) ($v_1 = 0, \partial/\partial x \equiv 0$), $e_{11} = e_{12} = e_{13} = 0$, so both out-of-plane equations and $C_{23}e_{11}$ decouple identically and do not affect Eqs. (21)–(49).
2. **Eq. (38) Upper Free-Surface BC (`CORR_003` — `correction_justified`, `needs_review`):**
   - *Printed:* $(1 - \epsilon_2^2 \nabla^2)\tau_{33} = 0$ at $z = -H$.
   - *Derived:* $(1 - \epsilon_1^2 \nabla^2)\tau_{33} = 0$ at $z = -H$ ($M_1$ uses $\epsilon_1$).
3. **Eqs. (6)–(7) $M_1$ Governing Equations (Unresolved Paper Conventions):**
   - *Factor of `2` on $\rho'_1$:* Eq. (2) has $\rho_1 \partial_{tt} u_i$, whereas Eqs. (6)–(7) print $-2\rho'_1[\dots]$.
   - *Implicit $\nabla^2(e^{az})$ commutation:* Exact product rule on $\nabla^2(e^{az}\partial_{tt}u_i)$ produces $2a\partial_{ztt}u_i + a^2\partial_{tt}u_i$ terms omitted in Eqs. (6)–(7).
4. **Eq. (21) & (22) $M_2$ Governing Equations (`CORR_013` — `human_review_required`):**
   - *Printed Eq. (21):* $-\rho'_2 \epsilon_2^2 (\dots)$ (opposite sign to Eq. 22 and Eqs. 24–27), plus implicit $\nabla^2(b^z)$ commutation, and requires standard $e_{ii} = \partial_i v_i$ rather than literal Eq. (4).
5. **Eqs. (26)–(28) $M_2$ Harmonic & Ratio (`CORR_012` — `human_review_required`):**
   - *Printed:* $\frac{\log b}{k}(C'_{33} i \pm C'_{34} q)$ vs **Derived from Eq. (22):** $\frac{\log b}{k}(C'_{34} i \pm C'_{33} q)$.
6. **Eq. (13) (`CORR_001`) & Eq. (18) (`CORR_002`) (`correction_justified`, `needs_review`):**
   - `CORR_001`: Second fraction of Eq. (13) misprints $(B'_{22}-B'_{23})is$ and $-2B'_{33}(a/k)s$.
   - `CORR_002`: Eq. (18) swaps $D_{21}$ and $D_{12}$ in $u_2$.
7. **Eqs. (45)–(46) & Appendix A (`CORR_004`, `CORR_005`, `CORR_006`):**
   - `CORR_004`: Appendix A $\Delta_{23}, \Delta_{24}$ print $+B'_{33} s_{1,2}$ instead of $-B'_{33} s_{1,2}$ (Eq. 44).
   - `CORR_006`: Eq. (46) repeats Eq. (45)'s $M_2$ bracket; Appendix A $\Delta_{43}, \Delta_{44}$ print $+B'_{33} s_{1,2}$.
   - `CORR_005` (**`human_review_required`**): Eq. (45) & Appendix A $\Delta_{35}, \Delta_{36}$ print leading factor `2[...]`, whereas direct substitution of Eq. (36) into Eq. (19) & Eq. (41) gives factor `1[...]`.
8. **Appendix A $F_1..F_5$ (`CORR_009`) & $J_1..J_5$ (`CORR_010`) (`human_review_required`):**
   - Printed Appendix A quartic coefficients are not algebraically equivalent to $\det(M^{(1)})=0$ and $\det(M^{(2)})=0$.

---

## 4. Independently Derived $6\times 6$ Matrix & Appendix A Comparison

Independently assembling rows `(43)–(48)` on $[D_{11}, D_{12}, D_{21}, D_{22}, R_{21}, R_{22}]^T$ and comparing all 36 entries against `dispersion_matrix.yaml`:
- **30/36 `verified` elements:** Exact **`equivalent`** (`0` symbolic residual).
- **4/36 `correction_justified` elements ($\Delta_{23}, \Delta_{24}, \Delta_{43}, \Delta_{44}$):** **`not_equivalent`** to printed `source_latex`, **`equivalent`** (`0` residual) to `computational_latex` (`CORR_004`, `CORR_006`).
- **2/36 `human_review_required` elements ($\Delta_{35}, \Delta_{36}$):** **`not_equivalent`** (`factor 1` derived vs `factor 2` printed; `CORR_005`).

---

## 5. Stage 5.6: Equation (49) Determinant, Classical Limit & Limitations

### Complete Derivation Chain
1. **Declarative KB & Specs:** `knowledge_base/equations/*.yaml` + `knowledge_base/specifications/derivation_spec.yaml` (`strain_conventions`, `inertia_specs`, `boundary_interface_conditions`).
2. **M1 & M2 Chains:** `derive_m1_chain` and `derive_m2_chain` derive governing PDEs, harmonic systems, amplitude ratios, and quartic degrees via `SymbolicEngine` and `spec_interpreters.py`.
3. **Boundary/Interface & $6\times 6$ Matrix:** `derive_boundary_and_6x6_matrix` evaluates and normalizes rows 1–6 and extracts `derived_matrix` (`MAT_001`).
4. **Equation (49) Determinant (`EQ49_001`):** `derive_eq49_determinant_and_classical_limit` computes `derived_determinant = derived_matrix.det(method="berkowitz")` directly from `derived_matrix` and forms `eq49_condition = Eq(derived_determinant, 0)` with `verification_status = "conditional"` and `blocking_correction_ids = ["CORR_004", "CORR_005", "CORR_006"]`.

### Factorization & Classical-Limit Verification (`CL_001`)
- **Raw Determinant Status:** Preserved unfactored as `derived_determinant` (division-free Berkowitz determinant; global 6×6 symbolic factorization is not forced).
- **Classical-Limit Result (from `derived_matrix`):**
  - **Assumptions & Nonzero Conditions:** $H=0$, $C'_{24}=C'_{34}=0$, $C'_{44}=\mu > 0$, $C'_{33}=\mu(1-q_2^2)/(1-q_1^2)$, $C'_{23}=C'_{33}-2\mu$, $\eta_3 = -i/q_1$, $\eta_4 = -i q_2$, $q_1 > 0$, $q_2 > 0$, $1 - q_1^2 \neq 0$, $\mu \neq 0$.
  - **`independent_audit`:** `block_triangular_verified = True`, `numeric_full_det_matches_product = True`, `rayleigh_check.status = "equivalent"` against $(1+q_2^2)^2 - 4 q_1 q_2$.
  - **`paper_faithful`:** `block_triangular_verified = True`, `status = "not_equivalent"` (consequence of `CORR_005`/`CORR_006` repeated M2 bracket in Eq. 46).

### Remaining Hardcoded Orchestration & Unresolved Corrections
- **Remaining paper-specific orchestration:** Selected input/target IDs in `derivation_pipeline.py`, 2-line `(stiffness, density)` unpacking in `_instantiate_grading_subs`, momentum divergence `d/dy + d/dz` (not parsed from `PAPER_EQ_002`), harmonic factoring `exp(I*k*(y-c*t))`, 6-unknown ordering, Appendix A `beta_1` scaling, and `y, t, k, c, D_11, R_21` fallbacks in `spec_interpreters.py`.
- **Expert Review Gate:** Equation (49) remains **`conditional` / unverified** pending domain-expert sign-off on **`CORR_005`** (factor `2` in $\Delta_{35}, \Delta_{36}$), **`CORR_007`–`010`** (`Eqs. 53–54`, $F_1..F_5$, $J_1..J_5$), **`CORR_012`** (Eqs. 26–28), **`CORR_013`** (Eq. 21 inertia sign & $\nabla^2$ commutation), and promotion of **`CORR_001`–`004`, `CORR_006`**.
