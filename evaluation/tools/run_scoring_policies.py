"""Step 8.8A: scoring policy 2.7.0 against 3.0.0 on identical inputs.

    .\\.venv\\Scripts\\python.exe -m evaluation.tools.run_scoring_policies [--save LABEL]

Same criteria, same decisions, two formulas, so every difference is arithmetic or availability. Sets:

    reference   criteria of scoring_math_v1, decided by hand
    labelled    matching_v1 with the labelled requirements and decisions, nothing extracted
    matched     matching_v1 from text, read by the active extraction and matching
    adverts     adverts of extraction_v2 and reliability_v2, each with a CV of the same set
    documents   compatibility_v1 to v3, read by the active document analysis

Then one decided criterion at a time becomes unknown, and one unmet criterion at a time becomes met
(what a false confirmation does). All inputs are synthetic and known. Nothing here says which policy
agrees better with people. Saved results are never replaced.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "evaluation" / "tools")]

from ats_engine.core.config import Environment, ParserIsolation, Settings  # noqa: E402
from ats_engine.domain.job import JobDescriptionInput  # noqa: E402
from ats_engine.domain.scoring import (  # noqa: E402
    CriterionState,
    ScoreCriterion,
    ScoreResult,
    ScoreStatus,
    ScoreType,
)
from ats_engine.scoring.aggregation import calculate_score  # noqa: E402
from ats_engine.scoring.job_match import JobMatchScorer  # noqa: E402
from ats_engine.scoring.policy import load_scoring_policy  # noqa: E402

OUT = ROOT / "evaluation" / "benchmarks" / "scoring_math_v1"
OLD, NEW = (load_scoring_policy(ROOT / "config" / "scoring", v) for v in ("2.7.0", "3.0.0"))
ACTIVE: dict[str, Any] = {
    "parsing_config_version": "1.2.0", "extraction_config_version": "1.3.0", "matching_config_version": "1.5.0",
    "compatibility_config_version": "1.2.0", "scoring_config_version": "3.0.0",
}  # fmt: skip
S = CriterionState
FOLDERS = ("compatibility_v1/development", "compatibility_v1/validation", "compatibility_v1/test",
           "compatibility_v2/development", "compatibility_v2/heldout", "compatibility_v2/corrected",
           "compatibility_v3/development", "compatibility_v3/validation", "compatibility_v3/test")  # fmt: skip


def settings() -> Settings:
    return Settings(_env_file=None, environment=Environment.TEST, parser_isolation=ParserIsolation.IN_PROCESS, **ACTIVE)  # type: ignore[call-arg]  # fmt: skip


def brief(r: ScoreResult) -> dict[str, Any]:
    return {
        "status": r.status.value, "value": r.value, "coverage": r.coverage.ratio if r.coverage else None,
        "bounds": [r.bounds.lower, r.bounds.upper] if r.bounds else None,
        "known": [k.lower, k.upper] if r.inventory and (k := r.inventory.known_part_bounds) else None,
        "unmet_prerequisite": any(not p.met for p in r.prerequisites),
        "gaps": bool(r.coverage and (r.coverage.gaps or r.coverage.uncertain_categories)),
        "incompletely_read": sum(bool(c.criterion.job and c.criterion.job.applicability == "incompletely_read") for c in r.contributions),
    }  # fmt: skip


# ------------------------------------------------------------------------------- mutations
def flips(kind: ScoreType, items: list[ScoreCriterion]) -> dict[str, list[list[float | None]]]:
    """[old before, old after, new before, new after] for each changed criterion."""
    out: dict[str, list[list[float | None]]] = {"to_unknown": [], "failed_to_unknown": [], "false_confirmation": []}  # fmt: skip

    def both(some: list[ScoreCriterion]) -> list[float | None]:
        return [calculate_score(kind, some, p).value for p in (OLD, NEW)]

    before = both(items)
    for i, c in enumerate(items):
        if c.state is not S.EVALUATED or c.weight == 0:
            continue
        opened = c.model_copy(update={"state": S.UNKNOWN, "credit": None})
        after = both([*items[:i], opened, *items[i + 1 :]])
        row = [before[0], after[0], before[1], after[1]]
        out["to_unknown"].append(row)
        if c.credit == 0:
            out["failed_to_unknown"].append(row)
            after = both([*items[:i], c.model_copy(update={"credit": 1.0}), *items[i + 1 :]])
            out["false_confirmation"].append([before[0], after[0], before[1], after[1]])
    return out


def row(name: str, old: ScoreResult, new: ScoreResult) -> dict[str, Any]:
    items = [c.criterion for c in new.contributions]
    clean = new.inventory and new.inventory.established and all(p.met for p in new.prerequisites)
    return {"id": name, "old": brief(old), "new": brief(new),
            "flips": flips(new.score_type, items) if clean and items else {}}  # fmt: skip


# ------------------------------------------------------------------------------------ sets
def reference() -> list[dict[str, Any]]:
    from tests.unit.test_scoring_math_v3 import one

    data = yaml.safe_load((ROOT / "evaluation/datasets/scoring_math_v1/cases.yaml").read_text(encoding="utf-8"))  # fmt: skip
    out = []
    for kind, key in ((ScoreType.JOB_MATCH, "job_match"), (ScoreType.ATS_COMPATIBILITY, "compatibility")):  # fmt: skip
        for case in data[key]:
            parts = [[p.strip() for p in r.split("|")] for r in case["criteria"]]
            items = [one(f"x{i:02}", p[0], p[2], float(p[1])) for i, p in enumerate(parts)]
            more: dict[str, Any] = {"gaps": case.get("gaps", ()), "uncertain_categories": case.get("uncertain", ())}  # fmt: skip
            if "withheld" in case:
                more["withheld"] = (ScoreStatus.INSUFFICIENT_INFORMATION, [case["withheld"]])
            out.append(row(case["id"], *(calculate_score(kind, items, p, **more) for p in (OLD, NEW))))  # fmt: skip
    return out


def job_rows(pairs: Iterable[tuple[str, Any, Any]]) -> list[dict[str, Any]]:
    scorer = JobMatchScorer()
    return [row(n, *(scorer.score(j, r, p) for p in (OLD, NEW))) for n, j, r in pairs]


def labelled() -> list[dict[str, Any]]:
    from evaluation.tools import run_job_match_scoring as jm

    rows = jm.load(files=False)
    evidence = jm.some_evidence(rows)
    return job_rows(
        (r["gold"]["id"], *jm.corrected(r["stages"]["structured"], r["gold"], lambda a, b: a != b, evidence))
        for r in rows
    )  # fmt: skip


def _service() -> tuple[Any, Any]:
    from ats_engine.extraction.service import ExtractionService
    from ats_engine.matching.service import MatchingService

    extraction = ExtractionService(settings())
    return extraction, MatchingService(settings(), extraction).engine


def _pairs(cases: Iterable[tuple[str, str, str]]) -> list[dict[str, Any]]:
    from evaluation.tools.run_reliability_v2 import REF

    extraction, engine = _service()

    def read() -> Iterable[tuple[str, Any, Any]]:
        for name, cv, job in cases:
            found = extraction.extract_job(JobDescriptionInput(text=job), REF)
            yield name, found, engine.match(extraction.extract_cv_text(cv, REF), found, REF, cv_text=cv, job_text=job)  # fmt: skip

    return job_rows(read())


def matched() -> list[dict[str, Any]]:
    files = sorted((ROOT / "evaluation/datasets/matching_v1").glob("*/pairs/*.json"))
    data = [json.loads(p.read_text(encoding="utf-8")) for p in files]
    return _pairs((g["id"], g["cv_text"], g["job_text"]) for g in data)


def adverts() -> list[dict[str, Any]]:
    from evaluation.tools import run_extraction_v2 as v2
    from evaluation.tools import run_reliability_v2 as r2

    cases = []
    for name, load, splits in (("extraction_v2", v2.load, ("dev", "val", "test")), ("reliability_v2", r2.load, ("dev", "dev2", "val", "test"))):  # fmt: skip
        for split in splits:
            jobs, cvs = (["\n".join(c.lines) for c in load(split, w)] for w in ("jobs", "cvs"))
            cases += [(f"{name}/{split}/{i}", cvs[i % len(cvs)], j) for i, j in enumerate(jobs)]
    return _pairs(cases)


def documents(folder: str) -> list[dict[str, Any]]:
    from ats_engine.compatibility.analyzer import CompatibilityAnalyzer
    from ats_engine.extraction.service import ExtractionService
    from ats_engine.scoring.compatibility import CompatibilityScorer

    analyzer = CompatibilityAnalyzer(settings(), ExtractionService(settings()))
    base = ROOT / "evaluation" / "datasets" / folder
    out = []
    for label in json.loads((base / "labels.json").read_text(encoding="utf-8"))["documents"]:
        path = base.parent / label["file"]
        report = analyzer.analyze_upload(path.name, path.read_bytes())
        found = row(f"{folder}/{label['doc_id']}", *(CompatibilityScorer().score(report, p) for p in (OLD, NEW)))  # fmt: skip
        out.append({**found, "format": path.suffix[1:]})
    return out


# --------------------------------------------------------------------------------- summary
def numbers(values: list[float]) -> dict[str, float] | None:
    if not values:
        return None
    return {"n": len(values), "mean": round(statistics.fmean(values), 3), "median": round(statistics.median(values), 3), "max": round(max(values), 3)}  # fmt: skip


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    both = [(r["old"], r["new"]) for r in rows]
    shown = [(a["value"], b["value"]) for a, b in both if None not in (a["value"], b["value"])]
    lost = [r for r in rows if r["old"]["value"] is not None and r["new"]["value"] is None]
    near = 1e-6
    out: dict[str, Any] = {
        "inputs": len(rows),
        "status_old": dict(Counter(a["status"] for a, _ in both)),
        "status_new": dict(Counter(b["status"] for _, b in both)),
        # The alternatives of the specification, as the number of inputs that get a headline.
        "headline_available": {
            "A evaluated only": sum(a["value"] is not None for a, _ in both),
            "B fixed weight, incomplete lists too": sum(a["value"] is not None for a, _ in both),
            "C documented minimum (3.0.0)": sum(b["value"] is not None for _, b in both),
            "D complete scores only": sum(b["status"] == "computed" for _, b in both),
        },
        "withheld_because_inventory_is_incomplete": sum(r["new"]["gaps"] for r in lost),
        "requirements_open_because_incompletely_read": sum(b["incompletely_read"] for _, b in both),
        "coverage_changed": sum(a["coverage"] != b["coverage"] for a, b in both),
        "value_changed": sum(abs(a - b) > near for a, b in shown),
        "value_rose": sum(b > a + near for a, b in shown),
        "drop": numbers([a - b for a, b in shown]),
        "shown_100_old": sum(a["value"] is not None and a["value"] > 100 - near for a, _ in both),
        "shown_100_new": sum(b["value"] is not None and b["value"] > 100 - near for _, b in both),
        "incomplete_shown_as_100_old": sum(a["status"] == "incomplete" and a["value"] > 100 - near for a, _ in both),
        "incomplete_shown_as_100_new": sum(b["status"] == "incomplete" and b["value"] > 100 - near for _, b in both),
        "complete_scores_identical": all(a["value"] == b["value"] or abs(a["value"] - b["value"]) < near for a, b in both if a["status"] == b["status"] == "computed"),
        "mean_old": numbers([a["value"] for a, _ in both if a["value"] is not None]),
        "mean_new": numbers([b["value"] for _, b in both if b["value"] is not None]),
        "width_of_bounds_if_incomplete": numbers([b["bounds"][1] - b["bounds"][0] for _, b in both if b["status"] == "incomplete"]),
        "distribution_old": bands([a["value"] for a, _ in both]),
        "distribution_new": bands([b["value"] for _, b in both]),
    }  # fmt: skip
    for name in ("to_unknown", "failed_to_unknown", "false_confirmation"):
        found = [f for r in rows for f in r["flips"].get(name, [])]
        out[name] = {
            key: numbers([f[i + 1] - f[i] for f in found if None not in (f[i], f[i + 1])])
            for key, i in (("old", 0), ("new", 2))
        } | {
            "raised_old": sum(None not in f[:2] and f[1] > f[0] + near for f in found),
            "raised_new": sum(None not in f[2:] and f[3] > f[2] + near for f in found),
        }
    return out


def bands(values: list[float | None]) -> dict[str, int]:
    def band(v: float | None) -> str:
        if v is None:
            return "none"
        return "100" if v > 100 - 1e-6 else f"{int(v // 20) * 20}-{int(v // 20) * 20 + 20}"

    return dict(sorted(Counter(map(band, values)).items()))


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", maxsplit=1)[0])
    parser.add_argument("--save", metavar="LABEL")
    args = parser.parse_args()
    target = OUT / args.save if args.save else None
    if target and target.exists():
        raise SystemExit(f"{target} exists. Results are never replaced.")
    with ProcessPoolExecutor(4) as pool:
        files = [pool.submit(documents, f) for f in FOLDERS]
        others = {f.__name__: pool.submit(f) for f in (reference, labelled, matched, adverts)}
        sets = {name: job.result() for name, job in others.items()}
        sets["documents"] = [r for job in files for r in job.result()]
    summary = {name: summarise(rows) for name, rows in sets.items()}
    summary["documents"]["by_format"] = {f: summarise([r for r in sets["documents"] if r["format"] == f]) for f in ("pdf", "docx")}  # fmt: skip
    if target:
        target.mkdir(parents=True)
        for r in (r for rows in sets.values() for r in rows):
            r.pop("flips")  # only their summary is kept
        text = json.dumps({"versions": ACTIVE, "compared": ["2.7.0", "3.0.0"], "summary": summary, "rows": sets}, indent=1)  # fmt: skip
        (target / "results.json").write_text(text + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
