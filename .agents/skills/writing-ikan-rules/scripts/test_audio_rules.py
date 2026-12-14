import json
import unittest
from pathlib import Path

from validate_rule import validate_document


class AudioRuleTests(unittest.TestCase):
    def setUp(self):
        self.rule = {
            "id": "audio-test", "name": "Audio", "host": "https://example.com",
            "contentType": "audio", "itemOpenMode": "directContent",
            "searchUrl": "/search?q=$keyword", "searchList": "$.tracks[*]",
            "searchName": "$.title", "searchResult": "$.url",
            "enableDiscover": False,
        }

    def errors(self):
        return [issue.field for issue in validate_document(self.rule)
                if issue.level == "error"]

    def test_direct_media_and_import_aliases(self):
        for alias in ("audio", "音频", 3):
            with self.subTest(alias=alias):
                self.rule["contentType"] = alias
                self.assertEqual(self.errors(), [])

    def test_content_request_needs_selector(self):
        self.rule["contentUrl"] = "$result"
        self.assertEqual(self.errors(), ["contentItems"])
        self.rule["contentItems"] = "$.resources"
        self.assertEqual(self.errors(), [])

    def test_episode_catalog_still_needs_chapter_rules(self):
        self.rule["itemOpenMode"] = "detail"
        self.assertIn("chapterList", self.errors())
        self.rule.update(chapterList="$.episodes[*]", chapterName="$.name",
                         chapterResult="$.url")
        self.assertEqual(self.errors(), [])

    def test_malformed_static_request_is_rejected(self):
        self.rule["searchUrl"] = '[{"url": "/search"}]'
        self.assertIn("searchUrl", self.errors())

    def test_unknown_open_mode_is_rejected(self):
        self.rule["itemOpenMode"] = "other"
        self.assertIn("itemOpenMode", self.errors())

    def test_published_audio_examples(self):
        examples = Path(__file__).resolve().parents[4] / "rule_example/audio.json"
        for rule in json.loads(examples.read_text()):
            with self.subTest(rule=rule["id"]):
                self.rule = rule
                self.assertEqual(self.errors(), [])


if __name__ == "__main__":
    unittest.main()
