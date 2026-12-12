"""Build the motion-free GitHub profile from the main README, offline."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def still_profile(readme: str) -> str:
    banner, body = readme.split("</picture>", 1)
    night, day = re.findall(r'srcset="(\./assets/leyte-[^"]+\.png)"', banner)
    alt, = re.findall(r'alt="([^"]+)"', banner)
    body = body.replace("[Still version](./PROFILE-STILL.md)", "[Animated version](./README.md)")
    return f"""<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{night}">
  <img src="{day}" width="1280" alt="{alt}">
</picture>{body}"""


if __name__ == "__main__":
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    (ROOT / "PROFILE-STILL.md").write_text(still_profile(readme), encoding="utf-8")
