# Profile artwork

Original SVG artwork generated for Vj Mabansag's GitHub profile (`README.md` and `PROFILE-STILL.md`).

- `hero-*.svg`: the profile header in light/dark and desktop/mobile layouts. Standard versions contain one 3.6-second CSS animation with a `prefers-reduced-motion` fallback; `hero-*-still.svg` variants contain no animation and are used for reduced-motion preferences and `PROFILE-STILL.md`.
- `stats-*-<hash>.svg`: content-hashed public GitHub stat cards (light/dark and desktop/mobile) rendered from `sources-stats.json`. Rebuilding automatically prunes superseded `stats-*.svg` files so only the 4 active hashed cards remain.
- Each figure has a title/accessible label and an explicit background. No scripts, external fonts, trackers, remote resources, or API keys.

`tools/build_profile.py` is the single source of truth that generates `README.md`, `PROFILE-STILL.md`, and `assets/*.svg`. Make copy or layout edits in `tools/build_profile.py`, then regenerate all outputs with Python 3 and the standard library:

```sh
python3 tools/build_profile.py
```

To refresh `sources-stats.json` from GitHub via authenticated `gh` before rebuilding:

```sh
python3 tools/build_profile.py --refresh-stats
```
