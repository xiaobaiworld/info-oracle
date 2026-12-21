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
import fetch_x_posts  # noqa: E402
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

    def test_no_broken_local_images(self) -> None:
        docs = ROOT / "docs"
        base = build.BASE_PATH
        src_re = re.compile(r'src="([^"]+)"')
        broken: list[str] = []
        local_img_count = 0
        for html_file in docs.rglob("*.html"):
            text = html_file.read_text(encoding="utf-8")
            for src in src_re.findall(text):
                if not src.startswith(base + "/assets/"):
                    continue
                local_img_count += 1
                rel = src[len(base) + 1 :]
                target = docs / rel
                if not target.exists() or target.stat().st_size == 0:
                    broken.append(f"{html_file.relative_to(docs)} -> {src}")
        self.assertEqual(broken, [], f"Broken local images found:\n" + "\n".join(broken))
        self.assertGreater(local_img_count, 0, "Expected at least one embedded local tweet image")

    def test_fxtwitter_post_selection_filters_replies(self) -> None:
        sample = [
            {
                "id": "1",
                "url": "https://x.com/alice/status/1",
                "created_at": "Sun Dec 20 10:00:00 +0000 2026",
                "text": "@bob haha nice",
                "likes": 5,
                "reposts": 0,
                "views": 100,
                "replying_to": {"screen_name": "bob"},
                "media": {"photos": [{"url": "https://pbs.twimg.com/media/A.jpg?name=orig"}]},
            },
            {
                "id": "2",
                "url": "https://x.com/alice/status/2",
                "created_at": "Sat Dec 19 10:00:00 +0000 2026",
                "text": "A deep breakdown of how modern databases handle MVCC snapshots and vacuuming.",
                "likes": 320,
                "reposts": 42,
                "views": 40000,
                "replying_to": None,
                "media": {"photos": [{"url": "https://pbs.twimg.com/media/B.jpg?name=orig"}]},
            },
        ]
        selected = fetch_x_posts.select_valuable_posts(sample, "alice", limit=5)
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["id"], "2")
        self.assertEqual(selected[0]["selected_images"], ["https://pbs.twimg.com/media/B.jpg?name=large"])


if __name__ == "__main__":
    unittest.main()
