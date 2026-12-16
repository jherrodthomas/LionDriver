"""How much of each ceramic capacitor is really left, against what the chips ask for.

    python capacitors.py

Voltage effect: read off the makers' typical curves. Then the lowest tolerance, 15 % for temperature (X7R limit) and 10 % for ageing.
Reasons: PARTS.md. A calculation, not a test.
"""
TOL = {"TDK": .8, "KEMET": .9}
USES = [  # place, part, uF, share left at this voltage, voltage, needed uF, who asks
  ("C10 converter input, normal", "TDK", 10, .74, 13.5, 2.2, "TI LMR36506-Q1, rated value"),
  ("C10 converter input, jump start", "TDK", 10, .47, 24, 2.2, "same"),
  ("C40, C41 safety chip bulk, each", "KEMET", 10, .93, 5, 4.7, "NXP, after tolerance and ageing"),
  ("C42 safety chip core input", "KEMET", 4.7, .71, 5, 2.2, "NXP, same"),
  ("C52 safety chip 1.1 V", "KEMET", 4.7, .98, 1.1, 2.2, "NXP, same"),
  ("C51 safety chip 2.5 V", "KEMET", .22, .98, 2.5, .14, "NXP, lowest value"),
  ("C31 watchdog's own supply", "KEMET", 10, .93, 5, 2.2, "TI TPS7A16A-Q1"),
  ("C85 alarm supply", "TDK", 10, .79, 12, 2.2, "TI TPS7A16A-Q1"),
  ("C30, C84 inputs of both, load dump", "KEMET", 2.2, .56, 35, .1, "TI TPS7A16A-Q1"),
  ("C80 to C86 alarm memory, each", "KEMET", 22, .90, 3.5, 22 * .6, "alarm.py"),
]
bad = 0
print(f"{'Place':38}{'Printed':>9}{'Left':>9}{'Needed':>9}")
for place, maker, uf, bias, v, need, who in USES:
  left = uf * TOL[maker] * bias * .85 * .9; ok = left >= need; bad += not ok
  print(f"{place:38}{uf:6} uF{left:6.2f} uF{need:6.2f} uF  {'ok' if ok else 'PROBLEM'}   {who}, at {v} V")
print("\nCoil L1, XGL4020-682: converter limits its current to 1.11 A; the coil has lost 10 % at 1.6 A  ok")
print("Upstream and protected 5 V capacitors: see watchdog.py, which uses the full curves.")
print("\n" + ("ALL CHECKS PASS" if not bad else f"{bad} PROBLEM(S)")); raise SystemExit(bad > 0)
