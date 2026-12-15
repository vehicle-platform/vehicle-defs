# 2026-12-15: NUCLEO-G474RE first flash, option bytes, boot check

Runbook `two-board-bringup-runbook.md` section 4, steps 1-3. Board powered from the ST-LINK USB only, nothing else wired.

## Conditions

| Item | Value |
|---|---|
| Board | NUCLEO-G474RE, sticker MB1367D |
| Silicon | DEV_ID 0x469, REV_ID 0x2003 (rev X), `DBGMCU_IDCODE` 0x20036469; 512 KB flash, DBANK = 1 |
| ST-LINK | V3, firmware V3J16M9; target voltage 3.28 V |
| Tools | STM32CubeProgrammer CLI v2.24.0; Arm GNU Toolchain 15.3.Rel1 (gcc 15.3.1) |
| Image | `vehicle-safety-node` `1c80640`, `cubemx/` Debug preset, `safety-node.elf`: text 22816 B, data 12 B, bss 2660 B |
| Reads | SWD hot-plug memory reads (`-r32`, `mode=HOTPLUG`), so the running image is not halted |

## Steps and results

1. **Flash:** `STM32_Programmer_CLI -c port=SWD -w safety-node.elf -v -rst`: download verified, software reset.
2. **Boot check before the option bytes** (after the software reset of step 1):

   | Item | Read | Expected | |
   |---|---|---|---|
   | `SystemCoreClock` | 0x0A21FE80 = 170 000 000 | 170 MHz | pass |
   | `RCC_CFGR` SWS | 3 (PLL) | PLL | pass |
   | `s_reset_csr` | 0x1C000000 (SFT, BOR, PIN) | software reset | pass |
   | `s_reset_cause` | 4 = `RESET_CAUSE_SOFTWARE` | software | pass |
   | `RCC_CSR` after boot | 0x00000003 (flags cleared by RMVF, LSI on) | flags cleared | pass |
   | `s_hw_config_flags` | 0x03 = `BAD_BOR_LEV` + `BAD_IWDG_SW` | those two, option bytes not yet set | pass |
   | `s_noinit_bad` | 0 | 0 | pass |
   | abnormal reset counter | magic 0x1DE6C0DE, count 0, check 0xFFFFFFFF | valid, 0 | pass |
   | IWDG PR / RLR / WINR | 3 (/32) / 0x63 (99) / 0xFFF | about 100 ms, window off | pass |
   | FDCAN1 `CCCR` | 0x00001003 (INIT, CCE) | not started (`SAFETY_BOOT_START_FDCAN` undefined) | pass |
   | FDCAN1 `NBTP` | 0x02130D01: NSJW 2, NBRP 20, NTSEG1 14, NTSEG2 2 | 500 kbit/s, 17 tq, 88.2 % | pass |
   | GPIOC `ODR` | 0x0000 (PC2, PC4, PC5 low) | actuators low | pass |
   | GPIOB `ODR` | 0x1000 (PB12 high, PB0/PB1 low) | CS idle high, mirror LEDs low | pass |
   | GPIOA `ODR` | 0x0000 (PA5 low) | LD2 low | pass |

   Read again a few seconds later: same reset CSR and cause, so no IWDG reset loop.

3. **Option bytes:** raw output `ob-displ-before.txt`, `ob-displ-after.txt` (ST-LINK serial number redacted).
   - Before: `nSWBOOT0` 0, `nBOOT0` 1 and `NRST_MODE` 3 were already at the target values; `BOR_LEV` 0 (about 1.7 V) and `IWDG_SW` 1 (software watchdog) were not. RDP 0xAA (level 0), untouched.
   - Command, as in `vehicle-safety-node/cubemx/README.md`: `-ob nSWBOOT0=0 nBOOT0=1 BOR_LEV=4 IWDG_SW=0 NRST_MODE=3`: "Option Bytes successfully programmed".
   - After: exactly two fields changed, `BOR_LEV` 0x4 ("BOR Level 4, reset level threshold is around 2.8 V") and `IWDG_SW` 0x0 ("Hardware independent watchdog").
   - **CONFIRM items of the safety-node README resolved:** the option names are spelled as the README writes them, and CubeProgrammer v2.24.0 maps `BOR_LEV` code 4 to about 2.8 V.

4. **Boot check after the option bytes** (hard reset through the ST-LINK NRST):

   | Item | Read | |
   |---|---|---|
   | `s_hw_config_flags` | 0x00 | pass |
   | `s_reset_csr` / cause | 0x04000002 (PINRSTF; bit 1 is LSIRDY) / 7 = `RESET_CAUSE_PIN` | pass |
   | abnormal reset counter | 0 | pass |
   | `SystemCoreClock`, IWDG, GPIO `ODR` | unchanged from step 2 | pass |

## Deviations and open items

- The CubeProgrammer CLI fails with "Unable to list supported devices" when started through a symbolic link: it finds its device database relative to the path it was started from. A wrapper script that `exec`s the binary at its install path works.
- Outputs were checked through `GPIOx_ODR` only, not with a scope on PC4/PC5/PB0/PB1 as step 3 asks; the scope check is open.
- No FDCAN internal loopback on the G474 (runbook section 4 step 4: no bench image yet). The FDCAN check is the boot pre-start check once T13 defines `SAFETY_BOOT_START_FDCAN`, and the platform link of section 5.
- Not tested: an IWDG starvation reset with the hardware watchdog, a power cycle (BOR/power-on cause), the fault path on target (T26).
