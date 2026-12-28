"""Ask Gemini to write a LeetCode solution (with retries + model fallback)."""
import os
import re
import time

from google import genai

SYSTEM = (
    "You are an expert competitive programmer. Return ONLY the complete solution "
    "code in a single fenced code block, using exactly the provided starter "
    "signature (class/function names). No explanation outside the code block. "
    "Prefer optimal time complexity and add a brief complexity comment."
)

# Tried in order after the primary model if it keeps failing (e.g. 503 high demand).
FALLBACKS = ["gemini-4-neon", "gemini-4-hydrogen", "gemini-3.5-flash-lite"]


def extract_code(text: str) -> str:
    m = re.search(r"```[a-zA-Z0-9+#]*\n(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip() + "\n"


def _generate(prompt: str, primary: str) -> str:
    client = genai.Client(http_options={"timeout": 180_000})  # 3 min per call
    models = [primary] + [m for m in FALLBACKS if m != primary]
    last_err = None
    for model in models:
        for attempt in range(1, 4):
            try:
                print(f"  model={model} try={attempt}")
                it = client.interactions.create(
                    model=model, input=prompt, system_instruction=SYSTEM
                )
                if it.output_text:
                    return it.output_text
            except Exception as e:  # 503 / timeouts / disconnects
                last_err = e
                print(f"  failed: {type(e).__name__}: {str(e)[:120]}")
                time.sleep(min(10 * attempt, 30))
    raise RuntimeError(f"All Gemini models failed: {last_err}")


def solve(model: str, problem: dict, lang: str, starter: str, feedback: str = "") -> str:
    prompt = (
        f"Problem #{problem['questionFrontendId']}: {problem['title']} "
        f"({problem['difficulty']})\n\n{problem['text']}\n\n"
        f"Language: {lang}\nStarter code:\n```\n{starter}\n```\n"
    )
    if feedback:
        prompt += f"\nYour previous attempt failed with:\n{feedback}\nFix it.\n"
    return extract_code(_generate(prompt, model))
