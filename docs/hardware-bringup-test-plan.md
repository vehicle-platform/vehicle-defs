# Hardware Bring-up Test Plan — breadboard first, then perfboard

> Created 2026-12-01 (user: test every sensor and every system on a breadboard first). Sits next to `hardware-integration.md` (bring-up gates, first measurements). Where it conflicts with `ARCHITECTURE.md` or `DECISIONS.md`, those win. Pass criteria marked **proposal** are Claude's starting values; register values come from the datasheets and must be checked there. Record each result as a dated file under `docs/test-results/` (wiring photo, values, pass/fail). Wiring tables (MCU and connector pin per sensor) and the battery connection: `breadboard-plan.md`.

## Rules

1. A breadboard proves **function** only (the part answers, the values are plausible). It does not prove vibration, noise or heat. Contacts are poor: keep leads 10-15 cm, start SPI at 1 MHz, I2C at 100 kHz, solder the header of any module that loses contact (the desk lost an IMU contact on 2026-10-15).
2. Order: one sensor alone on the Nucleo → the system test → the same circuit on perfboard → the sealed box → the bike.
3. Nothing in this plan transmits on the vehicle bus. Vehicle-bus work stays listen-only until rt-core's tester exists (invariant 1, D-037).
4. Power from a current-limited bench supply (12 V rail) or the USB port; never connect the bike battery to a half-tested board.
5. Change one thing at a time and write down what changed.

## Part 1 — Sensor sheets (breadboard, one at a time)

| # | Part | Interface | Pass criteria (proposal; IDs per datasheet) | Result |
|---|---|---|---|---|
| T1 | `ADXL345` (engine hanger and swingarm) | I2C 0x53 or SPI | `DEVID` register reads 0xE5; at rest the Z axis reads about +1 g and X/Y about 0 g; rotating the board moves the 1 g between axes; the 100 Hz-class data rate holds | |
| T2 | `MPU-6500` (G474 IMU and M7 chassis IMU) | SPI | `WHO_AM_I` (0x75) reads 0x70 (`hardware-integration.md` §2); at rest the gyro offsets are small and stable; the board marked "MPU-6590" is identified first | |
| T3 | `MAX31856` + K-type probe | SPI | fault register shows no fault with the probe connected and an open-circuit fault with it removed; the cold-junction reading is near the ambient temperature; the probe in warm water follows a reference thermometer | |
| T4 | `BME280` | I2C 0x76/0x77 | chip ID 0x60; temperature, pressure and humidity plausible against a known source | |
| T5 | `MLX90614` | I2C 0x5A | ambient and object temperature plausible; a warm hand raises the object temperature | |
| T6 | `VL53L1X` | I2C 0x29 | distance follows a ruler at 5 distances | |
| T7 | `AS5600` | I2C 0x36 | angle follows a diametric magnet over a full turn | |
| T8 | NTC 10 kohm (sump, radiator) | ADC | a fixed 10 kohm resistor reads about the 25 degC value; ice water and warm water follow a reference thermometer; the `10 kohm 0.1 % + 100 nF` divider is on the breadboard first | |
| T9 | `ACS758LCB-200B` | ADC | zero-current output is stable (about half the supply for a bidirectional part, datasheet); a known current from the bench supply into a power resistor moves the output by the datasheet sensitivity; stay far below 200 A | |
| T10 | `INA226` | I2C 0x40 | manufacturer ID register 0xFE reads 0x5449; a known load current matches a multimeter | |
| T11 | `LJ12A3` inductive proximity | digital via level shifter | output toggles with a metal target; the shifter output is 3.3 V safe on the MCU pin | |
| T12 | `PC817` 4-channel optocoupler inputs | GPIO | 12 V on an input pulls the GPIO to the active level; no input reads inactive; the series resistor limits the LED current (≥ 16 V rule of `hardware-integration.md` §3.4) | |
| T13 | `SN65HVD230` CAN transceivers | FDCAN | internal loopback first; then two nodes with 120 ohm at both ends and a twisted pair (see S3) | |
| T14 | `NEO-M8N` GPS | UART | NMEA sentences appear; a position fix outdoors (nothing is committed or logged with real coordinates, invariant 7) | |
| T15 | `HLK-LD2451` radar | UART | frames parse; a moving target shows speed and distance (level and supply: datasheet, **CONFIRM**) | |
| T16 | `WS2812B` ring + `74AHCT125` | GPIO | one pixel, then the ring, with the 330 ohm resistor and the 5 V level shift | |
| T17 | `INMP441` microphone | I2S | non-zero samples; a clap is visible | |
| T18 | MicroSD | SPI | write and read back a block; remove the card and reinsert | |
| T19 | `ESP32-S3` BLE and Wi-Fi link (conn) | BLE | the phone connects (pairing method: Q-041) | |

## Part 2 — System tests

| # | Test | Method | Pass criteria (proposal) | Result |
|---|---|---|---|---|
| S1 | H743 power-on | `NUCLEO-H743ZI` (MB1137, D-147) on USB only (JP3 on U5V, JP1 OFF), pre-power-on checklist of `vehicle-rt-core/cubemx/README.md`, console on the ST-LINK VCP | clock tree up (D-134), reset cause reads correctly, IWDG resets a hung loop, LD1 status | |
| S2 | FDCAN internal loopback | H743 FDCAN1 and FDCAN2 in internal loopback (no transceiver needed) | frames sent equal frames received, filters work | |
| S3 | Platform bus on the desk | H743 FDCAN2 and G474 FDCAN1, one `SN65HVD230` each, twisted pair, 120 ohm at both ends only | E2E-protected frames pass both ways; unplugging a node raises the expected fault; both bus-off caps (D-139) behave | |
| S4 | Board A power chain | bench supply, current limit 0.3 A first: reverse polarity, ramp 9-16 V, measure the 5 V and 3.3 V rails and ripple, then the 1 kHz battery divider | reverse input draws no current; rails within tolerance 9-16 V; TVS never conducts below 16 V; no load-dump test | |
| S5 | ESP32 listen-only | conn with CAN in listen-only on the platform bus | sees frames; sends nothing | |
| S6 | Pi 5 on the platform bus | MCP2515 on the Pi (SO/INT level-shifted), `candump` | frames appear; the 27 W supply is used (STATUS: marginal supply) | |
| S7 | Sealed box and ports | after drilling: install the gland, vent and service socket, close the lid, 30 min submersion with tissue inside | tissue dry; ports work with the cap on and off | |
| S8 | Noise on the planned cable | the sensor on its real cable length (engine run to the Main Box position), logic analyzer or a read loop of the ID register at 1 MHz SPI, ignition coil running (or a spark source on the bench) | no errors in 10 minutes of reads (proposal); if errors: slower clock, ferrite, shield grounding, then Q-043 options | |
| S9 | Service port | USB isolator + laptop through the sealed USB port: flash, SWD debug, console | all three work through the panel socket; no path to the vehicle bus (D-142 item 3) | |

## Order of work

S1 → S2 → T1, T2 → S3 → S4 (Board A on a breadboard, then perfboard) → S5, S6 → the rest of Part 1 → S7 → S8 → S9 → the bike. The `G474` steps (T2 safety IMU, S3) wait for the board (ordered).
