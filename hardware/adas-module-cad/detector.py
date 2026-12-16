"""Detector circuit: what voltage across a relay contact trips it, from datasheet limits and resistor tolerance.

    python detector.py

Each wire:  wire --R1-- N --R4-- P --R3-- 5 V,  N --R2-- ground.  P sits about 24 mV above N.
Contact counts as open when N of one side is above P of the other side: two comparators per contact, outputs joined.
Comparator: TLV9024-Q1 (TI SNOSDA9E), limits over -40 to 125 C. A calculation, not a measurement.
"""
import numpy as np

R1, R2, R3, R4 = 100e3, 14.7e3, 237e3, 1.24e3
BIAS_V, BIAS_TOL = 5.0, .05
OFFSET_V = 2e-3           # input offset, limit over temperature
CMRR = 1e-3               # 60 dB, limit: offset change per volt at the pins
R_TOL = .0035             # ASSUMED: 0.1 % at purchase + 25 ppm/K over 60 K + 0.1 % ageing
PIN_MIN, PIN_MAX, PIN_ABS = -.2, 5.2, 6.0      # working range with a 5 V supply, absolute maximum
MID_V = 2.5               # offset error is counted from here


def pins(v, r, bias):
  """Voltages at N and P for a wire at v."""
  n = (v / r[0] + bias / (r[2] + r[3])) / (1 / r[0] + 1 / r[1] + 1 / (r[2] + r[3]))
  return n, n + (bias - n) * r[3] / (r[2] + r[3])


def draw(rng, tol=R_TOL, shape=()):
  """One real board, one contact: resistors of both sides, offsets of both comparators, bias voltage."""
  u = lambda *s: rng.uniform(-1, 1, s + shape)
  nominal = np.array([R1, R2, R3, R4]).reshape((4, 1) + (1,) * len(shape))
  return dict(r=nominal * (1 + tol * u(4, 2)), off=OFFSET_V * u(2), cm=CMRR * u(2), bias=BIAS_V * (1 + BIAS_TOL * u()))


def is_open(va, vb, d):
  """The detector output for wire voltages va and vb on the two sides of the contact."""
  na, pa = pins(va, d["r"][:, 0], d["bias"])
  nb, pb = pins(vb, d["r"][:, 1], d["bias"])
  off = [d["off"][i] + d["cm"][i] * ((na + nb) / 2 - pins(MID_V, (R1, R2, R3, R4), BIAS_V)[0]) for i in (0, 1)]
  return (na - pb + off[0] > 0) | (nb - pa + off[1] > 0)


def thresholds(v, tol, n=200000):
  rng = np.random.default_rng(1); out = []
  d = draw(rng, tol, (n,))
  for s in (1, -1):
    lo, hi = np.zeros(n), np.full(n, 2.)
    for _ in range(20):
      m = (lo + hi) / 2; t = is_open(v + s * m / 2, v - s * m / 2, d)
      hi = np.where(t, m, hi); lo = np.where(t, lo, m)
    out.append((lo + hi) / 2)
  return np.concatenate(out)


if __name__ == "__main__":
  nom = (R1, R2, R3, R4)
  for label, tol in (("0.1 % resistors", R_TOL), ("1 % resistors", .015)):
    print(f"{label}, {tol:.2%} in all. Voltage across the contact that trips, 400,000 draws:")
    for v in (-2, 0, 1.5, 2.5, 3.5, 5, 7):
      t = thresholds(v, tol)
      print(f"  wire at {v:4} V: middle {np.median(t):.3f}, range {t.min():.3f} to {t.max():.3f} V")
  g = pins(1, nom, 0)[0]
  print(f"\nDivider ratio {g:.3f}, source {g * R1 / 1e3:.1f} kohm, with 5 pF input + 7 pF board {g * R1 * 12e-12 * 1e9:.0f} ns")
  lim = [(x - pins(0, nom, BIAS_V)[0]) / g for x in (PIN_MIN, PIN_MAX, PIN_ABS)]
  print(f"Works for wires from {lim[0]:.1f} to {lim[1]:.1f} V, absolute maximum reached at {lim[2]:.1f} V")
  print(f"Wire at -27 V: at most {27 / R1 * 1e3:.2f} mA into the pin, limit 10 mA")
  print(f"Load on a wire: about {(R1 + 1 / (1 / R2 + 1 / R3)) / 1e3:.0f} kohm to {pins(0, nom, BIAS_V)[0] / (1 - g):.2f} V")
