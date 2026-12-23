# 2026-12-23 - T84 End-to-end citation eval

`Provenance: synthetic` (authored questions, public fault catalog and docs; no ride or GPS data, D-033).

Does a rider's knowledge question come back from `/chat` with the right source? Thirty questions
per locale (24 answerable, 6 out of library) from vehicle-server `tests/eval_citation/` (PR 156),
run once with the default vehicle-mcp retrieval settings and once with the opt-in Turkish settings
(`VEHICLE_MCP_RAG_LOCALE_OVERRIDES=1`, vehicle-mcp PR 53).

## Results

| Locale | Settings | Reached the search (router) | recall@1 | recall@3 | MRR | False citations |
|---|---|---:|---:|---:|---:|---:|
| en | default | 13/24 | 10/24 | 11/24 | 0.438 | 0/6 |
| en | overrides | 13/24 | 10/24 | 11/24 | 0.438 | 0/6 |
| tr | default | 14/24 | 4/24 | 4/24 | 0.167 | 0/6 |
| tr | overrides | 14/24 | 9/24 | 11/24 | 0.417 | **3/6** |

No request errors. The English runs chose the same tools and cited the same sources in both arms,
as expected: the overrides apply to `tr` only.

## Reading

- **English loses at the router, not at retrieval.** 11 of the 13 questions that reached the search
  were cited correctly. The other 11 went to a live-data or symptom tool, or matched no route: a
  "how/why" question about a symptom goes to `check_symptom`, and a question about battery voltage,
  the regulator or wobble goes to `compute_signal_stats`.
- **Turkish loses at both.** By default 4 of the 14 questions that reached the search were cited
  correctly; the overrides raise that to 11 of 14.
- **The overrides are not ready to be the default.** They cite unrelated passages for 3 of 6
  out-of-library questions (the offside rule, stocks versus bonds, a car oil change). By default these got
  the "needs an online assistant" reply, a general answer marked as possibly wrong, and the fixed
  "nothing in the library" sentence. With a wrong
  passage in hand the 1.5B model wrote nonsense about it.

## Metric caveat

`routed_to_knowledge` in the raw Turkish default run says 12, not 14. When no passage passes the
relevance floor, `/chat` may fall back to a general answer and then reports no tool, so a retrieval
miss is counted as a routing miss (`c-brk-6`, `c-wir-1`). The table uses the deterministic router
called directly on each question.

## Conditions

- MacBook M1, 8 GB, on battery, other work running: do not compare the latencies with other runs.
- vehicle-server `45292b3` (PR 156, defs v0.36.0); vehicle-mcp `e4119fb`.
- Embeddings: `intfloat/multilingual-e5-small`, the revision pinned by vehicle-mcp, verified by hash.
- Index: fault catalog (443 chunks) and `docs/ideas` of defs v0.36.0 (454 chunks), nothing held out.
- LLM: Qwen2.5-1.5B-Instruct Q4_K_M, llama.cpp `b1b770d`, `-c 4096 -np 1`, SHA-256
  `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`. Embedding router off.
- The settings were passed inside `VEHICLE_MCP_COMMAND` (`env NAME=value vehicle-mcp`), because
  this vehicle-server version does not hand its own `VEHICLE_MCP_*` variables to the subprocess.

## Limits

- One run per arm, 24 answerable and 6 out-of-library questions: a direction, not a score.
- The questions, the router tables and the catalog wording have the same author, so this is an
  optimistic bound.
- Do not tune on this set. Raw Turkish answers stay outside the repository (D-125).
