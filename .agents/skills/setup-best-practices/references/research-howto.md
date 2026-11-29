# Research how-to (for skills that research before writing)

How to get current, trustworthy facts before generating rules, specs, or stack decisions. Never answer a
library/stack/best-practice question from training data alone — it goes stale.

## Tool ladder (use whatever is present, in this order)

1. **Perplexity** — current conventions, "best practice for X in <year>", comparisons. (MCP or plugin.)
2. **Exa** — focused web/document search when available.
3. **ctx7 / Context7** — library/framework/SDK API specifics, version-pinned docs. Best for "how does this API
   work now".
4. **Native WebSearch / WebFetch** — fallback when no research MCP is configured.

If none is available, say so plainly and proceed with clearly-labelled best-effort from general knowledge —
never present a guess as a verified current fact.

## Rules

- **State which tool you used** and that research happened. Write findings to a dated note under
  `docs/research/` so the next agent can see the basis.
- **One concept per query.** Combined multi-topic queries dilute results. Max ~3 queries per question.
- **Prefer the official source** for API specifics (ctx7/official docs) over secondary blogs.
- **Never fabricate.** No invented version numbers, flags, or "recommended" settings. Unknown → say unknown.
- **No secrets in queries** (keys, credentials, private URLs).
- **Cross-check** a claim that drives an enforced rule against a second source when the first is a blog.
