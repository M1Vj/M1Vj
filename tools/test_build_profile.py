"""Standard-library regression tests for tools/build_profile.py."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import build_profile

ASSET_REF_RE = re.compile(r'(?:srcset|src)="\./assets/([^"]+)"')


def copy_repo_to(dest: Path) -> Path:
    (dest / 'tools').mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO_ROOT / 'tools' / 'build_profile.py', dest / 'tools' / 'build_profile.py')
    for name in ('sources-stats.json', 'README.md', 'PROFILE-STILL.md'):
        shutil.copy2(REPO_ROOT / name, dest / name)
    shutil.copytree(REPO_ROOT / 'assets', dest / 'assets')
    return dest


class BuildProfileTests(unittest.TestCase):
    def test_deterministic_generation_matches_committed_outputs(self):
        with tempfile.TemporaryDirectory(prefix='build-profile-test-') as tmp:
            work = copy_repo_to(Path(tmp))
            result = subprocess.run(
                [sys.executable, '-B', str(work / 'tools' / 'build_profile.py')],
                cwd=work,
                capture_output=True,
                text=True,
                check=True,
            )
            payload = json.loads(result.stdout)
            self.assertEqual(payload['assets'], 12)
            self.assertEqual(payload['details'], 4)

            for doc in ('README.md', 'PROFILE-STILL.md'):
                self.assertEqual(
                    (work / doc).read_bytes(),
                    (REPO_ROOT / doc).read_bytes(),
                    f'{doc} drifted from committed output',
                )

            expected_svgs = sorted(p.name for p in (REPO_ROOT / 'assets').glob('*.svg'))
            actual_svgs = sorted(p.name for p in (work / 'assets').glob('*.svg'))
            self.assertEqual(len(expected_svgs), 12)
            self.assertEqual(actual_svgs, expected_svgs)
            for name in expected_svgs:
                self.assertEqual(
                    (work / 'assets' / name).read_bytes(),
                    (REPO_ROOT / 'assets' / name).read_bytes(),
                    f'assets/{name} drifted from committed output',
                )

    def test_prunes_stale_stats_assets_when_stats_change(self):
        with tempfile.TemporaryDirectory(prefix='build-profile-test-') as tmp:
            work = copy_repo_to(Path(tmp))
            initial_stats = {p.name for p in (work / 'assets').glob('stats-*.svg')}
            self.assertEqual(len(initial_stats), 4)

            # Seed an extra legacy unhashed file and an old hashed file to verify cleanup.
            (work / 'assets' / 'stats-dark.svg').write_text('<svg/>')
            (work / 'assets' / 'stats-light-deadbeef00.svg').write_text('<svg/>')

            stats_path = work / 'sources-stats.json'
            data = json.loads(stats_path.read_text())
            data['retrieved_at'] = '2026-12-05'
            data['public_repositories'] += 1
            data['stars_on_public_owned_repositories'] += 2
            stats_path.write_text(json.dumps(data, indent=2) + '\n')

            subprocess.run(
                [sys.executable, '-B', str(work / 'tools' / 'build_profile.py')],
                cwd=work,
                capture_output=True,
                text=True,
                check=True,
            )

            after_first = {p.name for p in (work / 'assets').glob('stats-*.svg')}
            self.assertEqual(len(after_first), 4)
            self.assertTrue(after_first.isdisjoint(initial_stats))
            self.assertNotIn('stats-dark.svg', after_first)
            self.assertNotIn('stats-light-deadbeef00.svg', after_first)
            self.assertTrue((work / 'assets' / 'README.md').is_file())
            self.assertEqual(len(list((work / 'assets').glob('hero-*.svg'))), 8)

            expected_first = {
                build_profile.stats_asset_name(theme, data, mobile)
                for theme in build_profile.PALETTES
                for mobile in (False, True)
            }
            self.assertEqual(after_first, expected_first)
            for doc in ('README.md', 'PROFILE-STILL.md'):
                refs = {r for r in ASSET_REF_RE.findall((work / doc).read_text()) if r.startswith('stats-')}
                self.assertEqual(refs, expected_first)

            # Mutate retrieved_at only and rebuild again to confirm continuous pruning.
            data['retrieved_at'] = '2026-12-06'
            stats_path.write_text(json.dumps(data, indent=2) + '\n')
            subprocess.run(
                [sys.executable, '-B', str(work / 'tools' / 'build_profile.py')],
                cwd=work,
                capture_output=True,
                text=True,
                check=True,
            )
            after_second = {p.name for p in (work / 'assets').glob('stats-*.svg')}
            self.assertEqual(len(after_second), 4)
            self.assertTrue(after_second.isdisjoint(after_first))

    def test_xml_well_formedness_and_html_escape_in_stats_svg(self):
        for svg_path in sorted((REPO_ROOT / 'assets').glob('*.svg')):
            root = ET.fromstring(svg_path.read_text())
            self.assertTrue(root.tag.endswith('svg'), f'{svg_path.name} is not an SVG root')

        tricky_stats = {
            'login': 'M1Vj',
            'retrieved_at': '2026-12-05 <tag>&"quote"\'</tag>',
            'public_repositories': '19 & <20>',
            'stars_on_public_owned_repositories': '"15" & \'more\'',
            'primary_languages_in_original_public_repositories': ['C#', 'Python'],
        }
        for theme in build_profile.PALETTES:
            for mobile in (False, True):
                svg = build_profile.stats_svg(theme, tricky_stats, mobile=mobile)
                self.assertNotIn('<tag>', svg)
                self.assertIn('&lt;tag&gt;&amp;&quot;quote&quot;&#x27;&lt;/tag&gt;', svg)
                self.assertIn('19 &amp; &lt;20&gt;', svg)
                root = ET.fromstring(svg)
                title = root.find('{http://www.w3.org/2000/svg}title')
                self.assertIsNotNone(title)
                self.assertIn(tricky_stats['retrieved_at'], title.text)

    def test_zero_orphaned_svgs_local_refs_resolve_and_profile_parity(self):
        readme = (REPO_ROOT / 'README.md').read_text()
        still = (REPO_ROOT / 'PROFILE-STILL.md').read_text()

        readme_refs = set(ASSET_REF_RE.findall(readme))
        still_refs = set(ASSET_REF_RE.findall(still))
        all_refs = readme_refs | still_refs

        # 100% local asset reference resolution.
        for ref in all_refs:
            self.assertTrue((REPO_ROOT / 'assets' / ref).is_file(), f'Missing referenced asset: {ref}')

        # Zero orphaned SVGs in assets/.
        disk_svgs = {p.name for p in (REPO_ROOT / 'assets').glob('*.svg')}
        self.assertEqual(len(disk_svgs), 12)
        self.assertEqual(all_refs, disk_svgs)

        # PROFILE-STILL.md uses only -still hero variants and shares the exact 4 stats cards.
        still_hero_refs = {r for r in still_refs if r.startswith('hero-')}
        self.assertEqual(len(still_hero_refs), 4)
        self.assertTrue(all(r.endswith('-still.svg') for r in still_hero_refs))

        readme_stats_refs = {r for r in readme_refs if r.startswith('stats-')}
        still_stats_refs = {r for r in still_refs if r.startswith('stats-')}
        self.assertEqual(len(readme_stats_refs), 4)
        self.assertEqual(readme_stats_refs, still_stats_refs)

        # Parity between README.md and PROFILE-STILL.md outside the hero <picture> and footer toggle link.
        readme_after_hero = readme.split('</picture>\n\n', 1)[1]
        still_after_hero = still.split('</picture>\n\n', 1)[1]
        self.assertEqual(
            readme_after_hero.replace('[Still version](./PROFILE-STILL.md)', '<TOGGLE>'),
            still_after_hero.replace('[Animated version](./README.md)', '<TOGGLE>'),
        )


if __name__ == '__main__':
    unittest.main()
