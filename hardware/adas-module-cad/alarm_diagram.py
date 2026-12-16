"""Draws out/alarm-circuit.png"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
f, a = plt.subplots(figsize=(13.5, 5.8)); a.set_xlim(0, 135); a.set_ylim(0, 58); a.axis("off"); K = "#1f2937"; R = "#b91c1c"; G, S, Y, B = "#ecfdf5", "#fee2e2", "#fef3c7", "#eef2ff"
def box(x, y, w, h, t, c=B):
  a.add_patch(plt.Rectangle((x, y), w, h, fc=c, ec=K, lw=1.6)); a.text(x + w/2, y + h/2, t, ha="center", va="center", fontsize=10, color=K)
def line(*p, c=K): a.plot(*zip(*p), c=c, lw=2, solid_capstyle="round", zorder=0)
def to(*p, c=R):
  line(*p[:-1], c=c); a.annotate("", p[-1], p[-2], arrowprops=dict(arrowstyle="-|>", color=c, lw=2), zorder=1)
def note(x, y, t, c=K): a.text(x, y, t, fontsize=9.5, color=c, va="center")
a.text(0, 55, "Alarm that does not need the safety chip", fontsize=15, weight="bold", color=K); note(66, 55, "black: power, red: signals")
line((14, 43), (133, 43)); box(0, 38, 14, 10, "C1\n12 V side", G); box(80, 38, 17, 10, "W4  switch and\n12 V limiter", Y); box(108, 37, 15, 12, "Sounder\n90 dB at 30 cm", S)
line((133, 43), (133, 30)); box(122, 22, 13, 8, "10 ohm\nto ground"); to((122, 26), (112, 26)); note(98, 26, "current, to the", R); note(98, 23.5, "safety chip", R)
box(0, 14, 16, 18, "Safety chip\n(5 V, may\nbe dead)"); box(32, 23, 22, 9, "88 uF capacitor\nremembers \"engaged\"", G); box(62, 23, 12, 9, "or", "white")
to((16, 29), (32, 29)); note(17.5, 31, "arm", R); to((16, 25.5), (32, 25.5)); note(17.5, 23.6, "disarm", R); to((54, 27.5), (62, 27.5)); to((74, 27.5), (88.5, 27.5), (88.5, 38))
to((16, 17), (68, 17), (68, 23)); note(20, 18.8, "sound (own alarms)", R)
box(32, 2, 22, 9, "W3 latch, own 5 V\n\"relay allowed\"", G); to((54, 6.5), (58, 6.5), (58, 27.5)); note(60, 8, "relay allowed: holds the capacitor's path down, silent", R); note(60, 5, "tripped, or without power: lets go, sounder on", R)
f.savefig("out/alarm-circuit.png", dpi=110, bbox_inches="tight", facecolor="white")
