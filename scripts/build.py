#!/usr/bin/env python3
"""Fetch USWDS from the npm registry and copy the parts of it the baseline ships into profiles/uswds/theme/.

Standard library only. Run it from anywhere: `python3 scripts/build.py`. It

  1. downloads the pinned tarball and checks its sha512 against the integrity pinned below (a mismatch stops the build);
  2. copies dist/css/uswds.min.css into theme/css/, without its sourceMappingURL comment;
  3. copies only the fonts, SVGs and images that stylesheet references into theme/fonts and theme/img.

The stylesheet's own relative URLs (`../fonts/x.woff2`, `../img/y.svg`) already resolve from theme/css/ to those folders, and the engine installs
theme/ as the theme's `baseline/` folder with the same layout, so the URLs are checked, not rewritten: any that would not resolve to a copied
file stops the build. Re-running replaces what it wrote; skin.css, the templates and profile.yaml are the baseline's own and are never touched.
"""
from __future__ import annotations

import base64
import hashlib
import io
import posixpath
import re
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path

VERSION = "3.14.0"
TARBALL = f"https://registry.npmjs.org/@uswds/uswds/-/uswds-{VERSION}.tgz"
INTEGRITY = "sha512-kwZ50TqGszxj3+MQhm+c84hI0y8rIKoc7ZLKbuHg+8rTkFisp9lXOMRD2wclyyuYZahpADxMvaPong7bwL7cew=="
THEME = Path(__file__).resolve().parent.parent / "profiles" / "uswds" / "theme"
CSS_NAME = "uswds.min.css"
URL = re.compile(r"url\(\s*(['\"]?)([^)'\"]+)\1\s*\)")
SOURCE_MAP = re.compile(r"/\*#\s*sourceMappingURL=[^*]*\*/\s*$")
ASSET_SUFFIXES = {".woff", ".woff2", ".ttf", ".otf", ".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp"}


def download() -> bytes:
    req = urllib.request.Request(TARBALL, headers={"User-Agent": "sitelift-baseline-uswds build"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    got = "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()
    if got != INTEGRITY:
        sys.exit(f"integrity mismatch for {TARBALL}\n  expected {INTEGRITY}\n  got      {got}")
    return data


def main() -> None:
    members: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(download()), mode="r:gz") as t:
        for m in t.getmembers():
            if m.isfile() and m.name.startswith("package/dist/"):
                members[m.name.removeprefix("package/dist/")] = t.extractfile(m).read()   # type: ignore[union-attr]
    css = SOURCE_MAP.sub("", members[f"css/{CSS_NAME}"].decode("utf-8")).rstrip() + "\n"

    for sub in ("css", "fonts", "img"):
        shutil.rmtree(THEME / sub, ignore_errors=True)
        (THEME / sub).mkdir(parents=True)
    wanted: dict[str, None] = {}
    for m in URL.finditer(css):
        ref = m.group(2).strip()
        if ref.startswith(("data:", "#", "http:", "https:", "//")):
            continue
        path = posixpath.normpath(posixpath.join("css", ref.split("#")[0].split("?")[0]))
        if not path.startswith(("fonts/", "img/")) or Path(path).suffix.lower() not in ASSET_SUFFIXES:
            sys.exit(f"stylesheet url {ref!r} resolves to {path!r}, which the baseline does not carry")
        if path not in members:
            sys.exit(f"stylesheet url {ref!r} names {path!r}, which is not in the package")
        wanted[path] = None
    (THEME / "css" / CSS_NAME).write_text(css, encoding="utf-8")
    for path in wanted:
        dest = THEME / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(members[path])
    print(f"uswds {VERSION}: {CSS_NAME} ({len(css)} bytes), {len(wanted)} referenced assets")


if __name__ == "__main__":
    main()
