"""Step 8.7A: extraction and matching on reliability_v2, old versions against new ones.

    python -m evaluation.tools.run_reliability_v2 dev|val|test [--show] [--out LABEL]

Parts (datasets/reliability_v2/README.md): job descriptions and CVs with labels beneath their lines, one
statement of a CV against one requirement, and whole pairs with a reference score. The evidence and pair
parts run in four modes, so that a gain of extraction is not credited to matching:

    A  previous extraction, previous matching     C  new extraction, new matching
    B  new extraction, previous matching          D  reference requirements, new matching

Synthetic cases, labelled by the author of the rules; nobody else reviewed them. An existing result
file is never overwritten.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from evaluation.tools import run_extraction_v2 as v2

from ats_engine.core.config import Environment, ParserIsolation, Settings
from ats_engine.domain.job import JobDescriptionInput, JobExtractionResult
from ats_engine.domain.matching import MatchMethod, MatchStatus
from ats_engine.extraction.service import ExtractionService
from ats_engine.matching.service import MatchingService
from ats_engine.parsing.service import DocumentParsingService
from ats_engine.scoring.job_match import JobMatchScorer
from ats_engine.scoring.policy import load_scoring_policy

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "evaluation" / "datasets" / "reliability_v2"
OUT = ROOT / "evaluation" / "benchmarks" / "reliability_v2"
REF = v2.REF
OLD = {"extraction": "1.2.0", "matching": "1.4.0", "scoring": "2.6.0"}
NEW = {"extraction": "1.3.0", "matching": "1.5.0", "scoring": "2.7.0"}
MODES = {
    "A": OLD,
    "B": {**OLD, "extraction": NEW["extraction"]},
    "C": NEW,
    "D": NEW,  # with the reference requirements
}
PARTS = ("jobs", "cvs", "evidence", "pairs")


def prf(tp: int, fp: int, fn: int) -> dict[str, Any]:
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": v2.proportion(tp, tp + fp), "recall": v2.proportion(tp, tp + fn),
        "f1": round(2 * tp / (2 * tp + fp + fn), 4) if tp + fp + fn else None,
    }  # fmt: skip


# --------------------------------------------------------------------------------- documents
def load(split: str, what: str) -> list[v2.Case]:
    """The format of extraction_v2 with two more labels: =J a job, =K skills of a skills line."""
    cases: list[v2.Case] = []
    for raw in (DATA / f"{split}_{what}.txt").read_text(encoding="utf-8").splitlines():
        if raw.startswith("@@ "):
            cases.append(v2.Case(*(p.strip() for p in raw[3:].split("|"))))
        elif m := re.match(r"=([S>GLECJK]) (.*)", raw):
            parts = [p.strip() for p in m[2].split(" | ")]
            kv = dict(v2._KV.findall(parts.pop())) if m[1] == ">" and len(parts) > 3 else {}
            cases[-1].labels.append(v2.Label(m[1], parts, kv, len(cases[-1].lines) - 1))
        else:
            cases[-1].lines.append(raw)
    return cases


def _when(point: Any) -> str:
    return (
        "-" if point is None else f"{point.year}" + (f"-{point.month:02d}" if point.month else "")
    )


def records(case: v2.Case, profile: Any, n: Counter[str], say: Any) -> None:
    """Jobs (title, employer, start and end all right) and the skills of skill lines."""
    left = []
    for e in profile.employment:
        p = e.period
        end = "-" if p is None else "now" if p.is_current else _when(p.end)
        left.append((e.job_title or "-", e.employer or "-", _when(p.start) if p else "-", end))
    for label in case.of("J"):
        want = tuple(label.parts)
        if want in left:
            left.remove(want)
            n["job_tp"] += 1
        else:
            n["job_fn"] += 1
            say(f"{case.case_id} JOB missing {want}")
    n["job_fp"] += len(left)
    for got in left:
        say(f"{case.case_id} JOB extra {got}")
    skills = {s.canonical_name: s.evidence_status.value for s in profile.skills}
    for label in case.of("K"):
        for name in label.parts[0].split("; "):
            ok = skills.get(name) in {"listed", "demonstrated", "certified"}
            n["listed_n"] += 1
            n["listed_ok"] += ok
            if not ok:
                say(f"{case.case_id} SKILL {name}: {skills.get(name)}")


def extraction(version: str, jobs: list[v2.Case], cvs: list[v2.Case]) -> tuple[dict[str, Any], list[str]]:  # fmt: skip
    for case in cvs:  # sections of a CV are not scored by this tool
        case.labels = [x for x in case.labels if x.kind != "S"]
    out, errors = v2.run(version, jobs, cvs)
    service = service_of({**OLD, "extraction": version})
    n: Counter[str] = Counter()
    for case in cvs:
        found = (
            service.extract_cv(case.document, REF)
            if case.document
            else service.extract_cv_text(case.text, REF)
        )
        records(case, found.profile, n, errors.append)
    out["cvs"]["employment_records"] = prf(n["job_tp"], n["job_fp"], n["job_fn"])
    out["cvs"]["skills_of_skill_lines"] = v2.proportion(n["listed_ok"], n["listed_n"])
    # Lists: a labelled group must be found with all members and the right logic.
    lists = out["job_descriptions"]["groups"]
    out["job_descriptions"]["compound_lists_complete"] = lists["recall"]
    return out, errors


def settings(versions: dict[str, str]) -> Settings:
    return Settings(
        _env_file=None,  # type: ignore[call-arg]
        environment=Environment.TEST,
        parser_isolation=ParserIsolation.IN_PROCESS,
        **{f"{k}_config_version": v for k, v in versions.items()},
    )


def service_of(versions: dict[str, str]) -> ExtractionService:
    return ExtractionService(settings(versions))


# ---------------------------------------------------------------------------------- evidence
CV = """Alex Example

Summary
{summary}

Experience
{title}, Oak Trading Ltd, January 2019 - Present
- Kept the shared files of the office in order
{bullet}

Skills
{skills}

Education
{education}

Certifications
{certifications}
"""
EMPTY = {
    "summary": "Reliable colleague.", "bullet": "", "skills": "Typing", "title": "Office Clerk",
    "education": "GCE Advanced Level, Hillside School, 2008", "certifications": "First Aid at Work, 2025",
}  # fmt: skip


def evidence_cases(split: str) -> list[dict[str, str]]:
    """``family | place | requirement | expected status | statement``"""
    out = []
    for raw in (DATA / f"{split}_evidence.txt").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.startswith("#"):
            family, place, need, gold, text = (p.strip() for p in raw.split(" | ", 4))
            out.append({"family": family, "place": place, "need": need, "gold": gold, "text": text})
    return out


def document(case: dict[str, str]) -> str:
    text = f"- {case['text']}" if case["place"] == "bullet" else case["text"]
    return CV.format(**{**EMPTY, case["place"]: text}).replace("\n\n\n", "\n\n")


class Engine:
    def __init__(self, mode: str) -> None:
        self.versions = MODES[mode]
        self.reference = mode == "D"
        base = settings(self.versions)
        self.extraction = ExtractionService(base)
        self.matching = MatchingService(base, self.extraction).engine
        self.policy = load_scoring_policy(ROOT / "config" / "scoring", self.versions["scoring"])

    def match(self, cv: str, job: str) -> tuple[JobExtractionResult, Any]:
        found = self.extraction.extract_job(JobDescriptionInput(text=job), REF)
        report = self.matching.match(
            self.extraction.extract_cv_text(cv, REF), found, REF, cv_text=cv, job_text=job
        )
        return found, report


def evidence(engine: Engine, cases: list[dict[str, str]], errors: list[str]) -> dict[str, Any]:
    pairs, integrity, spans, same = [], 0, 0, 0
    families: dict[str, list[bool]] = {}
    for case in cases:
        cv, job = document(case), f"Clerk\n\nRequirements\n- {case['need']}\n"
        _, report = engine.match(cv, job)
        same += report.requirement_matches == engine.match(cv, job)[1].requirement_matches
        m = report.requirement_matches[0]
        for e in (*m.cv_evidence, *m.observations):
            if e.span is not None:
                spans += 1
                integrity += cv[e.span.start : e.span.end] == e.snippet
        got = m.status.value
        pairs.append((case["gold"], got, case["family"]))
        families.setdefault(case["family"], []).append(got == case["gold"])
        if got != case["gold"]:
            reads = [e.reading.value for e in (*m.cv_evidence, *m.observations) if e.reading]
            errors.append(f"{case['family']}: wanted {case['gold']}, got {got} {m.rule_ids[-1]} {reads} <{case['need']}> {case['text']}")  # fmt: skip
    return {**decisions(pairs), "by_family": {k: v2.proportion(sum(v), len(v)) for k, v in families.items()},
            "evidence_spans_valid": v2.proportion(integrity, spans),
            "repeatability": v2.proportion(same, len(cases))}  # fmt: skip


def decisions(pairs: list[tuple[str, str, str]]) -> dict[str, Any]:
    def one(label: str, rows: list[tuple[str, str, str]]) -> dict[str, Any]:
        return prf(
            sum(g == p == label for g, p, _ in rows),
            sum(g != label and p == label for g, p, _ in rows),
            sum(g == label and p != label for g, p, _ in rows),
        )

    # A plan is "not evidenced" as well, but it is no denial.
    said = [r for r in pairs if r[2] != "plan"]
    undecided = {"insufficient_information", "ambiguous"}
    return {
        "n": len(pairs),
        "accuracy": v2.proportion(sum(g == p for g, p, _ in pairs), len(pairs)),
        "confirmed": one("confirmed", pairs),
        "denial": one("not_evidenced", said),
        "false_confirmations": sum(p == "confirmed" != g for g, p, _ in pairs),
        "false_downgrades": sum(g == "confirmed" != p for g, p, _ in pairs),
        "left_open": v2.proportion(sum(p in undecided for _, p, _ in pairs), len(pairs)),
        "expected_open": sum(g in undecided for g, _, _ in pairs),
        "confusion": dict(Counter(f"{g} -> {p}" for g, p, _ in pairs if g != p)),
    }


# ------------------------------------------------------------------------------------- pairs
def pair_cases(split: str) -> list[dict[str, Any]]:
    """``## id``, then the parts ``[job]``, ``[reference]`` (one requirement a line in the plain
    form that both versions read without error, with its expected status) and ``[cv]``."""
    out: list[dict[str, Any]] = []
    for raw in (DATA / f"{split}_pairs.txt").read_text(encoding="utf-8").splitlines():
        if raw.startswith("## "):
            out.append({"id": raw[3:].strip(), "job": [], "reference": [], "cv": []})
        elif raw in {"[job]", "[reference]", "[cv]"}:
            part = raw.strip("[]")
        elif out:
            out[-1][part].append(raw)
    for case in out:
        rows = [r.split(" => ") for r in case["reference"] if r.strip()]
        # A line with alternatives gives one requirement, and one status, for each of them.
        case["gold"] = [(r[0].strip(), g.strip()) for r in rows for g in r[1].split(",")]
        case["reference"] = "\n".join(r[0] for r in rows)
        case["job"], case["cv"] = "\n".join(case["job"]).strip(), "\n".join(case["cv"]).strip()
    return out


def counts(summary: Any) -> dict[str, int] | None:
    """How many mandatory requirements are in each state, without ids and texts."""
    return None if summary is None else dict(Counter(r.state.value for r in summary.requirements))


def pairs(engine: Engine, cases: list[dict[str, Any]], errors: list[str]) -> dict[str, Any]:
    rows, decided = [], []
    for case in cases:
        reference, truth = engine.match(case["cv"], case["reference"])
        if len(truth.requirement_matches) != len(case["gold"]):
            raise SystemExit(f"{case['id']}: the reference form is not read as labelled")
        spare = next(m.cv_evidence for m in truth.requirement_matches if m.cv_evidence)
        fixed = [
            m if m.status.value == g else m.model_copy(update={
                "status": MatchStatus(g), "method": m.method or MatchMethod.RULE,
                # The formula needs the status; the model also wants some evidence beside it.
                "cv_evidence": [] if g == "not_evidenced" else m.cv_evidence or m.observations or spare})
            for m, (_, g) in zip(truth.requirement_matches, case["gold"], strict=True)
        ]  # fmt: skip
        want = JobMatchScorer().score(reference, truth.model_copy(update={"requirement_matches": fixed}), engine.policy)  # fmt: skip
        found, report = (
            (reference, truth) if engine.reference else engine.match(case["cv"], case["job"])
        )
        got = JobMatchScorer().score(found, report, engine.policy)
        if engine.reference:
            for m, (line, g) in zip(truth.requirement_matches, case["gold"], strict=True):
                decided.append((g, m.status.value, ""))
                if m.status.value != g:
                    errors.append(f"{case['id']} {line}: wanted {g}, got {m.status.value} {m.rule_ids}")  # fmt: skip
        rows.append({
            "id": case["id"], "value": got.value, "reference": want.value,
            "requirements": len(found.profile.requirements), "expected_requirements": len(case["gold"]),
            "coverage": got.coverage.ratio if got.coverage else None,
            "bounds": [got.bounds.lower, got.bounds.upper] if got.bounds else None,
            "mandatory": counts(got.mandatory),
            "reference_mandatory": counts(want.mandatory),
        })  # fmt: skip
    diffs = [r["value"] - r["reference"] for r in rows if None not in (r["value"], r["reference"])]
    same = [r for r in rows if r["mandatory"] and r["reference_mandatory"]]
    return {
        "n": len(rows),
        "scores_available": sum(r["value"] is not None for r in rows),
        "reference_scores_available": sum(r["reference"] is not None for r in rows),
        "compared": len(diffs),
        "mean_absolute_error": round(statistics.fmean(map(abs, diffs)), 3) if diffs else None,
        "maximum_error": round(max(map(abs, diffs)), 3) if diffs else None,
        "mean_error": round(statistics.fmean(diffs), 3) if diffs else None,
        "mean_coverage": round(statistics.fmean(r["coverage"] or 0.0 for r in rows), 3),
        "mean_bounds_width": round(statistics.fmean([b[1] - b[0] for r in rows if (b := r["bounds"])] or [0.0]), 3),
        "missing_or_extra_requirements": sum(abs(r["requirements"] - r["expected_requirements"]) for r in rows),
        "wrong_mandatory_summary": sum(r["mandatory"] != r["reference_mandatory"] for r in same),
        "decisions": decisions(decided) if decided else None,
        "rows": rows,
    }  # fmt: skip


# -------------------------------------------------------------------------------------- main
def brief(name: str, m: Any) -> str | None:
    if not isinstance(m, dict):
        return f"  {name:42} {m}"
    if "f1" in m and isinstance(m.get("precision"), dict):
        tp, fp, fn = (m.get(a, m.get(b)) for a, b in (("tp", "true_positives"), ("fp", "false_positives"), ("fn", "false_negatives")))  # fmt: skip
        return f"  {name:42} P {m['precision']['rate']} R {m['recall']['rate']} F1 {m['f1']} ({tp}/{fp}/{fn})"
    if "rate" in m:
        return f"  {name:42} {m['correct']}/{m['n']} {m['rate']}" + (f" macro-F1 {m['macro_f1']}" if "macro_f1" in m else "")  # fmt: skip
    return None


def main() -> int:
    p = argparse.ArgumentParser(description=(__doc__ or "").split("\n", maxsplit=1)[0])
    p.add_argument("split", choices=["dev", "dev2", "val", "test"])
    p.add_argument("--parts", nargs="+", default=list(PARTS), choices=PARTS)
    p.add_argument("--modes", nargs="+", default=list(MODES), choices=list(MODES))
    p.add_argument("--show", action="store_true", help="print the errors of the last system")
    p.add_argument("--out", help="write benchmarks/reliability_v2/OUT/SPLIT/results.json")
    args = p.parse_args()
    report: dict[str, Any] = {
        "split": args.split,
        "labels": "synthetic, written by the author of the rules, not independently reviewed",
        "modes": MODES,
        "data_sha256": {
            f.name: hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted(DATA.glob(f"{args.split}_*.txt"))
        },
        "extraction": {}, "evidence": {}, "pairs": {}, "errors": {},
    }  # fmt: skip
    if {"jobs", "cvs"} & set(args.parts):
        parser = DocumentParsingService(settings(OLD))
        for version in dict.fromkeys((OLD["extraction"], NEW["extraction"])):
            jobs = load(args.split, "jobs") if "jobs" in args.parts else []
            cvs = load(args.split, "cvs") if "cvs" in args.parts else []
            for case in jobs + cvs:
                v2.render(case, parser)
            out, errors = extraction(version, jobs, cvs)
            report["extraction"][version], report["errors"][f"extraction {version}"] = out, errors
            print(f"== extraction {version}")
            for part in ("job_descriptions", "cvs"):
                for name, m in out[part].items():
                    if line := brief(name, m):
                        print(line)
            print(brief("repeatability", out["repeatability"]))
    engines = {m: Engine(m) for m in args.modes} if {"evidence", "pairs"} & set(args.parts) else {}
    for part, run, read in (("evidence", evidence, evidence_cases), ("pairs", pairs, pair_cases)):
        if part not in args.parts:
            continue
        cases = read(args.split)  # type: ignore[operator]
        for mode, engine in engines.items():
            errors = []
            out = run(engine, cases, errors)  # type: ignore[operator]
            report[part][mode], report["errors"][f"{part} {mode}"] = out, errors
            print(f"== {part} {mode} {MODES[mode]}")
            for name, m in out.items():
                if name not in {"rows", "by_family", "confusion", "decisions"} and (line := brief(name, m)):  # fmt: skip
                    print(line)
    if args.show:
        for name, errors in report["errors"].items():
            if name.endswith((NEW["extraction"], " C", " D")):
                print(f"-- {name}", *errors, sep="\n")
    if args.out:
        path = OUT / args.out / args.split / "results.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"written: {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
