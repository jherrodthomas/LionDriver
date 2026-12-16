# Safety chip and CAN transceivers

**Design draft. Chosen from datasheets and calculated only. Not built, not tested, not reviewed.**

| Job | Choice |
|---|---|
| Safety chip | **NXP S32K344EHT1MLLST**, 100-pin LQFP, -40 to +125 C. |
| 3.3 V regulator | **None.** The chip runs directly from the protected 5 V |
| CAN transceivers | **4 x TI TCAN1051HGDRQ1**: car, radar, camera, and the link to the windshield module |

## Safety chip

| | NXP S32K344 (chosen) | ST STM32H725 (in comma's device) | TI TMS570LS1224 | TI AM2634-Q1 |
|---|---|---|---|---|
| Core | Cortex-M7, **two in lockstep**, 160 MHz | One Cortex-M7, 550 MHz | Two Cortex-R4F in lockstep, 180 MHz | Cortex-R5F, lockstep possible, 400 MHz |
| Safety rating in the datasheet | ASIL D | None | Made for safety systems, no ASIL in what was read | ASIL D |
| Memory | 4 MB flash, 512 KB RAM, all with ECC | 1 MB, 564 KB, ECC | 1.25 MB, 192 KB, ECC | No program flash inside, 2 MB RAM |
| CAN | 6, all CAN FD | 3, CAN FD | 3, classic only | 4, CAN FD |
| Supply | **5 V or 3.3 V** | 1.6 to 3.6 V | 1.2 V and 3.3 V | Several |
| Package | 100-pin LQFP | Several | 144-pin LQFP | 324-ball BGA |

**Why the S32K344**
- **It checks itself.** Two cores run the same code and are compared. LionDriver records the STM32H725 as a single core without
  lockstep (HE-01), claims only low coverage for its CPU (DQ-069), and misses the ASIL C target by 0.16 points (DQ-362).
- **Same core type as today.** The safety rules and the [relay check](../relay-check-firmware/README.md) are C code for a Cortex-M7.
  The drivers (CAN, timers, watchdog, flash) must be written new.
- **5 V supply.** One part and one dangerous failure less: a failed 3.3 V regulator cannot overload the chip. It also keeps running
  down to 2.93 V, so a deep crank no longer restarts it.

**What it costs:** LionDriver's chip runs at 240 MHz today, this one at 160 MHz. The processor load is not measured yet. The CAN receive
queue uses 288 KB; it fits in 512 KB, but should shrink. **comma's firmware will not run on it unchanged.**

**Core supply:** the chip also needs a supply for its core (pin V15). NXP allows 5 V there directly for this chip, as long as it stays cool enough.
The [schematic](SCHEMATIC.md) does that. An external transistor could make 1.5 V instead, see the heat table.

## CAN transceivers

| | TCAN1051HG-Q1 (chosen) | TCAN1042-Q1 | TCAN1044A-Q1 |
|---|---|---|---|
| Voltage allowed on the CAN wires | +-70 V | +-58 V, H version +-70 V | +-58 V |
| Ground offset it can receive through | +-30 V | +-30 V | +-12 V |
| 5 V supply limit | 7 V | 7 V | 6 V |
| Extra mode | **Listen only** | Standby | Standby |
| Unpowered | No load on the bus | No load | No load |

**Why listen only:** the watchdog's latch controls this pin on the car, radar and camera transceivers. If the safety chip
fails, the watchdog releases the relay **and** stops the chip from sending. Without it, a faulty chip could still disturb the car's bus with
the relay off. A resistor pulls the pin to "listen only", so a missing signal is safe.

**The fourth transceiver** carries the link to the windshield module, because the S32K344 has no USB. At 5 Mbit/s,
three completely full CAN buses need about 48 % of it, 57 % with commands and status in the simulation; at 2 Mbit/s, 96 %. Design: [LINK.md](LINK.md).

## Power and heat

`python safety_chip.py`, full output: [results](out/safety-chip-results.txt). Datasheet maximums where given.

| | Result |
|---|---|
| 5 V rail | 0.31 A average, 0.54 A peak. The converter gives 0.6 A, so little is left |
| Heat in the module | 2.3 W |
| Inside the chip, 85 C air around it | 119 C (limit 150 C) |
| Inside the chip, 105 C air around it | 146 C. Very little margin |
| The same with an external transistor for the core | 95 C and 117 C at best. 0.7 to 0.8 W moves to the transistor |

## Changes elsewhere in the design

- **All logic is now 5 V.** The watchdog's own supply W2 becomes the 5 V version, TPS7A1650AQDGNRQ1. The relay detectors' outputs are pulled up to
  the protected 5 V.
- **The start test is noted in the chip's data flash**, which survives the power cut.
- **The chip must not measure the 5 V rail against itself.** Its reference is the same rail. It has to compare with its internal 1.2 V reference.

## Open points

1. **Core supply transistor:** leave room for it on the board until the real current is measured. NXP's recommended types were not read.
2. **Order code** is from NXP's part number list. Price and stock not checked.
3. **AEC-Q100 and the safety manual:** the datasheet names ASIL D and automotive use, but gives no AEC-Q100 grade for the part. The safety manual and
   its conditions were not read.
4. **LionDriver impact:** a new chip changes the hardware analysis, firmware drivers, tool chain and tests. The gain in the ASIL C
   metric is expected, not calculated.
5. **Processor load** of the safety code at 160 MHz must be measured on an evaluation board first.
6. **Chip current** is NXP's example configuration, not this software.
7. **Not examined:** Infineon AURIX (datasheet did not load), the larger TMS570LC4357 (file too large), and ready-made safety supply chips that
   might replace parts of the watchdog.
8. **Package size** is the usual 100-pin LQFP size. NXP's drawing was not read.

Datasheets read: [NXP S32K3xx](https://www.nxp.com/docs/en/data-sheet/S32K3xx.pdf), [ST STM32H725](https://www.st.com/resource/en/datasheet/stm32h725ag.pdf),
[TI TMS570LS1224](https://www.ti.com/lit/ds/symlink/tms570ls1224.pdf), [TI AM2634-Q1](https://www.ti.com/lit/ds/symlink/am2634-q1.pdf),
[TI TCAN1051-Q1](https://www.ti.com/lit/ds/symlink/tcan1051-q1.pdf), [TI TCAN1042-Q1](https://www.ti.com/lit/ds/symlink/tcan1042-q1.pdf),
[TI TCAN1044A-Q1](https://www.ti.com/lit/ds/symlink/tcan1044a-q1.pdf). Only the relevant parts of each.
