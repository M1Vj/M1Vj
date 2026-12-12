# Leyte artwork

The banners use the original pixel art from [VJ’s portfolio](https://www.m1vj.com/). Day and night each have a four-second animation and a still image. Each filename includes the first ten characters of its SHA-256 digest so GitHub can distinguish new artwork from a cached copy.

Edit the main README directly. To update the motion-free version and check both documents, run these commands from the repository root.

```sh
python3 -B tools/build_profile.py
python3 -B -m unittest discover -s tools
```

The older SVG banners and statistics were part of the October 2026 profile. The current profile uses no external statistics service or scheduled jobs.
