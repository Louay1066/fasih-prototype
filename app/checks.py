"""Checks quotations and length."""
import re
import unicodedata

MARKS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")

# Titles the lesson uses. The model puts them between «», but they are not quotations.
TITLES = ("كليلة ودمنة", "الحمامة المطوقة", "مدخل إلى الأدب العربي",
          "القيادة تكليف لا تشريف", "الحكاية من الفكرة إلى النص", "الصديق عند الضيق")


def normalise(text):
    text = MARKS.sub("", unicodedata.normalize("NFKC", text))
    text = re.sub("[إأآٱ]", "ا", text).replace("ى", "ي").replace("ة", "ه")
    text = re.sub(r"\[\d+\]", " ", text)      # passage numbers
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())


TITLE_SET = {normalise(t) for t in TITLES}


def wrong_quotes(reply, story):
    clean = f" {normalise(story)} "
    wrong = []
    for quote in re.findall("«([^»]+)»", reply):
        if normalise(quote) in TITLE_SET:
            continue
        parts = [normalise(p) for p in re.split(r"\.{3}|…", quote)]
        parts = [p for p in parts if len(p.split()) > 1]
        if any(f" {p} " not in clean for p in parts):
            wrong.append(quote)
    return wrong


def writes_for_student(reply, limit=50):
    plain = re.sub("«[^»]*»", "", reply)
    return any(len(p.split()) > limit for p in plain.split("\n"))
