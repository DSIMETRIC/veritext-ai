# Media & Social Intelligence pilot

The pilot is an operator-run, local-first observatory. RSS/Atom connectors collect authorized feed content; JSONL imports accept exports from authorized news and social APIs. Optional linked article retrieval is documented in [Article Scanner](ARTICLE_SCANNER.md). It does not bypass paywalls, discover arbitrary URLs, or directly access social networks. No autonomous scheduler or distributed queue is implemented.

```mermaid
flowchart TD
    Config[Operator-approved source config] --> RSS[RSS / Atom connector]
    Config --> Export[Authorized JSONL exports]
    RSS --> Normalize[Normalize and limit content]
    Export --> Normalize
    Normalize --> Dedup[Text hash and prior state]
    Dedup --> Engine[Existing multi-agent engine]
    Engine --> Report[JSON evidence report]
    Dedup --> State[Local dedup state]
```

Create data/media.json with feeds (name and authorized HTTPS URL) and optional exports (local JSONL paths). Each export row has source, url, text, kind (news or social), optional title and published. Use only data you are permitted to collect and process. No real media sources are bundled.

```json
{"feeds":[{"name":"Approved publisher","url":"https://example.org/feed.xml"}],"exports":[]}
```

Replace the placeholder with an authorized feed. The URL is trusted operator configuration, not untrusted user input. This is not a hardened public crawler: DNS and destination isolation require an egress proxy/firewall; never expose configuration to arbitrary users. Redirects are rejected. Article links are recorded and are followed only when the optional restricted article connector is enabled.

```bash
mkdir -p data results
docker compose up -d --build
docker compose exec ollama ollama pull qwen2.5:7b
docker compose run --rm --no-deps -v "$PWD/data:/data:ro" -v "$PWD/results:/results" app python -m veritext.observatory /data/media.json --output /results/media-report.json --state /results/media-state.json
```

Ensure results is writable by the container user and export paths refer to mounted files. Use one process per state file. Reports contain source URLs, titles, excerpt citations, assessments and limitations. Exact normalized-text duplicates are skipped across runs; failed analyses are eligible for retry. State is local, unbounded and not transaction-safe. Reports overwrite the selected output path. Restrict access, retention and sharing. No raw full-text corpus is persisted by design.

Start with a small authorized source set, measure retrieval coverage and false positives, and review flags with humans. RSS summaries and short posts may be insufficient. A flag is not an accusation, a verified authorship determination, or a measure of truth. No real online scan or commercial validation is claimed.

Next: independently verify the article egress policy, add source-specific APIs, scheduled jobs, durable queue and storage, dashboard, Spanish evaluation corpus, customer pilot and security review.
