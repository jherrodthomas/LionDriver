"""Build the Jama sync spec for the four FMEAs (System, SW, DFMEA, PFMEA) from assurance/08-analyses/fmea/analyses.

One Jama item of type FMEA per cause, the row of the AIAG-VDA worksheet, named "<cause ID> · <failure mode> — <cause>".
Jama's FMEA type has S, O and D as lookups and computes its own risk level and RPN; Action Priority (AIAG-VDA, the
project's rating tables) has no field, so it goes at the head of the notes and the description.
"""
from __future__ import annotations

import html
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
ANALYSES = ROOT / "assurance/08-analyses/fmea/analyses"
REVIEW = "https://github.com/jherrodthomas/LionDriver/blob/liondriver-dev/assurance/08-analyses/fmea/exports/review"
FMEA_TYPE = 156
FILES = [("system-fmea", "System FMEA", "SFM"), ("sw-fmea", "Software FMEA", "SWF"), ("dfmea", "Design FMEA (DFMEA)", "DFM"),
         ("pfmea", "Process FMEA (PFMEA)", "PFM")]
e = html.escape


def _refs(items) -> str:
  out = []
  for x in items or []:
    if isinstance(x, dict):
      ref = x.get("ref") or x.get("test") or ""
      out.append(e(x.get("description", "")) + (f" <i>({e(ref)})</i>" if ref else ""))
    else:
      out.append(e(str(x)))
  return "<ul>" + "".join(f"<li>{o}</li>" for o in out) + "</ul>" if out else "<p>None</p>"


def _name(cid: str, mode: str, cause: str) -> str:
  name = f"{cid} · {mode} — {cause}"
  return name if len(name) <= 250 else name[:249] + "…"


def hazard_map() -> dict[str, list[str]]:
  """HZ-0xx of the FMEA's HARA -> the WP-C-03 hazards H-0x that Jama holds (hara-mapping.yaml, checked by fmea_lint)."""
  d = yaml.safe_load((ROOT / "assurance/08-analyses/fmea/hara-mapping.yaml").read_text(encoding="utf-8"))
  return {row["second"]: row["wp_c03"] for row in d["hazards"]}


def causes_by_mode(docs: dict[str, dict] | None = None) -> dict[str, list[str]]:
  """FMEA failure mode ID -> its cause IDs (the Jama FMEA items are one per cause), for other analyses' links."""
  docs = docs or load()
  return {fm["id"]: [c["id"] for c in fm.get("causes", [])] for d in docs.values() for fm in d["failure_modes"]}


def load() -> dict[str, dict]:
  return {f: yaml.safe_load((ANALYSES / f"{f}.yaml").read_text(encoding="utf-8")) for f, _, _ in FILES}


def spec(lookups: dict[str, dict[int, int]], commit: str, docs: dict[str, dict] | None = None) -> dict:
  """lookups: {"severity": {1: option id, ...}, "occurrence": {...}, "detection": {...}} from the Jama picklists."""
  docs = docs or load()
  hz = hazard_map()
  causes_of = {fm["id"]: [c["id"] for c in fm.get("causes", [])] for d in docs.values() for fm in d["failure_modes"]}
  sets = []
  for f, title, key in FILES:
    d = docs[f]
    a = d["analysis"]
    elements = {s["id"]: s for s in d["structure"]}
    functions = {x["id"]: x for x in d["functions"]}
    actions = {x["id"]: x for x in d["actions"]}
    records = []
    for fm in d["failure_modes"]:
      fn = functions.get(fm["function"], {})
      effects = "".join(f"<li><b>{e(x['level'].replace('_', ' '))}</b>: {e(x['description'])}"
                        + (f" — {e(x['hazard'])}, S {x['severity']}" if x.get("hazard") else "") + "</li>" for x in fm["effects"])
      for c in fm.get("causes", []):
        acts = [actions[i] for i in c.get("actions", []) if i in actions]
        revised = next((x["revised"] for x in reversed(acts) if x.get("revised")), None)
        msr = c.get("msr") or {}
        note = [f"<p><b>Action priority (AIAG-VDA): {e(str(c['ap']))}</b> (S {fm['severity']}, O {c['occurrence']}, D {c['detection']})</p>"]
        if msr:
          note.append(f"<p><b>MSR:</b> S {msr.get('severity_after')}, F {msr.get('frequency')}, M {msr.get('monitoring')}, AP {e(str(msr.get('ap')))}. "
                      f"{e(msr.get('diagnostic', ''))} {e(msr.get('system_response', ''))}</p>")
        if c.get("rationale"):
          note.append(f"<p><b>Rating rationale:</b> {e(c['rationale'])}</p>")
        if fm.get("notes"):
          note.append(f"<p><b>Notes:</b> {e(str(fm['notes']))}</p>")
        fields = {
          "name": _name(c["id"], fm["failure_mode"], c["description"]),
          "description": (f"<p><b>Failure mode {e(fm['id'])}:</b> {e(fm['failure_mode'])} ({e(fm['guideword'])})</p>"
                          f"<p><b>Element:</b> {e(fm['element'])} {e(elements.get(fm['element'], {}).get('name', ''))}</p>"
                          f"<p><b>Safety mechanisms:</b></p>{_refs(fm.get('safety_mechanisms'))}" + "".join(note)
                          + f"<p>Source: {e(a['id'])} rev {e(str(a['revision']))} ({f}.yaml).</p>"),
          f"function_or_performance_standard${FMEA_TYPE}": f"<p>{e(fm['function'])}: {e(fn.get('description', ''))}</p>"
                                                           + (f"<p>Requirements: {e(', '.join(fn['requirements']))}</p>" if fn.get("requirements") else ""),
          f"potential_failure_effect${FMEA_TYPE}": f"<ul>{effects}</ul>",
          f"potential_causes_of_failure${FMEA_TYPE}": f"<p>{e(c['description'])}</p>"
                                                      + (f"<p>Linked failure mode: {e(c['linked_failure_mode'])}</p>" if c.get("linked_failure_mode") else ""),
          f"existing_designprocess_controls${FMEA_TYPE}": f"<p><b>Prevention</b></p>{_refs(c.get('prevention_controls'))}"
                                                          f"<p><b>Detection</b></p>{_refs(c.get('detection_controls'))}",
          f"severity${FMEA_TYPE}": lookups["severity"][int(fm["severity"])],
          f"occurrence${FMEA_TYPE}": lookups["occurrence"][int(c["occurrence"])],
          f"detection${FMEA_TYPE}": lookups["detection"][int(c["detection"])],
          f"recommended_mitigations${FMEA_TYPE}": "".join(f"<p><b>{e(x['id'])}</b> ({e(x['kind'])}, {e(x['status'])}): "
                                                          f"{e(x['description'])}</p>" for x in acts) or "<p>None</p>",
          f"mitigating_actions_taken${FMEA_TYPE}": "".join(f"<p><b>{e(x['id'])}:</b> {e(str(x['evidence']))}</p>" for x in acts
                                                           if x["status"] == "completed" and x.get("evidence")) or "<p>None recorded</p>",
          f"notesadditional${FMEA_TYPE}": "".join(note),
          f"persons_responsible${FMEA_TYPE}": ", ".join(sorted({x["owner"] for x in acts if x.get("owner")})),
        }
        if revised:
          fields[f"mitigated_severity${FMEA_TYPE}"] = lookups["severity"][int(revised["severity"])]
          fields[f"mitigated_occurrence${FMEA_TYPE}"] = lookups["occurrence"][int(revised["occurrence"])]
          fields[f"mitigated_detection${FMEA_TYPE}"] = lookups["detection"][int(revised["detection"])]
        mode_hazards = sorted({h for x in fm["effects"] if x.get("hazard") for h in hz.get(x["hazard"], [])})
        links = list(causes_of.get(c.get("linked_failure_mode"), [])) + mode_hazards + list(fn.get("requirements", []))
        records.append({"id": c["id"], "fields": fields, "links": links})
    sets.append({"name": title, "key": key, "item_type": FMEA_TYPE, "records": records,
                 "description": (f"<p><b>{e(a['title'])}</b>, rev {e(str(a['revision']))}, {e(a['status'])}, baseline {e(a['baseline'])}, "
                                 f"rating tables {e(a['rating_tables'])}.</p><p>{e(a.get('scope', ''))}</p>"
                                 f"<p>Review page: <a href=\"{REVIEW}/{f}.md\">{f}.md</a>. One item per cause (worksheet row).</p>")})
  desc = ("<p>The project's four FMEAs (AIAG-VDA 2019), one item per cause. Severity, occurrence and detection are the rated "
          "values; <b>Action Priority</b> (the project's rating tables) is in each item's notes, because Jama computes RPN, not AP. "
          "Mitigated S/O/D are the ratings after a completed action, where the analysis records them.</p>"
          f"<p>Loaded from commit {commit} by tools/jama/sync_jama.py. The repository (assurance/08-analyses/fmea/analyses) is the "
          "source of these records; edits made here do not go back to it.</p>")
  return {"component": {"name": "Failure Mode and Effects Analyses (FMEA)", "description": desc}, "sets": sets}
