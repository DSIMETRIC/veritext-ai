# Scaling VeriText AI

## Current deployment
One stateless FastAPI process and one Ollama service. Shared process-level semaphore limits concurrent LLM calls. The agent graph has a bounded number of stages. Tools are in-process and explicitly registered. No database or job queue.

## Target architecture (not implemented)
```mermaid
flowchart TD
    Client --> Gateway
    Gateway --> API[Stateless API replicas]
    API --> Queue[Durable task queue]
    Queue --> Workers[Agent workers]
    Workers --> Models[Model gateway / GPU pools]
    Workers --> Plugins[Detection plugin workers]
    Workers --> Store[Evidence and job store]
    API --> Store
    Workers --> Telemetry[Metrics and traces]
```

1. Add authentication, tenant isolation, quotas, input and token budgets, TLS and request deadlines before exposing the API.
2. Introduce POST /jobs and GET /jobs/{id}; durable queue with idempotency keys, bounded retries, cancellation and dead-letter handling. Preserve synchronous API for small requests.
3. Scale API replicas separately from agent workers. Route model calls to independently sized CPU/GPU pools; apply global concurrency limits, backpressure and per-tenant fairness.
4. Isolate expensive or untrusted plugins in restricted workers; use explicit schemas, timeouts, versioned contracts and least-privilege network access.
5. Store only consented evidence with retention/deletion policies and encryption. Avoid raw document content in logs. Record model, prompt and plugin versions.
6. Measure p50/p95 latency, queue depth, tokens, GPU utilization, error rate and abstention rate. Load test with representative document sizes before selecting capacity. Scale on observed bottlenecks, not fixed replica counts.
7. Validate accuracy separately using held-out human, AI and hybrid texts, multiple genres/languages and unseen models. Track false positives and uncertainty.

Docker Compose remains the local development interface. A future Kubernetes deployment can use separate deployments for APIs and workers, GPU node pools for inference and autoscaling based on queue depth. Do not expose Ollama directly. No distributed scaling claim until implemented and tested.
