"""Build the Jama sync spec for the dependent failure analysis (assurance/08-analyses/fmea/analyses/dfa.yaml).

One component with an overview page (the decomposition x initiator matrix, then the coupling categories) and three
sets: the dependent failure initiators (DFI-nn, Jama type Risk), the measures (DM-nn, Safety Mechanism) and the open
items (DOI-nnn, Check Item). Initiators link to their measures and open items to what they affect.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assurance/08-analyses/fmea/analyses/dfa.yaml"
REPO = "https://github.com/jherrodthomas/LionDriver/blob/liondriver-dev"
RISK, SM, CHECK = 204, 199, 134
FUNCTIONAL_SAFETY = 1003  # risk_category$204 option
e = html.escape

# Colours as on the HATARA overview: red not acceptable, amber open, green acceptable, grey not assessed.
ASSESSMENT = {"insufficient": "#DC2626", "open": "#D97706", "sufficient": "#16A34A", "safe_by_design": "#16A34A"}
DECOMPOSITION = {"not_accepted": "#DC2626", "accepted": "#16A34A", "not_assessable": "#6B7280"}
TINT = {"#DC2626": "#FEE2E2", "#D97706": "#FEF3C7", "#16A34A": "#DCFCE7", "#6B7280": "#F3F4F6"}


def _label(s) -> str:
  return str(s).replace("_", " ")


def _name(rid: str, text: str) -> str:
  name = f"{rid} · " + re.sub(r"\s+", " ", str(text)).strip()
  return name if len(name) <= 250 else name[:249] + "…"


def _chip(text: str, colour: str) -> str:
  return (f'<span style="background:{colour};color:#fff;padding:1px 6px;border-radius:8px;white-space:nowrap">'
          f"{e(text)}</span>")


def _rows(pairs) -> str:
  return ('<table border="1" style="border-collapse:collapse"><tbody>'
          + "".join(f'<tr><th style="text-align:left;vertical-align:top;background:#F3F4F6">{e(k)}</th><td>{v}</td></tr>'
                    for k, v in pairs if v)
          + "</tbody></table>")


def load() -> dict:
  return yaml.safe_load(SOURCE.read_text(encoding="utf-8"))


def _channels(dec: dict) -> str:
  return " + ".join(f"{c['fsr']} ({', '.join(c.get('elements', []))})" for c in dec["channels"])


def overview(d: dict) -> str:
  """The component page: decompositions (rows) x initiators (columns), cells coloured by the initiator's assessment."""
  dfis, decs = d["dfis"], d["decompositions"]
  head = "".join(f'<th style="background:{ASSESSMENT.get(x["assessment"], "#6B7280")};color:#fff;font-size:85%;'
                 f'writing-mode:vertical-rl;padding:4px 2px">{e(x["id"])}</th>' for x in dfis)
  body = []
  for dec in decs:
    colour = DECOMPOSITION.get(dec["status"], "#6B7280")
    cells = []
    for x in dfis:
      if dec["fsr"] in x.get("decompositions", []):
        c = ASSESSMENT.get(x["assessment"], "#6B7280")
        cells.append(f'<td style="background:{TINT[c]};text-align:center;color:{c};font-weight:bold" '
                     f'title="{e(x["id"])}: {e(_label(x["assessment"]))}">●</td>')
      else:
        cells.append("<td></td>")
    n_bad = sum(dec["fsr"] in x.get("decompositions", []) and x["assessment"] in ("open", "insufficient") for x in dfis)
    body.append(f'<tr><th style="text-align:left;white-space:nowrap">{e(dec["fsr"])}</th>'
                f'<td style="font-size:85%">{e(_channels(dec))}</td>'
                f"<td>{_chip(_label(dec['status']), colour)}</td>" + "".join(cells)
                + f'<td style="text-align:center">{n_bad}</td></tr>')
  per_dfi = "".join(f'<td style="text-align:center">{len(x.get("decompositions", []))}</td>' for x in dfis)
  counts = {}
  for x in dfis:
    counts[x["assessment"]] = counts.get(x["assessment"], 0) + 1
  summary = ", ".join(f"{_chip(_label(k), ASSESSMENT.get(k, '#6B7280'))} {v}" for k, v in sorted(counts.items()))
  a = d["analysis"]
  parts = [
    "<h2>Overview</h2>",
    (f"<p><b>{e(a['title'])}</b>, rev {e(str(a['revision']))}, {e(a['status'])}, baseline {e(a['baseline'])}, "
     f"FSC rev {e(str(a['fsc_revision']))}. AI-assisted draft (I0); content requires human review.</p>"),
    f"<p>{e(a.get('scope', ''))}</p>",
    (f"<p>{len(decs)} ASIL decompositions, {len(dfis)} dependent failure initiators ({summary}), "
     f"{len(d['measures'])} measures, {len(d['open_items'])} open items. A decomposition is accepted only when every "
     "initiator affecting it is assessed sufficient or safe by design.</p>"),
    "<h3>Decompositions against initiators</h3>",
    '<table border="1" style="border-collapse:collapse"><thead><tr><th>Decomposed FSR</th><th>Channels (elements)</th>'
    f"<th>Status</th>{head}<th>Open or insufficient</th></tr></thead><tbody>" + "".join(body)
    + f'<tr><th colspan="3" style="text-align:right">Decompositions affected</th>{per_dfi}<td></td></tr></tbody></table>',
    "<p><b>Legend.</b> Column header: the initiator's assessment, "
    + ", ".join(_chip(_label(k), v) for k, v in ASSESSMENT.items() if k != "sufficient")
    + ". A dot marks an initiator that affects the decomposition. Status: "
    + ", ".join(_chip(_label(k), v) for k, v in DECOMPOSITION.items()) + ".</p>",
    "<h3>Why each decomposition is not accepted</h3>",
    _rows((dec["fsr"], e(dec["rationale"])) for dec in decs),
    "<h3>Coupling categories (ISO 26262-9 clause 7)</h3>",
    '<table border="1" style="border-collapse:collapse"><thead><tr><th>ID</th><th>Category</th><th>Applies</th>'
    "<th>Rationale</th><th>Initiators</th></tr></thead><tbody>"
    + "".join(f"<tr><td>{e(c['id'])}</td><td>{e(c['name'])}</td><td>{'yes' if c['applicable'] else 'no'}</td>"
              f"<td>{e(c['rationale'])}</td><td>{e(', '.join(x['id'] for x in dfis if x['category'] == c['id']))}</td></tr>"
              for c in d["categories"]) + "</tbody></table>",
  ]
  return "".join(parts)


def spec(commit: str, d: dict | None = None) -> dict:
  d = d or load()
  a = d["analysis"]
  src = f"<p>Source: {e(a['id'])} rev {e(str(a['revision']))} (dfa.yaml).</p>"  # commit on the component page only
  cats = {c["id"]: c for c in d["categories"]}
  dfis_of = {}
  for x in d["dfis"]:
    for m in x.get("measures", []):
      dfis_of.setdefault(m, []).append(x["id"])
  dfi_recs = []
  for x in d["dfis"]:
    colour = ASSESSMENT.get(x["assessment"], "#6B7280")
    cat = cats.get(x["category"], {})
    dfi_recs.append({"id": x["id"], "links": list(x.get("measures", [])), "fields": {
      "name": _name(x["id"], x["description"]),
      "description": _rows([
        ("Assessment", _chip(_label(x["assessment"]), colour)),
        ("Initiator", e(x["description"])),
        ("Kind", e(_label(x["kind"]))),
        ("Category", e(f"{x['category']} {cat.get('name', '')}")),
        ("Decompositions affected", e(", ".join(x.get("decompositions", [])))),
        ("Effect", e(x["effect"])),
        ("Evidence", e(x.get("evidence", ""))),
        ("Measures", e(", ".join(x.get("measures", [])))),
        ("Rationale", e(x["rationale"])),
      ]) + src,
      f"risk_category${RISK}": FUNCTIONAL_SAFETY,
    }})
  dm_recs = [{"id": m["id"], "links": [], "fields": {
    "name": _name(m["id"], m["description"]),
    "description": _rows([
      ("Status", e(_label(m["status"]))),
      ("Measure", e(m["description"])),
      ("Reference", e(m.get("ref", ""))),
      ("Allocated to", e(", ".join(m.get("allocated_to", [])))),
      ("Initiators it addresses", e(", ".join(dfis_of.get(m["id"], [])))),
    ]) + src,
  }} for m in d["measures"]]
  internal = {x["id"] for k in ("dfis", "measures") for x in d[k]}  # FSR-0xx (FSC numbering) is not in Jama: text only
  doi_recs = [{"id": o["id"], "links": [t for t in o.get("affects", []) if t in internal], "fields": {
    "name": _name(o["id"], o["text"]),
    "description": _rows([("Status", e(_label(o["status"]))), ("Open item", e(o["text"])),
                          ("Affects", e(", ".join(o.get("affects", []))))]) + src,
    f"evidence${CHECK}": f"<p>{e(o['resolution'])}</p>" if o.get("resolution") else "",
  }} for o in d["open_items"]]
  page = f'<p>Review page: <a href="{REPO}/assurance/08-analyses/WP-A-03-dependent-failure-analysis.md">WP-A-03</a>.</p>'
  sets = [
    {"name": "Dependent failure initiators", "key": "DFI", "item_type": RISK, "records": dfi_recs,
     "description": "<p>One item per dependent failure initiator (common cause or cascading), with the decompositions it "
                    "affects, the measures against it and its assessment.</p>" + page},
    {"name": "Dependent failure measures", "key": "DM", "item_type": SM, "records": dm_recs,
     "description": "<p>The measures the initiators rely on, with their status (existing, existing but unverified, "
                    "required).</p>" + page},
    {"name": "DFA open items", "key": "DOI", "item_type": CHECK, "records": doi_recs,
     "description": "<p>Open items of the dependent failure analysis, linked to the measures and initiators they affect.</p>" + page},
  ]
  desc = (overview(d) + f"<p>Loaded from commit {commit} by tools/jama/sync_jama.py. The repository "
          "(assurance/08-analyses/fmea/analyses/dfa.yaml) is the source of these records; edits made here do not go back to it. "
          "The fault-tree AND-gate check and its shared-resource map (assurance/08-analyses/dfa) are not loaded.</p>")
  return {"component": {"name": "Dependent Failure Analysis (DFA)", "description": desc}, "sets": sets}
