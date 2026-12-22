# Rayleigh Wave AI

A research-paper-based mathematical AI application for Rayleigh wave analysis.

## Project Purpose
Rayleigh Wave AI combines a verified, structured mathematical knowledge base extracted from primary research literature with deterministic symbolic/numerical computation (SymPy, NumPy, SciPy) and future AI-assisted problem interpretation. The AI layer assists with interpreting user problems, matching equations, planning derivations, and explaining results, while all mathematical equations and numerical calculations remain strictly deterministic and grounded in the verified knowledge base.

## Architecture Overview
- **Frontend (`frontend/`)**: React + TypeScript + Vite application shell with MathLive (equation input), KaTeX (mathematical rendering), and Plotly.js (scientific plotting).
- **Backend (`backend/`)**: Python + FastAPI service exposing REST endpoints, configuration management, and modular packages for input parsing, scope checking, knowledge loading, symbolic/numerical mathematics, verification, and future AI reasoning.
- **Knowledge Base (`knowledge_base/`)**: Structured YAML/JSON representations of paper metadata, equations, symbols, materials, assumptions, dependencies, and schemas (not yet populated in Phase 1).
- **Research (`research/`)**: Source paper workspace, equation transcriptions, page notes, review logs, and validation benchmarks (not yet populated in Phase 1).
- **Scripts (`scripts/`)**: CLI utilities for knowledge-base validation and regression testing.

## Directory Responsibilities
- `research/` — Raw paper sources, transcription notes, and published validation checks.
- `knowledge_base/` — Machine-readable, verified mathematical knowledge base and schemas.
- `backend/` — FastAPI server, mathematical engine, validation, and pytest test suite.
- `frontend/` — React/TypeScript/Vite web interface.
- `database/` — Database migration scripts (reserved for future phases).
- `docs/` — Architecture, workflow, API contracts, and decision records.
- `scripts/` — Automation scripts for validating the knowledge base and running regression tests.

## Prerequisites
- **Python**: 3.11+ (verified with 3.12.6)
- **Node.js**: 20+ (verified with v22.17.1) and **npm** (verified with 11.10.1)
- **Git**: Recommended for version control

## Backend Installation and Startup
From the repository root (or inside `backend/`):
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```
Start the FastAPI development server from `backend/`:
```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```
Verify the health endpoint at `http://127.0.0.1:8000/health`.

## Frontend Installation and Startup
From `frontend/`:
```powershell
cd frontend
npm install
npm run dev
```
Production build:
```powershell
npm run build
```

## Running Tests
From `backend/`:
```powershell
.\.venv\Scripts\pytest.exe
```

## Environment Variables
Copy `.env.example` to `.env` at the repository root and adjust values as needed. Never commit `.env` or real credentials.

## Current Implementation Status (Phase 1)
- **Implemented**: Repository structure, Python virtual environment, FastAPI skeleton (`/` and `/health`), configuration loader, React + TypeScript + Vite shell with MathLive/KaTeX/Plotly dependencies, AI integration placeholders, and initial documentation.
- **Not Yet Implemented**: Research paper equation extraction, mathematical knowledge base, SymPy/SciPy solvers, scope validator, AI model inference, authentication, and database persistence.

## Manual Actions Required
1. Provide `SPEC.md` at the repository root if not yet added.
2. Place the source research paper(s) in `research/source/` before starting Phase 2.
3. Initialize Git (`git init`) when ready to track commits.
4. Copy `.env.example` to `.env` for local environment overrides if needed.
