"""Why do so many documents score 100? Old and new document analysis on the 106 older documents.

    .\\.venv\\Scripts\\python.exe evaluation\\tools\\run_score_saturation.py
    .\\.venv\\Scripts\\python.exe evaluation\\tools\\run_score_saturation.py --save step87

All of these documents are known and made by the author, half of them on purpose without a problem.
The numbers describe the engine on this set; they do not say how often real CVs would get 100.
Weights and formulas are the same on both sides. Saved results are never replaced.
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import run_compatibility_benchmark as v1
import run_compatibility_scoring as scoring
from run_document_analysis import VERSIONS

from ats_engine.compatibility.analyzer import CompatibilityAnalyzer
from ats_engine.core.config import ParserIsolation, Settings
from ats_engine.extraction.service import ExtractionService
from ats_engine.scoring.policy import load_scoring_policy

RESULTS = scoring.DATASETS.parent / "benchmarks" / "compatibility_v3"


def one(split: str, versions: str) -> list[dict[str, Any]]:
    parse, compatibility, policy_version = VERSIONS[versions]
    settings = Settings(_env_file=None, parsing_config_version=parse,
                        compatibility_config_version=compatibility, parser_isolation=ParserIsolation.IN_PROCESS)  # type: ignore[call-arg]  # fmt: skip
    analyzer = CompatibilityAnalyzer(settings, ExtractionService(settings))
    policy = load_scoring_policy(settings.scoring_config_dir, policy_version)
    folder, rows = scoring.DATASETS / split, []
    for label in json.loads((folder / "labels.json").read_text(encoding="utf-8"))["documents"]:
        path = folder.parent / label["file"]
        report = analyzer.analyze_upload(path.name, path.read_bytes())
        engine = scoring.brief(scoring.SCORER.score(report, policy))
        hand = scoring.brief(scoring.ideal(split, label))
        found = v1.predicted(report)
        wanted = {p["key"] for p in label["problems"]}
        side = {k for c in label["consequences"] for k in v1.FAMILIES.get(c, {c})}
        rows.append({
            "document": f"{split}/{label['doc_id']}", "format": path.suffix[1:], "engine": engine, "by_hand": hand,
            "found": found, "labelled": sorted(wanted),
            "correct": sorted(found.keys() & wanted), "false": sorted(found.keys() - wanted - side), "missed": sorted(wanted - found.keys()),
            "labelled_concrete": sorted(p["key"] for p in label["problems"] if p["concrete"]),
            "missed_failures": sorted({*hand["broken"]} - {*engine["broken"]}),
            "false_deductions": sorted(k for k, v in found.items() if v == "fail" and k not in wanted | side),
            "passed_with_open_checks": sorted(r.rule_id for r in report.rules if r.outcome.value == "pass" and r.open_checks),
        })  # fmt: skip
    return rows


def group(row: dict[str, Any]) -> str:
    if row["missed_failures"]:
        return "a labelled failure was missed"
    return "only a risk, which no score uses" if row["labelled"] else "no labelled problem"


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    scored = [r for r in rows if r["engine"]["score"] is not None]
    perfect = [r for r in scored if r["engine"]["score"] == 100]
    gaps = [
        r["engine"]["score"] - r["by_hand"]["score"]
        for r in scored
        if r["by_hand"]["score"] is not None
    ]
    count = {k: sum(len(r[k]) for r in rows) for k in ("correct", "false", "missed")}
    return {
        "documents": len(rows), "scored": len(scored), "of_100": len(perfect),
        "of_100_share": round(len(perfect) / len(scored), 4),
        "of_100_by_hand": sum(r["by_hand"]["score"] == 100 for r in rows),
        "of_100_incomplete": sum(r["engine"]["status"] == "incomplete" for r in perfect),
        "of_100_by_format": dict(Counter(f"{r['format']} {r['engine']['status']}" for r in perfect)),
        "of_100_by_reason": dict(Counter(map(group, perfect))),
        "of_100_by_coverage": dict(Counter(f"{int(r['engine']['coverage'] * 10) / 10:.1f}" for r in perfect)),
        "of_100_missed": {r["document"]: r["missed_failures"] for r in perfect if r["missed_failures"]},
        "open_criteria_of_100": dict(Counter(x for r in perfect for x in r["engine"]["open"]).most_common()),
        "mean": round(statistics.fmean(r["engine"]["score"] for r in scored), 2),
        "coverage_mean": round(statistics.fmean(r["engine"]["coverage"] for r in scored), 4),
        "mean_absolute_difference_by_hand": round(statistics.fmean(map(abs, gaps)), 3),
        "largest_difference": round(max(map(abs, gaps)), 2),
        "too_high": sum(g > 0.001 for g in gaps), "too_low": sum(g < -0.001 for g in gaps),
        "false_deductions": {r["document"]: r["false_deductions"] for r in rows if r["false_deductions"]},
        "findings": {**count, **v1.rates(count["correct"], count["false"], count["missed"])},
    }  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", metavar="NAME")
    args = parser.parse_args()
    target = RESULTS / f"{args.save}_saturation" if args.save else None
    if target and target.exists():
        raise SystemExit(f"{target} exists. Results are never replaced.")
    with ProcessPoolExecutor(4) as pool:
        jobs = {(v, s): pool.submit(one, s, v) for v in VERSIONS for s in scoring.SPLITS}
        rows = {v: [r for s in scoring.SPLITS for r in jobs[v, s].result()] for v in VERSIONS}
    changes = [
        {"document": a["document"], "score": [a["engine"]["score"], b["engine"]["score"]],
         "coverage": [a["engine"]["coverage"], b["engine"]["coverage"]], "by_hand": a["by_hand"]["score"],
         "findings": [a["found"], b["found"]], "open": [a["engine"]["open"], b["engine"]["open"]]}
        for a, b in zip(rows["baseline"], rows["new"], strict=True)
        if (a["engine"], a["found"]) != (b["engine"], b["found"])
    ]  # fmt: skip
    result = {"summary": {v: summarise(r) for v, r in rows.items()}, "changes": changes}
    if target:
        target.mkdir(parents=True)
        text = json.dumps(result | {"documents": rows}, indent=1, ensure_ascii=False)
        (target / "results.json").write_text(text + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
