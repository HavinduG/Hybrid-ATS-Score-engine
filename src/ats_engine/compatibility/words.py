"""Words that are common in CVs, to recognise words that were cut or glued together.

A short list on purpose. An unknown word proves nothing; only a known word that appears in pieces,
or a letter sequence made of nothing but known words, is a finding.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Final

SHORT: Final = frozenset(
    "a an and as at by for from in into led new of on or our per ran the to with".split()  # noqa: SIM905
)
COMMON: Final = SHORT | frozenset(
    """
    ability about academic accounting accounts achieved across administration administrative
    advanced advised after agreement analysis analyst analytics annual application applications
    applied appointments appointment approved architecture areas assistant assisted association
    audit audits automated automation available award background based before board budget budgets
    building built business calendar campaign campaigns career cared certificate certification
    certifications certified checked children city client clients clinical coaching collaboration
    college colleagues commercial communication community company complete completed completion
    compliance computer conducted construction consultant contact contract contracts control
    controlled coordinated coordination coordinator cost costs countries course courses created
    creative customer customers daily dashboard data database degree delivered deliveries delivery
    department deployment deployments design designed designer developed developer developing
    development diploma director document documentation documented during education efficiency
    electrical employees energy engineer engineering english ensured environment equipment
    established evaluation events every excellent executive expense experience experienced external
    families finance financial first focus followed forecasting foundation framework french
    general german global graduate graphic group groups growth guide handled handling health help
    high hospital hours household identified implementation implemented improved improvement
    improvements improving including increased independent industrial industry information
    infrastructure initiative inspection installation installed institute insurance integration
    interface internal international introduced inventory invoices journal junior knowledge
    language languages launched lead leader leadership learning legal level library line local
    logistics machine maintained maintenance managed management manager managers managing manual
    manufacturing market marketing materials mathematics measured mechanical media medical
    medication meetings member members mentored mentoring methods migration million modern
    monitored monitoring monthly national negotiated negotiation network nurse nursing office
    online operated operating operations optimisation optimization order orders organisation
    organised organization organized parents partner partners patient patients payment payments
    people performance personal pharmacist pharmacy pipeline planned planning platform policies
    policy position practice prepared present presentation presentations prevention primary
    problem problems procedures process processes processing procurement produced product
    production products professional profile programme programming programs progress project
    projects provided public purchasing qualification qualifications quality quarterly range
    received records recruitment reduced reducing regional registered regulations relations
    relationship relationships release reliability reliable report reported reporting reports
    requirements research residents resolved resources responsibilities responsibility responsible
    result results retail reviewed reviews risk rotas safety sales schedule schedules scheduling
    school science secondary security senior server servers service services shift site skills
    social software solutions specialist specific spanish staff standard standards statistics
    stock strategic strategy streaming strong student students studies summary supervised
    supervision supervisor supplier suppliers support supported system systems taught teacher
    teaching team teams technical technician techniques technology testing tests their them this
    through time tools tracking trained training transport treatment under university updated
    users using value volunteer volunteers warehouse warehousing website weekly welcomed which
    work worked workers workflow working workshop workshops workplace writing written year years
    adding already assurance between book bookings branch cash centre charge check checking clinic
    clinics colleague controlling date dates detail details digital dispensing early error errors
    evening failure family field files floor food forecast fourth full goods grew half home house
    incidents items kitchen labour large late list long lower main making material medicines menu
    month more night number offered opened opening orders over paper part party phone plan plans
    price prices print pupils rate rates reached record request requests response restaurant
    revenue review road room route rules save second section sector setup share shop short small
    sources space special started station step store stores storage structure survey table tablet
    target targets task tasks term test third three title tool total trade travel unit units until
    visit visitors visits wards waste wastage water week weeks wide within without world
    young handover healthcare feedback background timetable network teamwork
    """.split()  # noqa: SIM905
)


def cut_words(words: list[str], known: Iterable[str]) -> list[tuple[int, str]]:
    """(place, word) of known words that stand as two neighbouring pieces."""
    vocabulary = COMMON | {w.lower() for w in known}
    out = []
    for i in range(len(words) - 1):
        a, b = words[i].lower(), words[i + 1].lower()
        whole = a + b
        if (
            len(whole) >= 6
            and len(b) > 1
            and whole in vocabulary
            and not (a in COMMON and b in COMMON)
            and (b.islower() and words[i + 1][:1].islower())
        ):
            out.append((i, whole))
    return out


def has_common_word(token: str) -> bool:
    """Whether a common English word of at least five letters stands inside the sequence."""
    text = token.lower()
    return any(len(w) >= 5 and w in text for w in COMMON)


def glued_words(token: str, known: Iterable[str]) -> bool:
    """Whether a long letter sequence consists of several known words and is no word of its own.

    Two words are enough if both are long; names in camel case and short compounds are not."""
    text, vocabulary = token.lower(), COMMON | {w.lower() for w in known}
    if len(text) < 9 or text in COMMON:
        return False
    # fewest parts that end at each place, and whether a short function word is among them
    best: list[tuple[int, bool] | None] = [(0, False), *([None] * len(text))]
    for end in range(1, len(text) + 1):
        for start in range(max(0, end - 20), end):
            before, part = best[start], text[start:end]
            if before is None or part == text:
                continue
            if part in SHORT or (len(part) > 3 and part in vocabulary):
                new = before[0] + 1, before[1] or part in SHORT
                now = best[end]
                if now is None or new[0] < now[0]:
                    best[end] = new
    whole = best[len(text)]
    if whole is None or not (token[1:].islower() or token.isupper()):
        return False
    return whole[0] >= 3 or (whole[0] == 2 and (whole[1] or len(text) >= 14))
