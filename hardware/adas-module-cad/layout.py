"""Do all parts of the schematic fit on the safety board? Places every part, then checks the result.

    python layout.py [tries]        writes out/placement.csv, out/board-placement.png and prints the checks

A fit check, not a board layout: nothing is routed, and an engineer may place parts differently. Sizes in mm include the solder pads
and 0.25 mm around them. Fixed places come from params.yaml; the other parts are moved one by one to the best free spot.
"""
import csv, math, random, sys
from pathlib import Path
import numpy as np
import yaml
from circuit import PARTS, NC, nets

OUT = Path(__file__).resolve().parent / "out"
S = {k: v["value"] for k, v in yaml.safe_load((OUT.parent / "params.yaml").read_text(encoding="utf-8"))["safety"].items()}
G, GAP = .5, .4                          # grid; extra space between two parts, for wires and vias

# (x, y, height above the board). Body sizes and heights from the datasheets, pads by the usual sizes for that package
SIZE = {"0603": (3., 1.5, .95), "0805": (3.4, 2., 1.45), "1206": (4.6, 2.3, .75), "1210": (4.6, 3.2, 2.8), "SOT23": (3.9, 3.4, 1.15), "SMB": (7.3, 4.6, 2.65), "DDF": (4.1, 3.4, 1.1), "DGK": (6.4, 3.5, 1.1),
    "DCU": (4.4, 2.6, .9), "DRC": (4.3, 3.5, 1.), "QFN": (2.9, 2.9, 1.), "SOIC8": (7.4, 5.4, 1.75), "WDFN8": (4.2, 3.9, .8), "HYB8": (11., 8.8, 10.8), "COIL": (4.6, 4.6, 2.1), "XTAL": (4.2, 3.5, .8),
    "LED": (3., 1.6, 1.24), "PADS": (8., 5., 0.)}
TYPE = {"AC0603": "0603", "AT0603": "0603", "ERJP08": "1206", "ERJ-8B": "1206", "EEH-ZC": "HYB8", "CGA6P1": "1210", "C0603C": "0603", "C0805C": "0805", "C1210C": "1210", "SBAS11": "SOT23", "SBRS81": "SMB", "SM6T39": "SMB",
    "0685T3": "1206", "0685P2": "1206", "XGL402": "COIL", "XR32H1": "XTAL", "CSL090": "LED", "ESD2CA": "SOT23", "2V7002": "SOT23", "NTRV41": "SOT23", "SZBZX8": "SOT23", "LMR365": "QFN", "LM7450": "DDF", "TPS376": "DDF",
    "TPS7A1": "DGK", "TPS385": "DRC", "SN74LV": "DCU", "TCAN10": "SOIC8", "TLV902": "DGK", "NVTFS5": "WDFN8"}
PLACE = {"J1": "connector_car", "J2": "connector_device", "K1": "relay", "LS1": "sounder", "U10": "safety_chip"}
FIX = {r: S["parts"][n] for r, n in PLACE.items()}
size = lambda r: (17.2, 17.2, 1.6) if r == "U10" else (FIX[r][2] + .5, FIX[r][3] + .5, FIX[r][4]) if r in FIX else SIZE["PADS" if r == "J3" else TYPE[PARTS[r].order.replace("Diodes Inc.", "Diodes").split()[1][:6]]]
ZONE = S["watchdog_zone"]                # centre x, y, size x, y. Nothing else within S["moat"] of it
DOG = {r for r, p in PARTS.items() if p.sec == 4} | {"U4", "C19", "R18", "R19"}

# Must sit close: part: (next to what, largest free distance in mm). For the safety chip "U10.12" is its pin 12
NEAR = {"C11": ("U1", 1.5), "C10": ("U1", 4), "C12": ("U1", 2), "C13": ("U1", 2), "L1": ("U1", 4), "C14": ("L1", 5), "C15": ("L1", 5), "C16": ("U3", 2), "C17": ("U3", 3), "R15": ("U3", 4), "R16": ("U3", 4), "C24": ("Q2", 12), "Z2": ("Q2", 12),
    "U3": ("Q2", 4), "R17": ("Q2", 6), "L2": ("Q2", 8), "D3": ("L2", 5), "R26": ("L2", 6), "C20": ("R26", 10), "C21": ("R26", 10), "C25": ("R26", 10), "C26": ("R26", 10),
    "C30": ("W2", 4), "C31": ("W2", 4), "C33": ("W1", 2), "C34": ("W3", 2), "C35": ("W5", 2), "C19": ("U4", 2), "R18": ("U4", 4), "R19": ("U4", 4), "C40": ("U10", 5), "C41": ("U10", 5), "C42": ("U10.12", 5),
    "C43": ("U10.10", 3), "C44": ("U10.62", 3), "C45": ("U10.87", 3), "C46": ("U10.25", 3), "C47": ("U10.37", 3), "C48": ("U10.8", 3.5), "C49": ("U10.12", 3.5), "C50": ("U10.59", 3), "C51": ("U10.11", 3), "C52": ("U10.13", 5), "C53": ("U10.60", 3),
    "Y1": ("U10.16", 5.5), "C56": ("Y1", 2), "C57": ("Y1", 2), "C70": ("U15", 2), "C71": ("U16", 2), "C84": ("W4", 4), "C85": ("W4", 4), "C90": ("U2", 2), "C91": ("U2", 3), "Q1": ("U2", 4), "R96": ("Q1", 6), "D10": ("F2", 12), "F2": ("J2", 25),
    "F1": ("J1", 5), "Z1": ("F1", 6), "D1": ("Z1", 8), "D2": ("Z1", 8), "C1": ("D1", 12), "C2": ("D2", 12), "Z3": ("J1", 4), "Z4": ("J1", 4), "Z5": ("J1", 4), "Z6": ("J2", 3), "R97": ("Z6", 12), "D4": ("K1", 6),
    "R89": ("LS1", 8), "R101": ("LS1", 8), **{f"C{60 + i}": (f"U{11 + i // 2}", 2 if i % 2 == 0 else 5) for i in range(8)}, **{f"R{k}": ("K1", 15) for k in (60, 64, 68, 72)}, "U15": ("K1", 12), "U16": ("K1", 12), "U11": ("K1", 30),
    **{f"R{60 + 4 * i + j}": ("U15" if i < 2 else "U16", 8) for i in range(4) for j in (1, 2, 3)}}
LINKS = [("D1", "U1", .6), ("C2", "Q1", .6), ("C15", "Q2", .6), ("D1", "W4", .1), ("D1", "W2", .1), ("U15", "K1", .5), ("U16", "K1", .5), ("D6", "U10", 0)]
START = {"U11": (14, 8), "U12": (23, 8), "U13": (32, 8), "U14": (41, 8), "U15": (-12, 14), "U16": (-12, 9), "Y1": (-8, -13), "U1": (-21, -27), "U3": (8, -24), "Q2": (12, -24), "U2": (2, 20), "Q1": (8, 24), "W4": (-44, 2), "L2": (17, -28), "R26": (22, -26), "D1": (-46, 14), "D2": (-12, 28), "F2": (14, 26), "L1": (-15, -27), "F1": (-43, 28), "C1": (-38, -26), "C24": (-4, -27),
     "W1": (ZONE[0] - 4, ZONE[1]), "W2": (ZONE[0] + 4, ZONE[1] + 5), "W3": (ZONE[0] - 4, ZONE[1] + 5), "W5": (ZONE[0] + 4, ZONE[1]), "U4": (ZONE[0] - 4, ZONE[1] - 5)}
FIXED = {**{r: (*v[:2], 0) for r, v in FIX.items()}, "D6": (S["led"][0], -S["pcb"][1] / 2 + 1.5, 0),
     **{z: (*S["parts"][n][:2], 0) for z, n in (("Z3", "surge_car"), ("Z4", "surge_radar"), ("Z5", "surge_camera"))}}         # wire runs connector, diode, relay: SURGE.md
CERAMIC = {r for r, p in PARTS.items() if p.kind == "C" and size(r)[0] > 4 and size(r)[2] < 4}      # crack when the board bends

PX, PY = S["pcb"][:2]
xs, ys = np.arange(-PX / 2, PX / 2 + G / 2, G), np.arange(-PY / 2, PY / 2 + G / 2, G)
X, Y = np.meshgrid(xs, ys, indexing="ij")


def rect(r, pos):
  w, h, _ = size(r); return (pos[0], pos[1], *((h, w) if pos[2] else (w, h)))


def spot(name, pos):
  """Rectangle of a part, or a point for one pin of the safety chip (100 pins, 25 a side, counted against the clock from top left)."""
  if "." not in name or "?" in name: return rect(name.split(".")[0], pos[name.split(".")[0]])
  r, n = name.split("."); n = int(n) - 1; side, k = n // 25, (n % 25 - 12) * .5; x, y, _ = pos[r]
  return (*((x - 8, y - k), (x + k, y - 8), (x + 8, y + k), (x - k, y + 8))[side], 0, 0)


def away(a, b): return math.hypot(max(0, abs(a[0] - b[0]) - (a[2] + b[2]) / 2), max(0, abs(a[1] - b[1]) - (a[3] + b[3]) / 2))


def allowed():
  """Free centre points per (width, height) class, before other parts: board edge, cut corners, screws, watchdog zone."""
  def make(w, h, edge, screw, dog):
    ok = (abs(X) + w / 2 <= PX / 2 - edge + 1e-6) & (abs(Y) + h / 2 <= PY / 2 - edge + 1e-6)
    nx, ny = S["pcb_notch"]; ok &= ~((abs(X) + w / 2 > nx - edge) & (abs(Y) + h / 2 > ny - edge))
    sx, sy, _, _, head = S["pcb_screw"]; ok &= np.hypot(np.maximum(0, abs(abs(X) - sx) - w / 2), np.maximum(0, abs(abs(Y) - sy) - h / 2)) >= head / 2 + screw
    dx, dy = abs(X - ZONE[0]), abs(Y - ZONE[1]); m = S["moat"]
    return ok & ((dx + w / 2 <= ZONE[2] / 2 + 1e-6) & (dy + h / 2 <= ZONE[3] / 2 + 1e-6) if dog else (dx - w / 2 >= ZONE[2] / 2 + m - 1e-6) | (dy - h / 2 >= ZONE[3] / 2 + m - 1e-6))
  memo = {}
  def get(r, rot):
    w, h, _ = size(r); w, h = (h, w) if rot else (w, h); c = r in CERAMIC; key = w, h, c, r in DOG
    if key not in memo: memo[key] = make(w, h, 3. if c else .5, 3. if c else .5, r in DOG)
    return memo[key]
  return get


def attraction():
  pull = {r: [] for r in PARTS}
  power = {"GND", "V5", "VS", "VW", "AON", "V5_UP"}
  for n, pins in nets().items():
    refs = sorted({r for r, _, _ in pins})
    if n in power or len(refs) < 2: continue
    w = (2. if n.startswith(("CAN", "LINK_H", "LINK_L", "U1_", "U3_", "U2_", "XT", "N_", "P_")) else 1.) / (len(refs) - 1)
    for a in refs:
      for b in refs:
        if a != b: pull[a].append((next((f"U10.{i}" for r, i, _ in pins if r == "U10"), b) if b == "U10" else b, w, 0))
  for a, (b, lim) in NEAR.items(): pull[a].append((b, 2., lim)); "." in b or pull[b].append((a, 2., lim))
  for a, b, w in LINKS: pull[a].append((b, w, 0)); pull[b].append((a, w, 0))
  return pull


def tight(r): return NEAR.get(r, ("", 99))[1] > 5, -size(r)[0] * size(r)[1] if size(r)[0] > 4.5 else 0, NEAR.get(r, ("", 99))[1]      # placing order


def solve(seed):
  rnd = random.Random(seed); ok, pull = allowed(), attraction(); pos = dict(FIXED)
  def best(r):
    top = None
    others = np.array([rect(o, p) for o, p in pos.items() if o != r])
    for rot in (0, 1):
      w, h, _ = size(r); w, h = (h, w) if rot else (w, h)
      free = ok(r, rot).copy()
      for x, y, ow, oh in others:
        i0, i1 = np.searchsorted(xs, [x - (ow + w) / 2 - GAP + 1e-6, x + (ow + w) / 2 + GAP - 1e-6]); j0, j1 = np.searchsorted(ys, [y - (oh + h) / 2 - GAP + 1e-6, y + (oh + h) / 2 + GAP - 1e-6])
        free[i0:i1, j0:j1] = False
      if not free.any(): continue
      px, py = X[free], Y[free]; cost = np.zeros(px.size)
      for o, wt, lim in pull[r]:
        if o.split(".")[0] not in pos: continue
        x, y, ow, oh = spot(o, pos); d = np.hypot(np.maximum(0, abs(px - x) - (w + ow) / 2), np.maximum(0, abs(py - y) - (h + oh) / 2))
        cost += wt * d + (30 * np.maximum(0, d - lim + .2) if lim else 0)
      if r in START and r not in seen: cost += 3 * np.hypot(px - START[r][0], py - START[r][1])
      k = int(np.argmin(cost)); c = cost[k]
      if top is None or c < top[0]: top = c, (float(px[k]), float(py[k]), rot)
    return top
  seen, lost = set(), []
  order = [r for r in START] + sorted((r for r in PARTS if r not in START), key=lambda r: (*tight(r), rnd.random()))
  for r in order:
    if r in pos: continue
    t = best(r); seen.add(r)
    if t: pos[r] = t[1]
    else: lost.append(r)
  move = [r for r in PARTS if r not in FIXED]
  for k in range(26):
    rnd.shuffle(move)
    if k in (4, 9, 14):      # take a random group off the board and place it again, tight ones first
      group = {r for r in move if r in pos and rnd.random() < .35}
      for r in group: del pos[r]
      for r in sorted(group, key=tight):
        t = best(r)
        if t: pos[r] = t[1]
    for r in move:
      old = pos.pop(r, None); t = best(r)
      if t: pos[r] = t[1]
      elif old: pos[r] = old
  far = lambda: [(r, away(rect(r, pos[r]), spot(b, pos)), b, lim) if r in pos else (r, 99, b, lim) for r, (b, lim) in NEAR.items() if b.split(".")[0] in pos]
  worth = lambda: 100 * (len(PARTS) - len(pos)) + sum(max(0, d - lim) for _, d, _, lim in far())
  for _ in range(260):       # repair: clear the surroundings of a part that is too far away, place it first, keep the result if it is better
    wrong = [x for x in far() if x[1] > x[3] + 1e-6]
    if not wrong: break
    r, _, b, _ = rnd.choice(wrong); before, was = dict(pos), worth(); here = spot(b, pos); reach = rnd.choice((4, 8, 12))
    group = {o for o in move if o in pos and o != b and away(rect(o, pos[o]), here) < reach and rnd.random() < .85} | {o for o in move if o not in pos} | {r}
    if b in move and rnd.random() < .5: group |= {b} | {o for o in move if o in pos and away(rect(o, pos[o]), rect(r, before.get(r, here))) < reach}
    for o in group: pos.pop(o, None)
    first = [b, r] if b in group else [r]
    for o in first + sorted(group - set(first), key=lambda o: (*tight(o), rnd.random())):
      t = best(o)
      if t: pos[o] = t[1]
    if worth() > was: pos.clear(); pos.update(before)
  late = [(r, away(rect(r, pos[r]), spot(b, pos)), b, lim) for r, (b, lim) in NEAR.items() if r in pos and b.split(".")[0] in pos]
  return pos, [r for r in PARTS if r not in pos], late


def wire_length(pos):
  total = 0
  for n, pins in nets().items():
    if n in ("GND", "V5"): continue                      # own copper layers
    pts = [spot("U10." + i, pos)[:2] if r == "U10" else pos[r][:2] for r, i in {p[0]: p[1] for p in pins}.items()]; inn, out_ = pts[:1], pts[1:]
    while out_:
      d, q = min((abs(a[0] - b[0]) + abs(a[1] - b[1]), b) for a in inn for b in out_); total += d; out_.remove(q); inn.append(q)
  return total


def picture(pos):
  import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
  from matplotlib.patches import Rectangle, Circle, Polygon
  C = {1: "#c7d7f5", 2: "#f5c9b8", 3: "#f8dfa6", 4: "#d9c8f0", 5: "#bfe3cf", 6: "#b8e0ea", 7: "#e3e3a5", 8: "#f3c6dc", 9: "#d5d5d5"}
  from circuit import SECTIONS
  fig, ax = plt.subplots(figsize=(17, 11.4)); a, b = PX / 2, PY / 2; nx, ny = S["pcb_notch"]; tw, ty = S["usb_tab"]; jx = FIX["J2"][0]
  ax.add_patch(Polygon([(-nx, -b), (nx, -b), (nx, -ny), (a, -ny), (a, ny), (nx, ny), (nx, b), (jx + tw / 2, b), (jx + tw / 2, ty), (jx - tw / 2, ty), (jx - tw / 2, b), (-nx, b), (-nx, ny), (-a, ny), (-a, -ny), (-nx, -ny)], fc="#f7faf7", ec="#1f2937", lw=1.6))
  zx, zy, zw, zh = ZONE; m = S["moat"]
  ax.add_patch(Rectangle((zx - zw / 2 - m, zy - zh / 2 - m), zw + 2 * m, zh + 2 * m, fc="none", ec="#7c3aed", ls="--", lw=1.2)); ax.add_patch(Rectangle((zx - zw / 2, zy - zh / 2), zw, zh, fc="none", ec="#7c3aed", lw=1.))
  sx, sy, _, _, hd = S["pcb_screw"]
  for x in (-sx, sx):
    for y in (-sy, sy): ax.add_patch(Circle((x, y), hd / 2, fc="#9ca3af", ec="none"))
  for r, p in pos.items():
    x, y, w, h = rect(r, p); fs = max(4.2, min(13, min(w, h * 1.6) * 1.7 if w >= h else min(h, w * 1.6) * 1.7)); rot = 0 if w >= h else 90
    ax.add_patch(Circle((x, y), w / 2 - .25, fc=C[8], ec="#374151", lw=.8) if r == "LS1" else Rectangle((x - w / 2, y - h / 2), w, h, fc=C[PARTS[r].sec], ec="#374151", lw=.7)); ax.text(x, y, r, ha="center", va="center", fontsize=fs, rotation=rot)
  for k, (i, t) in enumerate(SECTIONS.items()):
    ax.add_patch(Rectangle((-55 + k % 5 * 22.5, -38.5 - k // 5 * 3), 2, 1.6, fc=C[i], ec="#374151", lw=.7)); ax.text(-52.4 + k % 5 * 22.5, -37.7 - k // 5 * 3, t, va="center", fontsize=10)
  ax.text(zx, zy + zh / 2 + .4, "3 mm kept clear around the watchdog", color="#7c3aed", fontsize=8.5, ha="center")
  ax.text(-55, 43, "Safety board, all parts placed, seen from above", fontsize=17, weight="bold"); ax.text(-55, 40.6, f"Board {PX:.0f} x {PY:.0f} mm. Fit check only: no wires drawn, not reviewed. Connectors at the top edge", fontsize=10.5)
  ax.set_xlim(-57, 57); ax.set_ylim(-43, 45.5); ax.set_aspect("equal"); ax.axis("off"); fig.tight_layout(); fig.savefig(OUT / "board-placement.png", dpi=110)


def main():
  tries = int(sys.argv[1]) if len(sys.argv) > 1 else 4; best = None
  for s in range(tries):
    pos, lost, late = solve(s); over = [x for x in late if x[1] > x[3] + 1e-6]; score = (len(lost), sum(x[1] - x[3] for x in over), wire_length(pos) if not lost else 0)
    print(f"  try {s + 1}: {len(pos)} placed, {len(lost)} left over {lost}, {len(over)} too far, wires {score[2] / 1000:.2f} m", file=sys.stderr, flush=True)
    if best is None or score < best[0]: best = score, pos, lost, over
    if not lost and not over: break                      # the first try that meets every limit is kept
  (_, pos, lost, over) = best; bad = 0
  if lost: print(f"DOES NOT FIT: left over {lost}"); return 1
  def say(t, v, ok): nonlocal bad; bad += not ok; print(f"  {t}: {v}  {'ok' if ok else 'PROBLEM'}")
  nx, ny = S["pcb_notch"]; board = PX * PY - 4 * (PX / 2 - nx) * (PY / 2 - ny); used = sum(size(r)[0] * size(r)[1] for r in pos) - (1 - math.pi / 4) * size("LS1")[0] ** 2
  R_ = {r: rect(r, p) for r, p in pos.items()}; ks = sorted(R_)
  print(f"Board {board:.0f} mm2, top side only")
  say("Parts placed", f"{len(pos)} of {len(PARTS)}" + (f", left over {lost}" if lost else ""), not lost)
  say("Board area taken by parts and their pads", f"{used / board:.0%} (aim: below 60 %)", used / board < .6)
  d, a, b = min((max(abs(R_[a][0] - R_[b][0]) - (R_[a][2] + R_[b][2]) / 2, abs(R_[a][1] - R_[b][1]) - (R_[a][3] + R_[b][3]) / 2), a, b) for i, a in enumerate(ks) for b in ks[i + 1:])
  say("Smallest free space between two parts, outside their pads", f"{d:.2f} mm ({a}, {b}), plus 0.25 mm on each", d >= GAP - 1e-6)
  g = min((max(abs(x - ZONE[0]) - w / 2 - ZONE[2] / 2, abs(y - ZONE[1]) - h / 2 - ZONE[3] / 2), r) for r, (x, y, w, h) in R_.items() if r not in DOG)
  say("Clear board around the watchdog", f"{g[0]:.2f} mm ({g[1]}), needs {S['moat']}", g[0] >= S["moat"] - 1e-6)
  z = sum(size(r)[0] * size(r)[1] for r in DOG) / ZONE[2] / ZONE[3]; say(f"Watchdog area {ZONE[2]} x {ZONE[3]} mm filled", f"{z:.0%} ({len(DOG)} parts)", z < .7)
  say(f"{len(NEAR)} parts that must sit close to another", "all within their limit" if not over else "; ".join(f"{r} {v:.1f} mm from {b}, limit {l}" for r, v, b, l in over), not over)
  q = min((away(R_[a], R_[b]), a, b) for a in ("U15", "U16") for b in ("U1", "L1", "C13")); say("Relay check comparators away from the switching converter", f"{q[0]:.0f} mm ({q[1]}, {q[2]}), aim 15", q[0] >= 15)
  L = wire_length(pos); say("Wires, without ground and 5 V", f"{L / 1000:.1f} m if direct. With 30 % detours and 0.4 mm each: {L * 1.3 * .4 / (2 * board):.0%} of two layers (aim: below 40 %)", L * 1.3 * .4 / (2 * board) < .4)
  tall = max((size(r)[2], r) for r in pos); room = S["size"][2] - S["wall"] - S["pcb_z"] - S["pcb"][2]; say("Tallest part", f"{tall[0]} mm ({tall[1]}), lid at {room:.1f} mm, needs 1.5 mm between", room - tall[0] >= 1.5)
  with open(OUT / "placement.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["Part", "x mm", "y mm", "Turned", "Size x", "Size y", "Height", "Watchdog area"])
    for r in ks: x, y, a, b = R_[r]; w.writerow([r, x, y, 90 if pos[r][2] else 0, a, b, size(r)[2], "yes" if r in DOG else ""])
  picture(pos); print("\n" + ("ALL CHECKS PASS" if not bad else f"{bad} PROBLEM(S)")); return bad


if __name__ == "__main__": sys.exit(main() > 0)
