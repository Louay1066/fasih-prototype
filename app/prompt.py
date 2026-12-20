"""Reads the lesson and role files and joins them into the model's instructions.

The files are read on every call, so an edit shows up in the next answer
without restarting the server.
"""
import re

from config import ROOT

ROLES = {
    "naqid": {"name": "الناقد", "task": "نص تحليلي", "topic": "القيادة تكليف لا تشريف"},
    "mubdi": {"name": "المبدع", "task": "حكاية", "topic": "الحكاية من الفكرة إلى النص"},
    "muwatin": {"name": "المواطن الواعي", "task": "مقالة اجتماعية", "topic": "الصديق عند الضيق"},
}


def _read(path):
    return (ROOT / path).read_text(encoding="utf-8").strip()


def story():
    return _read("content/story.md")


def passages():
    found = re.findall(r"^\[(\d+)\] (.+)$", story(), re.M)
    return [{"n": int(n), "text": text} for n, text in found]


def glossary():
    found = re.findall(r"^- ([^:]+): (.+)$", _read("content/glossary.md"), re.M)
    return [{"word": word, "meaning": meaning} for word, meaning in found]


def instructions(role):
    # Fixed parts first, so both companies can reuse them between messages.
    return "\n\n".join([
        _read("prompts/shared.md"),
        "# نص الحكاية\n" + story(),
        "# شروح الكلمات\n" + _read("content/glossary.md"),
        "# الخلفية\n" + _read("content/background.md"),
        _read(f"prompts/{role}.md"),
    ])
