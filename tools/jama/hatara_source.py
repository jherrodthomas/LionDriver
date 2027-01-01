"""Build the Jama sync spec for the HATARA (assurance/02-concept/hatara/hatara_model.py).

One component whose page is the overview (the hazard x threat matrix with the interactions on it, then the interaction
table, then how the section follows the HATARA method), and one set of the safety-security interactions IX-nn (Jama
type Risk), each linked to the records it ties that Jama holds.

The method is from J. Thomas, "HATARA: A Novel Approach by Fusion of HARA and TARA for System Safety and Security
Analysis", IJISRT 9(2), Feb. 2024, doi:10.5281/zenodo.10665073.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assurance/02-concept/hatara"))
import hatara_model as m

RISK = 204
DRAFT = 566  # status option
CATEGORY = {"safety → security": 1004, "security → safety": 1003, "both": 999}  # risk_category$204: Security, Functional Safety, Unassigned
LINK = "https://qqxzv.jamacloud.com/perspective.req#/items/{}?projectId={}"
KIND_COLOUR = {"dep": "#0F766E", "reinf": "#16A34A", "anta": "#DC2626"}
RISK_COLOUR = {5: "#DC2626", 4: "#F97316", 3: "#F59E0B"}
CELL = "border:1px solid #CBD5E1;padding:3px"
GROUPS = [("Hazards / safety goals", r"^(H|SG)-"), ("Threats / cyber goals", r"^(TS|CSG|DS)-"),
          ("Requirements", r"^(TSR|FSR|CSR|SWSR|HWSR)-"), ("Other", r"^(?!(H|SG|TS|CSG|DS|TSR|FSR|CSR|SWSR|HWSR)-)")]
STEPS = [("1 Conceptual framework", "This component and its page"),
         ("2 Identification of scope", "Item definition; HARA and TARA scope"),
         ("3 Data collection", "HARA, SOTIF and TARA records loaded from the repository"),
         ("4 Risk analysis", "HARA hazardous events and ASILs; TARA threat scenarios and risk values"),
         ("5 Integration of findings", ("<b>This section:</b> the safety–security interactions, cross-referenced to hazards, "
                                        "goals, threats and requirements")),
         ("6 Mitigation strategy development", "Each interaction's \"What follows\" and its related requirements (TSR, FSR, CSR)"),
         ("7 Documentation and reporting", "Repository: assurance/02-concept/hatara (hatara-interactions.md, Figures 1 and 2)"),
         ("8 Review and continuous improvement", "Draft; reviewed by the HARA owner (safety side) and the TARA owner (security side)")]
e = html.escape


class Refs:
  """Hyperlinks to Jama items by record ID; an ID with no Jama item stays text."""

  def __init__(self, index: dict[str, int], project: int):
    self.index, self.project = index, project

  def url(self, rid: str) -> str | None:
    iid = self.index.get(rid)
    return LINK.format(iid, self.project) if iid and iid > 0 else None

  def a(self, rid: str, text: str | None = None, style: str = "") -> str:
    u = self.url(rid)
    body = text if text is not None else e(rid)
    if not u:
      return body
    st = f' style="{style}"' if style else ""
    return f'<a{st} href="{u}">{body}</a>'


def _chip(refs: Refs, ix: dict) -> str:
  return refs.a(ix["id"], f'<span style="background-color:{KIND_COLOUR[ix["kind"]]};color:#ffffff;padding:1px 4px;'
                          f'border-radius:3px;font-weight:bold">{ix["id"]}</span>')


def overview(hm, refs: Refs) -> str:
  ixs = hm.ix
  hz = sorted(hm.hz)
  tss = sorted(hm.tara.ts, key=lambda x: int(x[3:]))

  def on(code):
    return " ".join(_chip(refs, ix) for ix in ixs if code in ix["ties"])

  mx = [f'<table style="border-collapse:collapse"><thead><tr><th style="{CELL}">Hazard \\ threat</th>']
  for ts in tss:
    r = hm.tara.risk[ts]["risk"]
    mx.append(f'<th style="{CELL};background-color:{RISK_COLOUR.get(r, "#94A3B8")};color:#ffffff">'
              f'{refs.a(ts, style="color:#ffffff")}<br>risk {r}</th>')
  mx.append(f'<th style="{CELL}">Interactions on the hazard</th></tr></thead><tbody>')
  for h in hz:
    mx.append(f'<tr><th style="{CELL};text-align:left">{refs.a(h)} {e(hm.hz[h])}</th>')
    for ts in tss:
      both = " ".join(_chip(refs, ix) for ix in ixs if h in ix["ties"] and ts in ix["ties"])
      fill = "background-color:#DBEAFE;" if (h, ts) in hm.links else ""
      mx.append(f'<td style="{CELL};text-align:center;{fill}">{both or ("●" if fill else "")}</td>')
    mx.append(f'<td style="{CELL};text-align:center">{on(h)}</td></tr>')
  mx.append(f'<tr><th style="{CELL};text-align:left">Interactions on the threat</th>'
            + "".join(f'<td style="{CELL};text-align:center">{on(ts)}</td>' for ts in tss)
            + f'<td style="{CELL}"></td></tr></tbody></table>')
  legend = ('<p><span style="background-color:#DBEAFE;padding:1px 6px">●</span> WP-C-09 §3 links the threat to the hazard '
            "(a damage scenario carries it). A chip in a cell is an interaction that ties both. Chip colour: "
            + " ".join(f'<span style="background-color:{KIND_COLOUR[k]};color:#ffffff;padding:1px 4px;border-radius:3px">'
                       f"{m.KINDS[k]}</span>" for k in ("anta", "reinf", "dep"))
            + ". Column header colour: TARA risk value (red 5, orange 4, amber 3).</p>")
  rows = []
  for ix in ixs:
    cells = [refs.a(ix["id"]), e(ix["title"]), e(m.KINDS[ix["kind"]]), e(ix["dir"])]
    cells += [", ".join(refs.a(t) for t in ix["ties"] if re.match(p, t)) or "—" for _, p in GROUPS]
    cells.append(e("; ".join(s for s, _ in hm.status(ix))))
    rows.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
  kinds = {k: sum(ix["kind"] == k for ix in ixs) for k in m.KINDS}
  n_link = sum((h, ts) in hm.links for h in hz for ts in tss)
  head = ["ID", "Interaction", "Type", "Direction"] + [g for g, _ in GROUPS] + ["Status"]
  return (f"<h2>Overview</h2><p>{len(hz)} hazards × {len(tss)} threat scenarios; the TARA links {n_link} pairs.</p>"
          + "".join(mx) + legend
          + f"<h3>Interactions</h3><p>{len(ixs)} interactions: " + ", ".join(f"{n} {m.KINDS[k].lower()}" for k, n in kinds.items())
          + ". Each ID opens the item; linked references open the Jama record. References without a link are not in Jama.</p>"
          + "<table><thead><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def method() -> str:
  return ("<h2>Method</h2><p>Safety–security interaction analysis after the HATARA method: J. Thomas, \"HATARA: A Novel Approach "
          "by Fusion of HARA and TARA for System Safety and Security Analysis\", IJISRT 9(2), Feb. 2024, doi:10.5281/zenodo.10665073. "
          "It applies the method's integrated process (Fig. 1 of the paper) to the item's own HARA and TARA.</p>"
          "<table><thead><tr><th>HATARA step</th><th>Where it is in this project</th></tr></thead><tbody>"
          + "".join(f"<tr><td>{e(a)}</td><td>{b}</td></tr>" for a, b in STEPS) + "</tbody></table>"
          "<p>Each interaction has a type after Kriaa et al.: conditional dependency, mutual reinforcement or antagonism. "
          "Independent pairs are not listed.</p>")


def spec(commit: str, index: dict[str, int], project: int = 69, hm=None) -> dict:
  """index: record ID -> Jama item id for the project (Syncer.index()), used for the page's hyperlinks."""
  hm = hm or m.Model()
  refs = Refs(index, project)
  records = []
  for ix in hm.ix:
    rows = [("ID", ix["id"]), ("Type", m.KINDS[ix["kind"]]), ("Direction", ix["dir"]), ("Ties", ", ".join(ix["ties"])),
            ("Not in Jama", ", ".join(t for t in ix["ties"] if t not in index) or "—"),
            ("Status", "; ".join(s for s, _ in hm.status(ix))), ("Source", "assurance/02-concept/hatara")]
    desc = (f"<p><strong>Safety side.</strong> {e(ix['safety'])}</p><p><strong>Security side.</strong> {e(ix['security'])}</p>"
            f"<p><strong>What follows.</strong> {e(ix['follows'])}</p><p><strong>Source record</strong></p><table><tbody>"
            + "".join(f"<tr><th>{e(k)}</th><td>{e(v)}</td></tr>" for k, v in rows) + "</tbody></table>")
    records.append({"id": ix["id"], "links": list(ix["ties"]), "fields": {
      "name": f"{ix['id']} · {ix['title']}", "description": desc, "status": DRAFT,
      f"risk_category${RISK}": CATEGORY[ix["dir"]], f"external_id${RISK}": ix["id"]}})
  desc = (overview(hm, refs) + method()
          + f"<p>Loaded from commit {commit} by tools/jama/sync_jama.py. The repository (assurance/02-concept/hatara/hatara_model.py) "
          "is the source of these records; edits made here do not go back to it. Built with Claude (AI-drafted); the analysis has "
          "had no verification review.</p>")
  return {"component": {"name": "Hazard and Threat Analysis and Risk Assessment (HATARA)", "description": desc},
          "sets": [{"name": "Safety–Security Interactions", "key": "IX", "item_type": RISK, "records": records,
                    "description": "<p>One item per safety–security interaction, linked to the hazards, goals, threats and "
                                   "requirements it ties that Jama holds. The overview is on the HATARA component page.</p>"}]}
