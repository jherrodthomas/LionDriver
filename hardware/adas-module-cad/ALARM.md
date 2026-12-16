# Alarm in the safety module

**Design draft. Calculated only, not built, not tested, not reviewed.** Covers LionDriver's TSR-516 and HWSR-516 to 516b.

![Circuit](out/alarm-circuit.png)

## What it does

| Case while engaged | Who starts the alarm | First sound after |
|---|---|---|
| Computer dies or link is lost | Safety chip | 95 ms |
| Safety chip stalls or restarts | The circuit itself | 54 ms |
| 5 V cut off or converter dead | The circuit itself | 24 ms |

LionDriver's limit is 500 ms after detection. The driver braking or switching off is not a fault: the chip disarms the alarm first, and it stays silent.

**How it works without the safety chip:** while engaged, the chip keeps a capacitor charged. The watchdog's latch W3 holds the alarm back as long
as the relay is allowed. If the latch trips, or loses its power, the alarm sounds until the capacitor is empty. After a restart the chip reads the
capacitor, knows it was engaged (TSR-516 d), and takes the alarm over. A transistor (Q10) cuts the reading line while the
chip has no power; otherwise the charged capacitor would feed the dead chip.

## Parts

| Part | Job |
|---|---|
| VCC PI-TH22-1235-RK | Sounder with its own tone generator. At least 90 dB at 30 cm, 3.5 kHz, 3 to 16 V, 30 mA, 22.8 x 10 mm |
| W4: TI TPS7A1601AQDGNRQ1, set to 12 V | Switch and voltage limiter in one, 60 V input. Runs from C1, before the 5 V converter |
| 88 uF ceramic, 47k and 330k | Holds "engaged" for 3.1 s in the worst case, 93 s at most |
| 2 x 20 ohm in parallel | The chip measures the sounder current here |
| Diodes SBAS116LT1G, transistors 2V7002KT1G | See [PARTS.md](PARTS.md) |

**Own sound pattern:** the safety chip pulses its alarms. A continuous tone means the chip itself is gone.

## Is it loud enough?

**Probably, but not shown.** Calculated 70 to 84 dB at the driver's ear, depending on distance (0.6 to 0.9 m) and on how much the trim and lid take (0 to 10 dB, assumed).

ISO 7731 asks for at least 65 dB, which is met, plus one of these:

| Rule | Result at 0.7 m with 5 dB loss |
|---|---|
| 15 dB above all noise | **Not met.** 78 dB, but 83 dB needed in a car with 68 dB(A) at 70 mph |
| 13 dB above the noise close to the alarm's pitch | Met if the cabin noise near 3.5 kHz is below 65 dB. Likely, because road noise is mostly low. **Not measured** |

## Start test

Before each first engagement, in about half a second, audible as short chirps: arm with the latch still tripped, let go of the pin, disarm, set the latch, arm, sound.
The chip compares the current and the capacitor voltage at every step. **In the simulation it finds all 14 single faults tried.** If a step fails, engagement is not allowed.

**Limit:** the current shows that the sounder is driven, not that it can be heard. A blocked opening is only noticed by the driver missing the chirps. A
microphone in the windshield module could check this.

## Rules for the safety chip

1. Set the latch first, then arm. Allow engagement only once the capacitor reads above 1.5 V **and** 0.3 s have passed. The chip
   cannot read more than about 2 to 4 V through Q10, so it cannot see a full charge.
2. Disarm before any wanted trip and when the driver takes over.
3. After a restart, read the capacitor before disarming. If it is charged, sound the alarm for at least 3 s.

## Open points

1. **The sounder is not an automotive part.** It is rated for -20 to +100 C in use and -30 C in storage. A cold car can be colder. I found no
   sounder with its own tone generator and automotive qualification.
2. **No sound if all 12 V is lost**, for example when F1 blows or the ignition line breaks. The windshield module is then dead too. Only a small battery or a
   large capacitor would cover this.
3. **Cabin noise and trim loss must be measured.** A second sounder would add about 3 dB, but there is no space for it on the board.
4. **3.5 kHz is hard to hear** for some older drivers. Include them in the test.
5. **If only the safety chip's program hangs** and its pin stays on "arm", the alarm runs until the ignition is off or the chip restarts.
6. **The lid now has 12 holes of 3 mm.** Dust and moisture protection needs a sound-permeable membrane, not chosen.
7. **Hot transistor leakage decides the 3.1 s.** The datasheet allows 10 uA at 125 C and 60 V; 2 uA is assumed at 85 C and 5 V. Measure it on real parts.
   Also assumed: capacitor leakage, diode voltages from a typical curve, 20 ms for the sounder to start.
8. Both alarms, this one and the windshield module's, may sound together. They must be easy to tell apart from the car's own warnings.

`python alarm.py`, full output: [results](out/alarm-results.txt). Read: [VCC PI series](https://vcc.co/wp-content/uploads/2025/10/Piezo-Indicators.pdf),
[TI TPS7A16A-Q1](https://www.ti.com/lit/ds/symlink/tps7a16a-q1.pdf), [ISO 7731:2003 preview](https://cdn.standards.iteh.ai/samples/33590/23420e332c4c49c781f090ab4d915518/ISO-7731-2003.pdf),
cabin noise from [Car and Driver](https://www.aol.com/articles/fortunate-sones-were-changing-way-140000619.html). No Corolla figure found. Prices and stock not checked.
