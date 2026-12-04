#!/usr/bin/env python
# Dump packages from main portage tree to JSON

import json
import re
import xml.etree.ElementTree as ET
from functools import cmp_to_key
from pathlib import Path
from string import Template

from portage.dep import Atom, use_reduce
from portage.versions import vercmp

REPO = Path("/var/db/repos/gentoo")

FIELD = re.compile(
    r'^[ \t]*(DESCRIPTION|HOMEPAGE|LICENSE|KEYWORDS)="(.*?)(?<!\\)"',
    re.MULTILINE | re.DOTALL,
)

packages = {}
for category in (REPO / "profiles/categories").read_text().split():
    for pkgdir in sorted((REPO / category).glob("*/")):
        pn = pkgdir.name
        versions = [p.stem[len(pn) + 1 :] for p in pkgdir.glob("*.ebuild")]
        if not versions:
            continue

        release = [v for v in versions if not v.split("-r")[0].endswith("9999")]
        version = max(release or versions, key=cmp_to_key(vercmp))
        pv = version.split("-r")[0]

        fields = {}
        text = (pkgdir / f"{pn}-{version}.ebuild").read_text(errors="replace")
        for key, value in FIELD.findall(text):
            value = " ".join(
                Template(value).safe_substitute(PN=pn, PV=pv, P=f"{pn}-{pv}").split()
            )
            if value:
                fields[key] = value

        cache = (REPO / "metadata/md5-cache" / category / f"{pn}-{version}").read_text()
        atoms = use_reduce(
            " ".join(re.findall(r"^[A-Z]*DEPEND=(.*)$", cache, re.MULTILINE)),
            matchall=True,
            flat=True,
            token_class=Atom,
        )

        xml = ET.parse(pkgdir / "metadata.xml").getroot()
        packages[f"{category}/{pn}"] = {
            "version": version,
            "description": fields.get("DESCRIPTION"),
            "homepage": fields.get("HOMEPAGE", "").split(),
            "license": fields.get("LICENSE"),
            "keywords": fields.get("KEYWORDS", "").split(),
            "maintainers": [
                {
                    "email": m.findtext("email"),
                    "name": m.findtext("name"),
                    "type": m.get("type"),
                }
                for m in xml.findall("maintainer")
            ],
            "remote_ids": {
                r.get("type"): r.text for r in xml.findall("upstream/remote-id")
            },
            "bugs_to": xml.findtext("upstream/bugs-to"),
            "deps": sorted(
                {a.cp for a in atoms if isinstance(a, Atom) and not a.blocker}
            ),
            "use_flags": {
                f.get("name"): " ".join("".join(f.itertext()).split())
                for f in xml.findall("use/flag")
            },
        }

(Path(__file__).parent / "packages.json").write_text(json.dumps(packages, indent=1))
print(len(packages), "packages")
