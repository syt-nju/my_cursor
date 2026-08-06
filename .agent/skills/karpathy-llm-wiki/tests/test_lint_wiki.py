import tempfile
import unittest
from pathlib import Path

from lint_wiki import lint_wiki


ARTICLE = """---
title: "Example"
topic: agent-training
summary: "A grounded example."
lang: en
updated: 2026-07-30
order: 1
sources:
  - title: "Example source"
    url: "https://example.com/source"
raw:
  - raw/agent-training/source.md
---

The reported score was 42.5 on 2026-07-30.
"""


class LintWikiTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        (self.root / "_wiki" / "agent-training").mkdir(parents=True)
        (self.root / "raw" / "agent-training").mkdir(parents=True)
        (self.root / "_data").mkdir()
        (self.root / "_data" / "wiki_topics.yml").write_text(
            "- slug: agent-training\n  title: Agent Training\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_article(self, content=ARTICLE):
        article = self.root / "_wiki" / "agent-training" / "example.md"
        article.write_text(content, encoding="utf-8")
        return article

    def write_raw(self, content="The reported score was 42.5 on 2026-07-30."):
        raw = self.root / "raw" / "agent-training" / "source.md"
        raw.write_text(content, encoding="utf-8")
        return raw

    def test_valid_grounded_article_passes(self):
        self.write_article()
        self.write_raw()

        self.assertEqual([], lint_wiki(self.root))

    def test_missing_raw_file_is_reported(self):
        self.write_article()

        issues = lint_wiki(self.root)

        self.assertTrue(any("missing raw file" in issue for issue in issues))

    def test_unsupported_precise_claim_is_reported(self):
        self.write_article()
        self.write_raw("The reported score was 41.0.")

        issues = lint_wiki(self.root)

        self.assertTrue(any("42.5" in issue for issue in issues))

    def test_percentages_and_grouped_numbers_are_checked(self):
        self.write_article(ARTICLE.replace(
            "The reported score was 42.5 on 2026-07-30.",
            "The success rate was 42% across 1,000 samples.",
        ))
        self.write_raw("The success rate was 41% across 900 samples.")

        issues = lint_wiki(self.root)

        self.assertTrue(any("42%" in issue for issue in issues))
        self.assertTrue(any("1,000" in issue for issue in issues))

    def test_unknown_topic_is_reported(self):
        self.write_article(ARTICLE.replace("topic: agent-training", "topic: evaluation"))
        self.write_raw()

        issues = lint_wiki(self.root)

        self.assertTrue(any("unknown topic" in issue for issue in issues))

    def test_broken_wiki_link_is_reported(self):
        self.write_article(ARTICLE + "\n[Missing](/wiki/agent-training/missing/)\n")
        self.write_raw()

        issues = lint_wiki(self.root)

        self.assertTrue(any("broken wiki link" in issue for issue in issues))

    def test_article_without_raw_references_is_reported(self):
        self.write_article(ARTICLE.replace("  - raw/agent-training/source.md", ""))

        issues = lint_wiki(self.root)

        self.assertTrue(any("no raw files" in issue for issue in issues))

    def test_unsafe_source_url_is_reported(self):
        self.write_article(ARTICLE.replace(
            'url: "https://example.com/source"',
            'url: "javascript:alert(1)"',
        ))
        self.write_raw()

        issues = lint_wiki(self.root)

        self.assertTrue(any("unsafe source URL" in issue for issue in issues))

    def test_unsupported_language_is_reported(self):
        self.write_article(ARTICLE.replace("lang: en", "lang: fr"))
        self.write_raw()

        issues = lint_wiki(self.root)

        self.assertTrue(any("lang must be zh-CN or en" in issue for issue in issues))


if __name__ == "__main__":
    unittest.main()
