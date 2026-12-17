# Breadboard plan — every sensor and pin, then the battery

> Created 2026-12-15 (user: all hardware is on hand; plan the breadboard first, validate on it, solder after). Working checklist, **not a decision**. It turns `hardware-bringup-test-plan.md` (T1-T19, S1-S9) into wiring tables. Pins come from `h743-pin-plan.md` and `g474-pin-plan.md` (PROVISIONAL rows stay PROVISIONAL), connector positions from the workspace file `models/kicad-projects/PIN-MAP.md` and UM1974 Table 21 / UM2505 Table 16. Where this file and a pin plan disagree, the pin plan wins: fix this file. Results go to `docs/test-results/bench-bringup/<date>/` (runbook section 6).

## 0. Layout figures (`img/breadboard/`)

Generated from this file's tables by `img/breadboard/gen_figures.py` (run `python3 docs/img/breadboard/gen_figures.py`; edit the data there when a table here changes). Boards on the left, parts on the breadboard on the right, one coloured channel per net.

| Figure | Stage |
|---|---|
| [`bb-01-platform-bus.svg`](img/breadboard/bb-01-platform-bus.svg) | 5.1 platform bus H743 ↔ G474 (S3) |
| [`bb-02-h743-i2c-spi.svg`](img/breadboard/bb-02-h743-i2c-spi.svg) | 5.2 H743 I2C1 + SPI1 sensors (T1-T7, T10) |
| [`bb-03-h743-io-analog-sd.svg`](img/breadboard/bb-03-h743-io-analog-sd.svg) | 5.2 H743 UART, inputs, analog, microSD (T8, T9, T11, T12, T14, T18) |
| [`bb-04-g474-safety-io.svg`](img/breadboard/bb-04-g474-safety-io.svg) | 5.3 G474 sensors and outputs (T2, T15, T16) |
| [`bb-05-battery-sense-power-chain.svg`](img/breadboard/bb-05-battery-sense-power-chain.svg) | 6 battery / KL15 sensing, 7 power chain (B1) |
| [`bb-06-battery-connection.svg`](img/breadboard/bb-06-battery-connection.svg) | 8 the battery: desk, then the bike |

## 1. Rules

1. **The breadboard never sees a battery.** A motorcycle battery delivers hundreds of amperes into a short; breadboard contacts carry about 1 A. Every breadboard stage runs from USB or from a current-limited bench supply. The battery comes last (section 8), after the power chain is soldered and has passed gate B1.
2. **3.3 V logic only on MCU pins.** Never put a 5 V output (TJA1050 RXD, 5 V modules, LJ12A3, 12 V lines) on an H743 or G474 pin without the level shifter, divider or opto named in its row. ADC pins take 0-3.3 V only.
3. **One board, one sensor, one change at a time** (bring-up plan rule 5). Wire with the board unpowered, check with the multimeter (no short 3V3-GND, 5V-GND), then power.
4. **Grounds are common, supplies are not.** All GNDs meet at one point on the breadboard ground rail. The H743 3V3 and the G474 3V3 are **never** tied together: each board's sensors take 3V3 from their own board.
5. **Solder the header of every module** before it goes on the breadboard (bring-up plan rule 1). Leads 10-15 cm. SPI at 1 MHz, I2C at 100 kHz first.
6. **Nothing goes to the bike** in sections 2-7 (runbook section 7, invariant 1). The H743 FDCAN1 (vehicle bus) transceiver stays unconnected to any bus on the desk.
7. **Safety outputs drive LEDs only.** `IMMO_SET`/`IMMO_RESET`, mirror LEDs and the ring are tested into LEDs or a dummy relay on the desk, never the starter-relay circuit (invariant 6).

## 2. Parts check (tick before the session)

| Part | Needed for | Count | On hand? |
|---|---|---|---|
| NUCLEO-H743ZI (MB1137), NUCLEO-G474RE (MB1367) + 2 micro-USB data cables | everything | 1 + 1 + 2 | |
| 2×35 male pin headers (2.54 mm) for MB1137 CN11/CN12, if not fitted (UM1974: not fitted by default) | section 3 | 2 | |
| Full-size breadboards (830 points) | sections 4-7 | 2-3 | |
| Dupont jumpers: female-male (morpho → breadboard), male-male | all | 40 + 40 | |
| Multimeter; logic analyzer or scope if available | all | 1 | |
| `SN65HVD230` (or an 8c equivalent of the runbook) | S3 | 2 (option A) | |
| BAT54/1N5819 Schottky ×2 + 2.2-4.7 kohm | S3 option B (only if fewer than 2 transceivers) | 2 + 1 | |
| 120 ohm resistor | S3 | 2 | |
| Twisted pair, ~1 m | S3 | 1 | |
| MPU-6500 module (G474 own IMU), MPU-"6590" board (H743 chassis IMU) | T2 | 1 + 1 | |
| ADXL345 ×2, MAX31856 + K probe, BME280, MLX90614, VL53L1X, AS5600, INA226, ACS758LCB-200B, NTC 10 kohm + 10 kohm 0.1 % + 100 nF | T1, T3-T10 | per row | |
| LJ12A3 + level shifter, PC817 ×4 + resistors | T11, T12 | 1 / 4 | |
| NEO-M8N, HLK-LD2451 ×2, WS2812B ring ×2 + 74AHCT125 + 330 ohm + 1000 µF, PN532 | T14-T16, NFC | per row | |
| microSD breakout **without** a level shifter (plain socket) + card | T18 | 1 | |
| 100 k + 22 k + 10 nF + 3.3 V clamp (×2: `V_BAT_SENSE`, `KL15_SENSE`) | section 6 | 2 sets | |
| Current-limited bench supply 0-16 V (or a 12 V 1-2 A adapter + 0.5 A fuse, section 7) | sections 6-8 | 1 | |
| Power chain: 2 A blade fuse + waterproof holder, 1N5822 (or SS36/SB360), SMBJ30CA, L1 (≥ 3 A), 470 µF/63 V (load dump, schematic S1) + 100 nF, buck HW-788 or LM2596HVS (input ≥ 53 V), screw terminals | section 7 | 1 set | |
| MCP2515/TJA1050 module + level shifting for SO/INT (Pi) | S6 | 1 | |

Anything missing: skip its row, note it, keep the order.

## 3. Before the breadboard: the first soldering

1. **MB1137 morpho headers.** If CN11/CN12 on the H743 have no pins, solder two 2×35 male headers (`h743-pin-plan.md` §3a). Most signals below exist only there. Check for bridges between neighbouring pins with the multimeter afterwards. The G474 (MB1367) has its morpho pins fitted.
2. **Module headers** (rule 5).
3. **Solder bridge checks before any wire** (multimeter, power off): H743 SB119 OFF (else LD1 sits on PA5 = SPI1 SCK), SB180 OFF (else B1 sits on PA0 = `NTC_1`); G474 `IND_L`/`IND_R` share CN7-38/CN7-36 with PA15/PB9 through solder bridges (UM2505, check which is fitted).

## 4. Board power and ground pins

| | H743 (MB1137, CN11) | G474 (MB1367, CN7) |
|---|---|---|
| 3V3 out (sensors of this board only) | CN11-16 | CN7-16 |
| 5V out (USB-powered: shares the ST-LINK 500 mA limit) | CN11-18 | CN7-18 |
| GND | CN11-8, -19, -20, -22 | CN7-8, -19, -20, -22 |
| E5V in (section 7 only) | CN11-6, JP3 on [1-2], JP1 OFF | CN7-6, JP5 on [5-6] |
| VIN | do not use (7-12 V; the 14.4 V rail cannot feed it) | same |

Sections 5-6 run on USB: JP3 on U5V (H743), JP5 on the ST-LINK position (G474).

## 5. Stages on USB power

Order: 5.1 → 5.2 → 5.3 → 5.4 → 5.5 (bring-up plan "Order of work"). Each stage passes before the next.

### 5.1 Platform bus H743 ↔ G474 (S3; runbook section 5)

| From | Pin | Connector | To |
|---|---|---|---|
| H743 FDCAN2 TX | PB6 | CN12-17 | SN65HVD230 #1 `TX`/`D` |
| H743 FDCAN2 RX | PB5 | CN12-29 | SN65HVD230 #1 `RX`/`R` |
| H743 3V3 / GND | | CN11-16 / CN11-20 | SN65HVD230 #1 VCC / GND |
| G474 FDCAN1 TX | PA12 | CN10-12 | SN65HVD230 #2 `TX`/`D` |
| G474 FDCAN1 RX | PA11 | CN10-14 | SN65HVD230 #2 `RX`/`R` |
| G474 3V3 / GND | | CN7-16 / CN7-20 | SN65HVD230 #2 VCC / GND |
| #1 CANH/CANL | | | twisted pair to #2 CANH/CANL |

- 120 ohm at both ends only. Many SN65HVD230 modules carry one on board: with power off, measure CANH-CANL: about 60 ohm is right; 120 ohm means one end is missing; 40 ohm means one too many.
- `Rs` (slope pin) to GND (the module usually ties it).
- Fewer than two transceivers: runbook section 8a (diode wired-AND) instead.
- Pass: runbook section 5 (E2E frames both ways, unplugged node raises the fault, D-139 caps).
- H743 FDCAN1 (vehicle bus, PD1 TX CN11-55, PD0 RX CN11-57): its transceiver may sit on the breadboard but is connected to no bus.

### 5.2 H743 sensors (bring-up plan Part 1)

**I2C1** (PB8 SCL CN12-3, PB9 SDA CN12-5; 100 kHz first). One bus for all; the modules' own pull-ups add in parallel: with more than 3 modules measure SCL-3V3 and keep it ≥ 1.5 kohm (remove module pull-ups if lower). Add one device at a time.

| Test | Part | Address / check | Extra pin |
|---|---|---|---|
| T2 | MPU-"6590" (C2 chassis IMU) | 0x68, `WHO_AM_I` 0x75 | `C2_IMU_INT` PF15 CN12-60 |
| T10 | INA226 | 0x40, ID 0x5449 | `INA226_ALERT` PF11 CN12-62 |
| T4 | BME280 | 0x76/0x77, ID 0x60 | |
| T5 | MLX90614 | 0x5A (SMBus, ≤ 100 kHz) | |
| T6 | VL53L1X | 0x29 | `XSHUT_1` PE12 CN12-49 (`XSHUT_2` PE13 CN12-55 for the second) |
| T7 | AS5600 | 0x36 | |

**SPI1** (PA5 SCK CN12-11, PA6 MISO CN12-13, PD7 MOSI CN11-45; 1 MHz; chip selects idle high):

| Test | Part | CS | Extra pins |
|---|---|---|---|
| T3 | MAX31856 + K probe | `CS_EGT` PD11 CN12-45 | `EGT_DRDY` PG0 CN11-59, `EGT_FLT` PB4 CN12-27 |
| T1 | ADXL345 engine | `CS_ADXL_ENG` PD4 CN11-39 | `ADXL_ENG_INT1` PF9 CN11-56 |
| T1 | ADXL345 swingarm | `CS_ADXL_ARM` PD3 CN11-40 | `ADXL_ARM_INT1` PF10 CN12-42 |

**UART, timers, inputs:**

| Test | Part | Pins | Notes |
|---|---|---|---|
| T14 | NEO-M8N | USART2: PD5 TX CN11-41 → GPS RX, PD6 RX CN11-43 ← GPS TX; `GPS_PPS` PD15 CN12-48 | indoors no fix; never log real coordinates (invariant 7) |
| T11 | LJ12A3 (wheel) | `WHEEL_F` PD13 CN12-41, `WHEEL_R` PD14 CN12-46 | sensor on the bench 12 V; output only through the level shifter |
| — | spark input | `SPARK_IN` PD12 CN12-43 | 1N4148 + 3.3 V Zener + 74HC14 (Board B); on the desk a 3.3 V square wave from a free pin or a function generator |
| T12 | PC817 taps | `TAP_CLUTCH` PB10 CN12-25, `TAP_BRAKE` PB11 CN12-18, `TAP_FAN` PB12 CN12-16 | 12 V from the bench supply; series R sized for ≥ 16 V; transistor side pull-up to 3V3 |
| T18 | microSD (SDMMC1 4-bit) | D0 PC8 CN12-2, D1 PC9 CN12-1, D2 PC10 CN11-1, D3 PC11 CN11-2, CK PC12 CN11-3, CMD PD2 CN11-4 | wires ≤ 10 cm, low clock; procedure `vehicle-rt-core/tests/bench/ride_log_card.md` |

**Analog** (ADC: 0-3.3 V only):

| Test | Signal | Pin | Desk circuit |
|---|---|---|---|
| T8 | `NTC_1`..`NTC_5` | PA0 CN11-28, PB1 CN12-24, PC0 CN11-38, PC2 CN11-35, PC3 CN11-37 | 10 kohm 0.1 % from 3V3 + NTC to GND + 100 nF at the pin; fixed 10 kohm first (about mid-scale). PC2/PC3: `_C` analog-switch question, `h743-pin-plan.md` (CONFIRM) |
| T9 | `I_BAT_SENSE` (ACS758) | PA4 CN11-32 | ACS758 on 5 V: zero output about 2.5 V, rising with current: divider into the pin so the maximum stays below 3.3 V (ratio **proposal** 2/3, e.g. 10 k / 20 k); only small known currents on the desk |

Later, not on this breadboard: GSM (PE7/PE8, PE14), gear WS2812B (PC6).

### 5.3 G474 sensors and outputs

The safety node's own parts. Its 3V3 comes from the G474 only (rule 4).

| Test | Part | Pins | Notes |
|---|---|---|---|
| T2 | MPU-6500 (C1-IMU) | SPI2: SCK PB13 CN10-30, MISO PB14 CN10-28, MOSI PB15 CN10-26; `CS_IMU_SAFETY` PB12 CN10-16; `IMU_INT_SAFETY` PA8 CN10-23 | 33-100 ohm series resistor in each SPI line (D-082 item 2) |
| T15 | HLK-LD2451 left | USART3: PB10 TX CN10-25 → radar RX, PB11 RX CN10-18 ← radar TX | supply and UART level **CONFIRM** in its datasheet before power; if its TX is 5 V, divider |
| T15 | HLK-LD2451 right | UART4: PC10 TX CN7-1, PC11 RX CN7-2 | same |
| T16 | LED ring left / right | `LED_RING_L_DIN` PC6 CN10-4, `LED_RING_R_DIN` PC7 CN10-19 | through the 74AHCT125 (5 V side) and 330 ohm; 1000 µF across the ring supply; on USB keep a few pixels at low brightness (a full white ring draws about 1 A) |
| — | mirror LEDs | `MIRROR_LED_L` PB0 CN7-34, `MIRROR_LED_R` PB1 CN10-24 | logic-level N-MOSFET, gate pull-down |
| — | dead-man | `DEADMAN_KICK` PC2 CN7-35 | 74HC123 trigger, external pull-down |
| — | indicator inputs | `IND_L` PC0 CN7-38, `IND_R` PC1 CN7-36 | PC817 from the bench 12 V; solder bridge check of section 3 first |
| — | immobilizer | `IMMO_SET` PC4 CN10-34, `IMMO_RESET` PC5 CN10-6 | gate pull-downs; **LEDs only** (rule 7); pass: both low at boot, pulses only |
| — | NFC PN532 | I2C3: SCL PC8 CN10-2, SDA PC9 CN10-1 | pull-ups to 3V3 |
| — | PIN input | PA6 CN10-13, PA7 CN10-15 | hardware TBD |

Stop condition (runbook section 7): an output (PC4/PC5, mirror LEDs) high at boot.

### 5.4 ESP32 listen-only on the platform bus (S5)

ESP32-S3 TWAI TX IO4 (J1-4), RX IO5 (J1-5) → its own SN65HVD230 → the 5.1 bus as a third node (mid-bus, no termination on it). Pass: it sees frames and sends nothing.

### 5.5 Pi on the platform bus (S6)

MCP2515/TJA1050 module on Pi SPI0 (MOSI GPIO10 pin 19, MISO GPIO9 pin 21, SCLK GPIO11 pin 23, CE0 GPIO8 pin 24, INT GPIO25 pin 22). The module runs at 5 V: **SO and INT are 5 V**, level-shift them to the Pi (Part 5A of the procurement list). Check the module crystal (8 or 16 MHz) for the overlay. The TJA1050 joins the bus as a mid-bus node. Pass: `candump` shows the frames.

## 6. Battery and ignition sensing on the desk (bench supply stands in for the battery)

The rt-core power-management inputs, tested with the bench supply as the "battery" (common GND with the H743):

| Signal | Pin | Circuit (Fig. 2 of `hardware-integration.md`) | Check |
|---|---|---|---|
| `V_BAT_SENSE` | PA3 CN12-37 | 100 k (top) / 22 k (bottom) + 10 nF at the pin + 3.3 V clamp | 12.0 V → about 2.16 V, 14.4 V → about 2.60 V, 16 V → about 2.89 V at the pin (multimeter); ADC follows a 9-16 V ramp |
| `KL15_SENSE` | PF2 CN11-52 (PROVISIONAL) | same divider and clamp | reads high with 12 V on, low with it off |
| `HOLD` | PF3 CN12-58 (PROVISIONAL) | LED + resistor only | the D-138 high-side switch is not built yet |

## 7. The power chain (S4 / gate B1) — off the breadboard

The 12 V chain is **not** built on the breadboard: the 1N5822 leads are too thick for its contacts and the currents are wrong for it. Wire it on screw terminals (or solder it straight onto the Board A perfboard: this is the first real soldering after the breadboard stages), per Fig. 2:

```
 +12V in ─ F1 2 A ─ 1N5822 (or SS36) ─┬─ L1 ─┬─ buck in (HW-788 / LM2596HVS) ─ +5V out
                                      │      │
                             SMBJ30CA to GND  470 µF/63 V ∥ 100 nF to GND
 GND in ────────────────────────────────────────── buck GND ─ star point
```

1. **Adjustable buck (LM2596HVS): set the output to 5.0 V with nothing connected**, before it ever touches a Nucleo. The modules ship at a random setting. The HW-788 is fixed 5 V: measure it anyway.
2. Bench supply 12 V, current limit **0.3 A**. Reverse the input once: no current (B1).
3. Ramp 9 → 16 V: 5 V rail within tolerance, buck not hot, TVS not conducting below 16 V. No load-dump test.
4. Load: 10 ohm / 5 W on the 5 V output (0.5 A), then raise the limit to 1 A. Ripple on the scope if available.
5. Feed the boards: buck 5 V → H743 CN11-6 (E5V, JP3 [1-2], JP1 OFF) and G474 CN7-6 (E5V, JP5 [5-6]). **External 5 V first, then USB** (um1974). Both boards boot; both images pass their boot checks again.
6. Record the 12 V input current with everything running (expected well under 1 A at 12 V).

No bench supply: a 12 V 1-2 A wall adapter with a 0.5 A fuse in line stands in for steps 2-6 (no ramp test then).

## 8. The battery — last, and only to soldered hardware

Order: sections 5-7 pass → Board A soldered (perfboard) → B1 again on the soldered board → the battery.

**On the desk (battery out of the bike or a spare 12 V battery):**

1. The fuse sits **at the battery**: ring terminal on the battery plus post, inline 2 A blade fuse holder within about 15 cm of the post (`hardware-integration.md` §3.5, row G1), then the cable to the Board A input terminal. A short anywhere on the cable then blows the fuse, not the cable.
2. GND: its own wire from the battery minus post to the Board A star point. Never through a chassis or a breadboard rail.
3. First contact through the multimeter in series (10 A range) or the INA226: the current must match step 7.6. Anything above about 1 A: disconnect.
4. Connect the plus last, disconnect it first.

**On the bike (later, after the desk battery test):**

1. Tap the **ignition-switched** line (KL15), never the always-on line, so nothing drains the battery when parked (`hardware-integration.md` §3.2). Tap point **CONFIRM**; the harness is never cut: an add-a-fuse tap in the fuse box on an ignition-switched fuse is the usual no-cut method (fuse size and type of the CL250 box **CONFIRM**).
2. GND straight to the battery minus (star point), not the frame.
3. Sleep current with the key off: target < 1 mA, measured (T0).
4. The D-138 KL30 self-hold (high-side switch + `HOLD`) and the G474's own fused KL15 branch (D-138 item 3) come with the Board A design; the first battery tests run on plain KL15.
5. The vehicle bus (DLC) is a separate step with its own rules (`hardware-integration.md` §7.1: listen-only first).

## 9. What to record

Runbook section 6, plus per stage: a wiring photo, the measured values of each row, the JP/SB states and every deviation. English only, synthetic data only (public repo).
