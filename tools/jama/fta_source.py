"""Build the Jama sync spec for the fault trees of WP-A-04 (assurance/08-analyses/fta).

One component whose page is the overview (per goal: ASIL, size, minimal cut sets by order, single points), and one set
per safety goal's tree. A set holds one item (Jama type Risk) per top event, gate and event defined in that tree; its
page lists the tree's computed minimal cut sets. Gates link to their inputs (a transfer to the gate it names, in
whichever tree defines it), the top event to its safety goal, and events and gates to the FMEA causes that realise them
(fta-fmea-map.yaml).
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
FTA = ROOT / "assurance/08-analyses/fta"
sys.path.insert(0, str(FTA))
import fta_cutsets as fc
import fta_diagrams as fd

RISK = 204
FUNCTIONAL_SAFETY = 1003  # risk_category$204 option
REPO = "https://github.com/jherrodthomas/LionDriver/blob/liondriver-dev"
KIND = {"top": "Top event", "gate": "Gate", "basic": "Basic event", "undeveloped": "Undeveloped event"}
ORDER_COLOUR = {1: "#DC2626", 2: "#F97316", 3: "#F59E0B"}  # 4 or more: green
e = html.escape


def _name(rid: str, text: str) -> str:
  name = f"{rid} · " + re.sub(r"\s+", " ", text).strip()
  return name if len(name) <= 250 else name[:249] + "…"


def _rows(pairs) -> str:
  return ('<table border="1" style="border-collapse:collapse"><tbody>'
          + "".join(f'<tr><th style="text-align:left;vertical-align:top;background:#F3F4F6">{e(k)}</th><td>{v}</td></tr>'
                    for k, v in pairs if v)
          + "</tbody></table>")


def _inputs(node) -> list:
  """A gate's inputs, with the unnamed 'any of' groups opened up."""
  out = []
  for c in node.children:
    out += _inputs(c) if c.kind == "implicit_or" else [c]
  return out


def _target(node) -> str:
  return node.ref_of.ident if node.ref_of is not None else node.ident


def _be(cut) -> int:
  return fc._n(cut, "BE-")


def load():
  trees = fd.parse_document(fd.SOURCE.read_text(encoding="utf-8"))
  fd.resolve(trees)
  trees.sort(key=lambda t: int(t.goal[3:]))  # WP-A-04 order differs (SG-03 before SG-02)
  solver = fc.Solver(trees)
  solver.finish()
  fmap = yaml.safe_load((ROOT / "assurance/08-analyses/fta-fmea-map.yaml").read_text(encoding="utf-8"))
  return trees, solver, fmap


def _fmea_causes() -> dict[str, list[str]]:
  """FMEA failure mode ID -> its cause IDs (the Jama FMEA items are one per cause)."""
  out = {}
  for f in ("system-fmea", "sw-fmea", "dfmea", "pfmea"):
    d = yaml.safe_load((ROOT / f"assurance/08-analyses/fmea/analyses/{f}.yaml").read_text(encoding="utf-8"))
    for fm in d["failure_modes"]:
      out[fm["id"]] = [c["id"] for c in fm.get("causes", [])]
  return out


def _order_cells(cuts) -> str:
  cells = []
  for k in (1, 2, 3, 4):
    n = sum((_be(c) >= 4) if k == 4 else (_be(c) == k) for c in cuts)
    colour = ORDER_COLOUR.get(k, "#16A34A")
    style = f"background:{colour};color:#fff;font-weight:bold" if n else "color:#9CA3AF"
    cells.append(f'<td style="text-align:center;{style}">{n}</td>')
  return "".join(cells)


def overview(trees, solver, asils, sheets) -> str:
  rows = []
  for t in trees:
    cuts = solver.cut_sets(t.root)
    defined = [n for n in fc._walk(t.root) if n.ref_of is None and n.kind in KIND]
    single = sorted({x for c in cuts if _be(c) == 1 for x in c if x.startswith("BE-")})
    rows.append(f"<tr><th style=\"text-align:left\">{e(t.goal)}</th><td>{e(asils.get(t.goal, '?'))}</td>"
                f"<td>{e(t.root.ident)} {e(t.title)}</td><td style=\"text-align:center\">{sheets[t.goal]}</td>"
                f"<td style=\"text-align:center\">{sum(n.kind in ('top', 'gate') for n in defined)}</td>"
                f"<td style=\"text-align:center\">{sum(n.kind in ('basic', 'undeveloped') for n in defined)}</td>"
                f"<td style=\"text-align:center\"><b>{len(cuts)}</b></td>{_order_cells(cuts)}"
                f"<td>{e(', '.join(single)) or '—'}</td></tr>")
  return ("<h2>Overview</h2><p>The fault trees of the safety goals (WP-A-04), one set per tree. Each gate and event is an "
          "item; each set's page lists the tree's minimal cut sets, computed from the gate logic as written (OR = union, "
          "AND = product, absorption; transfers expanded, a repeated event is one variable). AI-assisted draft (I0); "
          "the trees need review.</p>"
          '<table border="1" style="border-collapse:collapse"><thead><tr><th rowspan="2">Goal</th><th rowspan="2">ASIL</th>'
          '<th rowspan="2">Top event</th><th rowspan="2">Sheets</th><th rowspan="2">Gates</th><th rowspan="2">Events</th>'
          '<th rowspan="2">Minimal cut sets</th><th colspan="4">Cut sets by number of basic events in the item</th>'
          '<th rowspan="2">Single points</th></tr><tr><th>1</th><th>2</th><th>3</th><th>4+</th></tr></thead><tbody>'
          + "".join(rows) + "</tbody></table>"
          "<p><b>Legend.</b> A cut set of one basic event in the item is a single point (undeveloped events, outside the "
          "item, assumed to occur). Cells are coloured when the count is not zero: "
          + ", ".join(f'<span style="background:{c};color:#fff;padding:1px 6px">{k}</span>' for k, c in ORDER_COLOUR.items())
          + ', <span style="background:#16A34A;color:#fff;padding:1px 6px">4+</span>.</p>'
          f'<p>Drawings (IEC 61025) and the cut-set check: <a href="{REPO}/assurance/08-analyses/fta/README.md">fta/README.md</a>, '
          f'<a href="{REPO}/assurance/08-analyses/fta/cut-sets.md">cut-sets.md</a>.</p>')


def _cut_table(t, solver) -> str:
  cuts = sorted(solver.cut_sets(t.root), key=lambda c: (_be(c), len(c), sorted(c)))
  rows = "".join(f"<tr><td>{i}</td><td style=\"text-align:center\">{_be(c)} BE + {len(c) - _be(c)} UE</td>"
                 f"<td>{e(', '.join(sorted(c, key=fc._sort_key)))}</td><td>{e(fc._tags(c, solver))}</td></tr>"
                 for i, c in enumerate(cuts, 1))
  return ('<table border="1" style="border-collapse:collapse"><thead><tr><th>#</th><th>Order</th><th>Events</th>'
          f"<th>Tags</th></tr></thead><tbody>{rows}</tbody></table>"
          "<p>Tags: L latent or by design, S SOTIF, C common cause (→ WP-A-03 DFI).</p>")


def spec(commit: str, data=None) -> dict:
  trees, solver, fmap = data or load()
  causes = _fmea_causes()
  mapped = {x["id"]: x for x in fmap.get("events", []) + fmap.get("gates", [])}
  asils = fd.goal_asils()
  sheets = {t.goal: len(fd.paginate(t)) for t in trees}
  parents: dict[str, list[str]] = {}
  for t in trees:
    for n in fc._walk(t.root):
      if n.children and n.ref_of is None and n.kind in KIND:
        for c in _inputs(n):
          parents.setdefault(_target(c), []).append(n.ident)
  all_cuts = {t.goal: solver.cut_sets(t.root) for t in trees}
  sets = []
  for t in trees:
    records = []
    for n in fc._walk(t.root):
      if n.ref_of is not None or n.kind not in KIND:
        continue
      ins = _inputs(n)
      m = mapped.get(n.ident, {})
      links = [_target(c) for c in ins] + ([t.goal] if n.kind == "top" else [])
      links += [cid for fm in m.get("fmea", []) for cid in causes.get(fm, [fm])]
      in_cuts = {g: sum(n.ident in c for c in cs) for g, cs in all_cuts.items()} if not n.children else {}
      single = [g for g, cs in all_cuts.items() if any(n.ident in c and _be(c) == 1 for c in cs)] if not n.children else []
      inputs_txt = ", ".join(_target(c) + (f" (from {c.ref_tree})" if c.ref_tree and c.ref_tree != t.goal else "")
                             for c in ins)
      desc = _rows([
        ("Type", e(KIND[n.kind]) + (f", <b>{e(n.gate)}</b> gate" if n.gate else "")),
        ("Event", e(n.text)),
        ("Inputs", e(inputs_txt)),
        ("Input to", e(", ".join(dict.fromkeys(parents.get(n.ident, []))))),
        ("Tags", e("; ".join(v or k for k, v in n.badges))),
        ("Notes", "<br>".join(e(x) for x in n.notes)),
        ("In minimal cut sets", e(", ".join(f"{g}: {k}" for g, k in in_cuts.items() if k))),
        ("Single point in", e(", ".join(single))),
        ("FMEA", e(", ".join(m.get("fmea", [])) + (f" ({m['class'].replace('_', ' ')})" if m.get("class") else ""))
                 + (f"<br>{e(m['note'])}" if m.get("note") else "") + (f"<br><b>Gap:</b> {e(m['gap'])}" if m.get("gap") else "")),
      ]) + f"<p>Source: WP-A-04 §{e(t.section)} ({t.goal} tree).</p>"
      records.append({"id": n.ident, "links": links, "fields": {
        "name": _name(n.ident, n.text), "description": desc, f"risk_category${RISK}": FUNCTIONAL_SAFETY}})
    cuts = all_cuts[t.goal]
    sets.append({"name": f"{t.goal} fault tree", "key": f"FT{t.goal[3:]}", "item_type": RISK, "records": records,
                 "description": (f"<p><b>{e(t.goal)}</b> (ASIL {e(asils.get(t.goal, '?'))}), top event <b>{e(t.root.ident)}</b> "
                                 f"{e(t.title)}. {sheets[t.goal]} sheets, {len(cuts)} minimal cut sets.</p>"
                                 f'<p>Drawings: <a href="{REPO}/assurance/08-analyses/fta/fta-{t.goal}-1.svg">sheet 1</a> of '
                                 f"{sheets[t.goal]}.</p><h3>Minimal cut sets</h3>" + _cut_table(t, solver))})
  desc = (overview(trees, solver, asils, sheets)
          + f"<p>Loaded from commit {commit} by tools/jama/sync_jama.py. The repository "
          "(assurance/08-analyses/WP-A-04-system-fta-fmea.md) is the source of these records; edits made here do not go back to it.</p>")
  return {"component": {"name": "Fault Tree Analysis (FTA)", "description": desc}, "sets": sets}
