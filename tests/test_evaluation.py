import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app
from app.schemas.evaluation import EvaluationSummary

client = TestClient(app)

@pytest.fixture
def mock_evaluation_service():
    """Mocks the evaluation service to avoid actual agent execution during tests."""
    mock_service = MagicMock()
    mock_result = {
        "accuracy": "50.00%",
        "total_questions": 2,
        "correct_predictions": 1,
        "results": [
            {
                "question": "What is the bearing capacity of soil with a friction angle of 30 degrees?",
                "expected_answer": "tool_call",
                "agent_response": "Tool 'calculate_bearing_capacity' executed successfully.",
                "is_correct": True
            },
            {
                "question": "What is love?",
                "expected_answer": "general_knowledge",
                "agent_response": "This appears to be a general knowledge question.",
                "is_correct": False
            }
        ]
    }
    mock_service.run_evaluation.return_value = mock_result
    
    # Use patch to replace the dependency
    with patch("app.routers.evaluation.get_evaluation_service", return_value=mock_service) as mock:
        yield mock

def test_run_evaluation_api(mock_evaluation_service):
    """
    Tests the /evaluation/run endpoint.
    """
    response = client.post("/evaluation/run")
    
    assert response.status_code == 200
    
    # Validate the response against the Pydantic model
    data = response.json()
    summary = EvaluationSummary(**data)
    
    assert summary.accuracy == "50.00%"
    assert summary.total_questions == 2
    assert summary.correct_predictions == 1
    assert len(summary.results) == 2
    assert summary.results[0].is_correct is True
    assert summary.results[1].is_correct is False
