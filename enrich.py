#!/usr/bin/env python
# Enrich with dependencies and star count

# TODO: handle packages with remotes that only link to actual repos
# - cpan
# - cpan-module
# - pypi
# - rubygems
#
# Nearly all packages with pypi or rubygems remotes have GitHubs and Codebergs listed, but like ~50 packages only list pypi or rubygems.
# - Most egregious example is Nikola, which has a GitHub with 2.7k stars

import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

SRC, OUT = Path("packages.json"), Path("packages.enriched.json")
TOKEN = os.environ["GITHUB_TOKEN"]
DELAY = 1

SERVICES = {
    "github": ("https://api.github.com/graphql", "stargazerCount"),
    "codeberg": ("https://codeberg.org/api/v1/repos/{}", "stars_count"),
    "gitlab": ("https://gitlab.com/api/v4/projects/{}", "star_count"),
    "gnome-gitlab": ("https://gitlab.gnome.org/api/v4/projects/{}", "star_count"),
    "freedesktop-gitlab": ("https://gitlab.freedesktop.org/api/v4/projects/{}", "star_count"),
    "kde-invent": ("https://invent.kde.org/api/v4/projects/{}", "star_count"),
    "heptapod": ("https://foss.heptapod.net/api/v4/projects/{}", "star_count"),
    "google-code": ("https://storage.googleapis.com/google-code-archive/v2/code.google.com/{}/project.json", "stars"),
    "hackage": ("https://hackage.haskell.org/package/{}/votes", "numVotes"),
}

def get(url, headers, body=None):
    for wait in (0, 60, 600):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(
                urllib.request.Request(url, body, headers), timeout=60
            ) as response:
                return json.load(response)
        except OSError as error:
            if getattr(error, "code", 503) not in (429, 500, 502, 503, 504):
                break
        except ValueError:
            break
    print("no stars:", url)

def fetch_github(url, field, headers):
    ids = repos["github"]
    for i in range(0, len(ids), 100):
        batch = ids[i : i + 100]
        lookups = []
        for n, repo in enumerate(batch):
            owner, _, name = repo.partition("/")
            lookups.append(
                f"r{n}: repository(owner: {json.dumps(owner)}, "
                f"name: {json.dumps(name)}) {{ {field} }}"
            )
        query = json.dumps({"query": "{ " + " ".join(lookups) + " }"}).encode()
        nodes = (get(url, headers, query) or {}).get("data") or {}
        for n, repo in enumerate(batch):
            stars["github", repo] = (nodes.get(f"r{n}") or {}).get(field)
        time.sleep(DELAY)
        print("github", i, "/", len(ids))

def fetch(kind):
    url, field = SERVICES[kind]
    headers = {"User-Agent": "gentoodle", "Accept": "application/json"}
    if kind == "github":
        headers["Authorization"] = "Bearer " + TOKEN
        headers["Content-Type"] = "application/json"
        return fetch_github(url, field, headers)
    for i, repo in enumerate(repos[kind]):
        data = get(
            url.format(quote(repo, safe="/" if kind in ("github", "codeberg") else "")),
            headers,
        )
        stars[kind, repo] = data.get(field) if isinstance(data, dict) else None
        time.sleep(DELAY)
        if i % 100 == 0:
            print(kind, i, "/", len(repos[kind]))

packages = json.loads(SRC.read_text())
repos = {
    kind: sorted(
        {p["remote_ids"][kind] for p in packages.values() if kind in p["remote_ids"]}
    )
    for kind in SERVICES
}
stars = {}
with ThreadPoolExecutor(len(SERVICES)) as pool:
    list(pool.map(fetch, SERVICES))

for pkg in packages.values():
    counts = [
        stars[k, r]
        for k, r in pkg["remote_ids"].items()
        if stars.get((k, r)) is not None
    ]
    pkg["stars"] = sum(counts) if counts else None
OUT.write_text(json.dumps(packages, indent=1))
