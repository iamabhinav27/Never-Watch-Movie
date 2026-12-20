# Nebula AI — Implementation and API guide

Nebula AI is a conversational discovery layer for Never Watch Movie, not a general-purpose LLM or a streaming service.

## Components

| Component | Responsibility |
|---|---|
| `backend/routers/chat.py` | Validate messages, dispatch intent, call the existing recommender, expose timings |
| `recommendation_engine/chatbot/intent_parser.py` | Parse explicit preferences and numerical bounds |
| `recommendation_engine/chatbot/ollama_intent.py` | Infer missing genre/mood labels using a fixed local model, validate output, cache successful inferences |
| `recommendation_engine/chatbot/conversation.py` | Bounded temporary sessions and preference refinement |
| `recommendation_engine/chatbot/movie_queries.py` | Resolve eligible title queries, find similar movies and compare films |
| `recommendation_engine/chatbot/recommendation_explanation.py` | Answer context-aware why/why-not requests from prior results |
| `frontend/src/pages/ChatPage.tsx` | Conversation UI, cards, contributions, retry and session context |
| `frontend/src/services/chatApi.ts` | HTTP client |

## Request flow

1. Validate message and result limit.
2. Recognize explanation, comparison, details and similarity requests before new discovery.
3. For new discovery, parse explicit filters; optional Qwen3 assists with missing genre/mood labels.
4. Execute the existing V2 engine and enforce the validated regional eligibility policy.
5. Save recent result IDs, scores and contributions in a bounded session; return catalog-grounded results and response timings.

Qwen3 does not produce recommendation scores or final movie lists. Model failure does not disable deterministic recommendations. Explicit preferences are not relaxed to obtain results; inferred labels may be dropped if they produce no matches.

## Local model setup

Install and start Ollama, then run:

```powershell
ollama pull qwen3:4b-instruct-2507-q4_K_M
ollama list
```

The backend calls the fixed local endpoint `http://127.0.0.1:11434/api/generate`, with a 12-second socket timeout, JSON schema, temperature 0, 2048-token context and up to 100 predicted tokens. The model keep-alive is 15 minutes. It is optional; validated inference is cached, while unavailable/busy/invalid inference falls back gracefully. Do not expose port 11434 publicly.

## API

### GET /chat/health

Returns chat readiness, configured model name and semantic cache counters. Readiness indicates the recommendation engine is available; it does not guarantee Ollama is reachable.

### POST /chat/message

| Field | Type | Meaning |
|---|---|---|
| message | string | Required; 3–1000 characters after trimming |
| limit | integer | Optional; 1–10, defaults to 5 |
| session_id | UUID or null | Optional search-session identifier |
| follow_up | boolean | Optional; true means refine existing preferences |
| ai_assist | boolean | Optional; defaults to true; enables LLM assistance for new discovery |

Example PowerShell:

```powershell
$uri = "http://127.0.0.1:8001/chat/message"
$first = Invoke-RestMethod -Uri $uri -Method Post -ContentType "application/json" -Body (@{
    message = "Recommend animated adventure movies"
    limit = 5
    ai_assist = $true
} | ConvertTo-Json)

$explanation = Invoke-RestMethod -Uri $uri -Method Post -ContentType "application/json" -Body (@{
    message = "Why this movie?"
    session_id = $first.session_id
} | ConvertTo-Json)

$refined = Invoke-RestMethod -Uri $uri -Method Post -ContentType "application/json" -Body (@{
    message = "Under two hours"
    session_id = $first.session_id
    follow_up = $true
} | ConvertTo-Json)
```

Depending on intent, the successful response contains `assistant`, `reply`, `session_id`, `status`, `count`, `results`, `ai`, `timings_ms`, and optionally `preferences`, `intent`, `source_movie` and `explanation`.

- The `ai.status` field distinguishes applied/skipped/disabled/fallback/no-inference and inferred-label fallback.
- `ai.cache_hit` indicates reuse of validated model output.
- `timings_ms` reports server-side total, Ollama and questionnaire ranking durations. Other dispatch paths have zero recorded questionnaire ranking duration even when they perform similarity processing or explanation.
- HTTP 422 covers invalid request shapes; HTTP 400 covers unsupported/invalid preferences; HTTP 410 covers unavailable refinement context; HTTP 503 covers an unavailable engine.

Ranking scores represent model scores, not probabilities that someone will like a movie.

## Session and caching boundaries

Sessions expire 30 minutes after the last search and are capped at 256 entries per process. Start a new chat after restarting the backend. Sessions have no persistent account authentication. Only use the local development service until production session security has been reviewed.

Both the MiniLM embedding and Ollama label caches are limited to 128 entries with 15-minute TTLs. Exact hashed query keys avoid storing raw prompts as cache keys. Inference failures are not cached. Eligibility and scores are checked on each discovery, not cached as full results.

## Evaluation

```powershell
python -m unittest backend.tests.test_chat_context backend.tests.test_chat_performance -v
python scripts/evaluate_nebula.py
```

The development regression suite passed 16/16 tests using simulations. The live evaluator passed 27/27 defined cases including 6/6 expected-label inference checks, with 2,825 eligible catalog IDs. These sample checks are not evidence of general recommendation accuracy. The generated review CSV is for human relevance ratings, which remain pending.

## Deployment limitations

The full private/generated V2 data/model/graph files and cached MiniLM model must be provisioned separately. The first request on an unloaded system can be slow; model preloading is a deployment task. Before public use, review authentication, session isolation, CORS, HTTPS, resource limits, privacy, logging, model/server access control and artifact usage rights. AWS deployment is not yet complete.
