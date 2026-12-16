"""Voltage and heat of every resistor on the schematic, against its type's limits.

    python resistors.py

Starts with the worst case: the full highest voltage of its nets across each resistor, for ever. Where that is not possible, REAL gives the true load.
Heat limits are for 85 C around the part. Reasons: PARTS.md. A calculation, not a test.
"""
from circuit import PARTS, V_MAX, ohms

KIND = {"AC0603": (.1, 75), "AT0603": (.1, 75), "ERJP08": (.66, 500), "ERJ-8B": (1., 10)}      # W at 70 C, V; ERJ-8B voltage not read, not needed
HOT = (155 - 85) / (155 - 70)
W4_AVG = .40 * .55                       # A: highest current limit of W4, times the share of time it stays on before it overheats (estimate)
TERM = (.115 * 60) ** 2 / 120            # one CAN wire at battery voltage: the chip's own limit, 115 mA, through two 120 ohm in parallel
REAL = {**{r: (TERM, "one CAN wire shorted to battery, while sending") for r in ("R6", "R7", "R8", "R97")},
    "R17": (.001, "charges 33 nF once per start"), "R96": (.001, "charges 22 nF once per start"),
    "R26": (.54 ** 2 * .1, "full 5 V load"), "R81": (.001, "empties 88 uF, 1 mJ each time"),
    "R89": ((W4_AVG * 10) ** 2 / 20 / .55, "sounder shorted while the alarm is on"), "R101": ((W4_AVG * 10) ** 2 / 20 / .55, "same")}
bad, worst = 0, {}
for p in PARTS.values():
  if p.kind != "R": continue
  v = max(V_MAX[n] if n != "GND" else 0 for _, n in p.pins.values())
  w, why = REAL.get(p.ref, (v * v / ohms(p.value), "highest voltage across it"))
  code = p.order.split()[1]; pw, vmax = next(x for k, x in KIND.items() if code.startswith(k))
  if p.ref in REAL: v = min(v, (w * ohms(p.value)) ** .5)
  ok = w <= pw * HOT and v <= vmax; bad += not ok
  if not ok or p.ref in REAL: print(f"  {p.ref:5}{p.value:>6} ohm  {w * 1e3:6.1f} of {pw * HOT * 1e3:.0f} mW  {'ok' if ok else 'PROBLEM'}   {why}")
  else:
    k = code[:6]; worst.setdefault(k, []).append((w / (pw * HOT), v / vmax, p.ref))
for k, x in worst.items():
  a, b = max(x), max(x, key=lambda t: t[1]); print(f"  {len(x)} x {k}: warmest {a[2]} at {a[0]:.0%} of its heat limit, highest voltage {b[2]} at {b[1]:.0%}  ok")
print("\n" + ("ALL CHECKS PASS" if not bad else f"{bad} PROBLEM(S)")); raise SystemExit(bad > 0)
