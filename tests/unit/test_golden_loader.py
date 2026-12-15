import json
import pytest

from advanced_agentic_rag.evaluation.golden_loader import load_golden_questions

def test_rejects_missing_question_id(tmp_path):
    golden_file = tmp_path / "golden.json"
    golden_data = {
        "questions": [
            {"question": "What is the retention period?",
             "question_id": ""
            }
        ]
    }
    golden_file.write_text(json.dumps(golden_data))

    with pytest.raises(ValueError, match="Golden question is missing a question_id"):
        load_golden_questions(golden_file)