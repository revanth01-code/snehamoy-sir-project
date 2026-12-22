# AI Model Setup Decision Record

## Status
Deferred (Phase 1 — Initialization Only)

## Why the AI Model Is Not Downloaded During Initialization
During Phase 1, the goal is to establish a clean, reproducible codebase and deterministic mathematical foundation. Downloading multi-gigabyte model weights or installing heavy ML runtimes (PyTorch, CUDA toolkits, `bitsandbytes`, etc.) would:
- Slow down initial environment setup and bloat the base environment.
- Lock the project into hardware-specific dependencies before the target execution environment is evaluated.
- Risk coupling the application to unverified inference before the mathematical knowledge base and deterministic engine are ready.

## Candidate Models
- **Primary candidate:** `Qwen/Qwen2.5-Math-7B-Instruct`
- **Smaller candidate:** `Qwen/Qwen2.5-Math-1.5B-Instruct`

The final model choice depends on target hardware capacity and empirical evaluation against the project's problem-interpretation and explanation tasks.

## Local Execution vs. Hosted Inference
- **Local model execution:** Runs weights directly on local CPU/GPU hardware via Hugging Face Transformers or a local inference server. Offers data privacy and offline capability, but requires sufficient VRAM/RAM and GPU acceleration for responsive 7B-class inference.
- **Hosted inference:** Calls an external or self-hosted inference endpoint over HTTPS. Avoids local GPU requirements and heavy local dependencies, at the cost of network dependency, API credentials, and potential usage fees.

## Hardware Information Required Before Choosing
Before selecting the model size and execution mode, gather:
1. Available GPU model(s) and total VRAM (or confirmation of CPU-only execution).
2. System RAM and available disk space for model weights.
3. Operating system and CUDA/ROCm driver availability (if running locally).
4. Latency and privacy requirements for target users.

## Non-Negotiable Mathematical Authority Rule
AI model outputs must **never** replace verified equations from the knowledge base or deterministic symbolic/numerical computation (SymPy, NumPy, SciPy). The AI layer is strictly limited to assisting with user problem interpretation, equation matching, derivation planning, and human-readable explanations.
