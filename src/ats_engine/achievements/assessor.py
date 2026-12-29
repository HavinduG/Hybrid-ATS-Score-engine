"""From a whole CV to decisions about the achievements rules.

Unit: the described entry (a job, a placement, voluntary work or a project), not the line. So a long
CV earns nothing by having more lines. Text that may not count is taken out first by the evidence
eligibility of step 8.3; a statement that repeats an earlier one is read once.

There is no parameter for a job description, and nothing is logged.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final

from ats_engine.achievements.reader import Reading, read_statement
from ats_engine.compatibility.probe import FileProbe
from ats_engine.domain.cv import CVExtractionResult, CVSection, CVSectionType
from ats_engine.domain.document import ParsedDocument
from ats_engine.domain.eligibility import EligibilityState
from ats_engine.domain.evidence import TextSpan
from ats_engine.domain.resume_strength import (
    ActivityReading,
    CareerProfile,
    ContributionReading,
    DescribedStatement,
    OutcomeReading,
    ResumeStrengthContext,
    RuleDecision,
    RuleState,
)
from ats_engine.domain.scoring import EvidenceReference
from ats_engine.eligibility import EligibilityMap, EvidenceEligibilityAssessor
from ats_engine.eligibility.assessor import mask_text
from ats_engine.extraction.projects import _TECH_LABEL_RE
from ats_engine.extraction.text import ExtractionText, Line, clauses

ACTIVITY, OUTCOME, CONTRIBUTION = "RS-ACH-001", "RS-ACH-002", "RS-ACH-003"
FIGURE, NUMBER_KIND, CLAIM = "RS-ACH-004", "RS-ACH-005", "RS-ACH-009"
MAX_STATEMENTS: Final = 1000
_MAX_PLACES: Final = 20  # places named per decision
_WORK: Final = frozenset(
    {
        CVSectionType.EXPERIENCE,
        CVSectionType.INTERNSHIPS,
        CVSectionType.VOLUNTEERING,
        CVSectionType.PROJECTS,
    }
)
# Read for results and own contributions, but no entry of its own.
_ALSO: Final = frozenset(
    {CVSectionType.AWARDS, CVSectionType.EDUCATION, CVSectionType.PUBLICATIONS}
)
_RESULT: Final = {OutcomeReading.QUALITATIVE, OutcomeReading.QUANTIFIED}
_C, _A = ContributionReading, ActivityReading


@dataclass(slots=True)
class AchievementAnalysis:
    statements: list[DescribedStatement] = field(default_factory=list)
    decisions: list[RuleDecision] = field(default_factory=list)
    described_entries: int = 0
    ineligible: list[TextSpan] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)

    def context(
        self, language: str | None, career_profile: CareerProfile = CareerProfile.UNSPECIFIED
    ) -> ResumeStrengthContext:
        """The profile changes nothing here: no achievements rule depends on it."""
        return ResumeStrengthContext(
            career_profile=career_profile,
            language=language,
            described_entries=self.described_entries,
            unread=self.unread,
            ineligible=self.ineligible,
        )


class AchievementAssessor:
    def __init__(self, eligibility: EvidenceEligibilityAssessor) -> None:
        self.eligibility = eligibility

    def analyse(
        self,
        cv: CVExtractionResult,
        cv_text: str,
        document: ParsedDocument | None = None,
        probe: FileProbe | None = None,
    ) -> AchievementAnalysis:
        emap = self.eligibility.assess(cv, cv_text, None, document, probe)
        text = (
            ExtractionText.from_document(document)
            if document is not None
            else ExtractionText.from_plain_text(cv_text)
        )
        out = AchievementAnalysis(
            ineligible=[
                r.span for r in emap.located if r.span and r.state is EligibilityState.INELIGIBLE
            ],
            unread=[]
            if cv.is_complete
            else ["possibly a part of the document; little or no text was found in it"],
        )
        out.statements = _statements(cv, text, emap)
        entries: dict[str, list[DescribedStatement]] = {}
        for s in out.statements:
            if s.record_id and s.excluded not in {"NOT_ELIGIBLE", "TEMPLATE"}:
                entries.setdefault(s.record_id, []).append(s)
        out.described_entries = len(entries)
        usable = [s for s in out.statements if s.excluded is None]
        # Hidden text that could not be found in the extracted text may be any of the statements.
        doubt = any(r.span is None and r.state is EligibilityState.INELIGIBLE for r in emap.regions)
        out.decisions = [
            _activity(list(entries.values()), doubt),
            _outcome(usable, doubt),
            _contribution(usable, doubt),
            *_advice(usable),
        ]
        return out


# --------------------------------------------------------------------------------- statements
def _statements(
    cv: CVExtractionResult, text: ExtractionText, emap: EligibilityMap
) -> list[DescribedStatement]:
    hidden = [r for r in emap.located if r.state is EligibilityState.INELIGIBLE]
    visible = mask_text(text.text, hidden)
    out: list[DescribedStatement] = []
    seen: set[str] = set()
    for section in cv.profile.sections:
        for record, start, end in _pieces(cv, text, section):
            if len(out) >= MAX_STATEMENTS:
                return out
            shown = visible[start:end].replace("\n", " ")
            whole = TextSpan(start=start, end=end)
            region = emap.region_of(whole)
            excluded = None
            if region is not None or not shown.strip():
                known = region is None or region.state is EligibilityState.INELIGIBLE
                excluded = "NOT_ELIGIBLE" if known else "VISIBILITY_UNKNOWN"
            key = " ".join(re.findall(r"\w+", shown.casefold()))
            if excluded is None and key in seen:
                excluded = "REPEATED"
            seen.add(key)
            lead = len(shown) - len(shown.lstrip())
            reading = (
                Reading(_A.UNCLEAR, _C.UNCLEAR, OutcomeReading.UNCLEAR, reasons=[excluded])
                if excluded in {"NOT_ELIGIBLE", "VISIBILITY_UNKNOWN"}
                else read_statement(shown.strip(), start + lead)
            )
            if reading.unusable:
                excluded = "TEMPLATE"
            out.append(
                DescribedStatement(
                    span=whole,
                    record_id=record,
                    section=section.section_type.value,
                    activity=reading.activity,
                    contribution=reading.contribution,
                    outcome=reading.outcome,
                    action=reading.action,
                    object=reading.object,
                    outcome_at=reading.outcome_at,
                    quantities=reading.quantities,
                    reasons=reading.reasons,
                    excluded=excluded,
                )
            )
    return out


def _pieces(
    cv: CVExtractionResult, text: ExtractionText, section: CVSection
) -> list[tuple[str | None, int, int]]:
    """(record, start, end) of each statement of a section, headers and labels left out."""
    p = cv.profile
    jobs = [
        (r.record_id, min(s.start for s in spans), max(s.end for s in spans))
        for r in p.employment
        if r.section_id == section.section_id
        and (spans := [e.span for e in r.evidence if e.span is not None])
    ]
    projects = [
        (r.record_id, e.span.start, e.span.end)
        for r in p.projects
        for e in r.evidence
        if e.span and e.section_id == section.section_id
    ]
    if section.section_type not in _WORK | _ALSO and not jobs:
        return []
    lines = [
        ln
        for ln in text.lines_between(section.char_start, section.char_end)
        if not (section.evidence and ln.start == section.char_start) and ln.content
    ]
    marks = sorted([*jobs, *projects], key=lambda r: r[1])
    names = {r.record_id: r.name for r in p.projects}
    duties = {" ".join(d.split()) for r in p.projects for d in r.responsibilities}
    out: list[tuple[str | None, int, int]] = []
    open_: list[Line] = []
    owner: str | None = None

    def close() -> None:
        if open_:
            a, b = open_[0].content_start, open_[-1].end
            out.extend((owner, s, e) for s, e in clauses(text.text[a:b], a) if e - s > 3)
            open_.clear()

    for ln in lines:
        record = next((m for m in reversed(marks) if m[1] <= ln.start), None)
        header = record is not None and (
            ln.end <= record[2]
            if record[0] not in names
            else " ".join(ln.content.split()) not in duties
        )
        if header or _TECH_LABEL_RE.match(ln.content):
            close()
            continue
        if record is None and section.section_type in {
            CVSectionType.EDUCATION,
            CVSectionType.UNCLASSIFIED,
        }:
            continue
        if not (open_ and _continues(open_, ln)):
            close()
            if section.section_type is CVSectionType.EDUCATION and not ln.has_bullet:
                continue
        owner = record[0] if record is not None and section.section_type not in _ALSO else None
        open_.append(ln)
    close()
    return out


def _continues(before: Sequence[Line], line: Line) -> bool:
    """A line that the page width has broken off."""
    last = before[-1].stripped
    if line.has_bullet or last.endswith((".", "!", "?", ":")):
        return False
    first = line.content[:1]
    return first.islower() or last.endswith((",", "-", "&")) or (
        before[0].has_bullet and len(last) > 55
    )  # fmt: skip


# ----------------------------------------------------------------------------------- decisions
def _place(s: DescribedStatement, span: TextSpan | None = None) -> EvidenceReference:
    return EvidenceReference(source_id="cv", record_id=s.record_id, span=span or s.span)


def _places(items: Sequence[DescribedStatement]) -> list[EvidenceReference]:
    return [_place(s, s.object or s.action) for s in items[:_MAX_PLACES]]


def _activity(entries: list[list[DescribedStatement]], doubt: bool) -> RuleDecision:
    met: list[DescribedStatement] = []
    vague: list[DescribedStatement] = []
    waiting = 0
    for items in entries:
        usable = [s for s in items if s.excluded is None]
        good = [s for s in usable if s.activity is _A.CONCRETE]
        if good:
            met.append(good[0])
        elif (
            usable
            and not any(s.excluded == "VISIBILITY_UNKNOWN" for s in items)
            and all(s.activity is _A.VAGUE or s.contribution is _C.NONE for s in usable)
        ):
            vague.append(usable[0])
        else:
            waiting += 1  # not understood, repeated, or only about others
    n = len(entries)
    if n == 0:
        return RuleDecision(
            rule_id=ACTIVITY, state=RuleState.UNKNOWN, reason="No described work was found."
        )
    note = f"{len(met)} of {n} described entries name a concrete activity"
    if waiting or doubt:
        return RuleDecision(
            rule_id=ACTIVITY,
            state=RuleState.UNKNOWN,
            least=0.0 if doubt else len(met) / n,
            most=1.0 if doubt else (len(met) + waiting) / n,
            reason=f"{note}; {waiting} could not be decided.",
            evidence=_places(met),
            requires=["a statement that can be read safely"],
        )
    share = len(met) / n
    state = RuleState.MET if share == 1 else RuleState.UNMET if share == 0 else RuleState.MEASURED
    return RuleDecision(
        rule_id=ACTIVITY,
        state=state,
        share=share if state is RuleState.MEASURED else None,
        reason=f"{note}.",
        evidence=_places(met or vague),
        occurrences=len(vague),
    )


def _outcome(usable: list[DescribedStatement], doubt: bool) -> RuleDecision:
    found = [s for s in usable if s.is_own and s.outcome in _RESULT]
    if found and not doubt:
        return RuleDecision(
            rule_id=OUTCOME,
            state=RuleState.MET,
            reason="A result of the person's own work is stated. It is self-reported.",
            evidence=[_place(s, s.outcome_at) for s in found[:_MAX_PLACES]],
            occurrences=len(found),
        )
    # Never "not met": steady work such as care or driving has often no result to name.
    return RuleDecision(
        rule_id=OUTCOME,
        state=RuleState.UNKNOWN,
        reason="No result was recognised. Much good work has none to name, or it is confidential, "
        "so this is no fault.",
        requires=["a stated result, if there is one"],
    )


def _contribution(usable: list[DescribedStatement], doubt: bool) -> RuleDecision:
    own = [s for s in usable if s.is_own]
    if own and not doubt:
        return RuleDecision(
            rule_id=CONTRIBUTION,
            state=RuleState.MET,
            reason="The person's own part is clear in at least one statement. Help and shares of "
            "teamwork count.",
            evidence=_places(own),
            occurrences=len(own),
        )
    others = [s for s in usable if s.contribution in {_C.OTHERS, _C.NOT_DONE}]
    if others and len(others) == len(usable) and not doubt:
        return RuleDecision(
            rule_id=CONTRIBUTION,
            state=RuleState.UNMET,
            reason="The statements describe others, plans or presence, and no own activity.",
            evidence=_places(others),
        )
    return RuleDecision(
        rule_id=CONTRIBUTION,
        state=RuleState.UNKNOWN,
        reason="It is not clear which part was the person's own.",
        requires=["a statement about the own part"],
    )


def _advice(usable: list[DescribedStatement]) -> list[RuleDecision]:
    """Shown, never counted."""
    results = [s for s in usable if s.is_own and s.outcome in _RESULT]
    figures = [s for s in results if s.outcome is OutcomeReading.QUANTIFIED]
    claims = [s for s in usable if "CLAIM_WITHOUT_CONTENT" in s.reasons]
    numbers = [q for s in usable for q in s.quantities if q.result]
    none = RuleState.NOT_APPLICABLE
    return [
        RuleDecision(
            rule_id=FIGURE,
            state=RuleState.MET if figures else RuleState.UNMET if results else none,
            reason="A result has a figure."
            if figures
            else "No result has a figure. That is no fault."
            if results
            else "No result is stated.",
            evidence=[_place(s, s.outcome_at) for s in (figures or results)[:_MAX_PLACES]],
        ),
        RuleDecision(
            rule_id=NUMBER_KIND,
            state=RuleState.MET if numbers else none,
            reason="Dates, versions, identifiers and the like were left out."
            if numbers
            else "No figure is used as a result.",
        ),
        RuleDecision(
            rule_id=CLAIM,
            state=RuleState.UNMET if claims else RuleState.MET,
            reason="A claim of success names nothing that was done."
            if claims
            else "No claim without content was found.",
            evidence=[_place(s) for s in claims[:_MAX_PLACES]],
        ),
    ]
