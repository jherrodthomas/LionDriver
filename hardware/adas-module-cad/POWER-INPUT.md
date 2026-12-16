# 12 V input protection

**Design draft. Calculated only, not built, not tested, not reviewed.**

![Circuit](out/power-input-circuit.png)

## What drives the design

- **The supply is the ignition line.** LionDriver's record says the Toyota harness has no constant 12 V wire. The camera
  hangs on the same line. **A short inside the module must not blow the car's fuse**, or the stock camera goes dark too.
- **Two loads, kept apart.** The safety part needs about 1.9 W, the windshield module about 7.5 W (estimates, losses
  included). The windshield module may switch off in a dip. The safety part must carry on, or stop with the relay off.

## Parts

| Ref | Part | Job |
|---|---|---|
| F1 | Bel 0685T3000-01, 3 A slow, 63 V, 1206, AEC-Q200 | Clears a short in the module before the car's fuse. First part after the connector |
| Z1 | ST SM6T39CAY, 600 W, both directions, AEC-Q101 | Absorbs pulses. Behind F1, so a shorted diode opens F1 |
| D1, D2 | onsemi SBRS81100N, 100 V 1 A Schottky, AEC-Q101 | One per branch. Block reversed battery and negative pulses |
| C1 | Panasonic EEH-ZC1J470V, 47 uF, 63 V hybrid, -55 to +125 C | Holds the safety part up in short dropouts |
| C2 | TDK CGA6P1X7R1N106M250AC, 10 uF, 75 V ceramic | Input of the windshield switch |
| U1 | TI LMR36506MSC5RPERQ1, 3 to 65 V in, 5 V 0.6 A out | 5 V for the safety chip, CAN, relay and detectors |
| U2 + Q1 | TI LM74502-Q1 with onsemi NVTFS5C673NL, 60 V | Windshield switch. Held off until the plug check has passed, see [SCHEMATIC.md](SCHEMATIC.md) |
| R1 to R4 | 150k / 10k and 51k / 10.2k, 1 % | U2 switches off above 18.6 to 21.3 V, and below 6.2 to 7.4 V |
| F2 | Bel 0685P2000-01, 2 A fast, 63 V, 1206, AEC-Q compliant | Clears a short in the windshield cable. Melts at 0.2 A2s, F1 at 1.64 |

**Monitoring:** the safety chip measures the input voltage (HWSR-505b) and the 5 V rail. **Below 4.61 to 4.69 V on the 5 V rail the
[independent watchdog](WATCHDOG.md) switches the relay off.** The relay needs nearly its full voltage, and the detector's trip point falls with the supply.

## Results

`python power_input.py`, full output: [results](out/power-input-results.txt).

| Event | Result |
|---|---|
| Pulse 1, -150 V, 10 ohm | Input -54 V. Schottky blocks 67 of 100 V. Both loads unaffected |
| Pulse 2a, +112 V, 2 ohm | 27 V at the input, 47 V with worn-out capacitors. Lowest limit 60 V |
| Pulses 3a and 3b | Harmless |
| Load dump limited to 35 V, 0.4 s | Safety part runs. Windshield module switches off |
| Jump start, 24 V | Safety part runs. Windshield module switches off |
| Reversed battery, -14 V | Blocked, nothing conducts |
| Cranking to 8 V | Safety part runs. Windshield module may switch off |
| Cranking to 6 V | Safety part runs. Windshield module off |
| Cranking to 4.5 V | 5 V rail falls to 3.5 V: relay off. The [safety chip](SAFETY-CHIP.md) keeps running (down to 2.93 V), CAN stops |
| Supply gone completely | 5 V held for 1.2 ms, then relay off |

The relay goes off at about 5.7 V on the battery wire. That is the safe direction: the stock camera path closes.

At -40 C the surge diode starts to conduct just below 35 V and takes about 2.3 J in a load dump. The datasheet's 600 W
rating is for 1 ms, so this has to be confirmed by test.

The [alarm](ALARM.md) also runs from C1, through its own 12 V limiter. It draws up to 30 mA, only while it sounds.

## Open points

1. **The car's own fuse on this line is unknown.** F1 only protects the camera if it melts first. Read the fuse rating and
   measure the current the line can spare: the module takes up to about 1 A at 12 V, more at low voltage.
2. **Hard shorts.** A short close to the connector could reach about 108 A. F1 is only rated to interrupt 50 A, F2 100 A. Measure the wiring
   resistance. F1's fast sister, 0685P3000-01, interrupts 100 A, but would have to be checked against the surge pulses first.
3. **Windshield cable shorted through a long or thin cable:** F2 may take longer than the 1.2 ms the safety part can hold. The
   module then restarts with the relay off.
4. **U1 failing so that 12 V reaches the 5 V rail:** cut-off designed, see [WATCHDOG.md](WATCHDOG.md). U1's output capacitors
   are rated for 63 and 75 V.
5. **Unlimited load dump** (about 100 V, older alternators) is not covered.
6. **Board noise filter** (CISPR 25) is not designed.
7. **The switch may only turn on when the windshield module is plugged in**, see the plug check in [LINK.md](LINK.md).
8. **Windshield module input:** it must accept 6 to 21 V and its cable plug must be rated for it. Not checked.
9. **Pulse shapes** are as commonly quoted. The ISO standards themselves were not read.
10. **Fuse data** is now from Bel's datasheets (Feb 2025). Melting values are typical. Prices and stock not checked.

Datasheets read: [ST SM6TY](https://www.st.com/resource/en/datasheet/sm6t39ay.pdf), [onsemi MBRS1100T3](https://www.onsemi.com/download/data-sheet/pdf/mbrs1100t3-d.pdf),
[onsemi NVTFS5C673NL](https://www.onsemi.com/download/data-sheet/pdf/nvtfs5c673nl-d.pdf), [TI LMR36506-Q1](https://www.ti.com/lit/ds/symlink/lmr36506-q1.pdf),
[TI LM74502-Q1](https://www.ti.com/lit/ds/symlink/lm74502-q1.pdf). Fuse: [Bel product page](https://www.belfuse.com/products/circuit-protection/fuses/c1t-3).
