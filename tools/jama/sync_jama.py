#!/usr/bin/env python3
"""Sync repository analyses into the Jama project (one way: repository -> Jama).

Usage:
  tools/jama/sync_jama.py {fmea,dfa,hatara,fta,stpa} [--dry-run] [--prune]

  --dry-run  show what would be created or updated, change nothing
  --prune    also delete items in the synced sets whose record no longer exists in the repository

Reads JAMA_URL (default https://qqxzv.jamacloud.com) and JAMA_PROJECT (default 69). Authentication: see jama_client.py.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dfa_source
import fmea_source
import fta_source
import hatara_source
import stpa_source
from jama_client import JamaClient
from sync import Syncer

ROOT = Path(__file__).resolve().parents[2]


def lookups(client: JamaClient, item_type: int) -> dict[str, dict[int, int]]:
  """Map rating value -> picklist option id for the severity, occurrence and detection fields of an item type."""
  out = {}
  for f in client.get(f"/itemtypes/{item_type}")["data"]["fields"]:
    short = f["name"].split("$")[0]
    if short in ("severity", "occurrence", "detection"):
      opts = client.get_all(f"/picklists/{f['pickList']}/options")
      out[short] = {int(o.get("value") or o["name"].split()[0]): o["id"] for o in opts}
  return out


def main(argv=None) -> int:
  ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  ap.add_argument("source", choices=["fmea", "dfa", "hatara", "fta", "stpa"])
  ap.add_argument("--dry-run", action="store_true")
  ap.add_argument("--prune", action="store_true")
  args = ap.parse_args(argv)
  client = JamaClient(os.environ.get("JAMA_URL", "https://qqxzv.jamacloud.com"))
  project = int(os.environ.get("JAMA_PROJECT", "69"))
  commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
  syncer = Syncer(client, project, dry_run=args.dry_run)
  if args.source == "fmea":
    spec = fmea_source.spec(lookups(client, fmea_source.FMEA_TYPE), commit)
  elif args.source == "dfa":
    spec = dfa_source.spec(commit)
  elif args.source == "fta":
    spec = fta_source.spec(commit)
  elif args.source == "stpa":
    spec = stpa_source.spec(commit)
  else:
    spec = hatara_source.spec(commit, syncer.index(), project)
  rep = syncer.run(spec, prune=args.prune)
  print(("dry run: " if args.dry_run else "") + rep.summary())
  if rep.links_missing_target:
    print("link targets not in Jama: " + ", ".join(sorted(rep.links_missing_target)))
  return 0


if __name__ == "__main__":
  sys.exit(main())
