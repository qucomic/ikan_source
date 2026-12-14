import unittest

from validate_rule import validate_document


class RecommendationRuleTests(unittest.TestCase):
    def setUp(self):
        self.rule = {
            "id": "shorts",
            "name": "Shorts",
            "host": "https://example.com",
            "contentType": "video",
            "enableSearch": False,
            "recommendUrl": {"url": "/feed", "method": "POST", "body": {"limit": 8}},
            "recommendFeed": {
                "list": "@json:$.items[*]",
                "id": "@json:$.id",
                "title": "@json:$.title",
                "media": "@json:$.media",
            },
        }

    def errors(self):
        return [issue.field for issue in validate_document(self.rule) if issue.level == "error"]

    def test_id_only_direct_feed(self):
        self.assertEqual(self.errors(), [])

    def test_embedded_episodes_with_deferred_playback(self):
        feed = self.rule["recommendFeed"]
        del feed["media"]
        feed["episodes"] = {
            "list": "@json:$.episodes[*]",
            "title": "@json:$.title",
            "url": "@json:$.url",
        }
        self.assertIn("contentItems", self.errors())
        self.rule["contentItems"] = "@json:$.media"
        self.assertEqual(self.errors(), [])

    def test_directory_only_feed(self):
        feed = self.rule["recommendFeed"]
        del feed["media"]
        feed["url"] = "@json:$.url"
        self.assertIn("chapterList", self.errors())
        self.rule.update(
            chapterList="@json:$.episodes[*]",
            chapterName="@json:$.title",
            chapterResult="@json:$.url",
            contentItems="@json:$.media",
        )
        self.assertEqual(self.errors(), [])

    def test_invalid_feed_fields(self):
        feed = self.rule["recommendFeed"]
        del feed["id"]
        feed["episodes"] = {"title": "@json:$.title", "media": 1}
        errors = self.errors()
        self.assertIn("recommendFeed.id|url", errors)
        self.assertIn("recommendFeed.episodes.list", errors)
        self.assertIn("recommendFeed.episodes.media", errors)

    def test_recommend_url_with_original_discover_selectors(self):
        del self.rule["recommendFeed"]
        self.rule.update(
            recommendUrl='{"url":"/feed","method":"POST","body":{"limit":8}}',
            discoverList="@json:$.items[*]",
            discoverName="@json:$.title",
            discoverResult="@json:$.url",
            chapterList="@json:$.episodes[*]",
            chapterName="@json:$.title",
            chapterResult="@json:$.url",
            contentItems="@json:$.media",
        )
        self.assertEqual(self.errors(), [])

    def test_disabling_discovery_disables_recommendation(self):
        self.rule["enableDiscover"] = False
        self.assertIn("enableDiscover", self.errors())


if __name__ == "__main__":
    unittest.main()
