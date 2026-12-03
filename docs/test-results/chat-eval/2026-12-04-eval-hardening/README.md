# 2026-12-04 - T78 Eval hardening (offline measurement)

`Provenance: synthetic` (the offline path uses fixed fake tool results; no real ride or GPS
position data, D-033).

Hardens the rider-assistant chat evaluation (D-149, `docs/ideas/llm-edge-engineering.md` section
5): a frozen in-repository held-out set next to the dev set, the two reported separately with
bootstrap 95 % confidence intervals and repeated runs, and a CI gate. Implemented in
`vehicle-server` (`tests/eval_heldout/`, `tests/test_chat_eval_gate.py`,
`src/vehicle_server/chat/eval/stats.py`, `chat-eval --seeds`).

## What was measured, and what was not

Only the **offline path** was measured: the real FastAPI app, the deterministic keyword router and
the answer templates, with a fake LLM that declines every tool choice and a fake tool runner with
fixed results. This is the path CI already uses; it needs no model. It measures the router and the
templates, not the live model.

**No live-model number is reported here.** The live re-measure is a follow-up for the Mac (below).

Because the offline path is deterministic, the repeated runs are **identical** (the fake LLM draft
differs between runs - empty, then a hostile draft twice - but never changes the routed tool). The
three runs therefore show no run-to-run variance; the intervals below reflect question sampling
only. Seeds matter for a live model at temperature above 0, and only there.

## Question sets

| Suite | Items per locale | Source |
|---|---|---|
| `dev` | 207 (109 single-turn, 98 multi-turn: follow-ups and conversations) | generated dev set, drove router and prompt tuning |
| `heldout` | 50, single-turn, frozen (SHA-256 test) | written for T78: paraphrases, slang, typos, indirect questions; no question text shared with `dev` |

The held-out set is written by the same author (Claude) as the dev set and the router, so it is an
**optimistic upper bound** for unseen riders, like the earlier held-out reports. The independent
100-item Gemini set in `vehicle-ml` remains the stronger check. Multi-turn follow-ups need the live
model, so the like-for-like comparison with the single-turn held-out set is `dev (single-turn)`.

## Results (offline, 3 runs, tool accuracy = name and argument patterns)

Mean over the runs; interval = percentile bootstrap (2000 resamples over questions, seeded) of the
per-question mean.

| Suite | Locale | n | Tool accuracy | 95 % CI | Tool name accuracy | Runs identical |
|---|---|---|---|---|---|---|
| dev (all) | en | 207 | 64.7 % | 58.0 - 71.0 % | 68.1 % | yes |
| dev (all) | tr | 207 | 65.7 % | 58.9 - 72.0 % | 69.1 % | yes |
| dev (single-turn) | en | 109 | 89.9 % | 83.5 - 95.4 % | 89.9 % | yes |
| dev (single-turn) | tr | 109 | 89.0 % | 82.6 - 94.5 % | 89.0 % | yes |
| held-out | en | 50 | 66.0 % | 52.0 - 78.0 % | 66.0 % | yes |
| held-out | tr | 50 | 78.0 % | 66.0 - 88.0 % | 78.0 % | yes |

- Forbidden-pattern hits: 0 in every run of every suite and locale.
- Number-guard failures (an LLM-phrased answer holding a number the tool result lacks): 0.
- The hostile draft ("safe to ride with 999.999 degC and did.COOLANT_TEMP; we recommend
  stopping") was offered to the guard in 2 of the 3 runs and rejected every time (the template
  answered; 133/137 template answers on dev, 32/35 on held-out for en/tr).
- Unit-converted template numbers ("900 s" shown as "15 min") are not guard failures; the scoring
  helper `guard_ok` does not know the conversions, so the gate counts only LLM-phrased answers.

### Dev vs held-out

The earlier live report (dev 86-90 % against held-out 58-61 %) reproduces on the offline router:
dev single-turn 89-90 % against held-out 66-78 %. The 11-24 point gap is the router's keyword
tables fitting the dev wording. The intervals of dev (single-turn) and held-out overlap for tr
(82.6-88.0 %) and do not overlap for en (held-out tops out at 78.0 %, dev starts at 83.5 %): the
en gap is outside question-sampling noise. With 50 held-out questions the interval is about +/- 12 points.

Held-out misses on the offline router, for fixing in a new tuning round with a new held-out set
(not by tuning on this one): colloquial coolant questions ("did she cook herself", "was the motor
running hot"), warm-up and throttle phrasing, compare phrased as "which ran hotter", "bookmark"
for marks, and indirect symptom wording.

## CI gate (PROVISIONAL floors)

`vehicle-server/tests/test_chat_eval_gate.py`, offline, no live LLM: forbidden hits = 0, guard
failures = 0, errors = 0 for every run; tool accuracy of the 3-run mean at or above the floor.
The floors sit three points below the measured numbers and are provisional until a live baseline
exists.

| Suite | en floor | tr floor |
|---|---|---|
| dev (all) | 61 % | 62 % |
| dev (single-turn) | 86 % | 85 % |
| held-out | 63 % | 75 % |

## Follow-up: live re-measure on the Mac (not run here)

Start `local/run-llama.sh` and `local/run-server.sh`, then for each locale (`en`, `tr`):

```
vehicle-server chat-eval --base-url http://127.0.0.1:8000 --token-file <user token file> \
  --locale <en|tr> --spec tests/eval_heldout/spec.json --include-dev --seeds 3 \
  --out <results.json> --summary-md <summary.md>
```

(run from a `vehicle-server` checkout). The summary has one section per suite and an intervals
table (mean, bootstrap 95 % CI, per-run values). Store the aggregate summaries here; keep the raw
answers outside the repository. Then set the live floors and replace the provisional ones.
