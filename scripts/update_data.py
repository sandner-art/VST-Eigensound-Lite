#!/usr/bin/env python3
"""Refresh the site's automatic data files.

Run by .github/workflows/update-data.yml once a day (and by hand when needed):

    python3 scripts/update_data.py            # GitHub + papers
    python3 scripts/update_data.py --papers   # papers only, no network

Writes
    _data/github.json       public repos, their topics, and news (new repos, releases)
    _data/papers_auto.json  latest draft number and last-changed date per paper folder

The site is built from these committed files, never from GitHub directly, so
when this script does not run the site simply keeps its last state. A file is
rewritten only when its content really changed, so quiet days make no commits.

Repo topics understood (set them on the repository page on GitHub):
    eigensound-featured    show in the Featured row
    eigensound-spotlight   the featured card that gets the warm pulse
    eigensound-hide        keep the repo off the site
    field-<id>             catalogue field, <id> from _data/fields.yml
                           (a repo with a field topic appears in the catalogue
                           even without an entry in _data/instruments.yml)

Only the Python standard library is used.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.github.com"
NEWS_MAX = 20
RELEASES_PER_REPO = 3


def api(path):
    """GET one GitHub API path and return the decoded JSON."""
    req = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "eigensound-site-update",
    })
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def repo_entry(r):
    topics = sorted(r.get("topics") or [])
    field = next((t[len("field-"):] for t in topics if t.startswith("field-")), None)
    return {
        "name": r["name"],
        "full_name": r["full_name"],
        "owner": r["owner"]["login"],
        "description": r.get("description") or "",
        "url": r["html_url"],
        "homepage": r.get("homepage") or "",
        "language": r.get("language") or "",
        "topics": topics,
        "field": field,
        "featured": "eigensound-featured" in topics,
        "spotlight": "eigensound-spotlight" in topics,
        "hidden": bool("eigensound-hide" in topics or r.get("archived") or r.get("fork") or r.get("private")),
        "created_at": r.get("created_at"),
        "pushed_at": r.get("pushed_at"),
    }


def first_line(text, limit=160):
    for line in (text or "").splitlines():
        if line.lstrip().startswith("#"):      # skip Markdown headings such as "## Changes"
            continue
        line = re.sub(r"^\s*[-*+]\s+", "", line)
        line = re.sub(r"[*_`>]+", "", line).strip()
        if line:
            return line if len(line) <= limit else line[: limit - 1].rstrip() + "…"
    return ""


def collect_github(sources, fetch=api):
    raw = {}
    for owner in sources.get("owners", []):
        page = 1
        while True:
            batch = fetch("/users/%s/repos?per_page=100&sort=pushed&page=%d" % (owner, page))
            for r in batch:
                raw[r["full_name"]] = r
            if len(batch) < 100:
                break
            page += 1
    for full in sources.get("repos", []):
        if full not in raw:
            try:
                raw[full] = fetch("/repos/" + full)
            except urllib.error.HTTPError as err:
                if err.code != 404:
                    raise
                print("warning: %s not found, skipped" % full, file=sys.stderr)

    repos = [repo_entry(r) for r in raw.values()]
    repos.sort(key=lambda e: (e["pushed_at"] or "", e["full_name"]), reverse=True)

    owners = set(sources.get("owners", []))
    news = []
    for e in repos:
        if e["hidden"]:
            continue
        if e["owner"] in owners and e["created_at"]:
            news.append({
                "date": e["created_at"][:10], "tag": "New repository",
                "title": e["name"], "text": e["description"], "url": e["url"],
            })
        try:
            releases = fetch("/repos/%s/releases?per_page=%d" % (e["full_name"], RELEASES_PER_REPO))
        except urllib.error.HTTPError as err:
            if err.code != 404:
                raise
            releases = []
        for rel in releases:
            if rel.get("draft") or not rel.get("published_at"):
                continue
            label = rel.get("name") or rel.get("tag_name") or ""
            title = label if e["name"].lower() in label.lower() else ("%s %s" % (e["name"], label)).strip()
            news.append({
                "date": rel["published_at"][:10], "tag": "Release",
                "title": title, "text": first_line(rel.get("body")), "url": rel["html_url"],
            })
    news.sort(key=lambda n: (n["date"], n["title"]), reverse=True)
    return {"repos": repos, "news": news[:NEWS_MAX]}


def collect_papers():
    out = {}
    base = os.path.join(ROOT, "papers")
    if not os.path.isdir(base):
        return out
    for folder in sorted(os.listdir(base)):
        m = re.match(r"(P\d+)", folder)
        path = os.path.join(base, folder)
        if not m or not os.path.isdir(path):
            continue
        entry = {"folder": "papers/" + folder}
        drafts = os.path.join(path, "drafts")
        best = 0
        if os.path.isdir(drafts):
            for name in os.listdir(drafts):
                d = re.match(r"draft[ _-]?v?(\d+)", name, re.I)
                if d:
                    best = max(best, int(d.group(1)))
                elif re.match(r"draft\.", name, re.I) and os.path.getsize(os.path.join(drafts, name)) > 0:
                    best = max(best, 1)
        if best:
            entry["draft"] = best
        try:
            date = subprocess.run(
                ["git", "log", "-1", "--format=%cs", "--", "papers/" + folder],
                cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
            if date:
                entry["updated"] = date
        except (OSError, subprocess.CalledProcessError):
            pass
        out[m.group(1)] = entry
    return out


def write_if_changed(rel_path, data, stamp_key=None):
    """Write JSON only when the content (ignoring the timestamp) differs."""
    path = os.path.join(ROOT, rel_path)
    old = None
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                old = json.load(fh)
        except ValueError:
            old = None
    if stamp_key and isinstance(old, dict):
        same = {k: v for k, v in old.items() if k != stamp_key} == data
    else:
        same = old == data
    if same:
        print("unchanged:", rel_path)
        return False
    if stamp_key:
        data = dict(data)
        data[stamp_key] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False, sort_keys=True)
        fh.write("\n")
    print("updated:", rel_path)
    return True


def main(argv):
    write_if_changed("_data/papers_auto.json", collect_papers())
    if "--papers" in argv:
        return 0
    with open(os.path.join(ROOT, "scripts", "sources.json"), encoding="utf-8") as fh:
        sources = json.load(fh)
    # Any network or API error stops here with a non-zero exit, leaving the
    # existing _data/github.json untouched.
    write_if_changed("_data/github.json", collect_github(sources), stamp_key="changed_at")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
