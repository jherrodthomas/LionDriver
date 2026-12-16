"""Draws out/watchdog-circuit.png"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
f, a = plt.subplots(figsize=(13.5, 7)); a.set_xlim(0, 135); a.set_ylim(0, 70); a.axis("off"); K = "#1f2937"; R = "#b91c1c"
def box(x, y, w, h, t, c="#eef2ff"):
  a.add_patch(plt.Rectangle((x, y), w, h, fc=c, ec=K, lw=1.6)); a.text(x + w/2, y + h/2, t, ha="center", va="center", fontsize=10, color=K)
def line(*p, c=K): a.plot(*zip(*p), c=c, lw=2, solid_capstyle="round", zorder=0)
def to(*p, c=R):
  line(*p[:-1], c=c); a.annotate("", p[-1], p[-2], arrowprops=dict(arrowstyle="-|>", color=c, lw=2), zorder=1)
def note(x, y, t, c=K): a.text(x, y, t, fontsize=9, color=c, va="center")
a.text(0, 67.5, "Independent watchdog with 5 V cut-off", fontsize=15, weight="bold", color=K)
note(60, 67.5, "black: power, red: signals that open Q2 or release the relay"); G, S, B = "#ecfdf5", "#fee2e2", "#eef2ff"
line((11, 56), (104, 56)); line((5.5, 52), (5.5, 9), (12, 9)); line((5.5, 32), (19, 32)); line((36, 56), (36, 60.5), (39, 60.5)); line((40, 56), (40, 47))
box(0, 52, 11, 8, "C1\n12 V"); box(16, 52, 15, 8, "U1\n5 V converter", G); box(39, 58, 15, 5, "Z2 surge diode", S)
box(55, 52, 10, 8, "Q2\nswitch", "#fef3c7"); box(70, 52, 10, 8, "LF\ncoil", "#fef3c7"); box(104, 50, 29, 12, "Protected 5 V\nCAN, detectors,\nsafety chip supply, relay", G)
box(34, 38, 22, 9, "U3  fast trip\n5.11 to 5.96 V, 1 us"); to((56, 42.5), (60, 42.5), (60, 52))
box(18, 27, 24, 10, "U4  precise trip, latches\n5.35 to 5.48 V, 0.1 ms\nself-test"); to((41, 32), (45, 32), (45, 38))
line((34, 56), (34, 50), (30, 50), (30, 37))
box(12, 4, 17, 10, "W2 own supply\n5 V"); line((29, 9), (38, 9))
box(38, 2, 30, 15, "W1  watchdog, own clock\nsignal every 10 ms\n5 V below 4.61 to 4.69 V: trip\n5 V above 5.31 to 5.39 V: trip")
line((86, 56), (86, 26), (53, 26), (53, 17)); note(54, 28, "measures the protected 5 V")
box(78, 4, 14, 11, "W3 latch\nstays off until\nre-armed"); to((85, 15), (85, 19)); note(77, 20.5, "CAN: listen only", R); to((68, 9.5), (78, 9.5))
box(100, 33, 14, 8, "Q3 switch\nrelay +", "#fef3c7"); to((92, 9.5), (96, 9.5), (96, 37), (100, 37))
line((107, 50), (107, 41)); line((107, 33), (107, 29)); box(100, 22, 14, 7, "Relay coil", G); line((107, 22), (107, 18)); box(100, 10, 14, 8, "Q4 switch\nrelay -", "#fef3c7"); line((107, 10), (107, 6)); note(104, 4, "ground")
box(119, 10, 14, 8, "Safety chip"); line((126, 50), (126, 18)); to((119, 14), (114, 14))
to((126, 10), (126, 0.5), (34, 0.5), (34, 5), (38, 5)); note(72, 1.9, "10 ms signal", R)
f.savefig("out/watchdog-circuit.png", dpi=110, bbox_inches="tight", facecolor="white")
