# Documentation Index — where to look for what

**Decisions first stop:** `DECISIONS-INDEX.md` (generated, one line per decision with its line number in `DECISIONS.md`, plus the provisional decisions awaiting the user and the open questions). Read it instead of `DECISIONS.md`, then `Read` only the entry you need with `offset`.

**Rule (for Claude):** start with `ARCHITECTURE.md` + `DECISIONS.md`. The raw docs below are large (~2,800 lines in total), so read only the needed section with `Read offset/limit`, or ask the `docs-researcher` agent. Line numbers are as of 2026-11-19. If a doc changes, refresh them with `grep -n '^#' <file>`.

Authority order: `DECISIONS.md` > `ARCHITECTURE.md` > other English docs. For vehicle facts, `uds/vehicle_cl250.yaml` beats `legacy-telemetry-notes.md`. `archive/` is not read by Claude (D-038).

| File | Status | Use for |
|---|---|---|
| `ARCHITECTURE.md` | **Authoritative (summary)** | Units, buses, CAN ID plan, E2E, codegen pipeline, layers, data flows, CI pyramid |
| `DECISIONS-INDEX.md` | Generated index | Scannable list of D-xxx / open Q-xxx with line numbers (`python3 scripts/decisions_index.py`) |
| `DECISIONS.md` | **Authoritative** | Decisions (ADR D-xxx) + open questions (Q-xxx) |
| `hardware-architecture.md` | Detail (rationale); **bus topology superseded** by ARCHITECTURE §3 | Subsystem rationale, references, Phase 2 list |
| `vehicle-work-plan.md` | On-vehicle plan (bus access per D-037) | CL250 data, mounting, field test protocols T0-T4, virtual dyno |
| `phase0-data-collection-plan.md` | Authoritative (data), superseded in part (D-032, D-045) | Recording format, metadata schema, work packages WP-1..WP-7 |
| `feature-pool.md` | Pool | All feature candidates (IDs F1.., K1.., ...), open-source references |
| `hardware-procurement-list.md` | Current (v3.3, 2026-12-10; v3.1 2026-11-19, D-072/D-073, D-082, D-118) | Full parts list by purchase wave, with Turkish store links and prices, items on hand |
| `hardware-integration.md` | Working guide (2026-10-03, figures 2026-11-12) | Phase 0 on-vehicle build and the H743 + G474 target build (D-118): parts, wiring, 13 figures in `img/hardware/` (§0 index: system, power, Main Box layout, pin map, CAN topology, placement, IMU boxes, Phase 0 wiring, immobilizer, LED ring/dead-man, Pi 5 box, gates, harness), connector/cable plan §3.5, placement + measurement sheet §4.1, box layout §4.2, bring-up gates, first measurements, open items |
| `hardware-procurement-addendum.md` | New (2026-12-01, D-142) | Service ports, mounting, EMC parts, drilling tools, DT status, bench tools; next to the procurement list |
| `hardware-bringup-test-plan.md` | New (2026-12-01) | Breadboard sensor sheets (T1-T19) and system tests (S1-S9), pass criteria, order of work |
| `breadboard-plan.md` | New (2026-12-15), working checklist, **not a decision** | Wiring tables for every sensor and output of both Nucleos (MCU pin + morpho connector pin), USB-powered stages in bring-up order, desk battery-sense circuit, the power chain off the breadboard (gate B1), and how the battery is connected last; six generated layout figures in `img/breadboard/` |
| `two-board-bringup-runbook.md` | New (2026-12-10), working checklist, **not a decision** | One bench session: H743 + G474 flash, boot checks, FDCAN loopback, first platform-bus link, what to record, stop conditions; CAN transceiver plan B (no-purchase wired-AND link PROVISIONAL, purchasable 3.3 V parts) |
| `vehicle-data-catalog.md` | Working list (2026-10-15), **not a decision** | Every signal read today, pollable, discoverable or derivable; standard data outside the polled table; on-bike proprietary-DID discovery procedure; vehicle bus load; switch/ABS acquisition paths; per-repo code coverage |
| `test-results/` | Measured results (evidence, baselines) | One folder per test family, dated run folders with raw output; `llm-bench/` = rider-assistant LLM runs (D-121, D-124) |
| `ideas/*` | Idea notes (drafted with Gemini, 2026-10-05), **not decisions** | `can-data-expansion.md` (CAN/UDS expansion, tasks V-01..V-16), `mcp-scenarios.md` (vehicle-mcp scenarios), `vehicle-signal-taxonomy.md` (groups G/I beyond the CL250, scale tiers, anomaly-model direction; Antigravity, 2026-10-18), `can-analyzer-master-plan.md` (CAN analyzer benchmark and phased plan; Antigravity, 2026-10-19; the repo itself is D-081), `physics-informed-anomaly.md` (D-083 stage 0 physics models, D-084 fault-catalog schema and the deep-research brief), `cl250-technical-baseline.md` (CL250 electrical figures, mostly CONFIRM; Antigravity, 2026-10-20), `ride-summary-did-layout.md` (C3 part 2b proposal for the 0xFD40-0xFD4E ride-summary DID layouts; Claude, 2026-10-26, awaiting the user), `derived-thresholds-research.md` (research brief to replace the D-103 provisional derived-signal thresholds; Claude, 2026-11-05), `node-health-vss.md` (Q-016: per-node heartbeat signal names + `Vehicle.Motorcycle.Nodes.*` paths for the linux-node health panel; Claude, 2026-11-11, awaiting the user), `ride-llm.md` (research brief behind D-132: small domain LLMs, LoRA/MLX, provider terms on training data, hybrid RAG, knowledge-graph tools, eval hardening, Pi 5 serving, staged roadmap and learning path; Claude, 2026-11-26), `assistant-memory-and-alerts.md` (research brief behind D-128/D-129: chat memory tiers, llama.cpp and cloud prompt caching, no-dead-end answers, in-ride alert HMI and transport; Claude, 2026-11-25), `validation-plan.md` (evidence levels L1–L4, claim-by-claim evidence matrix, first real-ride replay protocol, bench-only fault injection, and `test-results/` provenance labels; Gemini, 2026-11-26). Each lists its known conflicts with recorded decisions at the top; nothing applies without a D-xxx |
| `ideas/llm-edge-engineering.md` | Research brief, **not a decision** | Edge LLM engineering: architecture patterns, Pi 5 inference tuning, safety isolation, voice pipeline, ranked recommendations; Claude, 2026-12-02 |
| `h743-pin-plan.md` | Proposal v0.3 (2026-12-02; v0.1 2026-11-19), **not a decision** | Roadmap S2/T21: NUCLEO-H743ZI pin plan for rt-core (single Cortex-M7, D-118), from ST's open pin data; to be checked in CubeMX (T6) + UM1974 by the user |
| `g474-pin-plan.md` | Proposal v0.1 (2026-11-19), **not a decision** | Roadmap S2/T21: NUCLEO-G474RE pin plan for the safety MCU on the platform bus (D-118; fallback G431RB); to be checked in CubeMX (T6) + UM2505 by the user |
| `e2e-profile.md` | **Authoritative (spec, short)** | E2E frame layout, CRC, counter, receiver statuses, timeouts (D-005, D-026) |
| `legacy-telemetry-notes.md` | Reference (short) | Legacy HondaCl250_Telemetry facts per D-023: UDS state machine, NRC table, bus-off backoff, ISO-TP first-frame pitfall, ESP32-S3 pin map, discrepancies, accepted security risks, legacy test coverage |
| `archive/tr/*` | Turkish originals + the two advisor documents (D-038) | **Not read by Claude.** Ç1-Ç8 are in `ARCHITECTURE.md` §9 |

## hardware-architecture.md (902 lines)

| Lines | Section |
|---|---|
| 13-99 | §1-5 philosophy, units (superseded in part by D-072/D-073), chip choices, CAN rules, latency (bus topology: see ARCHITECTURE §3) |
| 100-195 | §5b.0-0c context classification, conditioning factors, context bus |
| 196-246 | §5b.1 blind spot monitoring (BSM) |
| 247-292 | §5b.2 cornering safety (3 layers) |
| 293-340 | §5b.3 immobilizer, park mode, power board (former io-node, D-072) |
| 341-386 | §5b.4 display / LED ring / profile pages |
| 387-421 | §5b.4a helmet unit: visor HUD, microphone, voice (D-073) |
| 422-494 | §5b.5 lane departure warning (LDW) |
| 495-513 | §5b.6 voice commands (ESP-SR) |
| 514-572 | §5b.7 vehicle-mcp, privacy |
| 573-624 | §5b.8 linux-node SDV layer, Raspi power/thermal |
| 625-672 | §5b.9 anomaly model + validation protocol |
| 673-692 | §5b.10-11 virtual dyno, comfort/energy/driver assistance |
| 693-728 | §6-7 module vs chip, staged rollout |
| 729-790 | §8-9 repo structure, dependency direction, setup order |
| 791-860 | §9b HIL bench |
| 861-902 | §10 Phase 2, eliminated items, open notes |

## vehicle-work-plan.md (673 lines)

| Lines | Section |
|---|---|
| 19-92 | §2 CL250 data, ratios, wheel radius, speed formula |
| 93-202 | §3 on-vehicle hardware (DUT, CAN + bus safety note 3.2, power, IMU, GPS, microphone) |
| 203-231 | §4 wiring, EMC, sleep current |
| 232-291 | §5 parameter measurement, **5.5 CAN signal map extraction (274)** |
| 292-349 | §6 data collection: signals, metadata, storage |
| 350-422 | §7 field test classes T0-T4 |
| 423-475 | §8 virtual dynamometer protocol |
| 476-548 | §9-11 assistant profiles, modification experiments, real dyno |
| 549-587 | §12 legal/safety framework |
| 588-673 | §13-16 BOM, schedule, risks, deliverables |

## phase0-data-collection-plan.md (278 lines)

Superseded-in-part note (D-032, D-045) at the top, line 5 · §1 work packages 27-40 · §3 data schema 76-124 (format decision 111) · §4-8 WP-3..WP-7 125-206 · §9 hardware 207-252 · §10-11 effort, next 253-278

## feature-pool.md (642 lines)

§1-13 categories 26-329 (vehicle functions §9 173, comfort/energy §9c 223, vision §10 254) · §14 top ten 330 · §15 out of pool 350 · §16 prioritization 363 · §17 hardware analysis 379-422 · §18 open-source ecosystem 423-642 (SDV §18.3 464, test/sim §18.5 497, data/ML §18.6 513, reference projects §18.7 528, costs §18.9 563)

## hardware-procurement-list.md (308 lines)

On hand 21 · Part 1 core, power chain, boards A/B/C1/C2, boxes 37 · Part 2 anomaly sensors 105 (2A 109, 2B 119, 2C 137, 2D boxes 149) · Part 3 safety MCU 169 (3A 173, 3B camera 193, 3C boxes 200) · Part 4 helmet 217 · Part 5 Pi 5 + HIL 242 (5A 244, 5B 257) · board/box master reference 271 · budget 293 · removed from v1.0 303

## hardware-integration.md (444 lines)

§0 figures 5-24 · §1 what this build is 25-49 · §2 parts 50-72 · §3 electrical 73-190 (CAN 77, power 90, IMU/display/GPS 99, harness 106, connector and cable plan 129) · §4 mechanical 191-265 (placement 204, Main Box layout 255) · §5 firmware setup 266-282 · §6 bring-up gates 283-300 · §7 first measurements 301-409 (7.1 315, 7.2 340, 7.3 354) · §8 safety rules 410-417 · §9 data handling 418-424 · §10 open items 425-441 · §11 move to rt-core 442-444

## h743-pin-plan.md (104 lines)

Intro, sources 1-28 · §1 port ownership and DMA 29-37 · §2 board-reserved pins 38-53 · §3 rt-core pins 54-83 · §4 duplicate and reserved check 84-94 · §5 checks before it becomes a decision 95-104

## g474-pin-plan.md (103 lines)

Intro, sources 1-35 · §1 BOOT0 warning (PB8) 36-43 · §2 board-reserved pins 44-59 · §3 safety-node pins 60-82 · §4 duplicate and reserved check 83-94 · §5 checks before it becomes a decision 95-103

## archive/tr/ (for the user; not read by Claude, D-038)

- `bitirme-projesi-kapsam.md`: thesis scope (§5 Ç1-Ç8 / G1-G5), validation, 14-week schedule, risks
- `bitirme-raporu-hoca-sunumu.md`: advisor report (methodology, MCU adequacy, HIL, scalability)
- the Turkish originals of the English docs (not maintained)
