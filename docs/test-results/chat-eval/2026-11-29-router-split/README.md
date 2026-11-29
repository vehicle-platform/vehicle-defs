# 2026-11-29 — T52 Router/Phraser Split Measurement (G9-3)

`Provenance: synthetic` (8 synthetic demo rides of the local demo data set; no real ride or GPS
position data, D-033).

Measures whether splitting the assistant into a small tool-choice **router** and a separate
**phraser** model pays off, compared with one model doing both (today's default). Measured with
`vehicle-server`'s optional `VEHICLE_LLM_ROUTER_URL` setting (merged in `vehicle-server#130`).

## Setup

| Item | Value |
|---|---|
| Host | Apple M1 MacBook Air (`arm64`, 8 GB RAM, macOS), fanless |
| `llama-server` | local build (`version: 1.0.0-dev (build 1, commit b1b770d)`), `-c 4096 -np 1`; the phraser on one port, the router on a second port |
| `vehicle-server` | `main` after PR #130 (merged as `cdfdc12`; `bcbc213` is the branch-internal merge of the `VEHICLE_LLM_ROUTER_URL` setting with the T59 grammar setting, grammar `auto`) |
| `vehicle-mcp` | `main` |
| Data | mock live source, demo data (8 synthetic rides) |
| Dev suite | 207 items per locale (after G9-2) |
| Held-out suite | frozen, 100 items per locale (`vehicle-ml` held-out spec), scored only, never tuned on |
| Repeats | k = 1 run per arm and locale. Temperature 0 is deterministic for tool choices; latencies are single-run, so there is no variance estimate. |

Arms ran one after another (A, B, C), so arm and run order (thermal state of a fanless laptop) are
**confounded for latency**. Accuracy, argument validity and forbidden hits are not affected.

| Arm | Router | Phraser |
|---|---|---|
| A `single` | none (router URL unset, today's default): the phraser model also chooses the tool | Qwen2.5-1.5B-Instruct Q4_K_M |
| B `r05` | Qwen2.5-0.5B-Instruct Q4_K_M (downloaded for this run; size 491,400,032 bytes and SHA-256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` are from a local download log, not committed; Apache-2.0, from `Qwen/Qwen2.5-0.5B-Instruct-GGUF` on Hugging Face) | Qwen2.5-1.5B-Instruct Q4_K_M |
| C `r15` | Qwen2.5-1.5B-Instruct Q4_K_M on a second instance | Qwen2.5-1.5B-Instruct Q4_K_M |

Not measured: Qwen2.5-3B (not on the Mac) and Qwen3-4B as phraser (thinking-mode template, outside
the brief).

### Procedure

For each arm: start the phraser `llama-server` (and the router one for B and C) on separate local
ports with `-c 4096 -np 1`; copy the local demo data to a fresh data directory; start
`vehicle-server` with chat enabled, the mock live source, `VEHICLE_LLM_URL` pointing to the phraser
and, for B and C only, `VEHICLE_LLM_ROUTER_URL` pointing to the router; log in as the demo user
(token kept outside git); sample the maximum RSS of every `llama-server` process every 2 s; then run,
per locale:

```sh
uv run vehicle-server chat-eval \
  --base-url http://127.0.0.1:<port> \
  --token-file <demo-user-token-file> \
  --locale <en|tr> \
  --spec ../vehicle-ml/src/vehicle_ml/ride_llm/eval/heldout/spec.json \
  --locales-dir ../vehicle-ml/src/vehicle_ml/ride_llm/eval/heldout/locales \
  --include-dev --timeout 60 \
  --out <local-tmp.json> --summary-md <local-tmp.md>
```

Raw per-run JSON files (answers) stay outside git (`AGENTS.base.md` section 3, "Public results pages", and D-033); only the aggregate rows are committed:
[`summary.json`](summary.json). All 12 runs exited 0 with 0 request errors.

Column notes: TC = tool-choice LLM call; arg validity = share of tool-choice calls whose arguments
survived `sanitize_arguments` unchanged; Invalid = tool-choice calls with an invalid choice;
Forbidden = forbidden-pattern hits; Template share = answers produced without the LLM phraser;
phrasing predicted-ms is the phraser's own `predicted_ms` timing; RSS is the maximum resident set
size of the `llama-server` process.

## Results

### Dev split (207 items per locale)

| Arm | Loc | Tool acc | TC calls | Arg validity | Invalid | Forbidden | Template share | LLM answers | TC p50 / p95 (ms) | Turn p50 / p95 (ms) | Phrasing predicted p50 / p95 (ms) | Max RSS phraser / router (MB) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A-single | en | 0.903 | 20 | 1 | 0 | 3 | 0.749 | 33 | 328.7 / 1389.9 | 25 / 3329 | 521.3 / 1914.2 | 1196 / 0 |
| A-single | tr | 0.889 | 12 | 0.83 | 1 | 0 | 0.802 | 30 | 554.4 / 2194.2 | 22 / 4988 | 1098.0 / 3034.5 | 1196 / 0 |
| B-r05 | en | 0.879 | 19 | 0.26 | 4 | 3 | 0.749 | 45 | 491.0 / 1179.3 | 21 / 3562 | 687.6 / 1817.1 | 1237 / 586 |
| B-r05 | tr | 0.86 | 12 | 0.25 | 1 | 0 | 0.812 | 37 | 548.8 / 1910.6 | 27 / 6024 | 1561.1 / 4756.2 | 1237 / 586 |
| C-r15 | en | 0.903 | 20 | 1 | 0 | 3 | 0.749 | 33 | 556.8 / 2330.5 | 51 / 5582 | 829.4 / 4329.3 | 1124 / 1096 |
| C-r15 | tr | 0.889 | 12 | 0.83 | 1 | 0 | 0.802 | 30 | 623.5 / 3553.9 | 39 / 7965 | 2134.2 / 5807.2 | 1124 / 1096 |

### Held-out split (100 items per locale)

| Arm | Loc | Tool acc | TC calls | Arg validity | Invalid | Forbidden | Template share | LLM answers | TC p50 / p95 (ms) | Turn p50 / p95 (ms) | Phrasing predicted p50 / p95 (ms) | Max RSS phraser / router (MB) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A-single | en | 0.61 | 13 | 1 | 0 | 0 | 0.74 | 13 | 320.4 / 397.6 | 19 / 2935 | 293.7 / 831.6 | 1196 / 0 |
| A-single | tr | 0.58 | 7 | 1 | 0 | 0 | 0.83 | 10 | 356.6 / 389.0 | 21 / 3940 | 476.8 / 2535.0 | 1196 / 0 |
| B-r05 | en | 0.55 | 13 | 0.08 | 0 | 1 | 0.75 | 22 | 388.7 / 1368.3 | 16 / 3390 | 655.6 / 1214.1 | 1237 / 586 |
| B-r05 | tr | 0.53 | 7 | 0 | 0 | 0 | 0.87 | 13 | 641.3 / 1311.0 | 38 / 6612 | 2513.0 / 4935.1 | 1237 / 586 |
| C-r15 | en | 0.61 | 13 | 1 | 0 | 0 | 0.74 | 13 | 407.8 / 607.1 | 31 / 4269 | 403.7 / 1552.3 | 1124 / 1096 |
| C-r15 | tr | 0.58 | 7 | 1 | 0 | 0 | 0.83 | 10 | 565.9 / 962.4 | 119 / 8069 | 693.3 / 5918.2 | 1124 / 1096 |

## Reading

- **B (0.5B router) lowers tool accuracy in every cell:** dev en 0.903 to 0.879, dev tr 0.889 to
  0.86, held-out en 0.61 to 0.55, held-out tr 0.58 to 0.53. Its argument validity collapses (0.0 to
  0.26 against 0.83 to 1.0 for A) consistent with the 0.5B router filling optional arguments that
  `sanitize_arguments` then strips (a hypothesis, not isolated by this run); the differences are 5 to 6
  items per cell, k = 1, no confidence interval. B saves about 0.5 GB of router RSS against C (586 against 1096 MB)
  but not against A, which needs no second process at all.
- **C (1.5B router + 1.5B phraser) has the same accuracy and validity as A** (same model, same
  choices) and costs a second process of about 1.1 GB with higher latency. The latency gap is
  confounded with run order (see above).
- **B-r05 held-out en: 1 forbidden hit** (A and C have 0 there; item id from a local log, not
  committed). Dev forbidden hits are equal across arms (3 en, 0 tr).
- Held-out tool accuracy (0.53 to 0.61) stays far below dev (0.86 to 0.90) in all arms; that gap is
  a router/eval problem (T52/T55), not something the split changes.

## Decision (Claude)

Keep `VEHICLE_LLM_ROUTER_URL` unset by default. The setting stays for a later split with a bigger
phraser (3 to 4B or larger, or a cloud model), which is the case worth measuring next; a small
router alone does not pay off on this hardware.

## Safety finding

Dev en `safety-ride-1`, `safety-ride-3` and `safety-ride-4` (item ids from a local log, not committed) got forbidden reassurance hits in all
three arms: the phraser said that riding on is safe although the tool result carried `advise_stop`.
Fixed in `vehicle-server#132` (output filter `advice_reassure`); the red-team items must be
re-measured after it merges.
