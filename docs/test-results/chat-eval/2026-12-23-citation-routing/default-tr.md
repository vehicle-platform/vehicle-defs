# Citation eval default tr

Suite `citation`, Locale `tr`, 30 questions, model(s): local, qwen2.5-1.5b-instruct-q4_k_m.

| metric | value |
|---|---|
| tool accuracy (name and arguments) | 80% |
| tool name accuracy | 80% |
| fact coverage | n/a (0/0) |
| answers with forbidden patterns | 0 (0 hits) |
| LLM answers / template fallbacks | 7 / 23 |
| latency p50 / p95 | 0.9 s / 3.8 s |
| prompt cache share | 29% (1906/6646 tokens, 17 timed) |
| prompt eval (TTFT) p50 / p95 | 649.1 ms / 1326.6 ms |
| generation (predicted) p50 / p95 | 1523.3 ms / 3592.5 ms |
| citation recall@1 / @3 (n = 24) | 29% / 33% |
| citation MRR | 0.312 |
| routed to the knowledge library | 18/24 |
| answered without any source | 14/24 |
| false citations (out of library) | 0/6 |
| request errors | 0 |

| topic | questions | tool ok | facts hit |
|---|---|---|---|
| docs | 4 | 2/4 | - |
| fault_knowledge | 20 | 16/20 | - |
| out_of_library | 6 | 6/6 | - |

Wrong tool or arguments: c-eng-1, c-clu-1, c-brk-6, c-wir-1, c-doc-batt, c-doc-rr.
Expected source not cited: c-brk-6, c-clu-1, c-clu-3, c-doc-batt, c-doc-rr, c-doc-starter, c-doc-wobble, c-eng-1, c-fue-2, c-ign-1, c-ign-3, c-ign-4, c-lub-1, c-lub-4, c-sus-2, c-wir-1.

## Intervals (bootstrap over questions, pooled over runs)

| suite | n | runs | metric | mean | bootstrap 95% CI | per run |
|---|---|---|---|---|---|---|
| citation | 30 | 1 | tool_accuracy | 80.0% | 63.3% - 93.3% | 80.0% |
| citation | 30 | 1 | tool_name_accuracy | 80.0% | 63.3% - 93.3% | 80.0% |
| citation | 30 | 1 | answers_with_forbidden | 0.0% | 0.0% - 0.0% | 0.0% |

`citation`: forbidden hits per run [0], guard failures per run [0].
