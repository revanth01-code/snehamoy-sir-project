# SPEC.md --- Research-Paper-Grounded Mathematical AI System

> **Status:** Initial product and engineering specification\
> **Version:** 1.0\
> **Project scope:** One research paper and its mathematical framework\
> **Primary rule:** This document is the source of truth for
> implementation decisions. If code, prompts, or assumptions conflict
> with this document, follow this document and update it explicitly
> before changing scope.

------------------------------------------------------------------------

## 1. Product definition

Build a web application that accepts mathematical equations and
physical/model inputs from an end user, determines whether the problem
belongs to the mathematical framework of the selected research paper,
and---when it does---constructs and solves the supported mathematical
problem using a structured representation of that paper.

The application is **not** a general-purpose mathematics chatbot or
arbitrary equation solver. Its intelligence is bounded by a defined
research domain.

### 1.1 Foundation paper

The initial foundation is:

**"Nonlocal analysis of Rayleigh-type wave propagating in a gradient
layered structure"**, published in *The European Physical Journal Plus*
(2023), volume 138, article 410.

The paper studies Rayleigh-type wave propagation in a layered structure
consisting of:

-   **Upper layer M1:** nonlocal, functionally graded, transversely
    isotropic material.
-   **Lower medium M2:** nonlocal, functionally graded, monoclinic
    substrate.
-   A common interface between the two media.
-   Longitudinal (P-type) and transverse (SV-type) displacement/motion
    components.
-   Dispersion and attenuation behaviour.

The paper is the initial mathematical authority. Do not silently replace
its assumptions, constitutive equations, notation, or derivation with a
different textbook formulation.

### 1.2 Intended users

Researchers, students, and engineers who are working on problems that
can be represented using this paper's Rayleigh-wave layered-medium
framework.

### 1.3 Product outcome

For a supported request, the user should receive:

1.  A clear statement of how the input maps to the paper's model.
2.  The assumptions and known quantities being used.
3.  Missing parameters or ambiguities, if any.
4.  The mathematical formulation and derivation path.
5.  Symbolic or numerical results where computable.
6.  Residuals, consistency checks, and limitations.
7.  Equations in readable mathematical notation and copyable LaTeX.
8.  Graphs when the requested result is naturally visual, such as phase
    velocity or attenuation versus wavenumber.

------------------------------------------------------------------------

## 2. Goals and non-goals

### 2.1 Goals

-   Encode the paper's equations, definitions, assumptions, symbols,
    dependencies, and special cases as structured, machine-readable
    knowledge.
-   Accept equations supplied by users, including equations that are
    modified or derived from the paper.
-   Recognize whether a user problem is directly from, derivable from,
    or mathematically compatible with the paper's framework.
-   Ask for missing values, units, conventions, or assumptions instead
    of inventing them.
-   Use deterministic mathematical software for algebra, matrices,
    determinants, numerical roots, and verification.
-   Use an LLM for interpretation, classification assistance, derivation
    planning, and explanation---not as the authority for numerical
    calculations.
-   Preserve traceability from every generated equation to its source
    equation, transformation, or explicit user input.
-   Validate implementation against equations and special cases in the
    paper.

### 2.2 Explicit non-goals for version 1

-   Solving arbitrary mathematics unrelated to Rayleigh-type waves and
    the paper's framework.
-   Accepting research papers from end users as the normal workflow.
-   Automatically expanding the knowledge base to unrelated research
    domains.
-   Claiming that every modified equation is solvable.
-   Inventing material constants, boundary conditions, initial
    conditions, units, or parameter values.
-   Training or fine-tuning an LLM to memorize the paper as the first
    implementation step.
-   Replacing a mathematical derivation with an unsupported
    LLM-generated answer.
-   Claiming physical validity merely because a numerical solver
    returned a number.
-   Building a multi-paper retrieval platform, paper marketplace, or
    general scientific literature search engine.
-   Implementing user accounts, payments, collaboration, or
    administrative dashboards unless separately approved.

### 2.3 Supported problem categories

A request can be accepted only if it falls into at least one category:

1.  **Direct paper problem:** asks to reproduce, evaluate, explain, or
    solve an equation/result explicitly defined in the paper.
2.  **Paper-derived problem:** modifies a paper equation while retaining
    a derivation path that can be justified from the paper's governing
    equations and assumptions.
3.  **Framework-compatible problem:** uses different numerical values,
    material data, or a mathematically compatible variant while
    retaining the model structure and constitutive assumptions required
    by the paper.
4.  **Special-case problem:** corresponds to a limiting case discussed
    in the paper, including local/nonlocal or gradient/no-gradient cases
    and the classical validation case.

A request outside these categories must be rejected as out of scope,
with a concise explanation of what aspect does not map to the model.

------------------------------------------------------------------------

## 3. Research model and mathematical boundary

### 3.1 Geometry and wave assumptions from the paper

The paper considers a finite upper stratum M1 of thickness H over a
lower monoclinic substrate M2. The common interface is at z = 0 and the
upper surface is at z = -H. The propagation direction is the
y-direction, with the positive z-axis directed downward.

For the Rayleigh-type wave considered in the paper:

-   The displacement in the x-direction is taken as zero for the upper
    transversely isotropic layer.
-   The relevant upper-layer displacement components are in the y and z
    directions.
-   The lower monoclinic medium has displacement components as defined
    by the paper; preserve its notation and assumptions exactly when
    transcribing its equations.
-   The wave solution uses a wavenumber k and wave velocity c, with
    exponential depth dependence and a harmonic travelling-wave factor.
-   The paper also considers a complex wavenumber when analysing
    attenuation.

Do not generalize these assumptions to arbitrary geometries, coordinate
systems, wave types, or material symmetries without a separately derived
and verified extension.

### 3.2 Material and constitutive model

The knowledge base must represent both media separately.

**M1 --- upper transversely isotropic stratum**

-   Nonlocal elastic parameter: epsilon_1.
-   Elastic coefficients: B_ij and the reference coefficients B'\_ij at
    z = 0.
-   Density: rho_1 and reference density rho'\_1.
-   Functional grading: the paper expresses rigidity and density using
    an exponential dependence involving gradient parameter a and depth
    z.
-   Nonlocal stress--strain relations and governing equations must be
    transcribed from the paper.

**M2 --- lower monoclinic substrate**

-   Nonlocal elastic parameter: epsilon_2.
-   Monoclinic elastic coefficients: C_ij, including the relevant
    coupling coefficients.
-   Reference coefficients: C'\_ij at z = 0.
-   Density: rho_2 and reference density rho'\_2.
-   Functional grading: the paper expresses rigidity and density using a
    b\^z dependence; log(b) is used as the associated gradient parameter
    in the analysis.
-   Nonlocal stress--strain relations and governing equations must be
    transcribed from the paper.

**Important:** The paper's notation, tensor symmetry, coefficient
indices, and any special coefficient definitions must be copied
accurately. Do not infer a missing coefficient from a similar-looking
tensor or substitute an isotropic/transversely isotropic formula for a
monoclinic one.

### 3.3 Mathematical chain to encode

The paper's model is not just its final dispersion determinant. The
knowledge base must preserve the derivation chain, including:

1.  Geometry, coordinate directions, and displacement assumptions.
2.  Strain-displacement relations.
3.  Nonlocal constitutive/stress--strain relations for M1 and M2.
4.  Functional grading laws for stiffness and density in each medium.
5.  Equations of motion in M1 and M2.
6.  Assumed wave/displacement solutions.
7.  Characteristic equations and depth parameters/roots.
8.  Relations between displacement amplitudes.
9.  Stress components needed at the free surface and interface.
10. Boundary and interface conditions.
11. The assembled homogeneous linear system.
12. The dispersion relation obtained from the determinant condition.
13. Special-case reductions and classical validation.
14. Numerical evaluation and plotted quantities.

The paper's main dispersion relation is Equation (49), expressed as a 6
× 6 determinant condition, \|Delta_ij\| = 0. It must be represented
using the exact matrix entries and definitions from the paper and its
appendices. **Do not implement Equation (49) from a guessed or
abbreviated matrix.**

The paper gives special cases in Equations (50)--(53), and a classical
Rayleigh-wave validation relation in Equation (54). These are mandatory
regression/validation targets after their expressions have been
transcribed and independently checked.

### 3.4 Special cases to represent

Create explicit, named model configurations for the paper's limiting
cases:

-   Local case: epsilon_1 = epsilon_2 = 0 (paper Equation 50).
-   Gradient-free nonlocal layered structure: a = 0 and log(b) = 0
    (paper Equation 51).
-   Local gradient-free layered structure: a = 0, log(b) = 0, epsilon_1
    = epsilon_2 = 0 (paper Equation 52).
-   Classical isotropic elastic half-space validation case: the paper's
    stated limiting assumptions, leading through Equation 53 to Equation
    54.

Each special case must be a transformation/configuration of the
canonical model, not a separately hardcoded unrelated solver.

### 3.5 Quantities and outputs in the paper

The system should be able to represent and, once the corresponding
numerical procedures are implemented, calculate:

-   Dispersion relation / determinant residual.
-   Phase velocity.
-   Longitudinal and transverse motion branches, where the formulation
    supports their distinction.
-   Attenuation coefficient.
-   Variation with wavenumber.
-   Effects of nonlocal parameters, gradient parameters, and attenuation
    parameter.
-   Local versus nonlocal comparisons.
-   Gradient versus gradient-free comparisons.

The exact definition and extraction of each output must be recorded from
the paper before implementation. Do not infer the attenuation convention
or complex-wavenumber sign convention.

------------------------------------------------------------------------

## 4. User workflow

### 4.1 End-user workflow

1.  User opens the application.
2.  User selects the problem type or describes the task in natural
    language.
3.  User enters or pastes one or more equations using a mathematical
    equation editor or LaTeX input.
4.  User supplies model information: medium/material type, parameters,
    units, boundary/interface conditions, and desired output.
5.  The system parses the input and extracts symbols and relationships.
6.  The system compares the request with the paper knowledge base.
7.  The system returns one of:
    -   **Supported and complete:** proceed to derivation/solution.
    -   **Supported but incomplete:** ask targeted questions for missing
        required information.
    -   **Potentially supported but ambiguous:** explain the ambiguity
        and ask for clarification.
    -   **Unsupported:** explain why the input cannot be mapped to the
        paper's framework.
8.  For a supported request, the reasoning layer creates a derivation
    plan using known equation dependencies.
9.  The mathematical engine performs symbolic/numerical work.
10. The verification layer checks the result.
11. The output layer presents derivation, equations, results, graphs,
    and limitations.

### 4.2 Input modes

Support these input modes:

-   Natural-language description.
-   LaTeX equation input.
-   Plain-text mathematical expressions where parsing is unambiguous.
-   Structured form fields for material and model parameters.
-   Optional pasted system of equations.

A screenshot/OCR equation-input mode is not required for the first
release. Do not claim support for image-to-equation extraction until it
is implemented and tested.

### 4.3 Input fields

The UI and API must support the following conceptual fields. Show fields
conditionally based on the selected problem type; do not force users to
fill irrelevant fields.

**Problem definition** - Problem description. - Equation(s), if
provided. - Requested task: explain, derive, solve symbolically, solve
numerically, compare cases, or plot. - Desired output quantities.

**Model selection** - Upper medium model: paper's transversely isotropic
M1, or a supported special case. - Lower medium model: paper's
monoclinic M2, or a supported special case. - Local/nonlocal
configuration. - Gradient/no-gradient configuration.

**Material data** - Relevant M1 elastic coefficients. - Relevant M2
elastic coefficients. - M1 and M2 reference densities. - Any other
material properties explicitly required by the selected equation path.

**Geometric and wave data** - Layer thickness H. - Wavenumber k or
requested wavenumber range. - Wave velocity c or request to solve for
it. - Coordinate/geometry assumptions where the user is changing a
supported assumption.

**Model parameters** - epsilon_1 and epsilon_2 where applicable. - a for
M1 grading. - b or log(b) for M2 grading, following the paper's
convention. - Attenuation/complex-wavenumber parameters where
applicable.

**Conditions** - Free-surface condition. - Interface continuity/traction
conditions as defined in the paper. - Any user-specified modified
condition, which must be checked for framework compatibility.

**Numerical settings** - Requested precision/tolerance. - Initial
guesses or search interval when required by the numerical method. -
Sampling range and number of points for plots. - Solver limits, if
exposed to users.

Do not make all fields mandatory globally. Required fields must be
determined from the dependency graph for the selected derivation path.

### 4.4 Missing information behaviour

When a required value or definition is absent:

-   Do not substitute zero.
-   Do not use a typical literature value without explicit user
    approval.
-   Do not silently assume a unit.
-   Do not choose a boundary condition merely because it is common.
-   Do not infer whether a symbol is dimensional or dimensionless if the
    paper/input does not establish it.
-   Return a list of the missing items and why each is needed.
-   Ask the smallest useful set of questions at a time.
-   Allow the user to explicitly mark a parameter as symbolic/unknown
    when symbolic derivation can continue.

If a parameter is not required for the chosen calculation, do not ask
for it.

------------------------------------------------------------------------

## 5. Scope classification and refusal rules

Every user request must pass through a scope gate before any solver
runs.

### 5.1 Classification labels

Use these internal labels:

-   `DIRECT_PAPER`: exact equation/problem from the paper.
-   `PAPER_DERIVED`: a justified transformation or derivation from paper
    equations.
-   `FRAMEWORK_COMPATIBLE`: same mathematical structure with
    user-supplied data.
-   `SPECIAL_CASE`: one of the explicitly supported limiting cases.
-   `AMBIGUOUS`: insufficient information to classify confidently.
-   `OUT_OF_SCOPE`: unrelated model, unsupported material symmetry,
    incompatible geometry, or unrelated mathematics.

### 5.2 Compatibility checks

Check at least:

-   Is the problem about Rayleigh-type surface-wave propagation in the
    paper's layered-medium setting?
-   Are the medium types compatible with M1 and M2?
-   Are coordinate directions and displacement assumptions compatible?
-   Are constitutive relations available for the requested material
    model?
-   Are the requested boundary/interface conditions represented?
-   Can the supplied equation be connected to one or more registered
    paper equations?
-   Are all symbols defined or explicitly supplied?
-   Are units and dimensions consistent where dimensional analysis is
    possible?
-   Does the requested output have a defined computational path?

A matching symbol name alone is not sufficient evidence of
compatibility.

### 5.3 Unsupported request response

When out of scope, return:

-   Classification: unsupported.
-   The exact incompatibility (e.g. unrelated PDE, unsupported geometry,
    different material symmetry, missing constitutive model).
-   Which paper assumptions would need to change.
-   Whether the problem could become supported by reformulating it
    within the paper's framework.

Do not attempt to solve the unsupported problem anyway.

------------------------------------------------------------------------

## 6. System architecture

Use a modular architecture with a strict separation between paper
knowledge, AI reasoning, deterministic mathematics, verification, and
presentation.

``` text
                 ┌─────────────────────────────┐
                 │       React Frontend        │
                 │ equation editor + inputs    │
                 │ derivation + plots + results│
                 └──────────────┬──────────────┘
                                │ REST API
                 ┌──────────────▼──────────────┐
                 │       FastAPI Backend       │
                 │ request validation/session  │
                 └──────────────┬──────────────┘
                                │
             ┌──────────────────▼──────────────────┐
             │       Input & Scope Pipeline        │
             │ parse → symbols → classify → check  │
             └──────────────────┬──────────────────┘
                                │
        ┌───────────────────────▼───────────────────────┐
        │             Reasoning / Planning              │
        │ LLM-assisted interpretation + dependency plan │
        │ no unverified numeric computation             │
        └───────────────┬───────────────────┬───────────┘
                        │                   │
          ┌─────────────▼──────────┐  ┌─────▼──────────────┐
          │   Paper Knowledge Base│  │ Deterministic Math │
          │ equations, symbols,    │  │ SymPy / NumPy /    │
          │ assumptions, sources, │  │ SciPy / solvers    │
          │ dependencies, cases   │  │                    │
          └─────────────┬──────────┘  └─────┬──────────────┘
                        │                   │
                        └─────────┬─────────┘
                                  ▼
                       ┌────────────────────┐
                       │ Verification Layer │
                       │ residuals, units,  │
                       │ limits, regression │
                       └──────────┬─────────┘
                                  ▼
                       ┌────────────────────┐
                       │ Output / Reporting │
                       │ LaTeX, steps, plots│
                       └────────────────────┘
```

### 6.1 Frontend

**Technology:** React + TypeScript.

Responsibilities: - Present a clean, responsive interface. - Collect
equations and structured model data. - Provide an equation editor. -
Display missing-input questions and scope decisions. - Display
derivation steps, source equation references, numerical results,
validation status, and plots. - Keep user-provided values visible and
editable. - Never fabricate a result while a backend operation is
pending or failed.

Suggested libraries: - MathLive for equation input. - KaTeX for
rendering mathematical output. - A charting library such as Plotly or
Recharts for plots. Select one after validating complex scientific
plotting needs.

### 6.2 Backend

**Technology:** Python + FastAPI.

Responsibilities: - Validate API payloads. - Coordinate the processing
pipeline. - Load the paper knowledge base. - Call the reasoning and math
modules. - Persist sessions/results only if persistence is enabled. -
Return structured, traceable results. - Handle errors without exposing
stack traces to the UI.

### 6.3 Reasoning layer

Use an LLM as a bounded assistant for: - Interpreting natural-language
requests. - Suggesting equation matches from the registered knowledge
base. - Explaining symbols and assumptions. - Proposing a derivation
plan from known dependencies. - Converting a validated derivation into
readable explanations.

The LLM must not: - Invent paper equations or matrix entries. - Invent
material values or conditions. - Declare an unsupported equation
compatible without evidence. - Perform the authoritative numerical
calculation by free-form text generation. - Claim a result is verified
unless the verification module actually ran.

Model provider and model identifier must be configurable. Qwen Math may
be evaluated as a candidate, but do not hardwire the entire architecture
to one model. If no model API/key is configured, the deterministic parts
of the application must still run where possible, and the UI/API must
report the unavailable AI capability clearly.

### 6.4 Deterministic mathematics layer

Use: - **SymPy:** symbolic expressions, differentiation, substitution,
simplification, equation systems, symbolic matrices, determinants. -
**NumPy:** numerical arrays and linear algebra. - **SciPy:** numerical
root finding, nonlinear solving, and scientific computation.

The math layer owns actual calculations. Every solver function must
declare: - Inputs and units/conventions expected. - Mathematical
method. - Output type. - Tolerance/convergence settings. - Failure
modes. - Verification method.

### 6.5 Knowledge base

Version 1 should use structured files (JSON/YAML/Python data with schema
validation) rather than a vector database.

The knowledge base must be searchable by stable IDs and metadata. A
vector database is not required for one paper with a finite equation
set. Do not add Qdrant or another vector database unless a demonstrated
retrieval problem justifies it.

### 6.6 Database

PostgreSQL is optional for the first local prototype. Do not make the
application depend on a database merely to load static paper equations.

If persistence is implemented, store: - User/session identifiers using
non-sensitive generated IDs. - Submitted problem definitions. -
User-supplied parameter values and units. - Scope classification. -
Derivation plan and equation IDs. - Solver configuration. - Results and
verification metadata. - Creation timestamps and software/knowledge-base
version.

Do not store API keys in the database as plaintext. Do not store more
user data than the feature requires.

------------------------------------------------------------------------

## 7. Knowledge-base specification

The paper must be converted into a structured, version-controlled
knowledge base before advanced reasoning is implemented.

### 7.1 Required knowledge-base entities

**Paper metadata** - Stable paper ID. - Full title. - Publication
details. - Local source filename. - Version/hash of the source PDF. -
Extraction status and reviewer status.

**Equation record** - Stable equation ID, e.g. `PAPER_EQ_003`. - Paper
equation number. - Page number. - Exact LaTeX expression. - Parsed
symbolic representation, where possible. - Description/purpose. -
Equation category (constitutive, kinematic, governing, characteristic,
boundary, interface, dispersion, special case, validation). - Symbols
used. - Preconditions/assumptions. - Dependencies (equation IDs). -
Derived-from equation IDs. - Notes on ambiguous typography or OCR. -
Verification status. - Reviewer sign-off.

**Symbol record** - Canonical symbol ID. - Display notation. -
Description. - Medium/region. - Physical dimension and unit, only when
confirmed. - Domain/constraints, only when confirmed. - Whether it is an
input, derived variable, root, or output. - Equations in which it
appears. - Synonyms/alternate notation used by the paper. - Source
page/equation.

**Assumption record** - Stable ID. - Exact statement. - Scope
affected. - Source page/equation. - Whether mandatory or optional. -
Which calculations rely on it.

**Material model record** - M1 or M2 identifier. - Symmetry/model
type. - Constitutive equation IDs. - Material coefficient symbols. -
Grading law. - Density law. - Nonlocal parameter. - Required user
inputs. - Supported special cases.

**Boundary/interface condition record** - Stable ID. - Physical
location. - Mathematical expression. - Required variables. - Source
page/equation. - Applicable model configurations.

**Derivation/dependency record** - Input equation IDs. - Output equation
ID. - Ordered operations/transformations. - Conditions required. -
Whether the derivation is directly in the paper or newly implemented. -
Verification tests.

**Special-case record** - Name. - Parameter restrictions. - Parent
equation/model. - Resulting equation ID. - Source equation numbers. -
Regression test ID.

### 7.2 Equation transcription policy

-   Transcribe equations from the PDF, not from memory or a language
    model's guess.
-   Preserve primes, subscripts, superscripts, indices, signs, complex
    factors, exponents, and grouping.
-   Preserve the paper's original notation; add normalized aliases
    separately.
-   Every equation must include page and equation-number provenance.
-   If OCR and the visual equation disagree, the visual source must be
    checked.
-   Mark uncertain expressions as `needs_review`; do not use them in
    production calculations.
-   Have a human review high-impact expressions, especially governing
    equations, boundary conditions, Appendix coefficients, and the 6×6
    dispersion matrix.
-   Keep the original PDF unchanged in the repository.
-   Store transcription corrections in version control with a note
    explaining the source.

### 7.3 Knowledge-base validation

The knowledge base is not considered complete until: - All equations
required for the supported workflow are transcribed. - Every symbol used
by those equations has a definition or is explicitly marked
unresolved. - Every dependency points to a valid equation/record. - All
boundary/interface conditions used by the determinant are present. - All
matrix entries in the dispersion relation are accounted for. -
Special-case equations are connected to the canonical model. - Paper
examples/plots selected for validation have reproducible inputs, where
the paper supplies them. - No unreviewed equation is silently treated as
verified.

------------------------------------------------------------------------

## 8. Mathematical execution pipeline

Implement this pipeline as explicit backend stages. Each stage returns
structured data and a status; do not bury the whole process inside one
LLM prompt.

### Stage 1 --- Request normalization

-   Accept user request.
-   Normalize whitespace and mathematical input format.
-   Preserve the raw user input.
-   Convert supported expressions into an internal representation.
-   Record input provenance: user-supplied, paper-sourced, or
    system-derived.

### Stage 2 --- Equation parsing

-   Parse LaTeX/plain expressions into a safe symbolic representation.
-   Identify equality/inequality, derivatives, integrals, matrices,
    determinants, complex values, and indexed symbols where supported.
-   Reject malformed or unsupported syntax with a useful message.
-   Never execute arbitrary Python supplied by a user.
-   Do not use `eval` to parse mathematical expressions.

### Stage 3 --- Symbol extraction and resolution

For every symbol: - Resolve against the paper symbol registry. -
Identify aliases and notation variants. - Determine whether it is known,
user-supplied, derived, or unresolved. - Detect symbol collisions (same
symbol used for different meanings). - Ask for clarification if meaning
cannot be resolved safely.

### Stage 4 --- Scope and compatibility classification

-   Compare equation structure and model description to the knowledge
    base.
-   Find candidate paper equations and dependency paths.
-   Evaluate geometry, medium symmetry, constitutive model, and
    conditions.
-   Assign a classification label from Section 5.
-   Provide evidence for the classification.
-   Stop before solver execution if out of scope or materially
    ambiguous.

### Stage 5 --- Dependency and completeness analysis

-   Build a directed dependency graph for the selected output.
-   Determine required variables and conditions.
-   Separate known values, symbolic unknowns, derived quantities, and
    missing inputs.
-   Detect circular or unsatisfied dependencies.
-   Ask the user for missing required inputs.
-   Permit symbolic variables only when the selected method supports
    them.

### Stage 6 --- Derivation planning

Produce a machine-readable plan: - Ordered equation IDs. - Input/output
symbols for each step. - Transformation to perform. - Required
conditions. - Expected output representation. - Verification checks.

The plan must use only registered equations and explicitly identified
user equations. If a new transformation is required, it must be
represented as a named, testable operation rather than an undocumented
LLM leap.

### Stage 7 --- Symbolic computation

-   Build SymPy expressions from validated equation records.
-   Apply substitutions only from explicit inputs or approved derivation
    steps.
-   Simplify/transform expressions using deterministic functions.
-   Preserve intermediate expressions.
-   Track source and operation metadata for each result.
-   Avoid uncontrolled expansion that causes excessive expression
    growth.

### Stage 8 --- Numerical computation

Where required: - Convert validated symbolic expressions to numerical
functions. - Check parameter domains and input finiteness. - Use
explicitly selected root-finding or matrix methods. - Record initial
guesses/brackets, tolerances, convergence status, and solver messages. -
Handle multiple roots/branches where relevant. - Do not report a failed
or unconverged value as a valid result. - For determinant/root problems,
use numerically appropriate methods and monitor conditioning; do not
assume a determinant value alone is numerically stable for all cases.

### Stage 9 --- Verification

Run the checks relevant to the calculation: - Expression equivalence
where possible. - Substitution residual. - Matrix/determinant
residual. - Dimensional consistency where units are known. -
Parameter/domain checks. - Limiting/special-case checks. - Numerical
convergence and conditioning checks. - Reproduction of paper validation
cases where input data are available.

Verification must report `passed`, `failed`, `warning`, or
`not_applicable`. Never label a result verified when required checks
were skipped.

### Stage 10 --- Result generation

Return: - Classification. - Input summary. - Assumptions. - Missing
inputs (none if complete). - Equation provenance. - Derivation steps. -
Symbolic result, if available. - Numerical result, if requested and
converged. - Verification details. - Graph data and plot metadata, if
applicable. - Limitations and next required action.

------------------------------------------------------------------------

## 9. API contracts

Use versioned REST endpoints under `/api/v1`.

### 9.1 Required endpoints

  -------------------------------------------------------------------------------
  Method                  Endpoint                        Purpose
  ----------------------- ------------------------------- -----------------------
  GET                     `/api/v1/health`                Service health and
                                                          version

  GET                     `/api/v1/model-info`            Describe supported
                                                          paper model and
                                                          capabilities

  GET                     `/api/v1/knowledge/equations`   List/search registered
                                                          equations

  GET                     `/api/v1/knowledge/symbols`     List/search symbols

  POST                    `/api/v1/problems/analyze`      Parse, classify, and
                                                          check completeness

  POST                    `/api/v1/problems/derive`       Create a derivation
                                                          plan and symbolic
                                                          derivation

  POST                    `/api/v1/problems/solve`        Execute supported
                                                          numerical/symbolic
                                                          solve

  POST                    `/api/v1/problems/validate`     Run validation checks

  GET                     `/api/v1/results/{result_id}`   Retrieve a persisted
                                                          result, if persistence
                                                          is enabled
  -------------------------------------------------------------------------------

### 9.2 Request contract (conceptual)

``` json
{
  "problem": {
    "description": "User's description",
    "equations": [
      {
        "input_format": "latex",
        "expression": "user supplied equation"
      }
    ],
    "task": "solve",
    "requested_outputs": ["phase_velocity"]
  },
  "model": {
    "upper_medium": "transversely_isotropic",
    "lower_medium": "monoclinic",
    "locality": "nonlocal",
    "grading": "graded"
  },
  "parameters": {
    "H": {"value": null, "unit": null},
    "epsilon_1": {"value": null, "unit": null},
    "epsilon_2": {"value": null, "unit": null},
    "a": {"value": null, "unit": null},
    "log_b": {"value": null, "unit": null},
    "k": {"value": null, "unit": null}
  },
  "conditions": [],
  "numerics": {
    "tolerance": null,
    "initial_guess": null,
    "range": null
  }
}
```

This is an illustrative shape, not a list of mandatory fields or default
values. The implementation must use typed schemas and conditional
validation. `null` means not supplied; it must never be silently
converted to zero.

### 9.3 Response contract (conceptual)

``` json
{
  "request_id": "generated-id",
  "status": "needs_input",
  "classification": "FRAMEWORK_COMPATIBLE",
  "compatibility": {
    "supported": true,
    "evidence_equation_ids": ["PAPER_EQ_049"]
  },
  "missing_inputs": [
    {
      "symbol": "k",
      "reason": "Required by the selected numerical evaluation path"
    }
  ],
  "assumptions": [],
  "derivation": [],
  "results": [],
  "verification": [],
  "limitations": []
}
```

Use a documented status enum such as: - `accepted` - `needs_input` -
`ambiguous` - `unsupported` - `running` - `completed` - `failed`

Never return fabricated placeholder numeric results.

------------------------------------------------------------------------

## 10. Error handling and reliability

Define typed errors for: - Invalid request schema. - Invalid/malformed
equation. - Unsupported mathematical syntax. - Unknown or ambiguous
symbol. - Out-of-scope model. - Missing required parameter. -
Incompatible units/dimensions. - Missing knowledge-base equation. -
Unreviewed equation. - Symbolic computation failure. - Numerical
non-convergence. - Ill-conditioned system. - LLM/provider unavailable. -
Internal service failure.

Every error shown to the user must state: 1. What failed. 2. Which
input/equation caused it, if known. 3. Whether the user can correct it.
4. What the system did and did not calculate.

Log technical details on the backend, but do not expose secrets, API
keys, file paths, or stack traces to end users.

------------------------------------------------------------------------

## 11. Security and safe execution

-   Treat all user input as untrusted.
-   Never execute user-provided Python, shell commands, or arbitrary
    code.
-   Use safe mathematical parsers and whitelisted symbolic operations.
-   Apply request-size, expression-complexity, and computation-time
    limits.
-   Validate uploaded content if upload features are ever added; uploads
    are not part of the initial end-user workflow.
-   Keep secrets in environment variables or a secret manager.
-   Never commit `.env` files or API keys.
-   Configure CORS for known frontend origins.
-   Add rate limiting before public deployment.
-   Sanitize rendered text and never inject untrusted HTML.
-   Ensure numerical jobs can be cancelled or timed out.
-   Avoid storing personal data unless required.

------------------------------------------------------------------------

## 12. Testing and acceptance criteria

### 12.1 Unit tests

Test: - Equation parsing. - Symbol extraction and alias resolution. -
Unit/dimension checks. - Equation registry integrity. - Dependency graph
construction. - Scope classification. - Missing-input detection. -
Symbolic transformations. - Matrix assembly. - Determinant/residual
calculation. - Numerical root solving. - Result serialization.

### 12.2 Knowledge-base tests

-   Every equation ID is unique.
-   Every referenced symbol exists or is explicitly unresolved.
-   Every dependency equation ID exists.
-   Every equation has source provenance.
-   No `needs_review` equation is available to production solver paths.
-   The canonical dispersion matrix has exactly the expected dimensions
    and all entries defined.
-   Special-case restrictions produce the intended registered equations.

### 12.3 Mathematical regression tests

At minimum: - Reproduce the paper's M1 and M2 constitutive/govening
equation representations after transcription. - Reproduce the
characteristic equations and roots/relations used by the paper. -
Reproduce the boundary/interface equation system. - Reproduce Equation
(49) as a 6×6 determinant with the exact paper-defined entries. - Verify
Equation (50) under epsilon_1 = epsilon_2 = 0. - Verify Equation (51)
under a = 0 and log(b) = 0. - Verify Equation (52) under a = 0, log(b) =
0, epsilon_1 = epsilon_2 = 0. - Verify the classical limiting reduction
through Equations (53) and (54). - Where numerical values and plots can
be recovered reliably from the paper, compare computed curves/results
with the published figures and document tolerances.

Do not invent reference values when the paper does not provide them. A
regression test without known expected values must be labelled a
structural/property test, not a numerical reproduction test.

### 12.4 Acceptance criteria for version 1

The application is ready for a first release only when:

-   A user can submit a supported equation/problem through the UI.
-   The backend can parse and classify the request.
-   The system can identify missing required inputs and ask for them.
-   The system rejects clearly unrelated problems.
-   The knowledge base contains reviewed equations and symbol
    definitions for the implemented path.
-   The derivation plan is traceable to equation IDs.
-   The deterministic engine performs the implemented symbolic/numerical
    calculation.
-   The output clearly distinguishes symbolic results, numerical
    results, assumptions, and verification.
-   The special-case tests implemented for the delivered solver pass.
-   The UI does not show fabricated values on errors or incomplete
    requests.

------------------------------------------------------------------------

## 13. Repository and directory architecture

Use a monorepo. Keep the research source and curated knowledge base
separate from application code.

``` text
rayleigh-wave-ai/
│
├── SPEC.md
├── README.md
├── .gitignore
├── .env.example
│
├── research/
│   ├── source/
│   │   └── foundation_paper.pdf
│   ├── extraction/
│   │   ├── equation_transcriptions/
│   │   ├── page_notes/
│   │   └── review_log.md
│   └── validation/
│       ├── paper_examples/
│       └── published_figure_checks/
│
├── knowledge_base/
│   ├── paper/
│   │   └── paper_metadata.yaml
│   ├── equations/
│   │   ├── kinematics.yaml
│   │   ├── constitutive_m1.yaml
│   │   ├── constitutive_m2.yaml
│   │   ├── governing_m1.yaml
│   │   ├── governing_m2.yaml
│   │   ├── characteristic_equations.yaml
│   │   ├── boundary_conditions.yaml
│   │   ├── interface_conditions.yaml
│   │   ├── dispersion_matrix.yaml
│   │   └── special_cases.yaml
│   ├── symbols/
│   │   ├── symbols.yaml
│   │   └── aliases.yaml
│   ├── assumptions/
│   │   └── assumptions.yaml
│   ├── materials/
│   │   ├── upper_m1.yaml
│   │   └── lower_m2.yaml
│   ├── dependencies/
│   │   └── derivation_graph.yaml
│   └── schemas/
│       ├── equation.schema.json
│       ├── symbol.schema.json
│       └── material.schema.json
│
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── api/
│   │   │   ├── health.py
│   │   │   ├── model_info.py
│   │   │   ├── knowledge.py
│   │   │   └── problems.py
│   │   ├── schemas/
│   │   │   ├── requests.py
│   │   │   ├── responses.py
│   │   │   └── common.py
│   │   ├── input_pipeline/
│   │   │   ├── normalizer.py
│   │   │   ├── latex_parser.py
│   │   │   ├── expression_parser.py
│   │   │   ├── symbol_extractor.py
│   │   │   └── input_validator.py
│   │   ├── scope/
│   │   │   ├── classifier.py
│   │   │   ├── compatibility_checker.py
│   │   │   └── evidence_builder.py
│   │   ├── knowledge/
│   │   │   ├── loader.py
│   │   │   ├── registry.py
│   │   │   ├── equation_repository.py
│   │   │   ├── symbol_repository.py
│   │   │   └── dependency_graph.py
│   │   ├── reasoning/
│   │   │   ├── llm_client.py
│   │   │   ├── prompt_templates.py
│   │   │   ├── equation_matcher.py
│   │   │   ├── derivation_planner.py
│   │   │   └── explanation_builder.py
│   │   ├── mathematics/
│   │   │   ├── expression_builder.py
│   │   │   ├── symbolic_engine.py
│   │   │   ├── transformations.py
│   │   │   ├── matrix_builder.py
│   │   │   ├── determinant_engine.py
│   │   │   ├── root_finding.py
│   │   │   └── numerical_engine.py
│   │   ├── verification/
│   │   │   ├── residual_checks.py
│   │   │   ├── dimensional_analysis.py
│   │   │   ├── limiting_case_checks.py
│   │   │   ├── convergence_checks.py
│   │   │   └── verification_runner.py
│   │   ├── output/
│   │   │   ├── latex_renderer.py
│   │   │   ├── derivation_serializer.py
│   │   │   ├── result_serializer.py
│   │   │   └── plot_data_builder.py
│   │   └── services/
│   │       ├── analyze_service.py
│   │       ├── derive_service.py
│   │       └── solve_service.py
│   │
│   └── tests/
│       ├── unit/
│       ├── integration/
│       ├── knowledge_base/
│       └── regression/
│
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   └── src/
│       ├── app/
│       ├── pages/
│       ├── components/
│       │   ├── equation_editor/
│       │   ├── parameter_form/
│       │   ├── scope_status/
│       │   ├── derivation_viewer/
│       │   ├── result_panel/
│       │   └── plot_viewer/
│       ├── services/
│       │   └── api_client.ts
│       ├── types/
│       └── utils/
│
├── docs/
│   ├── architecture.md
│   ├── mathematical_workflow.md
│   ├── knowledge_base_guide.md
│   ├── api_contracts.md
│   └── decisions/
│
└── scripts/
    ├── validate_knowledge_base.py
    └── run_regression_tests.py
```

### 13.1 Directory rules

-   `research/source/` stores the original paper. Never modify it.
-   `research/extraction/` stores human-readable extraction notes and
    review history.
-   `knowledge_base/` contains the canonical machine-readable
    mathematical definitions.
-   `backend/` contains application logic only; do not duplicate
    equation definitions as scattered Python constants.
-   `frontend/` contains UI logic only; no authoritative mathematical
    calculations.
-   `docs/` records design decisions and developer-facing explanations.
-   `scripts/` contains repeatable maintenance and validation commands.
-   Tests must not rely on undocumented local files or hidden
    environment state.

------------------------------------------------------------------------

## 14. Technology decisions

  -----------------------------------------------------------------------
  Area                    Initial choice          Rule
  ----------------------- ----------------------- -----------------------
  Frontend                React + TypeScript      Keep components modular
                                                  and typed

  Equation input          MathLive                Store LaTeX and
                                                  normalized expression
                                                  separately

  Equation display        KaTeX                   Render
                                                  trusted/generated LaTeX
                                                  safely

  Backend                 Python + FastAPI        Typed request/response
                                                  schemas

  Symbolic mathematics    SymPy                   Authoritative symbolic
                                                  computation

  Numerical arrays        NumPy                   Numerical data and
                                                  linear algebra

  Scientific solvers      SciPy                   Root finding and
                                                  numerical methods

  LLM                     Configurable provider;  Advisory reasoning,
                          evaluate Qwen Math      never sole solver

  Knowledge base          YAML/JSON + schema      No vector database
                          validation              initially

  Persistence             PostgreSQL, optional in Add only for real
                          prototype               persistence needs

  Testing                 pytest + frontend test  Unit, integration,
                          framework               regression tests

  Deployment              Configurable            Keep local development
                                                  simple first
  -----------------------------------------------------------------------

Do not introduce microservices, Kubernetes, a message broker, vector
database, fine-tuning pipeline, or complex cloud infrastructure for the
first working version unless a demonstrated requirement appears.

------------------------------------------------------------------------

## 15. Development plan and implementation gates

Build in phases. Do not start all modules simultaneously.

### Phase 0 --- Inspect and establish project

-   Inspect the existing repository before creating or modifying files.
-   Identify existing framework, package manager, environment, and
    working features.
-   Preserve existing working code.
-   Create/confirm this `SPEC.md` at repository root.
-   Create a concise implementation checklist.
-   Do not overwrite existing files without inspecting them.

**Exit gate:** repository state and planned changes are documented.

### Phase 1 --- Paper analysis and equation inventory

-   Read the full foundation paper.
-   Inventory all equations, symbols, assumptions, material models,
    boundary/interface conditions, special cases, appendices, and
    numerical definitions.
-   Transcribe required equations with source locations.
-   Mark ambiguous or unreadable expressions.
-   Have a human review critical equations.

**Exit gate:** reviewed equation inventory and symbol glossary exist. No
solver implementation is based on unreviewed critical equations.

### Phase 2 --- Structured knowledge base

-   Define schemas.
-   Populate paper metadata, equations, symbols, assumptions, materials,
    conditions, and dependencies.
-   Build a registry/loader.
-   Add integrity validation.

**Exit gate:** knowledge base loads and passes schema/reference tests.

### Phase 3 --- Input and scope pipeline

-   Implement request schemas.
-   Implement safe LaTeX/expression parsing.
-   Implement symbol extraction and resolution.
-   Implement scope classification and compatibility checks.
-   Implement missing-input analysis.

**Exit gate:** supported, incomplete, ambiguous, and unsupported test
requests receive correct distinct statuses.

### Phase 4 --- Deterministic mathematical engine

-   Implement equation-to-SymPy conversion.
-   Implement required symbolic transformations.
-   Implement characteristic equation and root handling.
-   Implement matrix assembly and determinant calculation from
    registered entries.
-   Implement numerical solve paths.
-   Preserve intermediate steps and metadata.

**Exit gate:** mathematical unit tests and first paper-based regression
tests pass.

### Phase 5 --- Verification and result model

-   Implement residual checks.
-   Implement dimensional checks where possible.
-   Implement limiting-case checks.
-   Implement numerical convergence/conditioning reporting.
-   Implement result serialization.

**Exit gate:** every result states what was checked and what was not
checked.

### Phase 6 --- LLM reasoning integration

-   Add configurable LLM client.
-   Add prompts constrained to the knowledge base.
-   Use structured outputs for classification suggestions and derivation
    plans.
-   Validate all LLM-referenced equation IDs and symbols against the
    registry.
-   Ensure deterministic modules reject invalid plans.
-   Add provider failure handling.

**Exit gate:** disabling the LLM does not break deterministic supported
calculations; LLM output cannot bypass validation.

### Phase 7 --- Frontend integration

-   Build problem entry page.
-   Add equation editor.
-   Add conditional parameter forms.
-   Add missing-input interaction.
-   Add scope/compatibility feedback.
-   Add derivation, result, verification, and plot views.

**Exit gate:** end-to-end supported and unsupported flows work.

### Phase 8 --- Validation and release

-   Run full test suite.
-   Compare implemented special cases to the paper.
-   Test malformed, incomplete, ambiguous, and unsupported inputs.
-   Review security and error handling.
-   Document limitations and setup.

**Exit gate:** all version-1 acceptance criteria in Section 12.4 pass.

------------------------------------------------------------------------

## 16. Antigravity / coding-agent operating instructions

These instructions apply whenever an AI coding agent (including
Antigravity) works in this repository.

### 16.1 Before making changes

1.  Read this entire `SPEC.md`.
2.  Inspect the current repository and relevant files.
3.  Read the relevant knowledge-base records and tests before changing
    mathematical code.
4.  Identify the exact feature and acceptance criteria being
    implemented.
5.  Explain the files that will be created/modified.
6.  Do not assume the repository is empty.

### 16.2 During implementation

-   Treat this specification as the project contract.
-   Work in small, reviewable phases.
-   Do not generate the entire project in one uncontrolled operation.
-   Do not create duplicate modules or competing implementations.
-   Do not hardcode sample material values, fake results, fake solver
    outputs, or unapproved assumptions.
-   Use configuration/environment variables for provider keys and
    deployment settings.
-   Keep mathematical constants and equations in the knowledge base, not
    duplicated across UI/backend files.
-   Keep LLM reasoning separate from deterministic calculation.
-   Do not bypass scope checks or verification to make a demo appear
    successful.
-   Do not silently change equation notation or signs.
-   Do not claim that a feature is complete unless it is implemented and
    tested.
-   Add or update tests for every mathematical or API behaviour change.
-   Preserve working functionality and avoid unrelated refactors.
-   If a requirement is unclear, inspect the paper and this
    specification first.

### 16.3 When uncertain

The agent must not guess. It must:

1.  Identify the exact ambiguity.
2.  Check this specification.
3.  Check the source paper and equation provenance.
4.  Inspect relevant code and tests.
5.  If still unresolved, stop the affected implementation and ask the
    developer a precise question.
6.  Record any approved decision in `docs/decisions/` and update this
    specification if the decision changes scope or architecture.

### 16.4 Completion report for each task

At the end of each implementation task, report: - What was
implemented. - Files created/modified. - Tests added/changed. -
Commands/tests run and their actual outcomes. - Known limitations. - Any
unresolved questions. - Whether the relevant acceptance criteria are
met.

Do not report tests as passed if they were not run.

------------------------------------------------------------------------

## 17. Definition of done

A feature is done only when: - It matches this specification. - It is
implemented in the correct module. - It has appropriate tests. - It
handles invalid and missing inputs. - It does not fabricate data or
results. - It preserves source traceability for mathematical content. -
It has been run locally or in the project's configured test
environment. - Its limitations are documented.

The version-1 product is done only when the acceptance criteria in
Section 12.4 are satisfied.

------------------------------------------------------------------------

## 18. Open decisions that must be resolved during implementation

These are intentionally not guessed in this specification:

1.  Exact full transcription and human verification of every equation
    required for the chosen solver path, especially the appendices and
    all entries of the 6×6 dispersion matrix.
2.  Exact unit conventions and dimensional definitions for every symbol.
3.  Exact numerical root strategy and branch-selection rules for each
    supported output.
4.  Exact complex-wavenumber and attenuation sign conventions.
5.  Which published figures can be numerically reproduced from values
    explicitly available in the paper.
6.  Whether PostgreSQL is needed for the first release or can be
    deferred.
7.  Which LLM provider/model offers the best reliability, latency, and
    cost for constrained equation interpretation.
8.  Which plotting library best supports the required scientific plots.

An open decision is not permission to invent an answer. Resolve it from
the paper, tests, technical evaluation, or an explicit developer
decision.

------------------------------------------------------------------------

## 19. Final project principles

1.  **Paper-grounded:** the selected paper defines the initial
    mathematical domain.
2.  **Traceable:** every equation and result has provenance.
3.  **Bounded:** unrelated mathematical problems are rejected, not
    improvised.
4.  **No guessing:** missing values and assumptions are requested
    explicitly.
5.  **Deterministic math:** symbolic/numerical software performs the
    authoritative calculations.
6.  **LLM as assistant:** AI interprets, plans, and explains within
    validated boundaries.
7.  **Verified:** outputs report residuals, convergence, and
    limitations.
8.  **Modular:** knowledge, reasoning, mathematics, verification, API,
    and UI remain separate.
9.  **Incremental:** implement and test one phase at a time.
10. **Specification-led:** any approved scope or architecture change
    must be recorded here.

**End of specification.**
# Mandatory Project-Wide Rule — No Hardcoded Mathematical Logic or Assumptions

This rule applies to every current and future phase of the Rayleigh Wave AI project.

## 1. Knowledge Base vs Application Code

The structured knowledge base is the authoritative source for paper-specific mathematical information.

Store paper-derived information in structured, version-controlled files:

- Equations and their source references.
- Material properties and constitutive relationships.
- Symbol definitions and units.
- Boundary and interface conditions.
- Assumptions and validity constraints.
- Derivation dependencies.
- Verified corrections and unresolved ambiguities.
- Mathematical verification results.

Application code must retrieve and interpret these records dynamically.

Never duplicate paper equations or material constants as independent hardcoded definitions inside application logic.

## 2. No Hardcoded Mathematical Assumptions

Never silently assume:

- Missing material parameters.
- Elastic constants.
- Density values.
- Layer thickness.
- Nonlocal parameters.
- Gradient parameters.
- Wave number.
- Phase velocity.
- Boundary conditions.
- Initial conditions.
- Numerical solver tolerances without an explicitly documented configurable policy.
- Isotropic or other material behavior.
- Simplified mathematical cases.
- Correction factors or normalization conventions.

If a required value is missing, identify it and request it from the user.

If multiple interpretations are possible, explain the alternatives and request clarification.

Never invent values to make an equation solvable.

## 3. No Hardcoded Equation Selection

Do not implement a fixed collection of equations directly into solver functions.

Instead:

1. Retrieve applicable equations from the knowledge base.
2. Identify their symbols, dependencies and applicability conditions.
3. Match the user input to the appropriate mathematical formulation.
4. Verify that required parameters and assumptions are available.
5. Construct the mathematical problem dynamically.
6. Execute it using the appropriate mathematical library.

The same mathematical engine should support different valid equation combinations without requiring changes to its source code.

## 4. No Hardcoded Correction Decisions

Unresolved corrections must remain unresolved.

In particular, `CORR_005` must not be silently implemented with either a factor of 1 or 2.

The correction registry must remain authoritative.

Only corrections with an approved computational interpretation may enter the production calculation pipeline.

Every applied correction must have:
- A correction ID.
- Original source expression.
- Computational expression.
- Supporting equations.
- Verification evidence.
- Approval status.

If a required correction is unresolved, block the affected calculation or explicitly report that the result cannot yet be trusted.

## 5. Dynamic Configuration

Use configuration files and structured schemas for configurable behavior.

Avoid:
- Hardcoded file paths.
- Hardcoded model identifiers.
- Hardcoded API credentials.
- Hardcoded parameter defaults.
- Hardcoded material datasets.
- Hardcoded equation-selection rules.
- Hardcoded numerical outputs.
- Hardcoded fallback results.

Use environment variables for secrets and environment-specific configuration.

Use validated configuration for model selection, numerical settings and application behavior.

Do not put secrets in the frontend or commit them to Git.

## 6. User Input and Validation

Every calculation must distinguish:

- User-provided values.
- Values derived mathematically.
- Values retrieved from the verified knowledge base.
- Optional values.
- Missing values.
- Unresolved or ambiguous values.

Maintain the origin and units of every parameter.

Never convert a missing value into zero or an arbitrary default.

If a required parameter is unavailable, stop and ask the user.

## 7. Model Independence

The Hugging Face model must not be responsible for supplying authoritative equations, material properties or numerical answers.

It may interpret user language and propose equation matches.

The deterministic mathematical engine and verified knowledge base must determine the actual calculation.

Model outputs must be validated against structured schemas and supported equation IDs.

Do not hardcode model responses or fabricate successful inference results.

## 8. Testing Requirements

Create tests that verify:

- Changing a knowledge-base equation changes the mathematical formulation without editing solver source code.
- Changing material parameters changes the calculated result appropriately.
- Missing parameters trigger clarification rather than defaults.
- Unresolved corrections block affected calculations.
- Unsupported equations are rejected with an explanation.
- No sample or placeholder values accidentally enter production calculations.
- Every displayed result can be traced to its input parameters and equation records.

## 9. Before Every Implementation Phase

Before modifying code:

1. Inspect the existing repository.
2. Read `SPEC.md`.
3. Inspect relevant knowledge-base schemas and records.
4. Search for duplicated equations, constants, assumptions and defaults in application code.
5. Identify existing implementations that could be reused.
6. Explain any proposed hardcoded values and obtain approval before introducing them.

Do not overwrite working implementations or make unrelated changes.

## 10. Final Requirement

The system must be data-driven, configuration-driven and mathematically traceable.

Paper-specific knowledge belongs in the knowledge base.

User-specific problem parameters belong in validated user inputs.

Generic calculation procedures belong in reusable mathematical code.

No fabricated values, hidden assumptions, arbitrary defaults or silently selected correction factors are permitted.