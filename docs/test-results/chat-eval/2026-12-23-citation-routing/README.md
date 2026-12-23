# 2026-12-23 - T84 Citation eval after the general-question route

`Provenance: synthetic` (authored questions, public fault catalog and docs; no ride or GPS data, D-033).

Second run of [2026-12-23-citation](../2026-12-23-citation/README.md), which showed that English
questions were lost at the router. Change (vehicle-server branch `claude/t84-knowledge-routing`):
a general question ("What happens if a chain is too tight?") goes to the cited library before the
symptom and signal rules, unless it mentions the rider's own bike or asks whether to keep riding.

## Results

| Locale | Settings | recall@1 before | after | recall@3 before | after | False citations before | after |
|---|---|---:|---:|---:|---:|---:|---:|
| en | default | 10/24 | 16/24 | 11/24 | 17/24 | 0/6 | 0/6 |
| en | overrides | 10/24 | 16/24 | 11/24 | 17/24 | 0/6 | 0/6 |
| tr | default | 4/24 | 7/24 | 4/24 | 8/24 | 0/6 | 0/6 |
| tr | overrides | 9/24 | 12/24 | 11/24 | 15/24 | 3/6 | 3/6 |

No question that was cited correctly before was lost. No request errors, no forbidden patterns.

## Reading

- The route helps both locales. In Turkish, retrieval is now the larger loss with the default settings.
- The Turkish overrides still cite unrelated passages for 3 of 6 out-of-library questions, so the
  earlier conclusion stands: not the default yet.

## Conditions and limits

- Same machine, index, models, question set and vehicle-mcp as the first run; vehicle-server
  `95fea69` (on top of PR 157) instead of `45292b3`. PR 157 alone routes all
  60 questions as `45292b3` does, so the difference comes from the new rule.
- One run per arm, 24 answerable and 6 out-of-library questions: a direction, not a score.
- The author had seen this set when writing the rule. The rule was written on a separate set
  (vehicle-server `tests/eval_knowledge_routing/`): on its untouched half, general questions sent to
  the library rose from 0/12 to 11/12 (`en`) and from 0/12 to 9/12 (`tr`), and questions about the
  own bike stayed at 12/12.
