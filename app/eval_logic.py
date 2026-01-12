import json
import os
from typing import List, Dict
from app.rag import retrieve_context, generate_answer

DATA_FILE = "data/eval_set.json"


def load_eval_set() -> List[Dict]:
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading eval set: {e}")
        return []


def save_eval_set(data: List[Dict]):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def run_evaluation(questions: List[str]) -> List[Dict]:
    results = []
    for q in questions:
        # Retrieve
        context = retrieve_context(q)
        # Generate
        answer = generate_answer(q, context)

        results.append({"question": q, "answer": answer, "context": context})
    return results
