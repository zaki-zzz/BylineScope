import unittest

import doi_exercise as exercise


class ExerciseTest(unittest.TestCase):
    def test_five_rows(self):
        self.assertEqual(exercise.replay(), {
            "print_missing": 5, "annotated_missing": 2, "unique": 3,
            "conflicts": 1, "empty": 1, "line_hits": [2, 2, 2, 0, 1],
        })

    def test_changes_to_recording(self):
        for field in ("url", "rect", "text", "position", "png", "sha256"):
            with self.subTest(field=field):
                sample = exercise.load()
                if field == "url":
                    sample["annotations"][2]["url"] = "https://doi.org/10.5555/print.2025"
                elif field == "rect":
                    sample["annotations"][0]["rect"][0] += 1
                elif field == "text":
                    sample["rows"][1][1]["text"] = "2026"
                elif field == "position":
                    sample["rows"][0][1]["y"] += 40
                else:
                    sample[field] = "0" * 64
                with self.assertRaises(ValueError):
                    exercise.verify(sample)

    def test_conflict_survives_reordering(self):
        sample = exercise.load()
        links = sample["annotations"]
        counts = exercise.measure(sample, list(reversed(links)) + links)
        self.assertEqual(counts["conflicts"], 1)
        self.assertEqual(counts["unique"], 3)
