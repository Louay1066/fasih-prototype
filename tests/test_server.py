import json

import pytest
from fastapi.testclient import TestClient

from app import main, models, prompt, store


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "chats.db")
    return TestClient(main.app)


def fake(monkeypatch, *pieces, seen=None, error=None):
    def stream(model_key, instructions, messages):
        if seen is not None:
            seen.append((instructions, messages))
        yield from pieces
        if error:
            raise error
    monkeypatch.setattr(models, "stream_reply", stream)


def ask(client, text="مرحبا", role="naqid", chat_id="c1"):
    r = client.post("/api/chat", json={"chat_id": chat_id, "role": role, "text": text})
    assert r.status_code == 200
    return [json.loads(line) for line in r.text.splitlines()]


def test_lesson_has_three_roles_and_fourteen_passages(client):
    lesson = client.get("/api/lesson").json()
    assert [r["id"] for r in lesson["roles"]] == ["naqid", "mubdi", "muwatin"]
    assert [p["n"] for p in lesson["passages"]] == list(range(1, 15))
    assert lesson["passages"][5]["text"].startswith("فقالت المطوَّقة")


def test_prompt_order_is_fixed_parts_first():
    text = prompt.instructions("naqid")
    marks = ["# حدود المساعدة", "[1] قال الملك", "- حَيْن", "كاتب من أصل فارسي", "# دورك الآن: الناقد"]
    places = [text.index(m) for m in marks]
    assert places == sorted(places)


def test_answer_streams_is_checked_and_saved(client, monkeypatch):
    fake(monkeypatch, "قالت ", "«في الاتحاد قوة».")
    lines = ask(client)
    assert [l["piece"] for l in lines[:-1]] == ["قالت ", "«في الاتحاد قوة»."]
    assert lines[-1]["done"] and lines[-1]["wrong_quotes"] == ["في الاتحاد قوة"]
    assert [m["content"] for m in store.history("c1", "naqid", 20)] == ["مرحبا", "قالت «في الاتحاد قوة»."]


def test_each_role_keeps_its_own_history(client, monkeypatch):
    seen = []
    fake(monkeypatch, "رد", seen=seen)
    ask(client, "أول", "naqid")
    ask(client, "ثان", "mubdi")
    ask(client, "ثالث", "naqid")
    assert [m["content"] for m in seen[1][1]] == ["ثان"]
    assert [m["content"] for m in seen[2][1]] == ["أول", "رد", "ثالث"]


def test_trimmed_history_starts_with_the_student(client, monkeypatch):
    seen = []
    fake(monkeypatch, "رد", seen=seen)
    for i in range(15):
        ask(client, str(i))
    sent = seen[-1][1]
    assert len(sent) <= main.MAX_HISTORY
    assert sent[0]["role"] == "user" and sent[-1]["content"] == "14"


def test_failed_answer_is_reported_and_not_saved(client, monkeypatch):
    fake(monkeypatch, "نصف", error=RuntimeError("secret detail"))
    lines = ask(client)
    assert "error" in lines[-1] and "secret" not in json.dumps(lines)
    assert store.history("c1", "naqid", 20) == []


def test_empty_answer_is_an_error(client, monkeypatch):
    fake(monkeypatch)
    assert "error" in ask(client)[-1]


def test_missing_key_is_explained(client, monkeypatch):
    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    assert ".env" in ask(client)[-1]["error"]


@pytest.mark.parametrize("body", [
    {"chat_id": "c", "role": "naqid", "text": "ا" * 1501},
    {"chat_id": "c", "role": "naqid", "text": "   "},
    {"chat_id": "c", "role": "other", "text": "مرحبا"},
])
def test_bad_messages_are_refused(client, body):
    assert client.post("/api/chat", json=body).status_code == 422


def test_rating_can_be_changed_and_needs_a_real_answer(client, monkeypatch):
    fake(monkeypatch, "رد")
    mid = ask(client)[-1]["message_id"]
    assert client.post("/api/rating", json={"message_id": mid, "good": True}).status_code == 200
    assert client.post("/api/rating", json={"message_id": mid, "good": False}).status_code == 200
    assert store.rating(mid) is False
    assert client.post("/api/rating", json={"message_id": 999, "good": True}).status_code == 404
