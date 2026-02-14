# Concentrate API Exploration Report

Generated from 23 API call(s).

## Summary by request

| # | Timestamp | Method | Latency (ms) | Status | Model/Endpoint | Usage |
|---|-----------|--------|--------------|--------|----------------|-------|
| 1 | 2026-02-14T20:58:13Z | GET | 1853 | 200 |  | — |
| 2 | 2026-02-14T20:58:15Z | POST | 2442 | 200 | openai/gpt-4.1 | in=20 out=104 |
| 3 | 2026-02-14T20:58:19Z | POST | 3638 | 200 | anthropic/claude-sonnet-4-5 | in=22 out=109 |
| 4 | 2026-02-14T20:58:20Z | POST | 1437 | 200 | openai/gpt-4.1 | in=17 out=26 |
| 5 | 2026-02-14T20:58:22Z | POST | 1524 | 200 | openai/gpt-4.1 | in=17 out=26 |
| 6 | 2026-02-14T20:58:23Z | POST | 1488 | 200 | openai/gpt-4.1 | in=17 out=35 |
| 7 | 2026-02-14T20:58:25Z | POST | 1506 | 200 | openai/gpt-4.1 | in=17 out=25 |
| 8 | 2026-02-14T20:58:26Z | POST | 1669 | 200 | openai/gpt-4.1 | in=17 out=25 |
| 9 | 2026-02-14T20:58:28Z | POST | 1348 | 200 | openai/gpt-4.1 | in=17 out=30 |
| 10 | 2026-02-14T20:58:30Z | POST | 2301 | 200 | openai/gpt-4.1 | in=17 out=34 |
| 11 | 2026-02-14T20:58:31Z | POST | 1312 | 200 | openai/gpt-4.1 | in=51 out=10 |
| 12 | 2026-02-14T20:58:33Z | POST | 1610 | 200 | anthropic/claude-sonnet-4-5 | in=48 out=12 |
| 13 | 2026-02-14T20:58:34Z | POST | 1003 | 200 | openai/gpt-4.1 | in=20 out=10 |
| 14 | 2026-02-14T20:58:35Z | POST | 767 | 200 | openai/gpt-4.1 | — |
| 15 | 2026-02-14T20:58:36Z | POST | 1286 | 200 | openai/gpt-4.1 | in=59 out=17 |
| 16 | 2026-02-14T20:58:38Z | POST | 1845 | 200 | openai/gpt-4.1 | in=82 out=13 |
| 17 | 2026-02-14T20:58:39Z | POST | 1456 | 200 | auto | in=114 out=30 |
| 18 | 2026-02-14T20:58:44Z | POST | 4226 | 200 | auto | in=10 out=242 |
| 19 | 2026-02-14T20:58:45Z | POST | 1309 | 200 | auto | in=196 out=8 |
| 20 | 2026-02-14T20:58:45Z | POST | 420 | 400 | invalid-model-xyz | — |
| 21 | 2026-02-14T20:58:46Z | POST | 415 | 400 | openai/gpt-4.1 | — |
| 22 | 2026-02-14T20:58:46Z | POST | 415 | 400 | openai/gpt-4.1 | — |
| 23 | 2026-02-14T20:58:46Z | POST | 417 | 400 | anthropic/claude-sonnet-4-5 | — |

## Findings

- All requests and responses are stored in `exploration_log.json`.
- Check `response_status` 200 for success; 4xx/5xx for errors.
- Streaming requests show `(streamed)` in response_body; see `stream_metadata` for first_token_ms.
