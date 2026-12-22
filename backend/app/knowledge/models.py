"""Typed data models for the structured mathematical knowledge base."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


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
