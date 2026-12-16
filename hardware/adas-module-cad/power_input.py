"""12 V input protection: ISO style pulses, dips and shorts into the planned input circuit.

    python power_input.py

ignition wire -- F1 -- node N -- surge diode to ground
                        |- D1 - C1 - 5 V converter (safety chip, CAN, relay, detectors)
                        |- D2 - C2 - switch (off above about 20 V and below about 7 V) - F2 - windshield module
Diode limits from datasheets, see POWER-INPUT.md. Pulse shapes as commonly quoted for ISO 7637-2 and ISO 16750-2; the
standards themselves were not read. A calculation, not a test.
"""
import numpy as np

C1, ESR1, C2, ESR2 = 47e-6 * .7, .04, 1.3e-6, .003          # lower end. C2 = TDK 10 uF 75 V: tolerance, temperature, ageing, and only 21 % left at 47 V
P_SAFE, P_WIND = 1.9, 7.5                                   # W at the input, 1.5 W (safety_chip.py) and 6.6 W (estimate) plus converter loss
R_IN = .05                                                  # fuse and track
DIODE_V, DIODE_R = .45, .25                                 # MBRS1100T3: about 0.7 V at 1 A
DIODE_V_MAX = .60                                           # used for the dip, cold
VBR, RD_LONG, RD_SHORT, TEMPCO = (37.1, 41.0), 1.16, .504, 10e-4    # SM6T39CAY, 25 C limits; 1 ms and 20 us pulses
OV, UV = (18.64, 20.0, 21.33), (6.16, 6.84, 7.41)           # switch trips: 150k/10k, 51k/10.2k and the LM74502-Q1 limits
LIMITS = dict(N_to_D1=100, VS=65, VIN=70, FET=60)


def run(source, ri, t_end, h, tvs_c=25, vbr=None, rd=RD_LONG, v0=13.5, worn=False):
  """source(t): open circuit voltage. Returns peaks. Capacitor steps are implicit, so any step size is stable."""
  c1, e1, c2, e2 = (C1 * .1, 5., C2 * .1, 1.) if worn else (C1, ESR1, C2, ESR2)
  vb = (VBR[1] if vbr is None else vbr) * (1 + TEMPCO * (tvs_c - 25))
  v1, v2, vo, on = v0 - .5, v0 - .5, v0 - .6, True
  out = dict(n_hi=-1e9, n_lo=1e9, vs=0, vin=0, fet=0, i_tvs=0, e_tvs=0, i2t=0, i_d1=0, d_rev=0, v1_min=1e9)
  for t in np.arange(0, t_end, h):
    s, r = source(t), ri + R_IN
    # node N: solve with each diode conducting or not
    def balance(n):
      i = (s - n) / r
      i1 = max(0, (n - DIODE_V - v1) / (DIODE_R + e1 + h / c1)); i2 = max(0, (n - DIODE_V - v2) / (DIODE_R + e2 + h / c2))
      z = (n - vb) / rd if n > vb else (n + vb) / rd if n < -vb else 0
      return i - i1 - i2 - z, i, i1, i2, z
    lo, hi = -400., 400.
    for _ in range(45):
      m = (lo + hi) / 2
      if balance(m)[0] > 0: lo = m
      else: hi = m
    n = (lo + hi) / 2; _, i, i1, i2, z = balance(n)
    on = (v2 < OV[2]) and (v2 > UV[0]) if on else (v2 < 17.0 and v2 > 7.9)
    iw = (v2 - vo) / (.1 + h / c2 + h / 47e-6) if on and v2 > vo else 0
    v1 = max(v1 + (i1 - P_SAFE / max(v1, 3)) / c1 * h, 0)
    v2 = max(v2 + (i2 - iw) / c2 * h, 0)
    vo = max(vo + (iw - (P_WIND / max(vo, 5) if vo > 5 else 0)) / 47e-6 * h, 0)
    vin = v1 + i1 * e1
    for k, v in (("n_hi", n), ("vs", v2 + i2 * e2), ("vin", vin), ("fet", v2 - vo), ("i_tvs", abs(z)), ("i_d1", i1), ("d_rev", max(v1, v2) - n)):
      out[k] = max(out[k], v)
    out["n_lo"] = min(out["n_lo"], n); out["v1_min"] = min(out["v1_min"], v1)
    out["e_tvs"] += abs(z * n) * h; out["i2t"] += i * i * h
  return out


def pulse(us, tr, td, base=13.5, t0=0):
  return lambda t: base + us * min(t / tr, 1) * np.exp(-2.3 * t / td)


def hold_up(p=P_SAFE, c=C1, v=12.9, v_end=5.5):
  return .5 * c * (v * v - v_end * v_end) / p


def main():
  bad = 0
  print(f"{'Pulse':48}{'input node':>14}{'5 V conv.':>11}{'switch':>8}{'FET':>6}{'diode A':>9}{'diode J':>9}{'F1 A2s':>8}")
  cases = [
    ("1: -150 V, 10 ohm, 2 ms, hot diode", lambda t: pulse(-163.5, 1e-6, 2e-3)(t) if t > 0 else 13.5, 10, 3e-3, 2e-7, 85, None, RD_LONG),
    ("2a: +112 V, 2 ohm, 50 us, hot diode", pulse(112, 1e-6, 50e-6), 2, 200e-6, 2e-8, 85, None, RD_SHORT),
    ("3a: -220 V, 50 ohm, 150 ns", pulse(-220, 5e-9, 150e-9), 50, 1e-6, 1e-10, 25, None, RD_SHORT),
    ("3b: +150 V, 50 ohm, 150 ns", pulse(150, 5e-9, 150e-9), 50, 1e-6, 1e-10, 25, None, RD_SHORT),
    ("Load dump 35 V, 0.5 ohm, 400 ms, diode at 25 C", lambda t: 13.5 + 21.5 * min(t / 5e-3, 1), .5, .4, 5e-6, 25, VBR[0], RD_LONG),
    ("Load dump 35 V, 0.5 ohm, 400 ms, diode at -40 C", lambda t: 13.5 + 21.5 * min(t / 5e-3, 1), .5, .4, 5e-6, -40, VBR[0], RD_LONG),
    ("Jump start 24 V", lambda t: 24., .05, .2, 5e-6, -40, VBR[0], RD_LONG),
    ("Reversed battery -14 V", lambda t: -14., .05, .02, 5e-6, -40, VBR[0], RD_LONG),
  ]
  cases.insert(2, ("2a again, worn-out capacitors", pulse(112, 1e-6, 50e-6), 2, 200e-6, 2e-8, 85, None, RD_SHORT))
  for name, src, ri, te, h, tc, vb, rd in cases:
    o = run(src, ri, te, h, tc, vb, rd, worn="worn" in name)
    ok = o["vin"] < LIMITS["VIN"] and o["vs"] < LIMITS["VS"] and o["fet"] < LIMITS["FET"] and o["d_rev"] < LIMITS["N_to_D1"]
    bad += not ok
    rng = f"{o['n_lo']:.0f}..{o['n_hi']:.0f} V"
    print(f"{name:48}{rng:>14}{o['vin']:9.0f} V{o['vs']:6.0f} V{o['fet']:4.0f} V{o['i_tvs']:9.1f}{o['e_tvs']:9.3f}{o['i2t']:8.3f}  "
        f"{'ok' if ok else 'OVER LIMIT'}   Schottky blocks {o['d_rev']:.0f} V, carries {o['i_d1']:.0f} A")
  print("Limits: 5 V converter 70 V, switch 65 V, FET 60 V, Schottky 100 V, fuse melts at about 1.64 A2s")
  print("\nDips, voltage at the battery wire when the 5 V rail falls below 4.69 V, the watchdog's highest trip point (relay must be off):")
  drop = DIODE_V_MAX + P_SAFE / 5.3 * (DIODE_R + R_IN) + .3 * (.92 + .11 + .12)         # converter switch, coil and filter, upper limit
  print(f"  about {4.69 + drop:.1f} V")
  for lv, v in (("I", 8.), ("II", 4.5), ("IV", 6.)):
    r5 = min(5, v - drop); w = v - DIODE_V_MAX
    print(f"  crank level {lv:3} {v} V: 5 V rail {r5:.1f} V, {'runs' if r5 > 4.69 else 'chip stays on, relay off' if v - DIODE_V_MAX - .1 > 3.1 else 'stops'};"
        f" windshield module {'on' if w > UV[2] else 'may switch off' if w > UV[0] else 'off'}")
  print(f"  full dropout to 0 V: 5 V held for {hold_up() * 1e3:.1f} ms")
  r_short, melt = .12, .2                                 # ohm; A2s, F2 = Bel 0685P2000-01. F1: 1.64 A2s
  i = 13 / r_short
  print(f"\nShort in the windshield cable: about {i:.0f} A, F2 ({melt} A2s) melts in {melt / i ** 2 * 1e3:.2f} ms, safety part holds {hold_up() * 1e3:.1f} ms")
  for r in (.12, .3, .6): print(f"  loop {r} ohm: {13 / r:.0f} A, {melt / (13 / r) ** 2 * 1e3:.2f} ms")
  raise SystemExit(bad)


if __name__ == "__main__":
  main()
