from fastapi import APIRouter, Depends
from app.services.evaluation_service import EvaluationService, get_evaluation_service
from app.schemas.evaluation import EvaluationSummary

router = APIRouter()

@router.post("/run", response_model=EvaluationSummary)
def run_evaluation(
    evaluation_service: EvaluationService = Depends(get_evaluation_service)
):
    """
    Triggers a full evaluation of the agent against the predefined
    question-answer pairs.
    """
    return evaluation_service.run_evaluation()
