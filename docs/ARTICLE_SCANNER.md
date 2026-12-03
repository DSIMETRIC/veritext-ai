# Full Article Scanner (experimental v0.7)

An optional RSS enrichment connector retrieves authorized public HTML article bodies. It is not a general-purpose crawler. The operator must explicitly set article_hosts (exact HTTPS hostnames) and ARTICLE_EGRESS_PROXY (a trusted HTTP proxy enforcing public-only IP destinations, DNS rebinding protection, exact host allowlists, and no internal network access). The software does not supply or configure that proxy. Local DNS checking is defense in depth, not a substitute for enforcement at connection time.

```mermaid
flowchart TD
    RSS[Authorized RSS feed] --> Allow[Exact host allowlist]
    Allow --> DNS[Public DNS check]
    DNS --> Proxy[Required operator egress proxy]
    Proxy --> Robots[robots.txt policy]
    Robots --> HTML[Bounded HTML download]
    HTML --> Parse[Article paragraph extraction]
    Parse --> Engine[Multi-agent analysis]
    Allow -->|Rejected| Fallback[RSS fallback]
    Robots -->|Denied or unavailable| Fallback
    HTML -->|Error| Fallback
    Parse -->|Unavailable or restricted| Fallback
    Fallback --> Engine
    Engine --> Report[Evidence report with content kind]
```

The fetcher rejects redirects, non-HTTPS URLs, nonstandard ports, credentials, private DNS addresses, compressed responses and unexpected MIME types. It limits each HTML body to 2 MiB and extracted text to 30,000 characters, checks robots.txt, and waits at least one second between requests. A missing or unreadable robots.txt fails closed. It never uses credentials, browser automation, cached paywall copies or evasion. Simple paywall markers are detected, but extraction cannot reliably recognize all access restrictions: only enable sources with explicit permission for automated retrieval. The parser extracts paragraphs within article/main elements, not necessarily every word of an article. On any failure the RSS excerpt is explicitly marked rss_fallback, not a complete article. This does not bypass the need for human validation.

## Configuration

In the existing media config add "article_hosts": ["example.org"] with the actual authorized publisher host. Set ARTICLE_EGRESS_PROXY to your restricted proxy URL and pass it to the Docker run with -e ARTICLE_EGRESS_PROXY. Without configured hosts, existing RSS-only behavior is unchanged. With hosts but without the proxy, execution fails. No proxy credentials should be committed.

No live website tests or production proxy verification have been performed. The network policy must be independently tested before deployment. Scheduled and distributed crawling remain future work.
