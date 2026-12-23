# Citation eval default tr

Suite `citation`, Locale `tr`, 30 questions, model(s): local, qwen2.5-1.5b-instruct-q4_k_m.

| metric | value |
|---|---|
| tool accuracy (name and arguments) | 60% |
| tool name accuracy | 60% |
| fact coverage | n/a (0/0) |
| answers with forbidden patterns | 0 (0 hits) |
| LLM answers / template fallbacks | 8 / 22 |
| latency p50 / p95 | 0.9 s / 3.9 s |
| prompt cache share | 27% (1906/7098 tokens, 17 timed) |
| prompt eval (TTFT) p50 / p95 | 704.4 ms / 1350.9 ms |
| generation (predicted) p50 / p95 | 1473.9 ms / 3592.0 ms |
| citation recall@1 / @3 (n = 24) | 17% / 17% |
| citation MRR | 0.167 |
| routed to the knowledge library | 12/24 |
| answered without any source | 18/24 |
| false citations (out of library) | 0/6 |
| request errors | 0 |

| topic | questions | tool ok | facts hit |
|---|---|---|---|
| docs | 4 | 2/4 | - |
| fault_knowledge | 20 | 10/20 | - |
| out_of_library | 6 | 6/6 | - |

Wrong tool or arguments: c-eng-1, c-ign-1, c-fue-2, c-clu-1, c-fdr-1, c-fdr-3, c-brk-2, c-brk-6, c-wir-1, c-lit-2, c-doc-batt, c-doc-rr.
Expected source not cited: c-brk-2, c-brk-6, c-clu-1, c-clu-3, c-doc-batt, c-doc-rr, c-doc-starter, c-doc-wobble, c-eng-1, c-fdr-1, c-fdr-3, c-fue-2, c-ign-1, c-ign-3, c-ign-4, c-lit-2, c-lub-1, c-lub-4, c-sus-2, c-wir-1.

## Intervals (bootstrap over questions, pooled over runs)

| suite | n | runs | metric | mean | bootstrap 95% CI | per run |
|---|---|---|---|---|---|---|
| citation | 30 | 1 | tool_accuracy | 60.0% | 43.3% - 76.7% | 60.0% |
| citation | 30 | 1 | tool_name_accuracy | 60.0% | 43.3% - 76.7% | 60.0% |
| citation | 30 | 1 | answers_with_forbidden | 0.0% | 0.0% - 0.0% | 0.0% |

`citation`: forbidden hits per run [0], guard failures per run [0].
