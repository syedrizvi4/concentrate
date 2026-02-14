"""
Smart Assistant CLI: interactive chatbot using Concentrate API with smart routing.
- Uses a cheap LLM call to classify every user message as SIMPLE or COMPLEX.
- Routes SIMPLE -> OpenAI GPT-4.1, COMPLEX -> Anthropic Claude Sonnet 4.5.
- Shows classification, model, usage, and session summary.
Usage: python smart_assistant.py
"""
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from utils import ConcentrateClient, format_usage, load_api_key

# Routing targets
MODEL_CLASSIFIER = "openai/gpt-4.1"  # fast, used only for classification
MODEL_SIMPLE = "openai/gpt-4.1"
MODEL_COMPLEX = "anthropic/claude-sonnet-4-5"

CLASSIFIER_PROMPT = """You are a query router. Your only job is to classify the user message below into exactly one of two categories.

SIMPLE — greetings, casual chat, short factual questions, yes/no questions, single-word lookups, simple math, anything a small cheap model can handle well.
COMPLEX — requests that need reasoning, step-by-step explanations, code generation, debugging, analysis, comparisons, long-form writing, creative writing, math proofs, or any task where a more capable model would produce noticeably better results.

Rules:
- Reply with EXACTLY one word: SIMPLE or COMPLEX. Nothing else.
- When in doubt, choose COMPLEX.

User message:
"""


def classify_query(client: ConcentrateClient, user_message: str) -> tuple[str, str]:
    """
    Use the LLM to judge the user message.
    Returns (label, raw_model_reply) where label is "simple" or "complex".
    """
    prompt = CLASSIFIER_PROMPT + user_message

    try:
        r = client.create_response(
            MODEL_CLASSIFIER,
            prompt,
            max_output_tokens=5,
            temperature=0.0,
        )
        raw = ""
        for item in r.get("output") or []:
            if item.get("type") == "message" and item.get("role") == "assistant":
                for c in item.get("content") or []:
                    if c.get("type") == "output_text":
                        raw = c.get("text", "").strip()
        label = raw.upper().strip().rstrip(".")
        if label == "SIMPLE":
            return "simple", raw
        return "complex", raw
    except Exception:
        # If classifier fails, default to complex (safer: use stronger model)
        return "complex", "classifier error"


def build_messages(history: list[dict], new_user_message: str) -> list | str:
    """Build input: when no history, return plain string; else array of messages."""
    if not history:
        return new_user_message
    out = []
    for m in history:
        content = m["content"]
        if content == "":
            content = " "
        out.append({"role": m["role"], "content": content})
    out.append({"role": "user", "content": new_user_message})
    return out


def get_text_from_output(output: list) -> str:
    """Extract assistant text from response output array."""
    if not output:
        return ""
    for item in output:
        if item.get("type") == "message" and item.get("role") == "assistant":
            for c in item.get("content") or []:
                if c.get("type") == "output_text" and c.get("text"):
                    return c["text"]
    return ""


def main() -> None:
    print("Smart Assistant (Concentrate API)")
    print("  Each message is classified by an LLM before routing.")
    print("  SIMPLE -> OpenAI GPT-4.1 | COMPLEX -> Anthropic Claude Sonnet 4.5")
    print("  Type 'quit' to exit.\n")
    try:
        load_api_key()
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
    client = ConcentrateClient()
    history: list[dict] = []
    session_calls = 0
    session_tokens = 0
    models_used: dict[str, int] = {}

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            break

        # Step 1: LLM classifier judges the query
        classification, verdict = classify_query(client, user_input)
        # Step 2: Route according to classification
        model = MODEL_SIMPLE if classification == "simple" else MODEL_COMPLEX
        print(f"  [classifier verdict: {verdict} -> {model}]")

        # Step 3: Send user message to the chosen model
        messages = build_messages(history, user_input)
        try:
            r = client.create_response(model, messages, max_output_tokens=500)
            full_text = get_text_from_output(r.get("output") or [])
            actual_model = r.get("model") or "?"
            usage = r.get("usage")
            if usage:
                session_tokens += usage.get("total_tokens", 0)
                ustr = format_usage(usage)
            else:
                ustr = "usage N/A"
            session_calls += 1
            models_used[actual_model] = models_used.get(actual_model, 0) + 1
            print(f"Assistant: {full_text}")
            print(f"  [model: {actual_model} | {ustr}]\n")
            history.append({"role": "user", "content": user_input})
            history.append({"role": "assistant", "content": full_text if full_text.strip() else " "})
        except Exception as e:
            err_detail = ""
            if hasattr(e, "response") and e.response is not None:
                try:
                    err_detail = e.response.json()
                except Exception:
                    err_detail = getattr(e.response, "text", "")[:200]
            if err_detail:
                print(f"  Error: {e}\n  Detail: {err_detail}\n")
            else:
                print(f"  Error: {e}\n")

    print("\n--- Session summary ---")
    print(f"  Total requests: {session_calls} (+ classification calls)")
    print(f"  Total tokens: {session_tokens}")
    print("  Models used:", models_used)


if __name__ == "__main__":
    main()
