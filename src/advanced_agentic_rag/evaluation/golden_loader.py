import json
from pathlib import Path

def load_golden_questions(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    questions = data["questions"]
    seen_ids = set()
    for question in questions:
        question_id = question.get("question_id")
        if not question_id:
            raise ValueError("Golden question is missing a question_id")
        if question_id in seen_ids:
            raise ValueError(f"Duplicate question_id found: {question_id}")
        seen_ids.add(question_id)
    return questions

