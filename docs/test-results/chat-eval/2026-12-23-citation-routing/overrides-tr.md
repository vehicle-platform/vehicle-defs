# Citation eval overrides tr

Suite `citation`, Locale `tr`, 30 questions, model(s): local, qwen2.5-1.5b-instruct-q4_k_m.

| metric | value |
|---|---|
| tool accuracy (name and arguments) | 83% |
| tool name accuracy | 83% |
| fact coverage | n/a (0/0) |
| answers with forbidden patterns | 0 (0 hits) |
| LLM answers / template fallbacks | 19 / 11 |
| latency p50 / p95 | 2.8 s / 3.9 s |
| prompt cache share | 27% (4520/16817 tokens, 25 timed) |
| prompt eval (TTFT) p50 / p95 | 1184.9 ms / 1474.6 ms |
| generation (predicted) p50 / p95 | 2007.0 ms / 2607.2 ms |
| citation recall@1 / @3 (n = 24) | 50% / 62% |
| citation MRR | 0.562 |
| routed to the knowledge library | 19/24 |
| answered without any source | 6/24 |
| false citations (out of library) | 3/6 |
| request errors | 0 |

| topic | questions | tool ok | facts hit |
|---|---|---|---|
| docs | 4 | 2/4 | - |
| fault_knowledge | 20 | 17/20 | - |
| out_of_library | 6 | 6/6 | - |

Wrong tool or arguments: c-eng-1, c-clu-1, c-brk-6, c-doc-batt, c-doc-rr.
Expected source not cited: c-brk-6, c-clu-1, c-doc-batt, c-doc-rr, c-doc-starter, c-doc-wobble, c-eng-1, c-fue-2, c-ign-1.

## Intervals (bootstrap over questions, pooled over runs)

| suite | n | runs | metric | mean | bootstrap 95% CI | per run |
|---|---|---|---|---|---|---|
| citation | 30 | 1 | tool_accuracy | 83.3% | 70.0% - 96.7% | 83.3% |
| citation | 30 | 1 | tool_name_accuracy | 83.3% | 70.0% - 96.7% | 83.3% |
| citation | 30 | 1 | answers_with_forbidden | 0.0% | 0.0% - 0.0% | 0.0% |

`citation`: forbidden hits per run [0], guard failures per run [0].
