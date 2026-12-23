# Chat evaluation (rider assistant)

Scores the full `POST /chat` pipeline (tool choice, tool call, phrasing, number guard) on a
fixed question set, so every assistant change has a before/after number (TASKS T40-T50).

## Method

- Tool: `vehicle-server chat-eval` (`vehicle-server/src/vehicle_server/chat/eval/`), 44
  questions per locale (en, tr) over 16 topics: last ride, distance, time, stops, idle, coolant
  and overheating, warm-up, battery, speed, rpm, ride comparison, ride history, a ride by id,
  fault catalog, symptoms, out of scope. Single-turn only.
- Per question: tool chosen (name and argument patterns against an accepted set), required facts
  (named result values must appear in the answer; unit conversions such as seconds to minutes
  are accepted), forbidden patterns (internal identifiers, file paths, more than two decimals,
  advice words, a file path as the model name), source, latency.
- Data: the 8 synthetic demo rides of the local demo data set (scenarios baseline, highway,
  city-hot, weak-charging, cold-start). Server on the Mac, vehicle-mcp from main (mcp#30
  result shapes), local `llama-server` with Qwen2.5-1.5B-Instruct Q4_K_M, `-c 4096`, CPU.
- Latency is wall time per request including vehicle-mcp spawn; the Mac was busy with other
  work during the baseline, so absolute latency is only comparable between runs on a quiet
  machine.
- Non-English raw output stays outside the repository (D-125); a Turkish run is stored here as
  aggregate scores and failing question ids only.

## Runs

| Date | Change | Run |
|---|---|---|
| 2026-11-26 | Baseline before T42 (main of server 844c000 + harness) | [2026-11-26-baseline](2026-11-26-baseline/README.md) |
| 2026-11-27 | Multi-turn prompt-cache round 2 (T72, `-np 1 -c 4096` vs `-np 2 -c 8192`) | [2026-11-27-multiturn-cache-round2](2026-11-27-multiturn-cache-round2/README.md) |
| 2026-11-27 | Multi-turn prompt-cache round 3 (T72, cold restart per run & locale, `mt-01`..`mt-15`) | [2026-11-27-multiturn-cache-round3](2026-11-27-multiturn-cache-round3/README.md) |
| 2026-11-29 | T59 tool-choice GBNF grammar (`off` vs `on`, `en`/`tr`, dev + held-out, 3 cold runs) | [2026-11-29-tool-grammar](2026-11-29-tool-grammar/README.md) |
| 2026-11-29 | T52 router/phraser split (single vs 0.5B router vs 1.5B router, `en`/`tr`, dev + held-out, k = 1) | [2026-11-29-router-split](2026-11-29-router-split/README.md) |
| 2026-12-04 | T78 eval hardening (frozen held-out set, bootstrap CIs, CI gate; offline path only, live re-measure pending) | [2026-12-04-eval-hardening](2026-12-04-eval-hardening/README.md) |
| 2026-12-06 | T83 template coverage (comparisons and LLM-chosen fact plans; offline share before/after) | [2026-12-06-template-coverage](2026-12-06-template-coverage/README.md) |
| 2026-12-23 | T84 end-to-end citation eval (default vs opt-in Turkish retrieval settings, `en`/`tr`) | [2026-12-23-citation](2026-12-23-citation/README.md) |
| 2026-12-23 | T84 citation eval after the general-question route (before/after) | [2026-12-23-citation-routing](2026-12-23-citation-routing/README.md) |
| 2026-12-16 | T53 embedding intent router, e5-small (offline, dev-tuned, held-out once) | [2026-12-16-t53-embedding-router](2026-12-16-t53-embedding-router.md) |
| 2026-12-17 | T53 follow-up: embeddinggemma, `symptom` intent, new examples (offline, dev-tuned, held-out once) | [2026-12-17-t53-embedding-router-gemma](2026-12-17-t53-embedding-router-gemma.md) |
