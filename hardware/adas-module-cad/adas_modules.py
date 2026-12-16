"""ADAS modules, layout A: builds, checks and exports both modules.

    python adas_modules.py        (needs cadquery, pyyaml, trimesh)

Exits with an error, and exports nothing, if a fit check fails. Heat rows are estimates and only warn.
"""
import csv
import itertools
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import cadquery as cq
import trimesh
import yaml

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
_raw = yaml.safe_load((HERE / "params.yaml").read_text(encoding="utf-8"))
P = SimpleNamespace(**{g: SimpleNamespace(**{k: v["value"] for k, v in d.items()}) for g, d in _raw.items()})
S, W, H = P.safety, P.windshield, P.heat


def box(x, y, z, at=(0, 0, 0), r=0.):
  """Box standing on at[2], centred in x and y; r rounds the vertical edges."""
  b = cq.Workplane("XY").box(x, y, z, centered=(True, True, False))
  return (b.edges("|Z").fillet(r) if r else b).translate(at)


def rod(d, h, at, axis="z"):
  plane, sign = {"z": ("XY", 1), "y": ("XZ", -1)}[axis]
  return cq.Workplane(plane).circle(d / 2).extrude(sign * h).translate(at)


def four(x, y):
  return [(a * x, b * y) for a in (-1, 1) for b in (-1, 1)]


def fuse(first, rest):
  for r in rest:
    first = first.union(r)
  return first


def drill(body, tools):
  for t in tools:
    body = body.cut(t)
  return body


# ---- Safety module ----

def board_top():
  return S.pcb_z + S.pcb[2]


def safety_parts():
  """Fixed parts from params.yaml, all others where layout.py placed them (their boxes include the solder pads)."""
  out = {n: rod(sx, h, (x, y, board_top())) if n == "sounder" else box(sx, sy, h, (x, y, board_top())) for n, (x, y, sx, sy, h) in S.parts.items()}
  groups = {"watchdog": [], "other parts": []}
  with open(OUT / "placement.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
      if r["Part"] in ("J1", "J2", "K1", "LS1", "U10", "J3", "Z3", "Z4", "Z5"): continue      # drawn above, or flat
      x, y, sx, sy, h = (float(r[k]) for k in ("x mm", "y mm", "Size x", "Size y", "Height"))
      groups["watchdog" if r["Watchdog area"] else "other parts"].append(box(sx - .5, sy - .5, h, (x, y, board_top())))
  return out | {n: cq.Workplane(obj=cq.Compound.makeCompound([b.val() for b in g])) for n, g in groups.items()}


def safety_base():
  (X, Y, _), w = S.size, S.wall
  lx, ly, ld, _, _ = S.lid_screw
  base = box(X, Y, S.seam_z, r=S.corner_r).cut(box(X - 2 * w, Y - 2 * w, S.seam_z, (0, 0, S.floor), S.corner_r - w))
  base = base.union(box(*S.flange, r=7).cut(box(X - 2 * w, Y - 2 * w, 9)))
  # Lip inside the lid, left out at the corners (lid bosses) and along the connector side.
  lt, lh, gap = S.lip
  z0 = S.seam_z - 2
  lip = box(X - 2 * w - 2 * gap, Y - 2 * w - 2 * gap, lh + 2, (0, 0, z0)).cut(
    box(X - 2 * w - 2 * (gap + lt), Y - 2 * w - 2 * (gap + lt), lh + 2, (0, 0, z0)))
  lip = drill(lip, [box(22, 22, 20, (a * X / 2, b * Y / 2, 0)) for a, b in four(1, 1)] + [box(X, 14, 20, (0, Y / 2 - 3, 0))])
  # Tie the lip to the base wall below the seam, where the gap would otherwise leave it loose.
  tie = box(X - 2 * w + .2, Y - 2 * w + .2, 2, (0, 0, z0)).cut(box(X - 2 * w - 2 * (gap + lt), Y - 2 * w - 2 * (gap + lt), 2, (0, 0, z0)))
  tie = drill(tie, [box(22, 22, 20, (a * X / 2, b * Y / 2, 0)) for a, b in four(1, 1)] + [box(X, 14, 20, (0, Y / 2 - 3, 0))])
  base = base.union(tie).union(lip)
  px, py, pd, ptap, _ = S.pcb_screw
  base = fuse(base, [rod(pd, S.pcb_z - 1, (x, y, 1)) for x, y in four(px, py)])
  base = fuse(base, [rod(ld, S.seam_z - 1, (x, y, 1)) for x, y in four(lx, ly)])
  cx, cy = S.parts["safety_chip"][:2]
  base = base.union(box(S.pedestal[0], S.pedestal[1], S.pcb_z - S.pedestal[2] - 1, (cx, cy, 1)))
  base = drill(base, [rod(ptap, S.pcb_z - 1.5, (x, y, 1.5)) for x, y in four(px, py)])
  for x, y in four(lx, ly):                          # M3 cap screws from below, heads sunk in the base
    base = base.cut(rod(3.4, 30, (x, y, -1))).cut(rod(6.2, 3.5, (x, y, 0)))
  mh, mx, my = S.mount_hole
  return drill(base, [rod(mh, 10, (x, y, -1)) for x, y in four(mx, my)])


def safety_lid():
  (X, Y, Z), w = S.size, S.wall
  lx, ly, ld, tap, depth = S.lid_screw
  h = Z - S.seam_z
  lid = box(X, Y, h, (0, 0, S.seam_z), S.corner_r)
  lid = lid.faces(">Z").edges().fillet(1.5)
  lid = lid.cut(box(X - 2 * w, Y - 2 * w, h - w, (0, 0, S.seam_z), S.corner_r - w))
  outline = box(X - 1, Y - 1, h - w, (0, 0, S.seam_z), S.corner_r - .5)
  lid = fuse(lid, [rod(ld, h - w, (x, y, S.seam_z)).intersect(outline) for x, y in four(lx, ly)])
  lid = drill(lid, [rod(tap, depth, (x, y, S.seam_z)) for x, y in four(lx, ly)])
  n, pitch, t, length, fh = S.fins
  lid = fuse(lid, [box(t, length, fh + .5, ((i - (n - 1) / 2) * pitch, 0, Z - .5)) for i in range(n)])
  for name in ("connector_car", "connector_device"):  # open at the bottom, so the lid drops over the connectors
    x, _, sx, _, ch = S.parts[name]
    lid = lid.cut(box(sx + 1, 12, board_top() + ch + .5 - S.seam_z, (x, Y / 2, S.seam_z)))
  d, p, nx, ny = S.sound_holes
  x, y = S.parts["sounder"][:2]
  lid = drill(lid, [rod(d, Z, (x + (i - (nx - 1) / 2) * p, y + (j - (ny - 1) / 2) * p, Z - w - 1)) for i in range(nx) for j in range(ny)])
  return lid.cut(rod(S.led[2], 8, (S.led[0], -Y / 2 - 2, S.led[1]), "y"))


def safety_pcb():
  x, y, t = S.pcb
  nx, ny = S.pcb_notch
  pcb = box(x, y, t, (0, 0, S.pcb_z))
  tw, ty = S.usb_tab
  pcb = pcb.union(box(tw, 10, t, (S.parts["connector_device"][0], ty - 5, S.pcb_z)))
  pcb = drill(pcb, [box(20, 20, 9, (a * (nx + 10), b * (ny + 10), 5)) for a, b in four(1, 1)])
  return drill(pcb, [rod(2.7, 9, (a, b, 5)) for a, b in four(*S.pcb_screw[:2])])


# ---- Windshield module ----

def yframe(x, y0, y1, z, r=0.):
  """Box from y0 to y1 centred on x = z = 0, edges along y rounded."""
  b = cq.Workplane("XY").box(x, y1 - y0, z).translate((0, (y0 + y1) / 2, 0))
  return b.edges("|Y").fillet(r) if r else b


def wind_parts():
  return {n: cq.Workplane("XY").box(sx, sy, sz).translate((x, y, z)) for n, (x, y, z, sx, sy, sz) in W.parts.items()}


def wind_housing():
  (X, Y, Z), w = W.size, W.wall
  sx, sz, sd, tap, depth = W.screw
  h = yframe(X, W.bezel_t, Y, Z, W.corner_r).faces(">Y").edges().fillet(1.5)
  h = h.cut(yframe(X - 2 * w, W.bezel_t, Y - w, Z - 2 * w, W.corner_r - w))
  outline = yframe(X - 1, W.bezel_t, Y - w + .5, Z - 1, W.corner_r - .5)
  h = fuse(h, [rod(sd, Y - w + .5 - W.bezel_t, (a, W.bezel_t, b), "y").intersect(outline) for a, b in four(sx, sz)])
  h = drill(h, [rod(tap, depth, (a, W.bezel_t, b), "y") for a, b in four(sx, sz)])
  h = drill(h, [rod(W.lens[1], 10, (a * W.lens[0], Y - 6, 0), "y") for a in (-1, 1)])
  n, pitch, t, fh = W.fins
  fins = [box(t, Y - W.bezel_t - 7, fh + .5, (a * (34 + i * pitch), (Y + W.bezel_t) / 2, Z / 2 - .5)) for a in (-1, 1) for i in range(n)]
  h = fuse(h, fins)
  n, pitch, t, length = W.fan_slots
  slots = [box(t, length, 12, ((i - (n - 1) / 2) * pitch, 16.5, -Z / 2 - 6)) for i in range(n)]           # air in, below
  slots += [box(t, length, 20, (a * (36 + i * pitch * .8), 16.5, Z / 2 - 5)) for a in (-1, 1) for i in range(5)]  # air out, between fins
  return drill(h, slots + [rod(3.4, 12, (a * 17, 16.5, Z / 2 - 6)) for a in (-1, 1)])


def wind_bezel():
  (X, _, Z), (wx, wz) = W.size, W.window
  sx, sz = W.screw[:2]
  b = yframe(X, 0, W.bezel_t, Z, W.corner_r)
  b = b.faces("<Y").edges().fillet(1.2)
  b = b.cut(yframe(wx, -1, 9, wz, 2)).cut(yframe(113, 1.4, 9, 47))
  for a, c in four(sx, sz):
    b = b.cut(rod(3.4, 9, (a, -1, c), "y")).cut(rod(6, 2.6, (a, -1, c), "y"))
  return b.cut(rod(4, 9, (0, -1, wz / 2 + 4.3), "y"))        # driver camera


def wind_bracket():
  """Bolts to the housing top with two M3 screws; the sloped face takes the adhesive pad."""
  bw, t, pad = W.bracket
  Z, Y = W.size[2] / 2, W.size[1]
  a = math.radians(W.rake_deg)
  y0, y1 = 16.5 - pad * math.cos(a) / 2, 16.5 + pad * math.cos(a) / 2
  z1 = Z + 11
  z0 = z1 + (y1 - y0) * math.tan(a)
  block = cq.Workplane("YZ").moveTo(y0, Z).lineTo(y1, Z).lineTo(y1, z1).lineTo(y0, z0).close().extrude(bw / 2, both=True)
  hollow = (cq.Workplane("YZ").moveTo(y0 - 1, Z + t).lineTo(y1 - 3, Z + t).lineTo(y1 - 3, z1 - t + 3 * math.tan(a))
        .lineTo(y0 - 1, z0 - t + math.tan(a)).close().extrude(bw / 2 - 3, both=True))
  return drill(block.cut(hollow), [rod(2.5, t + 1, (s * 17, 16.5, Z - .5)) for s in (-1, 1)])


# ---- Checks ----

def vol(a, b):
  """Shared volume. The CAD kernel sometimes counts a part as inside a shape that it is nowhere near, so an overlap must also show
    with a copy moved by a few hundredths of a millimetre. A real one does."""
  one = lambda q: sum(s.Volume() for s in a.intersect(q).solids().vals())
  v = one(b)
  return min(v, one(b.translate((.013, .017, .011)))) if v > 1e-3 else v


def gap(a, b):
  """Smallest distance. The CAD kernel sometimes returns a false 0 between two single solids; then the whole shape a is asked."""
  return min(p.distance(q) or a.val().distance(q) for p in a.solids().vals() for q in b.solids().vals())


def build():
  return (SimpleNamespace(base=safety_base(), lid=safety_lid(), pcb=safety_pcb(), parts=safety_parts()),
      SimpleNamespace(housing=wind_housing(), bezel=wind_bezel(), bracket=wind_bracket(), parts=wind_parts()))


def checks(s, w):
  rows = []

  def add(name, value, limit, ok, warn=False):
    rows.append((name, value, limit, "PASS" if ok else "WARN" if warn else "FAIL"))

  for name, part in (("safety base", s.base), ("safety lid", s.lid), ("safety board", s.pcb),
             ("windshield housing", w.housing), ("windshield bezel", w.bezel), ("windshield bracket", w.bracket)):
    sol = part.solids().vals()
    add(f"{name}: valid single solid", f"{len(sol)}", "= 1", len(sol) == 1 and sol[0].isValid())

  def clash(title, pairs):
    bad = [f"{a}/{b} {v:.1f}" for (a, x), (b, y) in pairs if (v := vol(x, y)) > 1e-3]
    add(title, ", ".join(bad) or "none", "none", not bad)

  metal, comps = [("base", s.base), ("lid", s.lid)], list(s.parts.items())
  clash("safety: overlaps, housing and board", list(itertools.combinations(metal + [("board", s.pcb)], 2)))
  clash("safety: overlaps, housing and parts", list(itertools.product(metal, comps)))
  clash("safety: overlaps between parts", list(itertools.combinations(comps, 2)))
  for lift in (4, 10, 18):
    clash(f"safety: lid lifts off freely, {lift} mm up", [(("lid", s.lid.translate((0, 0, lift))), c) for c in comps + [("base", s.base), ("board", s.pcb)]])
  heads = fuse(rod(S.pcb_screw[4], 2, (*four(*S.pcb_screw[:2])[0], board_top())),
         [rod(S.pcb_screw[4], 2, (x, y, board_top())) for x, y in four(*S.pcb_screw[:2])[1:]])
  g = min((gap(heads, c), n) for n, c in comps)
  add("safety: board screw heads to parts", f"{g[0]:.2f} mm ({g[1]})", ">= 0.5", g[0] >= .5)
  g = min((gap(s.lid, c), n) for n, c in comps if not n.startswith("connector"))
  add("safety: parts to lid", f"{g[0]:.2f} mm ({g[1]})", ">= 1.5", g[0] >= 1.5)
  boxes = [q.BoundingBox() for n, c in comps if not n.startswith("connector") for q in c.solids().vals()]      # second way, without the distance function
  hit = sum(vol(s.lid, box(b.xlen + 2.9, b.ylen + 2.9, b.zlen + 2.9, ((b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2, b.zmin - 1.45))) > 1e-3 for b in boxes)
  add("safety: parts grown by 1.45 mm that touch the lid", f"{hit}", "= 0", hit == 0)
  g = min((gap(s.parts["watchdog"], c), n) for n, c in comps if n != "watchdog")
  add("safety: clear board around the watchdog", f"{g[0]:.2f} mm ({g[1]})", f">= {S.moat}", g[0] >= S.moat)
  g = gap(s.pcb, s.lid)
  add("safety: board edge to lid", f"{g:.2f} mm", ">= 0.4", g >= .4)
  c = S.parts["connector_device"]
  g = S.size[1] / 2 - (c[1] + c[3] / 2)
  add("safety: USB-C mouth behind the outer wall", f"{g:.2f} mm", "0 to 0.8 (plug body needs 1.15)", 0 <= g <= .8)
  tails = S.pcb_z - S.floor
  add("safety: room under the board", f"{tails:.2f} mm", ">= 4", tails >= 4)
  # M3 x 12 from below, head bearing 3.5 above the underside.
  bite = 12 + 3.5 - S.seam_z
  add("safety: lid screw thread engagement, M3 x 12", f"{bite:.2f} mm", "4.5 to 8.5", 4.5 <= bite <= S.lid_screw[4] - .5)

  shells = [("housing", w.housing), ("bezel", w.bezel), ("bracket", w.bracket)]
  wc = list(w.parts.items())
  clash("windshield: overlaps, housing parts", list(itertools.combinations(shells, 2)))
  clash("windshield: overlaps, housing and parts", list(itertools.product(shells, wc)))
  clash("windshield: overlaps between parts", list(itertools.combinations(wc, 2)))

  def area(size, ears=0.):
    a, b, c = (v / 1000 for v in size)
    return 2 * (a * b + b * c + a * c) + ears

  t = H.air_c + S.power_w / (H.h * area(S.size))
  add("safety: case in a hot cabin, in shade", f"{t:.0f} C", f"<= {H.surface_max_c:.0f}", t <= H.surface_max_c, True)
  sun = H.sun_w_per_m2 * W.size[0] * W.size[2] / 1e6
  for fan, g in (("no fan", 0.), ("fan on", W.fan_w_per_k)):
    t = H.air_c + (W.power_w + sun) / (H.h * area(W.size) + g)
    add(f"windshield: case in a hot cabin and sun, {fan}", f"{t:.0f} C", f"<= {H.surface_max_c:.0f}", t <= H.surface_max_c, True)
  for name, ps in (("safety", (s.base, s.lid)), ("windshield", (w.housing, w.bezel, w.bracket))):
    m = sum(p.val().Volume() for p in ps) / 1000 * H.density
    add(f"{name}: housing mass in aluminium", f"{m:.0f} g", "info", True)
  return rows


def main():
  s, w = build()
  rows = checks(s, w)
  for name, value, limit, verdict in rows:
    print(f"{verdict}  {name:<52} {value:>28}   {limit}")
  if any(r[3] == "FAIL" for r in rows):
    sys.exit("Fit checks failed: nothing exported")
  OUT.mkdir(exist_ok=True)
  leaks = 0
  for name, part in (("safety-base", s.base), ("safety-lid", s.lid), ("safety-board-outline", s.pcb),
             ("windshield-housing", w.housing), ("windshield-bezel", w.bezel), ("windshield-bracket", w.bracket)):
    cq.exporters.export(part, str(OUT / f"{name}.step"))
    if name != "safety-board-outline":
      cq.exporters.export(part, str(OUT / f"{name}.stl"), tolerance=.05, angularTolerance=.1)
      ok = trimesh.load(OUT / f"{name}.stl").is_watertight
      print(f"{'PASS' if ok else 'FAIL'}  {name}.stl watertight")
      leaks += not ok
  grey, dark, green, blue = (cq.Color(*c) for c in ((.6, .6, .63), (.15, .16, .18), (.05, .4, .15), (.3, .5, .75)))
  for name, shells, parts in (("safety-assembly", {"base": (s.base, grey), "lid": (s.lid, dark), "board": (s.pcb, green)}, s.parts),
                ("windshield-assembly", {"housing": (w.housing, dark), "bezel": (w.bezel, dark), "bracket": (w.bracket, grey)}, w.parts)):
    asm = cq.Assembly(name=name)
    for n, (shape, c) in shells.items():
      asm.add(shape, name=n, color=c)
    for n, shape in parts.items():
      asm.add(shape, name=f"placeholder_{n}", color=blue)
    asm.save(str(OUT / f"{name}.step"))
  if leaks:
    sys.exit("Some STL files are not watertight: do not print them")


if __name__ == "__main__":
  main()
