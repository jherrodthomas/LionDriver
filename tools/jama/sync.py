"""Idempotent one-way sync of repository records into a Jama project.

A *spec* describes one top-level component with its sets, and each set's records:

  {"component": {"name": ..., "description": ...},
   "sets": [{"name": ..., "key": "SFM", "item_type": 156, "description": ...,
             "records": [{"id": "SFM-001.C1", "fields": {...}, "links": ["SWF-030.C1", "TSR-512"]}]}]}

Records are matched to Jama items by their ID, read from the item's name prefix "<ID> · ". Matching by name works for
every item type, including types whose external-ID field is read-only. A run creates what is missing, updates fields
that differ, and adds missing "Relate" links to any item in the project whose ID is known (other synced records, or
items named "<ID> · ..." anywhere in the project). It never deletes unless prune=True, and then only items and links
inside the synced sets.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass, field

RELATE = 4
ID_RE = re.compile(r"^([A-Z][A-Za-z0-9.\-]*[0-9A-Za-z])\s+·\s")


def record_id(name: str) -> str | None:
  m = ID_RE.match(name or "")
  return m.group(1) if m else None


@dataclass
class Report:
  created: list = field(default_factory=list)
  updated: list = field(default_factory=list)
  unchanged: int = 0
  links_added: int = 0
  links_missing_target: set = field(default_factory=set)
  deleted: list = field(default_factory=list)

  def summary(self) -> str:
    return (f"created {len(self.created)}, updated {len(self.updated)}, unchanged {self.unchanged}, links added {self.links_added}, "
            f"link targets not in Jama {len(self.links_missing_target)}, deleted {len(self.deleted)}")


def _norm(v):
  """Compare values as Jama stores them: it unescapes entities such as &#x27; in rich text, writes <br> as <br />
  and drops empty fields."""
  if v is None:
    return ""
  if isinstance(v, str):
    return re.sub(r"<br\s*/?>", "<br />", re.sub(r"\s+", " ", html.unescape(v))).strip()
  return v


class Syncer:
  def __init__(self, client, project: int, dry_run: bool = False, log=print):
    self.c, self.project, self.dry, self.log = client, project, dry_run, log
    self.report = Report()
    self._items = None

  def items(self) -> list[dict]:
    if self._items is None:
      self._items = self.c.get_all("/items", project=self.project)
    return self._items

  def index(self) -> dict[str, int]:
    """ID -> item id for every item in the project named '<ID> · ...' or carrying an external ID."""
    out = {}
    for it in self.items():
      f = it.get("fields", {})
      for k, v in f.items():
        if k.startswith("external_id") and isinstance(v, str) and v:
          out.setdefault(v, it["id"])
      rid = record_id(f.get("name", ""))
      if rid:
        out.setdefault(rid, it["id"])
    return out

  def _children(self, parent: dict) -> list[dict]:
    key, val = next(iter(parent.items()))
    return [it for it in self.items() if it["location"]["parent"].get(key) == val]

  def _ensure(self, parent: dict, name: str, body: dict, fields: dict) -> int:
    for it in self._children(parent):
      if it["fields"].get("name") == name:
        self._update(it, fields, name)
        return it["id"]
    return self._create({**body, "location": {"parent": parent}, "fields": {"name": name, **fields}}, name)

  def _create(self, body: dict, label: str) -> int:
    self.report.created.append(label)
    if self.dry:
      self.log(f"create {label}")
      return -len(self.report.created)
    iid = self.c.create("/items", {"project": self.project, **body})
    self._items.append({"id": iid, "itemType": body["itemType"], "location": body["location"], "fields": body["fields"]})
    return iid

  def _update(self, it: dict, fields: dict, label: str) -> None:
    diff = {k: v for k, v in fields.items() if _norm(it["fields"].get(k)) != _norm(v)}
    if not diff:
      self.report.unchanged += 1
      return
    self.report.updated.append(label)
    if self.dry:
      self.log(f"update {label}: {', '.join(sorted(diff))}")
      return
    self.c.patch_fields(it["id"], diff, present=set(it["fields"]))
    it["fields"].update(diff)

  def run(self, spec: dict, prune: bool = False) -> Report:
    comp = spec["component"]
    cid = self._ensure({"project": self.project}, comp["name"], {"itemType": 30}, {"description": comp.get("description", "")})
    wanted_links: list[tuple[int, str]] = []
    synced_sets = []
    for s in spec["sets"]:
      sid = self._ensure({"item": cid}, s["name"], {"itemType": 31, "childItemType": s["item_type"]},
                         {"setKey": s["key"], "description": s.get("description", "")})
      synced_sets.append(sid)
      existing = {record_id(it["fields"].get("name", "")): it for it in self._children({"item": sid})}
      seen = set()
      for rec in s["records"]:
        name = rec["fields"]["name"]
        assert record_id(name) == rec["id"], f"name of {rec['id']} must start with '{rec['id']} · '"
        seen.add(rec["id"])
        it = existing.get(rec["id"])
        if it:
          self._update(it, rec["fields"], rec["id"])
          iid = it["id"]
        else:
          iid = self._create({"itemType": s["item_type"], "location": {"parent": {"item": sid}}, "fields": rec["fields"]}, rec["id"])
        wanted_links += [(iid, t) for t in rec.get("links", [])]
      if prune:
        for rid, it in existing.items():
          if rid not in seen:
            self.report.deleted.append(rid or it["fields"].get("name"))
            if not self.dry:
              self.c.delete(f"/items/{it['id']}")
    self._links(wanted_links)
    return self.report

  def _links(self, wanted: list[tuple[int, str]]) -> None:
    idx = self.index()
    have: dict[int, set] = {}
    if any(src > 0 for src, _ in wanted):
      for r in self.c.relationships(self.project):
        have.setdefault(r["fromItem"], set()).add(r["toItem"])
    for src, tgt in wanted:
      to = idx.get(tgt)
      if to is None:
        self.report.links_missing_target.add(tgt)
        continue
      if src < 0:  # dry run: item not created yet
        self.report.links_added += 1
        continue
      have.setdefault(src, set())
      if to in have[src] or to == src:
        continue
      self.report.links_added += 1
      if not self.dry:
        self.c.create("/relationships", {"fromItem": src, "toItem": to, "relationshipType": RELATE})
      have[src].add(to)
