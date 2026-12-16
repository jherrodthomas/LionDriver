"""Relay position check: the decision logic, and a fault simulation of it.

    python relay_check.py [--runs N]

Electrical model: four wires (car H/L, camera H/L), simplified CAN drivers, terminations, and the two changeover poles
of the relay wired like comma's box. It is a model, not a measurement. Nothing here has run on hardware.
"""
import argparse
import numpy as np
import detector

# --- settings -------------------------------------------------------------------------------------------------------
SLOT_MS = 10          # the chip adds up both timers over this time, then judges once
SETTLE_MS = 20        # no judging after the relay command changes (HWSR-711a allows 20 ms)
BAD_SLOTS = 3         # this many wrong slots in a row are a fault
JOINED, APART = .10, .30   # time with a voltage across the contact / talking time: below = closed, above = open
MIN_TALK_MS = .10     # less talking than this in a slot proves nothing
UNPROVEN_MS = 100     # no proof for this long: do not intercept
FILTER_US = .5         # shorter pulses are ignored
PASS_STOPS = 3        # pass-through stopped this often: leave it off until the next power cycle


class RelayCheck:
  """Call slot() every 10 ms. Returns None, "unproven", or a latched fault.

    self.passing: after "not joined", forward messages between camera and car (TSR-704 block list, nothing of our own).
    Only while BOTH wires are proven apart: forwarding on a joined bus would repeat every message endlessly.
    twins: messages received with the same ID and data on both sides. That happens only on a joined bus, so it is a
    second proof that does not use the detectors. Real code must stop forwarding at the first one, not at the slot end.
    """
  def __init__(self):
    self.cmd, self.settle, self.bad, self.silent, self.fault = False, 0, 0, 0, None
    self.passing, self.apart, self.stops = False, 0, 0

  def slot(self, intercept, talk_ms, across_h_ms, across_l_ms, twins=0):
    if twins:                                  # even in a slot too quiet to judge
      self.stop_passing()
    if self.fault:
      if self.fault == "not joined":
        self.pass_through(talk_ms, across_h_ms, across_l_ms, twins)
      return self.fault                      # latched until power cycle (TSR-506)
    if intercept != self.cmd:
      self.cmd, self.settle, self.bad, self.silent, self.apart = intercept, SETTLE_MS, 0, 0, 0
    if self.settle > 0:
      self.settle -= SLOT_MS
      return None
    if talk_ms < MIN_TALK_MS:
      self.silent += SLOT_MS
      return "unproven" if self.silent >= UNPROVEN_MS else None
    self.silent = 0
    share = (across_h_ms / talk_ms, across_l_ms / talk_ms)
    ok = (all(s > APART for s in share) and not twins) if intercept else all(s < JOINED for s in share)
    self.bad = 0 if ok else self.bad + 1
    if self.bad >= BAD_SLOTS:
      self.fault = "not separated" if intercept else "not joined"
    if not intercept:
      self.pass_through(talk_ms, across_h_ms, across_l_ms, twins)
    return self.fault

  def stop_passing(self):
    self.apart = 0
    if self.passing:
      self.passing, self.stops = False, self.stops + 1

  def pass_through(self, talk_ms, across_h_ms, across_l_ms, twins):
    if talk_ms < MIN_TALK_MS:
      return                                 # nothing to forward, nothing to judge
    if min(across_h_ms, across_l_ms) / talk_ms > APART and not twins:
      self.apart += 1
    else:                                      # one slot is enough to stop
      self.stop_passing()
    if self.fault and self.apart >= BAD_SLOTS and self.stops < PASS_STOPS:
      self.passing = True


# --- electrical model -----------------------------------------------------------------------------------------------
CARH, CARL, CAMH, CAML, NO1, NO2 = range(6)
OPEN = 1e8


def solve(poles, rc, drive_car, drive_cam, c):
  """Wire voltages. poles: 'NC', 'NO' or '-' for (camera H, car L). rc: contact resistance of each pole."""
  G, I = np.zeros((6, 6)), np.zeros(6)

  def res(a, b, r):
    G[a, a] += 1 / r; G[b, b] += 1 / r; G[a, b] -= 1 / r; G[b, a] -= 1 / r

  def src(a, v, r):
    G[a, a] += 1 / r; I[a] += v / r
  for h, l, on, gnd in ((CARH, CARL, drive_car, 0), (CAMH, CAML, drive_cam, c["gnd"])):
    src(h, 2.5 + gnd, 15e3); src(l, 2.5 + gnd, 15e3)          # receivers hold idle wires near 2.5 V
    if on:
      src(h, 4.3 + gnd, c["rdrv"]); src(l, .7 + gnd, c["rdrv"])
  res(CARH, CARL, 120 if c["cam_term"] else 60)
  if c["cam_term"]:
    res(CAMH, CAML, 120)
  res(NO1, CAML, c["box_term"])                                 # R7 and R8. The car side gets none: R6 needs a harness loop
  res(CAMH, CARH, rc[0] if poles[0] == "NC" else OPEN); res(CAMH, NO1, rc[0] if poles[0] == "NO" else OPEN)
  res(CARL, CAML, rc[1] if poles[1] == "NC" else OPEN); res(CARL, NO2, rc[1] if poles[1] == "NO" else OPEN)
  return np.linalg.solve(G, I)


SPB = 8                                  # samples per 2 us bit
N = int(SLOT_MS * 1000 / 2 * SPB)


def traffic(rng, n_bits, load):
  """Dominant bits of one sender: random frames of about 110 bits."""
  out, i = np.zeros(n_bits, bool), 0
  while i < n_bits:
    i += int(rng.exponential(110 * (1 - load) / load)) + 11
    f = int(rng.integers(60, 130))
    out[i:i + f] = rng.random(len(out[i:i + f])) < .5
    i += f
  return out


def slot_times(rng, poles, rc, c, shared, copies=False):
  """Timer readings in ms: somebody talking, voltage across pole H, voltage across pole L."""
  nb = N // SPB
  car, cam = traffic(rng, nb, c["load_car"]), traffic(rng, nb, c["load_cam"])
  if copies:                           # forwarding: each side also carries the other's frames, a frame later
    car, cam = car | np.roll(cam, 130), cam | np.roll(car, 130)
  if shared:
    cam &= ~car                      # one bus: senders take turns
  car = np.repeat(car, SPB); cam = np.roll(np.repeat(cam, SPB), int(rng.integers(0, 1 if shared else SPB)))
  table = [solve(poles, rc, a, b, c) for a in (0, 1) for b in (0, 1)]
  k = car * 2 + cam
  pick = lambda f: np.array([f(v) for v in table])[k]
  talk = pick(lambda v: v[CARH] - v[CARL] > .7 or v[CAMH] - v[CAML] > .7)
  noise = rng.random(N) < c["noise"]
  h = pick(lambda v: detector.is_open(v[CARH], v[CAMH], c["det"][0])) ^ noise
  l = pick(lambda v: detector.is_open(v[CARL], v[CAML], c["det"][1])) ^ noise
  for x in (h, l):                     # glitch filter, in hardware or in the timer input
    x &= np.roll(x, 1) & np.roll(x, 2)
  ms = SLOT_MS / N
  return talk.sum() * ms, h.sum() * ms, l.sum() * ms


def conditions(rng):
  return dict(gnd=rng.uniform(-.5, .5), rdrv=rng.uniform(15, 35), cam_term=bool(rng.integers(0, 2)),
        load_car=rng.uniform(.1, .7), load_cam=rng.uniform(.05, .5), noise=.01, box_term=int(rng.choice((60, 120))),    # 60: with the loop J1 13-15, as in the Toyota harness
        det=(detector.draw(rng), detector.draw(rng)))


GOOD_REL, GOOD_INT = ("NC", "NC"), ("NO", "NO")


def run(rng, intercept, poles, rc=(.1, .1), tap=None, slots=60, c=None):
  """Healthy and settled, then the fault appears at a random moment. Returns (time to fault in ms or None, result)."""
  c = c or conditions(rng)
  chk = RelayCheck()
  good = GOOD_INT if intercept else GOOD_REL
  for _ in range(6):
    if chk.slot(intercept, *slot_times(rng, good, (.1, .1), c, good == GOOD_REL)):
      return -1, chk.fault         # tripped while healthy
  phase = rng.random()
  for n in range(slots):
    t = np.array(slot_times(rng, poles, rc, c, poles == GOOD_REL))
    if n == 0:                       # the fault starts part way through this slot
      t = phase * np.array(slot_times(rng, good, (.1, .1), c, good == GOOD_REL)) + (1 - phase) * t
    if tap == "dead": t[1] = 0       # detector faults, H wire
    if tap == "on": t[1] = t[0]
    r = chk.slot(intercept, *t)
    if r:
      return (n + 1 - phase) * SLOT_MS, r
  return None, None


def main():
  ap = argparse.ArgumentParser(); ap.add_argument("--runs", type=int, default=200)
  runs = ap.parse_args().runs
  rng = np.random.default_rng(1)
  R, A = False, True
  cases = [  # name, commanded intercept?, poles, contact ohms, detector fault, expected to trip?
    ("Healthy, stock path", R, GOOD_REL, (.1, .1), None, False),
    ("Healthy, intercepting", A, GOOD_INT, (.1, .1), None, False),
    ("Both wires stay intercepted", R, GOOD_INT, (.1, .1), None, True),
    ("CAN high stays intercepted", R, ("NO", "NC"), (.1, .1), None, True),
    ("CAN low stays intercepted", R, ("NC", "NO"), (.1, .1), None, True),
    ("CAN high contact open", R, ("-", "NC"), (.1, .1), None, True),
    ("CAN low contact open", R, ("NC", "-"), (.1, .1), None, True),
    ("Both wires stay on stock path", A, GOOD_REL, (.1, .1), None, True),
    ("CAN high stays on stock path", A, ("NC", "NO"), (.1, .1), None, True),
    ("CAN low stays on stock path", A, ("NO", "NC"), (.1, .1), None, True),
    ("Termination contacts open", A, ("-", "-"), (.1, .1), None, None),
    ("Detector dead, stock path", R, GOOD_REL, (.1, .1), "dead", None),
    ("Detector dead, intercepting", A, GOOD_INT, (.1, .1), "dead", True),
    ("Detector always on, stock path", R, GOOD_REL, (.1, .1), "on", True),
    ("Detector always on, intercepting", A, GOOD_INT, (.1, .1), "on", None),
  ]
  print(f"{'Case':36}{'commanded':12}{'detected':>10}{'slowest':>10}")
  bad = 0
  for name, cmd, poles, rc, tap, want in cases:
    res = [run(rng, cmd, poles, rc, tap)[0] for _ in range(runs)]
    hit = [t for t in res if t is not None]
    early = sum(t == -1 for t in hit)
    wrong = early or (want is True and len(hit) < runs) or (want is False and hit)
    bad += bool(wrong)
    print(f"{name:36}{'intercept' if cmd else 'stock':12}{len(hit):>6}/{runs}{max(hit, default=0):>7.0f} ms"
        f"   {'UNEXPECTED' if wrong else 'as expected' if want is not None else 'known gap' if not hit else 'info'}")
  print("\nRelay does not follow a new command, slowest detection:")
  for name, old, new in (("switch to intercept", GOOD_REL, A), ("return to stock path", GOOD_INT, R)):
    worst = 0
    for _ in range(runs):
      c, chk, n, r = conditions(rng), RelayCheck(), 0, None
      for _ in range(6):
        chk.slot(not new, *slot_times(rng, old, (.1, .1), c, old == GOOD_REL))
      while not r and n < 60:
        r = chk.slot(new, *slot_times(rng, old, (.1, .1), c, old == GOOD_REL)); n += 1
      worst = max(worst, (n + 1) * SLOT_MS if r else 9999)      # + 1: the command can come just after a slot
    bad += worst > 100
    print(f"  {name:24}{worst:5} ms")
  print("\nWeak stock-path contact, CAN high, share detected:")
  for r in (1, 3, 5, 10, 15, 20, 30, 50, 100, 300, 1000):
    hit = sum(run(rng, R, GOOD_REL, (r, .1))[0] is not None for _ in range(runs))
    print(f"  {r:5} ohm  {100 * hit / runs:4.0f} %")
  print("\nGround offset between camera and car, intercepting and healthy, share of false trips:")
  for g in (0, .5, 1, 1.5, 2):
    n = 0
    for _ in range(runs):
      c = conditions(rng); c["gnd"] = g * rng.choice([-1, 1])
      n += run(rng, A, GOOD_INT, c=c)[0] is not None
    print(f"  {g:3} V  {100 * n / runs:4.0f} %")
  print("\nPass-through after 'not joined'")
  for name, poles, want in (("both wires apart", GOOD_INT, True), ("both contacts open, none closed", ("-", "-"), True),
                ("only CAN high apart", ("NO", "NC"), False), ("only CAN low apart", ("NC", "NO"), False)):
    on, start, drops = 0, 0, 0
    for _ in range(runs):
      c, chk, began = conditions(rng), RelayCheck(), None
      for n in range(60):
        chk.slot(R, *slot_times(rng, poles, (.1, .1), c, False, copies=chk.passing))
        if chk.passing and began is None:
          began = (n + 1) * SLOT_MS
      on += began is not None; start = max(start, began or 0); drops += chk.stops
    bad += (on != runs * want) or drops > 0
    print(f"  {name:34}forwarding in {on}/{runs}, starts within {start} ms, false stops {drops}")
  slow, back = 0, 0
  for _ in range(runs):                                              # the stuck relay lets go, then sticks again
    c, chk = conditions(rng), RelayCheck()
    for _ in range(12):
      chk.slot(R, *slot_times(rng, GOOD_INT, (.1, .1), c, False, copies=chk.passing))
    phase, n = rng.random(), 0
    while chk.passing and n < 50:
      t = np.array(slot_times(rng, GOOD_REL, (.1, .1), c, True))
      if n == 0:
        t = phase * np.array(slot_times(rng, GOOD_INT, (.1, .1), c, False, copies=True)) + (1 - phase) * t
      chk.slot(R, *t); n += 1
    slow = max(slow, (n - phase) * SLOT_MS)
    for _ in range(5):
      chk.slot(R, *slot_times(rng, GOOD_INT, (.1, .1), c, False))
    back += chk.passing
  bad += slow > 20 or back != runs
  print(f"  relay frees itself                stops within {slow:.0f} ms; forwarding again in {back}/{runs} if it sticks again")
  for twin_guard in (False, True):                                   # both detectors stuck on, relay really joined
    on = 0
    for _ in range(runs):
      c, chk = conditions(rng), RelayCheck()
      for _ in range(60):
        t = slot_times(rng, GOOD_REL, (.1, .1), c, True)[0]
        chk.slot(R, t, t, t, twins=5 if twin_guard else 0)
        if chk.passing:
          on += 1; break
    bad += twin_guard and on > 0
    print(f"  both detectors stuck on, {'with' if twin_guard else 'no  '} twin-message guard: wrongly forwards in {on}/{runs}")
  chk = RelayCheck(); ups = 0
  for _ in range(10):                                                # rattling contact
    for k in range(5):
      was = chk.passing; chk.slot(R, 4, 3, 3); ups += chk.passing and not was
    chk.slot(R, 4, 0, 0)
  bad += ups != PASS_STOPS
  print(f"  rattling contact                  starts {ups} times, then stays off")
  soak = sum(run(rng, i % 2 == 0, GOOD_INT if i % 2 == 0 else GOOD_REL)[0] is not None for i in range(10 * runs))
  bad += bool(soak)
  print(f"\nHealthy soak: {soak} false trips in {10 * runs} runs, {10 * runs * 66 * SLOT_MS / 60000:.0f} minutes of bus time")
  chk = RelayCheck(); chk.slot(A, 0, 0, 0)
  n = next(i for i in range(99) if chk.slot(A, 0, 0, 0) == "unproven")
  print(f"\nSilent bus while intercepting: 'unproven' {(n + 2) * SLOT_MS} ms after the command")
  raise SystemExit(bad)


if __name__ == "__main__":
  main()
