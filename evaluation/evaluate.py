import json
import asyncio
from typing import List, Dict, Any, Tuple
import logging
from pathlib import Path

from rag.retriever import HybridRetriever
from config.settings import settings

logger = logging.getLogger(__name__)

class OfflineEvaluator:
    """
    Offline evaluation system for RAG performance
    Measures hit@k and keyword overlap metrics
    """
    
    def __init__(self):
        self.retriever = HybridRetriever()
        self.test_data = self._load_test_qa_pairs()
    
    def _load_test_qa_pairs(self) -> List[Dict[str, Any]]:
        """Load test Q/A pairs from JSON file"""
        try:
            test_file = Path(__file__).parent / "test_qa_pairs.json"
            with open(test_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading test data: {e}")
            return []
    
    def calculate_hit_at_k(self, retrieved_sources: List[str], expected_sources: List[str], k: int = 5) -> bool:
        """
        Calculate hit@k metric - did any expected source appear in top-k results?
        
        Args:
            retrieved_sources: List of source names from retrieval
            expected_sources: List of expected source names
            k: Number of top results to consider
            
        Returns:
            True if any expected source found in top-k, False otherwise
        """
        top_k_sources = retrieved_sources[:k]
        
        for expected in expected_sources:
            for retrieved in top_k_sources:
                if expected.lower() in retrieved.lower():
                    return True
        return False
    
    def calculate_keyword_overlap(self, answer: str, expected_keywords: List[str]) -> float:
        """
        Calculate keyword overlap between generated answer and expected keywords
        
        Args:
            answer: Generated answer text
            expected_keywords: List of expected keywords
            
        Returns:
            Overlap score (0.0 to 1.0)
        """
        if not expected_keywords:
            return 0.0
        
        answer_lower = answer.lower()
        matches = 0
        
        for keyword in expected_keywords:
            if keyword.lower() in answer_lower:
                matches += 1
        
        return matches / len(expected_keywords)
    
    async def evaluate_single_question(self, qa_pair: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate a single Q/A pair
        
        Args:
            qa_pair: Dictionary containing question, expected answer, sources, and keywords
            
        Returns:
            Evaluation results for this question
        """
        question = qa_pair["question"]
        expected_sources = qa_pair["expected_sources"]
        expected_keywords = qa_pair["keywords"]
        
        try:
            # Perform RAG query
            response = await self.retriever.query(question)
            
            # Extract source names from retrieval results
            retrieved_sources = [source.source for source in response.sources]
            
            # Calculate metrics
            hit_at_1 = self.calculate_hit_at_k(retrieved_sources, expected_sources, k=1)
            hit_at_3 = self.calculate_hit_at_k(retrieved_sources, expected_sources, k=3)
            hit_at_5 = self.calculate_hit_at_k(retrieved_sources, expected_sources, k=5)
            
            keyword_overlap = self.calculate_keyword_overlap(response.answer, expected_keywords)
            
            return {
                "question_id": qa_pair["id"],
                "question": question,
                "answer": response.answer,
                "retrieved_sources": retrieved_sources,
                "expected_sources": expected_sources,
                "hit_at_1": hit_at_1,
                "hit_at_3": hit_at_3,
                "hit_at_5": hit_at_5,
                "keyword_overlap": keyword_overlap,
                "source_scores": [source.score for source in response.sources],
                "trace": response.trace
            }
            
        except Exception as e:
            logger.error(f"Error evaluating question {qa_pair['id']}: {e}")
            return {
                "question_id": qa_pair["id"],
                "question": question,
                "error": str(e),
                "hit_at_1": False,
                "hit_at_3": False,
                "hit_at_5": False,
                "keyword_overlap": 0.0
            }
    
    async def run_evaluation(self) -> Dict[str, Any]:
        """
        Run complete evaluation on all test Q/A pairs
        
        Returns:
            Comprehensive evaluation results
        """
        logger.info(f"Starting evaluation with {len(self.test_data)} test cases")
        
        results = []
        for qa_pair in self.test_data:
            result = await self.evaluate_single_question(qa_pair)
            results.append(result)
            logger.info(f"Evaluated question {qa_pair['id']}: hit@5={result.get('hit_at_5', False)}")
        
        # Calculate aggregate metrics
        total_questions = len(results)
        successful_results = [r for r in results if "error" not in r]
        
        if successful_results:
            avg_hit_at_1 = sum(r["hit_at_1"] for r in successful_results) / len(successful_results)
            avg_hit_at_3 = sum(r["hit_at_3"] for r in successful_results) / len(successful_results)
            avg_hit_at_5 = sum(r["hit_at_5"] for r in successful_results) / len(successful_results)
            avg_keyword_overlap = sum(r["keyword_overlap"] for r in successful_results) / len(successful_results)
        else:
            avg_hit_at_1 = avg_hit_at_3 = avg_hit_at_5 = avg_keyword_overlap = 0.0
        
        summary = {
            "total_questions": total_questions,
            "successful_evaluations": len(successful_results),
            "failed_evaluations": total_questions - len(successful_results),
            "metrics": {
                "hit_at_1": avg_hit_at_1,
                "hit_at_3": avg_hit_at_3,
                "hit_at_5": avg_hit_at_5,
                "keyword_overlap": avg_keyword_overlap
            },
            "detailed_results": results
        }
        
        logger.info(f"Evaluation completed. Hit@5: {avg_hit_at_5:.2f}, Keyword overlap: {avg_keyword_overlap:.2f}")
        
        return summary
    
    def print_evaluation_results(self, results: Dict[str, Any]) -> None:
        """Print formatted evaluation results"""
        print("\n" + "="*60)
        print("ROCSCIENCE RAG EVALUATION RESULTS")
        print("="*60)
        
        print(f"\nTotal Questions: {results['total_questions']}")
        print(f"Successful Evaluations: {results['successful_evaluations']}")
        print(f"Failed Evaluations: {results['failed_evaluations']}")
        
        print(f"\nMETRICS:")
        print(f"Hit@1: {results['metrics']['hit_at_1']:.3f}")
        print(f"Hit@3: {results['metrics']['hit_at_3']:.3f}")
        print(f"Hit@5: {results['metrics']['hit_at_5']:.3f}")
        print(f"Keyword Overlap: {results['metrics']['keyword_overlap']:.3f}")
        
        print(f"\nDETAILED RESULTS:")
        for result in results['detailed_results']:
            if "error" not in result:
                print(f"\nQ{result['question_id']}: {result['question']}")
                print(f"  Hit@1: {result['hit_at_1']}, Hit@3: {result['hit_at_3']}, Hit@5: {result['hit_at_5']}")
                print(f"  Keyword Overlap: {result['keyword_overlap']:.3f}")
                print(f"  Top Sources: {result['retrieved_sources'][:3]}")
            else:
                print(f"\nQ{result['question_id']}: ERROR - {result['error']}")

# CLI function for running evaluation
async def main():
    """Main function for running offline evaluation"""
    logging.basicConfig(level=logging.INFO)
    
    evaluator = OfflineEvaluator()
    
    if not evaluator.test_data:
        print("No test data found. Please ensure test_qa_pairs.json exists.")
        return
    
    print("Starting offline evaluation...")
    results = await evaluator.run_evaluation()
    
    # Print results
    evaluator.print_evaluation_results(results)
    
    # Save results to file
    output_file = Path(__file__).parent / "evaluation_results.json"
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\nResults saved to: {output_file}")

if __name__ == "__main__":
    asyncio.run(main())
