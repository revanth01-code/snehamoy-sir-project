"""Typed data models for the structured mathematical knowledge base."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class LayerMetadata(BaseModel):
    id: str
    name: str
    thickness: str
    material_description: str


class ModelConfiguration(BaseModel):
    geometry: str
    number_of_layers: int
    layers: list[LayerMetadata]


class ScopeRules(BaseModel):
    supported_upper_media: list[str] = Field(min_length=1)
    supported_lower_media: list[str] = Field(min_length=1)
    supported_locality: list[str] = Field(min_length=1)
    supported_grading: list[str] = Field(min_length=1)
    out_of_scope_keywords: list[str] = Field(min_length=1)


class PaperMetadata(BaseModel):
    schema_version: str
    paper_id: str
    title: str
    authors: list[str]
    publication_year: int
    journal: str
    volume: str | None = None
    article_number: str | None = None
    doi: str | None = None
    source_pdf: str
    total_pages: int
    extraction_status: str
    physical_problem: str
    model_configuration: ModelConfiguration
    main_mathematical_objective: str
    scope_rules: ScopeRules


class EquationRecord(BaseModel):
    id: str
    original_equation_number: str
    source_page: int
    category: str
    layer: str | None = None
    latex: str
    symbols: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    description: str
    verification_status: str
    source_latex: str | None = None
    computational_latex: str | None = None
    correction_reason: str | None = None
    supporting_equations: list[str] = Field(default_factory=list)
    review_status: str | None = None
    notes: str | None = None


class DispersionMatrixElement(BaseModel):
    row: int
    col: int
    symbol: str
    latex: str
    source_reference: str
    source_page: int
    symbols: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    verification_status: str
    source_latex: str | None = None
    computational_latex: str | None = None
    correction_reason: str | None = None
    supporting_equations: list[str] = Field(default_factory=list)
    review_status: str | None = None
    notes: str | None = None


class DispersionMatrix(BaseModel):
    schema_version: str
    paper_id: str
    equation_id: str
    original_equation_number: str
    dimensions: list[int]
    unknown_vector: list[str]
    elements: list[DispersionMatrixElement]


class SymbolRecord(BaseModel):
    id: str
    canonical_symbol: str
    latex: str
    description: str
    physical_meaning: str = ""
    mathematical_type: str = ""
    unit: str
    layer: str
    role: str
    equations: list[str] = Field(default_factory=list)
    component_patterns: list[str] = Field(default_factory=list)
    restrictions: str | None = None


class AliasRecord(BaseModel):
    canonical_id: str
    aliases: list[str]
    context: str
    source_page: int


class AssumptionRecord(BaseModel):
    id: str
    statement: str
    source: str
    scope: str
    consequence: str
    origin: str


class MaterialRecord(BaseModel):
    schema_version: str
    paper_id: str
    layer_id: str
    material_model: str
    elastic_coefficients: list[str]
    density: dict[str, Any]
    functional_grading: dict[str, Any]
    nonlocal_parameters: list[str]
    constitutive_equations: list[str]
    assumptions: list[str]
    equation_references: list[str]
    notes: str | None = None


class DerivationNode(BaseModel):
    id: str
    stage: str
    depends_on: list[str] = Field(default_factory=list)


class CorrectionEntry(BaseModel):
    issue_id: str
    source_reference: str
    final_status: str
    confidence: str
    proposed_correction: str
    mathematical_analysis: str


class StrainConventionSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    layer: str
    displacement_symbols: list[str] = Field(min_length=1)
    coordinates: list[str] = Field(min_length=1)
    definitions: dict[str, str] = Field(min_length=1)
    source_equation_ids: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    notes: str | None = None


class InertiaOperatorSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    layer: str
    direction: str
    density_symbol: str
    nonlocal_param_symbol: str
    displacement_symbol: str
    coordinates: list[str] = Field(min_length=1)
    time_coordinate: str = "t"
    laplacian_coordinates: list[str] = Field(min_length=1)
    factor: int | float = 1
    nonlocal_sign_by_mode: dict[Literal["paper_faithful", "independent_audit"], Literal[-1, 1]]
    source_equation_ids: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    notes: str | None = None


class NormalizationSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    remove_exponential_factors: bool = True
    remove_positive_power_symbols: list[str] = Field(default_factory=list)
    scalar_divisor_latex: str | None = None
    nonzero_assumptions: list[str] = Field(default_factory=list)
    notes: str | None = None


class BoundaryConditionSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    row_index: int = Field(ge=1)
    kind: Literal["surface_traction", "interface_traction", "displacement_continuity"]
    evaluate_at: dict[str, str] = Field(default_factory=dict)
    expression_by_mode: dict[Literal["paper_faithful", "independent_audit"], str]
    target_equation_id: str
    source_equation_ids: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    normalization: NormalizationSpec = Field(default_factory=NormalizationSpec)
    notes: str | None = None


class DerivationSpecification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str
    paper_id: str
    strain_conventions: dict[str, StrainConventionSpec] = Field(default_factory=dict)
    inertia_specs: dict[str, InertiaOperatorSpec] = Field(default_factory=dict)
    boundary_interface_conditions: list[BoundaryConditionSpec] = Field(default_factory=list)


class KnowledgeBaseBundle(BaseModel):
    paper_metadata: PaperMetadata
    equations: dict[str, EquationRecord]
    dispersion_matrix: DispersionMatrix | None = None
    symbols: dict[str, SymbolRecord]
    aliases: list[AliasRecord]
    assumptions: dict[str, AssumptionRecord]
    materials: dict[str, MaterialRecord]
    derivation_graph: dict[str, DerivationNode]
    corrections: dict[str, CorrectionEntry]
    derivation_spec: DerivationSpecification | None = None
