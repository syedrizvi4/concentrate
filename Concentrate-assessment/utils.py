"""
Shared utilities for Concentrate API: client, logging, report generation.
"""
import json
import os
import time
from pathlib import Path
from typing import Any, Generator, Optional

import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.concentrate.ai/v1"


def load_api_key() -> str:
    """Load API key from CONCENTRATE_API_KEY (set in env or .env)."""
    key = os.environ.get("CONCENTRATE_API_KEY", "").strip()
    if not key:
        raise ValueError(".env or environment must contain CONCENTRATE_API_KEY=sk-cn-...")
    return key


class ConcentrateClient:
    """Wrapper for Concentrate AI API with automatic request/response logging."""

    def __init__(self, api_key: Optional[str] = None, log_entries: Optional[list] = None):
        self.api_key = api_key or load_api_key()
        self.log_entries = log_entries if log_entries is not None else []
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        })

    def _log(self, entry: dict) -> None:
        self.log_entries.append(entry)

    def list_models(self) -> list:
        """GET /v1/models - list all available models (no auth required per docs)."""
        url = f"{BASE_URL}/models/"
        start = time.perf_counter()
        try:
            # Docs say this endpoint does not require auth; use it anyway for consistency
            r = self.session.get(url, timeout=30)
            latency_ms = round((time.perf_counter() - start) * 1000)
            data = r.json() if r.content else []
            self._log({
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "latency_ms": latency_ms,
                "method": "GET",
                "url": url,
                "request": {},
                "response_status": r.status_code,
                "response_body": data if isinstance(data, list) else [data],
                "usage": None,
            })
            r.raise_for_status()
            return data if isinstance(data, list) else [data]
        except requests.RequestException as e:
            latency_ms = round((time.perf_counter() - start) * 1000)
            self._log({
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "latency_ms": latency_ms,
                "method": "GET",
                "url": url,
                "request": {},
                "response_status": getattr(e.response, "status_code", None),
                "response_body": getattr(e.response, "text", str(e)),
                "usage": None,
                "error": str(e),
            })
            raise

    def create_response(
        self,
        model: str,
        input: Any,
        *,
        stream: bool = False,
        max_output_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        tools: Optional[list] = None,
        tool_choice: Optional[Any] = None,
        routing: Optional[dict] = None,
        **kwargs: Any,
    ) -> dict:
        """POST /v1/responses - create a response (non-streaming)."""
        url = f"{BASE_URL}/responses"
        payload = {"model": model, "input": input}
        if stream:
            payload["stream"] = True
        if max_output_tokens is not None:
            payload["max_output_tokens"] = max_output_tokens
        if temperature is not None:
            payload["temperature"] = temperature
        if top_p is not None:
            payload["top_p"] = top_p
        if tools is not None:
            payload["tools"] = tools
        if tool_choice is not None:
            payload["tool_choice"] = tool_choice
        if routing is not None:
            payload["routing"] = routing
        payload.update(kwargs)

        start = time.perf_counter()
        try:
            r = self.session.post(url, json=payload, timeout=60)
            latency_ms = round((time.perf_counter() - start) * 1000)
            try:
                body = r.json()
            except Exception:
                body = r.text
            usage = None
            if isinstance(body, dict) and "usage" in body:
                usage = body["usage"]
            self._log({
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "latency_ms": latency_ms,
                "method": "POST",
                "url": url,
                "request": payload,
                "response_status": r.status_code,
                "response_body": body,
                "usage": usage,
            })
            r.raise_for_status()
            return body
        except requests.RequestException as e:
            # Only log here if we didn't get a response (e.g. connection error); 4xx/5xx already logged in try
            if getattr(e, "response", None) is None:
                latency_ms = round((time.perf_counter() - start) * 1000)
                self._log({
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "latency_ms": latency_ms,
                    "method": "POST",
                    "url": url,
                    "request": payload,
                    "response_status": None,
                    "response_body": str(e),
                    "usage": None,
                    "error": str(e),
                })
            raise

    def create_response_stream(
        self,
        model: str,
        input: Any,
        *,
        max_output_tokens: Optional[int] = None,
        routing: Optional[dict] = None,
        **kwargs: Any,
    ) -> tuple[Generator[str, None, None], dict]:
        """
        POST /v1/responses with stream=True. Returns (text_generator, metadata).
        metadata is updated as the stream runs; after consuming the generator it has
        first_token_ms, total_ms, usage, model.
        """
        url = f"{BASE_URL}/responses"
        payload = {"model": model, "input": input, "stream": True}
        if max_output_tokens is not None:
            payload["max_output_tokens"] = max_output_tokens
        if routing is not None:
            payload["routing"] = routing
        payload.update(kwargs)

        start = time.perf_counter()
        metadata: dict = {"first_token_ms": None, "total_ms": None, "usage": None, "model": None}

        def gen() -> Generator[str, None, None]:
            try:
                with self.session.post(url, json=payload, timeout=60, stream=True) as r:
                    if r.status_code != 200:
                        err = r.text
                        self._log({
                            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "latency_ms": round((time.perf_counter() - start) * 1000),
                            "method": "POST",
                            "url": url,
                            "request": payload,
                            "response_status": r.status_code,
                            "response_body": err,
                            "usage": None,
                            "error": err,
                        })
                        r.raise_for_status()
                    for line in r.iter_lines():
                        if not line:
                            continue
                        line_str = line.decode("utf-8", errors="replace")
                        if line_str.startswith("data: "):
                            data_str = line_str[6:].strip()
                            if data_str == "[DONE]" or data_str == "":
                                continue
                            try:
                                event = json.loads(data_str)
                            except json.JSONDecodeError:
                                continue
                            delta_text = None
                            if event.get("type") == "response.output_text.delta" and event.get("delta"):
                                delta_text = event["delta"] if isinstance(event["delta"], str) else (event.get("delta") or {}).get("text", "")
                            elif event.get("type") == "content_delta":
                                d = event.get("delta") or {}
                                delta_text = d.get("text", "") if isinstance(d, dict) else ""
                            if delta_text:
                                if metadata["first_token_ms"] is None:
                                    metadata["first_token_ms"] = round((time.perf_counter() - start) * 1000)
                                yield delta_text
                            if event.get("type") == "response.completed" and "response" in event:
                                resp = event["response"]
                                metadata["usage"] = resp.get("usage")
                                metadata["model"] = resp.get("model")
            finally:
                metadata["total_ms"] = round((time.perf_counter() - start) * 1000)
                self._log({
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "latency_ms": metadata["total_ms"],
                    "method": "POST",
                    "url": url,
                    "request": payload,
                    "response_status": 200,
                    "response_body": "(streamed)",
                    "usage": metadata.get("usage"),
                    "stream_metadata": {
                        "first_token_ms": metadata.get("first_token_ms"),
                        "total_ms": metadata.get("total_ms"),
                    },
                })

        return gen(), metadata


def format_usage(usage: Optional[dict]) -> str:
    """Pretty-print token usage for console."""
    if not usage:
        return "usage: N/A"
    parts = []
    parts.append(f"in={usage.get('input_tokens', 0)} out={usage.get('output_tokens', 0)} total={usage.get('total_tokens', 0)}")
    if usage.get("input_tokens_details", {}).get("cached_tokens"):
        parts.append(f"cached={usage['input_tokens_details']['cached_tokens']}")
    return " ".join(parts)


def save_log(log_entries: list, path: str | Path) -> None:
    """Write log entries to JSON file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Avoid non-serializable types
    out = []
    for e in log_entries:
        out.append({k: v for k, v in e.items()})
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")


def generate_report(log_entries: list, path: str | Path) -> None:
    """Generate markdown summary report from log entries."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Concentrate API Exploration Report",
        "",
        f"Generated from {len(log_entries)} API call(s).",
        "",
        "## Summary by request",
        "",
        "| # | Timestamp | Method | Latency (ms) | Status | Model/Endpoint | Usage |",
        "|---|-----------|--------|--------------|--------|----------------|-------|",
    ]
    for i, e in enumerate(log_entries, 1):
        ts = e.get("timestamp", "")
        method = e.get("method", "")
        lat = e.get("latency_ms", "")
        status = e.get("response_status", "")
        req = e.get("request") or {}
        model = req.get("model", req.get("url", ""))
        usage = e.get("usage")
        if usage:
            ustr = f"in={usage.get('input_tokens', 0)} out={usage.get('output_tokens', 0)}"
        else:
            ustr = "—"
        lines.append(f"| {i} | {ts} | {method} | {lat} | {status} | {model} | {ustr} |")
    lines.extend([
        "",
        "## Findings",
        "",
        "- All requests and responses are stored in `exploration_log.json`.",
        "- Check `response_status` 200 for success; 4xx/5xx for errors.",
        "- Streaming requests show `(streamed)` in response_body; see `stream_metadata` for first_token_ms.",
        "",
    ])
    path.write_text("\n".join(lines), encoding="utf-8")
