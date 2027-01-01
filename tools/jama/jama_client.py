"""Minimal Jama Connect REST v1 client (standard library only).

Authentication, in order:
  - JAMA_USER and JAMA_PASSWORD in the environment: HTTP basic auth;
  - JAMA_TOKEN: a bearer token (from Jama API credentials, client-credentials flow);
  - neither: no Authorization header, for an environment whose HTTPS proxy adds the credential (Claude Code cloud
    sessions with a saved network secret for the Jama host).
"""
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request


class JamaError(RuntimeError):
  pass


class JamaClient:
  def __init__(self, base_url: str, timeout: float = 60.0):
    self.base = base_url.rstrip("/") + "/rest/v1"
    self.timeout = timeout
    self.headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if os.environ.get("JAMA_USER") and os.environ.get("JAMA_PASSWORD"):
      pair = f"{os.environ['JAMA_USER']}:{os.environ['JAMA_PASSWORD']}".encode()
      self.headers["Authorization"] = "Basic " + base64.b64encode(pair).decode()
    elif os.environ.get("JAMA_TOKEN"):
      self.headers["Authorization"] = "Bearer " + os.environ["JAMA_TOKEN"]

  def request(self, method: str, path: str, body=None, params: dict | None = None) -> dict:
    url = self.base + path + ("?" + urllib.parse.urlencode(params, doseq=True) if params else "")
    data = None if body is None else json.dumps(body).encode()
    for attempt in range(4):
      req = urllib.request.Request(url, data=data, method=method, headers=self.headers)
      try:
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
          raw = r.read()
          return json.loads(raw) if raw else {}
      except urllib.error.HTTPError as e:
        text = e.read().decode(errors="replace")
        if e.code == 429 and attempt < 3:
          time.sleep(2 ** attempt)
          continue
        raise JamaError(f"{method} {path}: HTTP {e.code}: {text[:500]}") from None
    raise JamaError(f"{method} {path}: rate limited")

  def get(self, path: str, **params) -> dict:
    return self.request("GET", path, params=params or None)

  def get_all(self, path: str, **params) -> list[dict]:
    out, start = [], 0
    while True:
      page = self.get(path, startAt=start, maxResults=50, **params)
      data = page.get("data", [])
      out += data
      info = page.get("meta", {}).get("pageInfo", {})
      start += len(data)
      if not data or start >= info.get("totalResults", 0):
        return out

  def relationships(self, project: int) -> list[dict]:
    """Every relationship in the project (cursor pagination by lastId)."""
    out, last = [], 0
    while True:
      data = self.get("/relationships", project=project, lastId=last, maxResults=50).get("data", [])
      if not data:
        return out
      out += data
      last = data[-1]["id"]

  def create(self, path: str, body: dict) -> int:
    r = self.request("POST", path, body)
    return int(r["meta"]["location"].rstrip("/").split("/")[-1])

  def patch_fields(self, item_id: int, fields: dict, present: set | None = None) -> None:
    """present: the field names the item already has; Jama rejects "replace" on a field it omitted (an empty one)."""
    ops = [{"op": "replace" if present is None or k in present else "add", "path": f"/fields/{k}", "value": v} for k, v in fields.items()]
    if ops:
      self.request("PATCH", f"/items/{item_id}", ops)

  def delete(self, path: str) -> None:
    self.request("DELETE", path)
