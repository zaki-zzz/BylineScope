"""Synthetic checks for the anonymous edit histogram."""
from pathlib import Path
import tempfile
import unittest

from sentence_edits import histogram, read_histogram


class SentenceEditsTest(unittest.TestCase):
    def test_whole_sentences_and_typed_replacements(self):
        # Two adjacent spans merge, one changes type, two appear, one disappears.
        old = [("a", "B-LOC"), ("b", "B-LOC"), None,
               ("c", "B-MISC"), None, ("d", "O"), None, ("e", "O"), None,
               ("f", "B-PER"), None, ("g", "B-ORG")]
        new = [("c", "B-ORG"), None, ("a", "B-LOC"), ("b", "I-LOC"), None,
               ("d", "B-PER"), None, ("f", "O"), None, ("g", "B-ORG"), None,
               ("e", "B-LOC")]
        self.assertEqual(histogram(old, new), [[0, 1, 2], [1, 0, 1], [1, 1, 1], [2, 1, 1]])
        self.assertEqual(histogram(new, old), [[0, 1, 1], [1, 0, 2], [1, 1, 1], [1, 2, 1]])

    def test_matching_duplicate_multiset(self):
        left = [("a", "B-ORG"), None, ("a", "O")]
        self.assertEqual(histogram(left, left[::-1]), [])

    def test_ambiguous_changed_duplicate(self):
        old = [("a", "O"), None, ("a", "O")]
        with self.assertRaisesRegex(ValueError, "ambiguous changed duplicate"):
            histogram(old, [("a", "B-PER"), None, ("a", "O")])

    def test_different_documents_are_separate(self):
        sep = ("-DOCSTART-", "O")
        old = [sep, ("a", "B-PER"), None, sep, ("a", "O")]
        new = [sep, ("a", "O"), None, sep, ("a", "B-PER")]
        self.assertEqual(histogram(old, new), [[0, 1, 1], [1, 0, 1]])

    def test_changed_token_key_rejected(self):
        with self.assertRaisesRegex(ValueError, "sentence multiset"):
            histogram([("a", "O")], [("b", "O")])

    def test_digest_before_parsing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wrong.tgz"
            path.write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError, "unrecognized input"):
                read_histogram(path)


if __name__ == "__main__":
    unittest.main()
