# M1 Derivation Planner — Interface Contract

**Owner:** Member 2 (AI and Derivation Planner)  
**Consumers:** Member 1 (Symbolic Execution Engine, `backend/app/mathematics/`), Member 3 (Frontend / API Integration)  
**Status:** Draft Contract (Pending Approval)  
**Related Design:** [M1_DERIVATION_PLANNER_DESIGN.md](./M1_DERIVATION_PLANNER_DESIGN.md)

---

## 1. Existing Interfaces Reused by the Planner

The planner directly reuses these existing, tested interfaces in `backend/app/`:

| Module | Symbol / Function | Role in Planner |
|---|---|---|
| `app.knowledge.models` | `KnowledgeBaseBundle`, `EquationRecord`, `SymbolRecord`, `AssumptionRecord`, `DerivationNode`, `CorrectionEntry` | Typed KB records and graph nodes |
| `app.knowledge.loader` | `load_knowledge_base(kb_dir, correction_registry_path)` | Dynamic KB loading & registry sync validation |
| `app.knowledge.registry` | `KnowledgeRegistry` | Authoritative read-only KB query interface |
| `app.knowledge.registry` | `KnowledgeRegistry.get_equation(eq_id)` | Target & dependency equation lookup |
| `app.knowledge.registry` | `KnowledgeRegistry.get_dependency_closure(eq_ids)` | Transitive dependency discovery |
| `app.knowledge.registry` | `KnowledgeRegistry.get_blocking_corrections(eq_ids)` | Authoritative correction-status blocking |
| `app.knowledge.registry` | `BlockingCorrection`, `SymbolResolution` | Typed blocking and symbol resolution results |
| `app.input_pipeline.input_validator` | `validate_parameters_and_inputs(parameters, matched_equation_ids, registry, provided_assumptions)` | Parameter, unit, layer, missing-input & assumption checks |
| `app.schemas.common` | `ParameterInput`, `ProblemStatus`, `ScopeClassification` | Shared request/status enums and parameter model |
| `app.schemas.responses` | `MissingInputInfo`, `ParameterValidationIssue`, `BlockingCorrectionInfo` | Standardized error/missing-input payloads |

> **Note on `backend/app/mathematics/`:** As of this contract (checked across `main`, `feature/ai-planner`, and commit history `89e2745`, `1aa584e`), `symbolic_engine.py` and `provenance.py` do not yet exist in `backend/app/mathematics/`. Section 3 below defines the exact Python `Protocol` and data contracts that Member 1's symbolic engine should implement so Member 2's planner and Member 1's executor integrate cleanly.

---

## 2. Planner Public API (`DerivationPlanner`)

```python
class PlannerCapabilities(BaseModel):
    enabled_layers: tuple[str, ...] = ("M1", "layered_system")
    allow_symbolic_unknowns: bool = True


class DerivationPlanner:
    def __init__(
        self,
        registry: KnowledgeRegistry,
        capabilities: PlannerCapabilities | None = None,
    ) -> None: ...

    def plan(self, request: DerivationRequest) -> DerivationPlan:
        """Build, validate, and return a deterministic DerivationPlan."""
        ...
```

### 2.1 `DerivationRequest` Contract
```python
class DerivationRequest(BaseModel):
    target_equation_id: str
    supplied_equation_ids: list[str] = Field(default_factory=list)
    parameters: dict[str, ParameterInput] = Field(default_factory=dict)
    assumptions: list[str] = Field(default_factory=list)
    mode: Literal["paper_defined", "custom"] = "paper_defined"
```

### 2.2 `DerivationPlan` & `ValidationResult` Output Contracts
```python
class PlanStatus(str, Enum):
    READY = "ready"                     # Valid, enabled, unblocked, complete; NOT yet executed/verified
    NOT_IMPLEMENTED = "not_implemented" # Valid KB equation requiring unenabled layer (e.g. M2/interface)
    INCOMPLETE = "incomplete"           # Missing user inputs, assumptions, or supplied dependencies
    BLOCKED = "blocked"                 # Blocked by needs_review, human_review_required, or unresolved correction
    INVALID = "invalid"                 # Unknown IDs or circular dependency

class DerivationPlan(BaseModel):
    plan_id: str
    status: PlanStatus
    target_equation_id: str
    ordered_equation_ids: list[str]
    steps: list[DerivationStep]
    layers_involved: list[str]
    unimplemented_layers: list[str]
    missing_dependencies: list[str]
    missing_inputs: list[MissingInputInfo]
    missing_assumptions: list[str]
    parameter_issues: list[ParameterValidationIssue]
    blocking_corrections: list[BlockingCorrectionInfo]
    rejection_reasons: list[str]
    provenance_summary: dict[str, EquationProvenance]
    is_verified_derivation: bool = False  # Always False until executed & verified

class ValidationResult(BaseModel):
    valid: bool
    enforced_status: PlanStatus
    errors: list[str] = Field(default_factory=list)
```

---

## 3. Executor Interface Contract (Member 2 → Member 1)

Member 1's `symbolic_engine.py` (and `provenance.py`) can consume `DerivationPlan` when `plan.status == PlanStatus.READY` through the following `Protocol`:

```python
class StepExecutionResult(BaseModel):
    step_id: str
    output_equation_id: str
    success: bool
    result_latex: str | None = None
    symbolic_repr: str | None = None
    residual_latex: str | None = None
    provenance_record_id: str | None = None
    error_message: str | None = None


class PlanExecutionResult(BaseModel):
    plan_id: str
    success: bool
    step_results: list[StepExecutionResult]
    final_equation_id: str
    final_latex: str | None = None
    verified: bool = False
    error_message: str | None = None


class SymbolicExecutorProtocol(Protocol):
    """Contract implemented by Member 1's symbolic engine and mocked in Member 2's tests."""

    def execute_step(
        self,
        step: DerivationStep,
        context: dict[str, Any],
    ) -> StepExecutionResult:
        """Execute a single deterministic symbolic transformation step."""
        ...

    def execute_plan(
        self,
        plan: DerivationPlan,
        parameters: dict[str, ParameterInput],
    ) -> PlanExecutionResult:
        """Execute all steps in a READY DerivationPlan in order."""
        ...
```

### 3.1 Contract Guarantees
1. **Planner Guarantee to Executor:**
   - The executor will never be asked to execute a plan unless `plan.status == PlanStatus.READY`.
   - Every `step.input_equation_ids` is guaranteed to be loaded or produced by an earlier step.
   - Every equation in `plan.steps` is guaranteed to be `verification_status == "verified"` and within `PlannerCapabilities.enabled_layers`.
2. **Executor Guarantee to Planner / API:**
   - The executor must never silently substitute `0` for missing parameters.
   - The executor must return `verified=False` unless deterministic residual/equivalence checks pass.
   - The executor must preserve `step_id`, `input_equation_ids`, and `output_equation_id` in provenance records.

---

## 4. API / Frontend Integration Contract (Member 2 → Member 3)

When `/api/v1/problems/derive` is wired in a later phase, `DerivationPlan` maps cleanly to JSON:
- `status == "blocked"` → UI displays `blocking_corrections` (with `correction_id`, `affected_record_id`, `reason`) and disables execution.
- `status == "not_implemented"` → UI informs the user that the target is valid in the paper KB but requires deferred layer capabilities (`unimplemented_layers`, e.g. `M2` or `interface`).
- `status == "incomplete"` → UI displays `missing_dependencies`, `missing_inputs`, `missing_assumptions`, and `parameter_issues`.
- `status == "invalid"` → UI displays `rejection_reasons` (e.g., invalid equation ID, cycle).
- `status == "ready"` → UI renders `steps` (with `operation`, `input_equation_ids`, `output_equation_id`, `provenance`) and `is_verified_derivation: false` until executed.
