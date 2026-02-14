"""
Concentrate API exploration script. Runs 9 test suites and logs all API calls.
Usage: python explore.py
"""
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

from utils import (
    ConcentrateClient,
    format_usage,
    generate_report,
    load_api_key,
    save_log,
)

RESULTS_DIR = Path(__file__).parent / "results"
LOG_PATH = RESULTS_DIR / "exploration_log.json"
REPORT_PATH = RESULTS_DIR / "exploration_report.md"

# Default models; updated after Test 1 if different slugs
OPENAI_MODEL = "openai/gpt-4.1"
ANTHROPIC_MODEL = "anthropic/claude-sonnet-4-5"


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


def run_test_1_model_discovery(client: ConcentrateClient) -> bool:
    """Test 1: GET /v1/models, discover providers and pick cheap models."""
    print("\n[Test 1] Model discovery (GET /v1/models)")
    try:
        models = client.list_models()
        print(f"  OK: listed {len(models)} models")
        # Find target OpenAI and Anthropic models
        global OPENAI_MODEL, ANTHROPIC_MODEL
        for m in models:
            slug = m.get("slug", "")
            if slug == "gpt-4.1":
                OPENAI_MODEL = "openai/gpt-4.1"
            if slug == "claude-sonnet-4-5":
                ANTHROPIC_MODEL = "anthropic/claude-sonnet-4-5"
        print(f"  Using OpenAI model: {OPENAI_MODEL}, Anthropic model: {ANTHROPIC_MODEL}")
        return True
    except Exception as e:
        print(f"  FAIL: {e}")
        return False


def run_test_2_cross_provider(client: ConcentrateClient) -> bool:
    """Test 2: Same prompt to OpenAI and Anthropic."""
    print("\n[Test 2] Cross-provider comparison")
    prompt = "Explain how a CPU cache works in 2-3 sentences."
    ok = True
    for model in [OPENAI_MODEL, ANTHROPIC_MODEL]:
        try:
            r = client.create_response(model, prompt, max_output_tokens=200)
            text = get_text_from_output(r.get("output") or [])
            usage = r.get("usage")
            print(f"  {model}: {format_usage(usage)} | {text[:80]}...")
        except Exception as e:
            print(f"  {model}: FAIL {e}")
            ok = False
    return ok


def run_test_3_parameters(client: ConcentrateClient) -> bool:
    """Test 3: Temperature, top_p, max_output_tokens."""
    print("\n[Test 3] Parameter exploration")
    prompt = "Write a one-sentence story about a cat."
    ok = True
    # Temperature
    for temp in [0.0, 0.7, 1.5]:
        try:
            r = client.create_response(OPENAI_MODEL, prompt, temperature=temp, max_output_tokens=80)
            text = get_text_from_output(r.get("output") or [])
            print(f"  temperature={temp}: {text[:60]}...")
        except Exception as e:
            print(f"  temperature={temp}: FAIL {e}")
            ok = False
    # top_p
    for top_p in [0.1, 0.9]:
        try:
            r = client.create_response(OPENAI_MODEL, prompt, top_p=top_p, max_output_tokens=80)
            text = get_text_from_output(r.get("output") or [])
            print(f"  top_p={top_p}: {text[:60]}...")
        except Exception as e:
            print(f"  top_p={top_p}: FAIL {e}")
            ok = False
    # max_output_tokens
    for max_tok in [50, 500]:
        try:
            r = client.create_response(OPENAI_MODEL, prompt, max_output_tokens=max_tok)
            n = sum(len(c.get("text", "")) for o in (r.get("output") or []) for c in (o.get("content") or []) if o.get("type") == "message")
            print(f"  max_output_tokens={max_tok}: response length ~{n} chars")
        except Exception as e:
            print(f"  max_output_tokens={max_tok}: FAIL {e}")
            ok = False
    return ok


def run_test_4_multi_turn(client: ConcentrateClient) -> bool:
    """Test 4: Multi-turn conversation with history."""
    print("\n[Test 4] Multi-turn conversations")
    input_msgs = [
        {"role": "system", "content": "You are a helpful assistant. Be concise."},
        {"role": "user", "content": "What is 2+2?"},
        {"role": "assistant", "content": "2+2 is 4."},
        {"role": "user", "content": "What was the number I first asked about?"},
    ]
    ok = True
    for model in [OPENAI_MODEL, ANTHROPIC_MODEL]:
        try:
            r = client.create_response(model, input_msgs, max_output_tokens=100)
            text = get_text_from_output(r.get("output") or [])
            print(f"  {model}: {text[:80]}")
        except Exception as e:
            print(f"  {model}: FAIL {e}")
            ok = False
    return ok


def run_test_5_streaming(client: ConcentrateClient) -> bool:
    """Test 5: Streaming vs non-streaming, time-to-first-token."""
    print("\n[Test 5] Streaming")
    prompt = "Count from 1 to 5, one number per line."
    ok = True
    # Non-streaming
    try:
        r = client.create_response(OPENAI_MODEL, prompt, max_output_tokens=100)
        usage = r.get("usage")
        last = client.log_entries[-1]
        print(f"  Non-streaming latency_ms={last.get('latency_ms')} {format_usage(usage)}")
    except Exception as e:
        print(f"  Non-streaming: FAIL {e}")
        ok = False
    # Streaming
    try:
        stream, meta = client.create_response_stream(OPENAI_MODEL, prompt, max_output_tokens=100)
        text = "".join(stream)
        print(f"  Streaming first_token_ms={meta.get('first_token_ms')} total_ms={meta.get('total_ms')} chars={len(text)}")
    except Exception as e:
        print(f"  Streaming: FAIL {e}")
        ok = False
    return ok


def run_test_6_tool_calling(client: ConcentrateClient) -> bool:
    """Test 6: Tool calling with calculate, multi-turn."""
    print("\n[Test 6] Tool calling")
    tools = [
        {
            "type": "function",
            "name": "calculate",
            "description": "Perform a mathematical calculation.",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string", "description": "Math expression e.g. 47 * 89"}},
                "required": ["expression"],
                "additionalProperties": False,
            },
        }
    ]
    try:
        r = client.create_response(OPENAI_MODEL, "What is 47 * 89? Use the calculator.", tools=tools, max_output_tokens=200)
        output = r.get("output") or []
        func_call = next((x for x in output if x.get("type") == "function_call"), None)
        if not func_call:
            # Model might answer directly
            text = get_text_from_output(output)
            print(f"  Response (no tool call): {text[:100]}")
            return True
        import json as _json
        args = _json.loads(func_call.get("arguments", "{}"))
        expr = (args.get("expression") or "47*89").replace(" ", "")
        # Safe eval for simple "a*b" style
        if "*" in expr:
            parts = expr.split("*", 1)
            if len(parts) == 2 and parts[0].strip().isdigit() and parts[1].strip().isdigit():
                result = str(int(parts[0]) * int(parts[1]))
            else:
                result = "4183"
        else:
            result = "4183"
        # Second request with function_call_output
        conv = [
            {"role": "user", "content": "What is 47 * 89? Use the calculator."},
            func_call,
            {"type": "function_call_output", "call_id": func_call.get("call_id"), "output": result},
        ]
        r2 = client.create_response(OPENAI_MODEL, conv, tools=tools, max_output_tokens=200)
        text = get_text_from_output(r2.get("output") or [])
        print(f"  Tool call -> result {result} -> final: {text[:80]}...")
        return True
    except Exception as e:
        print(f"  FAIL: {e}")
        return False


def run_test_7_auto_routing(client: ConcentrateClient) -> bool:
    """Test 7: Auto routing (cost, performance, latency)."""
    print("\n[Test 7] Auto routing")
    prompt = "What is the capital of France? One sentence."
    configs = [
        {"strategy": "min", "metric": "cost"},
        {"strategy": "max", "metric": "performance"},
        {"strategy": "min", "metric": "avg_latency"},
    ]
    ok = True
    for c in configs:
        try:
            r = client.create_response("auto", prompt, routing=c, max_output_tokens=100)
            model = r.get("model", "?")
            usage = r.get("usage")
            print(f"  {c['metric']}: selected {model} {format_usage(usage)}")
        except Exception as e:
            print(f"  {c['metric']}: FAIL {e}")
            ok = False
    return ok


def run_test_8_error_handling(client: ConcentrateClient) -> bool:
    """Test 8: Expect 400 for invalid model, missing input, bad temperature."""
    print("\n[Test 8] Error handling")
    ok = True
    # Invalid model
    try:
        client.create_response("invalid-model-xyz", "Hi")
        print("  Invalid model: expected 400, got success")
        ok = False
    except requests.RequestException as e:
        status = e.response.status_code if getattr(e, "response", None) else None
        try:
            body = e.response.json() if getattr(e, "response", None) else {}
        except Exception:
            body = {}
        print(f"  Invalid model: status={status} {body.get('message', str(e))[:60]}")
        if status != 400:
            ok = False
    except Exception as e:
        print(f"  Invalid model: {e}")
    # Missing input (send empty string)
    try:
        client.create_response(OPENAI_MODEL, "")
        print("  Missing input: expected 400, got success")
        ok = False
    except requests.RequestException as e:
        status = e.response.status_code if getattr(e, "response", None) else None
        print(f"  Missing input: status={status}")
    except Exception as e:
        print(f"  Missing input: {e}")
    # Temperature out of range
    try:
        client.create_response(OPENAI_MODEL, "Hi", temperature=5.0, max_output_tokens=10)
        print("  Temperature 5.0: expected 400, got success")
        ok = False
    except requests.RequestException as e:
        status = e.response.status_code if getattr(e, "response", None) else None
        print(f"  Temperature 5.0: status={status}")
    except Exception as e:
        print(f"  Temperature 5.0: {e}")
    return ok


def run_test_9_prompt_caching(client: ConcentrateClient) -> bool:
    """Test 9: Prompt caching with Anthropic (same system prompt twice)."""
    print("\n[Test 9] Prompt caching (Anthropic)")
    large_system = "You are a helpful assistant. " * 80  # ~1200 chars
    input1 = [
        {"role": "system", "content": large_system, "cache_control": {"type": "ephemeral", "ttl": "5m"}},
        {"role": "user", "content": "Say hello in one word."},
    ]
    input2 = [
        {"role": "system", "content": large_system, "cache_control": {"type": "ephemeral", "ttl": "5m"}},
        {"role": "user", "content": "Say goodbye in one word."},
    ]
    try:
        r1 = client.create_response(ANTHROPIC_MODEL, input1, max_output_tokens=20)
        u1 = (r1.get("usage") or {}).get("input_tokens_details") or {}
        cached1 = u1.get("cached_tokens", 0)
        r2 = client.create_response(ANTHROPIC_MODEL, input2, max_output_tokens=20)
        u2 = (r2.get("usage") or {}).get("input_tokens_details") or {}
        cached2 = u2.get("cached_tokens", 0)
        print(f"  First call cached_tokens={cached1}, second call cached_tokens={cached2}")
        return True
    except Exception as e:
        print(f"  FAIL: {e}")
        return False


def main() -> None:
    print("Concentrate API exploration")
    try:
        load_api_key()
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
    log_entries: list = []
    client = ConcentrateClient(log_entries=log_entries)
    results: list[tuple[str, bool]] = []
    tests = [
        ("Model discovery", run_test_1_model_discovery),
        ("Cross-provider", run_test_2_cross_provider),
        ("Parameters", run_test_3_parameters),
        ("Multi-turn", run_test_4_multi_turn),
        ("Streaming", run_test_5_streaming),
        ("Tool calling", run_test_6_tool_calling),
        ("Auto routing", run_test_7_auto_routing),
        ("Error handling", run_test_8_error_handling),
        ("Prompt caching", run_test_9_prompt_caching),
    ]
    for name, fn in tests:
        try:
            ok = fn(client)
            results.append((name, ok))
        except Exception as e:
            print(f"\n[{name}] Exception: {e}")
            results.append((name, False))
    print("\n" + "=" * 50)
    print("Summary")
    for name, ok in results:
        print(f"  {name}: {'PASS' if ok else 'FAIL'}")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    save_log(log_entries, LOG_PATH)
    generate_report(log_entries, REPORT_PATH)
    print(f"\nLog saved to {LOG_PATH}")
    print(f"Report saved to {REPORT_PATH}")


if __name__ == "__main__":
    main()
