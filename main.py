import json
import os
import time
import uuid

from dotenv import find_dotenv, load_dotenv
from fastapi import FastAPI, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from nbconvert import HTMLExporter
from nbformat import read as read_notebook
from openai import OpenAI
from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field


load_dotenv(dotenv_path=find_dotenv(usecwd=True), override=True)

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
MODEL = "openai/gpt-oss-20b"
HOLDING_REPLY = (
    "Thanks for writing to Kartly. A colleague is looking at your request "
    "and will reply within 24 hours."
)
INTENTS = {
    "cancel_order",
    "change_order",
    "track_order",
    "get_refund",
    "track_refund",
    "OTHER",
}


class TicketIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ticket_id: str
    text: str = Field(min_length=1, max_length=2000)


class TicketOut(BaseModel):
    request_id: str
    intent: str
    action: str
    reply: str
    needs_human: bool


def log_json(**fields):
    print(json.dumps(fields, sort_keys=True), flush=True)


def classify(text: str) -> str:
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        return "OTHER"

    client = OpenAI(base_url=GROQ_BASE_URL, api_key=key, max_retries=0)
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "Classify the customer ticket into exactly one label: "
                    "cancel_order, change_order, track_order, get_refund, "
                    "track_refund, or OTHER. Return JSON with an intent key."
                ),
            },
            {"role": "user", "content": text},
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )
    parsed = json.loads(response.choices[0].message.content or "{}")
    intent = parsed.get("intent")
    return intent if intent in INTENTS else "OTHER"


def make_app() -> FastAPI:
    app = FastAPI()

    @app.get("/")
    def root():
        return {"status": "ok"}

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    @app.get("/notebooks/ReferenceNotebookForTicketsense.ipynb")
    def reference_notebook():
        notebook = Path(__file__).with_name("ReferenceNotebookForTicketsense.ipynb")
        with notebook.open(encoding="utf-8") as source:
            parsed = read_notebook(source, as_version=4)
        rendered, _ = HTMLExporter(template_name="lab").from_notebook_node(parsed)
        return HTMLResponse(rendered, headers={"Content-Disposition": "inline"})

    @app.exception_handler(RequestValidationError)
    async def rejected(request: Request, err: RequestValidationError):
        request_id = uuid.uuid4().hex[:8]
        log_json(
            event="ticket_rejected",
            request_id=request_id,
            path=request.url.path,
            errors=len(err.errors()),
        )
        return JSONResponse(
            status_code=422,
            headers={"X-Request-ID": request_id},
            content={
                "request_id": request_id,
                "detail": jsonable_encoder(err.errors()),
            },
        )

    @app.post("/tickets", response_model=TicketOut)
    def handle_ticket(body: TicketIn, response: Response):
        request_id = uuid.uuid4().hex[:8]
        response.headers["X-Request-ID"] = request_id
        started = time.perf_counter()
        intent = "OTHER"
        error = None

        try:
            intent = classify(body.text)
        except Exception as err:
            error = type(err).__name__
        finally:
            log_json(
                event="ticket_done",
                request_id=request_id,
                ticket_id=body.ticket_id,
                intent=intent,
                action="ESCALATE",
                needs_human=True,
                duration_ms=round((time.perf_counter() - started) * 1000, 1),
                error=error,
            )

        return TicketOut(
            request_id=request_id,
            intent=intent,
            action="ESCALATE",
            reply=HOLDING_REPLY,
            needs_human=True,
        )

    return app


app = make_app()
