# Hardware Procurement Addendum — service ports, mounting, EMC and bench tools

> Sits next to `hardware-procurement-list.md` (v3.2) and does not replace it. Where it conflicts with `ARCHITECTURE.md` or `DECISIONS.md`, those win. Created 2026-12-01 after D-142 (sealed service ports) and the engine-mount questions (Q-043). Prices are not collected yet ("n/v"); check stores before ordering. **CONFIRM** = not verified against a datasheet or the bike.

## Status of the connector purchase (user, 2026-12-01; rechecked 2026-12-06)

Cable glands (PG7 class) are bought. **No Deutsch DT connectors are bought yet** (deliberately deferred for budget, 2026-12-06). The counts of `hardware-procurement-list.md` v3.0 stay valid: 13 pairs for Wave 1 (6× 2-pin, 2× 3-pin, 4× 4-pin, 1× 8-pin) and 12 more for Wave 2 (7× 2-pin, 3× 3-pin, 2× 6-pin), 25 in all.

## A. Sealed service ports (D-142)

| Item | Qty | Use | Notes |
|---|---|---|---|
| IP67 panel-mount USB socket with cap (USB-C or USB-A panel side; female feed-through or a socket with a flying lead) | 4 (3 + 1 spare) | Main Box: H743 ST-LINK, G474 ST-LINK; ESP32 box | Hole size and thread from the product datasheet (**CONFIRM**). The Nucleo side is **micro-USB** (the NUCLEO-H743ZI ST-LINK socket CN1 is micro-B, not USB-C; check the G474 board and the ESP32 board in hand) |
| IP67 panel-mount RJ45 feed-through with cap | 2 (1 + 1 optional) | Pi 5 box; optional sealed hole on the H743 Main Box (no firmware use, D-142 item 2) | Rectangular or round cut-out depends on the product (**CONFIRM**) |
| Short data cables inside the box (0.2-0.3 m), micro-B plug to the panel socket's plug type | 4 | Nucleo ST-LINK to the panel socket | Must be **data** cables (many micro-USB cables are charge-only); keep short; strain-relief the micro-B plug |
| USB isolator (full-speed) | 1 | laptop to the bike while the engine runs or charges | Ground-loop and transient protection |
| USB ESD/TVS array | 4 | on the Nucleo side of each exposed USB port if the board has none | **CONFIRM** against the Nucleo schematic |
| M12 ePTFE vent plug | 3 | Main Box, Pi box, ESP32 box (pressure equalisation, condensation) | One per box; the vent faces down or sideways |
| Silica gel pouches | 6 | inside each box | Replace on service |
| Cap lanyards / captive caps | as needed | keep the port caps on the box | |

## B. Drilling and sealing tools

| Item | Qty | Use |
|---|---|---|
| Step drill bit (4-20 mm class) | 1 | clean holes in ABS/PC; pilot hole first, low speed |
| Hole punch or hole saw for 12.5 mm (PG7) and the port sizes | 1 set | |
| Deburring tool, files, masking tape | 1 set | drill before electronics go in; mask the surface |
| Spare PG7 gland O-rings / sealing washers | 10 | |
| Adhesive-lined 3:1 heat-shrink | 1 set | strain relief at glands and connector backs (`hardware-integration.md` §3.4) |

## C. Mounting hardware (engine hanger, frame, trays)

| Item | Qty | Use | Notes |
|---|---|---|---|
| Aluminium flat bar or L-bracket stock, 3 mm | 1 set | engine-hanger bracket for the engine `ADXL345` box, IMU box brackets | The bracket bolts under an existing engine or frame bolt; the engine casing is never drilled. Rigid mounting (the sensor must see the engine) |
| Stainless bolts, nuts and washers M6 and M8, nylon-insert nuts | 1 assortment | brackets | Match the existing engine bolt thread and length on the bike (**CONFIRM**) |
| Medium thread-locker | 1 | all brackets | Not on the plastic boxes |
| Rubber-lined P-clamps (several diameters) | 1 assortment | cable runs and frame-tube mounts | |
| Aluminium enclosure for the engine-side box | 1 | ABS softens near 80 degC (general value, **CONFIRM** the part) | Measure the real casing temperature with the IR thermometer first |
| Soft silicone dampers/mounts | 1 set | Main Box and Pi box on their trays (not the IMU boxes) | `hardware-integration.md` §4.1 |
| Cable ties, spiral wrap, abrasion sleeve | 1 assortment | | |

## D. EMC parts

| Item | Qty | Use | Notes |
|---|---|---|---|
| Snap-on ferrite cores, 5-7 mm cable class | 20 | one outside each of the six Main Box glands (`hardware-integration.md` §5) plus the engine-bay `ADXL345`, EGT and spark-clip runs; 20 % spare | Count again after routing (**CONFIRM**) |
| Shielded cable `LiYCY` and twisted pair `FLRY-B` | per `hardware-procurement-list.md` | unchanged | CAN needs a twisted pair of about 120 ohm characteristic impedance; special CAN cable is optional, an ordinary twisted pair is fine for this prototype |
| 120 ohm resistors | 6 | CAN end terminations on the bench and in the bus | Two per bus only |
| Differential I2C extender modules (PCA9615 class) | 2 | contingency for Q-043 option (b) | Buy only if the noise test (S8) fails |

## E. Deutsch DT (not bought yet)

| Item | Qty | Notes |
|---|---|---|
| DT housings (plug and receptacle), by pin count | 25 pairs, split as above | Wedgelocks and the matching sizes come with each part or kit (**CONFIRM**) |
| DT contacts for the wire gauges used | 25 pairs of contacts plus 20 % | 22 AWG and 0.22 mm2 `LiYCY` need the small-gauge contacts (**CONFIRM** the part numbers) |
| DT blank seal plugs | 20 | unused cavities |
| Crimp tool for DT solid contacts | 1 | a generic pliers crimp is not reliable |

## F. Bench and test tools (see `hardware-bringup-test-plan.md`)

| Item | Qty | Notes |
|---|---|---|
| Solderless breadboards, 830 points | 3 | breadboards are for functional tests only, never a vibration or a noise test |
| Jumper wires (short, 10-15 cm) and dupont sets | 1 set | |
| Logic analyzer | 1 | **CONFIRM** if on hand (the docs assume one) |
| Bench power supply 12 V with current limit | 1 | **CONFIRM** if on hand |
| IR thermometer | 1 | engine casing temperature |
| Multimeter | 1 | |
| Pull-up resistors 2.2-4.7 kohm, 100 nF capacitors | 1 assortment | |
| Spare `ADXL345` module | 1 | |
| Small CAN sensor node MCU board | 0-1 | only if Q-043 option (c) is chosen; not bought |

## Not bought, on purpose

Wideband lambda (LSU 4.9) stays Phase 2 (`hardware-procurement-list.md` §2C). No separate Ethernet switch for the bike.
