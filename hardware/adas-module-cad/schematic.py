"""Draws the complete safety module from circuit.py: out/schematic.pdf, out/schematic-*.png, out/parts-list.csv, out/connections.csv

    python schematic.py            (needs matplotlib)

Every line and name is taken from circuit.py. Nothing is drawn by hand, so drawing and checks cannot differ.
"""
import csv
from collections import defaultdict
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from circuit import PARTS, SECTIONS, NC, nets

INK, WIRE, NET, REF, FILL = "#1f2937", "#15803d", "#1d4ed8", "#7c2d12", "#fffbeb"
POWER = {"V5", "AON", "VS", "VW", "V5_UP", "VIN_F", "V25", "V11"}
LEFT = set("VCC VDD VS VIN IN VDD_HV_A VDD_HV_B VREFH V15 EN SENSE CLK D CLR_N PRE_N TXD S OV IN1- IN1+ IN2+ IN2- G WDI SET0 SET1 BIST_EN MODE coil+ COM".split()) | {"coil +", "coil -"}
CHIP_RIGHT = set("CAN0_TX CAN0_RX CAN1_TX CAN1_RX CAN2_TX CAN2_RX LINK_TX LINK_RX RELAY_ON LATCH_SET LATCH_RB WDI T_OV T_BIST BIST_N OPEN_H_N OPEN_L_N WIND_SET WIND_CLR LED".split())
P, CH, ST, SYM, NODE = 6.6, 1.42, 3, 9, 2.5                        # row pitch, letter width, lead, symbol length, space after a node
NETS = nets()
PAGES = {n: sorted({PARTS[p[0]].sec for p in v}) for n, v in NETS.items()}


def short(v): return v.split(" (")[0] if len(v) > 26 else v
def width(t): return len(t) * CH


def label(net, page):
  other = [str(x + 1) for x in PAGES[net] if x != page]
  return net if net in POWER or net == "GND" or not other else f"{net}  [p. {', '.join(other)}]"


class Tree:
  """A net with the two-pin parts that hang on it. Rows grow downwards."""
  def __init__(s, net, page, left, skip=None):
    s.net, s.page, s.kids, power = net, page, [], net in POWER
    if net == "GND": return
    groups = defaultdict(list)
    for ref in sorted({r for r, *_ in NETS[net]}, key=lambda r: (r[0] != "R", len(r), r)):
      p = PARTS[ref]
      if p.kind not in "RCDLFZY" or p.sec != page or ref not in left: continue
      (a, b) = (p.pins["1"][1], p.pins["2"][1]); far = b if a == net else a
      if power and far not in POWER | {"GND"}: continue
      groups[p.kind, p.value, far, a == net].append(ref)
    for g in groups.values(): left.difference_update(g)
    for (kind, value, far, fwd), refs in groups.items():
      s.kids.append((kind, value, refs, fwd, Tree(far, page, left) if far not in POWER else Tree("GND", page, left) if far == "GND" else Leaf(far, page)))
  def rows(s): return max(1, sum(k[4].rows() for k in s.kids))


class Leaf:
  def __init__(s, net, page): s.net, s.page, s.kids = net, page, []
  def rows(s): return 1


def names(refs):
  n = [int(r[1:]) for r in refs]
  return refs[0] if len(refs) == 1 else f"{refs[0]}-{refs[-1]}" if len(n) > 2 and n[-1] - n[0] == len(n) - 1 else ", ".join(refs)
def text(kind, value, refs): return f"{names(refs)}  {'' if len(refs) == 1 else f'{len(refs)} x '}{short(value)}"


def span(t):
  """Width of a tree from its start."""
  if t.net == "GND": return 5
  w = width(label(t.net, t.page)) + 3
  return w if not t.kids else w + NODE + max(max(width(text(*k[:3])) + 3, SYM + 4) + span(k[4]) for k in t.kids)


def line(ax, *pts, c=WIRE, w=1.1): ax.plot([p[0] for p in pts], [p[1] for p in pts], c=c, lw=w, solid_capstyle="round", zorder=2)
def put(ax, x, y, t, c=INK, s=6.6, ha="center", va="bottom", **k): ax.text(x, y, t, color=c, fontsize=s * ax.k, ha=ha, va=va, zorder=4, **k)


def symbol(ax, kind, x0, x1, y, fwd, d):
  """Two-pin symbol between x0 and x1 (x1 may be left of x0). fwd: pin 1 is at x0."""
  m, h = (x0 + x1) / 2, SYM / 2 * d
  a, b = (m - h * .62, m + h * .62)
  if kind in "RLF":
    line(ax, (x0, y), (a, y)); line(ax, (b, y), (x1, y))
    if kind == "L":
      from matplotlib.patches import Arc
      for i in range(4): ax.add_patch(Arc((min(a, b) + abs(b - a) * (i + .5) / 4, y), abs(b - a) / 4, 2.4, theta1=0, theta2=180, ec=INK, lw=1.2, zorder=3))
    else:
      ax.add_patch(plt.Rectangle((min(a, b), y - .9), abs(b - a), 1.8, fc=FILL, ec=INK, lw=1.1, zorder=3))
      if kind == "F": line(ax, (a, y), (b, y), c=INK)
  elif kind in "CY":
    g = .55 * d if kind == "C" else 1.3 * d
    line(ax, (x0, y), (m - g, y)); line(ax, (m + g, y), (x1, y))
    for x in (m - g, m + g): line(ax, (x, y - 1.6), (x, y + 1.6), c=INK, w=1.6)
    if kind == "Y": ax.add_patch(plt.Rectangle((m - .7, y - 1.5), 1.4, 3, fc=FILL, ec=INK, lw=1.1, zorder=3))
  else:
    q = d if fwd else -d                                         # triangle points to the cathode
    line(ax, (x0, y), (x1, y))
    ax.add_patch(plt.Polygon([(m - 1.3 * q, y + 1.4), (m - 1.3 * q, y - 1.4), (m + 1.1 * q, y)], fc=FILL, ec=INK, lw=1.1, zorder=3)); x = m + 1.1 * q
    line(ax, (x, y - 1.4), (x, y + 1.4), c=INK, w=1.5)
    if kind == "Z": line(ax, (x, y + 1.4), (x + .7 * q, y + 1.4), c=INK); line(ax, (x, y - 1.4), (x - .7 * q, y - 1.4), c=INK)


def draw(ax, t, x, y, d):
  if t.net == "GND":
    line(ax, (x, y), (x + 2 * d, y), (x + 2 * d, y - 1))
    for i in range(3): line(ax, (x + (2 - 1.4 + .5 * i) * d, y - 1 - .6 * i), (x + (2 + 1.4 - .5 * i) * d, y - 1 - .6 * i), c=INK)
    return
  n, w = label(t.net, t.page), width(label(t.net, t.page)) + 3
  put(ax, x + d * 1.2, y + .35, n, "#b91c1c" if t.net in POWER else NET, ha="left" if d > 0 else "right", weight="bold" if t.net in POWER else None)
  line(ax, (x, y), (x + d * w, y))
  if not t.kids: return
  x += d * (w + NODE); line(ax, (x - d * NODE, y), (x, y)); r, ys = 0, []
  for kind, value, refs, fwd, far in t.kids:
    yy = y - r * P; ys.append(yy); tx = text(kind, value, refs); L = max(width(tx) + 3, SYM + 4)
    symbol(ax, kind, x, x + d * L, yy, fwd, d); put(ax, x + d * L / 2, yy + (2 if kind in "CY" else 1.5), tx, REF); draw(ax, far, x + d * L, yy, d); r += far.rows()
  if len(ys) > 1:
    line(ax, (x, ys[0]), (x, ys[-1]))
    for q in ys[:-1]: ax.plot(x, q, "o", c=WIRE, ms=3 * ax.k, zorder=3)


class Block:
  def __init__(s, p, page, left):
    s.p, s.kind = p, p.kind; rows = {}
    for num, (name, net) in p.pins.items():
      if net != NC: rows.setdefault((name, net), []).append(num)
    s.nc = [n for n, v in p.pins.items() if v[1] == NC]; s.L, s.R = [], []
    order = sorted(rows.items(), key=lambda r: (r[0][1] == "GND", r[0][1] not in POWER)) if p.ref != "K1" else [((p.pins[i]), [i]) for i in "13682475"]
    half = len(order) / 2
    for i, ((name, net), nums) in enumerate(order):
      side = s.L if (name in LEFT if p.ref[0] in "UWKQ" and p.ref != "U10" else name not in CHIP_RIGHT if p.ref == "U10" else i < half) else s.R
      side.append((name, ", ".join(x.replace("X1", "").replace("X2", "").replace("D1", "").replace("D2", "").replace("R", "") if x[0] == "?" else x for x in ([nums[0]] if nums[0][0] != "?" and p.ref[0] == "Q" else nums)) if nums[0][0] != "?" else "", Tree(net, page, left)))
    s.n = max(sum(t.rows() for *_, t in z) for z in (s.L, s.R)); s.wide = max(max((width(a[0]) for a in s.L), default=0) + max((width(a[0]) for a in s.R), default=0) + 6, 22 if p.kind != "IC" else 30)
    s.wl, s.wr = (max((ST + width(a[1]) + span(a[2]) for a in z), default=0) for z in (s.L, s.R))
    s.head = [f"{p.ref}  {p.value}", p.order or ("pads only, no part" if p.ref == "J3" else "part to choose")] + ([p.note] if p.note else []) + ([f"Not connected: {', '.join(s.nc)}"] if s.nc else [])
    s.w = max(s.wl + s.wide + s.wr, max([width(s.head[0]) * 1.4, *map(width, s.head)]) + s.wl); s.h = s.n * P + 3.4 * len(s.head) + 6
  def draw(s, ax, x, y):
    x += s.wl; y0 = y - 3.4 * len(s.head) - 2
    for i, t in enumerate(s.head): put(ax, x, y - 3.4 * (i + 1), t, INK if i != 1 or s.p.order else "#b45309", 8 if i == 0 else 6.4, "left", weight="bold" if i == 0 else None)
    ax.add_patch(plt.Rectangle((x, y0 - s.n * P), s.wide, s.n * P, fc=FILL, ec=INK, lw=1.3, zorder=1)); at = {}
    for z, d, e in ((s.L, -1, x), (s.R, 1, x + s.wide)):
      r = 0
      for name, num, t in z:
        yy = y0 - (r + .5) * P; at[num] = (e, yy); r += t.rows(); k = ST + width(num)
        line(ax, (e, yy), (e + d * k, yy), c=INK); put(ax, e + d * k / 2, yy + .3, num, "#475569", 5.6); put(ax, e - d * 1, yy, name, INK, 6.6, "right" if d > 0 else "left", "center"); draw(ax, t, e + d * k, yy, d)
    if s.kind == "RELAY":
      for com, nc, no in (("3", "2", "4"), ("6", "7", "5")):
        (a, b), (c, e), (g, h) = at[com], at[nc], at[no]; a += 8; c -= 7; g -= 7
        line(ax, (a, b), (c, e + .4), c=INK, w=2); ax.plot([a, c, g], [b, e, h], "o", c=INK, ms=3.5 * ax.k, zorder=3)
    if s.kind in ("NFET", "PFET"):
      m, yg = x + s.wide / 2 - 1, y0 - s.n * P / 2
      for q in (-1.8, 0, 1.8): line(ax, (m, yg + q - .7), (m, yg + q + .7), c=INK, w=1.6)
      line(ax, (m - 1, yg - 2.2), (m - 1, yg + 2.2), c=INK, w=1.4); line(ax, (m - 3, yg), (m - 1, yg), c=INK)
      for q in (1.8, -1.8): line(ax, (m, yg + q), (m + 3, yg + q), c=INK)
      line(ax, (m, yg), (m + 3, yg), (m + 3, yg - 1.8), c=INK); q = 1 if s.kind == "NFET" else -1
      ax.add_patch(plt.Polygon([(m + 1.5 - .9 * q, yg), (m + 1.5 + .5 * q, yg + .7), (m + 1.5 + .5 * q, yg - .7)], fc=INK, zorder=3))


class Loose:
  """Two-pin parts that hang on nothing else on this page."""
  def __init__(s, net, page, left): s.t = Tree(net, page, left); s.w, s.h = span(s.t), s.t.rows() * P + 3
  def draw(s, ax, x, y): draw(ax, s.t, x, y - 5, 1)


def blocks(page):
  ps = [p for p in PARTS.values() if p.sec == page]; left = {p.ref for p in ps if len(p.pins) == 2 and p.kind != "IC"}
  out = [Block(p, page, left) for p in ps if p.kind == "IC" or p.kind in ("RELAY", "NFET", "PFET")]
  while left:
    p = PARTS[min(left, key=lambda r: list(PARTS).index(r))]; nt = [v[1] for v in p.pins.values()]
    out.append(Loose(next((n for n in nt if n not in POWER | {"GND"}), next(n for n in nt if n != "GND")), page, left))
  return out


def pack(bs, H):
  cols, x, y, w = [], 0, 0, 0
  for b in bs:
    if y and y + b.h > H: x += w + 9; y = w = 0
    cols.append((b, x, y)); y += b.h + 4; w = max(w, b.w)
  return cols, x + w, max(c[2] + c[0].h for c in cols)


def new_page(title, n, total):
  f = plt.figure(figsize=(16.54, 11.69)); ax = f.add_axes((0, 0, 1, 1)); ax.set_xlim(0, 420); ax.set_ylim(0, 297); ax.axis("off"); ax.k = 1
  ax.add_patch(plt.Rectangle((6, 6), 408, 285, fill=False, ec=INK, lw=1)); put(ax, 11, 280, title, s=15, ha="left", weight="bold")
  put(ax, 409, 281, f"Safety module schematic, page {n} of {total}", s=8.5, ha="right"); put(ax, 11, 9, "Design draft from datasheets. Not built, not tested, not reviewed. Not for use in a car.", s=8, ha="left", c="#b45309")
  put(ax, 409, 9, "Same name = same wire. [p. 4] = continues on page 4. Red names are supplies.", s=8, ha="right"); return f, ax


def sheet(page, n, total):
  bs = blocks(page); best = None
  for order in (bs, sorted(bs, key=lambda b: -b.h), sorted(bs, key=lambda b: -b.w)):
    for H in range(60, 460, 4):
      c, w, h = pack(order, H); k = min(396 / w, 262 / h, 1.35)
      if best is None or k > best[0] + .03: best = (k, c, w, h)
  k, c, w, h = best; f, ax = new_page(SECTIONS[page], n, total)
  X, Y = 420 / k, 297 / k; ax2 = f.add_axes((0, 0, 1, 1)); ax2.set_xlim(0, X); ax2.set_ylim(0, Y); ax2.axis("off"); ax2.k = k; ax2.patch.set_alpha(0)
  x0, y0 = 12 / k + (396 / k - w) / 2, 276 / k
  for b, x, y in c: b.draw(ax2, x0 + x, y0 - y)
  print(f"  page {n}: {SECTIONS[page]}, scale {k:.2f}"); return f


def overview(total):
  f, ax = new_page("Overview", 1, total); col = {"p": "#fef3c7", "s": "#dcfce7", "c": "#e0e7ff", "w": "#fee2e2"}
  def box(x, y, w, h, t, sub, c): ax.add_patch(plt.Rectangle((x, y), w, h, fc=col[c], ec=INK, lw=1.6, zorder=2)); put(ax, x + w / 2, y + h / 2 + .5, t, s=11, weight="bold"); put(ax, x + w / 2, y + h / 2 - 1, sub, s=8.5, va="top")
  def arrow(a, b, t="", tx=0, ty=1.5, ha="center", both=False):
    ax.annotate("", b, a, arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color=WIRE, lw=1.7), zorder=1)
    if t: put(ax, (a[0] + b[0]) / 2 + tx, (a[1] + b[1]) / 2 + ty, t, c=NET, s=8.5, ha=ha)
  box(15, 215, 62, 32, "Car plug J1", "power and 3 CAN buses (p. 2)", "c"); box(110, 215, 62, 32, "12 V input", "fuse, surge diode (p. 3)", "p"); box(215, 215, 70, 32, "5 V converter", "with fast cut-off (p. 4)", "p"); box(330, 215, 72, 32, "Windshield switch", "and cable J2 (p. 10)", "c")
  box(15, 130, 62, 36, "Relay K1", "off: camera joined to car (p. 2)", "c"); box(110, 130, 62, 36, "Position check", "is the relay where\nit should be? (p. 8)", "s"); box(215, 130, 70, 36, "Safety chip", "S32K344 (p. 6)", "s"); box(330, 130, 72, 36, "Watchdog and latches", "with their own 5 V (p. 5)", "w")
  box(110, 45, 62, 36, "CAN transceivers", "listen only by default (p. 7)", "c"); box(330, 45, 72, 36, "Alarm", "sounds without the chip (p. 9)", "w")
  arrow((77, 231), (110, 231), "12 V"); arrow((172, 231), (215, 231), "12 V"); arrow((250, 215), (250, 166), "5 V", 2, ha="left"); arrow((46, 215), (46, 166), "camera and car CAN", 2, ha="left", both=True); arrow((77, 148), (110, 148), "both contacts")
  arrow((172, 148), (215, 148), "open?"); arrow((285, 156), (330, 156), "every 10 ms", both=False)
  arrow((222, 130), (172, 72), "messages", -3, ha="right", both=True); arrow((46, 130), (110, 63), "CAN", -3, -2, "right", True); arrow((366, 130), (366, 81), "'allowed' gone: sound", -2, ha="right"); arrow((366, 166), (366, 215), "plug check passed", -2, ha="right")
  arrow((330, 133), (172, 55), "'allowed' gone: listen only", 6, -6, "left")
  ax.plot([141, 141, 366, 366], [247, 258, 258, 247], c=WIRE, lw=1.7); put(ax, 253, 259, "12 V for the windshield module, through its own diode", c=NET, s=8.5)
  ax.annotate('', (366, 247), (366, 258), arrowprops=dict(arrowstyle='-|>', color=WIRE, lw=1.7))
  put(ax, 15, 27, "The relay needs both: the safety chip's command and the watchdog's latch. If either is missing, the relay is off and the stock camera is joined to the car.", s=9.5, ha="left"); return f


def lists():
  rows = defaultdict(list)
  for p in PARTS.values(): rows[p.order or p.value, p.order, p.kind].append(p)
  kind = dict(R="Resistor", C="Capacitor", D="Diode", Z="Diode", L="Coil", F="Fuse", Y="Crystal", NFET="Transistor", PFET="Transistor", RELAY="Relay", IC="Chip or plug")
  # a value with a tolerance is complete for a resistor; capacitors, coils and diodes still need a real part
  with open("out/parts-list.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh); w.writerow(["References", "Quantity", "Type", "Value or function", "Order code", "Status", "Pages", "Notes"])
    for (_, o, k), ps in rows.items():
      v = " / ".join(dict.fromkeys(p.value for p in ps))
      status = "Chosen" if o and "100-pin" not in o and "XR32" not in o else "Chosen, order code open" if o else "Not a part" if ps[0].ref == "J3" else "Value set, part to choose" if k in "RCLF" and v != "to choose" and "or less" not in v else "To choose"
      w.writerow([", ".join(p.ref for p in ps), len(ps), kind[k], v, o, status, ", ".join(map(str, sorted({p.sec + 1 for p in ps}))), "; ".join(f"{p.ref}: {p.note}" if len(ps) > 1 else p.note for p in ps if p.note)])
      yield status, len(ps)
  with open("out/connections.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh); w.writerow(["Wire", "Connects"])
    for n, v in sorted(NETS.items()): w.writerow([n, ", ".join(f"{r} {name} ({num if num[0] != '?' else 'pin open'})" for r, num, name in v)])


if __name__ == "__main__":
  total = len(SECTIONS) + 1; count = defaultdict(lambda: [0, 0])
  with PdfPages("out/schematic.pdf") as pdf:
    for n in range(1, total + 1):
      f = overview(total) if n == 1 else sheet(n - 1, n, total); pdf.savefig(f); f.savefig(f"out/schematic-{n:02}.png", dpi=130); plt.close(f)
  for s, q in lists(): count[s][0] += 1; count[s][1] += q
  for s, (a, b) in count.items(): print(f"  {s}: {a} types, {b} pieces")
