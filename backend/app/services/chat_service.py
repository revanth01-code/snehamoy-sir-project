"""Unified conversational orchestration service for M1 planning and execution."""

from __future__ import annotations

from app.config import Settings
from app.knowledge.registry import KnowledgeRegistry
from app.reasoning.derivation_planner import DerivationPlanner
from app.reasoning.nl_interpreter import DeterministicKBInterpreter, NLInterpreterProtocol
from app.reasoning.plan_models import (
    DerivationPlan,
    DerivationRequest,
    PlanExecutionResult,
    PlannerCapabilities,
    PlanStatus,
    SymbolicExecutorProtocol,
    ValidationResult,
)
from app.schemas.chat import (
    ChatEquationInput,
    ChatRequest,
    ChatResponse,
    PendingExtractionItem,
)
from app.services.attachment_service import load_attachment_metadata
from app.services.conversation_store import ConversationState, ConversationStore, ConversationTurn
from app.services.extraction_service import ExtractionProvider


def _format_plan_message(
    plan: DerivationPlan,
    validation: ValidationResult,
    execution_result: PlanExecutionResult | None,
) -> tuple[str, list[str]]:
    """Build a clear, honest conversational response and clarification questions."""
    questions: list[str] = []
    status = validation.enforced_status

    if status == PlanStatus.INVALID:
        reasons = "; ".join(validation.errors or plan.rejection_reasons)
        return (
            f"I could not build a valid derivation plan for '{plan.target_equation_id}': {reasons}",
            ["Please provide a valid target equation ID from the paper knowledge base."],
        )

    if status == PlanStatus.BLOCKED:
        blockers = ", ".join(
            b.correction_id or b.affected_record_id for b in plan.blocking_corrections
        )
        msg = (
            f"Derivation for {plan.target_equation_id} is blocked by unresolved or "
            f"human-review-required mathematical corrections ({blockers}). "
            "I cannot bypass these corrections."
        )
        return msg, []

    if status == PlanStatus.NOT_IMPLEMENTED:
        layers = ", ".join(plan.unimplemented_layers)
        msg = (
            f"{plan.target_equation_id} is a valid equation in the knowledge base, "
            f"but it requires layer(s) [{layers}] which are not yet enabled in the current "
            "Medium 1 (M1) prototype."
        )
        return msg, []

    if status == PlanStatus.INCOMPLETE:
        if plan.missing_dependencies:
            questions.append(
                "Please supply or confirm the missing prerequisite equations: "
                + ", ".join(plan.missing_dependencies)
            )
        if plan.missing_inputs:
            missing_list = ", ".join(
                f"{m.symbol} ({m.expected_unit})" for m in plan.missing_inputs[:6]
            )
            questions.append(
                f"Please provide values (or mark as symbolic) for required parameters: {missing_list}."
            )
        if plan.missing_assumptions:
            questions.append(
                "Please confirm the required physical assumptions: "
                + "; ".join(plan.missing_assumptions[:4])
            )
        if plan.parameter_issues:
            questions.extend(issue.issue for issue in plan.parameter_issues)
        msg = (
            f"I identified the derivation path to {plan.target_equation_id}, "
            "but I need a few more details before the plan is ready."
        )
        return msg, questions

    # READY
    if execution_result is not None:
        if execution_result.success and execution_result.verified:
            msg = (
                f"Derivation for {plan.target_equation_id} executed and verified across "
                f"{len(plan.steps)} step(s)."
            )
            return msg, []
        if execution_result.success:
            msg = (
                f"Derivation for {plan.target_equation_id} executed across {len(plan.steps)} "
                "step(s), but mathematical verification has not yet passed."
            )
            return msg, []
        err = execution_result.error_message or "unknown error"
        msg = (
            f"Derivation plan for {plan.target_equation_id} is valid, but symbolic execution "
            f"failed: {err}."
        )
        return msg, []

    msg = (
        f"Validated derivation plan for {plan.target_equation_id} is ready ({len(plan.steps)} "
        "steps). Note: This is a validated execution plan, not an executed or mathematically "
        "verified derivation."
    )
    return msg, []


def process_chat_turn(
    request: ChatRequest,
    registry: KnowledgeRegistry,
    settings: Settings,
    conversation_store: ConversationStore,
    extraction_provider: ExtractionProvider,
    nl_interpreter: NLInterpreterProtocol | None = None,
    symbolic_executor: SymbolicExecutorProtocol | None = None,
    capabilities: PlannerCapabilities | None = None,
) -> ChatResponse:
    """Process one conversational turn with multi-turn state, extraction, planning, and validation."""
    state: ConversationState = conversation_store.get_or_create(
        conversation_id=request.conversation_id,
        new_conversation=request.new_conversation,
    )
    if request.message.strip():
        state.turns.append(ConversationTurn(role="user", message=request.message.strip()))

    limitations: list[str] = []
    ocr_status = extraction_provider.provider_name
    executor_status = "ready" if symbolic_executor is not None else "unavailable"

    # 1. Handle user confirmation/rejection of pending extracted equations
    newly_confirmed_eqs: list[ChatEquationInput] = []
    if request.confirm_extraction_ids or request.reject_extraction_ids:
        confirm_set = set(request.confirm_extraction_ids)
        reject_set = set(request.reject_extraction_ids)
        remaining: list[PendingExtractionItem] = []
        for item in state.pending_extractions:
            if item.candidate_id in confirm_set:
                if item.latex not in state.confirmed_equations:
                    state.confirmed_equations.append(item.latex)
                newly_confirmed_eqs.append(
                    ChatEquationInput(
                        input_format="latex",
                        expression=item.latex,
                        source=f"confirmed_extraction:{item.attachment_id}",
                    )
                )
            elif item.candidate_id not in reject_set:
                remaining.append(item)
        state.pending_extractions = remaining

    # 2. Run OCR / vision extraction on newly attached files
    for att_id in request.attachment_ids:
        loaded = load_attachment_metadata(att_id, settings)
        if loaded is None:
            limitations.append(f"Attachment '{att_id}' was not found or has expired.")
            continue
        item, payload_path = loaded
        extraction = extraction_provider.extract(item, payload_path)
        ocr_status = extraction.provider
        if extraction.status == "unavailable":
            limitations.append(extraction.message)
            continue
        if extraction.status == "failed":
            limitations.append(extraction.message)
            continue
        for cand in extraction.candidates:
            if cand.requires_confirmation or cand.ambiguous_symbols or extraction.requires_user_confirmation:
                state.pending_extractions.append(
                    PendingExtractionItem(
                        attachment_id=att_id,
                        candidate_id=cand.candidate_id,
                        latex=cand.latex,
                        confidence=cand.confidence,
                        ambiguous_symbols=list(cand.ambiguous_symbols),
                        warnings=list(cand.warnings),
                        requires_confirmation=True,
                    )
                )
            else:
                if cand.latex not in state.confirmed_equations:
                    state.confirmed_equations.append(cand.latex)
                newly_confirmed_eqs.append(
                    ChatEquationInput(
                        input_format="latex",
                        expression=cand.latex,
                        source=f"extraction:{att_id}",
                    )
                )

    # 3. Interpret natural language & equations using replaceable NL interpreter
    interpreter = nl_interpreter or DeterministicKBInterpreter(
        ai_provider_status=settings.ai_provider
    )
    all_turn_eqs = list(request.equations) + newly_confirmed_eqs
    for eq in request.equations:
        if eq.expression.strip() and eq.expression.strip() not in state.confirmed_equations:
            state.confirmed_equations.append(eq.expression.strip())

    interp = interpreter.interpret(request.message, all_turn_eqs, registry)
    limitations.extend(interp.notes)
    limitations.extend(interp.parse_errors)

    # Merge parameters, assumptions, matched equations, and target into conversation state
    state.parameters.update(interp.extracted_parameters)
    state.parameters.update(request.parameters)

    for asm_id in interp.extracted_assumptions + request.assumptions:
        if asm_id not in state.assumptions:
            state.assumptions.append(asm_id)

    for eq_id in interp.matched_equation_ids:
        if eq_id not in state.confirmed_equation_ids:
            state.confirmed_equation_ids.append(eq_id)

    if request.target_equation_id:
        state.target_equation_id = request.target_equation_id
    elif interp.target_equation_id:
        state.target_equation_id = interp.target_equation_id

    # 4. Require user confirmation if extracted equations are pending review
    if state.pending_extractions:
        msg = (
            "I extracted candidate equation(s) from your attachment. "
            "Please confirm or edit them before I construct a derivation plan."
        )
        state.turns.append(ConversationTurn(role="assistant", message=msg))
        return ChatResponse(
            conversation_id=state.conversation_id,
            turn_index=len(state.turns),
            assistant_message=msg,
            status="needs_confirmation",
            clarification_questions=[
                "Confirm the extracted equation(s) you want to include in the derivation."
            ],
            pending_extractions=list(state.pending_extractions),
            is_verified_derivation=False,
            ai_provider_status=interp.provider_status,
            ocr_provider_status=ocr_status,
            executor_status=executor_status,
            context=state.to_snapshot(),
            limitations=limitations,
        )

    # 5. Ask for target equation if not yet identified
    if not state.target_equation_id:
        msg = (
            "Please specify which target equation you would like to derive "
            "(for example, by equation ID such as PAPER_EQ_006 or equation number such as Eq. (6))."
        )
        if interp.parse_errors:
            msg = f"{interp.parse_errors[0]} {msg}"
        state.turns.append(ConversationTurn(role="assistant", message=msg))
        return ChatResponse(
            conversation_id=state.conversation_id,
            turn_index=len(state.turns),
            assistant_message=msg,
            status="needs_clarification",
            clarification_questions=[
                "Which target equation would you like to derive in Medium 1?"
            ],
            is_verified_derivation=False,
            ai_provider_status=interp.provider_status,
            ocr_provider_status=ocr_status,
            executor_status=executor_status,
            context=state.to_snapshot(),
            limitations=limitations,
        )

    # 6. Run Member 2 DerivationPlanner.plan_and_validate()
    supplied_ids = [
        eid for eid in state.confirmed_equation_ids if eid != state.target_equation_id
    ]
    planner = DerivationPlanner(registry=registry, capabilities=capabilities)
    plan, validation = planner.plan_and_validate(
        DerivationRequest(
            target_equation_id=state.target_equation_id,
            supplied_equation_ids=supplied_ids,
            parameters=state.parameters,
            assumptions=state.assumptions,
        )
    )
    state.last_plan = plan
    state.last_validation = validation

    # 7. Execute ONLY if READY, valid, and symbolic_executor is available
    execution_result: PlanExecutionResult | None = None
    is_verified = False
    if validation.valid and validation.enforced_status == PlanStatus.READY:
        if symbolic_executor is not None:
            execution_result = symbolic_executor.execute_plan(plan, state.parameters)
            is_verified = bool(execution_result.success and execution_result.verified)
        else:
            limitations.append(
                "Symbolic plan execution is not yet wired to Member 1's engine; "
                "returning a validated derivation plan only (not executed or verified)."
            )

    assistant_msg, questions = _format_plan_message(plan, validation, execution_result)
    state.turns.append(ConversationTurn(role="assistant", message=assistant_msg))

    status_map = {
        PlanStatus.INVALID: "invalid",
        PlanStatus.BLOCKED: "blocked",
        PlanStatus.NOT_IMPLEMENTED: "not_implemented",
        PlanStatus.INCOMPLETE: "needs_clarification",
        PlanStatus.READY: (
            "executed_verified"
            if is_verified
            else ("executed_unverified" if execution_result is not None else "ready_plan")
        ),
    }

    return ChatResponse(
        conversation_id=state.conversation_id,
        turn_index=len(state.turns),
        assistant_message=assistant_msg,
        status=status_map[validation.enforced_status],
        clarification_questions=questions,
        pending_extractions=[],
        plan=plan,
        validation=validation,
        execution_result=execution_result,
        is_verified_derivation=is_verified,
        ai_provider_status=interp.provider_status,
        ocr_provider_status=ocr_status,
        executor_status=executor_status,
        context=state.to_snapshot(),
        limitations=limitations,
    )
