# Dynamic agents and routing (v0.3 development)

The planner selects specialists from a trusted catalog as well as tools. The registry rejects unknown names, de-duplicates and caps selection at three specialists; the planner cannot create agents or choose network endpoints. The synthesis and critic remain mandatory.

```mermaid
flowchart TD
    Request --> Planner
    Registry[Agent and tool catalogs] --> Planner
    Planner --> Tools[Allowed tools]
    Tools --> Select[Bounded specialist selection]
    Select --> Agents[Selected specialists]
    Agents --> Synthesis
    Synthesis --> Critic
    Critic --> Validation
    Agents -. configured provider .-> Router[Model router]
    Router --> Local[Local provider]
    Router -. optional injected adapter .-> Other[Other provider]
```

Routing is explicit, by agent name, and configured by the operator in Python. No automatic cost-based routing or remote adapters are shipped. The default is the same local Ollama provider for every agent. Inject additional providers via build_engine and use routes to map agent names to provider keys.

The optional multinomial Naive Bayes classifier is trainable on operator-supplied labeled documents. It is an experimental baseline, not a validated detection model. Never train on evaluation data. Use independent author/topic/model splits, evaluate false positives and abstention, and calibrate separately. No dataset or weights are bundled. Do not treat its score as an authorship probability.
