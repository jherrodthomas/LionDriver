# Independent watchdog and 5 V cut-off

**Design draft. Calculated only, not built, not tested, not reviewed.** Covers HWSR-501d and the gap found in [POWER-INPUT.md](POWER-INPUT.md).

![Circuit](out/watchdog-circuit.png)

## What it does

1. **Cuts the 5 V** if the converter U1 fails and passes battery voltage. Without it, one fault could destroy the detectors
   (6 V limit), the CAN transceivers and the safety chip together.
2. **Releases the relay** if the safety chip stalls, runs too fast, or the 5 V is too low or too high. It does not need the
   safety chip for this.
3. **Stops the safety chip from sending** at the same time: the latch also puts the CAN transceivers in listen-only mode
   ([SAFETY-CHIP.md](SAFETY-CHIP.md)).

Every trip ends the same way: relay off, nothing sent, stock camera connected.

## Parts

| Ref | Part | Job |
|---|---|---|
| Q2 | onsemi NVTFS5C673NL, 60 V (same as Q1) | Switch between the converter and everything on 5 V |
| U3 | TI LM74502-Q1 (same as U2). OV pin: 36k / 10.5k, 0.1 % | Drives Q2. Opens it within 1 us, by its own trip |
| U4 | TI TPS3762D02OVDDFRQ1. Sense pin: 57.6k / 10k, 0.1 % | Precise trip with self-test. Holds Q2 open until the ignition is switched off. Supplied from C1, not from U1 |
| LF, R26, D3 | Coilcraft XGL4020-102MEC, 1.0 uH, and 0.1 ohm, with 4 x 22 uF behind them; D3: SBRS81100N, as D1 | Slow the rise behind Q2, so U3 has time. **R26 stops the coil from ringing.** The relay is fed from before R26 |
| Upstream capacitors | 2 x 10 uF, 75 V ceramic and C24, 47 uF, 63 V hybrid | U1's output. Must survive battery voltage. **C24 keeps its value at high voltage**, ceramics lose most of it |
| Z2 | ST SM6T39CAY (same as Z1) | Limits the ringing after Q2 opens |
| W1 | TI TPS3850H50QDRCRQ1 | Window watchdog with its own clock, plus 5 V monitor |
| W2 | TI TPS7A1650AQDGNRQ1, 60 V in, 5 V out | Own supply for W1 and W3, from C1 |
| W3 | TI SN74LVC2G74QDCURQ1 | Latch. After any trip the relay stays off until the safety chip re-arms it |
| Q3, Q4 | onsemi NTRV4101PT1G and 2V7002KT1G | Two switches in series with the relay coil: Q3 from the latch, Q4 from the safety chip |

**Why two overvoltage trips:** the precise one (U4) takes up to 100 us. A shorted converter passes 6 V within a few
microseconds. The fast one (U3) is less precise and does not latch. Together they cover both.

**Why a latch:** W1 gives a pulse of about 0.2 s, then allows again. With a stalled chip the relay would switch on and off.

## Results

`python watchdog.py`, full output: [results](out/watchdog-results.txt). All with U3 at its highest trip point.

| Case | Protected 5 V peaks at |
|---|---|
| U1 shorted, battery at 13.5 V | 5.2 V |
| U1 shorted during a load dump (35 V) or a pulse (47 V) | 5.1 V |
| U1 half shorted (1 to 20 ohm), worst case | 5.9 V (limit 6.0 V) |
| Same without the cut-off | 10 V at 2 ohm, or 40 V in a load dump |
| Fast short **and** U3's own trip already dead | 9 to 40 V. **Not survived**, so U3 is tested at every start |

| Watchdog | Value |
|---|---|
| Signal from the safety chip | Every 10 ms, at the end of the 100 Hz safety task |
| Too early / too late | Below 2.2 ms / above 23.4 to 31.6 ms |
| Missed signals | One passes, two may trip |
| Stalled chip to released relay | At most 37 ms, including 5 ms for the relay. LionDriver's limit is 100 ms |

**Corrected with the real parts:** the first version (2.2 uH, no resistor) let the 5 V ring up to about 6.3 V when U1 is half shorted at about 2 ohm. The earlier
check only tried 0.15, 0.6, 5 and 20 ohm and missed it. Without C24, the upstream side would have reached 70 V in a 47 V pulse, above Q2's 60 V.

## Rules for the safety chip

1. Send the signal only after the safety task and the relay check have both finished. Never from a timer interrupt.
2. Re-arm the latch only before engaging, never automatically after a trip. Read the latch back.
3. **Test at every start, before the relay is used:** stop the signal (latch must drop), trip U3, then start U4's self-test.
   The last two cut the chip's own supply, so it restarts. It notes the test in its data flash, and checks after the restart that
   the power really went. If the chip keeps running, the cut-off is dead: do not allow engagement.
4. Set the latch before arming the alarm, and disarm the alarm before any wanted trip. See [ALARM.md](ALARM.md).
5. The test lines must be high-impedance or blocked by a diode when idle, so they cannot shift the trip points.

**After a cut-off the safety chip is dead, but the [alarm](ALARM.md) still sounds:** it runs from the 12 V side and W3. The windshield module
has its own 12 V branch. It must also warn "take over" when the safety module goes silent. It does so within 60 ms, see [LINK.md](LINK.md).

## Differences from LionDriver's DC-02

DC-02 also holds the safety chip in reset. This design does not: it only takes away the relay. The chip's internal watchdog
restarts it. This avoids a reset loop at start-up and during firmware updates. To be confirmed in the safety review.

## Open points

1. **U3's lowest trip point is 5.11 V; U1 may reach 5.07 V.** Load steps must overshoot by less than 0.04 V. Measure on a board.
2. **Fault in U1 and a 47 V pulse at the same moment:** the upstream side reaches 53 V, Q2 allows 60 V. If C24 has dried out
   as well, it would be about 63 V. That needs three faults at once.
3. **Shared points remain:** F1, Z1, D1 and C1 feed everything. Losing them releases the relay, which is safe. One failed part in
   W2 could damage W1 and W3 together; the relay then depends on Q4. This needs a dependent failure analysis.
4. **Broken divider resistors** at U3 and U4 can hide an overvoltage. The safety chip measures both sense pins, but its own pin
   leakage can falsify a reading by 0.3 V when hot. Only the change with the test line counts.
5. **No 3.3 V regulator any more:** the chosen safety chip runs on the protected 5 V (limit 6.0 V).
6. **Failed U1 stays powered** until the ignition is off. Nothing should draw current, but check for heat.
7. **Assumed, not read:** the coil's behaviour above its current limit, the resistance of the failed converter (0.15 to 20 ohm), capacitor wear, C24's
   resistance in the cold. Ceramic curves are the makers' typical ones.
8. **The start test** must be shown not to delay or disturb the stock camera path.
9. No ASIL claim: failure rates and diagnostic coverage are not calculated.

Datasheets read: [LM74502-Q1](https://www.ti.com/lit/ds/symlink/lm74502-q1.pdf), [TPS3762-Q1](https://www.ti.com/lit/ds/symlink/tps3762-q1.pdf),
[TPS3850-Q1](https://www.ti.com/lit/ds/symlink/tps3850-q1.pdf), [TPS7A16A-Q1](https://www.ti.com/lit/ds/symlink/tps7a16a-q1.pdf),
[SN74LVC2G74-Q1](https://www.ti.com/lit/ds/symlink/sn74lvc2g74-q1.pdf), [LMR36506-Q1](https://www.ti.com/lit/ds/symlink/lmr36506-q1.pdf). Prices and stock not checked.
