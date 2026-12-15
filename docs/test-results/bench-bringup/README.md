# Bench bring-up runs

Runs of `../../two-board-bringup-runbook.md` (bring-up plan S1-S3, roadmap T6/T13b/T90): flashing, boot checks, option bytes, FDCAN loopback and the first platform-bus link of the NUCLEO-H743ZI (rt-core) and the NUCLEO-G474RE (safety-node). Bench only: nothing is connected to the bike. One dated folder per session.

| Run | Boards | Scope | Result |
|---|---|---|---|
| [2026-12-15](2026-12-15/README.md) | G474 (MB1367D) | runbook section 4 steps 1-3: Debug image flash, option bytes, boot check | pass (no internal loopback image yet; scope check of the outputs open) |
| [2026-12-15-g474-fdcan-loopback](2026-12-15-g474-fdcan-loopback/README.md) | G474 (MB1367D) | runbook section 4 step 4: FDCAN1 internal loopback through the hal/can port (safety-node#38) | pass (nine steps; second-node tests open) |
