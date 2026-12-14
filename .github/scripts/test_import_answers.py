import csv
import tempfile
import unittest
from pathlib import Path

from import_answers import import_answers


class ImportAnswersTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "answers.csv"
        with self.path.open("w", newline="", encoding="utf-8") as file:
            csv.writer(file, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(
                [["Question", "Answer"], ["existingquestion", "Existing answer"]]
            )

    def tearDown(self):
        self.temp_dir.cleanup()

    def issue(self, title, body, labels=("answers-approved",)):
        return {
            "title": title,
            "body": body,
            "labels": [{"name": label} for label in labels],
        }

    def test_imports_new_rows_normalizes_questions_and_skips_duplicates(self):
        issue = self.issue(
            "New answers (2)",
            '```csv\nQuestion,Answer\n"New Question?","Answer, with comma"\n'
            'newquestion,"Answer, with comma"\n```',
        )

        self.assertEqual(import_answers(issue, self.path), 1)
        with self.path.open(newline="", encoding="utf-8") as file:
            self.assertEqual(
                list(csv.reader(file))[-1],
                ["newquestion", "Answer, with comma"],
            )

    def test_requires_approval_label(self):
        issue = self.issue(
            "New answers (1)",
            "```csv\nQuestion,Answer\nquestion,answer\n```",
            labels=(),
        )

        self.assertEqual(import_answers(issue, self.path), 0)

    def test_rejects_malformed_rows(self):
        issue = self.issue(
            "New answers (1)",
            "```csv\nQuestion,Answer\nquestion\n```",
        )

        with self.assertRaises(ValueError):
            import_answers(issue, self.path)


if __name__ == "__main__":
    unittest.main()
