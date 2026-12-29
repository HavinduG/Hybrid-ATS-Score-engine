"""Achievements rules of Resume Strength on synthetic statements and CVs (phase 9.1B).

``run_achievement_evaluation.py SPLIT [--save]`` with SPLIT dev, val or test. ``--save`` writes
``evaluation/benchmarks/achievements_v1/<split>.json`` and never replaces an existing file, so the
first result on the frozen test split stays as it was.

A  verbs and number patterns of the extraction (what existed before)
B  the clause reading of step 8.7A alone, asked about the longest word of the statement
C  the statement reader of phase 9.1B
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "evaluation" / "tools")]

from run_document_analysis import share  # noqa: E402
from tests.eligibility.documents import Line, docx, pdf  # noqa: E402

from ats_engine.achievements import AchievementAnalysis, AchievementAssessor, read_statement  # noqa: E402
from ats_engine.achievements.assessor import ACTIVITY, CONTRIBUTION, OUTCOME  # noqa: E402
from ats_engine.compatibility.probe import probe  # noqa: E402
from ats_engine.core.config import ParserIsolation, Settings  # noqa: E402
from ats_engine.domain.resume_strength import RuleState  # noqa: E402
from ats_engine.eligibility import EvidenceEligibilityAssessor  # noqa: E402
from ats_engine.extraction.achievements import _ACTION_VERBS, AchievementExtractor  # noqa: E402
from ats_engine.extraction.service import ExtractionService  # noqa: E402
from ats_engine.matching.clauses import read_clauses  # noqa: E402
from ats_engine.matching.config import load_matching_config  # noqa: E402
from ats_engine.parsing.service import DocumentParsingService  # noqa: E402

DATA = ROOT / "evaluation" / "datasets" / "achievements_v1"
OUT = ROOT / "evaluation" / "benchmarks" / "achievements_v1"
Answer = tuple[str, str, str, list[float]]  # activity, own, result, numbers; "-" = no answer
RULES = {"concrete_activity": ("activity", {"c"}), "own_contribution": ("own", {"y"}),
         "outcome": ("result", {"q", "m"})}  # fmt: skip


def statements(split: str) -> list[dict[str, str]]:
    names = ("id", "occupation", "career", "activity", "own", "result", "numbers", "flags", "text")
    lines = (DATA / f"{split}.txt").read_text(encoding="utf-8").splitlines()
    return [dict(zip(names, ln.split("|"), strict=True)) for ln in lines if ln.strip()]


# --------------------------------------------------------------------------------- approaches
def approach_a(text: str) -> Answer:
    verb = re.search(rf"\b(?:{_ACTION_VERBS})\b", text, re.I) is not None
    hits = AchievementExtractor()._hits(text, 0)
    yes = "c" if verb or hits else "n"
    return yes, "y" if yes == "c" else "n", "m" if hits else "n", [h.value for h in hits]


def approach_b(text: str) -> Answer:
    words = [m for m in re.finditer(r"[A-Za-z][\w'-]+", text)][1:]
    if not words:
        return "-", "-", "-", []
    about = max(words, key=lambda m: len(m.group()))
    found = read_clauses(text, *about.span())
    if found is None:
        return "-", "-", "-", []
    own = found[0].value in {"own_practice", "assisted"}
    return "c" if own else "n", "y" if own else "n", "-", []


def approach_c(text: str) -> Answer:
    r = read_statement(text)
    return (
        {"concrete": "c", "vague": "v", "none": "n", "unclear": "-"}[r.activity],
        {"own": "y", "assisted": "y", "team": "u", "unclear": "-"}.get(r.contribution, "n"),
        {"qualitative": "q", "quantified": "m", "unclear": "-"}.get(r.outcome, "n"),
        [v for q in r.quantities for v in q.values],
    )


# ------------------------------------------------------------------------------------ measures
def rates(pairs: list[tuple[bool, str]], yes: set[str]) -> dict[str, Any]:
    """(wanted, answer) of each statement."""
    tp = sum(w and g in yes for w, g in pairs)
    fp = sum(not w and g in yes for w, g in pairs)
    positives = sum(w for w, _ in pairs)
    silent = sum(g == "-" for _, g in pairs)
    p, r = tp / (tp + fp) if tp + fp else 0.0, tp / positives if positives else 0.0
    return {
        "precision": share(tp, tp + fp), "recall": share(tp, positives),
        "f1": round(200 * p * r / (p + r), 1) if p + r else 0.0,
        "false_confirmations": fp, "false_downgrades": positives - tp,
        "abstentions": silent, "coverage": share(len(pairs) - silent, len(pairs)),
    }  # fmt: skip


def measure(rows: list[dict[str, str]], read: Callable[[str], Answer]) -> dict[str, Any]:
    start = time.perf_counter()
    answers = {r["id"]: read(r["text"]) for r in rows}
    took = time.perf_counter() - start
    out: dict[str, Any] = {}
    errors: list[dict[str, str]] = []
    for n, (name, (field, yes)) in enumerate(RULES.items()):
        asked = [r for r in rows if r[field] != "?"]
        out[name] = rates([(r[field] in yes, answers[r["id"]][n]) for r in asked], yes)
        errors += [
            {"id": r["id"], "rule": name, "label": r[field], "answer": answers[r["id"]][n]}
            for r in asked
            if (r[field] in yes) != (answers[r["id"]][n] in yes)
        ]
    out["outcome_kind"] = {
        kind: {
            "found_as_a_result": share(
                sum(answers[r["id"]][2] in {"q", "m"} for r in rows if r["result"] == code),
                sum(r["result"] == code for r in rows),
            ),
            "found_as_this_kind": share(
                sum(answers[r["id"]][2] == code for r in rows if r["result"] == code),
                sum(r["result"] == code for r in rows),
            ),
        }
        for kind, code in (("qualitative", "q"), ("quantified", "m"))
    }
    right = found = wanted = 0
    for r in rows:
        if r["numbers"] == "?":
            continue
        want = Counter(float(v) for v in r["numbers"].split(",") if v != "-")
        got = Counter(answers[r["id"]][3])
        right, found, wanted = (
            right + (want & got).total(),
            found + got.total(),
            wanted + want.total(),
        )
        if want != got:
            errors.append({"id": r["id"], "rule": "numbers", "label": str(sorted(want.elements())),
                           "answer": str(sorted(got.elements()))})  # fmt: skip
    p, q = right / found if found else 0.0, right / wanted if wanted else 0.0
    out["numbers"] = {"precision": share(right, found), "recall": share(right, wanted),
                      "f1": round(200 * p * q / (p + q), 1) if p + q else 0.0}  # fmt: skip
    noise = [r for r in rows if "noise" in r["flags"]]
    third = [r for r in rows if "third" in r["flags"]]
    out["zero_criteria"] = {
        "credit_from_unrelated_numbers": sum(
            answers[r["id"]][2] == "m" for r in noise if r["result"] == "n"
        ),
        "third_party_credit": sum(
            answers[r["id"]][1] == "y" and answers[r["id"]][2] in {"q", "m"}
            for r in third if r["own"] != "y"
        ),
        "invented_numbers": sum(
            not _written(v, r["text"]) for r in rows for v in answers[r["id"]][3]
        ),
        "checked": {"noise": len(noise), "third": len(third)},
    }  # fmt: skip
    out["errors"] = errors
    out["microseconds_per_statement"] = round(1e6 * took / len(rows), 1)
    return out


def _written(value: float, text: str) -> bool:
    from ats_engine.extraction.achievements import _WORD_VALUES

    figures = [float(t.replace(",", "")) for t in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]
    words = [_WORD_VALUES[w] for w in re.findall(r"[a-z]+", text.lower()) if w in _WORD_VALUES]
    return value in figures or value in words


# ----------------------------------------------------------------------------------------- CVs
class Pipeline:
    def __init__(self) -> None:
        settings = Settings(
            _env_file=None, parsing_config_version="1.2.0", extraction_config_version="1.3.0",
            parser_isolation=ParserIsolation.IN_PROCESS,
        )  # type: ignore[call-arg]  # fmt: skip
        config = load_matching_config(settings.matching_config_dir, "1.5.0")
        assert config.eligibility is not None
        self.parser = DocumentParsingService(settings)
        self.extraction = ExtractionService(settings)
        self.assessor = AchievementAssessor(
            EvidenceEligibilityAssessor(config.eligibility, config.config_version)
        )
        self.seconds = 0.0

    def read(self, lines: list[Line], kind: str) -> tuple[AchievementAnalysis, str]:
        content = pdf(lines) if kind == "pdf" else docx(lines)
        document = self.parser.parse_upload(f"cv.{kind}", content)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / f"cv.{kind}"
            path.write_bytes(content)
            found = probe(path, document.source.media_type, 2.0, 4.0)
        cv = self.extraction.extract_cv(document)
        start = time.perf_counter()
        result = self.assessor.analyse(cv, document.normalized_text, document, found)
        self.seconds += time.perf_counter() - start
        return result, document.normalized_text


def cvs(split: str) -> list[tuple[str, str, dict[str, str], list[Line]]]:
    out: list[tuple[str, str, dict[str, str], list[Line]]] = []
    for ln in (DATA / f"{split}_cvs.txt").read_text(encoding="utf-8").splitlines():
        if ln.startswith("#") and not ln.startswith("##"):
            name, _, _, kind = (p.strip() for p in ln[1:].split("|"))
            out.append((name, kind, {}, []))
        elif ln.startswith("!"):
            out[-1][2].update(p.split("=") for p in ln[1:].split())
        elif ln.strip():
            lines = out[-1][3]
            style = "normal"
            if m := re.match(r"\{(\w+)\}", ln):
                style = m.group(1)
            ln = re.sub(r"^\{\w+\}", "", ln)  # noqa: PLW2901
            if ln.startswith("##"):
                lines.append((ln[2:], 13, True, style))
            elif ln.startswith("**"):
                lines.append((ln[2:], 18 if not lines else 10, True, style))
            else:
                lines.append((ln, 10, False, style))
    return out


def ranges(decision: Any) -> tuple[float, float]:
    if decision.state is RuleState.UNKNOWN:
        return decision.least, decision.most
    credit = (
        decision.share if decision.share is not None else float(decision.state is RuleState.MET)
    )
    return credit, credit


def wanted(rule: str, label: str) -> tuple[float, float]:
    if "/" in label:
        met, waiting, n = map(int, label.split("/"))
        return (met / n, (met + waiting) / n) if n else (0.0, 1.0)
    return {"met": (1.0, 1.0), "open": (0.0, 1.0), "unmet": (0.0, 0.0)}[label]


def measure_cvs(split: str, pipeline: Pipeline) -> dict[str, Any]:
    rows, integrity, places, hidden, repeat = [], 0, 0, 0, 0
    pipeline.seconds = 0.0
    for name, kind, label, lines in cvs(split):
        result, text = pipeline.read(lines, kind)
        again, _ = pipeline.read(lines, kind)
        repeat += [d.model_dump() for d in result.decisions] == [
            d.model_dump() for d in again.decisions
        ]
        by = {d.rule_id: d for d in result.decisions}
        got = {
            "001": ranges(by[ACTIVITY]),
            "002": ranges(by[OUTCOME]),
            "003": ranges(by[CONTRIBUTION]),
        }
        want = {k: wanted(k, v) for k, v in label.items()}
        secret = [t for t, _, _, style in lines if style != "normal"]
        for d in result.decisions:
            for e in d.evidence:
                assert e.span is not None
                places += 1
                words = text[e.span.start : e.span.end]
                integrity += 0 <= e.span.start < e.span.end <= len(text) and bool(words.strip())
                hidden += any(words in s for s in secret) and not any(
                    words in t for t, _, _, style in lines if style == "normal"
                )
        rows.append({
            "id": name, "format": kind, "entries": result.described_entries, "label": label,
            "answer": {k: [round(v, 3) for v in r] for k, r in got.items()},
            "right": {k: all(abs(a - b) < 1e-9 for a, b in zip(got[k], want[k], strict=True)) for k in want},
            # Difference of the certain credit (minimum), so an open answer is never called right.
            "category_minimum_error": round(sum(got[k][0] - want[k][0] for k in want) / 3, 3),
        })  # fmt: skip
    checks = [ok for r in rows for ok in r["right"].values()]
    return {
        "cvs": rows, "decisions_right": share(sum(checks), len(checks)),
        "evidence_integrity": share(integrity, places), "hidden_text_credit": hidden,
        "repeatable": share(repeat, len(rows)),
        "analysis_ms_per_cv": round(1000 * pipeline.seconds / (2 * len(rows)), 2),
    }  # fmt: skip


def measure_pairs(pipeline: Pipeline) -> dict[str, Any]:
    """The same small CV with the statement before and after a change."""
    rows = []
    head: list[Line] = [
        ("Alex Example", 18, True, "normal"), ("alex@example.com", 10, False, "normal"),
        ("Experience", 13, True, "normal"), ("Assistant, Northwind Ltd", 10, True, "normal"),
        ("Jan 2020 - Present", 10, False, "normal"),
    ]  # fmt: skip

    def credit(text: str) -> list[tuple[float, float]]:
        bullets: list[Line] = [
            (f"- {s}", 10, False, "normal") for s in re.split(r"(?<=\.) (?=[A-Z])", text)
        ]
        result, _ = pipeline.read([*head, *bullets], "docx")
        return [ranges(d) for d in result.decisions[:3]]

    for line in (DATA / "pairs.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        expected, before, after = line.split("|")
        a, b = credit(before), credit(after)
        low, high = sum(x[0] for x in a), sum(x[0] for x in b)
        ok = {"up": high > low, "same": a == b, "down": high < low}[expected]
        rows.append({"expected": expected, "before": before, "after": after, "ok": ok,
                     "minimum": [round(low / 3, 3), round(high / 3, 3)]})  # fmt: skip
    return {"passed": share(sum(r["ok"] for r in rows), len(rows)), "pairs": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["dev", "val", "dev2", "dev3", "test"])
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    out = OUT / f"{args.split}.json"
    if args.save and out.exists():
        sys.exit(f"{out} exists and is not replaced")
    rows = statements(args.split)
    report: dict[str, Any] = {
        "split": args.split,
        "statements": len(rows),
        "sha256": hashlib.sha256((DATA / f"{args.split}.txt").read_bytes()).hexdigest(),
        "approaches": {
            name: measure(rows, read)
            for name, read in (("A", approach_a), ("B", approach_b), ("C", approach_c))
        },
    }
    if (DATA / f"{args.split}_cvs.txt").exists():
        pipeline = Pipeline()
        report["cvs"] = measure_cvs(args.split, pipeline)
        report["pairs"] = measure_pairs(pipeline)
    if args.save:
        OUT.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, r in report["approaches"].items():
        print(name, *(f"{k}: P {r[k]['precision']['percent']} R {r[k]['recall']['percent']};" for k in RULES),
              "numbers F1", r["numbers"]["f1"], r["zero_criteria"], r["microseconds_per_statement"], "us")  # fmt: skip
    for e in report["approaches"]["C"]["errors"]:
        print("  C", e)
    if "cvs" in report:
        c = report["cvs"]
        print({k: v for k, v in c.items() if k != "cvs"})
        print(*(r for r in c["cvs"] if not all(r["right"].values())), sep="\n")
        print(
            report["pairs"]["passed"],
            *(r for r in report["pairs"]["pairs"] if not r["ok"]),
            sep="\n",
        )


if __name__ == "__main__":
    main()
