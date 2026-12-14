# improved.py: skips the LLM for order-status queries and sends only top-k BM25 KB entries.
import json
import time
from brewbuddy.llm import call_llm
from brewbuddy.retrieval import retrieve
from brewbuddy.router import ORDER_HANDOVER_MESSAGE, is_order_status

SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew
coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""


def answer(question):
    start = time.time()
    if is_order_status(question):
        return {
            "question": question,
            "answer": ORDER_HANDOVER_MESSAGE,
            "input_tokens": 0,
            "output_tokens": 0,
            "latency_s": round(time.time() - start, 2),
            "retrieved_ids": [],
            "used_llm": False,
        }

    entries = retrieve(question, k=3)
    kb = "\n".join(entry["raw"] for entry in entries)
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
        "retrieved_ids": [entry["id"] for entry in entries],
        "used_llm": True,
    }


if __name__ == "__main__":
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    results = [answer(q) for q in questions]
    with open("results_improved.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
