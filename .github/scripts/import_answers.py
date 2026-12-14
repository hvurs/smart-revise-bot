import csv
import json
import os
import re
import sys
from pathlib import Path


APPROVAL_LABEL = "answers-approved"
TITLE_PREFIX = "New answers ("


def normalize(value):
    return re.sub(r"[^a-z0-9]", "", value.lower())


def extract_answers(issue):
    if not any(label.get("name") == APPROVAL_LABEL for label in issue.get("labels", [])):
        return []
    if not issue.get("title", "").startswith(TITLE_PREFIX):
        return []

    match = re.search(r"```csv\s*\r?\n(.*?)\r?\n```", issue.get("body") or "", re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError("Approved answer issue has no CSV code block.")

    rows = list(csv.reader(match.group(1).splitlines()))
    if not rows or [cell.strip().lower() for cell in rows[0]] != ["question", "answer"]:
        raise ValueError("Answer CSV must start with the Question,Answer header.")

    answers = []
    for row in rows[1:]:
        if len(row) != 2 or not row[0].strip() or not row[1].strip():
            raise ValueError("Every answer row must contain a question and an answer.")
        question, answer = normalize(row[0].strip()), row[1].strip()
        if not question or not normalize(answer):
            raise ValueError("Every answer row must contain a question and an answer.")
        answers.append((question, answer))
    return answers


def import_answers(issue, path):
    additions = extract_answers(issue)
    if not additions:
        return 0

    with path.open(newline="", encoding="utf-8-sig") as file:
        existing_rows = list(csv.reader(file))
    if not existing_rows or [cell.strip().lower() for cell in existing_rows[0]] != ["question", "answer"]:
        raise ValueError("answers.csv must start with the Question,Answer header.")

    known = {(normalize(row[0]), normalize(row[1])) for row in existing_rows[1:] if len(row) == 2}
    unique = []
    for question, answer in additions:
        key = (question, normalize(answer))
        if key not in known:
            known.add(key)
            unique.append((question, answer))
    if not unique:
        return 0

    with path.open("a", newline="", encoding="utf-8") as file:
        if path.stat().st_size and not path.read_bytes().endswith(b"\n"):
            file.write("\n")
        csv.writer(file, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(unique)
    return len(unique)


def main():
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        raise ValueError("GITHUB_EVENT_PATH is not set.")
    event = json.loads(Path(event_path).read_text(encoding="utf-8"))
    count = import_answers(event["issue"], Path("answers.csv"))
    print(f"Imported {count} new answer(s).")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Answer import failed: {error}", file=sys.stderr)
        sys.exit(1)
