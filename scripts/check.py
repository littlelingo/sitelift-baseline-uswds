#!/usr/bin/env python3
"""Run the engine's own template check over every template in the baseline, and check that the profile and its stylesheets hold together.

It imports the engine, so run it with the engine's interpreter:

    uv run --project /path/to/sitelift python scripts/check.py

It exits non-zero on the first kind of problem it finds, listing each.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml
from sitelift.designsys.baseline_theme import template_problems

THEME = Path(__file__).resolve().parent.parent / "profiles" / "uswds" / "theme"
PROFILE = THEME.parent / "profile.yaml"
URL = re.compile(r"url\(\s*(['\"]?)([^)'\"]+)\1\s*\)")


def main() -> int:
    problems: list[str] = []
    profile = yaml.safe_load(PROFILE.read_text())
    templates = sorted((THEME / "templates" / "components").glob("*.html.twig"))
    for f in templates:
        kind = f.name.removesuffix(".html.twig")
        problems += [f"{f.name}: {p}" for p in template_problems(kind, f.read_text())]
    have = {f.name.removesuffix(".html.twig") for f in templates}
    problems += [f"component {c!r} has no template" for c in profile["components"] if c not in have]
    problems += [f"template {t!r} is not a component of the profile" for t in have if t not in profile["components"]]
    for css in profile["theme_css"]:
        path = THEME / css
        if not path.is_file():
            problems.append(f"theme_css names {css}, which is missing")
            continue
        for m in URL.finditer(path.read_text()):
            ref = m.group(2).strip()
            if not ref.startswith(("data:", "#", "http:", "https:", "//")) and not (path.parent / ref.split("#")[0].split("?")[0]).resolve().is_file():
                problems.append(f"{css}: url({ref}) does not resolve to a file")
    for p in problems:
        print("FAIL", p)
    print(f"{len(templates)} templates checked, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
