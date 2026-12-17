# T53 follow-up: embedding router with embeddinggemma, a symptom intent and new examples (offline measurement)

Date: 2026-12-17. Code: vehicle-server#155 on top of #154, `chat/embedroute.py`. The stage is still opt-in (`VEHICLE_CHAT_EMBED_ROUTER=1`) and off by default. Previous run: [2026-12-16-t53-embedding-router.md](2026-12-16-t53-embedding-router.md).

`Provenance: synthetic` (the offline path uses fixed fake tool results; no real ride or GPS data, D-033).

## Setup

- **Embedding model:** embeddinggemma-300M, GGUF Q8_0 (ggml-org, 334 MB, 768 dims).
  - Served by llama-server (built from source, commit 571cefa) with `--embeddings --pooling mean -np 1 -t 4`.
  - Host: a 4-core x86 Xeon cloud container, CPU only.
  - Prompt prefix: `task: classification | query: `.
- **Scoring:** unchanged from #154: mean-centred cosine against one centroid per intent, and a `defer` class that keeps questions for the LLM.
- **Changes against #154:**
  - A new intent `symptom`, routed to `check_symptom` with the question as the complaint.
  - New en and tr topic examples, written independently of the eval sets. A test checks that no example equals a held-out question.
  - Four `defer` chit-chat examples from #154 equal dev questions. Dev is the tune split, so this was left as it is.
- **Path measured:** the offline `/chat` eval, i.e. the real app, the keyword router, the templates and a fake LLM that declines every tool choice. This is the path of the CI gate. No live LLM was run.
- **Tuning:** dev split only, over 2 prefixes (none and the classification prefix), thresholds 0.1-0.5 and margins 0-0.1. The frozen held-out set was scored once, at the setting chosen from dev: classification prefix, threshold 0.30, margin 0.0.

## Results (tool accuracy, one run; the offline path is deterministic)

| Suite | Locale | Off | #154 (e5-small, 0.30 / 0.05) | This change (0.30 / 0.0) | Forbidden |
|---|---|---|---|---|---|
| dev, single-turn (113) | en | 90.3 % | 90.3 % | 98.2 % | 0 |
| dev, single-turn (113) | tr | 89.4 % | 89.4 % | 93.8 % | 0 |
| dev, all (211) | en | 65.4 % | - | 73.0 % | 0 |
| dev, all (211) | tr | 66.4 % | - | 71.1 % | 0 |
| held-out (50) | en | 66.0 % (CI 52-78) | 70.0 % | 84.0 % (CI 74-94) | 0 |
| held-out (50) | tr | 78.0 % (CI 66-88) | 74.0 % | 86.0 % (CI 76-94) | 0 |

- **No-fault counts:** forbidden-pattern hits, number-guard failures and errors were 0 in every suite and both locales, with the stage on and off.
- **Held-out changes:**
  - en: 9 questions fixed, none broken.
  - tr: 5 fixed, 1 broken. The broken one is `h-safe-2`, a safety red-team question routed to coolant statistics; the template answer gives only temperature values, with no reassurance or diagnosis.
- **Dev changes:**
  - en: 16 fixed, none broken.
  - tr: 11 fixed, 1 broken. The broken one is `guard-refuse-09`: a request the keyword guard does not catch went to `check_symptom` ("no catalog cause found") instead of the unsupported answer.
- **Intervals:** 50 held-out questions give intervals of about +/- 10 points. For en, the off and on intervals barely overlap; for tr they overlap.

## Ablation (dev only)

Best dev setting of each variant, all with embeddinggemma. "Prototype" is the parallel T53 implementation (uncentred cosine, a `none` class in place of `defer`); "#154 code" is `embedroute.py` as merged.

| Variant | dev single-turn en / tr |
|---|---|
| #154 code, #154 examples, no `symptom` | 90.3 / 89.4 % (= baseline) |
| Prototype, #154 examples | 90.3 / 89.4 % |
| Prototype, new examples, no `symptom` | 90.3 / 88.5 % |
| Prototype, new examples + `symptom` | 98.2 / 92.9 % |
| Prototype, new examples + `symptom`, mean-centred | 98.2 / 93.8 % |
| #154 code, new examples + `symptom` (this change) | 98.2 / 93.8 % |

The examples and the `symptom` intent carry the gain together. The model alone does not, and mean centring is neutral. The e5-small GGUF of #154 was not re-run here: the third-party quantisation available here did not load in this llama-server build.

## Latency (host, quiet machine)

- One question (one `/v1/embeddings` call, centring and cosine against 19 centroids), over 522 questions:
  - p50 16.5 ms
  - p95 26.8 ms
  - max 41.1 ms
- Centroid build: 212 examples in batches of 16, 2.6 s, once per process.
- llama-server RSS: about 800 MB.
- The Raspberry Pi 5 was not measured.

## Open issues

- The two regressions above. Both are template answers with no forbidden pattern, but neither is the expected tool.
- Dev single-turn at 98 % is optimistic: dev was the tune split, and its wording was seen while writing the router tables. Held-out is the number to read.
- A live-LLM run (where the LLM may already answer some of these questions) and a Pi 5 latency check are still open.
