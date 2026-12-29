"""Compare parsing, findings and scores with the labels of ``datasets/compatibility_v3`` (step 8.7).

    .\\.venv\\Scripts\\python.exe evaluation\\tools\\run_document_analysis.py development --versions new
    .\\.venv\\Scripts\\python.exe evaluation\\tools\\run_document_analysis.py test --versions new --save test_new

``test`` needs ``--save`` and the recorded freeze ``phase8.7-before-test-split``; with ``--exposed``
it is a regression run on known files instead. Results are never replaced.

Parsing      the text of the file against the text that was written into it (characters, words,
             order). Documents whose defect changes the text are listed apart.
Findings     one root cause in one document. ``demonstrated`` counts only failures against
             problems that lose, change or mix content; a mere warning for one is a miss.
Scores       the engine's score against the same calculation with the labelled findings.

The author of the engine made files and labels. There is no human judgement of a score anywhere.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import platform
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import run_compatibility_benchmark as v1
import run_compatibility_scoring as scoring

from ats_engine.compatibility.analyzer import CompatibilityAnalyzer
from ats_engine.core.config import ParserIsolation, Settings
from ats_engine.domain.compatibility import RuleOutcome
from ats_engine.domain.document import StructuralElement
from ats_engine.evaluation import parsing_metrics as pm
from ats_engine.extraction.service import ExtractionService
from ats_engine.scoring.policy import load_scoring_policy

DATA = v1.ROOT / "evaluation" / "datasets" / "compatibility_v3"
RESULTS = v1.ROOT / "evaluation" / "benchmarks" / "compatibility_v3"
FREEZE = "phase8.7-before-test-split"
VERSIONS = {  # parsing, compatibility, scoring; extraction as active since step 8.6
    "baseline": ("1.1.0", "1.1.0", "2.5.0"),
    "new": ("1.2.0", "1.2.0", "2.6.0"),
}
# Defects that change the text itself: their character accuracy says nothing about the parser.
CHANGES_TEXT = {"columns_mixed", "lost_characters", "wrong_encoding", "scanned_page", "no_readable_text",
                "duplicate_text", "letter_spacing", "broken_words", "missing_spaces", "text_in_notes",
                "text_in_graphics"}  # fmt: skip


def wilson(hits: int, n: int) -> list[float] | None:
    """95% interval of a share, in percent."""
    if not n:
        return None
    z, p = 1.96, hits / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(100 * max(0.0, mid - half), 1), round(100 * min(1.0, mid + half), 1)]


def share(hits: int, n: int) -> dict[str, Any]:
    return {"hits": hits, "of": n, "percent": round(100 * hits / n, 1) if n else None,
            "interval_95": wilson(hits, n)}  # fmt: skip


def plain(text: str) -> str:
    """Without bullets and case: the generator adds bullets and capitals when it draws the text."""
    text = pm.eval_normalize(text).casefold()
    return pm.collapse_whitespace(text.replace("•", " ").replace(" - ", " "))


def parsing(label: dict[str, Any], document: Any) -> dict[str, Any]:
    segments = [plain(s) for s in label["segments"]]
    body = [b for b in document.blocks if b.structural_element is not StructuralElement.TEXT_BOX]
    text = plain("\n".join(b.normalized_text for b in body))
    reference = " ".join(segments)
    order = pm.reading_order([s for s in segments if len(s) >= 6], text)
    chars = pm.edit_counts(reference, text)
    words = pm.edit_counts(reference.split(), text.split())
    return {
        "characters": len(reference), "character_errors": chars.distance,
        "character_misses": chars.substitutions + chars.deletions,
        "words": len(reference.split()), "word_errors": words.distance,
        "completeness": round(pm.completeness(reference, text), 4),
        "order_pairs": order.total_pairs, "order_right": order.concordant_pairs,
        "segments_found": order.anchored, "segments": len({s for s in segments if len(s) >= 6}),
    }  # fmt: skip


def by_hand(split: str, label: dict[str, Any]) -> dict[str, Any]:
    """The score that the labels give. Text in a picture is open, not broken."""
    label = copy.deepcopy(label)
    if label["expect"].get("GRA-001") == ["unknown"]:
        label["problems"].append({"key": "scanned_page", "concrete": False})
    return scoring.brief(scoring.ideal(split, label))


def evaluate(split: str, versions: str, data: Path = DATA) -> dict[str, Any]:
    labels = json.loads((data / split / "labels.json").read_text(encoding="utf-8"))["documents"]
    parse, compatibility, policy_version = VERSIONS[versions]
    settings = Settings(_env_file=None, parsing_config_version=parse, extraction_config_version="1.2.0",
                        compatibility_config_version=compatibility)  # type: ignore[call-arg]  # fmt: skip
    analyzer = CompatibilityAnalyzer(settings, ExtractionService(settings))
    here = settings.model_copy(update={"parser_isolation": ParserIsolation.IN_PROCESS})
    second = CompatibilityAnalyzer(here, analyzer.extraction)
    policy = load_scoring_policy(settings.scoring_config_dir, policy_version)
    files = [(Path(label["file"]).name, (data / label["file"]).read_bytes()) for label in labels]
    with ThreadPoolExecutor(3) as pool:  # each file in its own worker process, as in the service
        reports = list(pool.map(lambda f: analyzer.analyze_upload(*f), files))
    rows = []
    for label, (name, content), report in zip(labels, files, reports, strict=True):
        again = second.analyze_upload(name, content)
        document = second.parser.parse_upload(name, content)
        found = v1.predicted(report)
        wanted = {p["key"]: p for p in label["problems"]}
        side = {k for c in label["consequences"] for k in v1.FAMILIES.get(c, {c})}
        rules = {r.rule_id: r for r in report.rules}
        checks = {c.check_id: c.outcome.value for c in report.coverage.unsupported}
        answers = [
            (f"{k} {rules[k].outcome.value}", rules[k].outcome.value in v)
            for k, v in label["expect"].items()
        ]
        answers += [(f"{k} {checks[k]}", checks[k] == v) for k, v in label["checks"].items()]
        kinds = (
            [k.value for k in report.characteristics.page_kinds.values()]
            if report.characteristics
            else []
        )
        if label["page_kinds"]:
            answers.append((f"pages {kinds}", kinds == label["page_kinds"]))
        result = scoring.SCORER.score(report, policy)
        same = scoring.SCORER.score(again, policy)
        engine, hand = scoring.brief(result), by_hand(split, label)
        rows.append({
            "doc_id": label["doc_id"], "format": label["format"], "status": report.analysis_status.value,
            "changes_text": bool(wanted.keys() & CHANGES_TEXT), "layout": label["layout"],
            "clean": not label["problems"], "controls": label["controls"], "limit": label["limit"],
            "found": found,
            "correct": sorted(found.keys() & wanted.keys()),
            "false": sorted(found.keys() - wanted.keys() - side),
            "missed": sorted(wanted.keys() - found.keys()),
            "side_effects": sorted((found.keys() & side) - wanted.keys()),
            "concrete_correct": sorted(k for k, p in wanted.items() if p["concrete"] and found.get(k) == "fail"),
            "concrete_missed": sorted(k for k, p in wanted.items() if p["concrete"] and found.get(k) != "fail"),
            "false_failures": sorted(k for k, v in found.items() if v == "fail" and k not in side and not (k in wanted and wanted[k]["concrete"])),
            "critical": sorted(k for k, p in wanted.items() if p["critical"]),
            "answers": len(answers), "answers_wrong": [a for a, good in answers if not good],
            "passed_with_open_checks": {r.rule_id: r.open_checks for r in report.rules if r.outcome is RuleOutcome.PASS and r.open_checks},
            "sections_missing": sorted(set(label["sections"]) - set(report.characteristics.sections)) if report.characteristics else label["sections"],
            "sections": len(label["sections"]),
            "evidence": sum(len(r.evidence) for r in report.rules),
            "evidence_errors": v1.evidence_errors(report, document),
            "repeatable": report.deterministic_view() == again.deterministic_view() and result == same,
            "causes": len({i.root_cause_id for i in report.issues}) == len(report.issues),
            "score": engine, "by_hand": hand,
            **parsing(label, document),
        })  # fmt: skip
    return {"split": split, "versions": dict(zip(("parsing", "compatibility", "scoring"), VERSIONS[versions], strict=True)),
            "summary": summarise(rows), "documents": rows}  # fmt: skip


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    def total(key: str, some: list[dict[str, Any]] | None = None) -> int:
        return sum(r[key] if isinstance(r[key], int) else len(r[key]) for r in (rows if some is None else some))  # fmt: skip

    def named(key: str) -> list[str]:
        return [f"{r['doc_id']}: {x}" for r in rows for x in r[key]]

    def prf(tp: int, fp: int, fn: int) -> dict[str, Any]:
        return {**v1.rates(tp, fp, fn), "precision_interval": wilson(tp, tp + fp), "recall_interval": wilson(tp, tp + fn)}  # fmt: skip

    whole = [r for r in rows if not r["changes_text"]]
    laid_out = [r for r in rows if r["layout"] and r["order_pairs"]]
    per: dict[str, Counter[str]] = defaultdict(Counter)
    for r in rows:
        for key, name in (("correct", "found"), ("false", "false"), ("missed", "missed")):
            for x in r[key]:
                per[x][name] += 1
    critical = [k in r["concrete_correct"] for r in rows for k in r["critical"]]
    scored = [r for r in rows if r["score"]["score"] is not None]
    both = [r for r in scored if r["by_hand"]["score"] is not None]
    gaps = [r["score"]["score"] - r["by_hand"]["score"] for r in both]
    clean = [r for r in rows if r["clean"]]
    perfect = [r for r in scored if r["score"]["score"] == 100]
    answers = total("answers")
    return {
        "documents": len(rows), "without_a_problem": len(clean),
        "parsing": {
            "documents": len(whole),
            "character_accuracy": share(total("characters", whole) - total("character_misses", whole), total("characters", whole)),
            "character_error_rate": round(total("character_errors", whole) / max(1, total("characters", whole)), 5),
            "word_error_rate": round(total("word_errors", whole) / max(1, total("words", whole)), 5),
            "completeness_mean": round(statistics.fmean(r["completeness"] for r in whole), 4),
            "order_pairs": share(total("order_right", laid_out), total("order_pairs", laid_out)),
            "documents_in_order": share(sum(r["order_right"] == r["order_pairs"] for r in laid_out), len(laid_out)),
            "sections_recognised": share(total("sections", whole) - total("sections_missing", whole), total("sections", whole)),
            "worst": sorted(((r["doc_id"], round(r["character_errors"] / r["characters"], 4)) for r in whole), key=lambda x: -x[1])[:5],
        },
        "demonstrated": prf(total("concrete_correct"), total("false_failures"), total("concrete_missed")),
        "all_findings": prf(total("correct"), total("false"), total("missed")),
        "critical": share(sum(critical), len(critical)),
        "per_problem": {k: dict(v) for k, v in sorted(per.items())},
        "missed_failures": named("concrete_missed"), "false_failures": named("false_failures"),
        "missed": named("missed"), "false_findings": named("false"), "side_effects": named("side_effects"),
        "clean_documents_with_a_finding": [r["doc_id"] for r in clean if r["found"]],
        "answers": share(answers - total("answers_wrong"), answers), "answers_wrong": named("answers_wrong"),
        "evidence": share(total("evidence") - total("evidence_errors"), total("evidence")),
        "repeatable": share(sum(r["repeatable"] for r in rows), len(rows)),
        "one_issue_per_cause": share(sum(r["causes"] for r in rows), len(rows)),
        "scores": {
            "with_a_score": len(scored), "by_hand_with_a_score": sum(r["by_hand"]["score"] is not None for r in rows),
            "compared": len(both),
            "mean_absolute_difference": round(statistics.fmean(map(abs, gaps)), 3),
            "largest_difference": round(max(map(abs, gaps)), 3),
            "too_high": sum(g > 0.001 for g in gaps), "too_low": sum(g < -0.001 for g in gaps),
            "of_100": len(perfect), "of_100_by_hand": sum(r["by_hand"]["score"] == 100 for r in rows),
            "of_100_incomplete": sum(r["score"]["status"] == "incomplete" for r in perfect),
            "of_100_with_a_missed_failure": [r["doc_id"] for r in perfect if r["concrete_missed"]],
            "coverage_mean": round(statistics.fmean(r["score"]["coverage"] for r in scored), 4),
            "bounds_width_mean": round(statistics.fmean(b[1] - b[0] for r in scored if (b := r["score"]["bounds"])), 2),
            "clean_below_100": [f"{r['doc_id']}: {r['score']['score']}" for r in clean if r["score"]["score"] not in (100, None)],
            "differences": [(r["doc_id"], round(g, 2)) for r, g in zip(both, gaps, strict=True) if abs(g) > 0.001],
        },
    }  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["development", "validation", "test"])
    parser.add_argument("--versions", choices=list(VERSIONS), default="new")
    parser.add_argument("--save", metavar="NAME")
    parser.add_argument(
        "--exposed", action="store_true", help="regression run on the known test files"
    )
    parser.add_argument("--data", type=Path, default=DATA)
    args = parser.parse_args()
    target = RESULTS / args.save if args.save else None
    if target and target.exists():
        raise SystemExit(f"{target} exists. Results are never replaced.")
    if args.split == "test" and not args.exposed:
        if target is None:
            raise SystemExit("The test split needs --save, so that every run is recorded.")
        tool = str(Path(__file__).with_name("freeze.py"))
        if subprocess.run([sys.executable, tool, "verify", FREEZE], check=False).returncode:
            raise SystemExit("The frozen state changed.")
    result = evaluate(args.split, args.versions, args.data)
    result |= {"python": platform.python_version(), "exposed": args.exposed or args.split != "test"}
    if target:
        target.mkdir(parents=True)
        text = json.dumps(result, indent=1, ensure_ascii=False)
        (target / "results.json").write_text(text + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
