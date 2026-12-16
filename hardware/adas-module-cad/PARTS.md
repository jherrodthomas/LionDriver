# Parts research, safety module

Checked 2026-12-15. "Datasheet" means the maker's document was opened and read. "Search result" means only a summary was
seen, so check it before relying on it. Nothing has been bought or tested.

## Relay: one TE Axicom IM, type IM03GR (candidate)

One relay with two changeover contacts switches CAN high and CAN low together. It can be wired like the two switches in
comma's harness box, including their CAN termination contacts. All rows below are from the makers' datasheets.

| | TE IM (chosen) | Panasonic SFS2-DC12V | 2 x TE SRS2 (earlier pick) |
|---|---|---|---|
| Contacts | 2 changeover | 2 NO + 2 NC, linked | 1 NO + 1 NC each, linked |
| Air temperature | -40 to +85 C | -40 to +85 C | -40 to **+80 C** |
| Size | 10 x 6 x 5.65 mm | 40 x 13 x **24 mm** | 2 x 28.2 x 17.9 x 6.2 mm |
| Smallest signal | 100 uV, gold over PdRu, twin contacts | 5 V, 1 mA (reference value) | NC contact 3.3 V, 1 mA |
| Vibration, functional | 20 g, 10 to 500 Hz | 1.5 mm double amplitude, 10 to 55 Hz | 5 g on NC |
| Shock, functional, 11 ms | 50 g | 200 m/s2, about 20 g | 10 g on NC |
| Coil | 140 mW | 360 mW | 2 x 210 mW |
| Release time | max 3 ms, 5 ms with diode | max 20 ms | Not noted |

**Why a mechanical relay:** comma's box uses electronic switches (DG4xx family). LionDriver review RR-2026-010 F-02 found
that the stock path is not guaranteed when the box loses its supply. A normally closed metal contact needs no power.

Open points for the IM:

1. **No linked contacts.** The relay gives no proof of its own position, so HWSR-506a must be met by checking the CAN bus
   in both states (allowed by WP-H-02 DC-03), within 0.3 s. Draft design: [RELAY-CHECK.md](RELAY-CHECK.md). SFS2 is the fallback if linked
   contacts are required; the module would then be much taller than 24 mm. Linked contacts alone would not be enough
   either: an open NO contact does not prove that the NC contact closed.
2. **Coil voltage.** The 5 V type (IM03GR) on a regulated supply keeps vehicle transients off the coil. Read from the
   datasheet graph, it needs about 0.95 of its rated voltage to pull in at +85 C, so the supply has little room to sag.
   If it sags too far, the relay releases to, or stays in, the stock path.
3. **Order the right type.** IM4x types are latching and stay switched without power. They must not be used here.
4. **Temperature has no margin.** +85 C equals LionDriver's assumption, before heating inside the module.
5. **Magnetic fields** shift the operate and release voltage, per the datasheet. Keep it away from magnetic mounts and speakers.
6. **Automotive grade.** No AEC-Q200 statement was found. Older TE datasheets list automotive applications; the newest
   one read does not. Ask TE.
7. **Stock** was seen only in search results (Newark, about 1,370 pieces of IM03GR; may be out of date).

Ruled out: Elesta SIF222 (+70 C per datasheet). TE SRL6 (+85 C, but AgSnO2 contacts with a 10 mA minimum).
Not read: Panasonic SF-Y and AGQ, IDEC RF1V.

Datasheets: [TE IM](https://tecel.ru/catalog_docs/5838), [Panasonic SFS](https://assets.rs-online.com/v1698859717/Datasheets/04c5ff8ad3ab1a744ed1134f3167974c.pdf),
[Elesta SIF222](https://static.chipdip.ru/lib/089/DOC014089085.pdf), [TE SRS2](https://docs.rs-online.com/7485/A700000014079037.pdf),
[TE SRL6/SRL7](https://docs.rs-online.com/3259/A700000015976033.pdf)

## Relay detector: 2 x TI TLV9022QDGKRQ1 (chosen)

Dual open-drain comparator, VSSOP-8, one chip per CAN wire. Datasheet values ([TI SNOSDA9E](https://www.ti.com/lit/ds/symlink/tlv9022-q1.pdf)), limits over temperature where given:

| | TLV9022-Q1 (chosen) | TLV3202-Q1 | TLV1702-Q1 |
|---|---|---|---|
| Grade | AEC-Q100, -40 to +125 C | AEC-Q100, -40 to +125 C | AEC-Q100, -40 to +125 C |
| Offset, limit | 2 mV | 6 mV | 5.5 mV |
| Input current | 5 pA typical | 5 nA limit | 20 nA limit |
| Delay | 100 to 150 ns typical | Not compared | 460 to 560 ns typical |
| Inputs with the supply off | Stay high impedance, up to 5.5 V | Clamped to the supply | Clamped to the supply |
| Output | Open drain | Push-pull | Open collector |

- **Why this one:** lowest offset, and inputs that do not load the CAN wires when the module has no power (HWSR-702).
- **Why two duals, not the quad TLV9024-Q1:** same performance, but one failed chip cannot fool both wires at once.
- **The resistors matter more than the chip.** With 0.1 % parts the trip point stays within 0.11 to 0.26 V on normal CAN
  levels. With 1 % parts it spreads over 0.00 to 0.46 V, so **1 % resistors must not be used**. Run `python detector.py`.
- **Wire voltage range:** works from -3.7 to 40.7 V, absolute maximum at about 47 V, no clamp diodes needed. The
  diodes in [SURGE.md](SURGE.md) keep pulses below that.
- **No built-in hysteresis:** the output can chatter near the trip point. The 0.5 us glitch filter has to absorb that.
- **Delay and input current are typical values**; the datasheet gives no limit for either.
- **Price and stock:** not confirmed. TI lists the part as active. The only exact match found was a small reseller at
  2.65 USD, marked sold out. Check a main distributor before ordering.

## CAN surge protection: 3 x TI ESD2CAN24DBZRQ1 (chosen)

Dual 24 V diode in SOT-23, AEC-Q101, one per CAN bus. Comparison, results and the shorted-diode risk: [SURGE.md](SURGE.md).
Datasheets read: [TI ESD2CAN24-Q1](https://www.ti.com/lit/ds/symlink/esd2can24-q1.pdf), [TI ESD2CAN36-Q1](https://www.ti.com/lit/ds/symlink/esd2can36-q1.pdf),
[onsemi NUP2105L](https://www.onsemi.com/download/data-sheet/pdf/nup2105l-d.pdf). Price and stock not checked.

## 12 V input

Fuse, surge diode, Schottky diodes, 5 V converter and windshield switch: [POWER-INPUT.md](POWER-INPUT.md).

## Safety chip and CAN transceivers (chosen)

NXP S32K344 and 4 x TI TCAN1051HGDRQ1, no 3.3 V regulator: [SAFETY-CHIP.md](SAFETY-CHIP.md).

## Independent watchdog and 5 V cut-off

Watchdog, voltage monitors, cut-off switch, latch and their own supply: [WATCHDOG.md](WATCHDOG.md).

## Small parts (chosen)

Checked with `python small_parts.py`: [results](out/small-parts-results.txt). Calculated from datasheets, not tested.

| Part | Where | Why it fits |
|---|---|---|
| onsemi **2V7002KT1G**, N transistor | Q4 to Q12 | 60 V, automotive (AEC-Q101). Switches fully from 5 V. One type for nine places |
| onsemi **NTRV4101PT1G**, P transistor | Q3, relay plus side | 20 V, AEC-Q101, loses almost nothing at 28 mA. The relay gets 4.79 V and needs 4.66 V at 85 C |
| onsemi **SBAS116LT1G**, diode | D4, D5, D7 to D9 | Low leakage, so it does not empty the alarm capacitor. AEC-Q101 |
| onsemi **SBRS81100N**, Schottky | D3, D10 | Already used for D1 and D2 |
| onsemi **SZBZX84C10LT1G**, 10 V Zener | Z7 | Protects the gate of Q11. AEC-Q101 |
| Bel **0685P2000-01**, 2 A fast fuse | F2 | Melts 8 times earlier than F1, interrupts 100 A |
| Diodes Inc. **XR32H1I016.0000A0Q**, 16 MHz crystal | Y1, with 2 x 12 pF | -40 to +125 C, AEC-Q200. The safety chip can drive it four times over |
| ROHM **CSL0901ET1C**, green light | D6 | -40 to +110 C, AEC-Q102 |

**What choosing them changed**
- **The alarm capacitor grew from 66 to 88 uF.** Real transistors leak more when hot than first assumed; the alarm could have stopped after about 2.3 s instead of 3.
- **Firmware:** keep the crystal's automatic level control on. Without it the crystal is overdriven (116 uW, limit 100).
- **Board:** the pin next to the crystal pins must not switch quickly. It is left unused.

**Open:** the crystal's order code is put together from the maker's scheme and must be confirmed. Prices and stock not checked. The relay's 0.13 V margin at 85 C is small.

Datasheets read: [2V7002K](https://www.onsemi.com/pdf/datasheet/2n7002k-d.pdf), [NTRV4101P](https://www.onsemi.com/pdf/datasheet/ntr4101p-d.pdf), [BAS116L](https://www.onsemi.com/pdf/datasheet/bas116lt1-d.pdf),
[BZX84C](https://www.onsemi.com/pdf/datasheet/bzx84c2v4lt1-d.pdf), [Bel 0685P](https://www.belfuse.com/media/datasheets/products/circuit-protection/ds-CP-0685P-series.pdf),
[Bel C1T](https://www.belfuse.com/media/datasheets/products/circuit-protection/ds-cp-c1t-series.pdf), [Diodes XRQ](https://diodes.com/datasheet/download/XRQ.pdf),
[ROHM CSL0901ET](https://fscdn.rohm.com/en/products/databook/datasheet/opto/led/chip_mono/csl0901et1(c)-e.pdf).

## Capacitors and coils (chosen)

Checked with `python capacitors.py`: [results](out/capacitor-results.txt), and `watchdog.py`. Calculated, not tested.

| Part | Where |
|---|---|
| Panasonic **EEH-ZC1J470V**, 47 uF 63 V hybrid, 8 mm wide, 10.8 mm tall | C1, C24 |
| TDK **CGA6P1X7R1N106M250AC**, 10 uF 75 V | C2, C10, C14, C15, C85 |
| KEMET **C1210C225K1RACAUTO**, 2.2 uF 100 V | C30, C84 |
| KEMET **C1210C226K4RACAUTO**, 22 uF 16 V | C20, C21, C25, C26, C80 to C82, C86 |
| KEMET **C1210C106K4RACAUTO**, 10 uF 16 V | C31, C40, C41 |
| KEMET **C0805C475K4RACAUTO**, 4.7 uF 16 V | C42, C52 and one per CAN chip |
| KEMET C0603 and C0805 AUTO series, 12 pF to 1 uF | All small ones, codes in [parts-list.csv](out/parts-list.csv) |
| Coilcraft **XGL4020-682MEC**, 6.8 uH | L1, converter |
| Coilcraft **XGL4020-102MEC**, 1.0 uH | L2, filter after the cut-off |

All are listed as AEC-Q200. Ceramic capacitors keep only part of their printed value under voltage: the 10 uF 75 V type has 74 % left at 13.5 V and about 20 % at 50 V.
With tolerance, temperature and ageing, every place still has what its chip asks for.

**What choosing them changed:** C24 and R26 are new, the filter coil went from 2.2 to 1.0 uH, several capacitors grew. Reasons: [WATCHDOG.md](WATCHDOG.md).

**Open**
- **C1 and C24:** data from a [distributor page](https://www.digikey.com.au/en/products/detail/panasonic-industry/EEH-ZC1J470V/9842042), Panasonic's own datasheet was not read.
- **Curves are typical values**, not guaranteed. Two places are tight: the safety chip's 2.5 V and core input capacitors.
- **18 large ceramics** (3.2 x 2.5 mm) take board space and can crack when the board bends. Keep them away from screws and edges.
- Prices and stock not checked.

Data read: [Coilcraft XGL4020](https://www.coilcraft.com/pdfs/xgl4020.pdf), [TDK 10 uF](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/196/cga6p1x7r1n106m250ac_5F00_200131.pdf) (2020 copy),
[KEMET 22 uF](https://search.kemet.com/component-documentation/download/specsheet/C1210C226K4RACAUTO), [KEMET 2.2 uF](https://search.kemet.com/component-documentation/download/specsheet/C1210C225K1RACAUTO).

## Resistors (chosen)

Checked with `python resistors.py`: [results](out/resistor-results.txt). Calculated, not tested.

| Type | Pieces | Where |
|---|---|---|
| Yageo **AC0603**, 1 %, 0.1 W, 75 V | 48 | Pull-ups, pull-downs and other plain places |
| Yageo **AT0603**, 0.1 %, 25 ppm/K, 75 V | 20 | Relay position check, and the dividers at U3 and U4 |
| Panasonic **ERJP08**, 1 %, 0.66 W, withstands surges | 7 | CAN end resistors, alarm discharge and current reading |
| Panasonic **ERJ-8BWFR100V**, 0.1 ohm, 1 W | 1 | R26, against ringing |

All are AEC-Q200 types, -55 to +155 C. Full codes: [parts-list.csv](out/parts-list.csv).

**What choosing them changed**
- **U3's divider is now 36k / 10.5k.** The earlier 34.4k is not in the standard value series of this type.
- **Temperature and ageing are now counted** in the trip points, 0.35 % per resistor instead of 0.1 %. U3 trips at 5.11 to 5.96 V, including the safety chip's pin leakage.
- **The sounder's 10 ohm is now two of 20 ohm.** With a shorted sounder, one alone would have overheated.

**Open:** R26's data is from a [distributor page](https://www.digikey.ca/en/products/detail/panasonic-industry/ERJ-8BWFR100V/1711656). The ERJP08 sheet is a 2015 copy. The codes follow the makers' schemes;
check at order time that each value is made. Prices and stock not checked.

Datasheets read: [Yageo AC](https://www.yageogroup.com/content/datasheet/asset/file/PYU-AC_51_ROHS_L), [Yageo AT](https://www.yageogroup.com/content/datasheet/asset/file/PYU-AT_51_ROHS_L),
[Panasonic ERJP](https://assets.rs-online.com/v1699294094/Datasheets/cc89f03d5ee7dc93d5e829392f20ae18.pdf).

## Car-side connector: Molex 501876-1840

The header comma's harness box uses. 18 way, 2.00 mm pitch, right angle, 2 A.

- **Size used, 20.0 x 14.5 x 8.3 mm, is inferred, not read.** Search results gave 14 mm length for 12 way and 18 mm for
  16 way (so 20 mm for 18), 14.5 mm depth for 12 way, 8.3 mm height for 10 way. Molex's drawing would not load.
- Sources disagree on temperature: to +85 C or to +105 C.
- Get the [Molex drawing](https://www.molex.com/en-us/products/part-detail/5018761840) before ordering a housing.

## Alarm sounder: VCC PI-TH22-1235-RK

Circuit, loudness and start test: [ALARM.md](ALARM.md).

## Link to the windshield module

Messages, checks, plug pinout and protection: [LINK.md](LINK.md).

## Device-side connector: JAE DX07S024XJ1R1100, USB-C

The receptacle comma's box uses. The LionDriver wiring file calls it Hirose; it is a JAE part.

- [JAE drawing](https://static.chipdip.ru/lib/318/DOC012318633.pdf) (2016 issue): 9.39 mm wide, 9.65 mm deep, mouth
  centre 1.6 mm above the board, 2.8 mm past the board edge. The 3.5 mm height in the CAD is an estimate from this.
- The plug body starts 1.15 mm outside the mouth, so the mouth must sit almost level with the wall. The board has a
  small tongue there.
- A distributor search result showed it out of stock.

Same connectors do not make the module plug-in compatible. Pinout, cable orientation, ignition sense and supply still
have to match comma's box.
