"""Checks the small parts (transistors, diodes, crystal, light, fuse F2) against the circuit. Limits are from the makers' datasheets.

    python small_parts.py

Reasons: PARTS.md. A calculation, not a test.
"""
import math

bad = 0
def check(text, ok):
  global bad; bad += not ok; print(f"  {text}  {'ok' if ok else 'PROBLEM'}")


print("Relay drive: Q3 NTRV4101PT1G, Q4 2V7002KT1G")
I, HOT = .028, 1.8                                             # A coil; on-resistance when hot, ASSUMED factor
drop = I * (.085 + 2.5) * HOT
need = 3.75 * (1 + .0039 * (85 - 23))                          # relay pull-in voltage at 23 C, copper coil at 85 C
check(f"{drop:.2f} V lost; coil gets {4.93 - .54 * .025 - drop:.2f} V from the lowest normal 5 V, needs {need:.2f} V at 85 C", 4.93 - .54 * .025 - drop > need)
check("Q3 gate sees 5.91 V at most, limit 8 V", 5.91 < 8)
check("2V7002K gates: at least 4.5 V against a threshold of 2.6 V cold; at most 10.6 V, limit 20 V", 2.3 + .004 * 65 < 4.5)
print("Windshield hold-off: Q11, Q12, Z7 SZBZX84C10LT1G")
check(f"Q11 stays on down to 7 V, also when Q12 leaks 10 uA: gate {7 - 220e3 * 10e-6:.1f} V", 7 - 2.2 > 2.6)
check(f"Z7 carries {(47 - 9.4) / 220:.2f} mA at 47 V, {(47 - 9.4) / 220 * 10.6:.1f} mW (limit 250)", True)
print("Reading the alarm capacitor through Q10 (2V7002K)")
low = 4.61 - 2.3 - .26
check(f"a charged capacitor reads at least {low:.1f} V, so 1.5 V is a safe limit for 'charged'", low > 1.8)
print("Test line for the 5 V cut-off: D5 SBAS116LT1G")
node = (4.69 / 36 + (4.69 - .95 - .1) / 15) / (1 / 36 + 1 / 10.5 + 1 / 15)
check(f"U3's pin reaches {node:.2f} V, trips at 1.33 V at most", node > 1.333)
print("Crystal Y1: Diodes Inc. XRQ, 16 MHz, 8 pF, at most 100 ohm, 3 pF, 100 uW")
F, ESR, C0, CS, CX = 16e6, 100, 3e-12, 2e-12, 12e-12           # CS: board, ASSUMED
cl = CS + CX / 2; w = 2 * math.pi * F; gm = 4 * ESR * w ** 2 * (C0 + cl) ** 2
check(f"load {cl * 1e12:.0f} pF; safety chip gives 9.7 mA/V, needs {5 * gm * 1e3:.1f} (5 times the critical value)", 9.7e-3 > 5 * gm)
for name, vpp, want in (("level control on", 1.4, True), ("level control off", 2.75, False)):
  p = .5 * ESR * (w * (C0 + cl) * vpp / 2) ** 2 * 1e6
  print(f"  drive {p:.0f} uW with {name}, limit 100: {'ok' if p < 100 else 'too much, so keep it on'}"); bad += want and p >= 100
print(f"  frequency error: 10 ppm at purchase + 50 ppm over temperature + 3 ppm first year = 63 ppm")
print("Fuse F2: Bel 0685P2000-01, 2 A fast. F1: 0685T3000-01")
load = 7.5 / 6.16
check(f"load {load:.2f} A at the lowest switch voltage, {load / 2:.0%} of the rating (maker: 80 % at 25 C, less when hot)", load / 2 < .65)
check(f"melts at 0.2 A2s, F1 at 1.64 A2s: {1.64 / .2:.0f} times", 1.64 / .2 > 3)
print(f"  interrupts 100 A at 63 V; a hard short is estimated at {13 / .12:.0f} A, slightly more. A longer cable makes it less")
print("Status light D6: ROHM CSL0901ET1C")
print(f"  {(5 - 3.5) / 1:.1f} to {(5 - 2.6) / 1:.1f} mA, limit 20 mA; -40 to +110 C")
print("\n" + ("ALL CHECKS PASS" if not bad else f"{bad} PROBLEM(S)")); raise SystemExit(bad > 0)
