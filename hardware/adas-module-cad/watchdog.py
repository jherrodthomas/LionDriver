"""Independent watchdog and 5 V cut-off: trip limits, converter short, watchdog timing.

    python watchdog.py

C1 (12 V) -- shorted U1 -- 6.8 uH -- upstream 5 V (CUP, Z2) -- Q2 -- LF -- protected 5 V (CDN) -- loads
U3 opens Q2 fast, U4 latches it open, W1 releases the relay. Limits from datasheets, see WATCHDOG.md.
A calculation, not a test.
"""
import numpy as np
from chip_pins import LEAK

H = 5e-9                                                    # s
LOAD, PEAK = .3, .54                                        # A, average and peak, see safety_chip.py
LIMIT = 6.0                                                 # V, lowest absolute limit on the 5 V rail (detectors)
L1, L1_SAT, SAT = 6.8e-6 * .8, 1.5, .25                     # XGL4020-682, lowest; above L1_SAT only 25 % is left (worse than its curve)
CUP, ESR_UP = 20e-6, .003                                   # upstream, 2 x TDK 10 uF 75 V
CH, ESR_H = 47e-6 * .8 * .8, .04                            # upstream too: EEH-ZC1J470V, tolerance and ageing. Keeps its value at high voltage
LF, RF, CDN, ESR_DN = 1.0e-6 * .8, .12, 88e-6, .005         # XGL4020-102, lowest, with Q2 and the 0.1 ohm resistor; 4 x KEMET 22 uF 16 V
AGED_UP, AGED_DN = .8 * .9 * .9, .9 * .9 * .9               # tolerance, temperature, ageing; the voltage effect comes from the curves
BIAS_UP = ((0, 1), (4, 1), (6.3, .95), (10, .85), (16, .67), (25, .45), (35, .31), (50, .20), (75, .12))   # read off TDK's curve
BIAS_DN = ((0, 1), (2, .97), (4, .87), (5, .80), (6, .66), (8, .50), (10, .40), (16, .25))                 # read off KEMET's curve
T_OFF, T_U4 = 1e-6, 102e-6                                  # overvoltage to gate off, upper limits: U3 itself; U4 plus U3's enable
Z2_V, Z2_R = 41.0 * 1.06, .504                              # SM6T39CAY, highest, 85 C
RES = .0035                                                 # 0.1 % at purchase + 25 ppm/K over 60 K + 0.1 % ageing, both resistors in opposite directions
U3_TOP, U3_BOT = 36e3, 10.5e3                               # 1.165 / 1.25 / 1.333 V at the pin
U4_TOP, U4_BOT = 57.6e3, 10e3                               # 0.8 V +-0.9 %


def left(curve, v):
  """Share of the capacitance left at voltage v."""
  v = min(max(v, 0), curve[-1][0])
  for (a, x), (b, y) in zip(curve, curve[1:]):
    if v <= b: return x + (y - x) * (v - a) / (b - a)


def trips():
  k = lambda t, b, s: 1 + t / b * (1 + s * 2 * RES)
  u3 = [v * k(U3_TOP, U3_BOT, s) for v, s in ((1.165, -1), (1.25, 0), (1.333, 1))]
  u4 = [.8 * (1 + s * .009) * k(U4_TOP, U4_BOT, s) for s in (-1, 0, 1)]
  u3[2] += 110e-9 * U3_TOP; u4[2] += 200e-9 * U4_TOP
  for u, top in ((u3, U3_TOP), (u4, U4_TOP)): u[0] += LEAK[0] * top; u[2] += LEAK[1] * top      # the safety chip's reading lines leak into the dividers
  h = lambda p: [5 * (1 + p) * (1 + s * .008) for s in (-1, 0, 1)]
  return dict(U3=u3, U4=u4, W1_OV=h(.07), W1_UV=h(-.07))


def short(vs, r, trip, lf=LF, cup=CUP, cut=True, v0=5.07, sat=True, t_end=150e-6, h=H, t_off=T_OFF, ch=CH, rh=ESR_H, rf=RF):
  """Converter switch fails short at t = 0. Peaks on both sides of Q2, cut time, lowest upstream voltage after the cut."""
  il, i2, u1, u2, t_hit, on, up_pk, dn_pk, t_cut = LOAD + .3, LOAD, v0, v0, None, True, 0., 0., None
  lo, uh = 99., v0
  for n in range(int(t_end / h)):
    t = n * h
    if n % 10 == 0: c1, c2 = cup * AGED_UP * left(BIAS_UP, u1), CDN * AGED_DN * left(BIAS_DN, u2)
    i2s = i2 if on else 0.
    g = 1 / ESR_UP + 1 / rh; q = u1 / ESR_UP + uh / rh + il - i2s
    up = q / g
    if up > Z2_V: up = (q + Z2_V / Z2_R) / (g + 1 / Z2_R)
    iz = max(0, (up - Z2_V) / Z2_R)
    if cut and on:
      if up > trip and t_hit is None: t_hit = t
      if t_hit is not None and t >= t_hit + t_off: on, t_cut = False, t
    dn = u2 + (i2 - LOAD) * ESR_DN
    l = L1 if not sat or abs(il) < L1_SAT else L1 * SAT
    il += (vs - il * r - up) / l * h
    src = up if on else -.5                             # after the cut LF's current comes through D3 from ground
    i2 += (src - i2 * rf - dn) / (lf * max(.3, 1 - .038 * abs(i2))) * h         # coil curve: 20 % less at 6.3 A, 43 % at 12 A
    if not on: i2 = max(i2, 0)
    ih = (up - uh) / rh; uh += ih / ch * h
    u1 += (il - i2s - iz - ih) / c1 * h
    u2 += (i2 - LOAD) / c2 * h
    up_pk, dn_pk = max(up_pk, up), max(dn_pk, dn)
    if not on: lo = min(lo, up)
  return up_pk, dn_pk, t_cut, lo


def main():
  bad = 0
  tr = trips()
  print("Trip limits on the 5 V rail, V (low / nominal / high)")
  for k, v in tr.items(): print(f"  {k:6} {v[0]:.2f} / {v[1]:.2f} / {v[2]:.2f}")
  ok = tr["U3"][0] > 5.07 and tr["U4"][0] > 5.07 and tr["W1_OV"][0] > 5.07 and tr["W1_UV"][0] >= 4.6 and tr["U3"][2] < LIMIT
  bad += not ok; print("  converter makes 4.93 to 5.07 V; no trip inside that:", "ok" if ok else "PROBLEM")
  again = 1.222 * (1 + U3_TOP / U3_BOT * (1 + 2 * RES))           # below this upstream, U3 may switch on again
  print(f"\nU1 shorted, U3 at its highest trip point ({tr['U3'][2]:.2f} V). Limit for the protected side {LIMIT} V")
  for vs, r, te, h in [(v, r, 150e-6, H) for v in (13.5, 24, 35, 47) for r in (.15, .6)] + [(9, 5.5, 8e-4, 2e-8), (13.5, 1.25, 4e-4, 2e-8), (13.5, 2, 4e-4, 2e-8), (13.5, 3, 4e-4, 2e-8), (13.5, 5, 4e-4, 2e-8), (24, 5, 4e-4, 2e-8), (47, 4.5, 4e-4, 2e-8), (13.5, 20, 4e-3, 4e-8)]:
    up, dn, tc, lo = short(vs, r, tr["U3"][2], t_end=te, h=h)
    ok = tc is not None and dn < LIMIT and up < 60 and lo > again; bad += not ok
    print(f"  {vs:5} V, {r:4} ohm: upstream {up:5.1f} V, protected {dn:.2f} V, cut after {tc*1e6:6.1f} us  {'ok' if ok else 'OVER LIMIT'}")
  print(f"  upstream stays above {again:.2f} V after the cut, so U3 does not switch on again before U4 latches")
  f = short(35, .15, tr["U3"][2], h=H / 4)[1]
  print(f"  35 V case with a 4 times finer step: {f:.2f} V")
  print("  protected peak when a part is missing or different, 13.5 V at 2 ohm and 35 V at 0.15 ohm:")
  for name, trip, kw in (("no cut-off", 99, dict(cut=False)), ("no coil LF (20 nH)", tr["U3"][2], dict(lf=20e-9, h=1e-9)),
               ("coil 2.2 uH without the resistor", tr["U3"][2], dict(lf=1.76e-6, rf=.03)), ("no hybrid capacitor upstream", tr["U3"][2], dict(rh=1e6)),
               ("U3's own trip dead, U4 only", tr["U4"][2], dict(t_off=T_U4, t_end=300e-6))):
    print(f"    {name:30}{short(13.5, 2, trip, **kw)[1]:6.2f} V {short(35, .15, trip, **kw)[1]:6.2f} V")
  z = (LF * 1.5 / (CDN * AGED_DN * left(BIAS_DN, 5.07))) ** .5; lo, hi = 4.93 - PEAK * (RF + z), 5.07 + PEAK * z
  ok = lo > tr["W1_UV"][2] and hi < tr["W1_OV"][0]; bad += not ok
  # 1.5 above: highest instead of lowest coil
  print(f"\nFull load switching on or off, coil LF ringing with CDN: {lo:.2f} to {hi:.2f} V. W1 does not trip: {'ok' if ok else 'PROBLEM'}")
  print("\nWatchdog W1, signal every 10 ms from the 100 Hz safety task")
  early, late, pull = 2.22, (23.375, 31.625), 5.0         # ms; pull: relay release time allowance
  print(f"  too early below {early} ms, too late above {late[0]} to {late[1]} ms")
  ok = early < 10 < 20 < late[0] and late[1] + pull < 100; bad += not ok
  print(f"  one missed signal (20 ms) passes, two missed (30 ms) may trip. Stalled chip to released relay: at most {late[1] + pull:.0f} ms (limit 100)  {'ok' if ok else 'PROBLEM'}")
  print("\n", "ALL WITHIN LIMITS" if not bad else f"{bad} PROBLEM(S)", sep="")
  return bad


if __name__ == "__main__":
  raise SystemExit(main() > 0)
