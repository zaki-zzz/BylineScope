"""Offline regression tests using invented ROR and Wikidata fixtures."""
from base64 import b64encode
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import build_atlas as atlas
import build_atlas_labels as labels


# Synthetic checksum-valid IDs.
LAB, PARENT, OTHER = "000000098", "000000195", "000000292"
PREFIX = "https://ror.org/"
ENTITY = "https://www.wikidata.org/entity/"


def location(code, region, city):
    return {"geonames_details": {"country_code": code, "country_subdivision_name": region,
                                 "name": city}}


def lab(key=LAB, qid="Q10001"):
    return {
        "status": "active", "id": PREFIX + key,
        "names": [
            {"types": ["ror_display", "label"], "value": "  Fictional   Institute  "},
            {"types": ["label"], "value": "虚构研究院", "lang": "zh-Hans"},
            {"types": ["acronym"], "value": " FI "},
            {"types": ["alias"], "value": "FI"},
            {"types": ["alias"], "value": " Fictional Institute"},
        ],
        "locations": [location("CN", "Beijing", " North  Campus ")],
        "relationships": [
            {"type": "parent", "id": PREFIX + PARENT}, {"type": "parent", "id": PARENT},
            {"type": "related", "id": PREFIX + OTHER},
        ],
        "types": ["facility"],
        "external_ids": [{"type": "wikidata", "all": [qid]}],
    }


def xml(*rows):
    root = ET.Element("sparql", xmlns="http://www.w3.org/2005/sparql-results#")
    results = ET.SubElement(root, "results")
    for row in rows:
        result = ET.SubElement(results, "result")
        for name, value in zip(("id", "organization", "lang", "label"), row):
            binding = ET.SubElement(result, "binding", name=name)
            ET.SubElement(binding, "uri" if name == "organization" else "literal").text = value
    return ET.tostring(root, encoding="utf-8")


class StreamingTests(unittest.TestCase):
    def test_split_in_objects_escapes_and_delimiters(self):
        class SmallReads(StringIO):
            def read(self, n=-1):
                return super().read(min(width, n) if n >= 0 else n)

        rows = [{"name": '院 "A", [B]'}, {"nested": [{}, 23, "],{}"]}]
        text = "  " + json.dumps(rows, indent=2) + "\n"
        for width in (1, 2, 3, 7, 16, len(text)):
            with self.subTest(width=width):
                self.assertEqual(list(atlas.organizations(SmallReads(text))), rows)

    def test_first_record_is_available_before_bad_tail(self):
        it = atlas.organizations(StringIO('[{"number":1}, {"number":'))
        self.assertEqual(next(it), {"number": 1})
        with self.assertRaises(ValueError):
            next(it)

    def test_no_partial_registry_or_trailing_payload(self):
        for payload in ("", "[]", "{}", "[{}{}", "[{}", "[{},]", "[{},0]",
                        "[{},,{}]", "[{}] []", "[{}] trailing"):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                list(atlas.organizations(StringIO(payload)))

    def test_reject_unknown_archives_before_decoding(self):
        with self.assertRaisesRegex(ValueError, "pinned"):
            atlas.build(b"wrong")
        with self.assertRaisesRegex(ValueError, "pinned"):
            labels.compile_labels(b"wrong", b"")

    def test_unpacked_digest_and_length_are_both_checked(self):
        body = atlas.pack([atlas.project(lab())])
        payload = b64encode(gzip.compress(body)).decode("ascii")
        info = {"sha256": sha256(body).hexdigest(), "bytes": len(body)}
        with patch.object(atlas, "FILE") as data, patch.object(atlas, "HEAD") as meta:
            data.read_text.return_value = atlas.DATA + payload + '";\n'
            meta.read_text.return_value = atlas.INFO + json.dumps(info) + ";\n"
            self.assertEqual(atlas.unpack(), (info, body))
            for change in ({"bytes": len(body) + 1}, {"sha256": "0" * 64}):
                meta.read_text.return_value = atlas.INFO + json.dumps(info | change)
                with self.assertRaisesRegex(ValueError, "mismatch"):
                    atlas.unpack()
            data.read_text.return_value = payload
            with self.assertRaisesRegex(ValueError, "wrapper"):
                atlas.unpack()


class ProjectionTests(unittest.TestCase):
    def test_display_aliases_parents_and_location_deduplication(self):
        org = lab()
        org["locations"].append(location("CN", "Beijing", "North Campus"))
        self.assertEqual(atlas.project(org), [
            LAB, "Fictional Institute", "虚构研究院", ["FI"], ["facility"],
            [["CN", "北京市", "North Campus"]], [PARENT],
        ])

    def test_regions_keep_source_codes_and_distinct_addresses(self):
        rows = [("CN", "Shanxi", "山西省"), ("CN", "Shaanxi", "陕西省"),
                ("HK", None, "中国香港"), ("MO", "", "中国澳门"), ("TW", "North", "中国台湾"),
                ("FR", "Région", "Région")]
        places = [location(code, region, "Test") for code, region, _ in rows]
        self.assertEqual(atlas.project(lab() | {"locations": places})[5],
                         [[code, expected, "Test"] for code, _, expected in rows])

    def test_inactive_records_are_skipped(self):
        for status in ("inactive", "withdrawn"):
            self.assertIsNone(atlas.project({"status": status}))
            self.assertIsNone(labels.label_for({"status": status}, {}))

    def test_invalid_ids_locations_and_types(self):
        for change in ({"id": "000000099"}, {"relationships": [{"type": "parent", "id": "bad"}]},
                       {"locations": []}, {"locations": [location("cn", "", "")]},
                       {"types": []}, {"types": ["education", "unknown"]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                atlas.project(lab() | change)


class SupplementalLabelsTests(unittest.TestCase):
    def test_one_to_many_and_many_to_one_are_excluded(self):
        rows = [(LAB, ENTITY + "Q10001", "zh", "甲"), (PARENT, ENTITY + "Q10002", "zh", "乙")]
        for key, qid in ((LAB, "Q10002"), (PARENT, "Q10001")):
            with self.subTest(key=key):
                self.assertEqual(labels.index(xml(*rows, (key, ENTITY + qid, "zh-tw", "丙"))), {})

    def test_reject_malformed_and_non_wikidata_identifiers(self):
        self.assertEqual(labels.index(xml(
            ("invalid", ENTITY + "Q10001", "zh", "甲"),
            (LAB, "https://example.org/entity/Q10001", "zh", "甲"),
            (LAB, ENTITY + "Q10001", "ja", "甲"),
        )), {})
        with self.assertRaises(ValueError):
            labels.index(b"<!DOCTYPE sparql><sparql/>")

    def test_ror_must_independently_confirm_exactly_one_wikidata_id(self):
        mapping = labels.index(xml((LAB, ENTITY + "Q10001", "zh", "甲")))
        for ids in ([], ["Q10002"], ["Q10001", "Q10002"]):
            org = lab() | {"external_ids": [{"type": "wikidata", "all": ids}]}
            self.assertIsNone(labels.label_for(org, mapping))
        self.assertIsNone(labels.label_for(lab(PARENT), mapping))

    def test_archive_to_extra_labels_sorted_unique_han_only(self):
        source = BytesIO()
        with ZipFile(source, "w") as archive:
            archive.writestr(atlas.BASENAME + ".json", atlas.pack([lab(PARENT, "Q10002"), lab()]))
        blob = source.getvalue()
        entries = [("zh-tw", "虛構院"), ("zh", " 虚构院 "), ("zh-hans", "虚构院"),
                   ("zh-cn", "虚构研究院"), ("zh", "FI Lab"), ("zh", "院" * 251)]
        results = xml((PARENT, ENTITY + "Q10002", "zh", "甲机构"),
                      *((LAB, ENTITY + "Q10001", lang, name) for lang, name in entries))
        with patch.object(labels, "HASH", sha256(blob).hexdigest()):
            self.assertEqual(labels.compile_labels(blob, results),
                             [[LAB, "Q10001", ["虚构院", "虛構院"]], [PARENT, "Q10002", ["甲机构"]]])


if __name__ == "__main__":
    unittest.main()
