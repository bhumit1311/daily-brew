"""BM25 knowledge base retrieval with lightweight Hinglish query expansion."""

import glob
import re
from rank_bm25 import BM25Okapi

# Plain Hinglish and colloquial synonym map applied to queries before BM25 search.
HINGLISH_SYNONYMS = {
    "kitne din": "days last",
    "kitni": "how much",
    "kitna": "how much",
    "kab": "when",
    "kaise": "how",
    "chalega": "last shelf life finish",
    "kholne": "opened opening",
    "banana": "prepare make",
    "garbh": "pregnancy",
    "pregnant": "pregnancy",
    "dil": "heart",
    "paise": "refund money",
    "wapas": "return refund",
    "toota": "damaged broken",
    "kharab": "spoiled damaged",
    "send back": "return returned refund",
    "money back": "refund",
    "come back": "refund",
    "warm": "spoiled damaged",
    "sour": "spoiled damaged",
    "delivered": "delivery",
    "leaking": "damaged leaking broken",
    "palpitations": "heart conditions",
    "blood pressure": "heart conditions medication",
    "tablets": "medication",
}

# Common English glue words removed so they do not outrank domain keywords in BM25.
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "give", "got", "has", "have", "i", "if", "in", "is", "it",
    "me", "my", "of", "on", "one", "or", "should", "so", "that", "the",
    "their", "this", "to", "was", "what", "with", "you", "your",
}


def _tokenize(text: str) -> list[str]:
    """Split text into lowercase alphanumeric tokens without common stopwords."""
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOPWORDS]


def _expand_query(question: str) -> str:
    """Append English synonyms for any Hinglish terms found in the question."""
    q_lower = question.lower()
    expansions = [
        english
        for hinglish, english in HINGLISH_SYNONYMS.items()
        if re.search(r"\b" + re.escape(hinglish) + r"\b", q_lower)
    ]
    if not expansions:
        return question
    return question + " " + " ".join(expansions)


def _load_kb_entries(kb_glob: str = "kb/*.txt") -> list[dict]:
    """Load KB files and parse id, topic, text, and raw contents."""
    entries = []
    for path in sorted(glob.glob(kb_glob)):
        raw = open(path, encoding="utf-8").read().strip()
        entry = {"id": path, "topic": "", "text": raw, "raw": raw}
        for line in raw.splitlines():
            if line.startswith("id:"):
                entry["id"] = line.split(":", 1)[1].strip()
            elif line.startswith("topic:"):
                entry["topic"] = line.split(":", 1)[1].strip()
            elif line.startswith("text:"):
                entry["text"] = line.split(":", 1)[1].strip()
        entries.append(entry)
    return entries


# Build the KB list and BM25 index once at import time.
_KB_ENTRIES = _load_kb_entries()
_BM25_INDEX = BM25Okapi([_tokenize(e["topic"] + " " + e["text"]) for e in _KB_ENTRIES])


def retrieve(question: str, k: int = 3) -> list[dict]:
    """Return the top k KB entries ranked by BM25 for the expanded question."""
    expanded = _expand_query(question)
    query_tokens = _tokenize(expanded)
    scores = _BM25_INDEX.get_scores(query_tokens)
    ranked_indices = sorted(range(len(_KB_ENTRIES)), key=lambda i: scores[i], reverse=True)
    return [_KB_ENTRIES[i] for i in ranked_indices[:k]]
