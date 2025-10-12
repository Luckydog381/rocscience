from pydantic import BaseModel
from typing import List, Optional

class EvaluationResult(BaseModel):
    question: str
    expected_answer: str
    agent_response: str
    is_correct: bool

class EvaluationSummary(BaseModel):
    accuracy: str
    total_questions: int
    correct_predictions: int
    results: List[EvaluationResult]

class EvaluationRunRequest(BaseModel):
    # This can be extended to allow specifying different test sets, etc.
    test_set_name: Optional[str] = "default"
