# M1 Derivation Planner — Architecture & Design Document

**Owner:** Member 2 (AI and Derivation Planner)  
**Target Scope:** M1-First Equation-to-Equation Derivation Prototype (Extensible to M2 via Configuration)  
**Status:** Phase 2 Design Specification (Revised M1-First Architecture)  
**Branch:** `feature/ai-planner`  
**Related Contract:** [M1_PLANNER_INTERFACE_CONTRACT.md](./M1_PLANNER_INTERFACE_CONTRACT.md)

---

## 1. Purpose & Architectural Philosophy: M1-First, Not M1-Only

The Derivation Planner constructs **deterministic, traceable, ordered equation-to-equation execution plans** from the verified YAML knowledge base (`knowledge_base/`). It sits between the Phase 3 input/scope pipeline and Member 1's Phase 4 symbolic execution engine (`backend/app/mathematics/`).

Because of current timeline priorities, the initial prototype enables **M1 + shared `layered_system`** execution while **M2, interface, and limiting-case** execution are deferred to a later phase. However, the core planner architecture is **layer-agnostic and capability-driven**:
- **M2 equations are valid knowledge-base records**, never rejected as `INVALID`.
- **`DependencyResolver` works dynamically across all layers** (`M1`, `M2`, `layered_system`, `interface`, `limiting_case`) using `derivation_graph.yaml`.
- **Configurable `PlannerCapabilities`** controls which layers are currently enabled for planning/execution (`enabled_layers = ("M1", "layered_system")` by default).
- Requests requiring valid, unblocked equations in unimplemented layers (e.g., `M2`) return **`PlanStatus.NOT_IMPLEMENTED`** with explicit `unimplemented_layers` details—never `INVALID`.
- **Enabling M2 later requires configuration + Member 1 M2 executor support**, not rewriting the planner or dependency resolver.

### 1.1 Current Prototype Capabilities vs. Deferred Layers
- **Currently Enabled (`enabled_layers`):** `"M1"` and shared `"layered_system"` kinematics (`PAPER_EQ_001`–`PAPER_EQ_018`, `PAPER_EQ_037`, `PAPER_EQ_038`, `PAPER_EQ_APP_A_F`).
- **Valid in KB, Deferred (`PlanStatus.NOT_IMPLEMENTED` until enabled):**
  - `"M2"` (`PAPER_EQ_019`–`036`, `PAPER_EQ_APP_A_J`).
  - `"interface"` (`PAPER_EQ_039`–`049`, 6×6 dispersion determinant).
  - `"limiting_case"` (`PAPER_EQ_050`–`054`).
- **Explicitly Out of Scope for This Prototype:**
  - Numerical root-finding / dispersion curve plotting.
  - Hugging Face LLM inference integration.
  - Hardcoded equations, coefficients, or unverified mathematical shortcuts.

### 1.2 Observed Repository State & Gaps
During Phase 1 repository inspection (`snehamoy-sir-project`), the following actual state was observed:
- **Implemented & Reusable:**
  - `app.knowledge.models` (`KnowledgeBaseBundle`, `EquationRecord`, `SymbolRecord`, `AssumptionRecord`, `DerivationNode`, `CorrectionEntry`)
  - `app.knowledge.loader` (`load_knowledge_base`)
  - `app.knowledge.registry` (`KnowledgeRegistry`, `BlockingCorrection`, `SymbolResolution`)
  - `app.input_pipeline.*` (`normalizer`, `latex_parser`, `symbol_extractor`, `input_validator`)
  - `app.scope.classifier` (`classify_scope`)
  - `app.schemas.*` (`ProblemStatus`, `ScopeClassification`, `ParameterInput`, `MissingInputInfo`, `BlockingCorrectionInfo`)
  - `app.reasoning.*` (`LLMClient`, `model_loader`, `prompt_templates` — currently unimplemented placeholders)
- **Not Yet Implemented (Member 1 Ownership):**
  - `backend/app/mathematics/symbolic_engine.py` and `backend/app/mathematics/provenance.py` **do not exist yet** (`backend/app/mathematics/` contains only `__init__.py`).
  - Checked all local Git branches (`main`, `feature/ai-planner`, `origin/main`, `origin/feature/ai-planner`) and commit history (`89e2745`, `1aa584e`): neither file exists on any branch or commit.
  - Accordingly, the M1 planner will define a clean **Executor Interface Contract** (`SymbolicExecutorProtocol`) and use mock executors in Phase 4 unit tests so Member 2 can develop and test independently of Member 1 without touching `backend/app/mathematics/`.

---

## 2. Core Design Components

### 2.1 Capability Configuration (`PlannerCapabilities`) & Request Model (`DerivationRequest`)

`PlannerCapabilities` decouples what the knowledge base *knows* from what the current runtime *executes*:
```python
class PlannerCapabilities(BaseModel):
    enabled_layers: tuple[str, ...] = ("M1", "layered_system")
    allow_symbolic_unknowns: bool = True
```
- **Default M1-First Config:** `enabled_layers = ("M1", "layered_system")`.
- **Future M2 Enablement:** Pass `PlannerCapabilities(enabled_layers=("M1", "M2", "layered_system"))` without modifying `DependencyResolver`, `DerivationPlanner`, or `PlanValidator`.

`DerivationRequest` represents a request to plan a derivation from starting/supplied equations to a target equation:
- `target_equation_id: str` — Target equation ID (e.g., `"PAPER_EQ_011"`).
- `supplied_equation_ids: list[str]` — Equations already held/selected by the user (e.g., `["PAPER_EQ_001", "PAPER_EQ_002", "PAPER_EQ_003", "PAPER_EQ_004", "PAPER_EQ_005"]`).
- `parameters: dict[str, ParameterInput]` — Reuses `app.schemas.common.ParameterInput` (with `symbolic: bool`, `unit`, `layer`).
- `assumptions: list[str]` — Assumption IDs (e.g., `["ASM_001", ...]`).
- `mode: Literal["paper_defined", "custom"] = "paper_defined"` — Supports Stage A (paper-defined) and future Stage B (custom).

> **Strict Non-Bypass Rule:** There is no flag to bypass `needs_review`, `human_review_required`, or `unresolved` corrections for either M1 or M2. Any such record in the target's full transitive dependency closure always triggers correction blocking.

### 2.2 Layer-Agnostic Dependency Resolver (`dependency_resolver.py`)
Responsible for traversing `KnowledgeBaseBundle.derivation_graph` (with fallback to `EquationRecord.dependencies`) dynamically across **all** layers:
- **Validates Target & Supplied IDs:** Ensures every ID exists in `registry.bundle.equations`. Unknown IDs produce `PlanStatus.INVALID`.
- **Layer-Agnostic Closure & Inspection:** Computes the full transitive dependency closure $C(T)$ of `target_equation_id` $T$ regardless of whether $T$ or its dependencies are in `M1`, `M2`, `layered_system`, `interface`, or `limiting_case`. Collects `layers_involved: list[str]` across $C(T)$.
- **Cycle Detection:** Performs 3-color DFS (`UNVISITED`, `VISITING`, `VISITED`) on the induced subgraph to detect and report exact cycle paths (e.g., `["EQ_A", "EQ_B", "EQ_A"]`). Cycles produce `PlanStatus.INVALID`.
- **Sufficiency & Missing Dependency Analysis:**
  - Identifies which dependencies are **roots** (no `depends_on`), which are **supplied** by the user, and which **intermediate equations** must be derived along the path from supplied equations to $T$.
  - If `supplied_equation_ids` is non-empty and omits required foundational/upstream equations not derivable from the supplied set, reports them explicitly as `missing_dependencies`.
- **Topological Ordering:** Produces a deterministic topological order so every step's inputs are available before it executes.

### 2.3 Operation Sequence Representation (`DerivationStep`)
Each step in the ordered plan represents a single deterministic equation-to-equation transformation:
- `step_index: int` — 1-based execution order.
- `step_id: str` — Stable step identifier (e.g., `"STEP_001"`).
- `operation: OperationType` — Controlled enum of mathematical operations (never free-form LLM text):
  - `LOAD_AXIOM` — Load a foundational/supplied equation into symbolic context.
  - `SUBSTITUTE` — Substitute one equation/law into another (e.g., Eq. (5) grading into Eq. (3)/(2)).
  - `DIFFERENTIATE` — Apply spatial/temporal partial derivatives (e.g., $\partial_y, \partial_z, \partial_t$, or $\nabla^2$).
  - `APPLY_TRIAL_SOLUTION` — Substitute harmonic wave ansatz (e.g., Eq. (8) into Eqs. (6)–(7)).
  - `COLLECT_COEFFICIENTS` — Extract exponential branch coefficients ($e^{ksz}, e^{-ksz}$).
  - `ELIMINATE_VARIABLE` — Cross-multiply/eliminate amplitude ratios (e.g., $A_1/D_1$).
  - `APPLY_BOUNDARY_CONDITION` — Evaluate stress/displacement at $z = -H$.
  - `SIMPLIFY` — Deterministic algebraic simplification.
- `input_equation_ids: list[str]` — Exact source equation IDs consumed by this step.
- `output_equation_id: str` — Target equation ID produced by this step.
- `required_symbols: list[str]` — Canonical symbol IDs involved.
- `required_assumptions: list[str]` — Assumption IDs active at this step.
- `latex_preference: Literal["computational_latex", "latex"]` — Explicitly records which verified expression field the executor must use.
- `provenance: StepProvenance` — Records `source_page`, `original_equation_number`, `parent_step_ids`, and `verification_status`.

### 2.4 Derivation Plan Model (`DerivationPlan`) & Gate Precedence
- `plan_id: str` — UUID for traceability.
- `status: PlanStatus` — Enum (`ready`, `not_implemented`, `incomplete`, `blocked`, `invalid`) evaluated in strict precedence:
  1. `INVALID` (`"invalid"`): Invalid target equation ID, unknown supplied equation ID, unknown dependency in graph, or circular dependency detected.
  2. `BLOCKED` (`"blocked"`): Target or any equation in its full transitive dependency closure (M1 or M2) has `verification_status != "verified"` (including `needs_review` and `unresolved`) or `review_status == "human_review_required"` as reported by `KnowledgeRegistry.get_blocking_corrections()`.
  3. `NOT_IMPLEMENTED` (`"not_implemented"`): Target and closure are valid KB equations, but require one or more layers not enabled in `PlannerCapabilities.enabled_layers` (e.g., `M2`, `interface`, `limiting_case`). `unimplemented_layers` lists the exact missing layer capabilities.
  4. `INCOMPLETE` (`"incomplete"`): Target is valid, enabled, and unblocked, but cannot proceed due to missing user inputs (`missing_inputs`, `missing_assumptions`, `parameter_issues`) or insufficient supplied equations (`missing_dependencies`).
  5. `READY` (`"ready"`): Plan is valid, enabled, unblocked, and complete. **`READY` means the execution plan is ready to run; it never implies the mathematics has been executed or verified.**
- `target_equation_id: str`
- `ordered_equation_ids: list[str]` — Topologically sorted equation IDs.
- `steps: list[DerivationStep]` — Ordered operation sequence (populated when `status == PlanStatus.READY`, or empty when blocked/not_implemented/invalid).
- `layers_involved: list[str]` — Distinct layers across the target's transitive closure.
- `unimplemented_layers: list[str]` — Layers in `layers_involved` not present in `PlannerCapabilities.enabled_layers`.
- `missing_dependencies: list[str]` — Missing upstream/prerequisite equation IDs when `supplied_equation_ids` is insufficient to reach the target.
- `missing_inputs: list[MissingInputInfo]` — Reuses `app.schemas.responses.MissingInputInfo` (missing user-supplied parameter values/units).
- `missing_assumptions: list[str]` — Missing assumption IDs/statements required by the closure.
- `parameter_issues: list[ParameterValidationIssue]` — Reuses `app.schemas.responses.ParameterValidationIssue`.
- `blocking_corrections: list[BlockingCorrectionInfo]` — Reuses `app.schemas.responses.BlockingCorrectionInfo`.
- `rejection_reasons: list[str]` — Explicit human- and machine-readable reasons when `status != PlanStatus.READY`.
- `provenance_summary: dict[str, EquationProvenance]` — Maps every equation ID in the plan to its `original_equation_number`, `source_page`, `verification_status`, and `review_status`.
- `is_verified_derivation: bool = False` — **Always `False`** at planning time; a plan is not a verified derivation until Member 1's executor and the verification layer run.

### 2.5 Plan Validator (`plan_validator.py`)
Performs independent post-construction validation on any `DerivationPlan` (whether generated deterministically or proposed/assisted by an LLM):
1. **Schema & Ordering Check:** Every `input_equation_id` of step $k$ must be either a supplied/root equation or the `output_equation_id` of some step $j < k$.
2. **Knowledge Base Grounding Check:** Every equation ID and symbol ID in the plan must exist in `KnowledgeRegistry`.
3. **Correction Gate Check (Non-Bypassable):** Calls `registry.get_blocking_corrections(...)`; if any blocker exists (M1 or M2), `status` **must** be `BLOCKED` and the plan cannot be marked `READY`.
4. **Capability Gate Check:** Every equation in `ordered_equation_ids` must belong to `PlannerCapabilities.enabled_layers` for `status == PlanStatus.READY`; otherwise `status` must be `NOT_IMPLEMENTED` (unless already `BLOCKED` or `INVALID`).
5. **Completeness Check:** Verifies no `missing_inputs`, `missing_assumptions`, `parameter_issues`, or `missing_dependencies` remain if `status == READY`.

### 2.6 Missing-Input & Correction-Status Reporting
- **Missing Inputs & Assumptions:** Delegates directly to `app.input_pipeline.input_validator.validate_parameters_and_inputs()`, ensuring zero duplication and strict adherence to "never substitute 0 or silent defaults."
- **Correction-Status Blocking:** Delegates directly to `KnowledgeRegistry.get_blocking_corrections(closure)`.
  - Example unblocked M1 targets: `PAPER_EQ_006`, `PAPER_EQ_007`, `PAPER_EQ_009`, `PAPER_EQ_010`, `PAPER_EQ_011`, `PAPER_EQ_012`, `PAPER_EQ_037`.
  - Example blocked M1 targets:
    - `PAPER_EQ_013` (`CORR_001`, `needs_review` / `correction_justified`)
    - `PAPER_EQ_014` (depends on `PAPER_EQ_013`)
    - `PAPER_EQ_018` (`CORR_002`, `needs_review` / `correction_justified`)
    - `PAPER_EQ_038` (`CORR_003`, `needs_review` / `correction_justified`)
    - `PAPER_EQ_APP_A_F` (`CORR_009`, `needs_review` / `human_review_required`)

### 2.7 Role of AI / LLM Reasoning (`backend/app/reasoning/`)
- In the M1 prototype, the core planner (`dependency_resolver`, `derivation_planner`, `plan_validator`) is **100% deterministic** and works even when `LLMClient.is_ready()` is `False`.
- Future LLM assistance (via `app.reasoning`) can only suggest `target_equation_id`, `supplied_equation_ids`, or operation annotations, which are then **strictly validated** by `plan_validator.py` against `KnowledgeRegistry` and `get_blocking_corrections()`.

---

## 3. File Layout & Test Coverage Plan

All new planner modules will live directly under `backend/app/reasoning/` without modifying Member 1's `backend/app/mathematics/` or Member 3's `frontend/`:
- `backend/app/reasoning/plan_models.py`
- `backend/app/reasoning/dependency_resolver.py`
- `backend/app/reasoning/derivation_planner.py`
- `backend/app/reasoning/plan_validator.py`
- `backend/tests/unit/test_m1_derivation_planner.py`

### 3.1 Planned Unit Tests (`test_m1_derivation_planner.py`)
- **M1 Happy Path & Ordering:** Valid dependency resolution and topological step ordering (`PAPER_EQ_006`, `PAPER_EQ_011`, `PAPER_EQ_037`) with mock `SymbolicExecutorProtocol`.
- **Missing Inputs & Dependencies:** Missing user parameters/assumptions and insufficient `supplied_equation_ids` -> `PlanStatus.INCOMPLETE`.
- **Invalid Equations & Cycles:** Unknown target ID and synthetic circular dependency -> `PlanStatus.INVALID`.
- **Correction Blocking (M1 & M2):** `PAPER_EQ_013` (`CORR_001`), `PAPER_EQ_014` (transitive), `PAPER_EQ_APP_A_F` (`CORR_009`), and `PAPER_EQ_021` (`CORR_013`) -> `PlanStatus.BLOCKED`.
- **M1-First Capability Gating (M2 / Interface):** Clean M2 targets (`PAPER_EQ_019`, `PAPER_EQ_020`) and interface/dispersion targets (`PAPER_EQ_049`) -> `PlanStatus.NOT_IMPLEMENTED` (with `unimplemented_layers`), **not** `PlanStatus.INVALID`.
- **Config-Only M2 Extensibility Test:** Passing `PlannerCapabilities(enabled_layers=("M1", "M2", "layered_system"))` allows `DependencyResolver` and `DerivationPlanner` to plan `PAPER_EQ_019` / `PAPER_EQ_020` without code changes.
