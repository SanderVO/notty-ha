# Releasing

HACS looks at **GitHub releases**, not at commits. A new release is what makes
"update available" appear in Home Assistant.

## The version must match in two places

| place | example |
|---|---|
| `custom_components/notty/manifest.json` → `"version"` | `0.3.0` |
| Git tag | `v0.3.0` |

The Release workflow refuses to publish if they differ.

## Steps for a release

```bash
# 1. bump the version
$EDITOR custom_components/notty/manifest.json      # "version": "0.3.0"

# 2. add a section to CHANGELOG.md
#    ## [0.3.0] - 2026-12-01
#    ### Added
#    - ...
#    ### Fixed
#    - ...

# 3. commit
git add custom_components/notty/manifest.json CHANGELOG.md
git commit -m "release 0.3.0"

# 4. tag and push
git tag v0.3.0
git push origin main --tags
```

The `Release` workflow then creates the GitHub release with generated notes.

If you prefer the web UI: **Releases → Draft a new release → choose/create tag
`v0.3.0` → Publish**. Same result, as long as the manifest version matches.

## What the release looks like

The workflow copies the `## [x.y.z]` section from `CHANGELOG.md` into the release
body, then appends:

```
**Full changelog:** .../blob/v0.3.0/CHANGELOG.md
**All commits:** .../compare/v0.2.0...v0.3.0
```

If there is no matching section it falls back to GitHub's auto-generated notes,
so a release never fails because of a missing entry.

Keep bullets short — HACS shows this text in the update dialog.

## What users see

- HACS checks the newest release and compares it with the installed version
- If it is newer, Home Assistant shows an update for **Notty / Revo-loo**
- Users update from HACS (or the update dialog), then restart Home Assistant

## Tips

- Use semantic versions: `0.3.0`, `0.3.1`, `0.4.0`
- Tags with a hyphen (`v0.4.0-beta1`) are published as **pre-releases**; HACS only
  offers those when *Show beta versions* is enabled
- Write a short summary in the release description — HACS displays it
- Do not delete old releases; users on older versions still need them
- First release: publish `v0.1.0` so HACS has something to compare against
