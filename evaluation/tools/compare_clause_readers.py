"""Step 8.7A: the rules of matching 1.4.0, the clause reader and a spaCy dependency parse.

    python -m evaluation.tools.compare_clause_readers dev|val|test

Reads the same sentences of reliability_v2 with each reader and compares the kind of reading (own use,
weaker form, not the candidate's, ruled out) with the labelled status. The spaCy version uses the
word classes of the clause reader and takes the subject, the governing verb and the negation from the
parse of en_core_web_sm, which is installed as an optional extra; nothing is downloaded.
"""

from __future__ import annotations

import re
import sys
import time
from collections import Counter

from evaluation.tools.run_reliability_v2 import evidence_cases

from ats_engine.domain.matching import EvidenceReading as R
from ats_engine.extraction.nlp import load_spacy_model
from ats_engine.matching import clauses as c
from ats_engine.matching.interpretation import read_evidence

KIND = {
    "confirmed": {R.OWN_PRACTICE, R.OWN_STATEMENT, R.LISTED},
    "partial": {R.ASSISTED, R.LEARNING, R.TRAINING},
    "insufficient_information": {R.PASSIVE_EXPOSURE, R.OTHERS_WORK, R.ENVIRONMENT},
    "not_evidenced": {R.DENIED, R.PLANNED},
}


def parsed(nlp, text: str, start: int, end: int) -> R:  # type: ignore[no-untyped-def]
    doc = nlp(text)
    span = doc.char_span(start, end, alignment_mode="expand")
    path = [span.root, *span.root.ancestors]
    verbs = [t for t in path if t.pos_ in {"VERB", "AUX"}]
    words = " ".join(t.lower_ for t in path)
    if sum(ch.dep_ == "neg" or ch.lower_ in {"no", "never", "without", "neither"} for t in path for ch in (t, *t.children)) % 2:  # fmt: skip
        return R.DENIED
    if c._LACK_RE.search(words):
        return R.DENIED
    if c._WISH_RE.search(words):
        return R.PLANNED
    if c._LEARN_RE.search(words) or c._COURSE_RE.search(words):
        return R.LEARNING
    for verb in verbs:
        subject = next((ch for ch in verb.children if ch.dep_ in {"nsubj", "nsubjpass"}), None)
        if subject is not None and subject.lower_ not in {"i", "we"}:
            return R.OTHERS_WORK
        if c._HELP_RE.search(verb.lower_):
            return R.ASSISTED
        if c._CONTACT_RE.search(verb.lower_) or verb.lower_ in c._TRANSACTION:
            return R.PASSIVE_EXPOSURE
        if subject is not None:
            break
    return R.OWN_PRACTICE if verbs else R.OWN_STATEMENT


def main(split: str) -> None:
    nlp, _ = load_spacy_model("en_core_web_sm")
    right: Counter[str] = Counter()
    spent: Counter[str] = Counter()
    false_own: Counter[str] = Counter()
    n = 0
    readers = {
        "rules 1.4.0": lambda t, a, b: read_evidence(t, a, b, None)[0],
        "clauses 1.5.0": lambda t, a, b: (
            c.read_clauses(t, a, b) or read_evidence(t, a, b, None)
        )[0],
        "spaCy parse": lambda t, a, b: parsed(nlp, t, a, b),
    }  # fmt: skip
    for case in evidence_cases(split):
        name = re.split(r"(?:with|of) ", case["need"])[-1].removeprefix("Microsoft ")
        at = case["text"].find(name)
        if case["place"] in {"skills", "certifications"} or at < 0 or case["gold"] not in KIND:
            continue
        n += 1
        text, where = case["text"], (at, at + len(name))
        for label, reader in readers.items():
            t0 = time.perf_counter()
            got = reader(text, *where)
            spent[label] += time.perf_counter() - t0  # type: ignore[assignment]
            right[label] += got in KIND[case["gold"]]
            false_own[label] += got in KIND["confirmed"] and case["gold"] != "confirmed"
    for label in spent:
        print(f"{split} {label:14} {right[label]}/{n} right, {false_own[label]} wrongly own, {spent[label] / n * 1000:.2f} ms each")  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1])
