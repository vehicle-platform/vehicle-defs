# T53: multilingual embedding intent router (offline measurement)

Date 2026-12-16. Code: vehicle-server `chat/embedroute.py` (opt-in `VEHICLE_CHAT_EMBED_ROUTER=1`, default off).

## Setup

- Embedding model: multilingual-e5-small, GGUF Q8_0 (132 MB, 384 dims, third-party quantisation), llama-server `--embeddings --pooling mean`, local Apple Silicon.
- Scoring: cosine against one centroid per intent. Embeddings are mean-centred first (raw E5 cosines sit at 0.90-0.96 and carry no signal). Centroids come from hand-written en + tr example sentences (not copied from any eval set) in the chat locale files; a `defer` class (why-questions, comparisons, write requests, chit-chat) keeps those for the LLM.
- Path measured: the offline `/chat` eval (real app, keyword router, templates, fake LLM that declines), i.e. the numbers the CI gate uses. It shows the stage's effect on what the keyword rules miss; a live LLM, which could already answer some of those, was not run.
- Tuning: threshold and margin were swept on the dev split only (single-turn, 113 questions per locale). The frozen held-out set (50 per locale) was scored once, at the setting chosen from dev.

## Dev sweep (tool accuracy en / tr; baseline 90.3 / 89.4 %, forbidden 0 everywhere)

- Margin 0.02: 86.7-90.3 / 85.0-89.4 % depending on threshold (0.15-0.40): below baseline until the threshold reaches 0.35.
- Margin 0.05: 88.5-90.3 / 88.5-89.4 %; equals baseline from threshold 0.30.
- Margin 0.10 or more: equals baseline at every threshold (the stage almost never fires).
- No setting beat the baseline on dev. Chosen defaults: threshold 0.30, margin 0.05 (no dev loss).

## Before / after at threshold 0.30, margin 0.05

| Suite | Locale | Before | After | Forbidden |
|---|---|---|---|---|
| dev (single-turn, 113) | en | 90.3 % | 90.3 % | 0 / 0 |
| dev (single-turn, 113) | tr | 89.4 % | 89.4 % | 0 / 0 |
| held-out (50) | en | 66.0 % | 70.0 % | 0 / 0 |
| held-out (50) | tr | 78.0 % | 74.0 % | 0 / 0 |

Held-out differences are 2 questions each way (+2 en, -2 tr): within noise, no net gain.

## Latency

One embedding call (single question, local llama-server, e5-small Q8) averaged about 9 ms; the cosine against 19 centroids of 384 dims in pure Python is well under 1 ms. Centroid build: about 330 example sentences in batches of 16, once per process.

## Conclusion

With this model and these examples the stage is neutral on dev and mixed on held-out, so it stays opt-in and off. Short topic questions share too much vocabulary for a 118M-parameter multilingual model to separate intents beyond what the keyword tables already do, and Turkish is weaker than English. Ideas not tried: k-nearest-example scoring instead of centroids, a larger embedding model, more examples tuned on dev.
