# 2026-12-06 - T83 Template coverage (offline measurement)

`Provenance: synthetic` (offline path with fixed fake tool results; no real ride or GPS data, D-033).

Change (vehicle-server PR 150): ride comparisons and LLM-chosen plans of the fact tools
(`compute_signal_stats`, `get_data_card`, `compare_sessions`, `get_fault`, `list_sessions`,
`list_fault_catalog`, `query_ride_history`) are phrased by templates; the LLM is asked only when
the result lacks a value the template needs. New en/tr template: mean-only comparison.

## Method

Same offline path as T78 (real app, deterministic router, fake LLM that returns a valid draft,
fake tool runner). The fake runner now returns the real vehicle-mcp result shapes for stats, data
card, comparison and fault, because the earlier flat shapes made every statistics answer fall
back to the LLM path and understated the template share (40.6 % on dev en with the old fakes).
Template share = answers with `source = template` over all questions of the suite; the rest are
`unsupported` fixed replies (no tool) and `llm` answers.

## Results (template share, forbidden hits, tool accuracy)

| Suite | Locale | n | Before | After | Forbidden hits | Tool accuracy |
|---|---|---|---|---|---|---|
| dev | en | 207 | 62.8 % | 64.3 % | 0 | 64.7 % (unchanged) |
| dev | tr | 207 | 64.7 % | 66.2 % | 0 | 65.7 % (unchanged) |
| held-out | en | 50 | 62.0 % | 64.0 % | 0 | 66.0 % (unchanged) |
| held-out | tr | 50 | 68.0 % | 70.0 % | 0 | 78.0 % (unchanged) |

Only 3 dev and 1 held-out items per locale are routed comparisons; the other LLM-phrased
items of a live run (symptom matches, knowledge hits, explanations, LLM-chosen plans) cannot be
exercised offline because the fake LLM declines every tool choice. The gain for LLM-chosen
fact plans is covered by unit tests (`tests/test_chat_templates_t83.py`), not by this table.

## Trade-off

Deterministic, no LLM latency, exact numbers and testable per locale, against rigid wording and
one more sentence per locale to maintain. Kept with the LLM on purpose: symptom matches,
knowledge hits and explanations (open or explanatory), and `get_ride_summary` without a router
focus (the question may ask for any one ride value). Live-model share and latency are not
measured here.
