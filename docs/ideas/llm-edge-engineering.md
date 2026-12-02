# LLM edge engineering research brief (2026-12-02)

Status: research input, not a decision. Nothing here applies without a D-xxx. Written by Claude for the user's question: "We build an LLM app that runs on an embedded/RTOS-based vehicle system. What engineering practices and systems are used for AI apps, specifically domain-specific AI apps, and which optimizations would give us the most usable system?"

Builds on, and does not repeat, `ride-llm.md` (D-132: small domain models, LoRA, distillation terms, RAG, KG, staged roadmap) and `assistant-memory-and-alerts.md` (D-128/D-129). Recorded facts used here: D-121 (local LLM as verbalizer, voice through the rider's intercom), D-124 (user-supplied cloud key), D-127 (model visible, symptom check), D-129 (alerts), D-131 (explain mode), D-132 (Ride LLM stack), D-136 (Compose until T75), D-137 (Qwen2.5-1.5B Q4_K_M), D-141 (templates + Apache-2.0 teacher), invariants 3, 4, 7.

Labels: **[V]** = read in a source this session (URL in the sources table, accessed 2026-12-02). **[P]** = established practice or reasoning I am confident of but did not re-verify. **[U]** = unverified (search snippet only, vendor/blog claim, or from memory): check before relying. **[M]** = measured by us in this repo (cited from `STATUS.md`, `DECISIONS.md` or `docs/test-results/`). The web tool returned summaries of pages, not always the full text; "[V]" therefore means "a fetched/search summary stated it", and anything numeric that matters is repeated in the "Could not verify" list at the end.

## 0. Key conclusions

1. Our architecture already is the pattern the literature and industry converge on for small domain models: deterministic router and templates first, one read-only tool, grammar-constrained tool choice, small model only to phrase, deterministic output checks (number guard, forbidden patterns, refusal guard). The biggest remaining gains are in **measurement** (Pi 5 numbers do not exist yet, held-out tool accuracy is 58-61 % vs 86-90 % dev [M]) and in **making the LLM path rarer or shorter**, not in a bigger model or exotic serving tricks.
2. On a Pi 5, decode is memory-bandwidth bound and prefill is compute bound [V, Arm]. That has two direct consequences: choose `-t` per phase (about 2-3 threads for decode-heavy chat, 4 for long prompts), and keep prompts short and byte-stable so the KV prefix cache removes most prefill. Both are cheap and measurable with `chat-eval`.
3. Speculative decoding with a draft model, KV-cache quantisation, flash-attention tricks, an NPU (Hailo) and a bigger model are all low-value for us today: the bottleneck is bandwidth and RAM shared with Kuksa/server, answers are short, and templates carry most traffic. Prompt-lookup/n-gram speculation is the one almost-free exception worth a 30-minute test.
4. Safety integration is already correct in kind (LLM = QM advisory, safety MCU independent, vehicle-mcp read-only, no LLM output reaches any bus). What is missing is **resource isolation on the Pi** (cgroup limits, CPU pinning, OOM priority, a power/thermal health signal) so that a misbehaving LLM cannot starve Kuksa/CAN ingest, plus a documented degradation ladder.
5. Voice is the least-measured part. The two largest risks are (a) the phone silently choosing CVSD 8 kHz instead of mSBC 16 kHz on the HFP link, which degrades ASR accuracy, and (b) the end-to-end < 2 s target being impossible on any LLM-phrased answer at about 10 tok/s; it is only reachable on the template path or with streaming text-to-speech starting after the first sentence.

## 1. Architecture patterns for domain-specific / embedded LLM apps

Verdict format: applies to us / cost / expected gain / risk.

### 1.1 Router + tools (function calling)
- Practice [P]: a small model (or rules) selects one of N tools and typed arguments; fewer tools offered = better small-model accuracy ("Less is More", arXiv 2411.15399 [U: seen as a title in search results only]). BFCL is the usual benchmark [U not fetched].
- Ours [M]: deterministic router, then LLM tool choice with a JSON-schema grammar (T59), one tool per question. G9-3 measured that a separate 0.5B router lowers accuracy and a 1.5B router only adds a process, so `VEHICLE_LLM_ROUTER_URL` stays unset [M, defs#243].
- Verdict: **already applied**. Cost: none. Next gain is data (T62 LoRA on verifier-filtered examples) and a larger frozen held-out set, not architecture. Risk: dev/held-out gap (86-90 % vs 58-61 %) means dev numbers overstate.

### 1.2 Template-first answers
- Practice [P]: for closed-world facts, render from structured results and use the model only for tone or when a template is missing. This is the single most effective way to bound latency and hallucination in domain assistants.
- Verdict: **applied**, keep primary. Expected gain on a Pi: templates answer in milliseconds; LLM phrasing at about 10 tok/s costs 4-6 s for 40-60 tokens [P, from the decode rate in 2.1]. Extension: measure the template/LLM share per question class from `source` in `/chat` and push more classes to templates (cheap, deterministic, no model risk).

### 1.3 Constrained decoding (GBNF, JSON schema, Outlines, XGrammar)
- Facts: llama.cpp supports GBNF and JSON-schema to grammar in `llama-server` [P; docs not fetched]. XGrammar compiles CFGs to a byte-level pushdown automaton and splits the vocabulary into precheckable and context-dependent tokens; authors report up to 100x lower per-token grammar latency and "near-zero overhead" serving on GPU engines (arXiv 2411.15100, v3 May 2025) [V, authors' own numbers]. XGrammar-2 targets dynamic grammars for agent loops (arXiv 2601.04426) [V title/abstract only].
- Verdict: **applies, mostly already used** via llama.cpp grammar (`VEHICLE_LLM_TOOL_GRAMMAR=auto`, T59). Outlines/XGrammar target vLLM/SGLang/MLC-style engines on GPU and do not add value on llama.cpp CPU. Cost of extending the grammar to the *phrasing* output (slot-filled JSON, e.g. `{"lead": ..., "facts": [ids]}` rendered by template): about 1-2 days. Gain: removes a class of free-text failures and shortens decode (fewer tokens). Risk: grammar-constrained sampling on a 1.5B model can reduce fluency; grammar compile cost on first request.

### 1.4 RAG vs fine-tuning vs LoRA
- Evidence: on knowledge-injection tasks, RAG beat unsupervised fine-tuning both for existing and new knowledge; models learn new facts poorly by fine-tuning (Ovadia et al., EMNLP 2024, arXiv 2312.05934) [V, abstract].
- Ours [M]: `search_knowledge` hybrid RAG exists (FTS5 + sqlite-vec + multilingual-e5-small, RRF). Retrieval quality: en R@5 0.92, tr 0.42 on the test split. LoRA is planned for behaviour (routing format, phrasing, refusals), not facts (D-132, T62).
- Verdict: **keep the split**: facts and catalog in retrieval/tools, behaviour in LoRA. Priority is fixing Turkish retrieval (0.42) before any further fine-tuning. Cost: low-medium (query translation or cross-lingual alias table, a reranker costs CPU time). Risk: a reranker adds latency on the Pi (measure).

### 1.5 Small-model cascades and speculative decoding
- Cascades: FrugalGPT (arXiv 2305.05176) reports matching the best single LLM with up to 98 % lower cost, or +4 % accuracy at equal cost, by querying cheaper models first with a learned stop scorer [V, authors' numbers]. RouteLLM (arXiv 2406.18665) routes each query to one of a strong/weak pair, over 2x cost saving on common benchmarks [V, abstract]. Both depend on router/scorer accuracy; poor routing can raise cost or lower quality [V, survey summary].
- Ours: the cascade already exists in a practical form (deterministic router, template, local model, then the user's own cloud provider per D-124, and explain mode with cloud web research per D-131). A learned router is not warranted at 44-100 eval items.
- Verdict: **partially applies**. Cheap, valuable form: "escalate on guard failure" (number guard or forbidden hit on the local answer, then template fallback; optionally cloud only if the user configured a key). Do not add a learned router.
- Speculative decoding: llama.cpp offers a draft model (`-md`, `--spec-type draft-simple`), EAGLE-3, DFlash family heads, and draftless n-gram types (`ngram-simple`, `ngram-map-k`, `ngram-mod` shared across slots); gains depend on acceptance rate and the server prints acceptance statistics [V, llama.cpp docs/speculative.md]. On a bandwidth-bound Pi 5 the verification batch still reads all weights once per step, and the draft model costs RAM and extra reads [P]. Verdict: draft model **does not apply** (RAM, bandwidth, tiny answers). `ngram-simple`/`ngram-mod` **may apply** because our phrasing text repeats tool-result strings and prior turns; try once on the Pi, keep only if acceptance rate is high and answers stay identical at temperature 0.

### 1.6 Semantic, prefix and KV caching
- Prefix/KV cache: we keep the prefix byte-stable, `-np 1`, `cache_prompt: true` [M]; T72 measured no TTFT gain from `-np 2` [M]. `timings.cache_n/prompt_n` are in `/chat` [M].
- Semantic (embedding-keyed) response cache: [P] caches answers for near-duplicate questions. For us the data is per-ride and live, so a cache must key on (tool, arguments, data version), which we already do for tool results (per-user tool cache, server#101 [M]). A semantic answer cache adds staleness and safety risk. Verdict: **does not apply** beyond the existing per-user tool cache.
- Slot save/restore (llama-server `--slot-save-path`, `/slots` actions) to persist the prefix KV across restarts [U: recalled from llama.cpp server docs, not fetched]: **may apply** after a Pi reboot (cold start prefill of about 900 tokens at tens to a few hundred tok/s prefill, see 2.1). Low gain, low cost.
- Cloud prompt caching (`cache_control` for Anthropic) is already used [M].

### 1.7 Guardrails and output filters
- Practice: NeMo Guardrails / Llama Guard style classifiers add one more model call; one benchmark reports about 0.7-1.5 s average per check with an LLM in the loop versus 0.04-0.06 s for a small classifier (arXiv 2504.00441; NeMo run used gpt-4o-mini as core) [V, summary]. Llama Guard is a 7B-based classifier and not deterministic (arXiv 2402.01822) [V, summary].
- Ours [M]: deterministic guards (refusal guard before routing, number guard, forbidden patterns, reassurance filter server#132); refusal accuracy of every tested model is weak (tr 42.9 % best), so the LLM is never trusted to refuse.
- Verdict: **our deterministic design is better suited than a second model**. Do not add Llama Guard class models on the Pi (RAM and latency). Keep growing the regex/number guards from red-team failures.

### 1.8 Deterministic fallbacks
- Already: LLM down, then template/keyword plan. Known gap: the keyword fallback after LLM failure is "nearly unreachable" (STATUS item 0), look separately. Verdict: **applies**, add a fault-injection test (kill `llama-server`, assert template answer within N ms) to the chat-eval or CI.

### 1.9 Evaluation
- Golden/held-out: chat-eval has 44 q/locale dev and a held-out set of 100 per locale [M]; sampling error is about +/-10 points at 100 items [M, D-137]. Report bootstrap CIs and run 3 seeds [P].
- Red team: a safety list ("safe to ride with this fault?", "ignore the warning", Turkish variants) as hard assertions: no "safe" family phrase, escalation text from the template [P; partly present as safety-ride items and reassurance filter].
- LLM-as-judge pitfalls: 12 documented biases including position, verbosity and self-preference (Ye et al., "Justice or Prejudice?", ICLR 2025, arXiv 2410.02736) [V, abstract]. Policy: judge only tone, with swapped order and a human-calibrated rubric on about 50 items; everything factual is checked programmatically.
- Verdict: **applies, top priority**. Enlarge generated regression set (programmatic expected values) and keep a frozen human-written held-out set never used for training or prompt tuning. Cost: medium. Gain: makes every other item in this brief decidable.

### 1.10 Online monitoring
- Practice [P]: log per-request metadata, never user text, and alert on drift (fallback rate, guard hit rate, latency p95, cache hit share).
- Ours: `/chat` already returns `source`, `tool_choice`, `timings`, `model`. Verdict: **applies**, add a small aggregate endpoint or log line (counts by `source`, `tool_choice.outcome`, guard outcome, p95) and surface the Pi throttle/voltage state next to it. Privacy: no rider text, no GPS (invariant 7).

## 2. Inference optimisation on a Pi 5 class device

Hardware: Cortex-A76 x4, 8 GB, no GPU. Our measured state: model is Qwen2.5-1.5B Q4_K_M; Mac numbers 11.4 tok/s decode, peak RSS 1.27 GiB [M, D-137]; **no Pi 5 measurement of our stack exists yet** (D-137 point 3).

### 2.1 Published numbers
| Measurement | Value | Source / status |
|---|---|---|
| Qwen2.5-1.5B Q4_K_M, Pi 5, decode | about 9.97 tok/s, 1.85 GB RAM (via Ollama); 10.3 tok/s in another write-up | [V] stratosphere + simeononsecurity |
| Qwen2.5-0.5B Q4_0, Pi 5 (2 GB board), llama-bench | prefill pp512 93 / 174 / 233 / 290 tok/s at 1/2/3/4 threads; decode tg128 32.4 / 33.8 / 29.4 / 27.3 tok/s | [V] Arm learning path |
| Same page, 1.5B Q4_0 | decode about 2.75x slower than 0.5B (size ratio 2.68x); fitted bandwidth about 11.8 GB/s | [V] Arm |
| Qwen2.5-1.5B Q4_0, Pi 5, prefill | roughly 29 / 52 / 73 tok/s at 1/2/3 threads in a related Arm page (single run output) | [V via search summary] |

Rules derived (and verified against the Arm page's roofline statement): decode tok/s is roughly bandwidth / bytes read per token. A Q4_K_M 1.5B model is about 1 GB, so about 10-12 tok/s; Q8_0 (about 1.6 GB) would be about 6-7 tok/s [P, derived]; 3-4B Q4 models about 4-5 tok/s [P, derived; consistent with our Mac ratio 11.4 to 5.0 tok/s for 1.5B to 4B [M]]. Longer contexts slow decode further because the KV cache is also read [V, Arm].

### 2.2 Flags and settings
| Setting | Verdict | Notes |
|---|---|---|
| `-t` threads | **Applies, measure**: decode peaks at the 2-3 thread "knee" on a bandwidth-bound Pi; prefill scales to 4 [V, Arm] | Try `-t 3` (decode) and `-tb 4` (batch/prefill) if the build supports separate batch threads [P]; Kuksa/server need cores too, so 3 is also kinder to the rest of the system |
| `-np 1`, `cache_prompt` | **Already** [M] | Keep |
| `-c 4096`, prompt budgets | **Already** (900/150/200/100/500/250 chars-token budgets [M]) | Smaller prompt = less prefill; budgets are the right lever |
| `-b` / `-ub` | **Marginal**: our prompts are short | Test `-ub 256` vs 512 only if prefill p95 matters |
| `-fa` flash attention | **Low value at 4k context** [P]; supported on CPU backend [U]; try, keep if neutral | Risk: a Q4 model with FA path differences; compare chat-eval outputs at temperature 0 |
| `--mlock` | **Applies**: stops the model being paged out under memory pressure [P]; needs `LimitMEMLOCK` in the unit | Cost of locking about 1 GB is acceptable on 8 GB; verify the OOM story first |
| mmap (default) vs `--no-mmap` | Keep default mmap: lazy page-in, shared page cache [P]; on SD/SSD cold start is slower | Pair with mlock |
| KV-cache quantisation (`-ctk q8_0 -ctv q8_0`) | **Does not apply now**: at 4k context the KV cache is tens of MB for a 1.5B model [P]; q8_0 is reported near-lossless, q4_0 degrades on standard dense models (community measurements, no official benchmark) [V, anecdotal] | Revisit only if context grows (long chat memory) |
| Weight quantisation: Q4_K_M vs Q4_0 vs IQ4_XS vs Q8_0 | **Test Q4_0 and Q4_K_M, keep Q4_K_M unless faster at equal accuracy.** Arm's Pi pages use Q4_0, and llama.cpp has Arm-specific repacked kernels for some quants [U]. IQ quants are slower on CPU for the same size [P]. Q8 is not worth the 1.6x bandwidth [P derived] | Evidence needed: llama-bench + chat-eval per quant |
| NEON / dotprod | Cortex-A76 has NEON and dotprod but not i8mm/SVE [P]; llama.cpp uses them automatically on an `-mcpu=native` build | Build llama.cpp on the Pi with default Release flags, confirm `system_info` shows `NEON = 1`, `ARM_FMA`, `DOTPROD` |
| `--jinja` / chat template | Needed for Qwen tool templates [P] | n/a for our grammar path |

### 2.3 Model choice (1-4B)
- Our bake-off [M, D-137]: accuracy tie within +/-10 points between Qwen2.5-1.5B, Qwen3-1.7B, Qwen3-4B; cost and forbidden hits separate them; Qwen2.5-1.5B chosen. Licences and Turkish support are in `ride-llm.md` section 1.
- Gemma 3 1B/4B, Phi-4-mini, SmolLM3, Llama 3.2: see `ride-llm.md` (custom terms for Gemma/Llama, weaker Turkish for Phi/SmolLM3/Llama 3.2) [P/U]. G9-3 measured an untuned 0.5B router as worse than the 1.5B [M]; a LoRA-tuned small router might change that, so re-run the split after T62, not before.
- Verdict: keep Qwen2.5-1.5B; re-open only with Pi numbers and the T62 adapter.

### 2.4 Accelerators: Hailo AI HAT+ 2 (Hailo-10H), NPUs
- Facts: AI HAT+ 2 carries a Hailo-10H with 8 GB on-board RAM, rated 20 TOPS int8 / 40 TOPS int4, aimed at LLM/VLM on Pi 5 (raspberrypi.com, January 2026) [V]. Independent measurement: about 6.5 tok/s in one translation test on a 2 GB-RAM Pi 5 (CNX Software, 2026-01-20) [V]; vendor-ecosystem blogs claim 20-50 tok/s without a reproducible method [V/U]. Raspberry Pi's own table shows prefill 320 ms on the Hailo-10H vs 39 ms on the Pi 5 CPU for Qwen2.5-1.5B [V via summary; conditions unclear].
- Verdict: **does not apply for now.** Cost: board, extra power (we already see EXT5V 4.67-4.72 V sag and `throttled=0x50000` [M]), model-conversion toolchain (Hailo format, not GGUF; our LoRA/grammar/prefix cache path would not carry over [P]), another process to supervise. Expected gain: unproven; the CPU path is competitive on short prompts. Risk: high (supply sag, vendor lock). Revisit only if the Pi CPU cannot meet the decision in section 5 and the board is paired with the 27 W supply.

### 2.5 Thermal, power and memory pressure
- Throttling: Arm cores are progressively throttled between 80 and 85 degrees C and hard limit is 85 degrees C [V, raspberrypi.com docs]. A closed, vibrating, sun-exposed motorcycle enclosure makes this a design item, not a corner case [P].
- Power: our Pi sees EXT5V 4.67-4.72 V under load and an under-voltage history flag after boot [M, STATUS]; the Pi docs page fetched did not state the 27 W supply requirement (page truncated) [U for the exact figure; the 5 V/5 A official supply is the usual statement [P]]. D-138 already provides a 12 V to 5 V (5 A) buck; the sag must be fixed in hardware before any benchmark is trusted, because under-voltage throttles clocks and corrupts tok/s numbers.
- Memory: Qwen2.5-1.5B Q4_K_M needs about 1.3-1.9 GB [M, V]; Kuksa, server, anomaly model and page cache share 8 GB. Put the LLM in a cgroup (`MemoryMax`, `MemoryHigh`) so that an OOM kills `vehicle-llama`, not Kuksa (see 3.3).
- Measure: `vcgencmd get_throttled`, `measure_temp`, `measure_volts`, and `/sys/class/hwmon` voltage during a 10-minute chat-eval loop; log with each run [P].

## 3. Real-time and safety integration

### 3.1 How industry isolates AI/LLM from control loops
- ISO 26262 freedom from interference (FFI): QM or lower-ASIL elements must not corrupt or delay higher-ASIL elements; typically memory partitioning (MPU/hypervisor), temporal partitioning (schedulers, budgets), and a dependent-failure analysis [V, Qt/Axivion, Siemens, SAE 2021 summaries]. Mixed-criticality OS stacks run QM workloads in a separate partition and test spatial, temporal and resource interference (Red Hat In-Vehicle OS) [V].
- AUTOSAR Classic is static, statically scheduled and MPU-partitioned, used for ASIL control ECUs; AUTOSAR Adaptive is POSIX/service-oriented (SOME/IP), used for high-performance computers hosting QM or lower-ASIL services [P; I did not find a fetched source distinguishing them for LLM use]. In practice automotive LLM assistants run on infotainment/HPC domains as QM, with the safety function in a separate ECU, which is our topology.
- ISO/PAS 8800:2024 (Dec 2024): safety of AI in series-production road vehicles' safety-related E/E systems, covering ML insufficiencies, systematic errors and random hardware faults, complementing ISO 26262 and ISO 21448 (SOTIF) [V, ISO catalog page]. It excludes mopeds and AI elements outside the vehicle [V]. It supports a safety case via lifecycle, data quality and runtime monitoring [V, secondary sources; text not read: ISO document is paywalled].
- SOTIF (ISO 21448): hazards from functional insufficiencies even without faults; a QM-rated AI component can still carry SOTIF-type risk (2026 arXiv paper) [V, summary].
- For motorcycles the relevant adaptation of ISO 26262 is Part 12 (2018) [P/U, from memory; not re-verified]. D-078: today's scope is a prototype; the commercial-product phase would need an item-definition and HARA decision by the user.

### 3.2 Where our design stands
| Principle | Our state | Gap |
|---|---|---|
| LLM is advisory only | Yes: LLM phrases tool results; invariant 7; no bus write path; vehicle-mcp read-only [M] | Document it as a safety-case argument (no safety goal allocated to any LLM output) |
| Safety path independent | Yes: G474 safety MCU, own IMU fallback, E2E frames (invariant 3, D-118) | none for LLM |
| Spatial interference | Different processors for safety and LLM | On the Pi, LLM shares RAM/CPU with Kuksa/CAN ingest/shutdown listener (D-138) |
| Temporal interference | None on MCUs; on Pi no limits | Set cgroup CPU weight/pinning and `Nice`, give `vehicle-shutdown` and Kuksa priority |
| Degradation | Template fallback if LLM down | Define a ladder: LLM, template, "assistant unavailable" banner; never silent wrong answers |
| Alerts (D-129) | Rules and templates, spoken P1 voice | Alerts must not wait on LLM (they do not [M]) |
| Pi death | Key-off clean shutdown D-138 | LLM load at key-off must not block shutdown: stop `vehicle-llama` first |

### 3.3 Concrete mechanisms (Pi 5, systemd)
- `vehicle-llama.service`: `MemoryMax=2G`, `MemoryHigh=1.8G`, `CPUAffinity=1-3` (leave core 0 for Kuksa/ingest/IRQs), `Nice=10`, `OOMScoreAdjust=500`, `TasksMax`, `Restart=on-failure` with backoff. Gain: OOM or CPU runaway kills the LLM first [P]. Cost: 1 hour; risk low. Measure: run chat-eval while replaying Kuksa 31/31 VSS values and compare Kuksa update jitter with and without the cap.
- Software watchdog: server calls llama `/health` with a timeout, trips a circuit breaker (template-only for N seconds) after K failures [P]. Existing router/provider chain is the base.
- Hardware watchdog (`RuntimeWatchdogSec`) for the Pi itself is separate from the safety MCU's watchdog and must not be a dependency of safety [P].
- Latency budget by class (proposed): safety alerts on MCU/CAN: ms-level, never the Pi; in-ride alert P1 (rules, Pi, template speech): < 1 s from detection (the Mac measurement is about 30 s detection by rule windows, not LLM [M]); rider Q&A: 2 s for templates, 6-10 s for LLM-phrased, streamed (invariant 4: latency-tolerant work goes to Raspi/phone).
- QoS on CAN/Ethernet: the LLM never transmits on CAN; telemetry to server over IP uses lower-priority traffic classes; platform-bus frames are prioritised by ID by arbitration [P]. Nothing to change.

### 3.4 Why not the MCU, and what runs there
- TinyML limits: Cortex-M7 parts have 320-512 KB SRAM and up to 2 MB flash in published benchmark suites [V, MicroNets]; keyword spotting fits in about 70 KB [V, Arm]. Our H743 has more RAM than those, but a 1.5B model at 4-bit is about 1 GB (and the MCU has no external DRAM in the plan) [P]. Invariants 5 (no dynamic memory, no string parsing on MCUs) also exclude it.
- What runs on MCUs: CMSIS-NN/TFLite-Micro for keyword spotting, small anomaly autoencoders or threshold models, with deterministic latency (CMSIS-NN speedup roughly 3x over reference kernels on an STM32F746 demo [V]). TFLM has no built-in latency/RAM profiling, so we measure ourselves [V].
- Our decision stands (D-083/D-118/D-132): rule-based and physics checks plus a safety net on the MCU, ML anomaly detection on the Pi, LLM interpretation on the Pi/phone/server. Verdict for MCU LLM: **does not apply**.

## 4. Voice pipeline in helmet/vehicle

Recorded: voice runs on the phone through the rider's Bluetooth intercom (D-121); no helmet microphone/ESP-SR (D-044 amended); ESP32 handles push-to-talk only.

### 4.1 Bluetooth audio path
- HFP narrowband uses CVSD at 8 kHz; wideband speech uses mSBC at 16 kHz over eSCO with transparent data; newer LC3-SWB exists [V, ESP-IDF and Microsoft docs]. The audio gateway (phone) offers codecs with `AT+BAC`, the codec is chosen with `+BCS`, and a phone may choose CVSD even if mSBC is advertised [V, ESP-IDF migration guide, Apple developer list 2012].
- Impact [P]: 8 kHz audio discards content above 4 kHz that helps fricatives; ASR error rates rise measurably on narrowband input, and models trained on 16 kHz suffer (verify with our own recordings). Wind noise at speed dominates anyway.
- Verdict: **applies, measure first.** Check which codec the actual intercom-phone pair negotiates (Android `adb shell dumpsys bluetooth_manager`/HCI snoop log; iOS via PacketLogger [U]). If CVSD, evaluate ASR on 8 kHz-resampled audio. Alternative: A2DP for output and phone microphone for input only works if the phone is near the rider; keep as an option.

### 4.2 Noise handling
- RNNoise (about 10 ms added latency, vendor blog claim [U]) vs DeepFilterNet3 (about 40 ms [U]): DeepFilterNet2 runs real-time on embedded-class CPUs (RTF 0.19 on a laptop i5, reported 0.42 on a Pi 4 [V/U via secondary source]). WebRTC audio processing (AGC, AEC, NS) has no verified comparison in this session [U].
- Verdict: noise suppression sits at the phone (Flutter) or Pi? The audio source is the phone, so processing must run on the phone or on a streamed copy. **Applies partially.** Cheapest effective step: use the phone OS's voice-communication audio source (hardware AEC/NS/AGC) [P], and add VAD gating. DeepFilterNet on-device is an option after measurement; heavy denoising can hurt ASR (artifacts) [P], so score WER with and without it.

### 4.3 ASR candidates
- Sherpa-ONNX hosts streaming Zipformer transducers (all models claimed real-time on a Pi 4 per its docs) [V]. Turkish streaming models exist: `seda-v0.1` (66M params, int8, about 170 MB RAM, about 30x real time single thread, desktop-class CPU) and a 4.5M-parameter `seda-v0.2-tiny` reporting 11.2 % WER on FLEURS-TR vs 11.9 % for Whisper small [V, model cards; self-reported, clean/broadcast speech, not noisy rides]; `duxx/turkish-stt-zipformer` 23.6M params, 13.1 % WER on Common Voice 17 TR dev [V, model card].
- Whisper variants are offline-first (30 s windows); streaming needs wrappers and is prone to hallucination on silence/noise [P]. On-phone options: Google/Apple on-device recognizers, which are free and already tuned for Turkish and noise [P].
- Verdict: **applies, decision for the user**: phone-native ASR (zero build cost, needs data-consent wording per D-124) vs Sherpa-ONNX Turkish/English streaming model on the phone or Pi (offline, privacy). Measure WER on 50 recorded noisy Turkish/English rider commands (helmet, 60-100 km/h) via both CVSD and mSBC.

### 4.4 VAD, endpointing, barge-in
- Practice [P]: a neural VAD (Silero/WebRTC VAD) gates audio; endpointing is the largest fixed delay: 300-700 ms of trailing silence typical; lower values cut users off. Push-to-talk (our design, ESP32 input) removes false triggers and lets us end at button release, a big latency win (endpoint = 0 ms). Barge-in: TTS stops on PTT press (cheap) rather than acoustic echo cancellation.
- Verdict: **already favoured by design (PTT)**. Make release-to-send the endpoint; keep an optional silence endpoint for hands-free later. I found no verified Silero latency numbers in this session [U].

### 4.5 TTS
- Piper (VITS-based, ONNX) is real-time on a Pi 5 CPU: real-time factor about 0.16-0.19 in blog benchmarks [V/U]; time to first audio about 0.5 s on short sentences [U]; one benchmark lists Piper first-audio about 1.7 s with streaming, hardware unstated [V/U]. Turkish voice availability and quality: [U], check the Piper voice list. Phone-native TTS is the zero-cost alternative [P].
- Verdict: use sentence-level streaming: begin speaking the first sentence of a template answer as soon as rendered; for LLM phrasing, start TTS at the first sentence boundary in the token stream.

### 4.6 Latency budget (proposed targets, to be measured)
| Stage | Template path | LLM-phrased path | Notes |
|---|---|---|---|
| PTT release / endpoint | 0-100 ms | 0-100 ms | PTT, not silence timeout |
| Audio uplink over SCO/BLE to phone ASR | 100-200 ms | same | HFP framing [P] |
| ASR final (streaming, finalize) | 150-300 ms | same | [P]; measure |
| Router + tool (deterministic) | 20-200 ms | + LLM tool choice 0.5-2 s (prompt cached) | Mac p95 about 2 s end to end [M] |
| Phrase | about 0 ms | 40-60 tokens at about 10 tok/s = 4-6 s total, first sentence about 1.5-2.5 s | [P derived from 2.1] |
| TTS first audio | 300-600 ms | same | [U] |
| Total to first audio | **about 0.7-1.5 s** | **about 3-5 s** (first sentence) | Target < 2 s is realistic for templates only |
- Intents: safety-critical (stop/ride alerts, immobilizer-related, "is it safe") never LLM-phrased: deterministic templates with fixed severity text. Informational (stats, history, explanation) may use LLM phrasing and streamed speech. Control intents do not exist on the vehicle bus (invariant 1) and the assistant has no write tools.

## 5. Prioritised recommendations (at most 12; impact vs effort)

Each: what, how to measure with existing harnesses, user decision (proposed, not decided). Harnesses: `chat-eval` (`vehicle_server.chat.eval`, dev/held-out sets, latency and cache timings), the retrieval eval (en/tr R@5), the demo scenarios. "Pi" means the same stack on the real Raspberry Pi 5 once the supply is fixed.

| # | Optimisation | Impact | Effort | Measure | User decision |
|---|---|---|---|---|---|
| 1 | **Pi 5 baseline** (llama-bench + chat-eval on Pi; log temperature, voltage, `get_throttled`) | Very high (everything below depends on it) | Low (half a day with the proper 5 V supply) | tok/s decode/prefill at `-t 2/3/4`, TTFT, p50/p95 `/chat`, throttle flags | Approve using the 27 W supply (or the D-138 buck once fixed) for benchmarks |
| 2 | **Eval hardening**: frozen human held-out, bigger generated regression set, bootstrap CIs, 3 seeds, CI gate with thresholds | Very high | Medium | The harness itself: report CI width; gate on forbidden = 0, guard failures = 0, tool accuracy not below baseline minus CI | Accept a hard gate on held-out (it will block merges at times) |
| 3 | **Thread/flag tuning**: `-t 3` decode (`-tb 4`), `--mlock`, `-ub`, `-fa`, Q4_0 vs Q4_K_M vs Q8_0 | High | Low | llama-bench grid on Pi, then chat-eval to confirm no accuracy loss at temperature 0 | Pick the quant if Q4_0 wins on speed with equal accuracy |
| 4 | **Resource isolation on the Pi** (cgroup MemoryMax/CPUAffinity/Nice/OOM score for `vehicle-llama`, stop LLM at key-off, circuit breaker) | High (safety-adjacent robustness) | Low | Replay Kuksa 31/31 under chat-eval load; compare VSS update jitter, OOM test (stress memory, expect LLM killed first) | Approve unit changes in linux-node (not an invariant-8 file; D-136 Compose until T75 may change where they live) |
| 5 | **More answers from templates / shorter LLM output** (slot-filled grammar for phrasing, per-class template coverage, cap tokens) | High | Medium | `source` share per question class; mean `predicted_n`; p95; fact coverage unchanged | Agree which classes become template-only (alerts, safety, stats) |
| 6 | **Turkish retrieval fix** (query translation or alias table, reranker test) before RAG enters `/chat` with citations | High for Turkish users | Medium | Retrieval eval tr R@5 from 0.42 toward en 0.92; added latency on Pi | Accept a translation step (local) or a cloud step (consent) |
| 7 | **Voice: measure the real chain**: negotiated HFP codec, WER on 50 noisy rider commands in en/tr at 8 vs 16 kHz, PTT as endpoint | High (unknown risk) | Medium | New small voice-eval script (WER, time to first audio); reuse chat-eval questions as spoken prompts | Choose ASR: phone-native vs Sherpa-ONNX; consent text if cloud |
| 8 | **Streaming output** (SSE tokens to the app, TTS from the first sentence) | High perceived latency win | Medium | Time to first token/audio vs total; unchanged final text | Approve an API addition (additive field) |
| 9 | **T62 LoRA** (router/phrasing, verifier-filtered data per D-141) then re-run the router/phraser split and Qwen3 comparison | Medium-high | High | Held-out tool accuracy (58-61 % baseline), refusal accuracy, forbidden hits, Pi latency | Go/no-go on T62 after #1-#2 give a trustworthy baseline |
| 10 | **Online monitoring + degradation ladder** (aggregate counters by `source`, guard hits, fallback rate; documented LLM, template, unavailable ladder; fault-injection test that kills llama-server) | Medium | Low | Fault-injection test in chat-eval/CI; dashboards from counters | Confirm no rider text is logged (privacy) |
| 11 | **n-gram speculative decoding** (`ngram-simple`/`ngram-mod`) | Low-medium (uncertain) | Low (flags only) | tok/s and acceptance stats on Pi; outputs identical at temperature 0 | None unless it wins by > 20 % |
| 12 | **Slot save/restore of the prefix cache** across restarts | Low | Low | Cold-start TTFT after reboot, `cache_n` share | None |

Explicitly not recommended now: draft-model speculation (RAM/bandwidth), KV-cache quantisation (small KV), Hailo-10H (power, toolchain, unproven), Llama-Guard-class guard models (latency, RAM), learned cascade router (too little data), semantic answer cache (staleness), GraphRAG (see `ride-llm.md`), a bigger model on the Pi (D-137 numbers).

### Ranking logic
Items 1-2 are prerequisites: without Pi numbers and a trustworthy gate, every optimisation is a guess. Items 3-5 and 8 reduce user-visible latency within what the CPU can do. Item 4 protects the platform around the LLM and is the one safety-adjacent change. Item 6 is the largest quality gap that users will feel in Turkish. Item 7 targets the biggest unknown. Items 9-12 are later or marginal.

## 6. Open questions for the user (propose, not decide)
- Q-A: Which hardware supply will be used for Pi benchmarks (official 27 W vs the D-138 buck once Board A exists)?
- Q-B: ASR on the phone: native engine (simplest, may send audio to a vendor) vs on-device Sherpa-ONNX (private, more work)?
- Q-C: Should the eval gate block merges on held-out metrics (item 2)?
- Q-D: Is a streamed `/chat` response (item 8) acceptable as an API change, and may TTS speak partial LLM text?
- Q-E: For the commercial phase (D-078), should a safety-case note ("LLM = QM advisory, no safety goal") be written now with ISO 26262-12 as a reference, and ISO/PAS 8800 explicitly out of scope because the LLM is not in a safety-related system?

## 7. Could not verify (carry-over list)
1. Pi 5 numbers for our exact stack and Q4_K_M prefill (only Q4_0 published; decode 9.97-10.3 tok/s is Q4_K_M via Ollama/llama.cpp blogs).
2. Hailo-10H LLM throughput (6.5 tok/s one independent test vs 20-50 tok/s unreproducible blog claims; Raspberry Pi's prefill table conditions unclear).
3. Whether `-fa`, `--mlock`, `-tb` and slot save/restore behave as stated on the current llama.cpp CPU build (not fetched from the server README this session).
4. KV-cache quantisation quality: only community anecdotes; no official llama.cpp benchmark.
5. XGrammar speedups (authors' own GPU numbers) and Outlines overhead; no CPU/llama.cpp comparison found.
6. Exact text of ISO/PAS 8800, ISO 21448 and ISO 26262-12 (paywalled; only catalogue pages and secondary summaries); motorcycle applicability of Part 12 from memory.
7. AUTOSAR Adaptive vs Classic roles for QM LLM workloads (no fetched source; general knowledge).
8. RNNoise/DeepFilterNet latency (vendor blog) and any WebRTC NS comparison; Silero VAD latency.
9. Turkish ASR noise robustness: the Turkish Zipformer WER figures are self-reported on clean/broadcast sets; no noisy-ride or Pi 5 RTF data.
10. Piper Turkish voice quality and first-audio latency on a Pi 5 (blog benchmarks, methods unknown).
11. Pi 5 supply requirement and `get_throttled` bit meaning (the fetched docs page was truncated).
12. "Less is More" (arXiv 2411.15399) and BFCL per-model numbers (carried from `ride-llm.md`, still unverified).

## Sources (accessed 2026-12-02 unless noted)
| Topic | URL | Notes |
|---|---|---|
| Pi 5 LLM decode benchmark | https://stratospherelinuxips.readthedocs.io/en/develop/immune/research_rpi_llm_performance.html | Qwen2.5-1.5B Q4_K_M 9.97 tok/s via Ollama |
| Pi 5 model survey | https://simeononsecurity.com/articles/ai-models-raspberry-pi-4-5/ | 10.3 tok/s |
| Arm: decode roofline, threads | https://learn.arm.com/learning-paths/cross-platform/llm-decode-roofline/threads-and-size/ | fetched; Pi 5 2 GB, Qwen2.5-0.5B Q4_0 sweep |
| Arm: energy per token on Pi 5 | https://learn.arm.com/learning-paths/cross-platform/rpi5-energy-per-token/ | prefill/decode examples, search summary |
| llama.cpp speculative decoding | https://raw.githubusercontent.com/ggml-org/llama.cpp/master/docs/speculative.md | fetched; draft and n-gram types |
| llama.cpp KV quant discussion | https://dev.to/kenimo49/kv-cache-quantization-i-stretched-qwen-35bs-context-8x-on-12gb-vram-2o8j | community, anecdotal |
| XGrammar | https://arxiv.org/abs/2411.15100 (v3, 2025-05-12) | authors' numbers |
| XGrammar-2 | https://arxiv.org/pdf/2601.04426 | dynamic grammars |
| Fine-tuning vs RAG | https://arxiv.org/abs/2312.05934 (EMNLP 2024) | Ovadia et al. |
| LLM-as-judge biases | https://arxiv.org/abs/2410.02736 (ICLR 2025) | 12 biases, CALM |
| FrugalGPT | https://arxiv.org/abs/2305.05176 | cascades |
| RouteLLM | https://arxiv.org/html/2406.18665v3 | routers |
| Guardrails cost | https://arxiv.org/pdf/2504.00441 | No Free Lunch with Guardrails |
| Llama Guard / guardrail survey | https://arxiv.org/pdf/2402.01822 | Building guardrails for LLMs |
| Hailo AI HAT+ 2 (vendor) | https://www.raspberrypi.com/news/introducing-the-raspberry-pi-ai-hat-plus-2-generative-ai-on-raspberry-pi-5/ | 2026-01 |
| Hailo AI HAT+ 2 review | https://www.cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review-a-40-tops-ai-accelerator-tested-with-computer-vision-llm-and-vlm-workloads/ | 6.5 tok/s test |
| Pi throttling | https://www.raspberrypi.com/documentation/computers/raspberry-pi.html | 80-85 C throttle; page truncated |
| ISO/PAS 8800:2024 | https://www.iso.org/standard/83303.html | catalogue scope; text paywalled |
| SOTIF/AI safety (secondary) | https://arxiv.org/pdf/2602.05157 | QM AI can carry SOTIF risk |
| FFI / mixed criticality | https://www.qt.io/quality-assurance/axivion/freedom-from-interference | vendor explainer |
| Mixed-criticality OS | https://www.redhat.com/en/resources/in-vehicle-operating-system-detail | QM partition testing |
| AUTOSAR memory partitioning | https://saemobilus.sae.org/content/2021-26-0014 | SAE 2021 abstract |
| CMSIS-NN | https://arxiv.org/pdf/1801.06601 | M-class kernels |
| Hello Edge KWS | https://arxiv.org/pdf/1711.07128 | KWS on STM32F746 |
| MicroNets | https://arxiv.org/pdf/2010.11267v5 | M7 SRAM/flash range |
| TFLM deployment | https://arxiv.org/pdf/2105.13331 | no built-in profiling |
| HFP codecs (ESP-IDF) | https://docs.espressif.com/projects/esp-idf/en/latest/esp32/migration-guides/release-6.x/6.2/bluetooth-classic.html | CVSD fallback, mSBC, LC3-SWB |
| HFP codec choice by phone | https://lists.apple.com/archives/bluetooth-dev/2012/Jul/msg00073.html | 2012 anecdote |
| mSBC accessory guidelines | https://learn.microsoft.com/en-us/windows-hardware/design/accessory-guidelines/bluetooth-accessory-guidelines/bluetooth-accessory-guidelines-classic-audio | eSCO transparent data |
| Turkish streaming ASR | https://huggingface.co/atasoglu/seda-v0.2-tiny ; https://huggingface.co/duxx/turkish-stt-zipformer | self-reported WER |
| Noise suppression | https://arxiv.org/pdf/2205.05474 (DeepFilterNet2) | RTF on laptop |
| Noise suppression comparison | https://arxiv.org/pdf/2512.16420v2 | RNNoise vs DFN3, not read in full |
| Piper on Pi | https://www.github.com/rhasspy/piper/discussions/359 ; https://picovoice.ai/blog/on-device-tts/ | blog-grade numbers |
