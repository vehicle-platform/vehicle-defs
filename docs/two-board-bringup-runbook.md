# Two-board bring-up runbook: NUCLEO-H743ZI + NUCLEO-G474RE (one bench session)

> **Status:** working checklist, 2026-12-10, **not a decision**. Executes bring-up plan S1-S3 (`hardware-bringup-test-plan.md`), roadmap T6/T13b/T90. Both CubeMX images are UNVERIFIED ON HARDWARE (`vehicle-rt-core/cubemx/README.md`, `vehicle-safety-node/cubemx/README.md`). Reference docs are linked by path, not copied: follow them for the details. Stop at the first failed step and write down what you saw before changing anything.

## 0. Rules for the whole session

- Bench only. Nothing is connected to the bike, the vehicle bus or the ECU. Power from USB (ST-LINK) only.
- Never commit local edits made for the bench (bit-rate changes, loopback switches). Results go to `docs/test-results/` (section 6).
- Safety-critical init (clock, reset, option bytes, linker script) is invariant 8: any change found necessary here goes through `safety-reviewer` before it is committed.

## 1. Prerequisites

1. **Tools:** `openocd` 0.12 (H743), STM32CubeProgrammer CLI (`STM32_Programmer_CLI`, the G474 option bytes), `arm-none-eabi-gcc` + CMake + Ninja, a logic analyzer or scope (3.3 V, at least 2 channels), a multimeter, short jumper wires, USB data cables (not charge-only; check each one enumerates).
2. **Boards:** read the sticker on each ST-LINK before flashing: MB1137 (H743ZI) and MB1367 (G474RE). The H743 has reported "NUCLEO-H743ZI V2-1" before; that is the right board, a ZI2 would be MB1364.
3. **T6 pre-check report** (pins and AF of both `.ioc` against the pin plans; the maintainer keeps it locally): no mismatch in the planned pins is required before flashing. Known open item: the 11 PROVISIONAL v0.2 rt-core pins (UART7, XSHUT, KL15, ADXL INT, INA226, C2 INT) are not in the `.ioc` yet; irrelevant for this session.
4. **CubeMX GUI check of each `.ioc`** (the CLI cannot show everything):
   - H743 `rt-core.ioc`: Pinout tab shows no conflict (red pins); FDCAN1 PD0/PD1, FDCAN2 PB5/PB6, `EGT_DRDY` on PG0. **Clock Configuration tab:** HSE 8 MHz bypass (ST-LINK MCO), PLL1 VCO 800 MHz, SYSCLK 400 MHz, VOS1, FDCAN kernel clock = PLL1Q 80 MHz, no red clock warning. The board selector still says ZI2: confirm it does not re-assign LED/ETH pins on regeneration; do **not** regenerate in this session (red zone).
   - G474 `safety-node.ioc`: FDCAN1 on PA11/PA12 (morpho only), PB8 (BOOT0) unassigned. **Clock tab:** HSE 24 MHz, PLL M=6 N=85 R=2 -> SYSCLK 170 MHz, FDCAN kernel = PCLK1 170 MHz, 4 flash wait states.
   - Pin plans: `h743-pin-plan.md` (section 3a), `g474-pin-plan.md` (section 5).
5. **Solder bridges and jumpers** (UM1974 for MB1137, UM2505 for the NUCLEO-64), checked on the physical boards:
   - H743: SB139 (LD2 on PB7; EGT_DRDY is on PG0 so default is fine), SB119 OFF, SB180 OFF, SB116/SB117 ON, JP3 on U5V (USB power), JP1 OFF. Ethernet bridges stay default (no ETH pins are used). The FDCAN2 pins PB5/PB6 carry no board function on MB1137.
   - G474 (UM2505): confirm PA11/PA12 (FDCAN1, ST morpho CN10) reach the morpho header with no on-board function, and that the ST-LINK VCP bridges are default (PA2/PA3). Open item from the plan: header positions of every used pin.
6. **Builds ready:** rt-core loopback image (`vehicle-rt-core/tests/bench/fdcan_loopback.md`, "Build"); safety-node Debug image (`cmake --preset Debug && cmake --build --preset Debug` in the generated `cubemx/`, see its README).

## 2. H743: flash and boot check (S1)

1. Connect the H743 over its USB; no other wiring. Check JP3/JP1 as above.
2. Build the loopback image and flash exactly as in `vehicle-rt-core/tests/bench/fdcan_loopback.md` ("Flash"):
   `openocd -f interface/stlink.cfg -f target/stm32h7x.cfg -c "program build/Loopback/rt-core.elf verify reset exit"`
3. Boot check: the VCP console (PD8/PD9, baud rate as in the rt-core README) shows the boot banner; LD1 status LED behaves as the README says; the reset cause reads as power-on; the IWDG does not reset a healthy image; clock reads 400 MHz (`REV_ID` 0x1003 = revision Y).
4. **Vehicle bus must stay silent:** FDCAN1 TX (PD1) stays recessive (no dominant bit) from power-on; `FDCAN1->CCCR` MON bit set. Procedure: same file, "Vehicle bus must stay silent".

## 3. H743: FDCAN internal loopback (T13b)

Follow `vehicle-rt-core/tests/bench/fdcan_loopback.md` "Read back" and "Expected result": read the eleven words of `can_selftest_result` with the second openocd session. Pass: `magic` 0xfdca0001, `state` 0xfdca00d1, `passed` 0x7f, `rx_lost` and `bus_off_events` 0. Record the eleven words and the commit hash unedited. First zero bit of `passed` = failed step (list in the file). No transceiver is needed and no wire is connected.

## 4. G474: boot check and loopback (once its board is here)

1. Check the ST-LINK sticker (MB1367). Flash the Debug image with the ST-LINK (CubeProgrammer or the project's flash target).
2. **First flash only: option bytes** (`vehicle-safety-node/cubemx/README.md`, "First flash: option bytes"): run `STM32_Programmer_CLI -c port=SWD -ob displ` first (option names are CONFIRM in the README), then the documented `-ob nSWBOOT0=0 nBOOT0=1 BOR_LEV=4 IWDG_SW=0 NRST_MODE=3`, then `-ob displ` again and record the output. This is invariant-8 territory: if a name or `BOR_LEV` code does not match, STOP (section 7).
3. Boot check (`boot_hw_config_check()`): reset cause read first, IWDG hardware-started (about 100 ms), option bytes accepted, clock 170 MHz (`can_timing_kernel_hz()` check passes), node starts unlocked, all actuator outputs low (PC4/PC5/PB0/PB1 scoped once).
4. **FDCAN internal loopback:** the safety-node has no loopback bench image yet (T13b exists for rt-core only). Until one is written (a feature task, not this session), verify the G474 FDCAN by the platform link in section 5 and by the boot pre-start check (`boot_fdcan_start()` reads the kernel clock and `NBTP` and compares with 500 kbit/s). Do not edit the generated FDCAN init to force loopback on the bench without recording it.

## 5. First platform-bus link: H743 FDCAN2 <-> G474 FDCAN1 (S3)

Both nodes classic CAN, no BRS, 500 kbit/s (`Baudrate` in `dbc/platform.dbc`, `PLATFORM_BITRATE` in `gen/c/*/platform.h`). The H743 FDCAN2 pins are PB5 RX / PB6 TX; the G474 FDCAN1 pins are PA11 RX / PA12 TX (morpho CN10). Wire it one of three ways:

| Option | Parts | Use |
|---|---|---|
| A. Two transceivers | 2x 3.3 V transceivers (SN65HVD230 or equivalent, section 8), twisted pair, 120 ohm at both ends only (S3) | the real S3 test; **only one SN65HVD230 is on hand**, so needs one more purchasable part |
| B. No-purchase wired-AND link | 2 Schottky diodes + 1 resistor (section 8a) | **PROVISIONAL**, bench only, available today |
| C. Two-node bus with the Pi | H743 FDCAN2 + the one SN65HVD230 <-> Pi MCP2515/TJA1050 module (section 8b) | already planned in T90; does not test the G474 |

Procedure: common ground first, then the CAN wires; power both boards from USB; scope CAN/line first (idle recessive, 3.3 V). Start the rt-core platform-bus transmit (the safety inputs 0x020/0x022/0x081 and 0x120, E2E per `e2e-profile.md`) and the G474; expected: the G474 receives E2E-valid frames (it falls back to its own IMU when it does not, D-042), 0x082 heartbeat reaches rt-core, unplugging a node raises the expected fault, bus-off recovery caps (D-139) behave. A frame with a wrong E2E counter or Data ID must be rejected. Measure: bit time, sample point, dominant level and rise time on the scope.

## 6. What to record (results in `docs/test-results/`)

Create `docs/test-results/bench-bringup/<YYYY-MM-DD>/` (add a row to `docs/test-results/README.md` when the family folder is created) in English only, synthetic data only (public repo). Per run: board stickers (MB1137 / MB1367) and silicon `REV_ID`, USB cables, tool versions (openocd, CubeProgrammer, gcc), commit hash of each image, JP/SB states, the eleven `can_selftest_result` words, the `-ob displ` output before and after, scope screenshots (CAN idle level, dominant level, rise time), counters from the platform link, every deviation and the step it happened in. Corrections are a new run that links the old one.

## 7. Stop conditions

STOP and ask (do not improvise) if: any boot check fails or a reset loop starts; FDCAN1 of the H743 ever shows a dominant bit (invariant 1); an option-byte name or code does not match the README; a mismatch between a clock-tab value and the README; the G474 does not start without the H743 (invariant 3); an output (PC4/PC5, mirror LEDs) is high at boot; a board runs hot or draws abnormal current; anything would be wired to the bike; a bit-rate change would need a committed code edit. Safety-reviewer points for any follow-up commit: option-byte values and the boot check, IWDG window, `safety_outputs_off()` ordering at reset, FDCAN pre-start check, platform-link E2E rejection, the D-139 bus-off cap.

## 8. CAN transceiver plan B (the user has one SN65HVD230; no more can be found)

### 8a. No-purchase link H743 <-> G474 (PROVISIONAL, bench only, never on the bike)

A transceiver-less wired-AND bus. Each node's FDCAN TX drives the common line through a small Schottky diode (BAT54 / 1N5819 / BAT85) with the **cathode toward the TX pin** (the line is pulled low only while TX is low; TX high leaves the diode reverse-biased). One pull-up resistor from the common line to 3.3 V. Every FDCAN RX pin connects directly to the common line. Common ground between the boards.

```
 H743 PB6 (TX) --|<|--+------+---- 3V3          anode on the line, cathode to TX
 G474 PA12 (TX) --|<|-+      R (pull-up)
 H743 PB5 (RX) ------+------+---- common line
 G474 PA11 (RX) -----+
```

- Classic CAN only, short wires (about 20 cm or less), no termination, no twisted pair needed. The line has no differential levels: a dominant bit is about the diode drop (0.2-0.4 V) above the low pin level, below the STM32 VIL; check it on the scope.
- **Pull-up value is not fixed here:** choose it for the bit rate and the wire length. A smaller R gives a faster rising edge but a larger low-level current in the TX pins (3.3 V / R must stay within the pin's sink rating); start with 2.2-4.7 kohm and measure rise time, dominant level and the sample point with a scope or logic analyzer, then adjust (about 1 kohm may be needed at 500 kbit/s).
- **Bit rate:** the firmware pre-start check refuses a bit rate other than the platform one, so the clean path is the platform 500 kbit/s from the start (it works with short wires). A 125 kbit/s first step needs a local, uncommitted change of the timing and of the 500 kbit/s check on both nodes; only do it if 500 kbit/s fails on the scope, and then revert it (stop condition in section 7).
- **No CAN FD needed:** the platform bus is classic CAN (ARCHITECTURE section 3: not every node supports FD), the images use no BRS and the FDCAN peripherals run in classic mode, so nothing here depends on an FD data phase (a data phase would also need a real transceiver). The ACK slot works: a receiver drives its TX low through its diode.
- Differences from a real bus: no common-mode range, no fault tolerance, no galvanic or ESD protection, receivers see their own TX through the line. A pass here does not replace S3 with transceivers.

### 8b. Two-node bus available today

H743 FDCAN2 + the one SN65HVD230 <-> the Pi's MCP2515/TJA1050 module (T90's plan; `candump` on the Pi, SO/INT level-shifted; Part 5A of `hardware-procurement-list.md`). Twisted pair, 120 ohm at both ends only. It tests the H743 side of the platform bus against a real node but not the G474.

### 8c. Purchasable equivalents (3.3 V logic): part numbers to search

Search terms only, no stock or price claim. Modules ("CAN bus module", "CAN transceiver breakout") and bare SOIC-8 chips plus a SOIC-8-to-DIP adapter board are both available at DigiKey, Mouser, Farnell and AliExpress:

| Part | Note |
|---|---|
| `SN65HVD230` / `SN65HVD231` / `SN65HVD232` | 3.3 V, the platform's reference part (231 has a standby pin; 232 has no slope control) |
| `TCAN330` / `TCAN334` | 3.3 V |
| `TCAN1042V` | has a VIO pin: logic level follows VIO (set to 3.3 V) |
| `TJA1051T/3` | VIO pin, logic level follows VIO; `TJA1051T` (no /3) is 5 V logic |
| `TJA1042T/3` | VIO pin; the `/3` variant is the one with the I/O supply |
| `MCP2562` (not `MCP2561`) | VIO pin |
| `ISO1050` | isolated; useful where a galvanic break is wanted |

**Warning:** `TJA1050` and `MCP2551` (the parts on the common MCP2515 modules) are 5 V-logic: their RXD drives 5 V. Connect that RXD only to a 5 V-tolerant (FT) pin or through a divider; the Pi's MCP2515 module needs the same care on SO/INT. Never put a 5 V RXD on an H743 or G474 pin that is not FT. Check the FT status of the FDCAN RX pins in the datasheet before using such a module on an MCU board.
