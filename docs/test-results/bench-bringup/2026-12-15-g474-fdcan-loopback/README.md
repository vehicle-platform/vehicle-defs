# 2026-12-15: NUCLEO-G474RE FDCAN1 internal loopback through the hal/can port

Runbook `two-board-bringup-runbook.md` section 4 step 4: the G474 counterpart of the rt-core FDCAN loopback (section 3). Procedure and pass values: `vehicle-safety-node/tests/bench/fdcan_loopback.md`. Same board, tools and option bytes as the run of the same day ([2026-12-15](../2026-12-15/README.md)); ST-LINK USB power only, nothing wired, the controller in internal loopback (PA12 recessive).

## Image

`vehicle-safety-node` commit `73ab8b5` (PR #38), `cubemx/` Debug with `-DSAFETY_FDCAN_LOOPBACK_TEST=ON`, flash 33420 B. Read with `STM32_Programmer_CLI -c port=SWD mode=HOTPLUG -r32 <can_selftest_result> 48`.

## Result

```
0x20000498 : FDC40001 FDC400D1 000001FF 00000016
0x200004A8 : 00000001 00000001 0000000B 00000001
0x200004B8 : 00000001 00000002 00000522 00002001
```

| Word | Value | Pass value | |
|---|---|---|---|
| `magic` / `state` | 0xfdc40001 / 0xfdc400d1 | same | pass |
| `passed` | 0x1ff | 0x1ff (nine steps) | pass |
| `tx_accepted` | 22 | 22 | pass |
| `tx_cancelled` | 1 | 1 | pass |
| `tx_refused_full` | 1 | 1 | pass |
| `rx_safety` / `rx_qm` | 11 / 1 | 11 / 1 | pass |
| `rx_lost_safety` | 1 | 1 or more | pass |
| `bus_off` | 2 | 2 (forced stops of step 8) | pass |
| `max_send_cycles` | 1314 (7.7 us at 170 MHz) | recorded | - |
| `restart_cycles` | 8193 (48 us) | recorded | - |

After the run: reset cause software (the flash), `hw_config_flags` 0, no reset loop.

## Earlier images of the same session (superseded, kept for the record)

- Tx FIFO mode, eight steps (before the safety review): `passed` 0xff, `tx_accepted` 14, `rx_safety` 9, worst send 1246 cycles. The review found that TXBCR cancellation is not specified for Tx FIFO mode (MAJOR-1); the port now runs the elements as a Tx queue.
- Tx queue with the first guard against a latched cancel request: step 4 failed (`passed` 0x0f). The cancel of a pending element finishes within a few cycles and the queue hands that same element back as the put index; the guard refused that case. The guard now checks whether a cancel request still reads latched on the put element. Step 4 also writes a cancel request to the idle elements first and shows that it does not kill a later frame.

## Open

The no-ACK (error-passive) run, a real bus-off with the backoff on a logic analyser and the two-board reconnect need a second node (runbook section 5). Scope check of the outputs from the first run is still open.
