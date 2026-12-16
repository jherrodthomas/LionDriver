"""Tests for relay_check.c: pytest -q   (needs ziglang, pytest, numpy; builds the module itself)"""
import ctypes as C
import random
import subprocess
import sys
from pathlib import Path
import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "adas-module-cad"))
import relay_check as ref                                            # the simulated reference logic
import numpy as np

NONE, NOT_SEPARATED, NOT_JOINED = 0, 1, 2
NAMES = {None: NONE, "unproven": NONE, "not separated": NOT_SEPARATED, "not joined": NOT_JOINED}
CAR, CAMERA = 0, 1
JOINED, APART, SILENT = (4000, 0, 0), (4000, 3000, 3000), (50, 0, 0)


class Result(C.Structure):
  _fields_ = [("fault", C.c_int)] + [(n, C.c_bool) for n in ("unproven", "relay", "actuation", "forward")]


@pytest.fixture(scope="session")
def lib(tmp_path_factory):
  out = tmp_path_factory.mktemp("rc") / "rc.dll"
  subprocess.run([sys.executable, "-m", "ziglang", "cc", "-std=c11", "-Wall", "-Wextra", "-Wconversion", "-Wshadow", "-Werror",
          "-fsanitize=undefined", "-fsanitize-trap=undefined", "-shared", "-O1", "-o", str(out),
          str(HERE / "relay_check.c")], check=True)
  d = C.CDLL(str(out))
  d.rc_get.restype = Result
  d.rc_on_receive.restype = C.c_bool
  return d


class Check:
  def __init__(self, lib, start_us=0):
    self.lib, self.now = lib, start_us
    self.state = C.create_string_buffer(b"\xaa" * 4096, 4096)     # not zero: rc_init must clear it
    lib.rc_init(self.state)

  def slot(self, talk, high, low, n=1, dt=10000):
    for _ in range(n):
      self.now = (self.now + dt) % 2**32
      self.lib.rc_slot(self.state, C.c_uint32(talk), C.c_uint32(high), C.c_uint32(low), C.c_uint32(self.now))
    return self.get()

  def command(self, on):
    self.lib.rc_command(self.state, C.c_bool(on)); return self.get()

  def rx(self, side, addr=0x283, data=b"\x01\x02", at=None, ext=False):
    return self.lib.rc_on_receive(self.state, side, C.c_uint32(addr), C.c_bool(ext), data, C.c_uint8(len(data)),
                    C.c_uint32(self.now if at is None else at % 2**32))

  def get(self, later=0):
    return self.lib.rc_get(self.state, C.c_uint32((self.now + later) % 2**32))


@pytest.fixture
def c(lib):
  return Check(lib)


def flags(r): return r.relay, r.actuation, r.forward


def intercepting(c):
  c.slot(*JOINED, n=3); c.command(True); c.slot(*JOINED, n=2)       # settling: old position still seen
  r = c.slot(*APART, n=3)
  assert flags(r) == (True, True, True) and r.fault == NONE
  return c


def test_nothing_allowed_at_start(c):
  assert flags(c.get()) == (False, False, False)


def test_stock_path_must_be_proven_before_switching(c):
  assert not c.slot(*JOINED, n=2).relay
  assert flags(c.slot(*JOINED)) == (True, False, False)


def test_switch_over_order(c):
  c.slot(*JOINED, n=3)
  assert flags(c.command(True)) == (True, False, False)             # at once, before any slot
  assert flags(c.slot(*JOINED, n=2)) == (True, False, False)
  assert flags(c.slot(*APART)) == (True, False, True)               # forwarding first, so the camera gap is short
  assert flags(c.slot(*APART)) == (True, False, True)
  assert flags(c.slot(*APART)) == (True, True, True)


def test_switch_off_stops_everything_at_once(c):
  intercepting(c)
  assert flags(c.command(False)) == (False, False, False)


@pytest.mark.parametrize("seen", [(4000, 0, 0), (4000, 0, 3000), (4000, 3000, 0), (4000, 1200, 1200)])
def test_not_separated(c, seen):
  intercepting(c)
  assert flags(c.slot(*seen)) == (True, False, False)               # first doubt: stop sending, keep the relay
  assert c.slot(*seen).fault == NONE
  r = c.slot(*seen)
  assert r.fault == NOT_SEPARATED and flags(r) == (False, False, False)
  c.command(False)
  assert c.slot(*JOINED, n=50).fault == NOT_SEPARATED               # latched
  assert flags(c.slot(*APART, n=50)) == (False, False, False)       # and never passes messages


@pytest.mark.parametrize("seen,passes", [((4000, 3000, 3000), True), ((4000, 0, 3000), False), ((4000, 3000, 0), False),
                     ((4000, 400, 0), False)])
def test_not_joined(c, seen, passes):
  intercepting(c); c.command(False)
  r = c.slot(*seen, n=4)
  assert r.fault == NONE and not r.forward
  r = c.slot(*seen)                                                 # 50 ms after the command
  assert r.fault == NOT_JOINED and flags(r) == (False, False, passes)
  c.command(True)
  assert flags(c.slot(*seen)) == (False, False, passes)             # a new command changes nothing after a fault


def test_one_wrong_slot_is_not_a_fault(c):
  intercepting(c)
  for _ in range(20):
    c.slot(*JOINED, n=2); r = c.slot(*APART)
    assert r.fault == NONE and not r.actuation


def test_silence_is_unproven(c):
  intercepting(c)
  assert not c.slot(*SILENT, n=9).unproven
  r = c.slot(*SILENT)
  assert r.unproven and flags(r) == (False, False, False)
  r = c.slot(*APART)
  assert not r.unproven and not r.actuation                         # old proof does not count


def test_silence_does_not_hide_a_fault(c):
  intercepting(c)
  for _ in range(3):
    c.slot(*JOINED); r = c.slot(*SILENT)
  assert r.fault == NOT_SEPARATED


@pytest.mark.parametrize("bad", [(12001, 9000, 9000), (4000, 12001, 3000), (4000, 3000, 12001), (2**32 - 1,) * 3,
                 (4000, 4294968, 4294968)])           # the last one would overflow without the check
def test_impossible_readings_prove_nothing(c, bad):
  intercepting(c)
  assert c.slot(*bad, n=3).fault == NOT_SEPARATED


def test_stopped_slots_allow_nothing(c):
  intercepting(c)
  assert flags(c.get(later=30000)) == (True, True, True)
  assert flags(c.get(later=30001)) == (False, False, False)


def test_stopped_slots_end_pass_through(c):
  assert c.slot(*APART, n=3).forward
  assert not c.get(later=30001).forward


def test_twin_stops_forwarding_at_once(c):
  intercepting(c)
  assert not c.rx(CAR)
  assert c.rx(CAMERA)
  assert flags(c.get()) == (True, False, False)
  assert c.slot(*APART).fault == NONE
  assert c.get().forward is False
  for _ in range(2):
    c.rx(CAR); c.rx(CAMERA); r = c.slot(*APART)
  assert r.fault == NOT_SEPARATED                                   # detectors say apart, messages say joined


def test_twin_stops_pass_through_at_once_and_three_stops_are_final(c):
  c.slot(*APART, n=3)
  for k in range(3):
    assert c.get().forward
    c.rx(CAMERA); assert c.rx(CAR)
    assert not c.get().forward
    c.slot(*APART)                                                # this slot had the twin
    c.slot(*APART, n=3)
  assert not c.slot(*APART, n=100).forward


def test_detectors_stuck_on_never_pass(c):
  for _ in range(50):
    c.rx(CAR, data=bytes([_])); c.rx(CAMERA, data=bytes([_]))
    assert not c.slot(*APART).forward


@pytest.mark.parametrize("other,expect", [({}, True), ({"addr": 0x284}, False), ({"data": b"\x01\x03"}, False),
                      ({"data": b"\x01"}, False), ({"ext": True}, False), ({"at": 1000}, True),
                      ({"at": 1001}, False)])
def test_what_counts_as_a_twin(c, other, expect):
  c.rx(CAR, at=0)
  assert c.rx(CAMERA, **{"at": 0, **other}) is expect


def test_same_side_is_not_a_twin(c):
  assert not any(c.rx(CAR) for _ in range(5))


def test_twins_found_in_the_busiest_window(c):
  for i in range(16):
    c.rx(CAR, data=bytes([i]), at=i * 60)
  assert all(c.rx(CAMERA, data=bytes([i]), at=960) for i in range(16))


def test_long_data_is_cut_to_eight_bytes(c):
  assert not c.rx(CAR, data=bytes(64)) and c.rx(CAMERA, data=bytes(64))


def test_clock_wrap(lib):
  c = intercepting(Check(lib, 2**32 - 75000))
  assert c.now < 2**31 and flags(c.slot(*APART, n=5)) == (True, True, True)
  d = Check(lib); d.rx(CAR, at=2**32 - 10)
  assert d.rx(CAMERA, at=10)


def test_same_as_reference_on_random_input(lib):
  """The C module and the simulated Python logic must agree slot by slot."""
  rnd, seen = random.Random(4), set()
  for run in range(4000):
    c, p, cmd, mood = Check(lib, rnd.randrange(2**32)), ref.RelayCheck(), False, "J"
    for n in range(80):
      if rnd.random() < .04: cmd = not cmd
      if rnd.random() < .12: mood = rnd.choice("JAHLXS")
      talk = rnd.randrange(0, 200) if mood == "S" else rnd.randrange(90, 9000)
      lo, hi = lambda: int(talk * rnd.uniform(0, .09)), lambda: int(min(12000, talk * rnd.uniform(.32, 1.5)))
      h, l = {"J": (lo(), lo()), "A": (hi(), hi()), "H": (hi(), lo()), "L": (lo(), hi()), "S": (0, 0),
          "X": (int(talk * rnd.random()), int(talk * rnd.random()))}[mood]
      # thresholds exactly on the limit are float against integer: step off them
      h, l = (v + 1 if v * 10 in (talk, 3 * talk) else v for v in (h, l))
      twins = rnd.random() < .05
      c.command(cmd)
      if twins:
        c.rx(CAR, data=bytes([n])); c.rx(CAMERA, data=bytes([n]))
      got = c.slot(talk, h, l)
      want = p.slot(cmd, talk / 1000, h / 1000, l / 1000, int(twins))
      assert got.fault == NAMES[want], (run, n)
      if want is None or want == "unproven":
        assert got.unproven == (want == "unproven"), (run, n)
      if p.fault:
        assert got.forward == p.passing, (run, n)
      seen.add((want, p.passing, p.stops))
  assert {("not joined", True, 0), ("not joined", False, 3), ("not separated", False, 0), ("unproven", False, 0)} <= seen


def test_against_the_electrical_simulation(lib):
  """Real detector timing from the circuit model: healthy drive, failed return, relay frees itself."""
  rng = np.random.default_rng(3)
  us = lambda t: [int(v * 1000) for v in t]
  for _ in range(60):
    k, c = ref.conditions(rng), Check(lib)
    sim = lambda poles, copies=False: us(ref.slot_times(rng, poles, (.1, .1), k, poles == ref.GOOD_REL, copies))
    for _ in range(8): r = c.slot(*sim(ref.GOOD_REL))
    assert flags(r) == (True, False, False)
    c.command(True)
    for _ in range(20): r = c.slot(*sim(ref.GOOD_INT, True))
    assert flags(r) == (True, True, True)
    c.command(False)                                              # the relay stays stuck
    for _ in range(5): r = c.slot(*sim(ref.GOOD_INT))
    assert r.fault == NOT_JOINED and r.forward
    for _ in range(20): assert c.slot(*sim(ref.GOOD_INT, True)).forward
    assert not c.slot(*sim(ref.GOOD_REL)).forward


def test_long_drive_counters_do_not_wrap(c):
  intercepting(c)
  for _ in range(700):
    assert flags(c.slot(*APART)) == (True, True, True)
  d = c.slot(*SILENT, n=700)
  assert d.unproven


def test_largest_possible_reading_is_accepted(c):
  c.slot(*JOINED, n=3); c.command(True); c.slot(*APART, n=2)
  assert c.slot(12000, 12000, 12000, n=3).actuation


def test_command_restarts_the_silence_count(c):
  c.slot(*JOINED, n=3); c.slot(*SILENT, n=9); c.command(True)
  assert not c.slot(*SILENT, n=2 + 9).unproven
  assert c.slot(*SILENT).unproven


def test_proof_expires_completely(c):
  intercepting(c); c.slot(*SILENT, n=10)
  assert not c.slot(*APART, n=2).actuation
  assert c.slot(*APART).actuation


def test_first_byte_counts(c):
  c.rx(CAR, data=b"\x01\x02")
  assert not c.rx(CAMERA, data=b"\x03\x02")
