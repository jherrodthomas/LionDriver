"""Build the Jama sync spec for the STPA (assurance/08-analyses/WP-A-05-stpa.md with stpa-map.yaml).

One component whose page is the overview (losses, the hazards with their scenario counts, the system-level constraints,
the controllers, and the controller x UCA-type matrix with every UCA coloured by its worst loss-scenario status), and
four sets: unsafe control actions (UCA-nn), loss scenarios (LS-nn), controller constraints (CC-n), and control actions
and feedback (CA-nn, FB-nn). The document is parsed by the repository's own figure script (fig_a05_stpa.py).

The STPA's system-level hazards H-01...H-08 are the HARA hazards (WP-A-05 §2.2), so they link to the WP-C-03 hazards
Jama already holds; H-STPA-1 is H-09. They are not loaded a second time.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assurance/08-analyses/figures"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fig_a05_stpa as fs
from fmea_source import causes_by_mode

RISK, TEXT = 204, 33
FUNCTIONAL_SAFETY = 1003  # risk_category$204 option
REPO = "https://github.com/jherrodthomas/LionDriver/blob/liondriver-dev"
HAZARD_IN_JAMA = {"H-STPA-1": "H-09"}  # WP-A-05 §2.2: H-STPA-1 is H-09 of WP-C-03 v0.4
TYPES = [("N", "Not provided"), ("P", "Provided, unsafe"), ("T", "Too early, too late or out of order"),
         ("D", "Stopped too soon or applied too long")]
STATUS_ORDER = ["new", "known_gap", "open_test", "covered", "external", "none"]
ID_RE = re.compile(r"\b(?:UCA|LS|CC|CA|FB)-\d+\b")
e = html.escape


def _name(rid: str, text: str) -> str:
  name = f"{rid} · " + re.sub(r"\s+", " ", re.sub(r"`", "", text)).strip()
  return name if len(name) <= 250 else name[:249] + "…"


def _md(text: str) -> str:
  """Escape a table cell and keep its code spans and bold."""
  t = e(text)
  t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
  return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)


def _rows(pairs) -> str:
  return ('<table border="1" style="border-collapse:collapse"><tbody>'
          + "".join(f'<tr><th style="text-align:left;vertical-align:top;background:#F3F4F6">{e(k)}</th><td>{v}</td></tr>'
                    for k, v in pairs if v)
          + "</tbody></table>")


def _chip(text: str, status: str) -> str:
  fill, stroke = fs.STATUS.get(status, fs.STATUS["none"])
  return (f'<span style="background-color:{fill};color:{stroke};border:1px solid {stroke};padding:0 4px;'
          f'border-radius:3px;font-weight:bold;white-space:nowrap">{e(text)}</span>')


def _hz(h: str) -> str:
  return HAZARD_IN_JAMA.get(h, h)


def load():
  return fs.load()


def _table(S, pat: str) -> list[list[str]]:
  return S._rows(pat)


def _ucas(S) -> dict[str, dict]:
  """UCA -> controller, type, text, hazards, refines, assumption (from every UCA table of §4)."""
  out = {}
  for c in _table(S, r"UCA-\d+"):
    uid = c[0]
    if uid not in S.ucas or uid in out:
      continue
    u = dict(S.ucas[uid])
    rest = " | ".join(c[1:])
    hz_cell = next((x for x in c[2:] if re.search(r"\bH-(?:\d+|STPA-\d+)\b", x)), "")
    u["hazards"] = re.findall(r"H-(?:STPA-)?\d+", hz_cell)
    u["refines"] = re.findall(r"UCA-\d+", c[-1]) if len(c) >= 6 else []
    u["assumption"] = c[-1] if uid in S.ext else ""
    u["row"] = rest
    out[uid] = u
  return out


def _scenarios(S) -> dict[str, dict]:
  """LS -> scenario text, type, covered by, status (the §5.1-5.5 tables) plus the stpa-map links."""
  out = {}
  for c in _table(S, r"LS-\d+"):
    if len(c) >= 6 and c[1].startswith("UCA") and c[0] not in out:
      out[c[0]] = {"ucas_cell": c[1], "text": c[2], "type": c[3], "covered": c[4], "status_cell": c[5]}
  for c in _table(S, r"LS-\d+"):  # §5.6 disposition rows: ID | addressed by | why open
    if c[0] in out and len(c) == 3:
      out[c[0]].update({"addressed": c[1], "open_reason": c[2]})
  for sid, m in S.scen.items():
    out.setdefault(sid, {"text": "", "type": "", "covered": "", "status_cell": ""})
    out[sid]["map"] = m
  return out


def overview(S, ucas, scen) -> str:
  ctrls = list(dict.fromkeys(u["ctrl"] for u in ucas.values()))
  head = "".join(f'<th title="{e(d)}">{k}<br><span style="font-weight:normal;font-size:85%">{e(d)}</span></th>' for k, d in TYPES)
  body = []
  for ctl in ctrls:
    cells = []
    for k, _ in TYPES:
      ids = [uid for uid, u in ucas.items() if u["ctrl"] == ctl and u["type"] == k]
      cells.append('<td style="padding:3px">' + " ".join(_chip(i, S.worst(i)) for i in ids) + "</td>")
    n = sum(u["ctrl"] == ctl for u in ucas.values())
    body.append(f'<tr><th style="text-align:left;white-space:nowrap">{e(ctl)}</th>{"".join(cells)}'
                f'<td style="text-align:center">{n}</td></tr>')
  legend = " ".join(_chip(fs.STATUS_LABEL[s], s) for s in STATUS_ORDER)
  counts = {}
  for s in scen.values():
    st = s.get("map", {}).get("status", "none")
    counts[st] = counts.get(st, 0) + 1
  ls_summary = ", ".join(f"{_chip(fs.STATUS_LABEL.get(k, k), k)} {n}" for k, n in sorted(counts.items(), key=lambda x: STATUS_ORDER.index(x[0])))
  hz_rows = []
  for h, v in S.hazards.items():
    by = {}
    for s in scen.values():
      if h in s.get("map", {}).get("hazards", []):
        st = s["map"]["status"]
        by[st] = by.get(st, 0) + 1
    hz_rows.append(f"<tr><th style=\"text-align:left\">{e(h)}</th><td>{e(v['text'])}</td><td>{e(', '.join(v['losses']))}</td>"
                   f"<td>{_md(v['goal'])}</td><td>{sum(h in u['hazards'] for u in ucas.values())}</td><td>"
                   + " ".join(f"{_chip(fs.STATUS_LABEL.get(k, k), k)} {n}" for k, n in sorted(by.items(), key=lambda x: STATUS_ORDER.index(x[0])))
                   + "</td></tr>")
  ctl_rows = "".join(f"<tr><th style=\"text-align:left\">{e(c[0])}</th><td>{_md(c[1])}</td><td>{_md(c[2])}</td></tr>"
                     for c in _table(S, r"C\d+(?:\.\d+)?") if len(c) >= 3)
  a = ("<h2>Overview</h2><p>System-Theoretic Process Analysis of the item (WP-A-05), four steps: losses and hazards, the "
       f"control structure, {len(ucas)} unsafe control actions (UCAs) and {len(scen)} loss scenarios ({ls_summary}). "
       "AI-assisted draft (I0); needs review.</p>"
       "<h3>Unsafe control actions by controller and type</h3>"
       '<table border="1" style="border-collapse:collapse"><thead><tr><th>Controller</th>' + head
       + "<th>UCAs</th></tr></thead><tbody>" + "".join(body) + "</tbody></table>"
       f"<p><b>Legend.</b> Each UCA is coloured by the worst status of its loss scenarios: {legend}.</p>"
       "<h3>Losses</h3>" + _rows((k, e(v)) for k, v in S.losses.items())
       + "<h3>System-level hazards</h3><p>The HARA hazards, so the results trace to the same safety goals; H-STPA-1 is "
       "H-09 of WP-C-03. Loss scenarios link to the hazard items of the HARA section.</p>"
       '<table border="1" style="border-collapse:collapse"><thead><tr><th>ID</th><th>Hazard</th><th>Losses</th>'
       "<th>Safety goal</th><th>UCAs</th><th>Loss scenarios by status</th></tr></thead><tbody>" + "".join(hz_rows) + "</tbody></table>"
       "<h3>System-level constraints</h3>" + _rows((k, e(v["text"]) + f" <i>({e(', '.join(v['hazards']))})</i>")
                                                for k, v in S.constraints.items())
       + "<h3>Controllers</h3>"
       '<table border="1" style="border-collapse:collapse"><thead><tr><th>ID</th><th>Controller</th><th>Responsibilities</th>'
       f"</tr></thead><tbody>{ctl_rows}</tbody></table>"
       f'<p>Control structure diagrams and scenario cards: <a href="{REPO}/assurance/08-analyses/WP-A-05-stpa.md">WP-A-05</a>.</p>')
  return a


def spec(commit: str, S=None) -> dict:
  S = S or load()
  ucas, scen = _ucas(S), _scenarios(S)
  causes = causes_by_mode()
  src = "<p>Source: WP-A-05 (WP-A-05-stpa.md, stpa-map.yaml).</p>"
  uca_of = {}
  for sid, s in scen.items():
    for u in s.get("map", {}).get("ucas", []):
      uca_of.setdefault(u, []).append(sid)
  uca_recs = []
  for uid, u in ucas.items():
    st = S.worst(uid)
    uca_recs.append({"id": uid, "links": [_hz(h) for h in u["hazards"]] + u["refines"], "fields": {
      "name": _name(uid, u["text"]),
      "description": _rows([
        ("Status", _chip(fs.STATUS_LABEL.get(st, st), st)),
        ("Unsafe control action", _md(u["text"])),
        ("Controller", e(u["ctrl"])),
        ("Type", e(dict(TYPES).get(u["type"], u["type"]))),
        ("Hazards", e(", ".join(u["hazards"]))),
        ("Refines", e(", ".join(u["refines"]))),
        ("Assumption", _md(u["assumption"])),
        ("Loss scenarios", e(", ".join(uca_of.get(uid, [])))),
      ]) + src,
      f"risk_category${RISK}": FUNCTIONAL_SAFETY}})
  ls_recs = []
  for sid, s in scen.items():
    m = s.get("map", {})
    st = m.get("status", "none")
    links = list(m.get("ucas", [])) + [_hz(h) for h in m.get("hazards", [])] + list(m.get("fta", []))
    links += [c for fm in m.get("fmea", []) for c in causes.get(fm, [fm])] + list(m.get("requirements", []))
    text = s.get("text") or m.get("note", "")
    ls_recs.append({"id": sid, "links": links, "fields": {
      "name": _name(sid, text.split(". ")[0] if text else sid),
      "description": _rows([
        ("Status", _chip(fs.STATUS_LABEL.get(st, st), st)),
        ("Scenario", _md(text)),
        ("UCAs", e(", ".join(m.get("ucas", [])))),
        ("Hazards", e(", ".join(m.get("hazards", [])))),
        ("Type", _md(s.get("type", ""))),
        ("Covered by", _md(s.get("covered", ""))),
        ("Fault-tree events", e(", ".join(m.get("fta", [])))),
        ("FMEA failure modes", e(", ".join(m.get("fmea", [])))),
        ("Requirements", e(", ".join(m.get("requirements", [])))),
        ("FMEA actions", e(", ".join(m.get("actions", [])))),
        ("Decisions", e(", ".join(m.get("decisions", [])))),
        ("Addressed by", _md(s.get("addressed", ""))),
        ("Why it stays open", _md(s.get("open_reason", "") or m.get("open_because", ""))),
        ("Finding", _md(str(m.get("finding", "")))),
      ]) + src,
      f"risk_category${RISK}": FUNCTIONAL_SAFETY}})
  cc_recs = []
  for c in _table(S, r"CC-\d+"):
    if len(c) < 3 or any(r["id"] == c[0] for r in cc_recs):
      continue
    from_ucas = re.findall(r"UCA-\d+", c[-1])
    cc_recs.append({"id": c[0], "links": from_ucas, "fields": {
      "name": _name(c[0], c[1].split(". ")[0]),
      "description": _rows([("Constraint", _md(c[1])), ("From UCA", e(", ".join(from_ucas)))]) + src}})
  ca_recs = []
  for c in _table(S, r"(?:CA|FB)-\d+"):
    if len(c) < 3 or any(r["id"] == c[0] for r in ca_recs):
      continue
    kind = "Control action" if c[0].startswith("CA") else "Feedback"
    ca_recs.append({"id": c[0], "links": [], "fields": {
      "name": _name(c[0], c[1]),
      "description": _rows([("Kind", kind), (kind, _md(c[1])), ("From → to", _md(c[2])),
                            ("Channel", _md(c[3]) if len(c) > 3 else "")]) + src}})
  page = f'<p>Analysis of record: <a href="{REPO}/assurance/08-analyses/WP-A-05-stpa.md">WP-A-05</a>.</p>'
  sets = [
    {"name": "Unsafe control actions", "key": "UCA", "item_type": RISK, "records": uca_recs,
     "description": "<p>One item per unsafe control action, linked to its hazards and to the UCA it refines.</p>" + page},
    {"name": "Loss scenarios", "key": "LS", "item_type": RISK, "records": ls_recs,
     "description": "<p>One item per loss scenario, linked to its UCAs, hazards, fault-tree events, the FMEA causes of its "
                    "failure modes and its requirements (stpa-map.yaml).</p>" + page},
    {"name": "Controller constraints", "key": "CC", "item_type": TEXT, "records": cc_recs,
     "description": "<p>The constraints derived from the UCAs, each linked to the UCAs it comes from.</p>" + page},
    {"name": "Control actions and feedback", "key": "CAFB", "item_type": TEXT, "records": ca_recs,
     "description": "<p>The control actions and feedback of the control structure (WP-A-05 §3.3, §3.4).</p>" + page},
  ]
  desc = (overview(S, ucas, scen) + f"<p>Loaded from commit {commit} by tools/jama/sync_jama.py. The repository "
          "(assurance/08-analyses/WP-A-05-stpa.md, stpa-map.yaml) is the source of these records; edits made here do not go back to it.</p>")
  return {"component": {"name": "System-Theoretic Process Analysis (STPA)", "description": desc}, "sets": sets}
