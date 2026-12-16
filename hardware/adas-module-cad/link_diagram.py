"""Draws out/link-circuit.png"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
f, a = plt.subplots(figsize=(13.5, 5.6)); a.set_xlim(0, 135); a.set_ylim(0, 56); a.axis("off"); K = "#1f2937"; R = "#b91c1c"; G, S, Y, B = "#ecfdf5", "#fee2e2", "#fef3c7", "#eef2ff"
def box(x, y, w, h, t, c=B):
  a.add_patch(plt.Rectangle((x, y), w, h, fc=c, ec=K, lw=1.6)); a.text(x + w/2, y + h/2, t, ha="center", va="center", fontsize=10, color=K)
def line(*p, c=K): a.plot(*zip(*p), c=c, lw=2, solid_capstyle="round", zorder=0)
a.text(0, 53, "Link between the two modules: one cable, two CAN wires, 12 V and ground", fontsize=15, weight="bold", color=K)
a.add_patch(plt.Rectangle((0, 1), 60, 47, fill=False, ec="#94a3b8", lw=1.4, ls="--")); a.text(1.5, 45, "Safety module", fontsize=11, color=K)
a.add_patch(plt.Rectangle((88, 1), 47, 47, fill=False, ec="#94a3b8", lw=1.4, ls="--")); a.text(133.5, 45, "Windshield module", fontsize=11, color=K, ha="right")
for y, x in ((34, 125), (21, 95), (8, 125)): line((10, y), (x, y))
box(3, 29, 14, 10, "Safety chip\nCAN FD", G); box(21, 29, 15, 10, "Transceiver\nTCAN1051HG"); box(40, 35.5, 14, 6, "120 ohm +\nsurge diode", S); line((47, 35.5), (47, 34))
box(3, 3, 14, 10, "12 V branch", G); box(21, 3, 15, 10, "U2 + Q1\nswitch", Y); box(40, 4.5, 11, 7, "F2 fuse", Y)
box(3, 16, 14, 10, "Safety chip\nmeasures", G); box(40, 17.5, 14, 7, "10k to 5 V"); line((28.5, 21), (28.5, 13)); a.text(29.5, 15, "on only if 10k is found", fontsize=9, color=K, va="center")
for y, t in ((34, "link, 5 Mbit/s"), (21, "plug check"), (8, "12 V, ground")): a.text(74, y + 1.2, t, ha="center", fontsize=10, color=K)
box(92, 29, 15, 10, "Transceiver\nTCAN1051HG"); box(113, 29, 18, 10, "Computer\nCAN FD", G); line((99.5, 39), (99.5, 41)); box(92, 40.8, 15, 5.5, "120 ohm, diode", S)
box(92, 17, 15, 8, "10k to\nground"); box(113, 3, 18, 10, "Supply", G)
f.savefig("out/link-circuit.png", dpi=110, bbox_inches="tight", facecolor="white")
