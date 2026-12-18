#!/usr/bin/env python3
"""Upload a local file to a GitHub repo via Contents API.
Usage: gh_upload.py <owner/repo> <repo_path> <local_file> <commit_message> [branch]
Needs env var GH_TOKEN.
"""
import base64
import json
import os
import sys
import urllib.request

OWNER_REPO = sys.argv[1]
REPO_PATH = sys.argv[2]
LOCAL = sys.argv[3]
MSG = sys.argv[4]
BRANCH = sys.argv[5] if len(sys.argv) > 5 else "main"
TOKEN = os.environ["GH_TOKEN"]

API = "https://api.github.com/repos/%s/contents/%s" % (OWNER_REPO, REPO_PATH)


def req(method, url, data=None):
    r = urllib.request.Request(url, method=method)
    r.add_header("Authorization", "Bearer " + TOKEN)
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("User-Agent", "gh-upload")
    if data is not None:
        b = json.dumps(data).encode()
        r.add_header("Content-Type", "application/json")
        r.data = b
    with urllib.request.urlopen(r, timeout=60) as resp:
        return json.loads(resp.read().decode())


# get existing sha if the file exists
sha = None
try:
    branch = BRANCH
    meta = req("GET", API + "?ref=" + branch)
    sha = meta.get("sha")
except Exception:
    sha = None

with open(LOCAL, "rb") as f:
    content = base64.b64encode(f.read()).decode()

payload = {
    "message": MSG,
    "content": content,
    "branch": BRANCH,
}
if sha:
    payload["sha"] = sha

out = req("PUT", API, payload)
print("uploaded:", out["commit"]["html_url"])
