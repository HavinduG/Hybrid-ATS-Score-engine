"""Effect of reading errors on the category, results by group, time and memory (phase 9.1B).

``measure_achievements.py SPLIT [--save]``. No statement is printed. The statements are read again
with the unchanged reader; ``run_achievement_evaluation.py`` holds the first result on the test split.

Reference: the labels go through the same rules and arithmetic as the readings. What differs is then an
error of reading. Whether the arithmetic itself is right is checked against a formula written here.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import tracemalloc
from collections import defaultdict
from typing import Any

import run_achievement_evaluation as ev
from run_document_analysis import share

from ats_engine.achievements import read_statement
from ats_engine.achievements.assessor import _activity, _contribution, _outcome
from ats_engine.domain.evidence import TextSpan
from ats_engine.domain.resume_strength import (
    ActivityReading,
    ContributionReading,
    DescribedStatement,
    OutcomeReading,
    ResumeStrengthCategory,
    ResumeStrengthContext,
)
from ats_engine.scoring.resume_policy import load_resume_policy
from ats_engine.scoring.resume_strength import assess_category

POLICY = load_resume_policy(ev.ROOT / "config" / "resume_strength", "1.1.0")
A = {"c": "concrete", "v": "vague", "n": "none", "-": "unclear", "?": "unclear"}
C = {"y": "own", "u": "team", "n": "not_done", "-": "unclear", "?": "unclear"}
R = {"q": "qualitative", "m": "quantified", "n": "none", "-": "unclear", "?": "unclear"}
SIZE = 5  # statements per made-up CV, in two entries (3 and 2)


def statement(at: int, answer: tuple[str, str, str]) -> DescribedStatement:
    return DescribedStatement(
        span=TextSpan(start=10 * at, end=10 * at + 5),
        activity=ActivityReading(A[answer[0]]),
        contribution=ContributionReading(C[answer[1]]),
        outcome=OutcomeReading(R[answer[2]]),
    )


def bounds(answers: list[tuple[str, str, str]]) -> tuple[float, float]:
    items = [statement(i, a) for i, a in enumerate(answers)]
    decisions = [
        _activity([items[:3], items[3:]], False),
        _outcome(items, False),
        _contribution(items, False),
    ]
    context = ResumeStrengthContext(language="en", described_entries=2)
    found = assess_category(
        ResumeStrengthCategory.ACHIEVEMENTS_IMPACT, decisions, context, POLICY
    ).bounds
    assert found is not None
    return found.lower, found.upper


def by_hand(answers: list[tuple[str, str, str]]) -> tuple[float, float]:
    """The documented rules once more, without the code of the engine."""
    low = high = 0.0
    entries = [answers[:3], answers[3:]]
    good = sum(any(a == "c" for a, _, _ in e) for e in entries)
    bad = sum(all(a == "v" for a, _, _ in e) for e in entries)
    low, high = good / 2, (2 - bad) / 2
    high += 1  # the rule for results stays open
    owns = [o for _, o, _ in answers]
    if "y" in owns:
        low, high = low + 1, high + 1
    elif any(o != "n" for o in owns):
        high += 1
    return 100 * low / 3, 100 * high / 3


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["dev", "val", "test"])
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    out = ev.OUT / f"measures_{args.split}.json"
    if args.save and out.exists():
        sys.exit(f"{out} exists and is not replaced")
    rows = ev.statements(args.split)
    readers = {"A": ev.approach_a, "B": ev.approach_b, "C": ev.approach_c}
    answers = {k: {r["id"]: f(r["text"])[:3] for r in rows} for k, f in readers.items()}
    labels = {r["id"]: (r["activity"], r["own"], r["result"]) for r in rows}
    groups = [rows[i : i + SIZE] for i in range(0, len(rows) - SIZE + 1, SIZE)]
    truth = [bounds([labels[r["id"]] for r in g]) for g in groups]
    report: dict[str, Any] = {
        "split": args.split,
        "made_up_cvs": len(groups),
        "arithmetic_errors_with_reference_readings": sum(
            max(abs(x - y) for x, y in zip(t, by_hand([labels[r["id"]] for r in g]), strict=True))
            > 1e-9
            for t, g in zip(truth, groups, strict=True)
        ),
        "category_minimum_error_points": {},
        "groups": {},
    }
    for name in readers:
        got = [bounds([answers[name][r["id"]] for r in g]) for g in groups]
        errors = [g[0] - t[0] for g, t in zip(got, truth, strict=True)]
        report["category_minimum_error_points"][name] = {
            "mean_absolute": round(statistics.mean(map(abs, errors)), 2),
            "too_high": sum(e > 1e-9 for e in errors),
            "too_low": sum(e < -1e-9 for e in errors),
            "largest": round(max(map(abs, errors)), 1),
        }
    for field in ("career", "occupation"):
        found: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))
        for r in rows:
            for n, (rule, (key, yes)) in enumerate(ev.RULES.items()):
                if r[key] in yes:
                    cell = found[r[field]][rule]
                    cell[0] += answers["C"][r["id"]][n] in yes
                    cell[1] += 1
        report["groups"][field] = {
            g: {rule: share(*v) for rule, v in sorted(cells.items())}
            for g, cells in sorted(found.items())
        }
    report["performance"] = performance([r["text"] for r in rows])
    if args.save:
        out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    small = {k: v for k, v in report.items() if k != "groups"}
    print(json.dumps(small, indent=1))
    for field, cells in report["groups"].items():
        print(
            field,
            {g: {k: f"{v['hits']}/{v['of']}" for k, v in c.items()} for g, c in cells.items()},
        )


def performance(texts: list[str]) -> dict[str, Any]:
    each = []
    for _ in range(10):
        for t in texts:
            start = time.perf_counter()
            read_statement(t)
            each.append(1000 * (time.perf_counter() - start))
    out: dict[str, Any] = {"statement_ms": quantiles(each)}
    pipeline = ev.Pipeline()
    head: list[ev.Line] = [("Alex Example", 18, True, "normal"), ("Experience", 13, True, "normal")]
    for name, jobs, lines in (("normal_cv", 4, 5), ("long_cv", 25, 12)):
        cv = [*head]
        for j in range(jobs):
            cv += [(f"Clerk {j}, Northwind Ltd", 10, True, "normal"),
                   (f"Jan {1990 + j} - Dec {1990 + j}", 10, False, "normal")]  # fmt: skip
            cv += [(f"- Sorted the files of branch {j * lines + n} and labelled every box for it.",
                    10, False, "normal") for n in range(lines)]  # fmt: skip
        times = []
        for _ in range(9):
            pipeline.seconds = 0.0
            result, _ = pipeline.read(cv, "docx")
            times.append(1000 * pipeline.seconds)
        tracemalloc.start()
        pipeline.read(cv, "docx")
        whole = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        out[name] = {
            "statements": len(result.statements), "analysis_ms": quantiles(times),
            "peak_python_memory_mb_with_parsing": round(whole / 2**20, 1),
        }  # fmt: skip
    return out


def quantiles(values: list[float]) -> dict[str, float]:
    values = sorted(values)
    return {"median": round(statistics.median(values), 3),
            "p95": round(values[int(0.95 * (len(values) - 1))], 3), "max": round(values[-1], 3)}  # fmt: skip


if __name__ == "__main__":
    main()
