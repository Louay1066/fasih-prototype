"""Receives messages, sends answers."""
import json
import logging
import time
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, StringConstraints

from app import checks, models, prompt, store
from config import MAX_HISTORY, MAX_STUDENT_CHARS, MODEL, ROOT

log = logging.getLogger("uvicorn.error")
app = FastAPI(title="Fasih prototype")


class ChatIn(BaseModel):
    chat_id: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    role: Literal["naqid", "mubdi", "muwatin"]
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1,
                                           max_length=MAX_STUDENT_CHARS)]


class RatingIn(BaseModel):
    message_id: int
    good: bool


@app.get("/")
def page():
    return FileResponse(ROOT / "web" / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/api/lesson")
def lesson():
    return {
        "roles": [{"id": key, **role} for key, role in prompt.ROLES.items()],
        "passages": prompt.passages(),
        "glossary": prompt.glossary(),
        "max_chars": MAX_STUDENT_CHARS,
    }


def line(**data):
    return json.dumps(data, ensure_ascii=False) + "\n"


def answer(msg):
    messages = store.history(msg.chat_id, msg.role, MAX_HISTORY - 1)
    if messages and messages[0]["role"] == "assistant":
        messages.pop(0)           # both companies expect the student to speak first
    messages.append({"role": "user", "content": msg.text})

    pieces, started, first = [], time.perf_counter(), None
    try:
        for piece in models.stream_reply(MODEL, prompt.instructions(msg.role), messages):
            if first is None:
                first = round(time.perf_counter() - started, 2)
            pieces.append(piece)
            yield line(piece=piece)
        reply = "".join(pieces)
        if not reply.strip():
            raise RuntimeError("the model sent no text")
        wrong = checks.wrong_quotes(reply, prompt.story())
        message_id = store.save_exchange(
            msg.chat_id, msg.role, msg.text, reply, MODEL, wrong,
            checks.writes_for_student(reply), first)
    except models.MissingKey as key:
        yield line(error=f"مفتاح النموذج غير موجود. أضيفوا {key} إلى ملف .env ثم أعيدوا تشغيل الخادم.")
    except Exception:
        log.exception("The answer failed")
        yield line(error="تعذّر الحصول على الرد. حاولوا مرة أخرى بعد قليل.")
    else:
        yield line(done=True, message_id=message_id, wrong_quotes=wrong)


@app.post("/api/chat")
def chat(msg: ChatIn):
    return StreamingResponse(answer(msg), media_type="application/x-ndjson")


@app.post("/api/rating")
def rate(rating: RatingIn):
    if not store.rate(rating.message_id, rating.good):
        raise HTTPException(404, "No such answer")
    return {"saved": True}
