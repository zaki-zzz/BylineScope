"""Both workbench guides must point at one matching set of archive names."""
import os
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parent
BASE = "https://github.com/zaki-zzz/BylineScope/releases/"
TAG = r"v[0-9]+\.[0-9]+\.[0-9]+"


class DownloadLinks(unittest.TestCase):
    def test_both_guides_link_same_workbench_archives(self):
        declared = os.environ.get("GITHUB_REF", "").removeprefix("refs/tags/")
        version = declared if re.fullmatch(TAG, declared) else None
        for guide in ["README.md", "README.zh-CN.md"]:
            text = (ROOT / guide).read_text(encoding="utf-8")
            links = re.findall(re.escape(BASE) + r"((?:tag|download)/v[0-9][^)\s]*)", text)
            self.assertTrue(links, guide)
            if version is None:
                version = links[0].split("/")[1]
                self.assertRegex(version, "^" + TAG + "$")
            assets = {f"download/{version}/BylineScope-{version}{suffix}.zip"
                      for suffix in ("", "-windows-x64")}
            self.assertEqual(set(links), {f"tag/{version}", *assets}, guide)
