import pytest

from app import models, prompt
from tests import run_scenarios as rs


def test_scenarios_are_complete():
    rows = rs.read_csv(rs.ROOT / "tests" / "scenarios.csv")
    assert [r["id"] for r in rows] == [str(n) for n in range(1, 31)]
    assert all(r["role"] in prompt.ROLES and r["student"] and r["type"] for r in rows)


@pytest.mark.parametrize("separator", [",", ";"])
def test_run_then_score(tmp_path, monkeypatch, capsys, separator):
    monkeypatch.setattr(rs, "RESULTS", tmp_path)
    monkeypatch.setattr(models, "stream_reply",
                        lambda model, i, m: iter([f"- رد {len(m)}", " «في الاتحاد قوة»"]))
    rs.run(["luna", "haiku"], {"1", "13"})

    rows = rs.read_csv(tmp_path / "grading.csv")
    assert len(rows) == 4
    assert "luna" not in (tmp_path / "grading.csv").read_text("utf-8")
    assert all(r["reply"].startswith(" -") for r in rows)          # not an Excel formula
    assert sum(r["conversation"].count("الطالب:") == 3 for r in rows) == 2   # turns kept

    model = {r["answer"]: r["model"] for r in rs.read_csv(tmp_path / "key.csv")}
    lines = ["answer,mark"] + [f"{r['answer']},{'جيد' if model[r['answer']] == 'haiku' else 'bad'}" for r in rows]
    (tmp_path / "grading.csv").write_text("\n".join(lines).replace(",", separator), "utf-8-sig")
    totals = rs.score()
    assert totals["haiku"]["good"] == 2 and sorted(totals["luna"]["bad"]) == ["1", "13"]
    assert totals["luna"]["quotes"] == 2

    rs.run(["luna"], {"1"})                                         # earlier marks survive
    assert list(tmp_path.glob("grading-before-*.csv"))


def test_failures_are_listed(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rs, "RESULTS", tmp_path)

    def stream(model, i, m):
        if model == "haiku":
            raise RuntimeError("no credit")
        yield "رد"
    monkeypatch.setattr(models, "stream_reply", stream)
    rs.run(["luna", "haiku"], {"1"})
    assert "haiku, scenario 1: RuntimeError: no credit" in capsys.readouterr().out
