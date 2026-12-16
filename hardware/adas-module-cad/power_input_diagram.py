"""Draws out/power-input-circuit.png"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
f, a = plt.subplots(figsize=(12.5, 5.4)); a.set_xlim(0, 125); a.set_ylim(0, 54); a.axis("off"); K = "#1f2937"
def box(x, y, w, h, t, c="#eef2ff"):
  a.add_patch(plt.Rectangle((x, y), w, h, fc=c, ec=K, lw=1.6)); a.text(x + w/2, y + h/2, t, ha="center", va="center", fontsize=10, color=K)
def line(*p): a.plot(*zip(*p), c=K, lw=2, solid_capstyle="round", zorder=0)
a.text(0, 51, "12 V input: one fuse, one surge diode, two separate branches", fontsize=15, weight="bold", color=K)
line((14, 27), (44, 27)); line((44, 38), (44, 16)); line((44, 38), (114, 38)); line((44, 16), (114, 16)); line((34, 27), (34, 12))
for x, y in ((34, 27), (44, 27), (66, 38), (66, 16)): a.plot(x, y, "o", c=K, ms=6)
line((66, 38), (66, 32)); line((66, 16), (66, 10))
box(0, 22, 14, 10, "Ignition line\n(shared with\nthe camera)"); box(18, 23.5, 11, 7, "F1 fuse\n3 A", "#fef3c7")
box(27, 5, 14, 8, "Z1 surge diode\nSM6T39CAY", "#fee2e2")
for y, n in ((38, "D1"), (16, "D2")): box(48, y-3.5, 13, 7, f"{n} Schottky\n100 V", "#fee2e2")
box(61, 26, 10, 6, "C1 47 uF"); box(61, 4, 10, 6, "C2 10 uF")
box(76, 33, 17, 10, "U1 converter\nLMR36506-Q1\n5 V", "#ecfdf5"); box(99, 33, 25, 10, "Safety chip, CAN,\nrelay, detectors\n(through the cut-off,\nsee WATCHDOG.md)", "#ecfdf5")
box(76, 10, 17, 12, "U2 switch\nLM74502-Q1\noff above 20 V\nand below 7 V"); box(96, 12.5, 8, 7, "F2\nfuse", "#fef3c7"); box(107, 11, 17, 10, "Windshield\nmodule")
line((111, 33), (111, 28), (84.5, 28), (84.5, 22)); a.text(86, 29, "safety chip can switch it off", fontsize=9, color=K)
f.savefig("out/power-input-circuit.png", dpi=110, bbox_inches="tight", facecolor="white")
