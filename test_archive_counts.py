from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import archive_counts as ac
from typed_counts import support


class ArchiveCountsTest(unittest.TestCase):
    def test_span_edges(self):
        data = b'a B-LOC\nb I-LOC\nc B-LOC\nd I-ORG\n\ne I-ORG\nf O\ng B-PER'
        self.assertEqual(ac.count(ac.rows(data, "ascii")), {
            "entities": [2, 0, 2, 1], "explicit": [2, 0, 0, 1], "orphan": [0, 0, 2, 0]})

    def test_first_last_columns(self):
        self.assertEqual(list(ac.rows(b'x P B-MISC\n\ny O', "ascii")),
                         [("x", "B-MISC"), None, ("y", "O")])
        with self.assertRaisesRegex(ValueError, "column"):
            list(ac.rows(b'x', "ascii"))
        for tag in ["I-OTHER", "LOC", "X-ORG"]:
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, "invalid"):
                ac.count([("a", tag)])

    def test_sentence_reorder_and_retyping(self):
        doc = ("-DOCSTART-", "O")
        a = [doc, ("x", "B-ORG"), None, ("y", "B-LOC"), ("z", "I-LOC")]
        b = [doc, ("y", "B-LOC"), ("z", "O"), None, ("x", "B-MISC")]
        self.assertEqual(ac.alignment(iter(a), iter(b)), {
            "documents": 1, "sentences": 2, "distinct_keys": 2, "duplicate_keys": 0,
            "changed_sentences": 2, "changed_labels": 2, "kept": 0, "old_only": 2,
            "revised_only": 2, "retyped": 1, "old_only_boundaries": 1,
            "revised_only_boundaries": 1})
        with self.assertRaisesRegex(ValueError, "multiset"):
            ac.alignment(a, b[:4] + [doc] + b[4:])

    def test_duplicate_ambiguity(self):
        x, y = ("x", "B-ORG"), ("x", "B-LOC")
        self.assertEqual(ac.alignment([x, None, y], [y, None, x])["changed_sentences"], 0)
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            ac.alignment([x, None, y], [x, None, x])
        with self.assertRaisesRegex(ValueError, "explicit"):
            ac.dutch(iter([("a", "I-LOC")]))
        with self.assertRaisesRegex(ValueError, "marker"):
            ac.dutch([x, ("-DOCSTART-", "O")])

    def test_wrong_archive_or_projection(self):
        with TemporaryDirectory() as directory:
            p = Path(directory) / "test"
            p.write_bytes(b"not a valid source")
            with self.assertRaisesRegex(ValueError, "unrecognized"), patch.object(ac.tarfile, "open") as tf:
                ac.replay(p)
            tf.assert_not_called()
            with self.assertRaisesRegex(ValueError, "needs"):
                ac.replay(nltk=p)
            with patch.object(ac, "RECORD", p), self.assertRaisesRegex(ValueError, "projection"):
                ac.replay()

    def test_archive_and_frozen_candidates(self):
        projection = ac.replay()
        panels = ac.load()["panels"]
        cases = projection["cases"]
        for key, split, gold, excluded in (
                ("old", "ned", [771, 1187, 877, 1104], {3, 12}),
                ("spanish", "esp", [1084, 340, 1400, 735], {7, 11})):
            case = cases[key]
            self.assertEqual(case["gold"], gold)
            self.assertEqual(set(case["support"]), set(range(1, 13)) - excluded)
            self.assertTrue(case["at_least_ten"])
            group = [p for p in panels if p["split"] == split and p["row"]]
            kept = [v for v in support(group, floor=10) if len(v["additive"]) >= 10]
            self.assertEqual([v["gold"] for v in kept], [gold, [2 * x for x in gold]])
            for v in kept:
                self.assertEqual(v["additive"], case["support"])
        self.assertEqual(cases["explicit"]["support"], [7])
        self.assertEqual(cases["revised"]["support"], [])
        self.assertEqual([cases[k]["total"] for k in ("old", "revised", "spanish", "explicit")],
                         [3939, 3941, 3559, 3558])
        self.assertEqual(projection["alignment"], {
            "documents": 119, "sentences": 5195, "distinct_keys": 5170, "duplicate_keys": 25,
            "changed_sentences": 39, "changed_labels": 52, "kept": 3908, "old_only": 31,
            "revised_only": 33, "retyped": 18, "old_only_boundaries": 13,
            "revised_only_boundaries": 15})


if __name__ == "__main__":
    unittest.main()
