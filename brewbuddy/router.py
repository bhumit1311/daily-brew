"""Narrow order-status router to skip the LLM on personal tracking queries."""

import re

# Fixed handover response when a customer asks where their own order is.
ORDER_HANDOVER_MESSAGE = (
    "Orders ship in 1–2 business days and delivery takes 3–7 business days "
    "depending on pin code. To check your order status, please share your order "
    "number and I will hand you over to our support team right away."
)

# Narrow patterns that match personal order-tracking queries (not general policy).
_ORDER_STATUS_PATTERNS = [
    r"\bwhere(?:'s|\s+is)\s+my\s+order\b",
    r"\btrack\s+(?:my\s+)?order\b",
    r"\border\s+tracking\b",
    r"\b(?:my\s+)?order\s+status\b",
    r"\bstatus\s+of\s+my\s+order\b",
    r"\bcheck\s+(?:on\s+)?my\s+order\b",
    r"\bmy\s+order\b.*\b(?:hasn't|has\s+not|didn't|did\s+not|still\s+hasn't|not)\s+(?:arrived|delivered|received)\b",
    r"\bwhen\s+will\s+my\s+order\s+(?:arrive|reach|come|be\s+delivered)\b",
    r"\border\s+kab\s+(?:aayega|aaega|ayega|milega|pahunchega)\b",
    r"\bmera\s+order\b.*\b(?:kab|kaha|kahan|nahi\s+aaya|nhi\s+aaya)\b",
]


def is_order_status(question: str) -> bool:
    """Return True only when the user is asking where/when their own order is."""
    normalized = re.sub(r"\s+", " ", question.lower().replace("’", "'")).strip()
    return any(re.search(pattern, normalized) for pattern in _ORDER_STATUS_PATTERNS)
