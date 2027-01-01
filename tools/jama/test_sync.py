#!/usr/bin/env python3
"""Tests for the Jama sync: an in-memory fake Jama, no network."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dfa_source
import fmea_source
import fta_source
import hatara_source
import stpa_source
from sync import Syncer, record_id


class FakeJama:
  def __init__(self, items=None):
    self.items = list(items or [])
    self.rels = []
    self.calls = []
    self.next = 1000

  def get_all(self, path, **params):
    if path == "/items":
      return self.items
    if path.endswith("/downstreamrelationships"):
      src = int(path.split("/")[2])
      return [r for r in self.rels if r["fromItem"] == src]
    raise AssertionError(path)

  def relationships(self, project):
    return list(self.rels)

  def create(self, path, body):
    self.calls.append(("POST", path))
    self.next += 1
    if path == "/relationships":
      self.rels.append(dict(body))
    else:
      self.items.append({"id": self.next, "itemType": body["itemType"], "location": body["location"], "fields": dict(body["fields"])})
    return self.next

  def patch_fields(self, iid, fields, present=None):
    self.calls.append(("PATCH", iid, tuple(sorted(fields))))
    next(i for i in self.items if i["id"] == iid)["fields"].update(fields)

  def delete(self, path):
    self.calls.append(("DELETE", path))
    iid = int(path.split("/")[-1])
    self.items = [i for i in self.items if i["id"] != iid]


SPEC = {"component": {"name": "C", "description": "d"},
        "sets": [{"name": "S", "key": "K", "item_type": 156, "records": [
          {"id": "A-1.C1", "fields": {"name": "A-1.C1 · one", "description": "x"}, "links": ["A-2.C1", "H-01", "NOPE-1"]},
          {"id": "A-2.C1", "fields": {"name": "A-2.C1 · two", "description": "y"}, "links": []}]}]}
HAZARD = {"id": 7, "itemType": 207, "location": {"parent": {"item": 1}}, "fields": {"name": "H-01 · Excessive lateral motion"}}


class TestSync(unittest.TestCase):
  def test_record_id(self):
    self.assertEqual(record_id("SFM-001.C1 · Steering — cause"), "SFM-001.C1")
    self.assertIsNone(record_id("Functional Insufficiencies"))

  def test_first_run_creates_and_links(self):
    j = FakeJama([HAZARD])
    rep = Syncer(j, 69, log=lambda *_: None).run(SPEC)
    self.assertEqual(len(rep.created), 4)  # component, set, two records
    self.assertEqual(rep.links_added, 2)
    self.assertEqual(rep.links_missing_target, {"NOPE-1"})

  def test_second_run_changes_nothing(self):
    j = FakeJama([HAZARD])
    Syncer(j, 69, log=lambda *_: None).run(SPEC)
    n = len(j.calls)
    rep = Syncer(j, 69, log=lambda *_: None).run(SPEC)
    self.assertEqual((rep.created, rep.updated, rep.links_added), ([], [], 0))
    self.assertEqual(len(j.calls), n)

  def test_changed_field_is_patched(self):
    j = FakeJama()
    Syncer(j, 69, log=lambda *_: None).run(SPEC)
    spec = {**SPEC, "sets": [{**SPEC["sets"][0], "records": [{**SPEC["sets"][0]["records"][0],
                                                              "fields": {"name": "A-1.C1 · one", "description": "new"}}]}]}
    rep = Syncer(j, 69, log=lambda *_: None).run(spec)
    self.assertEqual(rep.updated, ["A-1.C1"])
    self.assertIn(("PATCH", next(i["id"] for i in j.items if i["fields"]["name"].startswith("A-1.C1")), ("description",)), j.calls)

  def test_prune_deletes_only_records_gone_from_the_set(self):
    j = FakeJama([HAZARD])
    Syncer(j, 69, log=lambda *_: None).run(SPEC)
    one = {**SPEC, "sets": [{**SPEC["sets"][0], "records": SPEC["sets"][0]["records"][:1]}]}
    self.assertEqual(Syncer(j, 69, log=lambda *_: None).run(one).deleted, [])
    rep = Syncer(j, 69, log=lambda *_: None).run(one, prune=True)
    self.assertEqual(rep.deleted, ["A-2.C1"])
    self.assertIn(HAZARD, j.items)

  def test_jama_rewrites_are_not_changes(self):
    j = FakeJama()
    spec = {**SPEC, "sets": [{**SPEC["sets"][0], "records": [{"id": "A-1.C1", "fields": {"name": "A-1.C1 · one", "description": "car&#x27;s",
                                                                                        "notes": ""}, "links": []}]}]}
    Syncer(j, 69, log=lambda *_: None).run(spec)
    it = next(i for i in j.items if i["fields"]["name"].startswith("A-1.C1"))
    it["fields"]["description"] = "car's"  # Jama unescapes
    it["fields"].pop("notes", None)  # and drops empty fields
    rep = Syncer(j, 69, log=lambda *_: None).run(spec)
    self.assertEqual(rep.updated, [])

  def test_br_rewrite_is_not_a_change(self):
    j = FakeJama()
    Syncer(j, 69, log=lambda *_: None).run(SPEC)
    comp = next(i for i in j.items if i["fields"]["name"] == "C")
    comp["fields"]["description"] = "a<br />b"
    spec = {**SPEC, "component": {"name": "C", "description": "a<br>b"}}
    self.assertEqual(Syncer(j, 69, log=lambda *_: None).run(spec).updated, [])

  def test_dry_run_writes_nothing(self):
    j = FakeJama()
    Syncer(j, 69, dry_run=True, log=lambda *_: None).run(SPEC)
    self.assertEqual(j.calls, [])


class TestFmeaSource(unittest.TestCase):
  def test_one_record_per_cause_with_valid_names(self):
    lk = {k: {v: 100 + v for v in range(1, 11)} for k in ("severity", "occurrence", "detection")}
    docs = fmea_source.load()
    spec = fmea_source.spec(lk, "abc", docs)
    for s, (f, _, key) in zip(spec["sets"], fmea_source.FILES, strict=True):
      causes = [c["id"] for fm in docs[f]["failure_modes"] for c in fm.get("causes", [])]
      self.assertEqual([r["id"] for r in s["records"]], causes)
      self.assertTrue(all(key in r["id"] for r in s["records"]))
      for r in s["records"]:
        self.assertEqual(record_id(r["fields"]["name"]), r["id"])
        self.assertLessEqual(len(r["fields"]["name"]), 250)
        self.assertIn("Action priority", r["fields"]["notesadditional$156"])


class TestDfaSource(unittest.TestCase):
  def test_records_links_and_matrix(self):
    d = dfa_source.load()
    spec = dfa_source.spec("abc", d)
    ids = {s["key"]: [r["id"] for r in s["records"]] for s in spec["sets"]}
    self.assertEqual(ids["DFI"], [x["id"] for x in d["dfis"]])
    self.assertEqual(ids["DM"], [x["id"] for x in d["measures"]])
    self.assertEqual(ids["DOI"], [x["id"] for x in d["open_items"]])
    known = {i for v in ids.values() for i in v}
    for s in spec["sets"]:
      for r in s["records"]:
        self.assertEqual(record_id(r["fields"]["name"]), r["id"])
        self.assertLessEqual(len(r["fields"]["name"]), 250)
        self.assertTrue(set(r["links"]) <= known, f"{r['id']} links outside the DFA: {set(r['links']) - known}")
    page = spec["component"]["description"]
    for x in d["decompositions"]:
      self.assertIn(f">{x['fsr']}</th>", page)
    self.assertEqual(page.count("●"), sum(len(x["decompositions"]) for x in d["dfis"]))


class TestHataraSource(unittest.TestCase):
  def test_records_and_overview(self):
    hm = hatara_source.m.Model()
    spec = hatara_source.spec("abc", {"H-01": 7, "IX-01": 8}, 69, hm)
    recs = spec["sets"][0]["records"]
    self.assertEqual([r["id"] for r in recs], [ix["id"] for ix in hm.ix])
    for r in recs:
      self.assertEqual(record_id(r["fields"]["name"]), r["id"])
    page = spec["component"]["description"]
    self.assertEqual(page.count("<h2>Overview</h2>"), 1)
    self.assertEqual(page.count("<h2>Method</h2>"), 1)
    for h in hm.hz:
      self.assertIn(f"{h}", page)
    self.assertIn('href="https://qqxzv.jamacloud.com/perspective.req#/items/7?projectId=69">H-01</a>', page)
    self.assertNotIn("items/None", page)


class TestFtaSource(unittest.TestCase):
  def test_one_item_per_node_and_links(self):
    trees, solver, fmap = fta_source.load()
    spec = fta_source.spec("abc", (trees, solver, fmap))
    self.assertEqual([s["name"] for s in spec["sets"]], [f"SG-0{i} fault tree" for i in range(1, 9)])
    ids = [r["id"] for s in spec["sets"] for r in s["records"]]
    self.assertEqual(len(ids), len(set(ids)))
    known = set(ids)
    for s in spec["sets"]:
      for r in s["records"]:
        self.assertEqual(record_id(r["fields"]["name"]), r["id"])
        tree_links = [t for t in r["links"] if re.match(r"^(TE|G|BE|UE)", t)]
        self.assertTrue(set(tree_links) <= known, f"{r['id']}: {set(tree_links) - known}")
    for t in trees:
      n = len(solver.cut_sets(t.root))
      set_page = next(s for s in spec["sets"] if s["name"].startswith(t.goal))["description"]
      self.assertIn(f"{n} minimal cut sets", set_page)
      self.assertEqual(set_page.count("<tr><td>"), n)


class TestStpaSource(unittest.TestCase):
  def test_records_links_and_matrix(self):
    S = stpa_source.load()
    spec = stpa_source.spec("abc", S)
    ids = {s["key"]: [r["id"] for r in s["records"]] for s in spec["sets"]}
    self.assertEqual(sorted(ids["UCA"]), sorted(S.ucas))
    self.assertEqual(sorted(ids["LS"]), sorted(S.scen))
    for s in spec["sets"]:
      for r in s["records"]:
        self.assertEqual(record_id(r["fields"]["name"]), r["id"])
        self.assertLessEqual(len(r["fields"]["name"]), 250)
        self.assertNotIn("H-STPA-1", r["links"])   # linked as H-09, the HARA hazard Jama holds
    page = spec["component"]["description"]
    for uid in S.ucas:
      self.assertIn(f">{uid}</span>", page)


if __name__ == "__main__":
  unittest.main()
