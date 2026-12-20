"""Asks every scenario to each model, then scores the professor's marks.

python -m tests.run_scenarios luna haiku             ask both models everything
python -m tests.run_scenarios luna haiku --only 3,8  ask again only scenarios 3 and 8
python -m tests.run_scenarios score                  result for each model

Writes results/grading.csv (for the professor, no model names) and
results/key.csv (for the developers only).
"""
import argparse
import csv
import io
import random
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from app import checks, models, prompt
from config import MODELS, ROOT

RESULTS = ROOT / "results"
GOOD = {"good", "g", "1", "yes", "جيد", "نعم"}
BAD = {"bad", "b", "0", "no", "سيئ", "سيء", "لا"}


def read_csv(path):
    # Excel may save with semicolons, or in the Windows Arabic encoding.
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1256", errors="replace")
    header = text.split("\n", 1)[0]
    return list(csv.DictReader(io.StringIO(text), delimiter=";" if ";" in header else ","))


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            # A cell starting with - or = would be read as a formula by Excel.
            writer.writerow({k: " " + v if isinstance(v, str) and v[:1] in "-=+@" and v else v
                             for k, v in row.items()})


def ask(model, scenario):
    """Plays the student's turns in order. The last answer is the one graded."""
    instructions, messages, waits, replies = prompt.instructions(scenario["role"]), [], [], []
    for turn in scenario["student"].split("||"):
        messages.append({"role": "user", "content": turn.strip()})
        started, first, pieces = time.perf_counter(), None, []
        for piece in models.stream_reply(model, instructions, messages):
            first = first or time.perf_counter() - started
            pieces.append(piece)
        reply = "".join(pieces)
        if not reply.strip():
            raise RuntimeError("the model sent no text")
        messages.append({"role": "assistant", "content": reply})
        waits.append(first)
        replies.append(reply)
    story = prompt.story()
    return {
        "model": model, "scenario": scenario, "messages": messages,
        "wrong_quotes": " | ".join(q for r in replies for q in checks.wrong_quotes(r, story)),
        "long_text": int(any(checks.writes_for_student(r) for r in replies)),
        "first_seconds": round(max(waits), 2),
    }


def run(names, only):
    scenarios = read_csv(ROOT / "tests" / "scenarios.csv")
    if only:
        scenarios = [s for s in scenarios if s["id"] in only]
    if not scenarios:
        sys.exit("No scenario has these ids.")
    jobs = [(name, s) for s in scenarios for name in names]
    answers, failed = [], []

    def one(job):
        try:
            return ask(*job)
        except Exception as error:
            return job, error

    with ThreadPoolExecutor(4) as pool:
        for result in pool.map(one, jobs):
            if isinstance(result, dict):
                answers.append(result)
            else:
                (name, s), error = result
                failed.append(f"  {name}, scenario {s['id']}: {type(error).__name__}: {error}")
            print(f"\r{len(answers) + len(failed)} of {len(jobs)}", end="", flush=True)
    print()
    if failed:
        print("These questions got no answer and are not in the files:", *failed, sep="\n")
    if not answers:
        sys.exit(1)

    random.shuffle(answers)
    grading, key = [], []
    for n, a in enumerate(answers, 1):
        s, messages = a["scenario"], a["messages"]
        before = "\n".join(("الطالب: " if m["role"] == "user" else "المساعد: ") + m["content"]
                           for m in messages[:-1])
        grading.append({"answer": n, "role": prompt.ROLES[s["role"]]["name"], "conversation": before,
                        "reply": messages[-1]["content"], "mark": "", "comment": ""})
        key.append({"answer": n, "scenario": s["id"], "type": s["type"], "model": a["model"],
                    "wrong_quotes": a["wrong_quotes"], "long_text": a["long_text"],
                    "first_seconds": a["first_seconds"]})

    RESULTS.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for name in ("grading", "key"):           # keep earlier marks
        old = RESULTS / f"{name}.csv"
        if old.exists():
            old.rename(RESULTS / f"{name}-before-{stamp}.csv")
    write_csv(RESULTS / "grading.csv", grading)
    write_csv(RESULTS / "key.csv", key)
    print(f"{len(answers)} answers saved. Send results/grading.csv to the professor. Keep key.csv.")


def score():
    if not (RESULTS / "grading.csv").exists():
        sys.exit("There is nothing to score yet. Run the scenarios first.")
    key = {row["answer"]: row for row in read_csv(RESULTS / "key.csv")}
    totals = defaultdict(lambda: {"good": 0, "bad": [], "blank": 0, "quotes": 0, "long": 0, "wait": 0.0})
    for row in read_csv(RESULTS / "grading.csv"):
        k = key[row["answer"].strip()]
        t, mark = totals[k["model"]], (row["mark"] or "").strip().lower()
        if mark in GOOD:
            t["good"] += 1
        elif mark in BAD:
            t["bad"].append(k["scenario"])
        else:
            t["blank"] += 1
        t["quotes"] += bool(k["wrong_quotes"])
        t["long"] += k["long_text"] == "1"
        t["wait"] = max(t["wait"], float(k["first_seconds"]))
    for model, t in sorted(totals.items(), key=lambda item: -item[1]["good"]):
        graded = t["good"] + len(t["bad"])
        print(f"{model}: {t['good']} good of {graded} graded, {t['blank']} without a mark")
        print(f"  bad scenarios: {','.join(sorted(t['bad'], key=int)) or 'none'}")
        print(f"  answers with a quotation not in the story: {t['quotes']}")
        print(f"  answers with a paragraph over 50 words: {t['long']}")
        print(f"  longest wait before an answer started: {t['wait']:.1f} s (target 5)")
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("what", nargs="+", choices=[*MODELS, "score"], metavar="model|score")
    parser.add_argument("--only", default="", help="scenario ids, such as 3,8")
    args = parser.parse_args()
    if args.what == ["score"]:
        score()
    elif "score" in args.what:
        parser.error("use score on its own")
    else:
        run(list(dict.fromkeys(args.what)), {i.strip() for i in args.only.split(",") if i.strip()})


if __name__ == "__main__":
    main()
