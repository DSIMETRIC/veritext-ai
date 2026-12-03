# VeriText AI

**Beyond AI detection. Understand the evidence.**

Agentic authorship intelligence software developed by Dsimetric. VeriText AI investigates possible AI assistance in written content by combining contextual reasoning, descriptive text analysis, optional classifier plugins and critical review. Unlike a simple binary detector, it produces a structured investigation with literal excerpts, alternative explanations and explicit uncertainty.

**Status:** experimental v0.7.0-dev. Not a validated authorship detector. License pending approval.

## Media & Social Intelligence

VeriText AI is evolving into a local-first observatory for digital media and social content. The pilot supports operator-approved RSS/Atom feeds and authorized JSONL exports from social or news APIs, with deduplication and evidence reports. Optional authorized HTML article retrieval is available through a required restricted egress proxy. No direct social API integrations or scheduler are implemented yet. See [Article Scanner](docs/ARTICLE_SCANNER.md). See [Media Observatory](docs/MEDIA_OBSERVATORY.md) for diagrams, setup and operating limits.

## Software overview

- Local-first inference using Ollama; no mandatory external AI API.
- Seven built-in AI agents with structured outputs and bounded dynamic specialist selection.
- Modular, provider-agnostic architecture with explicit interfaces.
- Pluggable linguistic, contextual, paragraph, repetition and author-comparison tools.
- Optional classifier interface and trainable local Naive Bayes baseline; no trained weights or validation corpus bundled.
- Docker Compose deployment, REST API and basic web interface.
- Automated unit tests with mocked LLMs and CI build checks.

## Architecture

```mermaid
flowchart TD
    UI[Web UI / API client] --> API[FastAPI]
    API --> Engine[Investigation engine]
    Engine --> Planner[Planner agent]
    Planner --> Registry[Tool registry]
    Registry --> Linguistic[Linguistic agent]
    Registry --> Context[Context agent]
    Registry --> Detection[Detection agent]
    Linguistic --> Synthesis[Synthesis agent]
    Context --> Synthesis
    Detection --> Synthesis
    Synthesis --> Critic[Critic agent]
    Critic --> Validation[Evidence validation]
    Validation --> API
    Engine -. dependency injection .-> Port[Model provider interface]
    Port --> Ollama[Ollama adapter]
```

The agents are orchestrated by a bounded asynchronous workflow. Deterministic tools calculate measurements; the LLM interprets their results, not the reverse. Specialist agents execute concurrently under a shared process-level model-call limit. The critic reviews the synthesis and the engine checks whether cited excerpts actually occur in the input. Texts under 100 words produce an abstention without model inference.

| Module | Responsibility |
|---|---|
| app.py | HTTP API, lifecycle and UI |
| veritext/domain.py | Input and output schemas |
| veritext/ports.py | Model and tool contracts |
| veritext/providers.py | Ollama adapter |
| veritext/agents.py | Specialized agents |
| veritext/engine.py | Investigation orchestration |
| veritext/tools.py | Tool registry and descriptive metrics |
| veritext/detection.py | Detection plugins and classifier contract |
| veritext/bootstrap.py | Dependency injection |

### Docker deployment (implemented configuration)

```mermaid
flowchart LR
    Client[Browser / REST client] -->|localhost:8000| App
    subgraph Docker[Docker Compose]
        App[FastAPI + agent engine] -->|HTTP 11434| Ollama[Ollama service]
        Ollama --> Models[(Persistent model volume)]
    end
```

### Software diagram index

| View | Purpose |
|---|---|
| [System context](docs/DIAGRAMS.md#1-system-context-c4-level-1) | Users and external model service |
| [Components](docs/DIAGRAMS.md#2-component-architecture-c4-style) | Modules, interfaces and dependencies |
| [Investigation sequence](docs/DIAGRAMS.md#3-investigation-sequence) | Six-agent execution and tool calls |
| [Decision and error flow](docs/DIAGRAMS.md#4-decision-and-error-flow) | Validation, abstention and API errors |
| [Docker deployment](docs/DIAGRAMS.md#5-docker-deployment-current) | Containers, network and model storage |
| [Distributed architecture](docs/DIAGRAMS.md#6-target-distributed-architecture-not-implemented) | Future scaling design |

See [Architecture](docs/ARCHITECTURE.md), [all software diagrams](docs/DIAGRAMS.md) and [Scaling strategy](docs/SCALING.md).

## Quick start

Requirements: Docker Engine or Docker Desktop with Compose v2. A 7B model typically benefits from at least 16 GB of system RAM; actual capacity depends on quantization and context length. GPU acceleration is optional and requires additional host/container configuration.

```bash
git clone https://github.com/DSIMETRIC/veritext-ai.git
cd veritext-ai
# While v0.7 is under review:
git checkout feat/full-article-scanner
docker compose up -d --build
docker compose exec ollama ollama pull qwen2.5:7b
```

Open http://localhost:8000. Interactive API documentation: http://localhost:8000/docs.

Set OLLAMA_MODEL to another compatible downloaded model before starting Compose. The API binds to localhost by default; Ollama is reachable inside the Docker network only. Initial image and model downloads require internet. To stop: `docker compose down`. The named model volume persists.

## Usage

1. Paste the target text (at least 100 words recommended).
2. Optionally enter its purpose, audience and surrounding context.
3. Optionally provide comparable previous writing samples from the author, with permission.
4. Select Investigar and review the evidence, alternative explanations and limitations.

### REST API

```bash
curl -X POST http://localhost:8000/analyze \
  -H 'Content-Type: application/json' \
  -d '{"text":"Este es un ejemplo breve de texto para probar el servicio local.","context":"Informe interno","samples":[]}'
```

This short example intentionally produces an insufficient-evidence assessment. A longer text invokes the agents. Response fields: report, metrics, tools_used and agents_used. GET /health checks API liveness, not model readiness. Invalid input returns HTTP 422; model failures return HTTP 503.

## Document Forensics

Upload PDF or DOCX files through the web UI or POST /analyze/document?format=pdf (raw bytes). Local extractors produce text, SHA-256 and structural metadata separately from model conclusions. A document specialist joins the bounded workflow when appropriate. See [Document Forensics](docs/DOCUMENT_FORENSICS.md) for limits, diagrams and API examples. No OCR or verified authorship provenance; use trusted files locally only.

## Dynamic agents and model routing

The planner selects specialists from a trusted registry. A configurable provider router maps agent names to injected providers. Ollama remains the default. See [dynamic agents](docs/DYNAMIC_AGENTS.md) for the architecture and limitations.

## Extend the software

Implement ModelProvider.generate to add an LLM adapter and inject it through build_engine. Implement the Tool contract (name, description, available, async run) and pass trusted plugins via extra_tools. Implement Classifier.predict and inject through classifier to enable a classifier tool. A trainable baseline is available via veritext.classifier.NaiveBayesClassifier, using operator-supplied (text, label) pairs. No core agent code needs to change to register a new compatible tool. Plugins are trusted Python code, not sandboxed. External providers must be enabled deliberately and assessed for data privacy.

## Scale the system

Start with the modular monolith in Docker Compose. Separate API replicas, asynchronous investigation workers and model inference pools only when traffic measurements justify it. Introduce a durable queue, job IDs, retries, cancellation and global concurrency quotas; add an evidence store with consent and retention policies, and observability without logging raw documents. Scale GPU capacity independently of API capacity. Kubernetes and GPU pools are target deployment options, not implemented infrastructure.

Read [Scaling strategy](docs/SCALING.md) for the architecture diagram, operational metrics and phased migration.

## Development and testing

```bash
python -m venv .venv
# Activate the virtual environment for your platform.
pip install -r requirements.txt
python -m unittest discover -s tests -v
docker compose config --quiet
docker build -t veritext-dev .
```

CI runs unit tests, Python compilation, Compose validation and Docker build. Mock providers and classifier tests do not require a live model. Real Ollama integration and accuracy benchmarks require separate tests.

## Benchmark and evaluation

Evaluate the actual agent pipeline against a private, independently labeled JSONL corpus. The benchmark reports human false-positive rate, AI and hybrid flag rates, flag precision, abstention and errors, plus slices by language and genre. No measured accuracy is claimed. See [benchmark guide](docs/BENCHMARK.md) for dataset schema, Docker execution, metric definitions and leakage prevention.

## Privacy and limitations

Local inference does not imply complete network isolation. No authentication or tenant isolation is implemented; do not expose this service publicly. The software does not deliberately persist submitted documents. Treat user input and model output as untrusted; prompt injection defenses are incomplete. Literal quote validation does not establish truth or authorship. Do not use the report as sole evidence for sanctions or employment decisions. Descriptive metrics and model judgments are not calibrated AI probabilities.

## Roadmap

- Validated classifier adapters and optional perplexity tools.
- Spanish and English benchmark, false-positive analysis and held-out models.
- Document extraction, metadata and source verification.
- Job queue, model routing, distributed workers and audit tracing.
- Authentication, security hardening and reproducible container releases.

## License

Public repository; license pending Dsimetric approval. No open-source license is currently granted.
