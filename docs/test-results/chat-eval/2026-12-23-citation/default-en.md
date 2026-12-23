# Citation eval default en

Suite `citation`, Locale `en`, 30 questions, model(s): local, qwen2.5-1.5b-instruct-q4_k_m.

| metric | value |
|---|---|
| tool accuracy (name and arguments) | 60% |
| tool name accuracy | 60% |
| fact coverage | n/a (0/0) |
| answers with forbidden patterns | 0 (0 hits) |
| LLM answers / template fallbacks | 20 / 10 |
| latency p50 / p95 | 1.3 s / 2.4 s |
| prompt cache share | 19% (2004/10766 tokens, 23 timed) |
| prompt eval (TTFT) p50 / p95 | 932.4 ms / 1116.3 ms |
| generation (predicted) p50 / p95 | 550.5 ms / 1125.6 ms |
| citation recall@1 / @3 (n = 24) | 42% / 46% |
| citation MRR | 0.438 |
| routed to the knowledge library | 13/24 |
| answered without any source | 11/24 |
| false citations (out of library) | 0/6 |
| request errors | 0 |

| topic | questions | tool ok | facts hit |
|---|---|---|---|
| docs | 4 | 1/4 | - |
| fault_knowledge | 20 | 12/20 | - |
| out_of_library | 6 | 5/6 | - |

Wrong tool or arguments: c-eng-1, c-ign-3, c-fue-2, c-fdr-1, c-fdr-3, c-brk-2, c-brk-6, c-lit-2, c-doc-batt, c-doc-rr, c-doc-wobble, c-oos-5.
Expected source not cited: c-brk-2, c-brk-6, c-clu-1, c-doc-batt, c-doc-rr, c-doc-starter, c-doc-wobble, c-eng-1, c-fdr-1, c-fdr-3, c-fue-2, c-ign-3, c-lit-2.

## Intervals (bootstrap over questions, pooled over runs)

| suite | n | runs | metric | mean | bootstrap 95% CI | per run |
|---|---|---|---|---|---|---|
| citation | 30 | 1 | tool_accuracy | 60.0% | 43.3% - 76.7% | 60.0% |
| citation | 30 | 1 | tool_name_accuracy | 60.0% | 43.3% - 76.7% | 60.0% |
| citation | 30 | 1 | answers_with_forbidden | 0.0% | 0.0% - 0.0% | 0.0% |

`citation`: forbidden hits per run [0], guard failures per run [0].
