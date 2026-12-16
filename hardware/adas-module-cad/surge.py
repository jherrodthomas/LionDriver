"""CAN wire protection: surge pulses into TI ESD2CAN24-Q1, and what one shorted diode does to the stock path.

    python surge.py

Diode data: TI SLVSFW5D. It gives typical clamping values only, so 10 % is added (ASSUMED). A calculation, not a test.
"""
import numpy as np
import detector as d

MARGIN = 1.10
BREAK = 35.5                         # highest voltage before the diode conducts, 25 C limit
FAST, SLOW = (29.4, .35), (30., 1.23)      # start voltage and resistance, from 35 V at 16 A (100 ns) and 37 V at 5.7 A (8/20 us)
PIN_LIMIT = 6.0                      # comparator, absolute maximum
BUS_LIMIT = 58.0                     # CAN transceiver, weakest version of TCAN1042-Q1 (the car module's chip is not chosen)
NOM = (d.R1, d.R2, d.R3, d.R4)


def detector_peak(t, wire):
  """Highest comparator pin voltage: divider followed by its own RC filter."""
  n1, n0 = d.pins(1, NOM, 0)[0], d.pins(0, NOM, d.BIAS_V)[0]
  tau, x, top = n1 * d.R1 * 12e-12, n0, n0
  for h, v in zip(np.diff(t), wire[1:]):
    x += (n0 + n1 * v - x) * (1 - np.exp(-h / tau)); top = max(top, x)
  return top


def esd_current(t, kv):
  """Contact discharge, IEC 61000-4-2 curve: 3.75 A/kV peak, 2 A/kV at 30 ns, 1 A/kV at 60 ns."""
  def part(i, a, b, n=1.8):
    x = (np.maximum(t, 1e-15) / a) ** n
    return i / np.exp(-(a / b) * (n * b / a) ** (1 / n)) * x / (1 + x) * np.exp(-t / b)
  return (part(16.6, 1.1e-9, 2e-9) + part(9.3, 12e-9, 37e-9)) * kv / 4


def esd(kv, nh):
  t = np.arange(0, 400e-9, .05e-9); i = esd_current(t, kv)
  wire = MARGIN * np.where(i > .01, FAST[0] + FAST[1] * i, 0) + nh * 1e-9 * np.gradient(i, t)
  return t, i, wire


def slow_pulse(volt, with_diode=True):
  """ISO 7637-3 style slow pulse: 1 us rise, 50 us long, 2 ohm, through 100 nF onto one wire, with no help from the bus (10 kohm)."""
  h, c, q = 2e-9, 100e-9, 0.; t = np.arange(0, 20e-6, h); wire, amp = [], []
  for s in volt * np.minimum(t / 1e-6, 1) * np.exp(-t / 22e-6):
    free = s - q / c
    v, i = free * 10e3 / 10002, 0.
    if with_diode and v > SLOW[0] * MARGIN:
      v0, r = SLOW[0] * MARGIN, SLOW[1] * MARGIN
      v = (free / 2 + v0 / r) / (1 / 2 + 1 / 10e3 + 1 / r); i = (v - v0) / r
    q += (free - v) / 2 * h; wire.append(v); amp.append(i)
  return t, np.array(amp), np.array(wire)


def shorted(wire):
  """Stock path closed, one diode shorted (0.5 ohm) on this wire. Can everyone still hear everyone?"""
  ok = []
  for r in (15, 25, 35):
    for gnd in (-.5, 0, .5):
      for talker in (0, 1):
        G, I = np.zeros((2, 2)), np.zeros(2)
        G += np.array([[1, -1], [-1, 1]]) / 60
        G += np.eye(2) * 2 / 15e3; I += 2.5 * 2 / 15e3
        I0 = I.copy(); G0 = G.copy()
        if wire is not None: G0[wire, wire] += 2
        idle = np.linalg.solve(G0, I0)
        off = gnd * talker
        G1 = G0 + np.eye(2) / r; I1 = I0 + np.array([4.3 + off, .7 + off]) / r
        if off < -.7: continue
        on = np.linalg.solve(G1, I1)
        ok.append(on[0] - on[1] > .9 and idle[0] - idle[1] < .5)
  return all(ok), any(ok)


if __name__ == "__main__":
  t = np.arange(0, 100e-9, .05e-9); i = esd_current(t, 8)
  assert abs(i.max() - 30) < 1 and abs(np.interp(31e-9, t, i) - 16) < 1, "ESD curve is off"
  print(f"ESD curve check at 8 kV: peak {i.max():.1f} A, 30 ns {np.interp(31e-9, t, i):.1f} A, 60 ns {np.interp(61e-9, t, i):.1f} A (standard: 30, 16, 8)")
  print(f"\n{'Pulse':44}{'diode':>8}{'CAN wire':>11}{'detector pin':>14}")
  for kv, nh in ((8, 1.5), (15, 1.5), (25, 1.5), (15, 10)):
    t, i, w = esd(kv, nh)
    print(f"ESD contact {kv:2} kV, {nh:4} nH to ground{'':12}{i.max():6.0f} A{w[t > 5e-9].max():9.0f} V{detector_peak(t, w):12.1f} V   first spike {w.max():.0f} V")
  for v in (30, 85):
    t, i, w = slow_pulse(v); tn, _, wn = slow_pulse(v, False)
    over = (i > i.max() / 2).sum() * 2e-9 * 1e6
    e = (i * w).sum() * 2e-9 * 1e6
    print(f"Slow pulse {v} V through 100 nF{'':15}{i.max():6.1f} A{w.max():9.0f} V{detector_peak(t, w):12.1f} V   {over:.1f} us wide, {e:.0f} uJ; without diode wire {wn.max():.0f} V, pin {detector_peak(tn, wn):.1f} V")
  e820 = 37 * 5.7 * 20e-6 * 1.2 * 1e6
  print(f"  one rated 8/20 us pulse (5.7 A) is about {e820:.0f} uJ")
  pin = d.pins(BREAK, NOM, d.BIAS_V)[0]
  print(f"Just below breakdown, {BREAK} V, no limit in time{'':2}{pin:34.1f} V")
  print(f"Limits: wire {BUS_LIMIT:.0f} V (transceiver), detector pin {PIN_LIMIT:.0f} V")
  print("\nOne diode fails shorted, relay in the stock path:")
  for n, w in (("no fault", None), ("CAN high to ground", 0), ("CAN low to ground", 1)):
    a, s = shorted(w); print(f"  {n:20} messages {'get through' if a else 'sometimes get through' if s else 'do not get through'}")
  print(f"\nAdded load: 2 x 5 pF per wire when joined, {60 * 10e-12 * 1e9:.1f} ns against a 2000 ns bit. Leakage 2 x 50 nA: {2 * 50e-9 * 7500 * 1e3:.2f} mV on an idle bus.")
