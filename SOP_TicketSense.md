# TicketSense Standard Operating Procedure

**Scope:** `main.py`, `ReferenceNotebookForTicketsense.ipynb`, and `docker-compose.yml`  
**Safety rule:** uncertain requests remain escalated to a human.

## Purpose

TicketSense classifies customer-support tickets when a Groq key is available. The current FastAPI service always returns `ESCALATE` and `needs_human: true`; it does not change orders, issue refunds, or send final customer actions.

## Prerequisites and configuration

1. Install Python 3.11 or newer. The container uses Python 3.12.
2. Copy `.env.example` to `.env` and set `GROQ_API_KEY` locally.
3. Keep `.env` private. Never put the key in source code, notebook cells, chat, or logs. Rotate it if exposed.
4. Use Docker Desktop for the container procedure.

## Start the local API

From the project directory, run:

`python -m venv .venv`  
`.\\.venv\\Scripts\\Activate.ps1`  
`pip install -r requirements.txt`  
`uvicorn main:app --reload --host 127.0.0.1 --port 8000`

Verify readiness with `curl http://127.0.0.1:8000/healthz`. Expected response: `{"status":"ok"}`. Do not accept tickets if the check fails.

## Process a ticket

1. Send `POST /tickets` with `ticket_id` and `text`.
2. Capture `request_id` for correlation with logs.
3. Treat `intent` as a routing hint only. Supported labels are `cancel_order`, `change_order`, `track_order`, `get_refund`, `track_refund`, and `OTHER`.
4. Place the ticket in human review. `action` is always `ESCALATE` and `needs_human` is always `true`.
5. Use the returned holding reply only as an acknowledgement; the reviewer owns the final response.

## Validation and fallback

| Condition | Behavior | Action |
|---|---|---|
| Missing or extra fields | HTTP `422` with request details | Correct the payload; do not retry unchanged. |
| Empty text or text over 2000 characters | HTTP `422` | Request a valid ticket body. |
| Missing API key | Intent `OTHER`; escalated | Configure the key through `.env` if classification is required. |
| Model error or unsupported label | Fallback to `OTHER`; escalated | Review logs and let a human handle it. |

## Monitoring

The service writes one-line JSON events to standard output. Use `request_id` to correlate the response and log.

- `ticket_done` records intent, duration, escalation status, and any model error type.
- `ticket_rejected` records validation failures and the request path.
- Repeated model errors: verify the key, provider availability, and network access; keep tickets in the human queue.
- Restart loop: inspect `docker compose logs ticketsense-api`, verify requirements, and rebuild after changes.

## Docker operation

Start with `docker compose up --build -d`; check with `curl http://127.0.0.1:8000/healthz`; follow logs with `docker compose logs -f ticketsense-api`; stop with `docker compose down`.

The compose file binds the API to `127.0.0.1:8000` and uses `.env`. Do not publish it broadly without a security review.

## Notebook evaluation

1. Select the project `.venv` interpreter as the notebook kernel.
2. Restart the kernel and run all cells from the top.
3. Review Tasks 5, 8, 10, 11, and 12 plus the final success summary.
4. If Groq rate limits interrupt the run, wait for the quota window, restart the kernel, and run all again. The ignored `.ticketsense_cache` directory reuses completed responses when configured.
5. Save only after measured outputs are complete. Do not use `TEST` rows as few-shot examples.

## Shutdown and handoff checklist

- Confirm the last health check passed or record the failure for the next operator.
- Confirm accepted tickets have a `request_id` and are in human review.
- Stop local or Docker services when they are no longer needed.
- Do not delete cache or notebook outputs until the evaluation owner confirms they are no longer needed.
- Record timestamp, `request_id`, and error type for incidents, but never record credentials or full customer secrets.

## Quick reference

| Endpoint or command | Purpose |
|---|---|
| `GET /` | Basic service status |
| `GET /healthz` | Readiness check |
| `POST /tickets` | Validate, classify, and escalate a ticket |
| `GET /notebooks/ReferenceNotebookForTicketsense.ipynb` | Render the reference notebook as HTML |
| `docker compose logs -f ticketsense-api` | Inspect service logs |
