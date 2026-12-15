import json
from pathlib import Path

def load_golden_questions(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    questions = data["questions"]
    for question in questions:
        if not question.get("question_id"):
            raise ValueError("Golden question is missing a question_id")
    return questions

