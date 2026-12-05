# Turkish floor and hybrid weight sweep (T84)

- **Date:** 2026-12-06
- **Provenance:** synthetic (authored queries of `vehicle-mcp/tests/retrieval_eval/`; no ride or personal data, D-033)
- **Code:** `vehicle-mcp` branch `claude/t84-tr-rag` on top of #52; model `intfloat/multilingual-e5-small@614241f622f5`; index = fault catalog from a local `vehicle-server` + `vehicle-defs/docs/ideas` (773 chunks), built with `--exclude-holdout`.
- **Files:** `tune-single-axis.txt` (FTS/vector weight x RRF k, `min_similarity`, `lexical_top_n`, all on `tune`, tuple = R@1, R@5, MRR, weak hits, weak empty rate per locale), `tune-tr-joint-grid.txt` (Turkish only: `min_similarity` x `fts_weight` x `lexical_top_n`, `tune`), `tuned-overrides-all-splits.json` (the selected Turkish override on tune/test/holdout, `eval --locale-overrides --json`).
- **Selected on `tune` only:** Turkish `min_similarity` 0.86, `fts_weight` 2.0, `lexical_top_n` 5. The frozen `test` split disagreed (Turkish R@1 0.333 to 0.250, R@5 0.667 to 0.583), so the values ship opt-in. Summary table: `vehicle-mcp/tests/retrieval_eval/README.md`, section 2026-12-06.
- **Note:** the single-axis file's per-locale numbers apply the setting to both locales (no per-locale override), which shows why the weights are only useful per locale.
