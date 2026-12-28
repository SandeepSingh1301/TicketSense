# TicketSense

TicketSense is a capstone customer-support ticket classifier for Kartly. The project contains:

- `ReferenceNotebookForTicketsense.ipynb`: the graded, end-to-end notebook for model evaluation, tool use, agent verification, caching, and API tests.
- `main.py`: a lightweight FastAPI service that accepts tickets, classifies them with Groq when a key is configured, and safely escalates every request to a human queue.
- `Dockerfile` and `docker-compose.yml`: the containerized API runtime.
- `docs/PROJECT_GUIDE.md`: a detailed mapping of notebook cells to the capstone tasks.

## Project highlights

- **Intent classification:** Classifies customer-support tickets into order, refund, tracking, and `OTHER` intents.
- **Safe human escalation:** Falls back to `OTHER` when classification is unavailable and routes every API response to human review.
- **FastAPI endpoints:** Provides `GET /`, `GET /healthz`, `POST /tickets`, and a rendered notebook endpoint.
- **Docker support:** Runs the API with `Dockerfile` and `docker-compose.yml` on port `8000`.
- **Notebook evaluation workflow:** Includes baseline scoring, prompt selection, tool use, agent evaluation, model comparison, and API tests.
- **Structured JSON logging:** Emits `ticket_done` and `ticket_rejected` events with request IDs and timing data.
- **Input validation:** Enforces required fields, rejects unknown fields, and limits ticket text to 1–2000 characters with HTTP `422` responses.

## Architecture

![TicketSense architecture](architecture.svg)

The notebook evaluates the model and guarded agent workflow. The production-facing FastAPI route validates each ticket, classifies it when possible, logs the outcome, and returns a safe human-escalation response.

## API example

Request:

```http
POST /tickets
Content-Type: application/json

{"ticket_id":"T-1001","text":"Where is my order?"}
```

Response:

```json
{
  "request_id": "a1b2c3d4",
  "intent": "track_order",
  "action": "ESCALATE",
  "reply": "Thanks for writing to Kartly. A colleague is looking at your request and will reply within 24 hours.",
  "needs_human": true
}
```

## Notebook and Docker proof

The notebook preview shows the evaluation workflow and the Docker capture shows the expected container startup and health check.

![TicketSense notebook preview](notebook-preview.svg)

![TicketSense Docker startup](docker-startup.svg)

## Prerequisites

- Python 3.11 or newer (the Docker image uses Python 3.12)
- Git
- Docker Desktop, if running the API in a container
- A Groq API key for live model calls
- VS Code with the Microsoft Python and Jupyter extensions for the notebook workflow

## Configuration

Create a local environment file:

```bash
copy .env.example .env       # Windows PowerShell: Copy-Item .env.example .env
```

Set the key in `.env`:

```dotenv
GROQ_API_KEY=your_groq_api_key_here
```

Keep `.env` private. It is ignored by Git. Never paste the key into notebook cells, source code, chat, or logs.

## Run the notebook locally

From the project directory:

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1       # Windows PowerShell
pip install -r requirements.txt
```

On macOS or Linux, activate with `source .venv/bin/activate` instead.

Open `ReferenceNotebookForTicketsense.ipynb` in VS Code, select the interpreter from `.venv`, restart the kernel, and choose **Run All**. Save the notebook after the run completes.

The notebook evaluates the baseline classifier, prompt versions, structured tool use, the guarded agent, asynchronous classification, model selection, and five in-process API tests. Review the outputs for Tasks 5, 8, 10, 11, and 12 and the final success summary before treating a run as complete.

### Quota and cache behavior

The complete evaluation can exceed Groq free-plan limits. If a run is rate-limited, wait for the quota window to reset, restart the kernel, and run all cells again. Completed model responses are reused from `.ticketsense_cache` when the notebook's `TS_CACHE_DIR` setting is enabled; failed or incomplete calls are retried. Do not use reserved `TEST` rows as few-shot examples.

## Run the FastAPI service locally

Install the requirements, configure `.env`, then start the service:

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Check the service:

```bash
curl http://127.0.0.1:8000/healthz
```

Expected response:

```json
{"status":"ok"}
```

Submit a ticket:

```bash
curl -X POST http://127.0.0.1:8000/tickets ^
  -H "Content-Type: application/json" ^
  -d "{\"ticket_id\":\"T-1001\",\"text\":\"Where is my order?\"}"
```

The service returns a `request_id`, an intent, the action `ESCALATE`, a holding reply, and `needs_human: true`. Model failures and missing `GROQ_API_KEY` fail safely to `OTHER`; the API does not perform order changes, refunds, or other customer-account actions.

### API contract

`POST /tickets` accepts:

```json
{
  "ticket_id": "string",
  "text": "1 to 2000 characters"
}
```

Successful responses contain:

```json
{
  "request_id": "8-hex-character-id",
  "intent": "cancel_order | change_order | track_order | get_refund | track_refund | OTHER",
  "action": "ESCALATE",
  "reply": "Thanks for writing to Kartly. A colleague is looking at your request and will reply within 24 hours.",
  "needs_human": true
}
```

Invalid or extra fields return HTTP `422` with a request ID and validation details. `GET /` and `GET /healthz` return `{"status":"ok"}`. The notebook is available from `GET /notebooks/ReferenceNotebookForTicketsense.ipynb` as rendered HTML.

## Run the API with Docker

Ensure Docker Desktop is running and `.env` contains the key, then run:

```bash
docker compose up --build -d
curl http://127.0.0.1:8000/healthz
docker compose logs -f ticketsense-api
docker compose down
```

The API is bound to `127.0.0.1:8000` on the host. The container restarts unless stopped and writes structured JSON events to stdout.

## Observability and troubleshooting

Look for `ticket_done` events for completed requests and `ticket_rejected` events for validation failures. Each event includes a short request ID; use it to correlate the HTTP response with container logs.

- `OTHER` with `needs_human: true`: expected when no key is configured or the model returns an unsupported label.
- `422`: check that `ticket_id` and `text` are present, that no unknown fields were supplied, and that `text` is between 1 and 2000 characters.
- Model error: inspect the `error` field in the `ticket_done` log, verify the key and network access, and retry only after the service is healthy.
- Container will not start: run `docker compose logs ticketsense-api` and confirm the image was rebuilt after dependency or source changes.

## Repository hygiene

Do not commit `.env`, `.ticketsense_cache`, virtual environments, notebook checkpoints, or Python bytecode. The project is designed to keep credentials out of source control; rotate a key immediately if it has been exposed.

For the step-by-step operating procedure, see `SOP_TicketSense.md`.
