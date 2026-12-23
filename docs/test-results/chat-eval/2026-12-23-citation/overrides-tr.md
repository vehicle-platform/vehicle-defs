# Citation eval overrides tr

Suite `citation`, Locale `tr`, 30 questions, model(s): local, qwen2.5-1.5b-instruct-q4_k_m.

| metric | value |
|---|---|
| tool accuracy (name and arguments) | 63% |
| tool name accuracy | 63% |
| fact coverage | n/a (0/0) |
| answers with forbidden patterns | 0 (0 hits) |
| LLM answers / template fallbacks | 19 / 11 |
| latency p50 / p95 | 2.8 s / 4.6 s |
| prompt cache share | 39% (6004/15545 tokens, 24 timed) |
| prompt eval (TTFT) p50 / p95 | 1202.4 ms / 1580.8 ms |
| generation (predicted) p50 / p95 | 2073.2 ms / 3181.2 ms |
| citation recall@1 / @3 (n = 24) | 38% / 46% |
| citation MRR | 0.417 |
| routed to the knowledge library | 13/24 |
| answered without any source | 11/24 |
| false citations (out of library) | 3/6 |
| request errors | 0 |

| topic | questions | tool ok | facts hit |
|---|---|---|---|
| docs | 4 | 2/4 | - |
| fault_knowledge | 20 | 11/20 | - |
| out_of_library | 6 | 6/6 | - |

Wrong tool or arguments: c-eng-1, c-ign-1, c-fue-2, c-clu-1, c-fdr-1, c-fdr-3, c-brk-2, c-brk-6, c-lit-2, c-doc-batt, c-doc-rr.
Expected source not cited: c-brk-2, c-brk-6, c-clu-1, c-doc-batt, c-doc-rr, c-doc-starter, c-doc-wobble, c-eng-1, c-fdr-1, c-fdr-3, c-fue-2, c-ign-1, c-lit-2.

## Intervals (bootstrap over questions, pooled over runs)

| suite | n | runs | metric | mean | bootstrap 95% CI | per run |
|---|---|---|---|---|---|---|
| citation | 30 | 1 | tool_accuracy | 63.3% | 46.7% - 80.0% | 63.3% |
| citation | 30 | 1 | tool_name_accuracy | 63.3% | 46.7% - 80.0% | 63.3% |
| citation | 30 | 1 | answers_with_forbidden | 0.0% | 0.0% - 0.0% | 0.0% |

`citation`: forbidden hits per run [0], guard failures per run [0].
