"""Replays a randomRun CSV through LionDriver's own Python reference model and compares the state at every step."""
import collections, csv, sys
sys.path.insert(0, sys.argv[2]); sys.dont_write_bytecode = True
from sm_toy_auth_model import SmToyAuth, Rx, Tx, Tick, Heartbeat, SetMode

m = SmToyAuth(reference=True)
wheels = [f"WHEEL_SPEED_{w}" for w in ("FR", "FL", "RR", "RL")]
steps = diffs = 0; fired = collections.Counter(); visits = collections.Counter(); reset_prev = False
for n, row in enumerate(csv.DictReader(open(sys.argv[1]))):
  on = {k: v == "1" for k, v in row.items() if k not in ("state", "siren", "last")}
  m.now = n * 10_000
  def go(ev): fired.update(m.step(ev))
  if not on["heartbeatLost"]: go(Heartbeat(not on["notEngaged"]))
  if on["modeReset"] and not reset_prev:
    go(SetMode())
  else:
    speed = {f"{w}_RAW": 6767 if on["standing"] else 7767 for w in wheels}
    speed[wheels[0] + "_FAULT"] = int(on["wheelMsgBad"])
    go(Rx(0x0AA, signals=speed)); go(Rx(0x1D3, signals={"MAIN_ON": not on["mainOff"]}))
    go(Rx(0x226, signals={"BRAKE_PRESSED": on["brake"]})); go(Rx(0x260)); go(Rx(0x262))
    if not on["cruiseMsgLost"]: go(Rx(0x1D2, signals={"CRUISE_ACTIVE": on["cruiseOn"]}))
    for _ in range(0 if on["steerStops"] else 1 + on["steerFlood"]): go(Tx(0x2E4, content_ok=not on["steerRefused"]))
    if not on["accelStops"] and n % 3 == 0: go(Tx(0x343))
    go(Tick())
  reset_prev = on["modeReset"]
  py = 2 if m.allowed else 1 if m.pending else 0
  steps += 1; visits[py] += 1
  if py != int(row["state"]):
    diffs += 1
    if diffs <= 8: print(f"DIFFERENT at {n/100:.2f} s: python {py}, simulink {row['state']} ({row['last']})")
print(f"{steps} steps, {diffs} differences. Steps per state (0,1,2): {[visits[i] for i in range(3)]}")
print("transitions taken in the Python model:", dict(sorted(fired.items())))
sys.exit(diffs > 0)
