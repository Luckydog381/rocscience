import json
import requests
import logging

# Configure logging for debugging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

def evaluate_hit_at_k(qna_file, api_url, output_file, top_k=3):
    """
    Evaluate Hit@k and naive answer match using API responses and export the results.

    :param qna_file: Path to the Q&A JSON file.
    :param api_url: The URL of the API endpoint to test.
    :param output_file: Path to the file where results will be exported.
    :param top_k: The number of top results to consider for Hit@k.
    :return: None
    """
    try:
        with open(qna_file, 'r') as file:
            qna_pairs = json.load(file)
    except FileNotFoundError:
        print(f"Error: The file {qna_file} was not found.")
        return
    except json.JSONDecodeError:
        print(f"Error: Failed to decode JSON from the file {qna_file}.")
        return

    total_questions = len(qna_pairs)
    hit_at_k_count = 0
    naive_match_count = 0
    link_match_count = 0
    results = []

    for pair in qna_pairs:
        question = pair['question']
        correct_answer = pair['answer']
        correct_link = pair.get('link', None)

        try:
            # Call the API to get top-k results
            response = requests.post(api_url, json={"question": question, "top_k": top_k})
            response.raise_for_status()
            response_data = response.json()

            # Debugging: Log the API response
            logging.debug(f"API response for question '{question}': {response_data}")

            # Extract answers and links from the API response
            retrieved_answers = [response_data.get("answer", "")]
            retrieved_links = [source.get("link") for source in response_data.get("sources", []) if source.get("link")]

            # Debugging: Log the extracted links
            logging.debug(f"Extracted links for question '{question}': {retrieved_links}")
        except requests.exceptions.RequestException as e:
            logging.error(f"Error: Failed to fetch results for question: {question}. Exception: {e}")
            retrieved_answers = []
            retrieved_links = []

        # Check if the correct answer is in the top-k results
        hit_at_k = correct_answer in retrieved_answers
        if hit_at_k:
            hit_at_k_count += 1

        # Check naive match (exact match with the first retrieved answer)
        naive_match = retrieved_answers and correct_answer == retrieved_answers[0]
        if naive_match:
            naive_match_count += 1

        # Check if the correct link is in the retrieved links
        link_match = any(correct_link == link for link in retrieved_links) if correct_link else False
        if link_match:
            link_match_count += 1

        # Debugging: Log the link match result
        logging.debug(f"Link match for question '{question}': {link_match}")

        # Append result for this question
        results.append({
            "question": question,
            "correct_answer": correct_answer,
            "correct_link": correct_link,
            "retrieved_answers": retrieved_answers,
            "retrieved_links": retrieved_links,
            "hit_at_k": hit_at_k,
            "naive_match": naive_match,
            "link_match": link_match
        })

    overall_hit_at_k = hit_at_k_count / total_questions
    overall_naive_match = naive_match_count / total_questions
    overall_link_match = link_match_count / total_questions

    # Add overall metrics to the results
    results.append({
        "overall_hit_at_k": overall_hit_at_k,
        "overall_naive_match": overall_naive_match,
        "overall_link_match": overall_link_match
    })

    try:
        # Export results to the output file
        with open(output_file, 'w') as outfile:
            json.dump(results, outfile, indent=4)
        print(f"Results exported to {output_file}")
    except IOError as e:
        print(f"Error: Failed to write results to {output_file}. Exception: {e}")

if __name__ == "__main__":
    # Path to the Q&A pairs file
    qna_file = "evaluation/qna_pairs.json"

    # API endpoint URL (replace with the actual endpoint)
    api_url = "http://localhost:8000/api/rag/query"

    # Path to the output file
    output_file = "evaluation/evaluation_results.json"

    # Evaluate Hit@k and naive answer match
    evaluate_hit_at_k(qna_file, api_url, output_file)