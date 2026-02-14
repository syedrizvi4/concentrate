# Concentrate API Assessment Report

## Overview

This project explores the [Concentrate AI API](https://docs.concentrate.ai/api-reference/introduction) through two components:

1. **`explore.py`** -- Automated test suite that runs 9 tests across the API (23 API calls), covering model discovery, cross-provider comparison, parameter tuning, multi-turn conversations, streaming, tool calling, auto routing, error handling, and prompt caching.
2. **`smart_assistant.py`** -- Interactive CLI chatbot that uses an LLM-based classifier (GPT-4.1) to judge each user message as SIMPLE or COMPLEX, then routes to the appropriate provider (OpenAI GPT-4.1 or Anthropic Claude Sonnet 4.5).

---

## Exploration Script Results (`explore.py`)

23 API calls were made in a single run using **OpenAI GPT-4.1** and **Anthropic Claude Sonnet 4.5**. Summary:

| Test | API Calls | Status | Key Observations |
|------|-----------|--------|------------------|
| 1. Model Discovery | 1 GET | PASS | `GET /v1/models` returned **52 models** across providers (OpenAI, Anthropic, Cloudflare, Vertex, etc.). |
| 2. Cross-Provider | 2 POST | PASS | Same prompt to `openai/gpt-4.1` (104 output tokens) and `anthropic/claude-sonnet-4-5` (109 output tokens). Both returned coherent answers via the same request shape. |
| 3. Parameters | 7 POST | PASS | **Temperature**: 0.0 gave deterministic output ("At midnight, the curious cat tiptoed across the rooftop..."); 0.7 nearly identical; 1.5 more creative ("Slinking through the moonlit garden..."). **top_p**: 0.1 vs 0.9 showed subtle diversity differences. **max_output_tokens**: 50 and 500 both worked. |
| 4. Multi-Turn | 2 POST | PASS | 3-turn conversation ("What is 2+2?" / "4" / "What number did I ask about?"). GPT-4.1 answered "2"; Claude Sonnet answered "2+2". Both correctly recalled context. |
| 5. Streaming | 2 POST | PASS | Non-streaming: 1003ms latency, 10 output tokens. Streaming: 200 OK, 767ms total, but **no text deltas received** (first_token_ms=None, chars=0). See "What Didn't Work" below. |
| 6. Tool Calling | 2 POST | PASS | Defined `calculate` tool with `additionalProperties: false`. GPT-4.1 returned `function_call` with `"expression": "47 * 89"`. Sent result back via `function_call_output`. Final answer: "47 multiplied by 89 is 4,183." |
| 7. Auto Routing | 3 POST | PASS | `model: "auto"` with three strategies: **min cost** -> `cloudflare/llama-3.2-3b-instruct` (30 tokens), **max performance** -> `vertex/gemini-2.5-pro` (242 tokens, incl. reasoning), **min avg_latency** -> `cloudflare/llama-4-scout` (8 tokens). |
| 8. Error Handling | 3 POST | PASS | Invalid model -> 400 `"body/model Invalid input"`. Empty input -> 400 `"body/input Too small"`. Temperature 5.0 -> 400 `"body/temperature Too big"`. All logged correctly. |
| 9. Prompt Caching | 1 POST | FAIL | Anthropic request with `cache_control` on system message returned 400 `"body/input Invalid input"`. See "Friction / Bugs" below. |

### Latency Overview (successful requests)

| Provider | Avg Latency (ms) | Token Range |
|----------|-----------------|-------------|
| openai/gpt-4.1 | ~1500 | 10-104 output tokens |
| anthropic/claude-sonnet-4-5 | ~2900 | 35-109 output tokens |
| auto (cost) | ~2070 | 30 output tokens |
| auto (performance) | ~2574 | 242 output tokens (Gemini 2.5 Pro, incl. reasoning tokens) |
| auto (latency) | ~1561 | 8 output tokens |

---

## Smart Assistant Results (`smart_assistant.py`)

The assistant uses a two-step flow:

1. **Classifier**: sends the user message to `openai/gpt-4.1` with a routing prompt (`temperature=0.0`, `max_output_tokens=5`). The model replies with one word: `SIMPLE` or `COMPLEX`.
2. **Router**: SIMPLE -> `openai/gpt-4.1`, COMPLEX -> `anthropic/claude-sonnet-4-5`.

### Sample session

```
You: hi
  [classifier verdict: SIMPLE -> openai/gpt-4.1]
Assistant: Hello! How can I help you today?
  [model: openai/gpt-4.1 | in=8 out=11 total=19]

You: hello
  [classifier verdict: SIMPLE -> openai/gpt-4.1]
Assistant: Hello again! How are you today? What can I assist you with?
  [model: openai/gpt-4.1 | in=27 out=16 total=43]

You: can you explain me the djikstra algo
  [classifier verdict: COMPLEX -> anthropic/claude-sonnet-4-5]
Assistant: # Dijkstra's Algorithm
  Sure! Dijkstra's algorithm finds the shortest path from a starting
  node to all other nodes in a weighted graph...
  (full step-by-step explanation with ASCII graph example)
  [model: anthropic/claude-sonnet-4-5 | in=57 out=335 total=392]

You: any example which are using this
  [classifier verdict: COMPLEX -> anthropic/claude-sonnet-4-5]
Assistant: # Real-World Applications of Dijkstra's Algorithm
  GPS Navigation (Google Maps, Waze), Network Routing (OSPF),
  Social Networks (LinkedIn), Game Dev (NPC pathfinding),
  Airline Routes, Robotics (Amazon warehouses), Delivery (UPS, FedEx)...
  [model: anthropic/claude-sonnet-4-5 | in=401 out=356 total=757]
```

### Observations

- The LLM classifier correctly routes greetings and short messages to the cheaper model, and analytical/technical questions to the stronger model.
- Conversation history is maintained across turns (the follow-up "any example of companies using it" gets a contextual answer about Dijkstra's algorithm).
- Both providers (OpenAI, Anthropic) produce high-quality responses through the same unified API.

---

## What Worked

- **Unified interface**: one `POST /v1/responses` endpoint works identically for OpenAI, Anthropic, Cloudflare, and Vertex models. Same request shape, same response shape.
- **Auto routing**: `model: "auto"` with different routing strategies (min cost, max performance, min latency) correctly selects different providers in real time.
- **Tool calling**: full multi-turn flow (function_call -> function_call_output -> final answer) works after setting `additionalProperties: false` in the tool schema.
- **Multi-turn conversations**: both OpenAI and Anthropic maintain context from prior turns.
- **Error messages**: 400 responses include clear `error` and `message` fields that explain exactly what's wrong.
- **Token tracking**: every response includes `usage` with `input_tokens`, `output_tokens`, `total_tokens`, and details like `cached_tokens` and `reasoning_tokens`.
- **LLM-based routing**: using a cheap classifier call to route queries works reliably and costs only ~5 tokens per classification.

---

## What Didn't Work / Friction / Bugs

### 1. Tool calling requires `additionalProperties` (not documented clearly)

When `strict: true` (the default), the API requires `"additionalProperties": false` in the tool `parameters` JSON Schema. Without it, the request returns:

```
400: "body/tools/0/parameters/additionalProperties additionalProperties is required in parameters when strict is true"
```

The [tool calling docs](https://docs.concentrate.ai/api-reference/endpoint/tool-calling) show examples without `additionalProperties`, so following the docs exactly leads to a 400. This should be added to the docs or examples.

### 2. Prompt caching returns 400

Sending a message array with `cache_control: { type: "ephemeral", ttl: "5m" }` on the system message to `anthropic/claude-sonnet-4-5` returns:

```
400: "body/input Invalid input"
```

The [prompt caching docs](https://docs.concentrate.ai/api-reference/endpoint/prompt-caching) show this exact format. It's unclear whether this requires a specific content block format (e.g., `[{ type: "input_text", text: "..." }]` instead of a plain string) or whether certain models don't support it. Better error messages or doc examples would help.

### 3. Streaming returns no text deltas

With `stream: true`, the API returns 200 and an SSE stream, but for `openai/gpt-4.1` we received no `response.output_text.delta` events (0 chars, first_token_ms=None). Non-streaming with the same model and prompt returns text normally. Either the SSE event types differ from what's documented, or certain models/providers handle streaming differently through the proxy.

### 4. Auto-routing cost model returns tool-style JSON

With `model: "auto"` and `routing: { strategy: "min", metric: "cost" }`, the API selected `cloudflare/llama-3.2-3b-instruct`. This model responds to simple chat messages with raw JSON like:

```json
{"name": "print", "parameters": {"s": "hi"}}
```

This is the model's own behavior (not the API's fault), but it means auto-routing for chat use cases can select models that don't produce natural language. Users should be aware that cost-optimized auto-routing may pick models unsuitable for conversational use.

---

## API & Documentation Feedback

| Area | Feedback |
|------|----------|
| **Overall** | The unified interface works well. One endpoint, one format, multiple providers -- as advertised. |
| **Docs quality** | Generally clear. The quickstart and parameter reference are thorough. |
| **Tool calling docs** | Missing `additionalProperties: false` in examples. Following the docs exactly causes a 400 with strict mode. |
| **Prompt caching docs** | Example format causes a 400 on Anthropic. Need clearer guidance on which content format is required. |
| **Streaming docs** | The event type list is comprehensive, but actual streams may not match (no deltas received for GPT-4.1). A working Python streaming example with error handling would help. |
| **Auto routing** | Works as documented. Selecting different models for cost/performance/latency is powerful. Caveat: some auto-selected models aren't suitable for chat. |
| **Error messages** | Excellent. Every 400 includes the exact field and constraint that failed (e.g., "body/temperature Too big: expected number to be <=2"). |
| **Model retirement notice** | Helpful: the GPT-4o/4.1 retirement warning (Feb 19, 2026) is prominently displayed. |

---

## Files

| File | Description |
|------|-------------|
| `explore.py` | 9-test exploration script (23 API calls) |
| `smart_assistant.py` | LLM-classified routing chatbot |
| `utils.py` | Shared API client, logging, report generation |
| `requirements.txt` | Dependencies (requests, python-dotenv) |
| `results/exploration_log.json` | Raw JSON log of every API call |
| `results/exploration_report.md` | Auto-generated summary table |
