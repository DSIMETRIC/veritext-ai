# Modular agent architecture

API -> composition root -> investigation engine -> agents + tool registry -> provider port.

The domain knows neither FastAPI nor Ollama. A provider implements generate(instructions, data, schema).
The engine runs a planner, two specialist agents concurrently, a synthesis agent and a critic.
Tools are registered by name with an availability predicate and async execution contract.
Unknown tool names and duplicates are rejected or ignored. Agents cannot execute arbitrary code.
The default provider is local Ollama; other providers require an adapter and explicit configuration.
Tests inject a fake provider. No external model needed for unit tests.

Stateless API permits replica-based scaling behind a future authenticated gateway. Concurrent model calls are bounded per application process by a shared semaphore; global quotas, queues, durable job storage and distributed tracing remain future work.
The same model may serve every agent: agreement is not independent evidence. Metrics do not establish authorship.
No external search, persistence or trained detector in this release. Prompt injection cannot be eliminated by instructions alone.

Next: benchmark Spanish/English corpus, trained classifier tool, independent model adapters, queue workers, structured audit traces, document extraction and source verification. License subject to Dsimetric approval.
