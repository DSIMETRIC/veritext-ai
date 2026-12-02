# Software diagrams

All diagrams describe the v0.2.0-dev branch unless explicitly marked as target architecture. Mermaid source is embedded in Markdown and rendered by GitHub.

## 1. System context (C4 level 1)

```mermaid
flowchart LR
    User[Human reviewer] -->|Text, context, samples| System[VeriText AI]
    Client[REST API client] -->|JSON request| System
    System -->|Structured report| User
    System -->|JSON response| Client
    System -->|Local inference| LLM[Ollama model service]
```

## 2. Component architecture (C4-style)

```mermaid
flowchart TD
    UI[Browser UI] --> API[FastAPI]
    Client[API client] --> API
    API --> Domain[Request and report schemas]
    API --> Engine[InvestigationEngine]
    Bootstrap[Composition root] -. wires .-> Engine
    Bootstrap -. wires .-> Adapter[OllamaProvider]
    Engine --> Agents[Six specialized agents]
    Engine --> Registry[Tool registry]
    Registry --> Tools[Style / Context / Comparison / Paragraph / Repetition]
    Registry -. optional .-> Classifier[ClassifierTool]
    Classifier --> ClassifierPort[Classifier protocol]
    Agents --> Port[ModelProvider protocol]
    Adapter -. implements .-> Port
    Adapter --> Ollama[Ollama HTTP API]
```

The classifier contract exists; no production classifier or trained weights are supplied. Other LLM adapters are extension points, not deployed integrations.

## 3. Investigation sequence

```mermaid
sequenceDiagram
    actor U as User
    participant A as FastAPI
    participant E as Engine
    participant P as Planner
    participant T as Tool registry
    participant S as Specialist agents
    participant F as Synthesis
    participant C as Critic
    U->>A: POST /analyze
    A->>E: Validated request
    E->>E: Compute descriptive metrics
    alt Fewer than 100 words
        E-->>A: Insufficient evidence
    else At least 100 words
        E->>P: Request and available tool catalog
        P-->>E: Tool plan
        E->>T: Select allowed tools and run
        T-->>E: Tool results
        E->>S: Linguistic, contextual, detection
        Note over E,S: Concurrent tasks, max 2 model calls per process by default
        S-->>E: Findings
        E->>F: Findings and tool results
        F-->>E: Draft report
        E->>C: Review draft and input
        C-->>E: Reviewed report
        E->>E: Validate literal quotes and abstain if invalid
        E-->>A: Report, metrics, tools and agents
    end
    A-->>U: JSON result
```

## 4. Decision and error flow

```mermaid
flowchart TD
    Input[POST /analyze] --> Valid{Schema valid?}
    Valid -->|No| Invalid[HTTP 422]
    Valid -->|Yes| Length{At least 100 words?}
    Length -->|No| Abstain[Insufficient evidence]
    Length -->|Yes| Run[Run bounded agent workflow]
    Run -->|ModelError| Unavailable[HTTP 503]
    Run -->|Success| Quotes{All evidence quotes present and nonempty?}
    Quotes -->|No| Abstain
    Quotes -->|Yes| Report[Reviewed report with limitations]
    Report --> Response[HTTP 200]
    Abstain --> Response
```

Literal matching verifies the excerpt, not the interpretation or authorship. Unexpected plugin errors are not yet normalized by the API.

## 5. Docker deployment (current)

```mermaid
flowchart LR
    Browser[Host browser or REST client] -->|127.0.0.1:8000| App
    subgraph Docker[Docker Compose network]
        App[app: FastAPI and agents] -->|HTTP 11434| Ollama[ollama: inference]
        Ollama --> Volume[(models named volume)]
    end
```

Ollama has no published host port in the supplied Compose file. The API is local-only and unauthenticated. No queue, database or distributed workers are deployed.

## 6. Target distributed architecture (not implemented)

```mermaid
flowchart TD
    Client --> Gateway[Authenticated API gateway]
    Gateway --> API[Stateless API replicas]
    API --> Queue[Durable job queue]
    Queue --> Workers[Agent worker replicas]
    Workers --> Models[Model gateway and GPU pools]
    Workers --> Plugins[Isolated detection workers]
    Workers --> Store[(Job and evidence store)]
    API --> Store
    Workers --> Telemetry[Metrics and traces]
```

See [Scaling strategy](SCALING.md) for migration stages, capacity planning and privacy requirements.
