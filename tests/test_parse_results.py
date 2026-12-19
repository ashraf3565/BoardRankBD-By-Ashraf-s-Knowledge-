import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import parse_results


class ComputeRanksTests(unittest.TestCase):
    def test_same_roll_in_different_exams_is_not_deduplicated(self):
        records = [
            {
                "roll": "123456",
                "board": "Dhaka",
                "exam": "SSC",
                "year": 2026,
                "semester": "",
                "name": "SSC student",
                "status": "Passed",
                "gpa": 5.0,
            },
            {
                "roll": "123456",
                "board": "Dhaka",
                "exam": "HSC",
                "year": 2026,
                "semester": "",
                "name": "HSC student",
                "status": "Passed",
                "gpa": 5.0,
            },
        ]

        ranked, summary = parse_results.compute_ranks_and_summary(records, "general")

        self.assertEqual(len(ranked), 2)
        self.assertEqual(summary["total"], 2)
        self.assertEqual({record["exam"] for record in ranked}, {"SSC", "HSC"})

    def test_general_records_can_be_split_by_board(self):
        records = [
            {"roll": "1", "board": "Dhaka", "exam": "SSC", "year": 2026, "status": "Passed", "gpa": 5.0},
            {"roll": "2", "board": "Chattogram", "exam": "SSC", "year": 2026, "status": "Passed", "gpa": 4.5},
        ]
        meta = {
            "mode": "general",
            "board": "General",
            "exam": "SSC",
            "year": 2026,
            "title": "Board Results",
        }

        from tempfile import TemporaryDirectory
        import os
        original_boards = parse_results.BOARDS_DIR
        with TemporaryDirectory() as tmp:
            parse_results.BOARDS_DIR = tmp
            parse_results.write_dataset(records, meta, "board-results")
            names = sorted(os.path.basename(path) for path in Path(tmp).glob("*.json"))
            self.assertEqual(names, ["board-results-chattogram.json", "board-results-dhaka.json"])
        parse_results.BOARDS_DIR = original_boards


if __name__ == "__main__":
    unittest.main()
