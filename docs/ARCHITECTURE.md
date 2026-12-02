# Modular agent architecture

See [Software diagrams](DIAGRAMS.md) for system context, components, sequence, decision flow and deployment.

The composition root wires the API, engine, agents, tools and provider adapter.

The domain knows neither FastAPI nor Ollama. A provider implements generate(instructions, data, schema).
The engine runs a planner, three specialist agents concurrently, a synthesis agent and a critic.
Tools are registered by name with an availability predicate and async execution contract.
Unknown tool names and duplicates are rejected or ignored. Agents cannot execute arbitrary code.
The default provider is local Ollama; other providers require an adapter and explicit configuration.
Tests inject a fake provider. No external model needed for unit tests.

Stateless API permits replica-based scaling behind a future authenticated gateway. Concurrent model calls are bounded per application process by a shared semaphore; global quotas, queues, durable job storage and distributed tracing remain future work.
The same model may serve every agent: agreement is not independent evidence. Metrics do not establish authorship.
The detection agent interprets descriptive repetition metrics and optional classifier outputs. The Classifier protocol supports dependency injection; no trained classifier adapter or weights are bundled. No external search or persistence in this release. Prompt injection cannot be eliminated by instructions alone.

Next: benchmark Spanish/English corpus, trained classifier tool, independent model adapters, queue workers, structured audit traces, document extraction and source verification. License subject to Dsimetric approval.

See [scaling strategy](SCALING.md) for the proposed distributed architecture.
