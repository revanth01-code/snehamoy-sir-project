"""Validate the structured mathematical knowledge base.

Checks YAML/JSON syntax, JSON Schema structural rules, unique IDs,
symbol/assumption/dependency references, source provenance, verification
statuses, and completeness of the 6x6 dispersion matrix.

Distinguishes between structural validity and mathematical verification:
a structurally valid record with status 'needs_review' or 'unresolved' is
reported explicitly and is NOT treated as mathematically verified.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
import sys
from typing import Any

import yaml

VALID_STATUSES = {"verified", "needs_review", "unresolved"}

EQUATION_FILES = [
    "kinematics.yaml",
    "constitutive_m1.yaml",
    "constitutive_m2.yaml",
    "governing_m1.yaml",
    "governing_m2.yaml",
    "characteristic_equations.yaml",
    "boundary_conditions.yaml",
    "interface_conditions.yaml",
    "special_cases.yaml",
]


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def validate_against_schema(data: Any, schema: dict[str, Any], label: str, errors: list[str]) -> None:
    """Lightweight structural check against a JSON Schema subset."""
    if schema.get("type") == "object":
        if not isinstance(data, dict):
            errors.append(f"{label}: expected object, got {type(data).__name__}")
            return
        for req in schema.get("required", []):
            if req not in data:
                errors.append(f"{label}: missing required field '{req}'")
        props = schema.get("properties", {})
        for key, prop_schema in props.items():
            if key in data:
                validate_against_schema(data[key], prop_schema, f"{label}.{key}", errors)
    elif schema.get("type") == "array":
        if not isinstance(data, list):
            errors.append(f"{label}: expected array, got {type(data).__name__}")
            return
        if "minItems" in schema and len(data) < schema["minItems"]:
            errors.append(f"{label}: expected at least {schema['minItems']} items, got {len(data)}")
        if "maxItems" in schema and len(data) > schema["maxItems"]:
            errors.append(f"{label}: expected at most {schema['maxItems']} items, got {len(data)}")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(data):
                validate_against_schema(item, item_schema, f"{label}[{idx}]", errors)
    elif schema.get("type") == "string":
        if not isinstance(data, str):
            errors.append(f"{label}: expected string, got {type(data).__name__}")
            return
        if "minLength" in schema and len(data) < schema["minLength"]:
            errors.append(f"{label}: string must have minLength {schema['minLength']}")
        if "enum" in schema and data not in schema["enum"]:
            errors.append(f"{label}: '{data}' not in allowed enum {schema['enum']}")
    elif schema.get("type") == "integer":
        if not isinstance(data, int) or isinstance(data, bool):
            errors.append(f"{label}: expected integer, got {type(data).__name__}")
            return
        if "minimum" in schema and data < schema["minimum"]:
            errors.append(f"{label}: {data} < minimum {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            errors.append(f"{label}: {data} > maximum {schema['maximum']}")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    kb = root / "knowledge_base"
    schemas_dir = kb / "schemas"
    errors: list[str] = []

    # 1. Load and validate JSON schemas
    schemas: dict[str, Any] = {}
    for schema_file in schemas_dir.glob("*.json"):
        try:
            schemas[schema_file.name] = load_json(schema_file)
        except Exception as exc:
            errors.append(f"JSON syntax error in {schema_file}: {exc}")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    # 2. Load paper metadata, assumptions, symbols, materials, derivation graph
    try:
        paper_meta = load_yaml(kb / "paper" / "paper_metadata.yaml")
        assumptions_doc = load_yaml(kb / "assumptions" / "assumptions.yaml")
        symbols_doc = load_yaml(kb / "symbols" / "symbols.yaml")
        aliases_doc = load_yaml(kb / "symbols" / "aliases.yaml")
        m1_doc = load_yaml(kb / "materials" / "upper_m1.yaml")
        m2_doc = load_yaml(kb / "materials" / "lower_m2.yaml")
        graph_doc = load_yaml(kb / "dependencies" / "derivation_graph.yaml")
        disp_doc = load_yaml(kb / "equations" / "dispersion_matrix.yaml")
    except Exception as exc:
        print(f"ERROR: YAML syntax/load failure: {exc}", file=sys.stderr)
        return 1

    if not isinstance(paper_meta, dict) or not paper_meta.get("paper_id"):
        errors.append("paper_metadata.yaml: missing paper_id")
    if not isinstance(aliases_doc, dict) or "aliases" not in aliases_doc:
        errors.append("aliases.yaml: missing aliases list")

    validate_against_schema(symbols_doc, schemas["symbol.schema.json"], "symbols.yaml", errors)
    validate_against_schema(m1_doc, schemas["material.schema.json"], "upper_m1.yaml", errors)
    validate_against_schema(m2_doc, schemas["material.schema.json"], "lower_m2.yaml", errors)
    validate_against_schema(disp_doc, schemas["dispersion_matrix.schema.json"], "dispersion_matrix.yaml", errors)

    # 3. Collect assumptions and symbols, checking uniqueness
    assumption_ids: set[str] = set()
    for item in assumptions_doc.get("assumptions", []):
        aid = item.get("id")
        if not aid or aid in assumption_ids:
            errors.append(f"assumptions.yaml: duplicate or missing assumption id '{aid}'")
        else:
            assumption_ids.add(aid)

    symbol_ids: set[str] = set()
    for item in symbols_doc.get("symbols", []):
        sid = item.get("id")
        if not sid or sid in symbol_ids:
            errors.append(f"symbols.yaml: duplicate or missing symbol id '{sid}'")
        else:
            symbol_ids.add(sid)

    # 4. Load all equation files and check uniqueness + schema
    all_equations: dict[str, dict[str, Any]] = {}
    status_counts = {"verified": 0, "needs_review": 0, "unresolved": 0}

    for fname in EQUATION_FILES:
        fpath = kb / "equations" / fname
        try:
            eq_doc = load_yaml(fpath)
        except Exception as exc:
            errors.append(f"YAML syntax error in {fname}: {exc}")
            continue

        validate_against_schema(eq_doc, schemas["equation.schema.json"], fname, errors)
        for eq in eq_doc.get("equations", []):
            eq_id = eq.get("id")
            if not eq_id or eq_id in all_equations:
                errors.append(f"{fname}: duplicate or missing equation id '{eq_id}'")
                continue
            all_equations[eq_id] = eq

            status = eq.get("verification_status")
            if status not in VALID_STATUSES:
                errors.append(f"{fname} ({eq_id}): invalid verification_status '{status}'")
            else:
                status_counts[status] += 1

            if not eq.get("original_equation_number") or not eq.get("source_page"):
                errors.append(f"{fname} ({eq_id}): missing source reference")

    # 5. Cross-reference symbols, assumptions, dependencies, and dual-representation fields
    for eq_id, eq in all_equations.items():
        for sym in eq.get("symbols", []):
            if sym not in symbol_ids:
                errors.append(f"{eq_id}: references unregistered symbol '{sym}'")
        for asm in eq.get("assumptions", []):
            if asm not in assumption_ids:
                errors.append(f"{eq_id}: references unregistered assumption '{asm}'")
        for dep in eq.get("dependencies", []):
            if dep not in all_equations:
                errors.append(f"{eq_id}: missing dependency target '{dep}'")
        if "computational_latex" in eq:
            for req_field in ("source_latex", "correction_reason", "supporting_equations", "review_status"):
                if req_field not in eq:
                    errors.append(f"{eq_id}: has computational_latex but missing '{req_field}'")
            if eq.get("verification_status") == "verified" and eq.get("review_status") == "human_review_required":
                errors.append(f"{eq_id}: cannot be 'verified' while review_status is 'human_review_required'")
            for sup_id in eq.get("supporting_equations", []):
                if sup_id not in all_equations:
                    errors.append(f"{eq_id}: supporting_equations references unknown '{sup_id}'")

    for sym_item in symbols_doc.get("symbols", []):
        for eq_ref in sym_item.get("equations", []):
            if eq_ref not in all_equations:
                errors.append(f"symbols.yaml ({sym_item.get('id')}): references unknown equation '{eq_ref}'")

    for mat_name, mat_doc in [("upper_m1.yaml", m1_doc), ("lower_m2.yaml", m2_doc)]:
        for eq_ref in mat_doc.get("constitutive_equations", []) + mat_doc.get("equation_references", []):
            if eq_ref not in all_equations:
                errors.append(f"{mat_name}: references unknown equation '{eq_ref}'")
        for asm in mat_doc.get("assumptions", []):
            if asm not in assumption_ids:
                errors.append(f"{mat_name}: references unknown assumption '{asm}'")

    # 6. Validate derivation_graph.yaml
    graph_nodes = graph_doc.get("nodes", [])
    graph_ids: set[str] = set()
    for node in graph_nodes:
        nid = node.get("id")
        if nid not in all_equations:
            errors.append(f"derivation_graph.yaml: unknown equation id '{nid}'")
        if nid in graph_ids:
            errors.append(f"derivation_graph.yaml: duplicate node '{nid}'")
        graph_ids.add(nid)
        for dep in node.get("depends_on", []):
            if dep not in all_equations:
                errors.append(f"derivation_graph.yaml ({nid}): missing dependency target '{dep}'")

    # 7. Validate 6x6 dispersion matrix completeness
    disp_positions: set[tuple[int, int]] = set()
    disp_status_counts = {"verified": 0, "needs_review": 0, "unresolved": 0}
    for elem in disp_doc.get("elements", []):
        pos = (elem.get("row"), elem.get("col"))
        if pos in disp_positions:
            errors.append(f"dispersion_matrix.yaml: duplicate matrix position {pos}")
        disp_positions.add(pos)
        for sym in elem.get("symbols", []):
            if sym not in symbol_ids:
                errors.append(f"dispersion_matrix.yaml {pos}: unregistered symbol '{sym}'")
        for dep in elem.get("dependencies", []):
            if dep not in all_equations:
                errors.append(f"dispersion_matrix.yaml {pos}: missing dependency '{dep}'")
        if not elem.get("source_reference") or not elem.get("source_page"):
            errors.append(f"dispersion_matrix.yaml {pos}: missing source reference")
        st = elem.get("verification_status")
        if st not in VALID_STATUSES:
            errors.append(f"dispersion_matrix.yaml {pos}: invalid verification_status '{st}'")
        else:
            disp_status_counts[st] += 1
        if "computational_latex" in elem:
            for req_field in ("source_latex", "correction_reason", "supporting_equations", "review_status"):
                if req_field not in elem:
                    errors.append(f"dispersion_matrix.yaml {pos}: has computational_latex but missing '{req_field}'")
            for sup_id in elem.get("supporting_equations", []):
                if sup_id not in all_equations:
                    errors.append(f"dispersion_matrix.yaml {pos}: supporting_equations references unknown '{sup_id}'")

    expected_positions = {(r, c) for r in range(1, 7) for c in range(1, 7)}
    missing_positions = sorted(expected_positions - disp_positions)
    if missing_positions:
        errors.append(f"dispersion_matrix.yaml: missing matrix elements {missing_positions}")

    # 8. Validate correction_registry.md synchronization against YAML verification statuses
    reg_path = root / "research" / "extraction" / "correction_registry.md"
    if reg_path.exists():
        matrix_by_sym = {e.get("symbol"): e for e in disp_doc.get("elements", [])}
        in_mapping_table = False
        for raw_line in reg_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if line.startswith("## Status Mapping Table"):
                in_mapping_table = True
                continue
            if in_mapping_table and line.startswith("##"):
                break
            if not in_mapping_table or not line.startswith("| `CORR_"):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 7 or not cells[5].lower().startswith("yes"):
                continue
            corr_id = cells[0].strip("`")
            for eq_id in re.findall(r"PAPER_EQ_[0-9A-Z_]+", cells[1]):
                if re.search(rf"{re.escape(eq_id)}`?\s*\(\s*`?verified`?\s*\)", cells[1]):
                    continue
                eq_rec = all_equations.get(eq_id)
                if eq_rec is None:
                    errors.append(f"correction_registry.md ({corr_id}): unknown equation '{eq_id}'")
                elif eq_rec.get("verification_status") == "verified":
                    errors.append(
                        f"correction_registry.md ({corr_id}): {eq_id} requires approval but is 'verified' in YAML"
                    )
            for mat_sym in re.findall(r"Delta_[0-9]+", cells[2]):
                elem_rec = matrix_by_sym.get(mat_sym)
                if elem_rec is None:
                    errors.append(f"correction_registry.md ({corr_id}): unknown matrix element '{mat_sym}'")
                elif elem_rec.get("verification_status") == "verified":
                    errors.append(
                        f"correction_registry.md ({corr_id}): {mat_sym} requires approval but is 'verified' in YAML"
                    )

    # Report
    if errors:
        print(f"STRUCTURAL VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("STRUCTURAL VALIDATION: PASSED (all schemas, references, IDs, and 36 matrix slots valid)")
    print(f"Equations total: {len(all_equations)} -> {status_counts}")
    print(f"Dispersion matrix elements: {len(disp_positions)}/36 -> {disp_status_counts}")
    print(f"Registered symbols: {len(symbol_ids)}")
    print(f"Registered assumptions: {len(assumption_ids)}")
    print(f"Derivation graph nodes: {len(graph_ids)}")
    if status_counts["needs_review"] > 0 or status_counts["unresolved"] > 0 or disp_status_counts["needs_review"] > 0 or disp_status_counts["unresolved"] > 0:
        print("MATHEMATICAL VERIFICATION: PENDING HUMAN REVIEW (items marked 'needs_review' require sign-off before Phase 4 solver implementation)")
    else:
        print("MATHEMATICAL VERIFICATION: ALL ITEMS VERIFIED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
