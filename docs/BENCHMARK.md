# Benchmark and evaluation

VeriText AI is an abstention-capable investigation system, not a validated binary classifier. This harness evaluates actual pipeline outputs without inventing a human verdict. Only explicit AI-assistance indications count as flags. Ambiguous and insufficient results are abstentions; errors are separate. Report the human false-positive rate, AI and hybrid flag rates, flag precision, abstention and error rates, with full denominators and per-language and genre slices. Undefined ratios are null.

## Dataset

Supply UTF-8 JSON Lines with id, text, label (human, ai, hybrid), language, genre, group (author/topic/source group), and optional context. Use verified provenance, consent and suitable licenses. Do not mix training and test groups; enforce group-disjoint splits externally before running this harness. Exact duplicates and duplicate IDs within the evaluation file are rejected. Near-duplicate detection and automated cross-split validation are not implemented. Include unseen generators, human revision, different text lengths and matched genres. Do not use generated examples as ground truth for human writing.

## Execution

Run the local model first. Mount a private dataset directory read-only and an output directory writable by the container user:

```bash
docker compose up -d --build
docker compose exec ollama ollama pull qwen2.5:7b
docker compose run --rm --no-deps -v "$PWD/data:/data:ro" -v "$PWD/results:/results" app python -m veritext.benchmark /data/eval.jsonl --output /results/report.json
```

Create the directories and ensure results is writable before running. Never commit private datasets or reports. The evaluation runs sequentially and records dataset SHA-256 and configured model tag; pin model digest and code revision separately for reproducibility. Reports contain IDs and labels but no raw texts. IDs should not contain personal identifiers.

```mermaid
flowchart LR
    Corpus[Held-out labeled corpus] --> Runner[Benchmark runner]
    Runner --> Engine[Investigation engine]
    Engine --> Outcomes[Flag / Abstain / Error]
    Outcomes --> Metrics[Overall and sliced metrics]
    Metrics --> Review[Human validation and calibration]
```

No real corpus or measured accuracy is included. The benchmark tests use synthetic fixtures only. Confidence intervals, external corpus adapters, hybrid localization and calibration are future work. Do not interpret abstention as human classification or report flag rate as accuracy.
