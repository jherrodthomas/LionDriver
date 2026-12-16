"""Draws out/relay-check-circuit.png. Needs matplotlib."""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
f, a = plt.subplots(figsize=(13, 7.4)); a.set(xlim=(0, 130), ylim=(0, 74)); a.axis("off")
INK, RED, BLUE = "#1f2937", "#b45309", "#1d4ed8"
def line(*p, c=INK, w=2): a.plot([q[0] for q in p], [q[1] for q in p], color=c, lw=w, solid_capstyle="round")
def dot(x, y, c=INK): a.plot(x, y, "o", color=c, ms=6)
def box(x, y, w, h, t, c="#eef2ff", e=INK): a.add_patch(plt.Rectangle((x, y), w, h, fc=c, ec=e, lw=1.6)); a.text(x+w/2, y+h/2, t, ha="center", va="center", fontsize=10.5, color=INK)
def txt(x, y, t, c=INK, s=10, ha="center"): a.text(x, y, t, ha=ha, va="center", fontsize=s, color=c)
a.text(1, 71, "Relay check: measure the voltage across each stock-path contact", fontsize=15, weight="bold", color=INK)
txt(1, 67.5, "Drawn with the relay off: camera joined to car", s=11, ha="left")
box(1, 40, 15, 22, "Camera\n(CAN2)"); box(114, 40, 15, 22, "Car\n(CAN0)")
for y, n, com in ((57, "CAN high", "cam"), (45, "CAN low", "car")):
  line((16, y), (57, y)); line((73, y), (114, y)); txt(24, y+1.8, n); txt(106, y+1.8, n)
  if com == "cam": line((57, y), (72.5, y+.5), w=3.5); dot(57, y); dot(73, y); txt(56, y+2, "COM"); txt(77, y+2, "NC"); no = (73, y-4.5)
  else: line((73, y), (57.5, y+.5), w=3.5); dot(57, y); dot(73, y); txt(76.5, y+2, "COM"); txt(54, y+2, "NC"); no = (57, y-4.5)
  dot(*no)
  if com == "cam": txt(69, no[1]-2, "NO: 60 ohm to\ncamera CAN low", s=8.5, ha="right")
  else: txt(60, no[1], "NO: no resistor\nin use", s=8.5, ha="left")
a.add_patch(plt.Rectangle((50, 38), 31, 24, fill=False, ec=INK, ls="--", lw=1.4)); txt(65.5, 63.5, "Relay, TE IM03GR", s=11)
for xl, xr, y, n, cx in ((30, 100, 57, "high", 15), (36, 94, 45, "low", 69)):
  c = RED if n == "high" else BLUE
  by = 33 if n == "high" else 29
  for x in (xl, xr): dot(x, y, c); line((x, y), (x, by), c=c, w=1.6)
  l, r = cx+14, cx+32
  line((xl, by), (l, by), (l, 24), c=c, w=1.6) ; line((xr, by), (r, by), (r, 24), c=c, w=1.6)
  box(cx+5, 15, 36, 9, f"CAN {n}: 0.1 % dividers, then\nTI TLV9022-Q1 (own chip)\nmore than 0.2 V across?", "#fff7ed" if n == "high" else "#eff6ff", c)
  line((cx+23, 15), (cx+23, 10), c=c, w=1.6)
box(20, 1, 90, 9, "Safety chip: adds up open time and talking time, judged every 10 ms against\nthe relay command. 3 wrong results in a row = latched relay fault", "#ecfdf5")
Path("out").mkdir(exist_ok=True); f.savefig("out/relay-check-circuit.png", dpi=110, bbox_inches="tight", facecolor="white")
