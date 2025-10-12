import json
from fastapi import Depends
from app.services.agent_service import AgentService, get_agent_service

class EvaluationService:
    def __init__(self, agent_service: AgentService):
        self.agent_service = agent_service
        self.qa_pairs_path = "evaluation/test_qa_pairs.json"

    def load_qa_pairs(self) -> list[dict]:
        """Loads the question-answer pairs from the JSON file."""
        try:
            with open(self.qa_pairs_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return []

    def run_evaluation(self) -> dict:
        """
        Runs the evaluation by sending questions to the agent and comparing
        the responses to the expected answers.
        """
        qa_pairs = self.load_qa_pairs()
        if not qa_pairs:
            return {"error": "No QA pairs found for evaluation."}

        results = []
        correct_predictions = 0

        for item in qa_pairs:
            question = item["question"]
            expected_answer = item["expected_answer"]
            
            # Get the agent's response
            agent_response = self.agent_service.execute(question)

            # Simple evaluation: check if the expected answer is in the agent's response
            is_correct = expected_answer.lower() in agent_response.lower()
            if is_correct:
                correct_predictions += 1
            
            results.append({
                "question": question,
                "expected_answer": expected_answer,
                "agent_response": agent_response,
                "is_correct": is_correct
            })

        accuracy = (correct_predictions / len(qa_pairs)) * 100 if qa_pairs else 0

        return {
            "accuracy": f"{accuracy:.2f}%",
            "total_questions": len(qa_pairs),
            "correct_predictions": correct_predictions,
            "results": results
        }

def get_evaluation_service(agent_service: AgentService = Depends(get_agent_service)) -> EvaluationService:
    return EvaluationService(agent_service)
