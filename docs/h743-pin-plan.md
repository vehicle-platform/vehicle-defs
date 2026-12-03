# H743 pin plan, rt-core (roadmap S2) — proposal v0.3

**Status:** proposal by Claude, 2026-11-19, **not a decision**. v0.2 (2026-12-02): added the GSM UART7 pair, the GSM reset and the two VL53L1X XSHUT pins (marked PROVISIONAL) and the board checks of section 3a. **v0.3 (2026-12-02): the board on hand is the NUCLEO-H743ZI (MB1137, ST-LINK/V2-1, user manual UM1974 Rev 11), not the ZI2 (D-147).** The MCU is the same STM32H743ZIT6, but the board defaults differ: `EGT_DRDY` moved from PB7 (LD2 on this board) to PG0 (PROVISIONAL), the power input is E5V / JP3, and the solder-bridge checks of section 3a were redone against UM1974. It becomes binding only as a
DECISIONS item after the user checks it in STM32CubeMX (`.ioc` for STM32H743ZITx, board
NUCLEO-H743ZI, D-118, roadmap T6) and against UM1974 for the header positions and solder
bridges. Firmware CubeMX projects (red zone, invariant 8) follow it only after that.
Companion plan for the safety MCU: [`g474-pin-plan.md`](g474-pin-plan.md). This file replaces
`h755-pin-plan.md` (v0.1, 2026-11-10), which split one dual-core chip between two cores
(D-072); D-118 retired that: rt-core now owns the whole H743 and the safety functions moved
to the separate STM32G474.

**Sources (no pin is from memory):**
- Pin list and alternate functions: ST's open pin data, `STMicroelectronics/STM32_open_pin_data`
  at `7d1f1514ed55`: `mcu/STM32H743ZITx.xml` (LQFP144 pin list) and
  `mcu/IP/GPIO-STM32H747_gpio_v1_0_Modes.xml` (AF numbers, the file that package references).
- Board-reserved pins (v0.3): UM1974 Rev 11 (NUCLEO-H743ZI, MB1137) sections 7.4-7.12 and Tables 9-12, 20 and 21 (workspace copy `local/refs-st/um1974.txt`, line numbers in section 3a). v0.1/v0.2 used the open-pin-data board file of the **ZI2** (`boards/G73_Nucleo_NUCLEO-H743ZI2_STM32H743ZIT_Board_AllConfig.ioc`): its LED / VCP / ETH locks are **not** valid for the ZI, see section 2. Whether the open pin data holds a NUCLEO-H743ZI board file: **CONFIRM** (the CubeMX board selector shows it).
- Peripheral needs and ownership: D-118 item 2 (rt-core scope unchanged: FDCAN1 vehicle bus as
  the single read-only tester, FDCAN2 platform bus, SDMMC, chassis IMU, GPS, power management),
  D-082 (boards A, B, C2), D-079 (battery sensing), D-112 (bike ESP32 on the platform bus),
  `models/kicad-lib/SCHEMATIC-README.md` (vehicle-workspace) for the signal names.
- Header positions (Zio CN7-CN10, ST morpho CN11/CN12) and solder bridges are **not** taken from
  the open pin data: every line below that depends on them says **VERIFY in CubeMX (T6)**
  (and UM1974).

**Package note:** the single-core LQFP144 (ZIT6, no SMPS pin set) has PF0-PF15 and PG0-PG15 (the
dual-core H745 package of the old plan did not). Every pin below exists in `STM32H743ZITx.xml`.

## 1. Port ownership and DMA

One core, so no port split: rt-core may use every port. The plan keeps the old M7 assignment
(ports A, B, C, D, H) unchanged, so the code and the schematic notes written against it stay
valid, and leaves ports E, F, G free for growth (section 4). The old M4 functions are **not** here:
they moved to the G474 (`g474-pin-plan.md`). DMA: DMA1/DMA2 and BDMA are all rt-core's; the
D-093 rule "BDMA unused because it reaches SRAM4" is retired with the mailbox. DMA request,
stream and DMAMUX allocation: **VERIFY in CubeMX (T6)**.

## 2. Board-reserved pins (NUCLEO-H743ZI / MB1137 default configuration, UM1974)

| Pins | Board use | Plan |
|---|---|---|
| PA1, PA2, PA7, PB13, PC1, PC4, PC5, PG11, PG13 | Ethernet RMII to the on-board PHY (REF_CLK, MDIO, CRS_DV, TXD1, MDC, RXD0, RXD1, TX_EN, TXD0) | not used (no Ethernet in the platform); never assigned. To free them the ETH solder bridges would have to change; this plan does not need that |
| PA8, PA9, PA10, PA11, PA12, PG6, PG7 | USB OTG FS (SOF, VBUS, ID, DM, DP, power switch enable, over-current; SB127 / SB125 / SB133 / SB132 / SB187, JP4; UM1974 Table 10) | not used; never assigned. **PA10 (USB ID, SB125) is therefore not free** (v0.2 listed it as free); PD10 (the ZI2's power enable) is free on this board |
| PA13, PA14, PB3 | SWD + SWO (ST-LINK) | debug only |
| PD8, PD9 | USART3 to the ST-LINK virtual COM port | debug console |
| PB0, PB7, PB14 | LD1 green (SB120), **LD2 blue (SB139)**, LD3 red (SB118) (UM1974 7.5, Table 12) | status LEDs (use LD1 first). **PB7 carries a blue LED + resistor: it is not available as a signal input (v0.2 used it for `EGT_DRDY`) unless SB139 is opened.** PE1 is a plain free pin on this board (it is LD2 on the ZI2) |
| PC13 | B1 user button (SB173; PA0 only if SB180 ON) | input |
| PC14, PC15, PH0, PH1 | LSE / HSE oscillator (HSE is the ST-LINK/V2-1 MCO, fixed 8 MHz on PH0: SB148 OFF, SB112 + SB149 ON, SB8 + SB9 OFF; UM1974 7.8.1) | clocks |

Solder bridges: UM1974 Table 12 lists the bridges of every pin above. **VERIFY on the board** the default of any SB that the manual does not print (the bold default marking is lost in the text extraction; section 3a lists the ones that matter). Every other pin of this plan needs no bridge change; the plan assumes none of them needs a bridge change,
except possibly PC2_C / PC3_C (analog switch pins, see ADC row).

## 3. rt-core pins (STM32H743ZIT6, NUCLEO-H743ZI)

| Function | Peripheral | Pins (AF) | Notes |
|---|---|---|---|
| Vehicle bus (D-021, listen + the one tester) | FDCAN1 | PD0 RX, PD1 TX (AF9) | SN65HVD230 on Board A; no termination. PA11/PA12 and PB8/PB9 are also FDCAN1 but USB / I2C: avoided. Header (Zio CN9 on this board family): **VERIFY in CubeMX (T6)** |
| Platform bus (D-009, D-021) | FDCAN2 | PB5 RX, PB6 TX (AF9) | PB12/PB13 avoided: PB13 is the board's ETH_TXD1. Header position and SB: **VERIFY in CubeMX (T6)** |
| C2 chassis IMU, INA226, MLX90614, BME280, later VL53L1X/AS5600 | I2C1 | PB8 SCL, PB9 SDA (AF4) | pull-ups 2.2-4.7 kΩ at the controller end (proposal, HI §3.4). On the H7 PB8 is not a boot pin (BOOT0 is a dedicated pin) |
| MAX31856 EGT, ADXL345 x2 (Board B) | SPI1 | PA5 SCK, PA6 MISO, PD7 MOSI (AF5) | PA7 (MOSI alternative) is Ethernet |
| SPI1 chip selects | GPIO out | PD11 `CS_EGT`, PD4 `CS_ADXL_ENG`, PD3 `CS_ADXL_ARM` | idle high |
| MAX31856 DRDY / FAULT | GPIO in (DRDY on EXTI line 0) | PG0 `EGT_DRDY`, PB4 `EGT_FLT` | **PROVISIONAL (v0.3): `EGT_DRDY` moved from PB7**, which is LD2 on the MB1137 (SB139). PG0 = CN11-59 (Zio CN9-29, D65 plain I/O), no solder bridge, EXTI line 0 is used by no other input. Alternative: keep PB7 and open SB139. PB4 = NJTRST, free with SWD |
| GPS NEO-M8N | USART2 | PD5 TX, PD6 RX (AF7) | 3.3 V logic |
| `SPARK_IN`, `WHEEL_F`, `WHEEL_R`, `GPS_PPS` | TIM4 input capture | PD12 CH1, PD13 CH2, PD14 CH3, PD15 CH4 (AF2) | 16-bit: the overflow count extends it in software; TIM2/TIM5 (32-bit) have no four free channels without Ethernet pins |
| microSD logging (D-072 item 2, D-118 item 2) | SDMMC1 4-bit | PC8 D0, PC9 D1, PC10 D2, PC11 D3, PC12 CK, PD2 CMD (AF12) | the HI §3.4 "MicroSD SPI" line is superseded by D-072. Header and SB of the six pins: **VERIFY in CubeMX (T6)** |
| `V_BAT_SENSE` (power management, D-079) | ADC1 | PA3 (ADC1_INP15) | 1 kHz with DMA (D-079, D-082 item 4) |
| `I_BAT_SENSE` (ACS758LCB-200B via divider) | ADC1 | PA4 (ADC1_INP18) | same ADC as the voltage for paired samples |
| `NTC_1`..`NTC_5` | ADC1 / ADC3 | PA0 (ADC1_INP16), PB1 (ADC1_INP5), PC0 (ADC1_INP10), PC2_C (ADC3_INP0), PC3_C (ADC3_INP1) | `_C` pins go through an analog switch (not 5 V tolerant); whether CN-header routing and SB leave them usable: **VERIFY in CubeMX (T6)**. PB0 (LD1) avoided |
| `TAP_CLUTCH`, `TAP_BRAKE`, `TAP_FAN` (PC817, Board B) | GPIO in | PB10, PB11, PB12 | not connected before Q-031(c) |
| Gear / shift-light WS2812B (optional) | TIM3_CH1 + DMA | PC6 (AF2) | separate buffer (SCHEMATIC S2). PC6 is also SDMMC1_D6: only in 8-bit mode, not used |
| Bike ESP32 link (D-112) | none | none reserved | the platform bus (the ESP32's own SN65HVD230), no H743 pin |
| GSM SIM800L (later, park mode) | UART7 | PE8 TX, PE7 RX (AF7) | **PROVISIONAL (v0.2)**: first free UART pair on the morpho connector (CN12-40, CN12-44). The module RXD gets PE8. AF7 **VERIFY in CubeMX (T6)** |
| GSM reset | GPIO out | PE14 | **PROVISIONAL (v0.2)**: SIM800L RST (CN12-51), idle high |
| VL53L1X XSHUT x2 (Part 2C, later) | GPIO out | PE12 `XSHUT_1`, PE13 `XSHUT_2` | **PROVISIONAL (v0.2)**: both sensors boot at 0x29; enable one at a time (CN12-49, CN12-55) |
| Key-off power-down (D-138): ignition sense | GPIO in | PF2 `KL15_SENSE` | **PROVISIONAL (v0.2)**: KL15 through 100 k / 22 k + 3.3 V clamp on Board A (CN11-52) |
| Key-off power-down (D-138): `HOLD` | GPIO out | PF3 | **PROVISIONAL (v0.2)**: diode-OR with KL15 into the KL30 high-side switch driver; never back-feeds KL15 (CN12-58) |
| ADXL345 data-ready, engine / swingarm | GPIO in (EXTI) | PF9 `ADXL_ENG_INT1`, PF10 `ADXL_ARM_INT1` | **PROVISIONAL (v0.2)**: CN11-56, CN12-42; distinct EXTI lines 9 and 10 |
| INA226 #1 alert | GPIO in (EXTI) | PF11 `INA226_ALERT` | **PROVISIONAL (v0.2)**: CN12-62, EXTI line 11 |
| C2 chassis IMU interrupt | GPIO in (EXTI) | PF15 `C2_IMU_INT` | **PROVISIONAL (v0.2)**: CN12-60, EXTI line 15; needs a 5th core in the G5 cable (6-core LiYCY) |

Debug: SWD PA13/PA14/PB3 (ST-LINK), console on USART3 PD8/PD9 (ST-LINK VCP), status LED LD1 PB0,
button B1 PC13.

Free rt-core pins after this plan (v0.3, MB1137): **PA15, PB2, PB15, PC7, PB7 (only with SB139 open), PD10** plus the whole
of ports E, F, G except the board-reserved PG6, PG7 (USB), PG11 and PG13 (ETH), the v0.2 pins PE7, PE8, PE12, PE13, PE14, PF2, PF3, PF9, PF10, PF11, PF15 and the v0.3 pin PG0: PE0-PE6 (PE1 is free here), PE9-PE11, PE15,
PF0, PF1, PF4-PF8, PF12-PF14, PG1-PG5, PG8-PG10, PG12, PG14, PG15. (PA10 was listed as free in v0.2; it is the USB ID pin here.) Their header routing on the board differs per pin
and is not checked: **VERIFY in CubeMX (T6)** before a free pin is promised to a function.

## 3a. Connector positions and board checks (UM1974 Rev 11, MB1137, 2026-12-02)

The connector position of every signal above (ST morpho CN11/CN12, UM1974 Table 21) is listed in the workspace file `models/kicad-projects/PIN-MAP.md`
(generated from the KiCad schematics). Table 21 has the same pin numbering as the ZI2 table for all signal pins; only the power pin names differ (CN11-6 is E5V, CN12-7 AVDD, CN12-8 U5V). Line numbers below are in the workspace text extraction `local/refs-st/um1974.txt`.

Verified on 2026-12-02: every peripheral signal of this plan (30 pins of the H743, 13 of the G474) exists on its pin in ST's open pin data
(`STMicroelectronics/STM32_open_pin_data`, `STM32H743ZITx.xml` / `STM32G474R(B-C-E)Tx.xml`); no mismatch. The MB1137 carries a silicon revision **Y** MCU (product history, um1974.txt:3771-3775): 400 MHz maximum, which is what D-134 uses.

| Pin / topic | Finding (UM1974) | Action |
|---|---|---|
| Header fitting | the ST morpho headers CN11 / CN12 are **not fitted by default** (um1974.txt:3173) | solder 2 x 35 pin headers, or wire to the Zio headers, before Board A is mounted |
| External 5 V | `E5V` = CN11 pin 6, **4.75-5.25 V, 500 mA** (Table 7, um1974.txt:853-875); jumper JP3 on pins 1-2 (E5V), JP1 OFF, power sequence: external 5 V first, then the USB cable (um1974.txt:842-846, 915-936). VIN (CN11-24, 7-12 V) cannot take the 14.4 V rail. The 500 mA figure is the E5V input limit; the ST890 limits the **USB** path to 500 mA (um1974.txt:811, 836) | Board A buck -> CN11-6; budget the 500 mA; the ZI2's "5V_EXT / JP2 [5-6]" wording no longer applies |
| 3V3 out | on-board regulator U6 (LD39050PU33R) supplies at most 500 mA (um1974.txt:942-944); +3.3 V is on CN11-16 | budget as before |
| PB7 (`EGT_DRDY` in v0.2) | LD2 (blue) is connected to PB7 through SB139 (um1974.txt:956, 1292): the LED + resistor load the pin and the LED lights on every DRDY | **moved to PG0 (PROVISIONAL, above)**; alternative: open SB139 and keep PB7 |
| PB6 (FDCAN2_TX) | no VCP / LPUART1 wiring on MB1137: the ST-LINK VCP is USART3 on PD8 / PD9 (Table 9, um1974.txt:1063-1075); PB6 is only Zio D26 (QSPI_CS, um1974.txt:3118) | none (the ZI2 SB8 / SB9 / SB61 / SB34 / SB66 / SB68 check is void) |
| PA5 (SPI1_SCK) | LD1 sits on PA5 only with SB119 ON and SB120 OFF; the first listed (default) state is PB0 (um1974.txt:954-955, 1288) | CONFIRM SB119 is OFF on the board |
| PA0 (NTC_1) | B1 is on PA0 only with SB180 ON / SB173 OFF; default PC13 (um1974.txt:979-980, 1344). SB179 only routes PA0 to Zio CN10-29 | CONFIRM SB180 is OFF |
| PC8 (SDMMC D0), PC9 (SDMMC D1) | SB116 / SB117 default ON: the pins reach CN12 (um1974.txt:1282-1284) | none; keep SB116 / SB117 ON |
| PB8 / PB9 (I2C1), PF10 | Zio A5 / A4 take PB8 / PB9 only with SB143 / SB138 ON, PF10 / PF5 with SB157 / SB147 (um1974.txt:1356-1370). The morpho pins are direct either way | none while no Zio shield is fitted |
| PB5 (FDCAN2_RX) | on Zio D11 only with SB122 ON (um1974.txt:1300) | none |
| PA7, PB13 | Ethernet RMII_DV / TXD1 are connected only with JP6 / JP7 ON (um1974.txt:1192, 1213); not used by this plan | none |
| Ethernet pins PA1, PA2, PC1, PC4, PC5, PG11, PG13 | while SB13 / SB160 / SB164 / SB178 / SB181 / SB183 / SB182 are ON "these ports must not be used on ST morpho or ST Zio connectors" (um1974.txt:1374-1380) | not used (no Ethernet in the platform) |
| PD8, PD9 | USART3 VCP; the text and Table 9 disagree on the default (text: connected to both ST-LINK and morpho; Table 9: SB5/SB6 for the VCP, SB7/SB4 for morpho; um1974.txt:1063-1075) | not used; CONFIRM on the board if the console is wired |
| PC2, PC3 | the plan names PC2_C / PC3_C (analog-switch pins); Table 21 names the morpho pins PC2 / PC3 (CN11-35, CN11-37; um1974.txt:3215-3216) | VERIFY which pin the ADC input really is |
| HSE clock | MCO of the ST-LINK/V2-1, fixed 8 MHz, on PF0/PH0-OSC_IN by default: SB148 OFF, SB112 and SB149 ON, SB8 and SB9 OFF (um1974.txt:1007-1013) | none; CubeMX: HSE bypass 8 MHz |
| AGND | UM1974 does not say whether AGND is tied to GND on the board (AGND is CN12-32 and CN7-3 only) | measure on the desk; decides R4 of Board A |

EXTI lines (v0.3): `EGT_DRDY` PG0 line 0, ADXL PF9 / PF10 lines 9 / 10, INA226 PF11 line 11, C2 IMU PF15 line 15. **CONFIRM** that `TAP_CLUTCH` PB10 and `TAP_BRAKE` PB11 are polled or timer inputs: if they use EXTI they collide with PF10 / PF11 on lines 10 / 11 (one port per line).

## 4. Assigned twice / board-reserved: none

Checked by script (2026-11-19) against `STM32H743ZITx.xml` and the board `.ioc`:

| Check | Result |
|---|---|
| Pin used by this plan but absent from the LQFP144 pin list | none |
| Pin assigned to two functions | none |
| Pin used by this plan that the board `.ioc` locks (ETH, USB, SWD, VCP, LEDs, button, oscillators) | none |
| Pin assigned here and also in `g474-pin-plan.md` | not applicable: different chips, different boards; the two meet only on the platform bus |

## 5. Checks before this becomes a decision (user)

1. Open the plan in STM32CubeMX for STM32H743ZITx with the NUCLEO-H743ZI board selector and
   confirm there is no conflict (pin, AF, DMA request, clock). T6 produces the `.ioc`.
2. UM1974: the header position of each pin (Zio CN7-CN10 or morpho CN11/CN12) and the default
   solder bridges of the pins used (in particular PD0, PD1, PB5, PB6, PA5, PA6, PD7, PC8-PC12,
   PD2, PC2_C, PC3_C), and on the board itself SB119, SB180, SB139 and the 5 V jumper JP3.
3. SDMMC1 at the planned clock with the card socket wiring on Board A.
4. Then record it as a DECISIONS item and update `SCHEMATIC-README.md` S2-S4 and
   `hardware-integration.md` §10 item 10 ("H743 + G474 pin maps").
