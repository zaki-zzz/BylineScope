import unittest
from unittest.mock import patch

import career


def statement(value, **qualifiers):
    return {"mainsnak": {"datavalue": {"value": value}}, "qualifiers": qualifiers}


class CareerTest(unittest.TestCase):
    def setUp(self):
        self.claims = {
            "P2456": [statement("a/Example")], "P31": [statement({"id": "Q5"})],
            "P108": [statement({"id": "Q201"})],
            "P166": [statement({"id": "Q202"}, P585=[{
                "datavalue": {"value": {"time": "+2024-01-01T00:00:00Z", "precision": 9}}}])],
            "P18": [statement("Photo.jpg")],
        }
        self.person = {"entities": {"Q101": {"id": "Q101", "claims": self.claims}}}
        self.labels = {"entities": {
            "Q201": {"labels": {"en": {"value": "University"}}},
            "Q202": {"labels": {"zh-hans": {"value": "奖项"}, "en": {"value": "Award"}}}}}
        self.info = {
            "mime": "image/jpeg", "url": "https://upload.wikimedia.org/wikipedia/commons/a/a1/Photo.jpg?utm=1",
            "thumburl": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a1/Photo.jpg/330px-Photo.jpg",
            "extmetadata": {"Artist": {"value": "<a>Example Artist</a>"},
                            "LicenseShortName": {"value": "CC BY-SA 4.0"},
                            "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/4.0/"}},
        }
        self.photo = {"query": {"pages": [{"title": "File:Photo.jpg", "imageinfo": [self.info]}]}}
        self.xml = (b'<dblpperson pid="a/Example"><person>'
                    b'<url>https://www.wikidata.org/entity/Q101</url></person></dblpperson>')

    def load(self, url):
        if "Special:EntityData/" in url:
            return self.person
        if "wbgetentities" in url:
            return self.labels
        if "imageinfo" in url:
            return self.photo
        self.fail("unexpected network target")

    def run_sample(self):
        with patch.object(career, "_load", return_value=self.xml), \
                patch.object(career, "_get", side_effect=self.load):
            return career.career("a/Example")

    def test_closed_binding(self):
        result = self.run_sample()
        self.assertEqual(result["state"], "ok")
        self.assertEqual([x["kind"] for x in result["items"]], ["work", "award"])
        self.assertEqual(result["items"][1]["year"], "2024")
        self.assertEqual(result["items"][1]["source"], "https://www.wikidata.org/wiki/Q101#P166")
        photo = result["photo"]
        self.assertNotIn("?", photo["original"])
        self.assertTrue(photo["url"].startswith("https://upload.wikimedia.org/"))
        self.assertEqual(photo["credit"], "Example Artist")
        self.assertEqual(photo["license"], "CC BY-SA 4.0")

    def test_missing_or_mismatched_identity(self):
        empty = {"entity": "", "items": [], "photo": None, "state": "unknown"}
        for identifiers in ([], ["b/Example"], ["a/Example", "b/Example"]):
            self.claims["P2456"] = [statement(x) for x in identifiers]
            self.assertEqual(self.run_sample(), empty)
        self.claims["P2456"] = [statement("a/Example")]
        self.xml = self.xml.replace(b"person><url>", b"person><url>https://www.wikidata.org/wiki/Q7</url><url>")
        self.assertEqual(self.run_sample(), empty)
        self.xml = b'<dblpperson pid="a/Example"><r><url>https://www.wikidata.org/wiki/Q7</url></r></dblpperson>'
        self.assertEqual(self.run_sample(), empty)

    def test_no_personal_claims(self):
        self.claims["P18"] = []
        self.claims["P19"] = [statement({"id": "Q201"})]
        self.claims["P108"][0]["rank"] = "deprecated"
        self.assertEqual([x["kind"] for x in self.run_sample()["items"]], ["award"])

    def test_unlicensed_photo(self):
        meta = self.info["extmetadata"]
        for label in ("all rights reserved", "CC BY-NC 4.0", "CC BY-ND 4.0", "CC BY-SA 3.0"):
            meta["LicenseShortName"]["value"] = label
            result = self.run_sample()
            self.assertIsNone(result["photo"])
            self.assertEqual(result["state"], "partial")
            self.assertTrue(result["items"])
        meta["LicenseShortName"]["value"] = "CC BY-SA 4.0"
        meta.pop("Artist")
        self.assertIsNone(self.run_sample()["photo"])

    def test_untrusted_host(self):
        self.info["url"] = "https://upload.wikimedia.org.evil.invalid/wikipedia/commons/a/photo.jpg"
        self.assertIsNone(self.run_sample()["photo"])
        with patch.object(career, "_load") as read:
            self.assertEqual(career.career("../../evil")["state"], "error")
            read.assert_not_called()

    def test_offline(self):
        with patch.object(career, "_load", side_effect=TimeoutError()), patch("bibliography.entity_id", side_effect=TimeoutError()):
            result = career.career("a/Example")
            self.assertEqual(result["state"], "error")
            self.assertIsNone(result["photo"])
            self.assertFalse(result["items"])
        self.photo = {}
        result = self.run_sample()
        self.assertEqual(result["state"], "partial")
        self.assertEqual(len(result["items"]), 2)


if __name__ == "__main__":
    unittest.main()
