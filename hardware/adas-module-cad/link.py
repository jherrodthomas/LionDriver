"""Link between safety module (S) and windshield module (W): frame format, receiver checks, bus simulation, faults.

    python link.py

CAN FD, 1 Mbit/s and 5 Mbit/s, one cable, two nodes. Rules and reasons: LINK.md. A simulation, not a test.
"""
import heapq, math, random, struct

ID_STATUS, ID_COMMAND, ID_BUS, ID_REQUEST, ID_REPLY = 0x010, 0x020, 0x100, 0x200, 0x210     # low number wins the bus
HEAD = struct.Struct("<BBBHHBBB")           # type, my session, your session, counter, echo of your counter, loop counter, flags, messages
SIZES = (8, 12, 16, 20, 24, 32, 48, 64)
MAX_MSGS = 4
STATUS_MS, COMMAND_MS, TASK_MS = 5, 10, 10
MAX_AGE = 4                                 # steps of STATUS_MS: a command based on a status older than 20 ms is refused
LOST_MS, RELAY_MS, EVIDENCE_MS, SILENT_MS = 50, 1900, 280, 50
REJECT_MAX, REJECT_WINDOW_MS = 5, 290

TABLE = []
for _i in range(256):
  for _ in range(8): _i = _i >> 1 ^ (0x82F63B78 if _i & 1 else 0)
  TABLE.append(_i)


def crc32c(data):
  c = 0xFFFFFFFF
  for b in data: c = c >> 8 ^ TABLE[(c ^ b) & 255]
  return c ^ 0xFFFFFFFF


def encode(can_id, mine, yours, counter, echo, loop, flags, msgs=()):
  """msgs: (bus, address, data), at most four of 8 bytes."""
  body = HEAD.pack(1, mine, yours, counter & 0xFFFF, echo & 0xFFFF, loop & 255, flags, len(msgs))
  for bus, addr, data in msgs:
    body += struct.pack("<HB", addr | bus << 11, len(data)) + data
  size = next(s for s in SIZES if s >= len(body) + 4)
  body = body.ljust(size - 4, b"\0")
  return body + struct.pack("<I", crc32c(struct.pack("<HB", can_id, size) + body))


def decode(can_id, raw):
  """None if anything is wrong. The CRC also covers the CAN identifier and the length."""
  if len(raw) not in SIZES or len(raw) < HEAD.size + 4: return None
  if struct.unpack("<I", raw[-4:])[0] != crc32c(struct.pack("<HB", can_id, len(raw)) + raw[:-4]): return None
  h, at, msgs = HEAD.unpack_from(raw), HEAD.size, []
  if h[0] != 1 or h[7] > MAX_MSGS: return None
  for _ in range(h[7]):
    if at + 3 > len(raw) - 4: return None
    a, n = struct.unpack_from("<HB", raw, at); at += 3
    if n > 8 or at + n > len(raw) - 4: return None
    msgs.append((a >> 11 & 3, a & 0x7FF, raw[at:at + n])); at += n
  return dict(mine=h[1], yours=h[2], counter=h[3], echo=h[4], loop=h[5], flags=h[6], msgs=msgs)


class Safety:
  """Receiver rules in the safety module. Times in ms."""
  def __init__(s, session=7):
    s.session, s.peer, s.counter, s.last, s.loop, s.loop_t = session, None, 0, None, None, 0.
    s.good_t, s.rejects, s.authority, s.relay, s.why = -1e9, [], False, False, ""

  def status(s):
    s.counter = s.counter + 1 & 0xFFFF
    return encode(ID_STATUS, s.session, s.peer or 0, s.counter, s.last or 0, 0, s.authority | s.relay << 1)

  def drop(s, why):
    if s.authority: s.authority, s.why = False, why

  def command(s, t, can_id, raw):
    """Returns the messages to hand to the safety rules, or None."""
    f = decode(can_id, raw) if can_id == ID_COMMAND else None
    why = None
    if f is None: why = "damaged"
    elif f["yours"] != s.session: why = "old session"
    elif (s.counter - f["echo"] & 0xFFFF) > MAX_AGE: why = "too old"
    elif f["mine"] == s.peer and not 0 < (f["counter"] - s.last & 0xFFFF) < 0x8000: why = "repeated"
    if why:
      s.rejects = [x for x in s.rejects if t - x < REJECT_WINDOW_MS] + [t]
      if len(s.rejects) >= REJECT_MAX: s.drop("too many bad commands")
      return None
    if f["mine"] != s.peer:                         # the other side restarted: a new engagement is needed
      s.drop("computer restarted"); s.peer, s.loop = f["mine"], None
    s.last, s.good_t = f["counter"], t
    if f["loop"] != s.loop: s.loop, s.loop_t = f["loop"], t
    if not f["flags"] & 1: s.drop("not engaged")
    return f["msgs"]

  def task(s, t):
    """Every 10 ms, in the safety task."""
    if t - s.good_t > LOST_MS: s.drop("no commands")
    if t - s.loop_t > EVIDENCE_MS: s.drop("control loop stands still")
    if t - s.good_t > RELAY_MS: s.relay = False


def frame_us(size, slow=1., fast=5.):
  """Worst case bus time. 30 slow bits, the rest fast; a stuff bit after every four bits."""
  crc = 21 if size > 16 else 17
  return 30 * 1.2 / slow + (5 + size * 8 * 1.25 + (crc + 4) * 1.25) / fast


def simulate(ms, bus_msgs, ber=0., fault=None, t_fault=1e9, seed=1, jitter=5., engaged=True):
  """Both modules and the shared cable. bus_msgs: CAN messages per second from the three car buses."""
  rng = random.Random(seed); s = Safety(); s.relay = True; s.authority = engaged; s.good_t, s.peer, s.last, s.loop = 0., 3, 0, 0
  ev, n, queue, out = [], 0, [], dict(cmd_lat=[], age=[], bus_lat=[], lost=0, busy=0., rejected={}, off=None, relay=None, warned=None, errors=0, passed=0)
  def at(t, kind, x=None):
    nonlocal n; n += 1; heapq.heappush(ev, (t, n, kind, x))
  def send(t, can_id, raw, born, who):
    nonlocal n; n += 1
    if sum(q[0] == can_id for q in queue) > 64: out["lost"] += 1; return
    heapq.heappush(queue, (can_id, n, raw, born, who)); at(max(t, free[0]), "bus")
  free, w = [0.], dict(session=3, counter=0, seen=0, yours=7, loop=0, good=0., frozen=None)
  at(0, "status"); at(rng.random() * 5, "calc"); at(2, "task"); at(.5, "pack"); pend = []
  while ev and ev[0][0] < ms:
    t, _, kind, x = heapq.heappop(ev); bad = t >= t_fault
    if kind == "status":
      if not (bad and fault == "safety module dead"): send(t, ID_STATUS, s.status(), t, "S")
      at(t + STATUS_MS, "status")
    elif kind == "pack":                                # car messages of the last millisecond
      k = bus_msgs / 1000; k = int(k) + (rng.random() < k % 1); k += rng.randrange(-1, 2) if k > 1 else 0
      pend += [(rng.randrange(3), rng.randrange(0x7FF), rng.randbytes(8)) for _ in range(k)]
      while pend:
        if not (bad and fault == "safety module dead"): send(t, ID_BUS, encode(ID_BUS, 7, 3, 0, 0, 0, 0, pend[:4]), t - 1, "S")
        pend = pend[4:]
      at(t + 1, "pack")
    elif kind == "calc":                                # control loop starts: remembers which status it is based on
      snap = (w["seen"], w["yours"])
      if bad and fault == "computer stops": pass
      else:
        if not (bad and fault == "control loop frozen"): w["loop"] += 1
        late = 45. if bad and fault == "commands delayed 45 ms" else 0.
        at(t + 2 + rng.random() * jitter + late, "command", snap)
      at(t + COMMAND_MS, "calc")
      if t - w["good"] > SILENT_MS and out["warned"] is None: out["warned"] = t
    elif kind == "command":
      w["counter"] += 1
      raw = encode(ID_COMMAND, w["session"], x[1], w["counter"], x[0], w["loop"], 1, [(0, 0x2E4, bytes(5)), (0, 0x343, bytes(8))])
      if bad and fault == "same command repeated": w["frozen"] = raw = w["frozen"] or raw
      if bad and fault == "memory bit flips": raw = bytes([raw[0]]) + bytes([raw[1] ^ 1 << rng.randrange(8)]) + raw[2:]
      if bad and fault == "computer restarts" and w["session"] == 3: w["session"], w["counter"] = 4, 0; continue
      send(t, ID_COMMAND, raw, t, "W")
    elif kind == "task":
      s.task(t); at(t + TASK_MS, "task")
    elif kind == "bus" and queue and t >= free[0] - 1e-9:
      can_id, k, raw, born, who = heapq.heappop(queue); cut = bad and fault == "cable cut"
      us = frame_us(len(raw)); bits = len(raw) * 8 + 60
      if bad and fault == "computer floods the bus" and who == "S":
        heapq.heappush(queue, (can_id, k, raw, born, who)); free[0] = t + .15; out["busy"] += .15; at(free[0], "bus"); continue
      if cut or rng.random() < 1 - (1 - ber) ** bits:     # damaged: error frame, then sent again
        heapq.heappush(queue, (can_id, k, raw, born, who)); out["errors"] += 1; us += 25
      else: at(t + us / 1e3, "arrive", (can_id, raw, born, who))
      free[0] = t + us / 1e3; out["busy"] += us / 1e3; at(free[0], "bus")
    elif kind == "arrive":
      can_id, raw, born, who = x
      if can_id == ID_COMMAND:
        before = len(s.rejects); r = s.command(t, can_id, raw)
        if r is None: out["rejected"][t] = 1
        else: out["passed"] += 1; out["cmd_lat"].append(t - born); out["age"].append((s.counter - decode(can_id, raw)["echo"] & 0xFFFF) * STATUS_MS)
      elif can_id == ID_STATUS:
        f = decode(can_id, raw)
        if f: w["seen"], w["yours"], w["good"] = f["counter"], f["mine"], t
      elif can_id == ID_BUS: out["bus_lat"].append(t - born)
    if out["off"] is None and not s.authority: out["off"] = t
    if bad and out["relay"] is None and not s.relay: out["relay"] = t
  out.update(why=s.why, authority=s.authority, load=out["busy"] / ms); return out


def codec_checks(n=20000, seed=2):
  """Random damage to a valid frame must never be accepted. Finite proof by trial, not a residual error rate."""
  rng = random.Random(seed); ok = encode(ID_COMMAND, 3, 7, 500, 900, 1, 1, [(0, 0x2E4, bytes(range(5))), (2, 0x343, bytes(8))]); slip = 0
  for _ in range(n):
    b = bytearray(ok)
    for _ in range(rng.randint(1, 12)): b[rng.randrange(len(b))] ^= 1 << rng.randrange(8)
    slip += bytes(b) != ok and decode(ID_COMMAND, bytes(b)) is not None
  good = decode(ID_COMMAND, ok)
  return slip, good["msgs"][0] == (0, 0x2E4, bytes(range(5))) and crc32c(b"123456789") == 0xE3069283 and decode(ID_STATUS, ok) is None


def main():
  bad = 0
  def check(text, ok):
    nonlocal bad; bad += not ok; print(f"  {text}  {'ok' if ok else 'PROBLEM'}")
  print("Bit timing, TCAN1051HG-Q1 limits, 3 m cable, 80 % sample point")
  loop = 2 * (175 + 3 * 5.5 + 30)
  check(f"1 Mbit/s part: round trip {loop:.0f} ns, must be below 800 ns", loop < 800)
  check(f"5 Mbit/s part: an edge may come {200 - 120} ns late, sampled at 160 ns, {160 - 80} ns left", 160 - 80 > 40)
  slip, ok = codec_checks()
  print("Frame format"); check(f"20000 randomly damaged commands, {slip} accepted; a frame with the wrong identifier is refused", slip == 0 and ok)
  p = 1e-4; rate = math.comb(512, 6) * p ** 6 / 2 ** 32 * 100 * 3600
  check(f"undetected damaged command at a bit error rate of 1e-4: about {rate:.0e} per hour, limit 1e-9 (CAN's own check not counted)", rate < 1e-9)
  print("\nNormal running, 60 s each (status every 5 ms, commands every 10 ms)")
  for name, rate, ber in (("typical traffic, 2000 messages/s", 2000, 0), ("three buses full, 12000 messages/s", 12000, 0), ("full, and 1 bit in 100000 damaged", 12000, 1e-5)):
    o = simulate(60000, rate, ber)
    ok = o["authority"] and o["off"] is None and not o["lost"] and not o["rejected"] and o["load"] < .7
    check(f"{name}: cable {o['load']:.0%} busy, command at most {max(o['cmd_lat']):.2f} ms on the way, based on a status at most {max(o['age'])} ms old, "
        f"car messages at most {max(o['bus_lat']):.1f} ms, refused {len(o['rejected'])}, commands {'never interrupted' if ok else 'INTERRUPTED'}", ok)
  for late in (12, 15, 18, 25):
    o = simulate(60000, 12000, 0, jitter=late - 2)
    print(f"  computer takes up to {late} ms per command: {len(o['rejected'])} of {o['passed'] + len(o['rejected'])} refused as too old, {'stays engaged' if o['authority'] else 'disengages'}")
  print("\nFaults, 50 runs each at random moments. Times after the fault, worst case")
  print(f"  {'':27}{'commands stop':>14}{'relay off':>11}{'W warns':>9}   reason")
  for f, relay, warn in (("computer stops", 1, 0), ("cable cut", 1, 1), ("safety module dead", 0, 1), ("control loop frozen", 0, 0), ("same command repeated", 1, 0),
               ("commands delayed 45 ms", 1, 0), ("memory bit flips", 1, 0), ("computer restarts", 0, 0), ("computer floods the bus", 0, 1)):
    offs, rel, wr, why = [], [], [], set()
    for k in range(50):
      t0 = 500 + random.Random(k).random() * 20; o = simulate(3000, 6000, 0, f, t0, k)
      offs.append(o["off"] - t0 if o["off"] else None); rel.append(o["relay"] - t0 if o["relay"] else None); wr.append(o["warned"] - t0 if o["warned"] else None); why.add(o["why"])
    w = lambda v: "never" if None in v else f"{max(v):.0f} ms"
    limit = 300 if f == "control loop frozen" else 100
    ok = (f == "safety module dead" or (None not in offs and max(offs) <= limit)) and (not relay or (None not in rel and max(rel) <= 2000)) and (not warn or (None not in wr and max(wr) <= 500))
    bad += not ok
    print(f"  {f:27}{'-' if f == 'safety module dead' else w(offs):>14}{w(rel) if relay else '-':>11}{w(wr) if warn else '-':>9}   {', '.join(sorted(x for x in why if x)) or 'watchdog'}  {'ok' if ok else 'PROBLEM'}")
  print("\n" + ("ALL WITHIN LIMITS" if not bad else f"{bad} PROBLEM(S)")); raise SystemExit(bad > 0)


if __name__ == "__main__":
  main()
