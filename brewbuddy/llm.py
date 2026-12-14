"""Groq LLM client wrapper for Brew Buddy."""

import os
from dotenv import load_dotenv
from groq import Groq

# Load environment variables (LLM_API_KEY, LLM_MODEL) from .env if present.
load_dotenv()


def call_llm(system: str, user: str) -> tuple[str, int, int]:
    """Send a system + user prompt to Groq and return (answer, input_tokens, output_tokens)."""
    api_key = os.getenv("LLM_API_KEY")
    model = os.getenv("LLM_MODEL")
    if not api_key:
        raise ValueError("LLM_API_KEY is not set in environment or .env")
    if not model:
        raise ValueError("LLM_MODEL is not set in environment or .env")

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0,
    )

    answer_text = response.choices[0].message.content or ""
    if response.usage is None:
        raise RuntimeError("Groq response did not include usage token counts")

    # Read exact token counts from the provider's usage field (never estimated).
    input_tokens = response.usage.prompt_tokens
    output_tokens = response.usage.completion_tokens
    return answer_text, input_tokens, output_tokens
