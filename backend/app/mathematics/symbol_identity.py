"""Mathematical symbol identity preservation integrated with KnowledgeRegistry."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.input_pipeline.expression_parser import (
    BinaryOpNode,
    EqualityNode,
    ExprNode,
    FunctionCallNode,
    PartialDerivativeNode,
    SymbolNode,
    UnaryOpNode,
)
from app.knowledge.registry import KnowledgeRegistry


class SymbolIdentityError(ValueError):
    """Raised when an expression contains unknown or ambiguous symbols."""


@dataclass(frozen=True)
class ResolvedSymbolIdentity:
    """Preserves exact mathematical identity and KB provenance for a symbol instance."""

    raw_token: str
    sympy_name: str
    kb_symbol_id: str
    canonical_symbol: str
    indices: tuple[str, ...]
    primed: bool
    layer: str
    unit: str
    role: str
    assumptions: tuple[str, ...] = field(default_factory=tuple)
    source_equations: tuple[str, ...] = field(default_factory=tuple)
    function_args: tuple[str, ...] = field(default_factory=tuple)


def _normalize_for_registry(node: SymbolNode) -> str:
    """Normalize a SymbolNode into the token format expected by KnowledgeRegistry."""
    if node.is_imaginary:
        return "i_unit"
    prefix = "\\" if node.is_greek else ""
    prime_str = "'" if node.primed else ""
    if node.indices:
        idx_str = "".join(node.indices) if len(node.indices) > 1 and all(len(x) == 1 for x in node.indices) else "_".join(node.indices)
        return f"{prefix}{node.base_name}{prime_str}_{idx_str}"
    return f"{prefix}{node.base_name}{prime_str}"


def make_sympy_symbol_name(node: SymbolNode) -> str:
    """Build a unique, collision-free SymPy identifier preserving indices and prime notation."""
    if node.is_imaginary:
        return "I"
    parts = [node.base_name]
    if node.primed:
        parts.append("prime")
    if node.indices:
        parts.append("_".join(re.sub(r"[^A-Za-z0-9]", "", idx) for idx in node.indices))
    return "_".join(parts)


def _collect_symbol_nodes(
    node: ExprNode,
    syms: list[SymbolNode],
    func_args: dict[str, tuple[str, ...]],
) -> None:
    if isinstance(node, SymbolNode):
        syms.append(node)
    elif isinstance(node, UnaryOpNode):
        _collect_symbol_nodes(node.operand, syms, func_args)
    elif isinstance(node, BinaryOpNode):
        _collect_symbol_nodes(node.left, syms, func_args)
        _collect_symbol_nodes(node.right, syms, func_args)
    elif isinstance(node, EqualityNode):
        _collect_symbol_nodes(node.lhs, syms, func_args)
        _collect_symbol_nodes(node.rhs, syms, func_args)
    elif isinstance(node, FunctionCallNode):
        if node.base_symbol is not None:
            arg_names = tuple(
                a.raw_token for a in node.args if isinstance(a, SymbolNode)
            )
            func_args[make_sympy_symbol_name(node.base_symbol)] = arg_names
            syms.append(node.base_symbol)
        for arg in node.args:
            _collect_symbol_nodes(arg, syms, func_args)
    elif isinstance(node, PartialDerivativeNode):
        _collect_symbol_nodes(node.dependent, syms, func_args)
        for var_sym, _ in node.variables:
            syms.append(var_sym)


def resolve_ast_symbols(
    ast: ExprNode,
    registry: KnowledgeRegistry,
    extra_function_args: dict[str, tuple[str, ...]] | None = None,
) -> dict[str, ResolvedSymbolIdentity]:
    """Resolve all symbols in an AST against KnowledgeRegistry without collapsing components."""
    nodes: list[SymbolNode] = []
    func_args: dict[str, tuple[str, ...]] = dict(extra_function_args or {})
    _collect_symbol_nodes(ast, nodes, func_args)

    identities: dict[str, ResolvedSymbolIdentity] = {}
    for snode in nodes:
        if snode.is_imaginary:
            continue
        sympy_name = make_sympy_symbol_name(snode)
        if sympy_name in identities:
            continue

        lookup_token = _normalize_for_registry(snode)
        res = registry.resolve_symbol_token(lookup_token)
        if res.status == "unknown":
            raise SymbolIdentityError(
                f"Unknown symbol '{snode.raw_token}' (lookup '{lookup_token}'): {res.reason}"
            )
        if res.status == "ambiguous":
            raise SymbolIdentityError(
                f"Ambiguous symbol '{snode.raw_token}': {res.reason}"
            )

        kb_id = res.symbol_ids[0]
        kb_sym = registry.get_symbol(kb_id)
        assert kb_sym is not None
        identities[sympy_name] = ResolvedSymbolIdentity(
            raw_token=snode.raw_token,
            sympy_name=sympy_name,
            kb_symbol_id=kb_id,
            canonical_symbol=kb_sym.canonical_symbol,
            indices=snode.indices,
            primed=snode.primed,
            layer=kb_sym.layer,
            unit=kb_sym.unit,
            role=kb_sym.role,
            source_equations=tuple(kb_sym.equations),
            function_args=func_args.get(sympy_name, ()),
        )
    return identities
