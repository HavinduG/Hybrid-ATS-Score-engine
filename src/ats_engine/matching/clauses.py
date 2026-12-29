"""Who does what with the named thing (matching policy 1.5.0, step 8.7A).

``interpretation.read_evidence`` looks for known openings of a sentence. This reader first divides
the sentence into clauses and then answers four questions for the clause of the named thing:

1. **subject**: the candidate ("I", "we", "three of us", an elliptic "Built ..."), somebody else, or
   the thing itself ("X was looked after by ...");
2. **polarity**: how many negations stand over it; two of them cancel each other ("hardly a day on
   which I did not write SQL");
3. **reality**: done, being learned, or only wished for;
4. **predicate**: doing, helping, receiving, dealing with people who do it, or lacking it.

It returns None when the structure does not answer them; the caller then uses the older rules. An
unknown subject with a finite verb is never the candidate. Word classes are closed and general; no
model, no network. Known limits: docs/EVIDENCE_INTERPRETATION_LIMITATIONS.md.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final

from ats_engine.domain.matching import EvidenceReading
from ats_engine.extraction.statements import _set

R = EvidenceReading
DOUBLE: Final = "double negation"
_REACH: Final = 400  # characters read on each side of the name

# ------------------------------------------------------------------------------ word classes
_SELF: Final = r"(?:i|we|i'm|i've|i'd|i'll|we've|we're|me|myself|us)"
_BASE_DO: Final = (
    "use write build make run manage maintain develop design create administer configure deploy "
    "operate prepare produce draft draw model program code script automate test debug analyse "
    "analyze query migrate install implement integrate support-desk post book invoice reconcile "
    "process enter record track plan-out schedule lead head own handle host package ship release "
    "monitor tune optimise optimize upgrade patch refactor review teach train-others present "
    "publish edit film cook serve sell negotiate order purchase file type format calculate "
    "forecast budget report document set put take keep do deliver apply employ work tidy clean "
    "convert translate turn move rebuild rewrite replace introduce launch organise organize "
    "coordinate oversee supervise solve fix repair restore extend wrote"
)
_IRREGULAR: Final = (
    "wrote written built made ran drew drawn did done set put took taken kept led taught sold "
    "found brought held rebuilt rewrote redrew oversaw overseen got-running cut wound spent laid "
    "dealt earned"
)
_NOT_DO: Final = _set(
    "received needed wanted hoped planned intended learned learnt studied attended watched heard "
    "listened read saw seen looked asked assisted helped supported contributed interested based "
    "employed exposed introduced involved skilled trained certified qualified experienced "
    "motivated dedicated focused limited lacked missed avoided hired recruited interviewed "
    "answered informed copied shadowed observed visited invited enrolled registered joined "
    "started stayed lived met required preferred advanced detailed varied related named called "
    "allowed supposed used-to born seasoned accomplished talked spoke shared commented mentioned "
    "noticed followed consulted reported-to supposed united limited"
)


def _forms(base: str) -> set[str]:
    out = set()
    for w in base.split():
        stem = w[:-1] if w.endswith("e") else w
        out |= {
            w,
            w + "s",
            w + "es",
            stem + "ed",
            stem + "ing",
            w + w[-1] + "ed",
            w + w[-1] + "ing",
        }
        if w.endswith("y"):
            out |= {w[:-1] + "ies", w[:-1] + "ied"}
    return out


_DO: Final = frozenset((_forms(_BASE_DO) | set(_IRREGULAR.split())) - _NOT_DO)
# "head", "book", "file", "order": a base form is a verb only behind "I", "to", "can" or in front.
_BASE: Final = frozenset(_BASE_DO.split()) - {"wrote"}
_BE_HAVE: Final = _set(
    "is are was were be been am has have had do does did will would can could may might must "
    "should isn't aren't wasn't weren't hasn't haven't hadn't don't doesn't didn't won't wouldn't "
    "can't couldn't cannot"
)
# Finite verbs of a clause about somebody or something else.
_OTHER_VERB: Final = (
    _BE_HAVE
    | _DO
    | _set(
        "come came comes go went goes need needs needed rely relies relied land landed lands know "
        "knows knew want wants wanted ask asks asked send sends sent give gives gave show shows "
        "showed pay pays paid arrive arrived belong belongs belonged stay stayed cross crossed "
        "sit sits sat lie lies rest rests look looked looks close closed closes use used uses"
    )
)
_FINITE: Final = frozenset(w for w in _OTHER_VERB if not w.endswith("ing"))
_VERB_FOLLOWS: Final = _BE_HAVE | _set("i we to and or who that which they people")

_PERSON: Final = (
    r"(?:colleagues?|teams?|groups?|departments?|contractors?|consultants?|analysts?|engineers?|"
    r"developers?|programmers?|specialists?|experts?|people|persons?|staff|employees?|managers?|"
    r"bosse?s?|accountants?|bookkeepers?|draughtsm[ae]n|designers?|administrators?|admins?|"
    r"vendors?|"
    r"suppliers?|clients?|customers?|compan(?:y|ies)|firms?|agenc(?:y|ies)|employers?|"
    r"freelancers?|interns?|trainees?|students?|users?|"
    r"candidates?|applicants?|consultanc(?:y|ies)|consulting|partners?|architects?|technicians?|"
    r"operators?|professionals?|talent|hires?)"
)
_POST: Final = r"(?:offices?|positions?|roles?|vacanc(?:y|ies)|jobs?)"

_NEGATION_RE: Final = re.compile(
    r"\b(?:not|never|no|without|neither|none|nobody|nothing|cannot|hardly|barely|seldom|rarely|"
    r"scarcely|(?<!to )zero|\w+n't|rare)\b"
)
# "Not only", "no longer", "without any help": no denial of the thing.
_NO_NEGATION_RE: Final = re.compile(
    r"\b(?:never|not once) (?:missed|failed|late|let down|lost)\b|"
    r"\bnot (?:only|just|merely|simply|least)\b|\bno (?:longer|doubt|problems?|fewer|less|matter|"
    r"later|"
    r"stranger)\b|\b(?:nobody|no one|none|no \w+) else (?:could|can|had|wanted|was|did|would)\b|"
    r"\bwithout (?:any |much |further )?(?:help|supervision|assistance|guidance|support|"
    r"errors?|delay|problems?|interruption|downtime|outages?|incidents?)\b|\bwhy not\b"
)
_LACK_RE: Final = re.compile(
    r"\b(?:lack(?:s|ed|ing)?|miss(?:es|ing)|avoid(?:s|ed|ing)?|stay(?:ed|ing)? (?:away|clear)|"
    r"kept (?:away|clear)|ste+r(?:ed|ing)? clear|(?:do|did|done|get by|got by|managed) without|"
    r"(?:ha(?:ve|s)|had) yet to|yet to|new (?:to|for) me|unknown to me|unfamiliar|a stranger to|"
    r"a gap|out of my (?:depth|field)|outside my|foreign to me|a mystery)\b"
)
_WISH_RE: Final = re.compile(
    r"\b(?:hop(?:e|es|ing)|plan(?:s|ning)? (?:to|on|for)|intend(?:ing|s)?|want(?:s|ing)?|"
    r"wish(?:es)?|aim(?:s|ing)?|"
    r"would (?:like|love|welcome|enjoy|be (?:happy|glad|keen)|have to|need to)|"
    r"(?:i|we)(?:'d| would) (?!(?:often|regularly|usually|always|say|spend|describe|call|"
    r"rate)\b)|"
    r"(?:keen|eager|ready|willing|happy|looking|open|prepared|excited|motivated|curious|"
    r"about) to|look(?:ing)? forward|(?:keen|set) on|interested in|interest in|will|going to|"
    r"consider(?:ing)?|thinking (?:of|about)|next (?:on|step|year|month|goal|autumn|spring|"
    r"summer|winter)|someday|one day|"
    r"to-do list|on my list|my (?:goal|dream|aim|ambition))\b"
)
# "will" and "about to" also open sentences on work in hand; "able to" does not wish.
_LEARN_RE: Final = re.compile(
    r"\b(?:learn(?:ing|t|ed)?|stud(?:y|ying|ied)|teach(?:ing)? myself|taught myself|"
    r"self-stud(?:y|ying)|"
    r"beginner|beginning|begun|just started|first steps?|getting (?:into|started|comfortable|"
    r"used|familiar|up to speed|to (?:know|grips))|"
    r"(?:find(?:ing)?|feel(?:ing)?) my way|(?:get(?:ting)?|wrap(?:ping)?) my head (?:a)?round|"
    r"explor(?:e|ing)|experiment(?:ing)?|practi[sc]ing|brushing up|picking up|getting to know|"
    r"reading up|working through|familiari[sz]ing|new to)\b"
)
_COURSE_RE: Final = re.compile(
    r"\b(?:courses?|coursework|class(?:es)?|lessons?|modules?|tutorials?|training|workshops?|"
    r"boot ?camp|"
    r"seminar series|mooc|curriculum|syllabus)\b"
)
_TEACHES_RE: Final = re.compile(
    r"\b(?:gave|give|giving|taught|teach|led|ran|held|deliver(?:ed)?|wrote|designed|developed|"
    r"prepared|created|organi[sz]ed)\b"
)
_HELP_RE: Final = re.compile(
    r"\b(?:help(?:ed|ing|s)?|assist(?:ed|ing|s)?|(?:lent|lend|gave|give|giving|"
    r"lending)\b.{0,40}\bhand|"
    r"support(?:ed|ing)? (?:the|a|an|our|my|senior|other|two|three)\b(?=.{0,40}\b"
    + _PERSON
    + r"\b)|contribut(?:ed|ing) to|filled in|pair of hands|"
    r"pitched in|stood in)\b"
)
_CONTACT_RE: Final = re.compile(
    r"\b(?:receiv(?:e|es|ed|ing)|got(?!.*\b(?:through|running|working|going|rid|up)\b)|read|saw|"
    r"seen|watched|heard|listened|sat in|sat (?:next|near|beside)|"
    r"attended|visited|commented|based .{0,30}\bon|rel(?:y|ied|ying) on|acted on|reach(?:ed|"
    r"es) (?:me|us)|"
    r"(?:took part|taken part|participated|joined|was present|sat) (?:in|"
    r"at)?\b.{0,40}\b(?:presentations?|"
    r"talks?|meetings?|demos?|events?|briefings?|conferences?|webinars?|discussions?)|"
    r"kept (?:informed|up to date)|informed|notified|copied|observed|"
    r"shadowed|been around|(?:know|known|heard|read) (?:of|about)|consulted|shown|sent|"
    r"(?:only )?(?:know|knew) .{0,20}from (?:talks|hearsay|books|colleagues|reading|afar)|"
    r"answered|(?:asked|begged|called) .{0,40}\bfor|talked|spoke|worked (?:for|near|next to|"
    r"beside|alongside|opposite))\b"
)
_PEOPLE_VERB_RE: Final = re.compile(
    r"\b(?:hir(?:ed|ing)|recruit(?:ed|ing|s)?|interview(?:ed|ing)|employ(?:ed|ing)|manag(?:ed|"
    r"ing)|"
    r"supervis(?:ed|ing)|onboard(?:ed|ing)|placed|sourc(?:ed|ing)|screen(?:ed|ing)|contract(?:ed|"
    r"ing)|"
    r"brought in|over(?:saw|seeing)|led|line-managed|appoint(?:ed|ing)|advertis(?:ed|ing)|"
    r"hand(?:ed|ing) over to|left)\b"
)
# Work named by a noun: "Day-to-day posting of ...", "Responsible for ...".
_ACTIVITY_RE: Final = re.compile(
    r"^(?:(?:full|sole|overall|daily|day-to-day|weekly|monthly|regular|complete|main|joint|"
    r"routine|"
    r"hands-on|ongoing|end-to-end|successful)\s+)*(?:responsib(?:le|ility) for|in charge of|"
    r"on call for|"
    r"accountable for|ownership of|owner of|author of|"
    r"(?!(?:training|learning|studying|understanding|reading|hearing|seeing|attending|evening|"
    r"morning|"
    r"during|being|having|interesting|helping|assisting|supporting|exploring|"
    r"making my)\b)\w{3,}ing\s+(?:of\s+)?\w+|"
    r"(?:administration|maintenance|management|development|implementation|configuration|"
    r"installation|migration|preparation|creation|production|design|operation|automation|"
    r"deployment|integration|optimi[sz]ation|reconciliation|analysis|set-?up|upkeep|roll-?out|"
    r"processing|build) of)\b"
)
# "Comfortable deploying with X", "Good command of X": the candidate about themselves.
_ABLE_RE: Final = re.compile(
    r"^(?:(?:very|highly|fully|quite|equally)\s+)?(?:comfortable|confident|proficient|skilled|"
    r"fluent|"
    r"able|capable|good|strong|solid|excellent|sound|expert|experienced|well-versed|at home|"
    r"used to|accustomed|familiar)\b"
)
_KNOWS_RE: Final = re.compile(
    r"\b(?:i|we) (?:\w+ly )?(?:know|knew|can|am (?:good|fluent|at home|used to))\b"
)
# Showing or using what somebody else has made is contact with it, not making it.
_PASSES_ON_RE: Final = re.compile(
    r"\b(?:present|forward|shar|show|distribut|circulat|explain|discuss|review|check|approv|sign|"
    r"us|read|summari[sz]|interpret|start)(?:e?d|e|t|ped|wed|ned|s)?\b"
)
_LEADING_RE: Final = re.compile(
    r"^(?:as|in|on|at|for|with|within|during|after|before|since|over|from|together|under|"
    r"throughout|alongside|until|between|besides|apart|every|each|when)\b[^,\u00a7]*,\s*"
)
_MINE_RE: Final = re.compile(
    r"\bmy (?:own )?(?:\w+ ){0,2}?(?:job|work|task|tasks|dut(?:y|ies)|responsibilit(?:y|ies)|day|"
    r"week|time|"
    r"role|trade|living|career|bread and butter|doing|hands|area|(?:main |everyday |"
    r"daily )?tool)\b"
)

# --------------------------------------------------------------------------------- structure
_CLAUSE_RE: Final = re.compile(
    r"(?P<hard>[;:?!]|\s[\u2013\u2014-]\s|(?:,\s*)?\b(?:but|whereas|although|though|however|"
    r"while|because)\b"
    r"|,\s*(?:and\s+|or\s+|so\s+)?(?=(?:i|we|my|our|the|he|she|they|never|not|without|no|then)\b)"
    r"|\band\s+(?=(?:i|we|he|she|they)\s))"
    r"|(?P<rel>(?:,\s*)?\b(?:(?:in|on|with|for|of|by) (?:which|whom)|who|whose|which|that|where|"
    r"when|until)\b)"
    r"|(?P<bare>(?<=[a-z0-9\u00a7])\s+(?=(?:i|we)\s+(?!am\b)\w))"
)
_WORD_RE: Final = re.compile(r"[a-z\u00a7][a-z'\u2019-]*|\d+")
_LEAD_SKIP: Final = _set(
    "also then now currently recently later previously still often regularly mainly mostly partly "
    "personally successfully independently together with and so far today since for the last years "
    "year months weeks every day monday"
)
# Buying, asking for or approving something is not using it ("Requested SQL extracts").
_TRANSACTION: Final = _set(
    "requested ordered bought purchased sold approved commissioned briefed funded sponsored "
    "financed "
    "licensed procured outsourced negotiated marketed promoted advertised recommended"
)
_WITH_IT_RE: Final = re.compile(
    r"(?<!\bwritten )(?<!\bbuilt )(?<!\bmade )(?<!\bdeveloped )(?<!\bbased )\b(?:in|with|using|"
    r"through|via|on)$"
)
# Verbs that make or run the thing they are said about.
_MAKES_RE: Final = re.compile(
    r"\b(?:buil[dt]|wr(?:o|i)te|written|develop|creat|design|maintain|implement|deploy|deliver|"
    r"launch|"
    r"set up|program|cod(?:e|ing)|r[au]n|operat|migrat|rebuil|rewr|refactor|automat|extend|"
    r"support|own)"
)
_ROLE_RE: Final = re.compile(
    r"^(?:one of (?:the |only )?\w+|sole|only|lead|main|named|first|appointed|the)\b.{0,30}\b"
    r"(?:administrators?|admins?|contacts?|owners?|maintainers?|developers?|engineers?|users?|"
    r"people)\b"
    r".{0,20}\b(?:for|of|with|using|behind)$"
)
# The thing is only what the work was about or came from: "Checked the quantities against X
# drawings", "Wrote the press release for our X product", "Used the figures from the X report".
_ASIDE_RE: Final = re.compile(
    r"\b(?:against|about|between|beside|near|(?<!way )around|regarding|"
    r"concerning)\s+(?:[\w'-]+\s+){0,3}$"
)
_ABOUT_TEXT_RE: Final = re.compile(
    r"\b(?:press releases?|handbooks?|brochures?|leaflets?|articles?|newsletters?|flyers?|"
    r"posters?|"
    r"invitations?|minutes|contracts?|licen[cs]es?|invoices?|tenders?|travel|catering|adverts?|"
    r"advertisements?|job ads?|biograph(?:y|ies)|news|subtitles?)\s+(?:for|of|on|to|from|with)\s+"
    r"(?:[\w'-]+\s+){0,3}$"
)
_FROM_OUTPUT_RE: Final = re.compile(
    r"\W*(?:[\w-]+\s+)?(?:reports?|charts?|dashboards?|summar(?:y|ies)|extracts?|exports?|"
    r"drawings?|"
    r"files?|slides|figures|lists?|models?)\b"
)
_MOVES_DATA_RE: Final = re.compile(
    r"\b(?:migrat|mov|convert|extract|pull|import|export|load|port|switch|creat|generat|buil|"
    r"automat)"
)
_SUPERVISED_RE: Final = re.compile(
    r"\bunder (?:the |close |direct |constant )*(?:supervision|guidance|instruction|direction)\b"
)
_BUILT_IN_RE: Final = re.compile(
    r"\b(?:is|are|was|were|been) (?:\w+ly )?(?:\w+ed|built|written|made|done|drawn|kept|run) "
    r"(?:in|with|using|on)$"
)
_BY_ME_RE: Final = re.compile(r"\bby (?:me|myself|my (?:own )?hands?)\b")
_HANDS_ON: Final = r"(?:left|handed|passed|gave|delegated|outsourced|transferred)"
_DONE_BY_RE: Final = re.compile(r"\W*(?:[\w-]+\s+){0,2}(?:\w+ed|made|done) by\b")
_HANDED_RE: Final = re.compile(
    r"\W*(?:[\w-]+\s+){0,2}(?:\w+ed|built|made|written|drawn|done)\s+by\b|"
    r"\W*(?:\w+\s+)?(?:part|side|work)\s+to\b|\W*to\b(?=.{0,60}$)"
)
_ADVERB_RE: Final = re.compile(r"^(?:\w+ly|also|then|now|still|often|later|first|and|together)$")


@dataclass(frozen=True, slots=True)
class _Clause:
    kind: str  # "main", "hard", "rel", "bare"
    marker: str
    text: str  # the name is written as "§"


def _divide(sentence: str) -> list[_Clause]:
    out: list[_Clause] = []
    kind, marker, pos = "main", "", 0
    for m in _CLAUSE_RE.finditer(sentence):
        if m.lastgroup == "bare" and not sentence[pos : m.start()].strip():
            continue
        head = sentence[pos : m.start()].split()
        if m.lastgroup == "bare" and head and _is_time(head):
            continue  # "Since four years I do ...": the subject follows an adverbial
        out.append(_Clause(kind, marker, sentence[pos : m.start()].strip(" ,")))
        kind, marker, pos = str(m.lastgroup), m.group().strip(" ,"), m.end()
    out.append(_Clause(kind, marker, sentence[pos:].strip(" ,")))
    return [c for c in out if c.text]


def _is_time(words: list[str]) -> bool:
    if words == ["§"]:
        return True  # "React I did not yet use": the object stands in front
    return words[0] in {
        "since", "for", "during", "every", "in", "at", "over", "from", "after", "before", "as",
        "there", "here", "today", "so", "together", "with", "currently", "until", "last", "on",
        "now", "then", "also", "next", "previously", "recently",
    } and "§" not in words  # fmt: skip


def _subject(clause: str) -> str:  # noqa: PLR0911, PLR0912 - one return per kind of opening
    """ "self", "other", "thing" (the name stands in the subject) or "none" (no finite verb)."""
    words = _WORD_RE.findall(_LEADING_RE.sub("", clause))
    if not words:
        return "none"
    head = words[:]
    while head and _ADVERB_RE.match(head[0]):
        head.pop(0)
    if not head:
        return "none"
    first = head[0]
    at = head.index("§") if "§" in head else len(head)
    if first.endswith("ing") and any(w in _BE_HAVE for w in head[at:]):
        return "thing"  # "drawing in X was not among my tasks"
    if _ACTIVITY_RE.match(clause):
        return "none"
    if first in {"he", "she", "they", "it", "someone", "somebody", "others", "nobody"}:
        return "other"
    if first.endswith("ing"):
        return "none" if _ACTIVITY_RE.match(" ".join(head)) else "self"
    if _ABLE_RE.match(" ".join(head)):
        return "self"
    if (
        first in _BASE
        and head[1:2]
        and head[1] not in {"up", "and", "out", "over", "§"}
        and any(w in _FINITE - _BASE for w in head[1:at])
    ):
        return "other"  # "Head office looked after ..."
    if first in _DO or (first.endswith("ed") and len(first) > 4) or first in _BE_HAVE - {"will"}:
        return "self"  # "Built ...", "Was allowed to ..."
    if first in _set(
        "got gave saw lent sat read heard went took met knew helped stood chose began grew won "
        "sent sought spent swapped fell drove threw brought"
    ):
        return "self"
    verb = next(
        (
            i
            for i, w in enumerate(words)
            if i
            and w in _FINITE
            # "eighty X hosts": behind the name inside a phrase it is a noun
            and not (i > 1 and words[i - 1] == "§" and w not in _BE_HAVE)
            and (
                w not in _BASE
                or words[i - 1] in _VERB_FOLLOWS
                or (words[i - 1].endswith("s") and i > 1)
            )
        ),
        None,
    )
    own = next((i for i, w in enumerate(words) if re.fullmatch(_SELF, w)), None)
    if verb is not None and re.search(_BY_ME_RE, clause.partition("§")[0]):
        return "self"
    if own is not None and (verb is None or own < verb or words[own] in {"i", "we"}):
        return "self"  # also "my colleague and I", "three of us"
    if verb is None:
        return "none"
    if "§" in words[:verb]:
        return "thing"
    lead = " ".join(words[:verb])
    if _MINE_RE.search(lead) and not re.search(rf"\b{_PERSON}\b", lead):
        return "self"
    return "other"


def _does(text: str) -> str | None:
    """A verb of doing in the words between the subject and the name."""
    words = _WORD_RE.findall(text)
    for i, w in enumerate(words):
        if (
            w in _BASE
            and i
            and words[i - 1] not in _VERB_FOLLOWS
            and not words[i - 1].endswith("ly")
        ):
            continue
        if w in _DO or (w.endswith("ed") and len(w) > 4 and w not in _NOT_DO):
            return str(w)
    return None


def _agent(after: str) -> tuple[bool, str] | None:
    """ "... was looked after by the platform group": (is it the candidate, who)."""
    m = re.search(r"\b(?:by|to|from|with)\s+((?:[\w'&-]+\s*){1,4})", after)
    if m is None:
        return None
    return re.match(r"(?:me|myself|us)\b|my own\b", m[1]) is not None, str(m[1]).strip()


def read_clauses(  # noqa: PLR0911, PLR0912, PLR0915 - one return per answer, in the order of the questions
    text: str, start: int, end: int
) -> tuple[EvidenceReading, str] | None:
    """The reading of ``text[start:end]`` and the words that decide it, or None."""
    lo = max(start - _REACH, *(text.rfind(c, 0, start) + 1 for c in ".\n\u2022"), 0)
    stops = [i for c in "\n" if (i := text.find(c, end)) >= 0]
    dot = re.compile(r"\.(?=\s|$)").search(text, end)
    hi = min([*stops, len(text), end + _REACH, *([dot.start()] if dot else [])])
    sentence = f"{text[lo:start]} \u00a7 {text[end:hi]}".casefold().replace("\u2019", "'")
    sentence = _NO_NEGATION_RE.sub(lambda m: "_" * len(m.group()), sentence).strip(" \t-*")
    clauses = _divide(" ".join(sentence.split()))
    k = next((i for i, c in enumerate(clauses) if "\u00a7" in c.text), None)
    if k is None:
        return None
    here = clauses[k]
    if here.text == "\u00a7" and k + 1 < len(clauses) and clauses[k + 1].kind in {"hard", "bare"}:
        # "Docker? Never tried it", "Python: have never used it"
        if clauses[k + 1].marker not in {"?", ":"} and clauses[k + 1].kind == "hard":
            return None
        here = _Clause(here.kind, here.marker, f"\u00a7 {clauses[k + 1].text}")
        clauses[k : k + 2] = [here]
    then = clauses[k + 1] if k + 1 < len(clauses) else None
    opens = re.match(r"(?:(?:with|in|of|for|about) )?\u00a7", here.text) is not None
    if opens and then and re.match(r"(?:i|we)\b", then.text) and (
        _subject(here.text) == "none" and not then.marker
    ):  # fmt: skip
        # "X, on the other hand, I have never opened"
        clauses[k : k + 2] = [here := _Clause(here.kind, here.marker, f"{here.text} {then.text}")]
    before, _, after = (p.strip() for p in here.text.partition("\u00a7"))
    m = re.match(r"[\s,(-]*(no|nope|none|not yet|yes)\s*(?:,|$)", after)
    if m and not before.rpartition(",")[2]:
        return (R.OWN_STATEMENT if m[1] == "yes" else R.DENIED), m[1]
    follows = clauses[k + 1] if k + 1 < len(clauses) else None
    outer = clauses[k - 1] if k else None
    subject = _subject(here.text)
    if here.marker in {"who", "whose", "for whom", "with whom"}:
        subject = "other"
    if re.search(r"\b(?:exposure|introduction|glimpse|taste)\b", before):
        return None  # how much that was is a question of level, read during extraction

    if here.marker in {"that", "which"} and outer is not None and (
        re.search(rf"\b{_PERSON}$", outer.text) or _PEOPLE_VERB_RE.search(outer.text)
    ):  # fmt: skip
        subject = "other"  # "Managed a team that developed ...", "Oversaw the bureau that runs ..."

    # -------------------------------------------------------------------------- polarity
    fronted = not before or subject == "thing" or before in {"with", "in", "of", "for", "about"}
    scope = before if not fronted else here.text
    if fronted and subject == "none":
        scope = f"{before} {after.partition(',')[0]}"  # "X daily, Y never"
    negations = _NEGATION_RE.findall(scope)
    nested = here.kind == "rel" and outer is not None
    if nested and outer is not None and here.marker not in {"when", "until"}:
        negations += _NEGATION_RE.findall(outer.text)
    if subject in {"thing", "other"} and follows and re.match(r"(?:i|we)\b", follows.text) and (
        follows.kind != "hard"
    ):  # fmt: skip
        negations += _NEGATION_RE.findall(follows.text)  # "a tool I have not worked with"
    if not fronted and re.search(r"\bis rare\b", after):
        negations.append("rare")
    if not fronted and negations and re.search(r"\bwithout (?:my|me|us|our)\b", after):
        negations.append("without me")
    lacks = _LACK_RE.search(scope)
    odd = (len(negations) + bool(lacks and not (negations and "do without" in lacks.group()))) % 2
    if lacks and lacks.group() in {"do without", "done without", "did without"}:
        odd = len(negations) % 2  # "without" is already counted
    denied = " ".join([*negations, *([lacks.group()] if lacks else [])])
    mine = re.search(rf"\b(?:{_SELF}|my|our)\b", sentence)
    if negations and re.search(r"\bthan (?:i|me|we)\b", sentence):
        return R.OWN_STATEMENT, "than i"
    if odd:
        if subject == "other" and not re.search(rf"\b(?:{_SELF}|my)\b", here.text):
            return R.OTHERS_WORK, "somebody else"
        return R.DENIED, denied
    rest = re.split(r"[;:]", sentence.partition("\u00a7")[2])[0]
    if re.search(
        r"\b(?:apart|aside) from$|\bexcept(?: for)?$|\bother than$|\ball but$", before
    ) and (re.search(r"\b(?:every|everything|all|any)\b", rest)):
        return R.DENIED, "except"
    if re.search(r"\byears? (?:of|with|in)$", before) and re.search(
        r"\bbehind me\b|\bi have\b", rest
    ):
        return R.OWN_PRACTICE, "years"
    if subject in {"thing", "other"} and _BY_ME_RE.search(rest):
        return R.OWN_PRACTICE, "by me"
    if len(negations) >= 2:
        return (R.OWN_PRACTICE, f"{DOUBLE}: {denied}") if mine else None

    # --------------------------------------------------------------------------- reality
    if subject in {"self", "none", "thing"} or re.search(
        r"\bmy (?:\w+ )?(?:aim|goal|plan|dream|wish|ambition|hope)\b", before
    ):  # fmt: skip
        whole = here.text if fronted else before
        relative = f" {follows.text}" if follows and fronted and follows.kind != "hard" else ""
        near = whole + relative
        if (m := _LACK_RE.search(near)) and not negations and not lacks:
            return R.DENIED, m.group()
        if m := _WISH_RE.search(near):
            return R.PLANNED, m.group()
        course = _COURSE_RE.search(near) or re.match(
            r"(?:[\w-]+ ){0,2}(?:courses?|class|training|lessons|tutorials?|videos)\b", after
        )
        if course and not _TEACHES_RE.search(near):
            return R.TRAINING, course.group()
        if (m := _LEARN_RE.search(near)) and not re.search(r"\b(?:students|pupils|others)\b", near):
            return R.LEARNING, m.group()

    # ------------------------------------------------------------------------- predicate
    zone = after if fronted else before
    if follows is not None and follows.kind in {"bare", "rel"} and subject != "self":
        # "the dashboards I built", "something I put together in X" (the name on either side)
        by_me = re.match(r"(?:i|we)\b", follows.text) is not None
        if by_me and (m := _CONTACT_RE.search(follows.text)):
            return R.PASSIVE_EXPOSURE, str(m.group())
        if by_me and subject == "other" and _PASSES_ON_RE.search(follows.text):
            return R.OTHERS_WORK, "made by somebody else"
        if by_me and (verb := _does(follows.text)):
            return R.OWN_PRACTICE, f"i {verb}"
    if (
        subject in {"thing", "other"}
        and (rest := f"{after} ; {follows.text if follows and follows.kind == 'hard' else ''}")
        and re.search(r"[,;].*\b(?:them|it|this|that)\b", rest)
        and _MINE_RE.search(rest)
    ):
        return R.OWN_PRACTICE, "my job"
    if (
        nested
        and outer is not None
        and subject == "other"
        and (m := _HELP_RE.search(f"{outer.text} {here.marker} {here.text}"))
    ):
        return R.ASSISTED, m.group()
    if subject == "thing":
        if m := re.match(
            r"(?:is|was) my (?:\w+ )?(?:language|strength|skill|speciali?ty|forte)\b", after
        ):
            return R.OWN_STATEMENT, m.group()  # a claim about oneself, not a described use
        if re.match(
            r"(?:\w+ ){0,3}?(?:is|was|are|has been|have been|remains|became) my\b(?! (?:former |"
            r"old )?" + _PERSON + r"\b)",
            after,
        ):
            return R.OWN_PRACTICE, "my own"
        if _MINE_RE.search(after) and not re.search(rf"\b{_PERSON}\b", after):
            return R.OWN_PRACTICE, "my work"
        if m := _CONTACT_RE.search(after):
            return R.PASSIVE_EXPOSURE, m.group()
        if agent := _agent(after):
            return (R.OWN_PRACTICE if agent[0] else R.OTHERS_WORK), agent[1]
        return R.OTHERS_WORK, "not the candidate's own work"
    if re.search(
        r"\b(?:all|each|both|mostly|everything) \w+(?:ed|en|ne|pt) (?:in|with|using)$", before
    ):
        return R.OWN_PRACTICE, "all of it done there"  # an entry about the candidate's own tasks
    if subject == "other" and not _agent(after) and _BUILT_IN_RE.search(before):
        return None  # "The reports were built in X": nobody else is named; the place decides
    if subject == "other" or here.marker in {"who", "whose"}:
        one = outer is not None and re.search(rf"\b{_SELF}\b.{{0,25}}\b(?:one|person)$", outer.text)
        return (R.OWN_PRACTICE, "the one who") if one else (R.OTHERS_WORK, "somebody else")
    if nested and outer is not None and here.marker in {"that", "which"} and not re.search(
        rf"\b{_SELF}\b", here.text
    ) and not _MAKES_RE.search(outer.text):  # fmt: skip
        return R.OTHERS_WORK, "a thing somebody else runs"
    if m := _ASIDE_RE.search(f"{before} ") or _ABOUT_TEXT_RE.search(f"{before} "):
        return R.PASSIVE_EXPOSURE, m.group().strip()
    if (
        re.search(r"\bfrom (?:[\w'-]+ ){0,2}$", f"{before} ")
        and _FROM_OUTPUT_RE.match(after)
        and not _MOVES_DATA_RE.search(before)
    ):
        return R.PASSIVE_EXPOSURE, "from it"
    if re.match(
        rf"\W*(?:[\w-]+ ){{0,2}}(?:from|of) (?:the|our|an?|other) (?:\w+ )?{_PERSON}\b", after
    ):
        return R.OTHERS_WORK, "made by somebody else"
    if fronted and (m := re.search(r"\bi have (?:\w+ ){0,3}?(?:experience|years)\b", after)):
        return R.OWN_PRACTICE, m.group()
    if (
        follows is not None
        and follows.kind == "rel"
        and _subject(follows.text) == "other"
        and _does(follows.text)
        and (m := _PASSES_ON_RE.match(before))
    ):
        return R.OTHERS_WORK, m.group()  # "Presented X charts that our agency had made"
    if subject == "none":
        m = (
            _ACTIVITY_RE.match(before)
            or _ROLE_RE.match(before)
            # "Systems engineer in charge of eighty X hosts"
            or re.match(
                r"(?!(?:the|a|an|our|my|their|with|for|to)\b)(?:[\w-]+ ){1,4}(?:in charge of|"
                r"responsible for|"
                r"looking after|on call for)\b",
                before,
            )
        )
        return (R.OWN_PRACTICE, m.group()) if m else None
    if (m := re.search(rf"\b{_HANDS_ON}\b[^,;]*$", before)) and re.search(r"\bto\b", after):
        return R.OTHERS_WORK, m.group()
    if m := _HELP_RE.search(zone) or _SUPERVISED_RE.search(here.text):
        return R.ASSISTED, m.group()
    handled = re.search(rf"\b(?:others?|{_PERSON})\b.{{0,20}}\b(?:ha[sd]|have)\b", before)
    agent = _agent(after)
    if handled or re.match(
        r"\W*(?:[\w-]+\s+){0,2}(?:\w+ed|built|made|written|drawn|done|run|"
        r"kept)\s+(?:in\s+\w+\s+)?by\b(?!\s+(?:me|myself|hand)\b)",
        after,
    ) or (agent and not agent[0] and re.search(rf"\b{_PERSON}\b", agent[1]) and re.match(
        _HANDED_RE if re.match(rf"{_HANDS_ON}\b", before) else _DONE_BY_RE, after
    )):  # fmt: skip
        return R.OTHERS_WORK, agent[1] if agent else "others"
    if re.match(rf"\W*(?:[\w-]+\s+)?{_PERSON}\b", after) and not re.search(
        r"\bas (?:an? |the )?(?:[\w-]+ ){0,2}$|^(?:\w+ )?$", f"{before} "
    ):  # fmt: skip
        return R.OTHERS_WORK, "people who work with it"
    if (first := next(iter(_WORD_RE.findall(zone)), "")) in _TRANSACTION and not (
        _WITH_IT_RE.search(before)
    ):  # fmt: skip
        return R.OTHERS_WORK, first
    people = re.match(rf"\W*(?:[\w-]+\s+)?(?:{_PERSON}|{_POST})\b", after) or re.search(
        rf"\b{_PERSON}\s+(?:(?:responsible |hired )?for|in charge of|with|in|using|who)\b", before
    )
    if people and _PEOPLE_VERB_RE.search(before):
        return R.OTHERS_WORK, people.group().strip()
    if m := re.match(
        r"(?:\w+ly )?(?:regarded|known|considered|seen|recogni[sz]ed|valued) (?:as|for)\b", zone
    ):
        return R.OWN_STATEMENT, m.group()
    contact = _CONTACT_RE.search(zone)
    verb = _does(zone)
    # "Answered questions by querying the warehouse with SQL": the nearer verb decides.
    nearer = re.search(r"\b(?:by|and|then) (?:\w+ly )?(\w+)\b(?!.*\b(?:by|and|then)\b)", before)
    if nearer and (nearer[1] in _DO or nearer[1].endswith("ed")) and nearer[1] not in _NOT_DO:
        contact = None
    if contact and (verb is None or contact.start() <= zone.find(verb)):
        got_going = re.search(r"\bgot\b.{0,30}\b(?:running|working|going)\b", before + " " + after)
        if got_going:
            return R.OWN_PRACTICE, "got running"
        return R.PASSIVE_EXPOSURE, contact.group()
    if verb is not None:
        return R.OWN_PRACTICE, verb
    if _KNOWS_RE.search(zone) or _ABLE_RE.match(zone):
        return R.OWN_STATEMENT, zone[:40]
    return None
