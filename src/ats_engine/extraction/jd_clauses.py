"""Clause reader for job descriptions (extraction configuration 1.3.0, step 8.7A).

It keeps the statement reader (``jd_statements``) and replaces three of its decisions:

* **when**: a condition is found by the word that opens a subordinate clause or a restricting
  phrase ("whenever ...", "should you ...", "subject to ...", "for ... projects", "applicants who
  ... must"), not by a list of whole phrases. It counts only if a requirement is left outside it:
  "If you have Python, that is a plus" asks for Python. Whether it holds is never decided here;
* **how important**: headings are read by their words ("Extras", "Would be helpful"), a number is
  not a priority, and a sentence that contradicts its heading is reported;
* **which one**: the id of a requirement is made from what it says and not from its position, so
  that a stored ``applicability`` map cannot hit another requirement after the text has changed.

What looks like a condition and could not be read as one is reported as ambiguous in
``completeness``. Documentation: docs/EXTRACTION_RELIABILITY_V3.md.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from itertools import pairwise
from typing import Final

from ats_engine.domain.extraction import ExtractionStatus
from ats_engine.domain.job import (
    JDSection,
    PriorityBasis,
    RequirementCategory,
    RequirementPriority,
)
from ats_engine.extraction.education import find_qualification
from ats_engine.extraction.jd_extractor import (
    _ELLIPTIC_NOT_RE,
    _FIRM_RE,
    _FRESH_RE,
    _NEGATED_CUES,
    _OPTIONAL_CUES,
    J,
    P,
    _experience_bounds,
    _Reading,
    _Req,
    _Statement,
)
from ats_engine.extraction.jd_statements import (
    _CERT_NOUN,
    _DEGREE_RE,
    _HEAD_TRIM_RE,
    _JOINED,
    _NOT_KNOWN_RE,
    _NOT_WANTED_RE,
    _PLAIN,
    _PREFERRED_RE,
    _REQUIRED_RE,
    _WORD_RE,
    Condition,
    Group,
    Kind,
    R,
    StatementRequirementExtractor,
    _left_over,
    heading_kind,
)
from ats_engine.extraction.languages import LANGUAGE_RE
from ats_engine.extraction.text import NUMBER, ExtractionText, Line

# ----------------------------------------------------------------------------------- conditions
_SUBJECT: Final = r"(?:you|we|it|they|there|the|your|our|a|an|any|this|these|those|either|one)"
# Nouns that name a part of the work, not the job as a whole.
_WORK: Final = (
    r"(?:projects?|assignments?|engagements?|clients?|customers?|accounts?|contracts?|"
    r"placements?|"
    r"postings?|deployments?|sites?|shifts?|roles?|positions?|teams?|squads?|offices?|"
    r"branch(?:es)?|"
    r"regions?|markets?|territor(?:y|ies)|work|cases?|duties|days?|weeks?|months?|seasons?|"
    r"periods?|"
    r"visits?|trips?|travel|tasks?|plants?|clinics?|wards?|staff|locations?|events?|stores?|"
    r"shops?|"
    r"hospitals?|schools?|hotels?|warehouses?|factor(?:y|ies)|depots?)"
)
# Words that say that something may or may not be the case.
_NEED: Final = (
    r"(?:requir\w+|need(?:s|ed)?|necessary|applicable|appropriate|relevant|demand\w*|calls? for|"
    r"appl(?:y|ies)|permits?|allows?|possible|available|involv\w+|specif\w+|request\w*|assigned|"
    r"asks?|agreed|part of|expects?|wants?)"
)
_ON_DUTY: Final = (
    r"(?:working|assigned|deployed|posted|placed|seconded|travell?ing|covering|supporting|"
    r"visiting|"
    r"relocating|based|on[- ]call|on[- ]site|standing in|abroad)"
)
_PLACE_RE: Final = re.compile(
    r"\b(?:environments?|company|companies|teams?|culture|places?|workplace|office|roles?|"
    r"position|settings?|areas?|industry|organi[sz]ation|start-?up|firm)\s*$",
    re.I,
)
# What opens a condition wherever it stands in the statement.
_OPENER_RE: Final = re.compile(
    rf"\b(?:"
    r"(?P<sure>(?:only\s+)?unless|(?:only\s+)?whenever|wherever|as\s+and\s+when|"
    r"(?:provided|providing)\s+(?:that|you|we|it|the|your|our|an?|there)\b|"
    rf"assuming\s+(?:that\s+)?(?={_SUBJECT}\b|\w+\s+(?:is|are)\b)|"
    r"(?:as|so)\s+long\s+as|to\s+the\s+extent\s+(?:that|of)|insofar\s+as|"
    r"(?:only\s+)?in\s+case|in\s+the\s+event|on\s+(?:the\s+)?condition|"
    r"subject\s+to|(?:conditional|contingent|dependent)\s+(?:up)?on|"
    r"depending\s+on(?!\s+(?:your\s+)?(?:\w+\s+)?(?:experience|qualifications?|skills|"
    r"seniority))|"
    r"(?:up)?on\s+request|otherwise(?!\s+(?:optional|not|a\b|an\b|preferred|desirable|welcome|"
    r"nice))|"
    rf"(?<!what )(?<!why )(?<!how )should\s+(?={_SUBJECT}\b|\w+\s+(?:arise|need|require|ask|"
    rf"be)\b)|"
    rf"were\s+(?={_SUBJECT}\b[^.;,]{{0,60}}\sto\s))"
    r"|(?P<if>(?:only\s+|but\s+)?if)|(?P<when>(?:only\s+)?when)|(?P<where>(?:only\s+)?where)"
    r"|(?P<while>while)|(?P<once>once|as\s+soon\s+as)"
    r"|(?P<as>as)(?=\s+(?:required|needed|applicable|appropriate|necessary)\b)"
    r"|(?P<for>for)|(?P<only>only)|(?P<in>in|on|during|within|at|with)"
    r")\b",
    re.I,
)
_NOT_IF_RE: Final = re.compile(r"\s+(?:any|not|possible|so)\b", re.I)
# "for this role", "for all projects": no restriction.
_WHOLE_JOB_RE: Final = re.compile(
    r"\s+(?:this|the|our|your|all|every|any|each|a|an|its|their|both|us|me|you)\b", re.I
)
_FOR_WHOM_RE: Final = re.compile(
    r"\s+(?:(?:candidates|applicants|people|those|staff|employees|colleagues|anyone)\s+"
    r"(?:who|with|working|applying|based|in|on|assigned|joining|that|travelling)|"
    r"\w+s\s+(?:who|applying|assigned|joining|travelling))\b",
    re.I,
)
_FOR_PART_RE: Final = re.compile(
    rf"\s+(?:(?!(?:and|or|is|are|to|by)\b)[\w'/&-]+\s+){{0,4}}?{_WORK}\b", re.I
)
_SELECTS_RE: Final = re.compile(
    r"\s+(?:particular|certain|some|specific|selected|international|remote|on-?site|"
    r"client-facing|"
    r"individual|overseas|occasional)\b",
    re.I,
)
_MAKING_RE: Final = re.compile(
    r"\b(?:\w{3,}ing|build|design|develop|create|write|deliver|manage|provide|support|"
    r"responsible|"
    r"experience|background|track record|passion|years?)\b",
    re.I,
)
_ONLY_RE: Final = re.compile(
    r"\s+(?:(?:needed|required|necessary|relevant|applicable|applies|used|asked)\s+)?"
    r"(?:for|in|on|at|during|within|by|with)\s",
    re.I,
)
# "Applicants who will support the Milan office must ..."
_WHO_RE: Final = re.compile(
    r"\W*(?P<c>(?:applicants|candidates|people|staff|employees|colleagues|anyone|anybody|those|"
    r"everyone|whoever|team members|\w+(?:ers|ors|ists|ants|ees|ses))\s+"
    r"(?:who|that|with|based|working|applying|assigned|joining|covering|supporting|on|in)\b"
    r"[^.;:]{2,120}?),?\s+(?=(?:must|should|need|needs|will\s+(?:also\s+)?need|have\s+to|"
    r"has\s+to|"
    r"are\s+(?:required|expected)|is\s+(?:required|expected))\b)",
    re.I,
)
# "Night work may require X", "Some clients ask for X": the subject says when.
_DEMANDS_RE: Final = re.compile(
    rf"\W*(?P<c>(?!(?:if|when|whenever|where|once|should|as|for|in|on|at|while|unless|this|the|"
    rf"our|your|you|we|it|they|i|he|she|all|every|each|both|candidates|"
    rf"applicants|jobs?|roles?|positions?|posts?|work|(?:\w+\s+){{1,3}}(?:roles?|positions?|"
    rf"jobs?))\s)"
    rf"(?:[\w'/&-]+\s+){{0,4}}?{_WORK}(?:\s+(?:with|in|for|at|from|on)\s+[^,.;:]{{2,60}}?)?)\s+"
    rf"(?=(?:(?:may|might|can|could|will|would|do|does|sometimes|often|also|additionally|usually|"
    rf"occasionally|typically)\s+){{0,3}}(?:requires?|needs?|calls?\s+for|demands?|asks?\s+for|"
    rf"insists?\s+on|involves?)\s)",
    re.I,
)
_ENDS: Final = r"\s*(?:[.,;)]|$)"
# shortcut: a condition and the words that open it are looked for within this many characters, so
# that the time does not grow with the square of the length; raise it if real statements are longer.
_NEAR: Final = 400
_LEADS_RE: Final = re.compile(r"(?:^|[;:(\u2013\u2014]|\b(?:and|but|or|plus|then))[\s,*]*$", re.I)
_STOP_RE: Final = re.compile(r"[;:)]|\.(?!\w)|\s[\u2013\u2014]\s")
_COORDINATED_RE: Final = re.compile(r"\s*(?:(?:or|and)\b|[^,]{1,40},?\s+(?:or|and)\s+[^,]{1,60},)")
# Where the main clause starts if no comma marks it.
_MAIN_RE: Final = re.compile(
    r"\s+(?=(?:you|candidates|applicants|staff|we)\s+(?:must|need|will|should|have|are|require|"
    r"expect)\b|(?:a|an)\s+(?:valid|full|current|good)\b|(?:knowledge|experience|familiarity|"
    r"fluency|proficiency|command)\b)",
    re.I,
)
_TAIL_CUT_RE: Final = re.compile(
    r",\s+(?=(?:and|or|but|plus|as well as|is|are|would|will|we|you|candidates|please|preferably|"
    r"ideally)\b)",
    re.I,
)
_VERB_CUT_RE: Final = re.compile(r"\s+(?=(?:is|are|will be|would be|must|should)\s)", re.I)
# "... that is a plus", "... we would love to hear from you": nothing is asked for here.
_REMARK_RE: Final = re.compile(
    r"[\W_]*(?:(?:and|then|so|but)\s+)*(?:$|(?:it|that|this|we|i|us|you|great|nice|good|"
    r"even better|bonus|"
    r"ideal|perfect|please|apply|send|contact|call|join|talk|read|get in touch|"
    r"do not hesitate)\b)",
    re.I,
)
_PLAIN_ASK_RE: Final = re.compile(
    rf"\b(?:knowledge|proficien\w+|familiar\w*|ability|able|understanding|skills?|fluen\w+|"
    rf"clearance|"
    rf"passport|visa|willing\w*|{_CERT_NOUN})\b",
    re.I,
)
_LOOKS_CONDITIONAL_RE: Final = re.compile(
    r"\b(?:if|unless|whenever|when|wherever|subject to|depend(?:ing|ent)|contingent|"
    r"provided that|"
    rf"assuming|as long as|in case|in the event|should {_SUBJECT})\b",
    re.I,
)

# ------------------------------------------------------------------------------------- priority
_MORE_REQUIRED_RE: Final = re.compile(
    r"\b(?:(?:have|has) to|(?:you|they|will|would) (?:\w+ )?(?:also |then )need|"
    r"cannot be (?:missing|waived)|(?:cannot|can't|don't|do not) (?:do|work|manage) "
    r"without|(?:cannot|can't|do not|don't|no) compromis\w+|imperative|critical|obligatory|"
    r"only consider|we (?:insist on|ask for))\b",
    re.I,
)
_MORE_PREFERRED_RE: Final = re.compile(
    r"\b(?:head start|an edge|strengthens?|appreciated|(?:nice|good|great) touch|delighted|"
    r"(?:nice|welcome|useful|added|great) extras?|"
    r"(?:we )?would (?:love|like)|we'd (?:love|like)|if possible|(?:great|good|nice|helpful) if|"
    r"in your favou?r|(?:sets?|setting) you apart|stand out|no deal-?breakers?)\b",
    re.I,
)
_NO_MATTER_RE: Final = re.compile(
    r"\bof no (?:importance|relevance|interest)\b|\birrelevant\b|\b(?:does not|doesn't|do not|"
    r"don't) matter\b|"
    r"\bnot (?:something|anything|a thing) (?:that )?we (?:expect|require|need|ask|look)\b",
    re.I,
)
# "essential in our stores, otherwise optional": the first word is about the requirement.
_OTHERWISE_RE: Final = re.compile(r"[,;]\s*(?:otherwise|elsewhere)\b.*$", re.I)
_OWN_PART_RE: Final = re.compile(
    r"(?:you|we|candidates?|applicants?|it|there|with|a|an|the)\s", re.I
)

# "You bring two years of ...", "you should know ...", "at least three years of ...".
_BRINGS_RE: Final = re.compile(
    r"\beither (?:one )?(?:is|will be|would be) (?:fine|ok|okay|welcome|enough|sufficient)\b|"
    r"\b(?:you|candidates?|applicants?|who|anyone|colleague)\s+(?:\w+\s+){0,4}?(?:have|has|bring|"
    r"know|"
    r"knows|worked|used|comfortable)\b"
    rf"|\b(?:at least|minimum(?: of)?|no less than)\s+{NUMBER}\s+(?:years|months)\b",
    re.I,
)
# Joining words with one meaning, written with the same length.
_SAME_LINK: Final = (
    (re.compile(r"\bas well as\b|\btogether with\b|\bplus\b(?=\s)", re.I), "and"),
    (re.compile(r"\band\s?/\s?or\b", re.I), "or"),
)
_JOIN_RE: Final = re.compile(
    r"\s*(?:\([^()]{0,30}\)\s*)?[\s,(]*(?P<w>or|and|with|combined with)\b[\s\w'-]{0,24}", re.I
)

_ITEM_CUT_RE: Final = re.compile(r",\s+(?:and\s+|or\s+)?|\s+(?:and|or)\s+|;\s*", re.I)

# ------------------------------------------------------------------------------------ headings
_OFFER_HEAD_RE: Final = re.compile(
    r"\b(?:offer|offers|benefits|perks|salary|rewards?|package|promise|culture|for you)\b"
)
_LIKE_HEAD_RE: Final = re.compile(
    r"\b(?:extras?|bonus|plus(?:es)?|advantages?|additional|additions|beneficial|desirables?|"
    r"desired|"
    r"preferred|preferences?|helpful|useful|handy|could[- ]haves?|nice|ideally|welcome|apart|"
    r"stand out|"
    r"impress|shine|love|wish(?:es)?(?:[- ]?list)?|brownie|appreciated|favou?rable|even better|"
    r"great if|head start|edge)\b"
)
_NOT_HEAD_RE: Final = re.compile(r"\b(?:not|no|never)\b(?!-)")
_MUST_HEAD_RE: Final = re.compile(
    r"\b(?:musts?|must[- ]haves?|required|requires?|requirements?|essentials?|mandatory|minimum|"
    r"needs?|"
    r"needed|necessary|calls? for|non-negotiables?|deal-?breakers?)\b"
)
_SKILL_HEAD_RE: Final = re.compile(
    r"\b(?:toolbox|toolkit|skill ?set|profile|background|strengths|skills|expertise|you know|"
    r"you bring)\b"
)


_SAYS_IT_RE: Final = re.compile(
    r"(?<=\w)\s+(?:is|are|will be|would be)\s+(?:an?\s+)?(?:\w+ly\s+)?(?:required|needed|"
    r"necessary|essential|mandatory|a must|"
    r"must|preferred|desirable|welcome|optional|helpful|useful|appreciated|plus|bonus|"
    r"advantage)\b\s*[^:]*$",
    re.I,
)


def wording_kind(text: str) -> Kind | None:
    """What the words of a heading say about the list below it."""
    norm = " ".join(_HEAD_TRIM_RE.sub("", text.casefold().replace("\u2019", "'")).split())
    if not norm or len(norm.split()) > 9:
        return None
    if _OFFER_HEAD_RE.search(norm):
        return J.BENEFITS, None
    like, must, no = (r.search(norm) for r in (_LIKE_HEAD_RE, _MUST_HEAD_RE, _NOT_HEAD_RE))
    if "optional" in norm:
        return J.PREFERRED, P.OPTIONAL
    if like and must and not no:
        return J.SKILLS, None  # "Essential and desirable skills"
    if like:
        return J.PREFERRED, P.PREFERRED
    if must:
        return (J.SKILLS, P.NOT_REQUIRED) if no else (J.REQUIREMENTS, P.REQUIRED)
    return (J.SKILLS, None) if _SKILL_HEAD_RE.search(norm) else None


class ClauseRequirementExtractor(StatementRequirementExtractor):
    """``StatementRequirementExtractor`` with conditions, headings and ids read as above."""

    version = "3.0.0"
    _cues = (
        *StatementRequirementExtractor._cues, _MORE_REQUIRED_RE, _MORE_PREFERRED_RE, _NO_MATTER_RE,
    )  # fmt: skip
    _own_part = _OWN_PART_RE
    _edu_stop = re.compile(
        rf"{StatementRequirementExtractor._edu_stop.pattern}|"
        r"\s(?:or|and)\s(?=an?\s(?:[a-z][\w']*\s){0,2}(?:diploma|HND)\b)",
        re.I,
    )
    _item_before = StatementRequirementExtractor._item_before | {
        "to", "exposure", "knowledge", "on", "like", "including", "for", "than",
    }  # fmt: skip
    _employer = re.compile(
        rf"(?!\s*our (?:ideal|perfect|next|new|"
        rf"future)\b){StatementRequirementExtractor._employer.pattern}",
        re.I,
    )

    @classmethod
    def _wants(cls, clause: str) -> bool:
        return bool(
            StatementRequirementExtractor._wants(clause)
            or any(p.search(clause) for p in cls._cues)
            or _BRINGS_RE.search(clause)
        )

    # ------------------------------------------------------------------------------- headings
    def _label_kind(self, line: Line, label: str) -> Kind | None:
        if _OPENER_RE.match(label.strip()):
            return None  # "Subject to customer requirements: Azure"
        kind = heading_kind(label)
        if kind is None and len(label.split()) <= 5:
            at = line.text.find(label)
            if not self._skill_mentions(line, line.start + at, line.start + at + len(label)):
                kind = wording_kind(label)
        return kind

    def _heading_line(
        self, text: ExtractionText, line: Line, content: str, section: JDSection | None
    ) -> Kind | None:
        known = heading_kind(content)
        kind = super()._heading_line(text, line, content, section)
        if known is not None or (kind is not None and kind[0] not in {J.UNCLASSIFIED, J.SKILLS}):
            return kind
        after = text.lines[line.index + 1] if line.index + 1 < len(text.lines) else None
        if (
            after is None
            or content[-1] in ".;,!"
            or ":" in content[:-1]
            or not (after.has_bullet or content.endswith(":") or line.blank_before)
            or self._skill_mentions(line, line.start, line.end)
            or _SAYS_IT_RE.search(content)  # "A degree in accounting is required"
            or self._asks_for_something(content)
            or (content.endswith(":") and self._conditions(content[:-1], 0))
        ):
            return kind
        return wording_kind(content) or kind

    @staticmethod
    def _asks_for_something(content: str) -> bool:
        return bool(
            find_qualification(content)
            or _DEGREE_RE.search(content)
            or _experience_bounds(content)
            or LANGUAGE_RE.search(content)
        )

    # ------------------------------------------------------------------------------ statements
    def _statement(
        self,
        text: ExtractionText,
        line: Line,
        at: tuple[int, int],
        section: JDSection,
        out: _Reading,
        one_of: tuple[int, int] | None,
    ) -> None:
        clause = text.text[at[0] : at[1]]
        if clause.rstrip().endswith(":") and not line.has_bullet:
            body = clause.rstrip(" :")
            opened = _OPENER_RE.match(body.lstrip(" ,*"))
            if opened and self._opens(body, opened, len(body) - len(body.lstrip(" ,*"))):
                start = at[0] + len(clause) - len(clause.lstrip(" ,*"))
                out.standing = ((start, at[0] + len(body)), line.index)
                return
        if out.standing is not None:
            last = out.standing[1]
            goes_on = line.index in {last, last + 1} and (line.has_bullet or not line.blank_before)
            out.standing = (out.standing[0], line.index) if goes_on else None
        before = len(out.pending)
        super()._statement(text, line, at, section, out, one_of)
        own = [r for r, _ in out.pending[before:]]
        if own and out.statements and (out.statements[-1].start, out.statements[-1].end) == at:
            out.statements[-1].doubt = self._doubt(text.text, at, own, section)

    def _doubt(
        self, src: str, at: tuple[int, int], reqs: list[_Req], section: JDSection
    ) -> str | None:
        """Wording that a rule read, but that may mean something else."""
        read = {r.condition for r in reqs if r.condition}
        for m in _LOOKS_CONDITIONAL_RE.finditer(src, *at):
            if any(a <= m.start() < b for a, b in read) or _NOT_KNOWN_RE.search(src[max(at[0], m.start() - _NEAR) : m.start()]):  # fmt: skip
                continue
            inside = [r for r in reqs if r.start > m.start()]
            if len(inside) == len(reqs) and m.group().casefold() == "if":
                continue  # "It helps if you have used Prometheus"
            for r in reqs:
                r.uncertainty.append(
                    "the statement has words of a condition that were not resolved"
                )
            return f"'{m.group()}' may open a condition; it was not read as one"
        implied = {section.default_priority} & {P.REQUIRED, P.PREFERRED}
        for r in reqs:
            if implied and r.decided and r.decided[1] is PriorityBasis.LOCAL_CUE and (
                {r.decided[0]} | implied == {P.REQUIRED, P.PREFERRED}
            ):  # fmt: skip
                return (
                    f"the heading implies {section.default_priority}, the sentence {r.decided[0]}"
                )
        return None

    # ------------------------------------------------------------------------------ conditions
    def _conditions_at(
        self, text: ExtractionText, line: Line, at: tuple[int, int], out: _Reading
    ) -> list[Condition]:
        a, b = at
        clause = text.text[a:b]
        names = [m.start - a for m in self._skill_mentions(line, a, b)]
        found = []
        duty = out.sections and out.sections[-1].section_type is J.RESPONSIBILITIES
        for (s, e), scope in self._conditions(clause, 0, names):
            if duty and scope[1] <= s and re.match(r"(?:for|only)\b", clause[s:], re.I):
                continue  # what a duty is done for, not when it is asked for
            rest = clause[:s] + " | " + clause[e:]
            outside = any(not s <= n < e for n in names)
            if outside or self._asks(rest) or not _REMARK_RE.match(rest):
                found.append(((a + s, a + e), (a + scope[0], a + scope[1])))
        if out.standing is not None:
            found.append((out.standing[0], at))
        return found

    @staticmethod
    def _asks(rest: str) -> bool:
        """Is something asked for outside the condition?"""
        return bool(
            _PLAIN_ASK_RE.search(rest)
            or find_qualification(rest)
            or _DEGREE_RE.search(rest)
            or _experience_bounds(rest)
            or LANGUAGE_RE.search(rest)
            or re.search(r"\b(?:you|candidates|applicants|staff)\b.{0,20}\b(?:must|need|have to)\b", rest, re.I)
        )  # fmt: skip

    @staticmethod
    def _opens(clause: str, m: re.Match[str], offset: int = 0) -> bool:
        """Does the word at ``m`` open a condition?"""
        s, e = offset + m.start(), offset + m.end()
        before, after = clause[max(0, s - _NEAR) : s], clause[e : e + _NEAR]
        leads = _LEADS_RE.search(before) is not None
        kind = m.lastgroup
        if kind in {"sure", "as"}:
            return True
        if kind == "if":
            return not (
                _NOT_KNOWN_RE.search(before)
                or _NOT_IF_RE.match(after)
                or re.search(r"\b(?:as|even)\s*$", before, re.I)
            )
        need = re.match(rf"[^.;),]{{0,80}}?\b{_NEED}\b", after, re.I)
        rated = re.search(rf"\b(?:{_NEED}|mandatory|essential|preferred|must)\s*$", before, re.I)
        item = len(before.split()) <= 4 and not _MAKING_RE.search(before)
        if kind == "when":
            subject = re.match(rf"\s+(?:{_SUBJECT}\b|\w+\s+{_WORK}\b)", after, re.I)
            duty = re.match(rf"\s+(?:\w+ly\s+)?{_ON_DUTY}\b", after, re.I)
            return bool(leads or need or subject or duty) and not _NOT_KNOWN_RE.search(before)
        if kind == "where":
            part = re.match(rf"\s+(?:the\s+|a\s+|an\s+|your\s+)?(?:\w+\s+)?{_WORK}\b", after, re.I)
            if _PLACE_RE.search(before):
                return re.match(rf"\s+{_NEED}\s*$", after, re.I) is not None
            return bool(leads or need or part)
        if kind == "while":
            return re.match(rf"\s+{_ON_DUTY}\b", after, re.I) is not None
        if kind == "once":
            return re.match(r"\s+(?:a|an|per|every|or|in)\b", after, re.I) is None and (
                leads or before.rstrip().endswith((",", "(")) or "soon" in m.group()
            )
        if kind == "only":
            return not re.search(r"\bnot\s*$", before, re.I) and bool(_ONLY_RE.match(after))
        if _WHOLE_JOB_RE.match(after) and kind != "for":
            season = re.match(r"\s+(?:the|our)\s+(?:\w+\s+)?(?:months|season|period|weeks)\b", after, re.I)  # fmt: skip
            return m.group().casefold() == "during" and bool(leads or (item and season))
        if kind == "for":
            if _FOR_WHOM_RE.match(after):
                return True
            part = _FOR_PART_RE.match(after)
            if part is None or re.match(r"\s+(?:this|all|every|any|each|both|a|an)\b", after, re.I):
                return False
            if re.match(r"\s+(?:the|our|your)\s+(?:\w+\s+)?(?:role|position|job|team|work|company)\b", after, re.I):  # fmt: skip
                return False
            only = re.match(r"[^.;),]{0,60}\bonly\b", after, re.I)
            if leads or only or _SELECTS_RE.match(after):
                return True
            # "JavaScript for front-end projects", "SQL is needed for audit clients", but not "Plan
            # staff rotas for three clinics".
            return bool(rated or item) and not re.match(rf"\s+{NUMBER}\b", after, re.I)
        # in, on, during, within, at, with: in front of the statement, or "essential in our stores"
        part = _FOR_PART_RE.match(after)
        if rated and part and re.match(_ENDS, after[part.end() :]):
            return True
        return leads and part is not None and re.search("[,:]", after) is not None

    @classmethod
    def _conditions(
        cls, clause: str, offset: int, names: list[int] | None = None
    ) -> list[Condition]:
        """(span, scope): a leading condition governs what follows, a trailing one the item it
        stands behind, one in brackets the item in front of the bracket."""
        out: list[Condition] = []
        pos = 0
        if who := _WHO_RE.match(clause) or _DEMANDS_RE.match(clause):
            pos = who.end("c")
            rest = clause.find(";", pos)
            out.append((who.span("c"), (pos, rest if rest >= 0 else len(clause))))
        while m := _OPENER_RE.search(clause, pos):
            pos = m.end()
            if not cls._opens(clause, m):
                continue
            s, before = m.start(), clause[: m.start()]
            leads = _LEADS_RE.search(before[-_NEAR:]) is not None and not before.rstrip().endswith(
                "("
            )
            far = min(m.end() + _NEAR, len(clause))
            stop = _STOP_RE.search(clause, m.end(), far)
            end = stop.start() if stop else far
            if leads:
                end = cls._main_clause(clause, m.end(), end, names or [])
            else:
                cuts = [c.start() for c in _TAIL_CUT_RE.finditer(clause, m.end(), end)]
                cuts += [
                    k for n in names or [] if m.end() < n < end
                    and (k := clause.rfind(",", m.end(), n)) >= 0 and not clause[k + 1 : n].strip()
                ]  # fmt: skip
                if m.lastgroup in {"for", "as", "only"} or m.group().casefold() == "on request":
                    cuts += [c.start() for c in [_VERB_CUT_RE.search(clause, m.end(), end)] if c]
                    cuts += [k for k in [clause.find(",", m.end(), end)] if k >= 0]
                end = min([*cuts, end])
            end = s + len(clause[s:end].rstrip(" ,.("))
            if m.group().casefold() == "otherwise":
                end = m.end()
            if end <= m.start() + 2:
                continue
            if leads:
                rest = clause.find(";", end)
                scope = (end, rest if rest >= 0 else len(clause))
            else:
                marks = [
                    before.rfind(";"),
                    *(before.rfind(f", {w} ") for w in ("and", "or", "plus")),
                ]
                if before.rstrip().endswith("("):
                    marks += [before.rfind(","), before.rfind(" and "), before.rfind(" & ")]
                scope = (max(marks) + 1 if max(marks) > 0 else 0, s)
            out.append(((s, end), scope))
            pos = max(pos, end)
        return [
            ((offset + a, offset + b), (offset + c, offset + d)) for (a, b), (c, d) in sorted(out)
        ]

    @staticmethod
    def _main_clause(clause: str, start: int, stop: int, names: list[int]) -> int:
        """Where the condition in front of a main clause ends."""
        k = clause.find(",", start, stop)
        while k >= 0:
            if not _COORDINATED_RE.match(clause, k + 1):
                return k
            k = clause.find(",", k + 1, stop)
        if stop < len(clause) and clause[stop] != ".":
            return stop  # "For cloud projects: AWS"
        after = re.compile(r"\s*\S+\s+\S+").match(clause, start)
        m = _MAIN_RE.search(clause, after.end() if after else start, stop)
        if m:
            return m.start()
        return next((n for n in names if n > start), stop)

    def _parts(
        self, text: ExtractionText, line: Line, a: int, b: int, section: JDSection
    ) -> list[_Req]:
        # "Workday, should the client use it": the comma belongs to the condition.
        return super()._parts(text, line, a, a + len(text.text[a:b].rstrip(" ,(")), section)

    @staticmethod
    def _left_over(src: str, s: _Statement, own: list[_Req]) -> tuple[int, int] | None:
        found = _left_over(src, s, own)
        if found is not None or all(r.category is RequirementCategory.OTHER for r in own):
            return found
        # "a valid passport and fluent French": an item of a list that no requirement covers.
        spans = [(r.start, r.end) for r in own] + [r.condition for r in own if r.condition]
        pos = s.start
        for m in [*_ITEM_CUT_RE.finditer(src, s.start, s.end), None]:
            a, b = pos, m.start() if m else s.end
            pos = m.end() if m else b
            words = [
                w for w in _WORD_RE.findall(src[a:b]) if w.casefold() not in _PLAIN and len(w) > 3
            ]
            if words and len(words) <= 4 and not any(x < b and a < y for x, y in spans):
                a += len(src[a:b]) - len(src[a:b].lstrip())
                return a, a + len(src[a:b].rstrip(" ."))
        return None

    # ---------------------------------------------------------------------------------- groups
    def _groups(self, src: str, reqs: list[_Req]) -> list[Group]:
        for pattern, word in _SAME_LINK:
            src = pattern.sub(lambda m, w=word: w.ljust(len(m.group())), src)  # type: ignore[misc]
        chars = list(src)
        for x, y in pairwise(sorted((r for r in reqs if r.skill_id), key=lambda r: r.start)):
            if src[x.end : y.start].strip() == "(":  # "R (statistics)" explains, it lists nothing
                chars[x.end : y.start] = "." * (y.start - x.end)
        return super()._groups("".join(chars), reqs)

    @staticmethod
    def _alternatives(src: str, reqs: list[_Req], idx: list[int], out: list[Group]) -> None:
        """Also "a master's degree, or a bachelor's degree with two years of experience"."""
        items = sorted((i for i in idx if reqs[i].category in _JOINED), key=lambda i: reqs[i].start)
        runs: list[list[list[int]]] = []  # alternatives of a run, each with its parts
        for n, i in enumerate(items):
            gap = _JOIN_RE.fullmatch(src[reqs[items[n - 1]].end : reqs[i].start]) if n else None
            before = reqs[items[n - 1]]
            if gap is None or (before.seg, before.condition) != (reqs[i].seg, reqs[i].condition):
                runs.append([[i]])
            elif gap["w"].casefold() == "or":
                runs[-1].append([i])
            else:
                runs[-1][-1].append(i)
        for found in runs:
            if len(found) < 2:
                continue
            # "A degree and three years as X or Y": the choice is between the last two.
            last_two = len(found[0]) > 1 and len(found[-1]) == 1
            run = [found[0][-1:], *found[1:]] if last_two else found
            members: list[int] = []
            for part in run:
                if len(part) == 1:
                    members += part
                    continue
                out.append((R.ALL_OF, part, None, "asked for together", ExtractionStatus.CLEAR))
                members.append(-len(out))
            degree = any(reqs[i].category is RequirementCategory.EDUCATION for p in run for i in p)
            relation = R.ALTERNATIVE_QUALIFICATION if degree else R.ANY_OF
            out.append(
                (relation, members, 1, "alternatives joined by 'or'", ExtractionStatus.CLEAR)
            )

    # -------------------------------------------------------------------------------- priority
    @staticmethod
    def _cue(
        seg: str, default: tuple[RequirementPriority, str | None] | None
    ) -> tuple[RequirementPriority, PriorityBasis, str | None]:
        """As before, with more wording; a number alone gives no priority."""
        local = PriorityBasis.LOCAL_CUE
        seg = _OTHERWISE_RE.sub("", seg)
        if m := _FIRM_RE.search(seg):
            return P.REQUIRED, local, m.group()
        negated = (
            _NOT_WANTED_RE.search(seg)
            or _NO_MATTER_RE.search(seg)
            or _NEGATED_CUES.search(seg)
            or _ELLIPTIC_NOT_RE.search(seg)
        )
        req = pref = None
        if not negated and not _FRESH_RE.search(seg):
            req = _REQUIRED_RE.search(seg) or _MORE_REQUIRED_RE.search(seg)
        pref = _PREFERRED_RE.search(seg) or _MORE_PREFERRED_RE.search(seg)
        if req and pref:
            return P.AMBIGUOUS, local, f"{req.group()} / {pref.group()}"
        for m, priority in (
            (pref, P.PREFERRED), (_OPTIONAL_CUES.search(seg), P.OPTIONAL),
            (negated, P.NOT_REQUIRED), (req, P.REQUIRED),
        ):  # fmt: skip
            if m:
                return priority, local, m.group()
        if default is not None:
            return default[0], PriorityBasis.SECTION_HEADING, default[1]
        return P.UNSPECIFIED, PriorityBasis.DEFAULT, None

    # ------------------------------------------------------------------------------------- ids
    def _ids(self, text: ExtractionText, reqs: list[_Req]) -> list[str]:
        """The same statement keeps its id wherever it stands; another statement, or the same one
        under another condition, never gets it."""
        seen: Counter[str] = Counter()
        out = []
        for r in reqs:
            parts = [
                r.category.value, r.skill_id or "", text.text[r.start : r.end],
                text.text[r.clause[0] : r.clause[1]], self._words(text, r.condition) or "",
            ]  # fmt: skip
            key = "\x1f".join(" ".join(p.casefold().split()) for p in parts)
            digest = hashlib.sha256(key.encode()).hexdigest()[:12]
            seen[digest] += 1
            out.append(f"req-{digest}" + (f"-{seen[digest]}" if seen[digest] > 1 else ""))
        return out


__all__ = ["ClauseRequirementExtractor", "RequirementCategory", "wording_kind"]
