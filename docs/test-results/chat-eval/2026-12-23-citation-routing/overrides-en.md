# Citation eval overrides en

Suite `citation`, Locale `en`, 30 questions, model(s): local, qwen2.5-1.5b-instruct-q4_k_m.

| metric | value |
|---|---|
| tool accuracy (name and arguments) | 80% |
| tool name accuracy | 80% |
| fact coverage | n/a (0/0) |
| answers with forbidden patterns | 0 (0 hits) |
| LLM answers / template fallbacks | 20 / 10 |
| latency p50 / p95 | 0.6 s / 1.2 s |
| prompt cache share | 99% (11448/11521 tokens, 24 timed) |
| prompt eval (TTFT) p50 / p95 | 21.2 ms / 58.7 ms |
| generation (predicted) p50 / p95 | 562.2 ms / 1074.0 ms |
| citation recall@1 / @3 (n = 24) | 67% / 71% |
| citation MRR | 0.688 |
| routed to the knowledge library | 19/24 |
| answered without any source | 5/24 |
| false citations (out of library) | 0/6 |
| request errors | 0 |

| topic | questions | tool ok | facts hit |
|---|---|---|---|
| docs | 4 | 1/4 | - |
| fault_knowledge | 20 | 18/20 | - |
| out_of_library | 6 | 5/6 | - |

Wrong tool or arguments: c-brk-6, c-lit-2, c-doc-batt, c-doc-rr, c-doc-wobble, c-oos-5.
Expected source not cited: c-brk-6, c-clu-1, c-doc-batt, c-doc-rr, c-doc-starter, c-doc-wobble, c-lit-2.

## Intervals (bootstrap over questions, pooled over runs)

| suite | n | runs | metric | mean | bootstrap 95% CI | per run |
|---|---|---|---|---|---|---|
| citation | 30 | 1 | tool_accuracy | 80.0% | 63.3% - 93.3% | 80.0% |
| citation | 30 | 1 | tool_name_accuracy | 80.0% | 63.3% - 93.3% | 80.0% |
| citation | 30 | 1 | answers_with_forbidden | 0.0% | 0.0% - 0.0% | 0.0% |

`citation`: forbidden hits per run [0], guard failures per run [0].
