# sitelift-baseline-uswds

The [U.S. Web Design System](https://designsystem.digital.gov) (USWDS) 3.14.0 packaged as a sitelift baseline (ADR-0022).
A site's profile says `extends: uswds@3.14.0` and this baseline fills the components and tokens the site lacks: accordion, cards, summary box,
alerts, link and document lists, highlight columns, contact and prose. Borrowed components are skinned with the site's own colours and fonts and
need no approval; where the site gives nothing, USWDS's own look shows.

The folder is shaped like a sitelift workspace (a `sitelift.yaml` at the root, the profile under `profiles/uswds/`) so the engine's
`pack-baseline` runs from it. It holds no site and no run data.

## What is in it

| Path | What |
| --- | --- |
| `profiles/uswds/profile.yaml` | name `uswds`, version `3.14.0`, the component types it offers, `theme_css` (USWDS, then the skin), the Drupal settings |
| `profiles/uswds/theme/css/uswds.min.css` | USWDS's stylesheet, copied from the npm package (source-map comment removed) |
| `profiles/uswds/theme/css/skin.css` | overrides that read the engine's skin variables (`--sitelift-text`, `-page`, `-accent`, `-font`, `-heading-font`, `-accent-dark`, `-accent-light`, `-on-accent`) with USWDS's own values as the fallback |
| `profiles/uswds/theme/fonts/`, `img/` | only the fonts, icons and images the stylesheet references; its relative URLs resolve unchanged from the installed `baseline/` folder |
| `profiles/uswds/theme/templates/components/*.html.twig` | Twig for `rich_text`, `callout`, `alert`, `accordion`, `cards`, `link_collection`, `document_list`, `highlight`, `contact` |
| `scripts/build.py` | downloads and verifies USWDS, rebuilds `theme/css`, `fonts` and `img` |
| `scripts/check.py` | runs the engine's template check over every template and checks the stylesheets' URLs |

`image` is drawn by the engine and `embed` cannot be a template, so neither is here. No USWDS JavaScript is shipped (the engine installs scripts
only behind `--install-scripts`): the accordion opens with every section expanded, so its content is readable without script.

## Build

Python 3 standard library only; no install step.

```bash
python3 scripts/build.py
```

It downloads `@uswds/uswds` 3.14.0 from the npm registry and checks the tarball against the sha512 integrity pinned in the script, stopping on a
mismatch. To move to another USWDS version, change `VERSION` and `INTEGRITY` in the script and `version` in `profile.yaml`, then rebuild.
A packaging-only change keeps the USWDS version and adds a revision (`3.14.0-1`); the profile schema accepts that form.

## Check and pack

The engine checks and packs it. Use a checkout of the sitelift engine (`$ENGINE` below):

```bash
uv run --project $ENGINE python scripts/check.py
uv run --project $ENGINE sitelift profile pack-baseline uswds --out uswds-3.14.0.tar.gz
```

The archive is reproducible (files in name order, no owner, no times): the same folder gives the same sha256 on any machine. It prints the sha256
and the entry to paste.

## Use it from a workspace

Host the archive somewhere your workspace can fetch it, then pin it by address and checksum in the workspace's `sitelift.yaml`:

```yaml
baselines:
  uswds@3.14.0:
    url: <where you host uswds-3.14.0.tar.gz>
    sha256: <the sha256 pack-baseline printed>
```

and in the site's profile add `extends: uswds@3.14.0`. Then `sitelift profile fetch-baseline <profile>` and `sitelift profile install-baseline <profile>`.
The engine refuses an archive whose checksum differs from the pin.

## Releasing

A release is a tagged GitHub release whose asset is the packed archive. The engine's fetch sends no credentials, so the repo and its release must be public.

1. Run `build.py` if USWDS moved, then `uv run --project $ENGINE python scripts/check.py`.
2. Pack: `uv run --project $ENGINE sitelift profile pack-baseline uswds --out uswds-<version>.tar.gz`. Note the sha256 it prints.
3. Commit, tag `v<version>` and push the tag.
4. `gh release create v<version> uswds-<version>.tar.gz --title "uswds <version>" --notes "sha256: <sha256>"`.
5. In each workspace, pin the asset address and checksum:

```yaml
baselines:
  uswds@<version>:
    url: https://github.com/<owner>/sitelift-baseline-uswds/releases/download/v<version>/uswds-<version>.tar.gz
    sha256: <sha256>
```

A changed skin, template or profile changes the sha256, so release it as a new version (`3.14.0-1` for a packaging revision); never replace an asset a workspace already pins.

## License

USWDS is public domain: the project's work is a U.S. government work (CC0 1.0 Universal), with some third-party components under their own
permissive licenses. See `LICENSE.md` in the upstream package (`@uswds/uswds` 3.14.0). This baseline's build records the upstream version and
integrity in `scripts/build.py` and `profile.yaml`. This repo's own files (skin, templates, scripts) are released under the same terms, CC0 1.0.
