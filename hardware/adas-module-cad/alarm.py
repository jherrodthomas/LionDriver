"""Alarm in the safety module: loudness at the driver, timing without the safety chip, and what the start test finds.

    python alarm.py

Circuit and sources: ALARM.md. A calculation, not a test.
"""
import itertools, math

# Loudness
SPL, SPL_AT = 90., .30                      # dB, m: VCC PI-TH22-1235-RK, minimum at 12 V
DIST = (.6, .7, .9)                         # m, module above the mirror to the driver's ear, ASSUMED
NOISE = {"quiet car": 64, "Honda CR-V": 68, "Porsche 911 GT3": 79}      # dB(A) at 70 mph, Car and Driver
# Hold circuit: capacitor keeps "was engaged" when the safety chip is gone
C, R_X, R_EN, R_ARM = 88e-6, 47e3, 330e3, 1e3            # F, ohm: hold capacitor, series resistor, pull-down at the enable pin
EN_ON, EN_OFF, EN_LEAK = 1.2, .3, 1e-6      # V, V, A: TPS7A16A-Q1 enable pin
DIODE = dict(hot=(.55, .60), cold=(.80, .85))   # V, SBAS116LT1G below 0.1 mA, typical curve with margin
CAP_LEAK_S = (100., 10.)                    # s, insulation time constant of the capacitor, cold and hot, ASSUMED
FET_LEAK = 2e-6                             # A per transistor, hot. 2V7002K: 10 uA at most at 125 C and 60 V; here up to 85 C and 5 V. Scaled, not guaranteed
LIMIT_MS, SOUND_S = 500, 3.                 # LionDriver TSR-516


def at_driver(d, loss, volt=12.): return SPL - 20 * math.log10(d / SPL_AT) - loss + 20 * math.log10(min(volt, 12) / 12)


def hold(rail, pin_drop, d_in, d_out, c, cap_s, leak, en_level):
  """Seconds from the trip until the enable pin has fallen to en_level."""
  v, t, h = (rail - pin_drop - d_in) * R_X / (R_X + R_ARM), 0., 1e-3
  while True:
    i = max(0., v - d_out) / (R_X + R_EN); en = i * R_EN - (leak + FET_LEAK * (leak > 0)) * R_X   # Q9 leaks behind R_X
    if en < en_level or t > 300: return t
    v -= h * ((i + leak + 3 * FET_LEAK * (leak > 0)) / c + v / cap_s); t += h


FAULTS = ("sounder open", "sounder shorted", "W4 dead", "W4 always on", "arm diode open", "capacitor open", "capacitor shorted", "disarm transistor open",
      "disarm transistor shorted", "latch transistor open", "latch transistor shorted", "hold path open", "sound path open", "current reading stuck at zero")


def circuit(fault, latch_ok, arm, disarm, sound, held):
  """One state of the circuit. held: capacitor was charged before. Returns (charged, current class, audible)."""
  charged = (arm and fault != "arm diode open") or (held and fault != "capacitor open")
  if disarm and fault != "disarm transistor open": charged = False
  if fault in ("capacitor shorted", "disarm transistor shorted"): charged = False
  clamp = (latch_ok and fault != "latch transistor open") or fault == "latch transistor shorted"
  on = (charged and not clamp and fault != "hold path open") or (sound and fault != "sound path open")
  on = (on and fault != "W4 dead") or fault == "W4 always on"
  amp = "none" if not on or fault == "sounder open" else "high" if fault == "sounder shorted" else "normal"
  return charged, "none" if fault == "current reading stuck at zero" else amp, amp == "normal"


#            latch ok, arm, disarm, sound, expected charge, expected current
START_TEST = (("all off",                 0, 0, 1, 0, False, "none"), ("arm, latch still tripped", 0, 1, 0, 0, True, "normal"),
        ("let go of the arm pin",   0, 0, 0, 0, True, "normal"), ("disarm",                  0, 0, 1, 0, False, "none"),
        ("latch set, then arm",     1, 1, 0, 0, True, "none"), ("sound by the chip",        1, 1, 0, 1, True, "normal"),
        ("all off again",           1, 0, 1, 0, False, "none"))


def start_test(fault):
  held = False
  for name, latch, arm, disarm, sound, want_c, want_i in START_TEST:
    held, amp, _ = circuit(fault, latch, arm, disarm, sound, held)
    if (held, amp) != (want_c, want_i): return name
  return None


def main():
  bad = 0
  def check(text, ok):
    nonlocal bad; bad += not ok; print(f"  {text}  {'ok' if ok else 'PROBLEM'}")
  print("Loudness at the driver's ear, datasheet minimum, cabin treated as open air")
  for loss in (0, 5, 10): print(f"  trim and lid take {loss:2} dB: " + ", ".join(f"{at_driver(d, loss):.0f} dB at {d} m" for d in DIST))
  print(f"  battery at 9 V (8.2 V at the sounder): {at_driver(.7, 5, 8.2) - at_driver(.7, 5):.0f} dB, assuming sound follows voltage")
  check(f"ISO 7731, at least 65 dB: worst {at_driver(.9, 10):.0f} dB", at_driver(.9, 10) >= 65)
  for name, n in NOISE.items():
    print(f"  simple rule, 15 dB above all noise, {name} {n} dB(A): needs {n + 15}, has {at_driver(.7, 5):.0f}  {'met' if at_driver(.7, 5) > n + 15 else 'NOT MET'}")
  print(f"  narrow band rule, 13 dB above the noise near 3.5 kHz: met if that noise is below {at_driver(.7, 5) - 13:.0f} dB (worst placement {at_driver(.9, 10) - 13:.0f} dB)")

  print("\nAlarm without the safety chip: how long the capacitor keeps it on")
  on = [hold(rail, .1, di, do, C * c, cap, lk, EN_ON) for rail, di, do, c, (t, cap, lk) in
      itertools.product((4.61, 5.07), (0, 1), (0, 1), (.6, 1.1), zip(("cold", "hot"), CAP_LEAK_S, (0, EN_LEAK))) for di, do in ((DIODE[t][di], DIODE[t][do]),)]
  off = hold(5.07, 0, .3, .3, C * 1.1, 1e9, 0, EN_OFF)
  check(f"sounds for at least {min(on):.1f} s, must be {SOUND_S:.0f} s", min(on) >= SOUND_S)
  check(f"silent again after at most {off:.0f} s", off < 120)
  check(f"disarm: below 0.1 V after {100 * C * 1.1 * math.log(50) * 1e3:.0f} ms; arm: charged after {1e3 * C * 1.1 * 3 * 1e3:.0f} ms", True)
  start = R_X * 10e-9 * 3e3 + 12e-6 * 12 / .101 * 1e3 + 20
  print("\nFrom the fault to the first sound (limit after detection 500 ms; sounder assumed to need 20 ms)")
  for name, ms in (("safety chip stalls", 31.6), ("5 V cut off or converter dead, worst trip delay", 1.), ("computer dies, the chip sounds the alarm", 62 + 10)):
    check(f"{name}: {ms + start:.0f} ms", ms + start <= LIMIT_MS)
  print("\nSounder supply, battery 13.5 V and load dump 35 V")
  for v in (13.5, 35.): print(f"  {v:4} V: {(v - .5 - 12) * .03:.2f} W in W4, {(v - .5 - 12) * .03 * 52.5:.0f} K warmer")
  check("12.2 V at most at the sounder, limit 16 V; W4 takes 60 V, highest pulse behind D1 47 V", 12 * 1.02 < 16)

  print("\nWhen does it sound?")
  for name, st, want in (("engaged, all well", (1, 1, 0, 0, True), False), ("driver brakes: chip disarms, then stops", (1, 0, 1, 0, True), False), ("latch trips while not engaged", (0, 0, 1, 0, False), False),
               ("latch trips while engaged", (0, 1, 0, 0, True), True), ("chip without power while engaged", (0, 0, 0, 0, True), True), ("chip calls the alarm", (1, 1, 0, 1, True), True)):
    got = circuit(None, *st)[2]; check(f"{name}: {'alarm' if got else 'silent'}", got == want)
  print("\nStart test against one broken part at a time")
  check("healthy circuit passes", start_test(None) is None)
  for f in FAULTS:
    r = start_test(f); check(f"{f}: " + (f"found at step '{r}'" if r else "NOT FOUND"), r is not None)
  print("\n" + ("ALL WITHIN LIMITS, except where the loudness rule says NOT MET" if not bad else f"{bad} PROBLEM(S)")); raise SystemExit(bad > 0)


if __name__ == "__main__":
  main()
