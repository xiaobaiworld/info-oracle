#!/usr/bin/env python3
"""Regression and integrity tests for info-oracle dual-edition static site build."""
from __future__ import annotations

import pathlib
import re
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build  # noqa: E402
import sync_indexes  # noqa: E402


class TestDualEditionSiteBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        sync_indexes.main()
        build.main()

    def test_evening_and_noon_issues_loaded(self) -> None:
        evening = sync_indexes.load_issues()
        noon = sync_indexes.load_noon_issues()
        self.assertGreaterEqual(len(evening), 10, "All existing evening issues must remain intact")
        self.assertGreaterEqual(len(noon), 8, "Expected migrated history + launch noon whitepaper issues")

    def test_core_pages_exist_and_non_empty(self) -> None:
        docs = ROOT / "docs"
        required = [
            "index.html",
            "noon/index.html",
            "twitter/index.html",
            "fables/index.html",
            "prompts/index.html",
            "feed.xml",
            "noon/feed.xml",
            ".nojekyll",
        ]
        for rel in required:
            p = docs / rel
            self.assertTrue(p.exists(), f"Missing generated artifact: {rel}")
            if rel != ".nojekyll":
                self.assertGreater(p.stat().st_size, 200, f"Generated artifact unexpectedly tiny: {rel}")

    def test_every_issue_has_html_page(self) -> None:
        docs = ROOT / "docs"
        for it in sync_indexes.load_issues():
            self.assertTrue((docs / "issues" / it["date"] / "index.html").exists())
        for it in sync_indexes.load_noon_issues():
            page = docs / "noon" / it["date"] / "index.html"
            self.assertTrue(page.exists(), f"Missing noon page for {it['date']}")
            content = page.read_text(encoding="utf-8")
            self.assertIn('data-default-theme="light"', content)
            self.assertIn('class="edition-noon"', content)

    def test_no_broken_internal_links(self) -> None:
        docs = ROOT / "docs"
        base = build.BASE_PATH
        href_re = re.compile(r'href="([^"]+)"')
        broken: list[str] = []
        for html_file in docs.rglob("*.html"):
            text = html_file.read_text(encoding="utf-8")
            for href in href_re.findall(text):
                if not href.startswith(base + "/"):
                    continue
                rel = href[len(base) + 1 :]
                if not rel:
                    target = docs / "index.html"
                elif rel.endswith("/"):
                    target = docs / rel / "index.html"
                else:
                    target = docs / rel
                if not target.exists():
                    broken.append(f"{html_file.relative_to(docs)} -> {href} (expected {target.relative_to(docs)})")
        self.assertEqual(broken, [], f"Broken internal links found:\n" + "\n".join(broken))

    def test_rss_feeds_are_valid_xml_with_items(self) -> None:
        docs = ROOT / "docs"
        for feed_rel in ("feed.xml", "noon/feed.xml"):
            tree = ET.parse(docs / feed_rel)
            items = tree.findall("./channel/item")
            self.assertGreater(len(items), 0, f"{feed_rel} has vacuously zero items")

    def test_frontmatter_edge_cases(self) -> None:
        meta, body = sync_indexes.parse_frontmatter('---\ndate: "2026-12-19"\nempty: ""\n---\n\n# Hi\n')
        self.assertEqual(meta["date"], "2026-12-19")
        self.assertEqual(meta["empty"], "")
        self.assertEqual(body, "# Hi\n")


if __name__ == "__main__":
    unittest.main()
