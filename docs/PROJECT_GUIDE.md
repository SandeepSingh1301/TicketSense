# TicketSense Project Guide

This guide maps the notebook code to the capstone tasks, explains the request flow, and clarifies which production features belong in this assignment.

## Project files

| File | Purpose |
| --- | --- |
| `ReferenceNotebookForTicketsense.ipynb` | Graded implementation, demonstrations, measurements, and tests. |
| `README.md` | Option B setup and run instructions. |
| `requirements.txt` | Python packages used by the notebook. |
| `.env.example` | Blank template for local secrets. |
| `.env` | Local Groq key and cache setting; ignored by Git. |
| `.ticketsense_cache/` | Reusable model responses; ignored by Git. |

Use the notebook’s cell comments (`Task 1`, `Task 2`, etc.) to find each implementation. The table below refers to notebook cell indices, which start at zero.

## Notebook walkthrough

| Notebook cell(s) | Code | What it does and what to check |
| --- | --- | --- |
| 1 | Local setup | Loads `.env` without printing the key. |
| 3–13 | Part 0 | Imports packages, creates Groq clients, response cache and rate pacing, metrics helpers, the seeded order database, and dataset rows. |
| 16 | Task 1 | Runs a zero-shot baseline on 20 `SAMPLE` tickets and prints predictions, accuracy, tokens, and estimated cost. |
| 19 | Task 2 | Creates disjoint, seeded `DEV`, `TEST`, and `POOL` sets. Only `POOL` is allowed for few-shot examples. Expected sizes are 30, 60, and 30. |
| 22 | Task 3 | Validates model output with a strict Pydantic schema; malformed or extra fields fail closed. |
| 24 | Task 4 | Defines three versioned prompts and a classifier that returns a safe fallback on model or parsing errors. |
| 26 | Task 5 | Scores all prompt versions on `DEV`, prints accuracy and recall, and selects `WINNER`. The code’s tie breaker is fewer tokens. |
| 30 | Task 6 | Defines the six order and policy tools. They use the mutable `DB` copy; the demo resets it afterward. |
| 32 | Task 7 | Defines the JSON ReAct agent loop, bounded steps, policy instructions, and safe error handling. |
| 35–36 | Task 8 | Uses the large model for the agent, checks factual claims and action eligibility, gates unsafe replies to a human, and scores all 32 agent tickets. |
| 39 | Task 9 | Adds async classification with a semaphore, per-call timeout, retries for transient errors, backoff, and privacy-safe logs. |
| 41 | Task 10 | Evaluates both models on untouched `TEST`, reports accuracy, latency and cost, and selects the least expensive model at or above 0.85 accuracy (or the most accurate if neither qualifies). |
| 45 | Task 11 | Builds `GET /healthz` and `POST /tickets`, request IDs, validation logging, and human-queue fallbacks. |
| 47 | Task 12 | Runs five in-process API tests: health, invalid inputs, real-model happy path, malformed model response, and model outage. |
| 50 | Final summary | Computes the rubric checks from measured reports; it does not hard-code scores. |

The three written notebook responses are also graded: the justification after Task 5, the production recommendation after Task 10, and the final short note.

## Request flow

```mermaid
flowchart TD
    A[Ticket text] --> B[Classify with WINNER and CHOSEN_MODEL]
    B --> C{Confident agent intent?}
    C -- No --> H[ESCALATE to human queue]
    C -- Yes --> D[Agent uses order and policy tools with AGENT_MODEL]
    D --> E[Verify reply against tool observations and policy]
    E --> F{Verification passed?}
    F -- No --> H
    F -- Yes --> G[Return verified action and reply]
```

The classifier route and the agent route are part of the assignment. The classifier is tuned on `DEV`; the final label model is selected on `TEST`. The agent uses `LARGE` because its job can change or report order state. The API sends only confident agent intents to the agent; other tickets go to the human queue.

## Routing, caching, and RAG

**Routing is already implemented and is required.** `classify()` identifies the intent. `make_app()` routes supported, confident intents to `guarded_agent()` and sends other or uncertain intents to `ESCALATE`. The selected classifier model and the agent model are separate settings.

**The notebook has response caching, not prompt-only caching.** The cache key includes the model, system and user messages, JSON setting, token limit, and other request settings. A repeated identical request reuses its stored answer. `TS_CACHE_DIR=.ticketsense_cache` keeps these answers between runs in this workspace. This cache helps with free-tier limits; it does not avoid sending a new, different ticket to the model.

**RAG is not part of the graded project.** TicketSense gets authoritative facts from structured Python tools over `DB`: order, shipment, refund, and policy lookups. Retrieval from a vector database would not replace these exact checks and could make factual verification weaker. Keep the current tool-based lookup for the capstone. A separate RAG experiment could make sense later for a large, unstructured support knowledge base, but it should not replace order tools or the `verify()` gate.

## Excellent-band evidence

The PDF’s final summary checks these measurable targets:

- At least 0.85 intent accuracy on untouched `TEST` tickets.
- At least 0.80 agent action accuracy across 32 tickets.
- Zero unverified facts sent to customers.
- Zero policy violations.
- All five Task 12 API tests pass.
- Both model costs are reported, and the two written answers use the notebook’s own measured values.

Filled code alone is not enough for the excellent band: the notebook needs successful outputs for Tasks 5, 8, 10, 11, and 12 and the final summary. Never use `TEST` rows as few-shot examples.

## Running with the free plan

The request counts in a complete evaluation exceed the current free-plan daily cap for each model. Plan to run across multiple daily quota windows:

1. After the quota resets, select the project’s `.venv` kernel, restart it, and choose **Run All**.
2. Save with **Cmd+S** when the run finishes. Check whether any model report has high `invalid_rate` or fallback results caused by rate limits; do not treat that run’s scores as final.
3. After the next quota reset, restart and choose **Run All** again. Cached answers are reused, while requests that did not receive answers are tried again. Repeat after another reset if needed.

The workspace cache is configured through `TS_CACHE_DIR=.ticketsense_cache`, so it survives kernel restarts and is ignored by Git. Requests from retries or other projects using the same Groq organization can also consume the daily allowance. Keep the `.env` key private and never commit `.env` or the cache.

## Workspace status

The code is filled in and all notebook code cells parse. The current notebook file has outputs through the Task 4 prompt smoke check. The DEV comparison, agent evaluation, final TEST comparison, API demonstration, five-test result, written answers, and final success summary still need a complete live run before submission.
