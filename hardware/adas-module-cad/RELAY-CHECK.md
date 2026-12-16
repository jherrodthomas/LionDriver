# Relay position check

**Design draft. Simulated only, not built, not reviewed.** Meant for HWSR-506a / TSR-506: read back the real relay
position, independent of the drive signal, in both directions, within 0.3 s.

![Circuit](out/relay-check-circuit.png)

## Principle

The circuit measures the voltage across each stock-path contact, one for CAN high and one for CAN low.

- **Closed contact:** the voltage is close to zero, whatever is being sent.
- **Open contact:** the camera side and car side differ as soon as one side talks and the other does not.

It does not read messages, so it works with any traffic. It sees each wire separately, so one stuck wire is caught.

## Circuit

| Item | Value | Status |
|---|---|---|
| Taps | Both sides of both stock-path contacts, 100k in series, close to the relay | design |
| Divider, per tap | 100k in series, 14.7k to ground, 1.24k + 237k to 5 V, **all 0.1 %, 25 ppm/K**. Ratio 0.122 | [calculated](detector.py) |
| Detector | Window comparator per wire, trips at 0.2 V across the contact in either direction (24 mV after the divider) | calculated: 0.11 to 0.26 V on normal CAN levels |
| Comparator part | **2 x TI TLV9022QDGKRQ1**, one per wire, on the 5 V supply, outputs pulled up to the same 5 V, as the [safety chip](SAFETY-CHIP.md) runs on 5 V | chosen from the datasheet, see [PARTS.md](PARTS.md) |
| Output sense | Low = voltage across the contact. The firmware must invert it. No 5 V supply reads as "closed", which counts as a fault while intercepting | design |
| Glitch filter | Pulses under 0.5 us ignored | design |
| Safety chip inputs | 2 detector outputs, plus the receive lines of the car and camera CAN transceivers it already has | design |

The stock path itself holds only relay contacts, with [surge diodes](SURGE.md) across it to ground. The taps hang on it through 100k resistors, so a failed or unpowered
detector should not disturb the camera (HWSR-702). To be confirmed on the bench.

## Logic, every 10 ms

`share` = time with a voltage across the contact / time somebody is talking, per wire.

| Relay command | Both wires must show | Otherwise, 3 times in a row |
|---|---|---|
| Off, stock path | share below 0.10 | fault "not joined" |
| On, intercepting | share above 0.30 | fault "not separated" |

- No judging for 20 ms after the command changes.
- Less than 0.1 ms of talking in 10 ms proves nothing. After 100 ms without proof the result is "unproven".
- Faults stay latched until the next power cycle.

## Reaction

| Result | Reaction |
|---|---|
| Not separated | Stop all sending and forwarding, switch the relay off, warn the driver |
| Not joined | No actuation, refuse engagement, warn the driver that emergency braking may be unavailable (FSR-07.06). If both wires are apart, keep passing messages: see below |
| Unproven | Do not switch to intercept; if already intercepting, switch off |

**At every start:** prove the stock path first, then switch over and prove separation, before any steering or braking
command. This also tests the detectors: one that is dead or always on fails one of the two steps.

## Pass-through when the relay does not return

Project lead's choice, 2026-12-15. If the relay stays stuck in intercept, the camera is cut off from the car. The module
then passes messages between them, so emergency braking has a chance to keep working.

- **What passes:** what LionDriver forwards today (TSR-704). Every car message goes to the camera. Every camera message
  goes to the car unchanged, including emergency braking (`0x283`, `0x344`, `0x411`), except steering, cruise and lane
  display (`0x2E4`, `0x191`, `0x343`, `0x412`). The module sends nothing of its own.
- **Starts** only with both wires proven apart 3 times in a row and no twin messages. One stuck wire: no pass-through.
- **Stops** after one 10 ms slot without that proof, or at the first twin message. After 3 stops it stays off until the
  next power cycle. The relay fault itself stays latched throughout.
- **Twin message:** the same ID and data received on both sides. This only happens on a joined bus. Forwarding there
  would repeat every message endlessly. It is a second proof that does not rely on the detectors, which share one supply.

This is a fallback, not a repair: it needs a working, powered module, so the driver warning stays on.

**Not known:** whether the car keeps emergency braking available while the four blocked messages are missing. Test this
on the reference car, parked, before relying on it. The alternative is to pass those four as well.

**LionDriver changes needed:** TSR-710 and today's code stop forwarding on any relay fault. They would have to tell
"not separated" (stop forwarding) from "not joined" (pass through).

## Simulation results

`python relay_check.py` (takes about 12 minutes; `--runs 50` is quicker). Full output: [results](out/relay-check-results.txt).
Conditions were varied at random: driver strength, traffic, termination, ground offset, noise, and the detector's resistor, offset and supply errors.

| Case | Result |
|---|---|
| Either or both wires stuck, either direction | 200 of 200 found in each case, within 39 ms |
| Relay ignores a new command | Found within 60 ms of the command (limits: 300 ms, and 100 ms for the return to stock) |
| Healthy relay, random conditions | 0 false trips in 22 minutes of simulated bus time with the chosen parts (136 minutes with the earlier, simpler model) |
| Ground offset up to 2 V while intercepting | 0 false trips |
| Pass-through, both wires apart | Started in 200 of 200, 30 ms after the fault or 60 ms after a failed command, no false stops |
| Pass-through, only one wire apart | Never started |
| Stuck relay frees itself | Detectors alone stop pass-through within 19 ms; the twin-message guard should be faster |
| Both detectors stuck on, relay really joined | Never forwarded with the twin-message guard, always without it |
| Weak stock contact | 6 % found at 5 ohm, 58 % at 10 ohm, 98 % or more from 15 ohm, within 0.6 s |

The first version used 0.3 V and gave one false trip in 22 minutes: a weak driver plus a 0.35 V ground offset hid the
voltage on one wire. With the chosen parts, every corner tried, up to 2 V offset and over
20,000 random boards, keeps a share of at least 0.82 (calculated without noise or ringing).

These minutes are far too few to claim a false-trip rate for real driving.

## What it does not find

1. **Detector failing while driving.** A dead detector on the stock path, or one stuck on while intercepting, shows
   only at the next switch-over or start.
2. **Open NO contact on the camera side** while intercepting: the camera bus loses its termination resistors. CAN error counters may show it.
3. **Both detectors share one 5 V supply.** Each wire has its own chip, so one failed chip affects one wire only. A low
   supply also lowers the trip point. The [independent watchdog](WATCHDOG.md) monitors the 5 V and cuts it off if it rises.
   Common causes still need analysis.
4. **Contact resistance below about 10 ohm.**

## Next, before relying on it

1. Confirm the detector's trip point on a bench, from -40 to +85 C. It is calculated from datasheet limits only.
2. Check ringing and contact bounce on a bench, with a real camera and real wiring. The model has neither.
3. Confirm the termination in the harness. The model uses 60 or 120 ohm on the camera side and none on the car side, as in comma's box: the
   second 120 ohm depends on a wire loop in the harness (pins 13 and 15). An earlier version had 120 ohm on both sides, which was wrong.
4. Run the [safety chip code](../relay-check-firmware/README.md) on real hardware. So far it is tested on a PC only.
5. **Project decision:** LionDriver decided on 2026-10-16 (DQ-209 option A) to keep comma's box and not pursue this
   readback (DC-03). Using this module means reopening that decision. The LionDriver repo was not changed.
