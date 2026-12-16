# Surge protection for the CAN wires

**Design draft. Calculated only, not built, not tested, not reviewed.** Covers the CAN wires at the car connector.
The 12 V supply input has its own design: [POWER-INPUT.md](POWER-INPUT.md).

## Circuit

| Item | Choice |
|---|---|
| Part | 3 x **TI ESD2CAN24DBZRQ1**, SOT-23, one per bus: car (CAN0), radar (CAN1), camera (CAN2). A fourth protects the [link](LINK.md) at the windshield plug |
| Connection | Pins 1 and 2 to CAN high and CAN low, pin 3 to ground. Nothing in series with the wires |
| Place | Between the car connector and the relay. The wire runs connector, diode, then relay, without a branch |
| Ground | Pin 3 straight to the ground plane with its own vias, about 1.5 nH in all. Ground plane to the connector's ground pin |
| Choke | None. TI measured up to 70 V spikes from common-mode chokes when a wire is shorted to 12 V ([SLLA271](https://www.ti.com/lit/an/slla271/slla271.pdf)) |
| CAN transceivers | Must be rated for at least +/-58 V on the bus pins, with their own ESD rating. Chosen: TCAN1051HG-Q1, +/-70 V, see [SAFETY-CHIP.md](SAFETY-CHIP.md) |
| Tap resistors | The 100k detector taps connect after the diode, size 0603 or larger |

## Why this part

| | TI ESD2CAN24-Q1 (chosen) | TI ESD2CAN36-Q1 | onsemi SZNUP2105L |
|---|---|---|---|
| Working voltage | 24 V | 36 V | 24 V |
| Clamps at | 37 V typical at 5.7 A | **61 V** at 4.3 A | 33 V typical at 5 A, 37 V at 8 A |
| Capacitance, limit | 5 pF | 3.5 pF | **30 pF** |
| Leakage, limit at 25 C | 50 nA | 50 nA | 100 nA |

The 36 V part clamps above the detector's 47 V and the transceiver's 58 V. The onsemi part takes more current and is the
fallback, at six times the load on the bus. All values are from the makers' datasheets.

## Results

`python surge.py`, full output: [results](out/surge-results.txt). Clamping values in the datasheet are typical, so 10 % was added.

| Pulse | CAN wire | Detector pin (limit 6 V) |
|---|---|---|
| ESD 15 kV contact, after the first 5 ns | 46 V | 3.9 V |
| Slow pulse 85 V through 100 nF (ISO 7637-3 style) | 42 V, without diode 81 V | 5.2 V, **without diode 9.9 V** |
| Steady voltage just below where the diode conducts, 35.5 V | 35.5 V | 4.6 V |

- **Layout decides the first nanosecond.** At 15 kV the calculated spike is about 145 V with 1.5 nH to ground and over
  700 V with 10 nH. The transceiver's own ESD rating has to absorb it. Only a test can confirm this.
- **The slow pulse draws 6.6 A, above the 5.7 A rating**, which is for a pulse about 30 times longer. The energy is about 3 % of
  that rated pulse, so it should survive. Confirm by test.
- **Signals:** the two diodes add 10 pF per wire in the stock path, which is negligible at 500 kbit/s.

## If a diode fails shorted

| Shorted wire | Stock path |
|---|---|
| CAN high | **Dead, whatever the relay does. The camera loses the car, including emergency braking** |
| CAN low | Messages still get through in the calculation |

This is the same weakness LionDriver's review found in comma's box (RR-2026-010, F-07). The fault shows at once, because
the bus stops. Any CAN transceiver on these wires can fail in the same way, so removing the diodes does not remove the risk.

**Decided by the project lead, 2026-12-15: one diode per wire.** The short is carried as a known risk.

| Known risk | |
|---|---|
| Fault | A diode on CAN high of the car or camera bus fails shorted to ground |
| Effect | The stock path is dead in either relay position. The camera's emergency braking is lost. The module cannot restore it |
| Detection | The bus stops at once, so the module sees no valid messages. Whether the car warns the driver is **not confirmed** |
| Why accepted | The CAN transceivers on the same wires can fail the same way, so a second diode would not remove the risk |
| Still to do | Failure rate and FMEDA row, a bench test with each wire shorted, and a check of the car's own warning |
| Requirement | TSR-702 and HWSR-702 ask for no active component in the stock path. The diodes sit across it, not in it. An assessor has to accept that reading |

**Not chosen:** two diodes in series per wire. It would survive one short, but needs a part of about 12 to 15 V each so that
the pair still clamps below 47 V. No such part has been checked. Two of the chosen part would clamp near 74 V, too high.

## Not covered

1. **More than 24 V lasting on a CAN wire**, for example a wire shorted to battery during a load dump. The diode would overheat.
2. **Behaviour at +85 C.** The surge ratings used are for 25 C.
3. **The USB-C side** toward the windshield module.
4. **Tests:** ISO 10605 (ESD) and ISO 7637-3 (pulses on signal wires). LionDriver lists this as required and open (DM-13).
