"""Offline checks for the published README and its still version."""
import hashlib
import re
import unittest

from build_profile import ROOT, still_profile


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.profile = (ROOT / "README.md").read_text(encoding="utf-8")
        self.still = (ROOT / "PROFILE-STILL.md").read_text(encoding="utf-8")

    def test_still_version_keeps_the_same_copy(self):
        self.assertEqual(self.still, still_profile(self.profile))
        self.assertNotIn(".gif", self.still)
        self.assertIn("[Animated version](./README.md)", self.still)

    def test_theme_and_motion_choices(self):
        for text in (self.profile, self.still):
            self.assertIn("(prefers-color-scheme: dark)", text)
            self.assertIn('alt="Kumusta! I’m VJ Mabansag.', text)
        self.assertEqual(self.profile.count("prefers-reduced-motion: reduce"), 2)
        self.assertLess(self.profile.index(".png"), self.profile.index(".gif"))

    def test_artwork_is_local_and_content_addressed(self):
        refs = re.findall(r'(?:srcset|src)="([^"]+)"', self.profile)
        self.assertEqual(len(set(refs)), 4)
        self.assertEqual(set(refs), {"./assets/" + f.name for f in (ROOT / "assets").glob("leyte-*")})
        for ref in refs:
            path = ROOT / ref
            digest = hashlib.sha256(path.read_bytes()).hexdigest()[:10]
            self.assertTrue(path.stem.endswith("-" + digest))
            self.assertLess(path.stat().st_size, 250_000)

    def test_projects_are_visible_without_expanding_sections(self):
        self.assertNotIn("<details", self.profile)
        self.assertIn("https://www.m1vj.com/", self.profile)
        repos = set(re.findall(r'https://github.com/M1Vj/([\w-]+)', self.profile))
        self.assertTrue({"HydraLab", "Dormy", "VSU-SmartMap", "candid", "centipede"} <= repos)


if __name__ == "__main__":
    unittest.main()
