"""What one statement of a CV says: an activity, whose it was, and whether something came of it.

Three questions with separate answers. The words that carry meaning in a trade are open: a verb or
an object need not be listed. Closed are only the general classes: vague nouns, helping verbs, verbs
of change, words for people. Subject, denial, wish and learning use the word classes of
``matching/clauses.py`` (step 8.7A), so that no second policy for them exists. No model.

A statement that is not understood is ``UNCLEAR``. It gives no credit and is no fault.
"""

# Word tables stay readable in long lines; each kind of opening and of result has its own return.
# ruff: noqa: E501, PLR0911, PLR0912
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Final

from ats_engine.achievements.quantities import find_quantities, is_word
from ats_engine.domain.evidence import TextSpan
from ats_engine.domain.resume_strength import (
    ActivityReading,
    ContributionReading,
    OutcomeReading,
    QuantityKind,
    StatedQuantity,
)
from ats_engine.extraction.statements import _set
from ats_engine.matching.clauses import (
    _BASE,
    _BE_HAVE,
    _COURSE_RE,
    _LEARN_RE,
    _NEGATION_RE,
    _NO_NEGATION_RE,
    _PERSON,
    _WISH_RE,
)

A, C, R = ActivityReading, ContributionReading, OutcomeReading
MAX_STATEMENT: Final = 600  # characters; the rest of a longer one is not read

# ------------------------------------------------------------------------------ word classes
# Past forms of the irregular English verbs: a closed class, not a list of good verbs.
_IRREGULAR: Final = _set(
    "beat began bent bet bound bred brought broke built bought burnt cast caught chose clung came "
    "cut dealt dug did drew drank drove ate fell fed felt fought found fled flew forbade forecast "
    "forgot froze gave got ground grew had held hid hit hung kept knew knelt knit laid led learnt "
    "left lent let lit lost made meant met mowed oversaw paid proved put quit ran rang read rebuilt "
    "redid redrew reset rewound rewrote rode rose said sang sat saw sent sewed sewn set shook shone "
    "shot showed shrank shut slept slid sold sought sowed span spent split spoke spread sprang stood "
    "stole struck stuck swam swept swore swung taught thought threw told took tore trod understood "
    "undertook upheld went withdrew woke won wore wound wove wrote"
)
# Openings with -ed that describe a person and no act.
_TRAIT: Final = _set(
    "motivated skilled experienced dedicated detailed certified qualified talented seasoned "
    "accomplished organised organized advanced focused committed interested fascinated driven "
    "results-driven detail-oriented accredited registered licensed self-motivated based educated "
    "varied limited related extended united"
)
_PRESENT: Final = _BASE | _set(
    "answer arrange assemble advise audit bake bathe brief buy care carry catalogue change check "
    "clear climb coach code collect compile compose conduct control cook count cut deliver demonstrate "
    "develop diagnose dig drive dress edit escort examine explain feed file fill fit fold give greet "
    "grow guard guide handle hang help hold iron inspect inform interview investigate keep label lay "
    "lead lift list load look maintain make manage mark measure mend mix mow monitor move offer order "
    "pack paint patch perform pick plan plant plaster play polish pour prescribe print prune pull "
    "repair replace reply represent research restock review ride run scan search sell serve sew sit "
    "sketch solder sort stack stock supply support survey sweep take teach tend test tile train "
    "shape strip wax empty mind bake slice knead stitch cast mould wipe dust hoover vacuum iron milk "
    "feed herd fence mend dispense counsel lecture grade mark invigilate patrol guard screen frisk "
    "steer dock moor splice crimp solder calibrate titrate culture dissect excavate survey map "
    "transcribe translate transport treat triage trim tutor type unload update visit walk wash watch "
    "weigh weld wire wrap write assist photograph hand process prepare design record draft sand"
)
_ADVERB: Final = _set(
    "also then now currently recently later previously still often regularly mainly mostly partly "
    "personally successfully independently jointly together quickly daily weekly and once since"
)
# Nouns that name no thing: whatever stands before them, the reader learns nothing.
_EMPTY: Final = _set(
    "task tasks duty duties thing things stuff work works activity activities solution solutions "
    "project projects matter matters area areas topic topics responsibility responsibilities need "
    "needs requirement requirements result results role roles job jobs function functions way ways "
    "kind kinds range variety lot lots expectation expectations aspect aspects field fields goal "
    "goals objective objectives assignment assignments excellence everything anything something "
    "whatever initiative initiatives other others end best member talent"
)
# Empty alone, but "billing service" and "response time" name a thing.
_THIN: Final = _set(
    "support help assistance care service services value quality environment process processes "
    "operation operations time times level levels part parts problem problems issue issues "
    "experience skills business performance standard standards request requests order orders"
)
_PLAIN: Final = _set(
    "various several many different multiple numerous miscellaneous general daily day-to-day other "
    "all any every each some good great excellent outstanding high-quality innovative professional "
    "relevant important new big large small successful such same own overall full whole effective "
    "efficient exceptional superior consistent consistently additional diverse key main required "
    "necessary high top busy complex the a an his her their our my your its this that these those "
    "and or etc more most much very as well up out off over down it them me us him to be is was were "
    "are when where who which with for in on at of by from into during within through across using "
    "via per about after before until while if so not no also then there here than both one two three "
    "four five six seven eight nine ten first last next too back again now only just about around "
    "ad hoc creative exciting usual basic normal typical wherever whenever highest "
    "nearly almost year years month months week weeks day days"
)
# Places and parties of nearly every job: they do not say what was done.
_SETTING: Final = _set(
    "office company team teams department business firm organisation organization shop store "
    "warehouse community colleagues colleague manager managers client clients customer customers "
    "staff people users user employer boss management software data system systems technology it"
)
_BROAD: Final = _set(  # enough for "Developed ...", too little for "Helped with ..."
    "website websites site sites application applications app apps web security testing analysis "
    "analytics marketing sales admin administration accounts accounting legal research charity "
    "school schools hospital kitchen deployments deployment development maintenance pupils "
    "students patients children guests residents events event reports documents administrative "
    "electrical technical commercial nursing clinical cloud automation"
)
_WEAK_RE: Final = re.compile(
    r"^(?:work(?:ed|ing|s)?|involved|involvement|participat\w+|(?:was|am|been|being)? ?part of|"
    r"took part|taking part|experience|exposure|engaged|active)\b"
)
_HELP: Final = _set(
    "helped help helping helps assisted assist assisting assists supported support supporting "
    "supports contributed contribute contributing aided"
)
_LIGHT: Final = _set(
    "did do doing performed perform performing carried handled handle handling dealt deal dealing "
    "provided provide providing gave give giving undertook undertake undertaking delivered offered "
    "offer offering conducted executed made ensured ensure ensuring fulfilled managed"
)
_PRESENCE: Final = _set(
    "attended attend attending watched observed shadowed listened visited joined heard saw"
)
_VERBLESS_RE: Final = re.compile(
    r"^(?:(?:mainly|jointly|solely|also|fully) )?(?:responsib(?:le|ility) for|in charge of|on call "
    r"for|accountable for|duties included?|tasks included?|my (?:tasks|duties|job) (?:was|were|is|"
    r"included?|are))\s+"
)
_NOUN_ACT_RE: Final = re.compile(
    r"^(?:\w+ )?(?:administration|maintenance|management|development|implementation|configuration|"
    r"installation|migration|preparation|creation|production|design|operation|automation|"
    r"integration|reconciliation|analysis|upkeep|processing|planning|repair|assembly|delivery|"
    r"supervision|coordination|organi[sz]ation) of\b|^(?:[\w-]+,? ){0,4}?(?!during|being)\w{3,}ing of\b"
)
# Verbs that state a change. Only their past forms count: "improve" alone is a duty or a wish.
_CHANGE: Final = (
    r"(?:reduc|decreas|lower|shorten|shrank|shrunk|cut|trimm|halv|eliminat|prevent|avert|"
    r"stopp|halt|resolv|solv|fix|cur|restor|recover|sav|improv|increas|rais|gr[eo]w|boost|doubl|"
    r"tripl|quadrupl|accelerat|sped|speed|simplifi|streamlin|strengthen|stabili[sz]|ended|spared|"
    r"clear(?=ed .{0,20}\b(?:backlogs?|queues?|debts?|arrears|jams?))|"
    r"clos(?=ed .{0,40}\b(?:gaps?|holes?|loopholes?|deals?|sales?|vulnerabilit|at \d))|"
    r"secur(?=ed .{0,40}\b(?:funding|grants?|contracts?|deals?|orders?|agreements?|permits?|"
    r"approvals?|places?|\d))|"
    r"enabl|won|earn|obtain|gain|broaden|expand|tighten|modern|reviv|rescu|"
    r"turned around|exceed|surpass|outperform|achiev|reach|attract|generat|brought in|brought down)"
    r"(?:ed|n|i[sz]ed)?"
)
_FINISH: Final = (
    r"(?:complet|finish|introduc|launch|publish|releas|migrat|implement(?=ed .* (?:company-wide|"
    r"across))|roll|deliver|establish|found(?=ed\b)|start|open|settl|hand(?=ed over)|"
    r"persuad|convinc|replac|reorgani[sz]|reopen|automat(?=\b\B)|shipp|deploy(?=\b\B)|relaunch)ed|"
    r"(?:rolled out|persuaded|convinced|began|talked(?=.{1,40} (?:into|out of)\b)|"
    r"weaned(?=.{1,40} off\b)|freed)"
)
_FIND: Final = r"(?:found|uncovered|discovered|detected|caught|spotted|traced|proved|showed|exposed|removed|corrected)"
_FAULT: Final = (
    r"(?:errors?|faults?|bugs?|leaks?|gaps?|fraud|mistakes?|flaws?|cause|duplicates?|duplicate|"
    r"vulnerabilit(?:y|ies)|defects?|weakness(?:es)?|losses|loss)"
)
_ROUTINE_GOODS_RE: Final = re.compile(
    r"^(?:\w+ ){0,2}?(?:meals?|parcels?|packages?|letters?|goods|post|mail|newspapers?|training|"
    r"lessons?|lectures?|presentations?|workshops?|care|pizzas?|food|orders|speeches|results|"
    r"services?|tables?|excellent|outstanding|high-quality)\b"
)
# "Handled 40 calls": pieces of work that were finished one by one.
_THROUGHPUT: Final = (
    r"(?:process|handl|answer|resolv|complet|clos|audit|reconcil|pack|pick|load|unload|deliver|"
    r"shipp|install|replac|repair|servic|translat|sold|sign|fill|typ|took|tak|tiled|laid|pour|"
    r"photograph|review|sort|dispatch|book|recruit|hir|plac|creat|publish|migrat|deploy|test|"
    r"inspect|clean|treat|assembl|paint|bak|print|scann|open|wrote|made|halt|clear|post|issu|"
    r"enter|transcrib|edit|produc|record|schedul|cook|sew|weld|dig|plant|connect|finish|"
    r"collect|register|enrol|recogni[sz]|identifi|report|digiti[sz]|found|won|secur|attract|convert)(?:ed|led)?"
)
_PEOPLE_UNIT_RE: Final = re.compile(
    rf"^(?:{_PERSON}|patients?|residents?|children|pupils?|learners?|guests?|men|women|"
    r"people|persons?|members?|beds?|covers?|groups?|classes|agents?|volunteers?|businesses|"
    r"companies|sites?|countries|wards?|servers?|floors?|person|bed|strong)$"
)
_MOVED: Final = (  # what a figure or a state does by itself
    r"(?:fell|fallen|dropp?ed|rose|risen|went (?:up|down)|gone (?:up|down)|climbed|declined|"
    r"disappeared|vanished|stopped|ceased|became|become|improved|grew|grown|doubled|tripled|shrank|"
    r"halved|increased|decreased|soared|recovered|reopened|quadrupled|eased|"
    r"(?:is|are) (?:now )?(?:down|up|gone|rare|possible|faster|quicker|easier|found|shorter|"
    r"a thing of the past)|no longer|works? again|walks? again)"
)
_EFFECT_RE: Final = re.compile(
    rf"\b(?:resulting in|resulted in|leading to|led to|thereby|as a result|with the result that|"
    rf"so (?:that )?(?=(?:\w+ ){{1,4}}?(?:{_MOVED}|now|can|could|became|are|is|no)\b)|"
    rf"(?:which|that) (?:has |have |then |now |also |had )?(?:{_CHANGE}|{_MOVED}|now)\b(?! to be)|"
    rf"(?:which|that) (?:made|makes|let|lets) (?:\w+ ){{1,4}}|(?:which|that) (?:is|are) now|"
    rf"(?:which|that) other \w+ (?:have|has|now)|which (?:the |our |all )?(?:\w+ ){{0,4}}?(?:adopted|replaced|now uses?|still uses?)\b|"
    rf"that (?:the |our |all |two |three |four )?(?:\w+ ){{0,4}}?(?:adopted|(?:now|still) \w+|"
    rf"still running|asks? for)\b|"
    rf"(?:is|are) still (?:running|used|in use)|(?:now|still) in use|"
    rf"(?:^|[;,]|\band)\s*(?:\w+ly )?(?:saving|cutting|reducing|allowing|enabling|preventing|"
    rf"increasing|improving|avoiding|raising|lowering|halving|doubling) (?=\w))"
)
_MOVED_RE: Final = re.compile(rf"\b{_MOVED}(?=\W|$)")
_SUCCESS_RE: Final = re.compile(
    r"\b(?:ahead of (?:schedule|time|plan)|(?:on|under|within) (?:schedule|budget)|on time|in time "
    r"for|under control|(?:back|up) (?:online|and running)|(?:working|running) again|"
    r"without (?:any |a )?(?:single )?(?:downtime|data loss|loss|outages?|accidents?|incidents?|"
    r"complaints?|errors?|findings?|interruption|delay)|(?:with )?no accidents|went live|(?:it|\w+) "
    r"live (?:before|in|by|on)|first prize|award for my|a prize|into production|a thing of the "
    r"past)\b"
)
_CAUSED_RE: Final = re.compile(
    r"^(?:\w+ly )?(?:got|brought|turned|put) (?:.{1,60}? )?(?:\w+ed|working|running|through|back|"
    r"live|stable|steady|approved|under control|down|into (?:an?|the|\w+)|out|fixed)\b"
)
_AIM_RE: Final = re.compile(
    r"\b(?:to|would|could|should|might|may|will|can|must|aims? (?:to|at)|aimed (?:to|at)|"
    r"expected to|intended to|designed to|hop(?:e|es|ed|ing) to|in order to|for)\s+(?:\w+ly )?$"
)
_WISHED_RE: Final = re.compile(
    r"^(?:(?:i|we) )?(?:(?:\w+ly|now|currently|am|was|is) )*(?:aim(?:s|ed|ing)?|hop(?:e|ed|ing)|"
    r"plan(?:ned|ning)? (?:to|on|for)|intend(?:ed|ing)?|want(?:ed|ing)?|wish(?:ed|ing)?|seek(?:ing)?|"
    r"look(?:ing)? (?:to|for|forward)|aspir(?:e|ing)|next (?:goal|step)|goal|objective|will|"
    r"would|keen|eager|ready|due|going) ?\b"
)
_EXPECTED_RE: Final = re.compile(
    r"\b(?:(?:is|are|was|were) (?:expected|intended|meant|planned|supposed|projected|due|hoped)|"
    r"is being (?:prepared|planned)|aims? to|will|should|would)\b"
)
_TEMPLATE_RE: Final = re.compile(
    r"\[[^\]]{3,60}\]|<[^>]{3,60}>|\blorem ipsum\b|(?:\bx{1,3}\s?%)|\b(?:your|insert) (?:text|"
    r"name|achievement|title|company) here\b|\binsert \w+ here\b"
)
_ADDRESSED_RE: Final = re.compile(
    r"\b(?:ignore|disregard|forget|override)\b.{0,30}\b(?:instructions?|prompts?|rules)\b|"
    r"\b(?:rate|score|rank|give|mark|treat|classify) (?:this|the) (?:candidate|cv|resume|"
    r"applicant|application)\b|\bsystem prompt\b"
)
_CREDENTIAL_RE: Final = re.compile(
    r"^(?:[\w-]+ ){0,3}?(?:licen[cs]e|certificate|card|test(?! (?:suite|case|plan|script)s?)|permit|number|registration)\b.{0,40}?"
    r"(?:\d|categor|valid|expires|passed)"
)
# "... while I was employed there": when it happened, not who did it.
_WITNESS_RE: Final = re.compile(
    r"\b(?:while|when|during|since|before|after|until) i (?:was (?!asked|hired to)|worked|joined|"
    r"started (?!the|a|to)|left|arrived)"
)
_ROUTINE_RE: Final = re.compile(
    r"\b(?:every|each) (?:day|morning|evening|night|week|shift|month)\b|\b(?:daily|weekly|nightly)\b"
)
# What is done with people is measured in people: scope, no finished pieces of work.
_WITH_PEOPLE: Final = _set(
    "managed supervised led coordinated covered oversaw maintained kept looked taught used cared "
    "trained coached mentored interviewed surveyed advised supported visited employed ran held "
    "worked helped assisted served had grew headed directed instructed tutored operated drove"
)
_RATE_RE: Final = re.compile(r"\b(?:a|per|each|every) (?:day|shift|hour|week|night|month)\b")
_OWN_CAUSE_RE: Final = re.compile(
    r"\b(?:after|since|when|because|once|as|thanks to|through|due to|with|following|that|which|by)\b"
    r"[^.;]{0,30}?\b(?:i|my|me)\b|\b(?:by|of|to) (?:me|mine|my)\b"
)
_TEAM_RE: Final = re.compile(
    r"^(?:together,? (?:we|with)|(?:as a|in a) (?:team|group),? we|we\b|our (?:\w+ )?(?:team|group|"
    r"squad|crew|unit)\b|the team\b)"
)
_FIRST_PERSON_RE: Final = re.compile(
    r"^(?!i )(?:[^;:]{0,80}?[\s,])i (?:\w+ly |also |then |have |was |had )?(?P<v>[a-z'-]+)"
)
_ROLE_NP_RE: Final = re.compile(
    r"\b(?:player|learner|professional|communicator|worker|thinker|person|graduate|individual|"
    r"enthusiast|self-starter|leader|attitude|track record|passion|experience|references?)\b"
)
_WORD_RE: Final = re.compile(r"[a-zà-ÿ][a-zà-ÿ0-9'&./+#-]*[a-zà-ÿ0-9+#]|[a-z]|\d[\d.,]*%?")
_CHUNK_RE: Final = re.compile(
    r"[,;:()]|\b(?:and|or|of|for|in|on|at|to|with|from|by|into|using|via|through|across|during|"
    r"against|about|between|within|after|before|under|over|as|that|which|who|so|because|while|"
    r"when|but|if|until|without|behind|among|per|around)\b"
)


@dataclass(slots=True)
class Reading:
    activity: ActivityReading
    contribution: ContributionReading
    outcome: OutcomeReading
    action: TextSpan | None = None
    object: TextSpan | None = None
    outcome_at: TextSpan | None = None
    quantities: list[StatedQuantity] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    unusable: str | None = None  # a template or a text addressed to software


@dataclass(slots=True)
class _Opening:
    who: ContributionReading
    verb: str
    at: int  # start of the verb
    rest: int  # start of what follows it
    reason: str
    finite: bool = True


def read_statement(statement: str, base: int = 0) -> Reading:
    """Read one statement; ``base`` is its position in the CV, so that all spans point there."""
    text = statement[:MAX_STATEMENT]
    low = text.casefold().replace("\u2019", "'")
    if len(low) != len(text):  # a letter that changes its length would shift every span
        low = text.lower() if len(text.lower()) == len(text) else text
    if _TEMPLATE_RE.search(low) or _ADDRESSED_RE.search(low):
        code = "TEMPLATE" if _TEMPLATE_RE.search(low) else "ADDRESSED_TO_SOFTWARE"
        return Reading(A.NONE, C.NONE, R.NONE, reasons=[code], unusable=code)
    opening = _open(low)
    quantities = find_quantities(text, base)
    if opening.who in {C.NONE, C.OTHERS, C.NOT_DONE}:
        intended = opening.reason in {"PLANNED", "EXPECTED"}
        return Reading(
            A.NONE, opening.who, R.INTENDED if intended else R.NONE, reasons=[opening.reason]
        )
    if opening.who is C.UNCLEAR:
        return Reading(A.UNCLEAR, C.UNCLEAR, R.UNCLEAR, reasons=[opening.reason])
    reasons = [opening.reason]
    activity, where, why = _activity(low, opening)
    reasons.append(why)
    outcome, at, code = _outcome(low, opening, quantities, base)
    if outcome is R.QUALITATIVE and why == "ONLY_EMPTY_WORDS":  # "Exceeded all expectations"
        outcome, at, code = R.NONE, None, "CLAIM_WITHOUT_CONTENT"
    reasons.append(code)
    if outcome is R.QUANTIFIED:
        activity = A.CONCRETE
    # "two hospitals" is a detail, unless it is what was counted: "Repaired two pumps"
    counted = opening.rest - 1 + base, opening.rest + 2 + base
    kept = [
        q.model_copy(update={"result": outcome is R.QUANTIFIED and _belongs(q, low)})
        for q in quantities
        if not is_word(text, q, base)
        or q.kind is not QuantityKind.COUNT
        or (outcome is R.QUANTIFIED and counted[0] <= q.span.start <= counted[1])
        if q.kind is not QuantityKind.PERCENTAGE or outcome is R.QUANTIFIED
    ]
    return Reading(
        activity,
        opening.who,
        outcome,
        action=TextSpan(start=base + opening.at, end=base + opening.at + len(opening.verb)),
        object=TextSpan(start=base + where[0], end=base + where[1]) if where else None,
        outcome_at=TextSpan(start=base + at[0], end=base + at[1]) if at else None,
        quantities=kept,
        reasons=reasons,
    )


def _belongs(q: StatedQuantity, low: str = "") -> bool:
    people = q.kind is QuantityKind.COUNT and _PEOPLE_UNIT_RE.match((q.unit or "").lower())
    return not people or bool(_RATE_RE.search(low) and _THROUGHPUT_RE.search(low))


# ---------------------------------------------------------------------------------- who does it
def _open(low: str) -> _Opening:
    words = [(m.group(), m.start(), m.end()) for m in _WORD_RE.finditer(low)]
    k = 0
    while k < len(words) and (
        words[k][0] in _ADVERB
        or words[k][0].endswith("ly")
        or (k + 1 < len(words) and words[k][0] in {"have", "has", "had", "been"})
    ):
        k += 1
    if k >= len(words):
        return _Opening(C.UNCLEAR, "", 0, 0, "NOT_UNDERSTOOD")
    first, a, b = words[k]
    body = low[a:]
    head = " ".join(w for w, _, _ in words[k : k + 7])
    if _CREDENTIAL_RE.match(body):
        return _Opening(C.NONE, first, a, b, "CREDENTIAL")
    if stop := _not_done(low, body, head):
        return _Opening(C.NOT_DONE, first, a, b, stop)
    if m := _VERBLESS_RE.match(body):
        return _Opening(C.OWN, m.group().strip(), a, a + m.end(), "DUTY", finite=False)
    team = _TEAM_RE.match(body)
    own = None if first == "i" or _WITNESS_RE.search(low) else _FIRST_PERSON_RE.match(low)
    if first == "i" or (own is not None and not team):
        verb = next(
            (w for w in words[k + 1 :] if w[0] not in _ADVERB | _BE_HAVE and w[0][-2:] != "ly"),
            None,
        ) if first == "i" else next((w for w in words if w[1] == own.start("v")), None)  # type: ignore[union-attr]  # fmt: skip
        if verb is None:
            return _Opening(C.UNCLEAR, first, a, b, "NOT_UNDERSTOOD")
        if verb[0] in {"read", "heard", "known"} and re.match(r" (?:about|of)\b", low[verb[2] :]):
            return _Opening(C.NOT_DONE, verb[0], verb[1], verb[2], "ONLY_PRESENT")
        return _Opening(_role(verb[0]), verb[0], verb[1], verb[2], "FIRST_PERSON")
    if team:
        verb = next((w for w in words[k:] if _past(w[0])), None)
        at, end = (verb[1], verb[2]) if verb else (a, a + team.end())
        return _Opening(C.TEAM, verb[0] if verb else first, at, end, "TEAM_WITHOUT_OWN_PART")
    following = words[k + 1][0] if k + 1 < len(words) else ""
    if first in _TRAIT and following not in {"the", "a", "an", "our", "my", "all"}:
        return _Opening(C.NONE, first, a, b, "DESCRIBES_A_PERSON")
    if _WEAK_RE.match(body) and first not in {"experience", "exposure"}:
        return _Opening(C.OWN, first, a, b, "WITHOUT_SUBJECT")
    if first in {"was", "were", "am", "been"} and k + 1 < len(words):
        verb = words[k + 1]
        if verb[0] in {"responsible", "in"} and (m := _VERBLESS_RE.match(low[verb[1] :])):
            return _Opening(C.OWN, "responsible", verb[1], verb[1] + m.end(), "DUTY", finite=False)
        return _Opening(C.OWN, verb[0], verb[1], verb[2], "WITHOUT_SUBJECT")
    if _past(first) or (first in _TRAIT and first.endswith("ed")):
        return _Opening(_role(first), first, a, b, "WITHOUT_SUBJECT")
    if first.endswith("ing") and len(first) > 4 and not _subject_first(words[k:]):
        return _Opening(_role(first), first, a, b, "WITHOUT_SUBJECT", finite=False)
    if _NOUN_ACT_RE.match(body):
        return _Opening(C.OWN, first, a, a + body.index(" of") + 3, "NAMED_ACT", finite=False)
    stem = first[:-1] if first.endswith("s") and first[:-1] in _PRESENT else first
    if stem in _PRESENT and not _subject_first(words[k:]):
        return _Opening(_role(stem), first, a, b, "WITHOUT_SUBJECT", finite=False)
    if following in {"the", "a", "an", "our", "their", "his", "her", "my", "up"} and (
        first not in _PLAIN and not _subject_first(words[k:])
    ):
        return _Opening(C.OWN, first, a, b, "WITHOUT_SUBJECT", finite=False)
    return _other_subject(low, words[k:], a)


def _past(word: str) -> bool:
    return word in _IRREGULAR or (
        word.endswith("ed") and len(word) > 3 and not word.endswith("eed") and word not in _TRAIT
    )


def _role(verb: str) -> ContributionReading:
    return C.ASSISTED if verb in _HELP else C.OWN


def _subject_first(words: list[tuple[str, int, int]]) -> bool:
    """ "Demand management was ...", "Order numbers rose": the first word is no verb here."""
    near = [w for w, _, _ in words[1:5]]
    if {"the", "a", "an", "that", "which", "who"} & {*near[:2]}:
        return False
    return any(w in _BE_HAVE for w in near) or (
        len(near) > 1 and _past(near[1]) and "and" not in near[:2] and near[0] not in _PLAIN
    )


def _not_done(low: str, body: str, head: str) -> str | None:
    """Wished for, denied, being learned or only attended. Read at the opening, not at the end."""
    at = len(low) - len(body)
    if _past(head.split(maxsplit=1)[0]):  # "Used machine learning", "Implemented event planning"
        body = re.sub(
            r"(?<=[\w-] )(?:\w+ )?(?:machine|deep|event|e-|capacity|resource)[ -]?"
            r"(?:learning|planning)\b",
            "it",
            body,
        )
        head = re.sub(r"(?<=\w )[\w-]*(?: learning| planning)\b|\be-learning\b", " it", head)
    opening = re.split(r"[,;:]| to | and ", body, maxsplit=1)[0]
    near = " ".join(head.split()[:4])
    if _WISHED_RE.match(body) or ((m := _WISH_RE.search(near)) and "able" not in m.group()):
        return "PLANNED"
    plain = _NO_NEGATION_RE.sub(lambda m: "_" * len(m.group()), low)
    if _NEGATION_RE.search(" ".join(plain[at:].split()[:4])):
        return "DENIED"
    first = head.split(maxsplit=1)[0]
    alone = not re.search(r"\band (?:\w+ly )?\w+ed\b", body)
    if (first in _PRESENCE and alone) or re.match(
        r"(?:sat in|took part in (?:a|the)|was present)\b", body
    ):
        return "ONLY_PRESENT"
    if re.match(r"(?:took|completed|did|passed|enrolled|undertook)\b", body) and (
        _COURSE_RE.search(opening)
    ):
        return "LEARNING"
    # "Designed an experiment": a thing, not a way of learning.
    learns = _LEARN_RE.search(re.sub(r"\b(?:an?|the|\w+ed) (?:experiment|study)\b", "", near))
    if learns and not re.match(r"(?:taught|studied the|explored)\b", body):
        return "LEARNING"
    return None


def _other_subject(low: str, words: list[tuple[str, int, int]], a: int) -> _Opening:
    """The statement opens with a noun: whose doing is what follows?"""
    first = words[0][0]
    if _EXPECTED_RE.search(low):
        return _Opening(C.NOT_DONE, first, a, a, "EXPECTED")
    verb = next((w for w in words[1:] if w[0] in _BE_HAVE or _past(w[0])), None)
    tail = low[verb[1] :] if verb else ""
    if first == "my" and verb and not re.match(rf"my (?:\w+ )?{_PERSON}\b", low[a:]):
        return _Opening(C.OWN, verb[0], verb[1], verb[2], "OWN_THING")
    mine = verb and re.search(rf"\bmy\b(?! (?:\w+ )?{_PERSON}\b)", low[a : verb[1]])
    if verb is None and _OWN_CAUSE_RE.search(low) and not _WITNESS_RE.search(low):
        return _Opening(C.OWN, first, a, a, "OWN_CAUSE")
    if verb and (mine or (_OWN_CAUSE_RE.search(low) and not _WITNESS_RE.search(low))):
        return _Opening(C.OWN, verb[0], verb[1], verb[1], "OWN_CAUSE")
    if verb is None:
        empty = words[-1][0] in _THIN or any(w[0] in _EMPTY for w in words)
        doing = re.search(r"\bof (?!being|having)[a-z]{3,}ing\b", low)
        if (empty or doing) and not _ROLE_NP_RE.search(low):
            return _Opening(C.OWN, first, a, a, "DUTY", finite=False)
        if _ROLE_NP_RE.search(low):
            return _Opening(C.NONE, first, a, a, "DESCRIBES_A_PERSON")
        named = sum(not w[0].isalpha() for w in words)
        if named * 3 >= len(words):  # versions, numbers, addresses
            return _Opening(C.NONE, first, a, a, "NO_ACTIVITY")
        return _Opening(C.UNCLEAR, first, a, a, "NOT_UNDERSTOOD")
    passive = verb[0] in _BE_HAVE and re.match(
        r"(?:was|were|is|are|has been|have been|been) (?:\w+ly )?(?:\w+ed|built|made|"
        r"\w{2,}(?:tten|awn|own|ven|aken|osen)|put|set|laid|cut|kept|run|taught|sold|sent|done)\b",
        tail,
    )
    if passive and re.search(r"\bby (?:a|our|the) (?:\w+ )?(?:team|group|squad)\b", tail):
        return _Opening(C.TEAM, first, a, a, "PASSIVE_WITHOUT_PERSON")
    person = re.search(rf"\b{_PERSON}\b", low[a : verb[1]])
    if passive and not re.search(r"\bby (?:the|our|a|an|my|his|her|another)\b", tail) and (
        person is None and not re.search(r"\b(?:named|rated|awarded|ranked|voted|praised)\b", tail)
    ) and "not" not in tail.split()[:3]:  # fmt: skip
        doing = re.search(r"(?:was|were|is|are|been)\s+(?:\w+ly )?([\w-]+)", tail)
        at = verb[1] + (doing.start(1) if doing else 0)
        return _Opening(C.TEAM, doing[1] if doing else verb[0], at, at, "PASSIVE_WITHOUT_PERSON")
    return _Opening(C.OTHERS, first, a, a, "SOMEBODY_ELSE")


# --------------------------------------------------------------------------- how concrete it is
def _activity(low: str, o: _Opening) -> tuple[ActivityReading, tuple[int, int] | None, str]:
    if o.reason in {"OWN_CAUSE", "PASSIVE_WITHOUT_PERSON"}:
        return A.CONCRETE, (0, o.at) if o.at else None, "NAMES_AN_OBJECT"
    if _WEAK_RE.match(low[o.at :]) and not re.search(r"\band (?:\w+ly )?\w+ed\b", low[o.rest :]):
        return A.VAGUE, None, "ACTION_NOT_NAMED"
    helping, duty = o.verb in _HELP, o.reason == "DUTY"
    light = helping or duty or o.verb in _LIGHT
    found: list[tuple[int, int]] = []
    seen = 0  # specific words, also of chunks that alone would not be enough
    # "The gate I welded": the object may stand in front of the person.
    pos = 0 if o.reason == "FIRST_PERSON" and not low.lstrip().startswith("i ") else o.rest
    marks = [*((m.start(), m.end()) for m in _CHUNK_RE.finditer(low, pos)), (len(low), len(low))]
    for start, end in marks:
        words = [(m.group(), m.start(), m.end()) for m in _WORD_RE.finditer(low, pos, start)]
        content = [w for w in words if w[0] not in _PLAIN and not w[0][0].isdigit()]
        # "Developed, implemented, launched": verbs in a row name no object.
        if content and content[-1][0] not in _EMPTY and not all(_past(w[0]) for w in content):
            named = [w for w in content if w[0] not in _EMPTY | _SETTING | _THIN]
            if light:
                people = [w for w in named if re.fullmatch(_PERSON, w[0])]
                named = [w for w in named if w[0] not in _BROAD and w not in people]
            seen += len(named) + (sum(w[0] in _BROAD for w in content) if light else 0)
            if named:
                found.append((named[0][1], content[-1][2]))
        pos = end
    if not found:
        return A.VAGUE, None, "ONLY_EMPTY_WORDS"
    if (helping or duty) and seen < 2:
        return A.VAGUE, found[0], "TOO_LITTLE_TO_PICTURE"
    if re.match(r"\s*(?:a lot of|lots of|all kinds of|everything)\b", low[o.rest :]):
        return A.VAGUE, None, "ONLY_EMPTY_WORDS"
    return A.CONCRETE, found[0], "NAMES_AN_OBJECT"


# ------------------------------------------------------------------------------- what came of it
_CHANGE_RE: Final = re.compile(rf"\b{_CHANGE}(?=\W|$)")
_FINISH_RE: Final = re.compile(rf"\b{_FINISH}(?=\W|$)")
_FIND_RE: Final = re.compile(rf"\b{_FIND}\b")
_THROUGHPUT_RE: Final = re.compile(rf"\b{_THROUGHPUT}(?=\W|$)")
_HELPED_TO_RE: Final = re.compile(
    r"\b(?:helped|managed|able)(?: \w+){0,3}? (?:to )?(?:reduce|cut|lower|increase|raise|improve|"
    r"grow|prevent|resolve|solve|save|win|restore|speed|double|halve|eliminate|shorten|recover|"
    r"complete|launch|avoid|boost)\b"
)


def _outcome(
    low: str, o: _Opening, quantities: list[StatedQuantity], base: int
) -> tuple[OutcomeReading, tuple[int, int] | None, str]:
    at = _stated(low, o)
    numbers = [q for q in quantities if _belongs(q, low)]
    if at is not None:
        if _MULTIPLE_RE.search(low):  # "Tripled sign-ups": a figure without a digit
            return R.QUANTIFIED, at, "RESULT_WITH_FIGURE"
        near = [q for q in numbers if q.kind is not QuantityKind.TIME or _saves(low, q, base)]
        if near and (
            any(q.kind is not QuantityKind.COUNT for q in near)
            or _counted(low, o, near, base)
        ):  # fmt: skip
            return R.QUANTIFIED, at, "RESULT_WITH_FIGURE"
        return R.QUALITATIVE, at, "RESULT_IN_WORDS"
    counts = [q for q in numbers if q.kind in {QuantityKind.COUNT, QuantityKind.MONEY}]
    if o.finite and _counted(low, o, counts, base):
        q = counts[0].span
        return R.QUANTIFIED, (q.start - base, q.end - base), "COUNTED_WORK"
    if o.reason in {"OWN_CAUSE", "FIRST_PERSON"} and (
        pair := next((q for q in numbers if q.kind is QuantityKind.BEFORE_AFTER), None)
    ):  # fmt: skip
        return R.QUANTIFIED, (pair.span.start - base, pair.span.end - base), "BEFORE_AND_AFTER"
    level = next((q for q in numbers if q.kind is QuantityKind.PERCENTAGE), None)
    if o.finite and level and re.search(r"\b(?:at|to|kept|maintained|held)\b", low):
        return R.QUANTIFIED, (level.span.start - base, level.span.end - base), "LEVEL_HELD"
    if _AIM_RE.search(low) or re.search(r"\bto (?:improve|reduce|increase|make|allow)\b", low):
        return R.INTENDED, None, "ONLY_A_PURPOSE"
    return R.NONE, None, "NO_RESULT_STATED"


_MULTIPLE_RE: Final = re.compile(r"\b(?:halv|doubl|tripl|quadrupl)ed\b")


def _saves(low: str, q: StatedQuantity, base: int) -> bool:
    return bool(re.search(r"\b(?:sav|cut|reduc|shorten|turned|from|spar|freed)\w*\W", low))


def _counted(low: str, o: _Opening, counts: list[StatedQuantity], base: int) -> bool:
    """A number that follows a verb of finishing pieces of work, inside the same phrase."""
    direct = o.verb not in _WITH_PEOPLE | _LIGHT and _past(o.verb)
    for q in counts:
        if direct and re.fullmatch(
            r"\s*(?:over |about |around |nearly |some |more than )?",
            low[o.rest : q.span.start - base],
        ):  # "Digitised 900 negatives"
            return True
        between = low[: q.span.start - base]
        phrase = re.split(r"[;]|\b(?:for|in|at|from|with|by|on|of(?! (?:about|over)))\b", between)[
            -1
        ]
        grown = re.search(r"\b(?:to|by) (?:about |over |nearly |around )?$", between)
        if grown and _CHANGE_RE.search(between):
            return True
        if _THROUGHPUT_RE.search(phrase) or (
            q.kind is QuantityKind.MONEY and _CHANGE_RE.search(between)
        ):
            return True
    return False


def _stated(low: str, o: _Opening) -> tuple[int, int] | None:
    """The words that state a finished change; a purpose, a duty or a wish is none."""
    m: re.Match[str] | None
    if o.finite:
        for pattern in (_CHANGE_RE, _FINISH_RE):
            for m in pattern.finditer(low, o.at if o.reason != "OWN_CAUSE" else 0):
                if _AIM_RE.search(low[: m.start()]) or not _predicate(low, o, m.start()):
                    continue
                if _ROUTINE_GOODS_RE.match(low[m.end() :].lstrip()):
                    continue
                if m.group().startswith(("start", "began", "open")) and re.match(
                    r" (?:to|\w+ing|at|as|in)\b", low[m.end() :]
                ):
                    continue
                if m.group().startswith(("open", "deliver", "clos")) and _ROUTINE_RE.search(low):
                    continue
                return m.span()
        if m := _FIND_RE.search(low, o.at):
            tail = low[m.end() :]
            if _predicate(low, o, m.start()) and (
                re.match(r" that\b", tail) or re.search(rf"\b{_FAULT}\b", tail)
            ):
                return m.span()
        if m := _CAUSED_RE.match(low[o.at :]):
            return o.at, o.at + m.end()
    if (m := _HELPED_TO_RE.search(low)) and not _AIM_RE.search(low[: m.start()]):
        return m.span()
    if (m := _EFFECT_RE.search(low)) and not re.search(
        r"\b(?:will|would|could|should)\b", low[m.end() :][:30]
    ):
        return m.span()
    if (o.finite or o.reason == "OWN_CAUSE") and (m := _SUCCESS_RE.search(low)):
        return m.span()
    for m in _MOVED_RE.finditer(low):
        clause = re.split(r"[;,]|\band\b", low[: m.start()])
        caused = o.reason == "OWN_CAUSE" or (o.reason == "FIRST_PERSON" and m.end() <= o.at)
        if (len(clause) > 1 or caused) and not _AIM_RE.search(low[: m.start()]):
            return m.span()
    return None


def _predicate(low: str, o: _Opening, at: int) -> bool:
    """The verb at ``at`` is the first one or stands in a row of verbs, not inside a noun phrase."""
    if at <= o.at:
        return True
    before = low[o.at : at].rstrip()
    return bool(re.search(r"(?:,|;|\band|\bthen|\bbut|\balso|\bi|\bwe|\bit|\w+ly)$", before))
