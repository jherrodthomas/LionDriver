"""Pictures of the CAD. Uses the renderer in ../adas-module-concept/mockups.py (needs mitsuba, trimesh, pillow).

    python render.py [--spp N] [--width W]
"""
import argparse
import sys
from pathlib import Path

import cadquery as cq

import adas_modules as m

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "adas-module-concept"))
import mockups as k  # noqa: E402

k.OUT = m.OUT
LOOK = {"connector_car": "black", "connector_device": "black", "relay": "relay", "safety_chip": "chip", "watchdog": "gold",
    "other parts": "alu", "sounder": "black", "display": "black", "board": "pcb", "ai_chip": "chip",
    "camera_tele": "lens", "camera_wide": "lens", "blower": "trim"}


def up(shape, dz=0, dy=0):
  return shape.translate((0, dy, dz))


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("--spp", type=int, default=220)
  ap.add_argument("--width", type=int, default=1600)
  a = ap.parse_args()
  s, w = m.build()
  top = m.S.size[2]

  sc = k.studio()
  sc.add([(s.base, "alu"), (up(s.pcb, 34), "pcb"), (up(s.lid, 78), "shell")] +
       [(up(p, 34), LOOK.get(n, "chip")) for n, p in s.parts.items()], (0, 0, 0), 20)
  pt = lambda x, y, z: k.at((x, y, z), (0, 0, 0), 20)         # noqa: E731
  sc.render("picture-1-safety-exploded", (-60, -500, 330), (0, 0, 58), 33, a, [
    ("Sound holes in the lid", pt(-24, -10, 78 + top), (.16, .14)), ("Alarm sounder", pt(-24, -14, 54), (.10, .58)), ("One relay, both CAN wires", pt(-27, 12, 46), (.12, .42)),
    ("Independent watchdog, kept apart", pt(38.5, -17.5, 46), (.83, .60)), ("Safety chip", pt(6, -10, 45), (.80, .82)),
    ("Heat pad under the safety chip", pt(4, -10, 6), (.34, .93)), ("Mounting ear", pt(-70, 0, 4), (.10, .78))],
    "Safety module, exploded")

  sc = k.studio()
  cut = cq.Workplane("XY").box(400, 200, 200).translate((0, -100 + 1.5, 0))
  front = lambda q: q.cut(cut)                                # noqa: E731
  items = [(s.base, "alu"), (s.lid, "shell"), (s.pcb, "pcb")] + [(p, LOOK.get(n, "chip")) for n, p in s.parts.items()]
  sc.add([(q, c) for q, c in ((front(q), c) for q, c in items) if q.solids().vals()], (0, 0, 0))
  sc.render("picture-2-safety-section", (40, -330, 85), (0, 0, 14), 28, a, [
    ("Relay, 5.65 mm tall", (-27, 8.5, 12), (.26, .12)), ("Board", (48, 1.5, 8.2), (.88, .84)),
    ("Car harness connector", (-21, 23, 15.5), (.60, .10))], "Safety module, cut open")

  sc = k.studio()
  z = 45
  sc.add([(up(w.bezel, z, -62), "shell"), (up(w.parts["display"], z, -44), "black"), (up(w.parts["board"], z, -24), "pcb"),
      (up(w.parts["ai_chip"], z, -24), "chip")] + [(up(w.parts[n], z, 4), c) for n, c in (("camera_tele", "black"), ("camera_wide", "black"), ("blower", "trim"))] +
       [(up(w.housing, z, 46), "shell"), (up(w.bracket, z + 26, 46), "alu")], (0, 0, 0), 222)
  pt = lambda x, y, zz: k.at((x, y, zz + z), (0, 0, 0), 222)  # noqa: E731
  sc.render("picture-3-windshield-exploded", (-90, -560, 290), (0, 0, 48), 38, a, [
    ("Windshield bracket", pt(0, 62, 75), (.14, .14)), ("Housing with fins and air slots", pt(50, 74, -15), (.17, .90)),
    ("Cameras and blower (placeholders)", pt(-35, 20, 11), (.62, .12)), ("AI board (placeholder)", pt(-50, -17, 20), (.86, .26)),
    ("Display (placeholder)", pt(45, -43, -18), (.12, .74)), ("Bezel", pt(62, -60, 5), (.10, .36))], "Windshield module, exploded")


if __name__ == "__main__":
  main()
