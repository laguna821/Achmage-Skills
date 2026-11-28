"""Check and render the BNOC reading: one sermon that walks the whole study, step by step.

The reader hears a single theme from the first screen to the last. Inside that sermon the
old study stages are all present and in order: tap the words, see what to notice, hear what
the verse means, look at the verses around it, hear what the search found, read other
Scripture, hear what the churches confess together, read the verse again, then a story,
a question, and a call. `check-brief` checks the research brief, `check` checks the
manuscript, `render` writes Markdown and a single-file step-by-step screen.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import json
import re
import statistics
import sys
from pathlib import Path

HOOK_KINDS = {"book", "person", "history", "report", "art", "scene", "witness"}
WITNESS_LINE = "쓴 사람이 직접 듣거나 겪은 일입니다. 이름과 사정은 가렸습니다."
SHOWN_STEPS = {"읽기", "다시 읽기", "나에게 묻기", "정론: 교회의 고백", "정행: 이렇게 사십시오", "이렇게 사십시오"}  # the other cards carry no step name: prose makes its own way
RELATIONS = {"같은 사건의 다른 기록", "직접 인용·성취", "같은 낱말·표현", "같은 주제", "인물 사례", "약속·교리 근거", "대조"}
RESPONSES = {"믿음·신뢰", "감사", "회개·돌이킴", "결단·순종", "구체적 행동", "위로·확신", "기도"}
KNOTS = {"낱말의 여러 뜻", "앞뒤 문맥", "같은 사건의 다른 기록", "구약 낱말과의 연결", "용례", "정석 연결"}
KNOTS_WITH_VERSES = {"앞뒤 문맥", "같은 사건의 다른 기록", "구약 낱말과의 연결", "정석 연결"}
TRADITIONS = {"catholic": "가톨릭", "presbyterian": "장로교", "lutheran": "루터교", "methodist": "감리교"}
WORLD_KINDS = {"사람", "곳", "때", "풍습", "수", "글"}
APPLY = [("personal", "나의 자리"), ("community", "우리의 자리"), ("public", "세상 속에서")]
ORDINALS = ["첫째", "둘째", "셋째", "넷째"]
RESEARCH_ONLY = re.compile(r"가톨릭|장로교|루터교|감리교|웨스트민스터|교리서|요리문답|일치신조")
GRAMMAR = re.compile(r"대격|주격|속격|여격|호격|부정과거|직설법|명령법|가정법|분사|레마|형태소")
ORIGINAL_SCRIPT = re.compile(r"[\u0370-\u03ff\u1f00-\u1fff\u0590-\u05ff]")
BUDGET = {
    "chars": (7000, 14000),         # a 30-minute sermon in the corpus runs about 13,000 characters
    "world_share": 0.10,            # the scene and "then" cards: the corpus spends 4 of 30 minutes painting the scene
    "median_sentence": 34,          # corpus median 24 spoken; written cards may run a little longer
    "long_sentence_share": 0.12,    # sentences over 70 characters
    "question_share": 0.05,         # corpus 0.11
    "permission_share": 0.04,       # sentences ending in "수 있습니다" (corpus 0.003)
    "address_min": 12,              # "여러분"
    "hedges_per_10k": 8,            # stepping-back phrases per 10,000 characters (corpus 0.2, the 13 test sermons 3.2, a hedging model 14.4)
    "negations_per_1k": 8,          # predicates that end in a denial per 1,000 characters (corpus 3.2)
    "address_per_1k": 4.5,          # "여러분" per 1,000 letters (corpus 3.4, voice.py measure); a model that counts to the minimum scatters it
    "even_share": 0.62,            # sentences of 25-45 characters; the test sermons run 35-59%, a manuscript packed under the length limit 66%
    "reporting_per_1k": 2.8,        # sentences that report what the text does ("편지는 …라고 말합니다"); the test sermons 0.2-2.2, a stiff one 3.6
    "echo_overlap": 0.42,           # two paragraphs sharing this share of their three-letter runs say the same thing twice (test sermons at most 0.39 where intended)
}
# A writer stepping back from a claim, or denying a reading nobody on the page has made. A sermon that keeps saying
# what it will not conclude sounds like a disclaimer. The count is a warning: a passage may itself be about not judging.
HEDGE = re.compile(
    r"(단정|확정|단언|일반화|동일시|복원|증명|특정|추정|해석|판단|결론)(하|할|지을|내릴)[^.?!]{0,8}(않|없|어렵|말아야|필요는 없|수는 없)"
    r"|근거(가|는|로)? ?(없|부족|삼지|되지 않)|(라는|다는|이라는) (뜻|말|의미|이야기)(은|이|는) 아니"
    r"|(라고|다고|이라고) (할|볼|말할|읽을|단정할) 수(는|도)? 없|(로|으로|라고|다고) (읽|보|이해하|받아들이|해석하)을? ?필요(는|가)? 없"
    r"|(로|으로|라고|다고) (읽|보|이해하|해석하)지(는)? (않|말아야)|알 수 없|확인(하지|되지|할 수) (못|않|없)"
    r"|분명하지 않|밝혀지지 않|말하지 않습니다|말해 주지 않|전하지 않|나오지 않습니다")
# The text as the one who acts: "편지는 …라고 말합니다", "8절에는 …이 놓입니다". A few of these point the reader at the page;
# a manuscript made of them reports on the passage from a distance and never says the thing itself.
REPORTING = re.compile(
    r"(?:편지|본문|단락|말씀|성경|[가-힣]+(?:복음|서|기|전))(?:은|는|이|가|의 [가-힣 ]{0,8}(?:은|는|이|가)) [^.?!]{0,40}"
    r"(?:말합니다|말한다|적습니다|부릅니다|들려줍니다|보여 줍니다|가리킵니다|밝힙니다|전합니다|합니다\.)"
    r"|\d+절(?:은|이|에는|에서|로 가면)|(?:앞|뒷|다음|같은) ?장(?:은|이|에서|으로|을)")
NEGATION = re.compile(
    r"아닙니다|아니다[.\s]|아니었|않습니다|않는다|않았|않으[십시셨면니]|않는|않을|않기|없습니다|없다[.\s]|없었|없는|없을|없으[면니]"
    r"|못합니다|못했|못하[는고면게]|못한")

# ---- 5판 (1.1). 3판 원고와 준비서에는 걸지 않는다. 같은 검사를 2.0(4판)에서 옮겨 왔다.
MATERIAL_KINDS = {"book", "person", "history", "report", "art", "witness"}
GOD_WHERE = {"풀이", "찾아보니", "이어지는 말씀", "정론", "지나감"}
CHRIST_PATHS = {"본문 안의 길", "신약이 인용한 곳", "없음"}
SUBJECTS = {"신자", "하나님", "그리스도", "성령"}
FORMS = {"명령", "서술", "고백"}
TIES = {"같다", "받음", "넓힘"}
SPEECH_KINDS = {"가르침": ("가르쳤습니다", "가르치셨습니다"), "명령": ("명령했습니다", "명령하셨습니다"), "약속": ("약속했습니다", "약속하셨습니다"),
                "물음": ("물었습니다", "물으셨습니다"), "청함": ("청했습니다", "청하셨습니다"), "고백": ("고백했습니다", "고백하셨습니다"),
                "기도": ("기도했습니다", "기도하셨습니다"), "서술": ("말했습니다", "말씀하셨습니다")}
AUDIT_STATUS = {"고침", "그대로 둠"}
WEIGHTS = {"가벼움", "보통", "무거움"}
# 예배에서 누구나 쓰는 말(축원, 읽자는 말, 기도로 넘기는 말)은 설교 원문을 베낀 것으로 세지 않는다.
FORMULA = re.compile(r"(저와\s*여러분들?|우리 모두|여러분들?)?(이|가)?\s*되시기를\s*(주님|예수님|우리 주님)의\s*이름으로\s*(간절히\s*)?(기원|축원)합니다"
                     r"|(주님|예수님)의\s*이름으로\s*(간절히\s*)?(기원|축원)합니다|함께\s*(봉독|읽)\S*|기도\s*하겠습니다|말씀을?\s*보실까요")
DIVINE = re.compile(r"하나님|하느님|여호와|그리스도|예수|성령|아버지|^\s*주\s*$|^\s*주님|주께서")
CONDITION = re.compile(r"하면|할 때|해야만|하는 자에게|한다면")
DIVINE_SPEECH = re.compile(r"(하나님|하느님|여호와|예수님?|주님|성령님?|그리스도)(이|께서|은|는|께서는)?\s*(\S+\s+){0,3}?(말씀하십니다|말씀하세요|말씀하셔요|물으십니다|대답하십니다|이르십니다)[.:,]?\s*"
                           r"|(주님의|하나님의|조용한|세미한)\s*음성이\s*\S+[.:,]?\s*")
COUNTING = re.compile(r"[^.?!\n]*(처음 나오|처음으로|전에 없던|유일하게 나오|유일한 용례|단 한 번 나오|단 한 번 쓰이|단 두 번 나오|단 두 번 쓰이|번뿐|번 나오|번 나와"
                      r"|번 쓰이|번이나 나오|가장 많이 나오|가장 되풀이)[^.?!\n]*")
DOOM = re.compile(r"심판|진노|저주|형벌|징벌")
MANY = re.compile(r"공동체|민족|세상|제자|우리|백성|교회|회중|이스라엘|무리|너희|열방|사람들|온 ")
CROSS = re.compile(r"십자가|보혈")
# A verse where someone speaks: quotation marks or the 개역개정 words that open a speech.
SPOKEN = re.compile(r"[\"'“”‘’「」]|이르시되|이르되|여짜오되|가라사대|대답하되")
# Verbs of saying that turn a subject into the one who said a quoted line.
SAYING = re.compile(r"말|구하|구했|구해|기도|청하|청했|올리|올렸|외치|외쳤|고백|대답|물[었어으은는]|묻")
POLITE_END = re.compile(r"(니다|니까|시오|세요|요|죠)[.?!…\s\"'”’]*$")
MISSING = object()


class Problems:
    def __init__(self):
        self.errors, self.warnings = [], []

    def need(self, condition, text):
        if not condition:
            self.errors.append(text)

    def prefer(self, condition, text):
        if not condition:
            self.warnings.append(text)


def paragraphs(value):
    if isinstance(value, str):
        return [value] if value.strip() else []
    return [text for text in (value or []) if isinstance(text, str) and text.strip()]


def sentences(text):
    return [part.strip() for part in re.split(r"(?<=[.?!…])[\"'”’)]*\s+", text.strip()) if len(part.strip()) > 1]


def source_label(source):
    """A document reference is either a plain label or {label, url}."""
    if isinstance(source, dict):
        return source.get("label", "")
    return source or ""


def source_html(source):
    label = html.escape(source_label(source))
    if isinstance(source, dict) and source.get("url"):
        return f'<a href="{html.escape(source["url"])}">{label}</a>'
    return label


def story_text(story):
    return paragraphs(story.get("body")) + paragraphs(story.get("back")) if story else []


def today_position(then, said):
    """The "오늘로 치면" line sits right after the paragraph it compares, not after the card's closing sentence."""
    after = then.get("todayAfter")
    return min(len(said), after + 1) if isinstance(after, int) and after >= 0 else (1 if len(said) >= 2 else len(said))


def then_text(point):
    then = point.get("then") or {}
    return paragraphs(then.get("say")) + paragraphs(then.get("today"))


def apply_text(message):
    apply = message.get("apply") or {}
    return [text for key, _ in APPLY for text in paragraphs((apply.get(key) or {}).get("say")) + paragraphs((apply.get(key) or {}).get("ask"))
            + paragraphs((apply.get(key) or {}).get("limit"))]


def mirror_inner(point):
    """5판의 속말(mirror.inner). 3판의 mirror는 질문의 목록이고 속말이 없다."""
    mirror = point.get("mirror")
    return paragraphs(mirror.get("inner")) if isinstance(mirror, dict) else []


def mirror_asks(point):
    mirror = point.get("mirror")
    return paragraphs(mirror.get("ask")) if isinstance(mirror, dict) else paragraphs(mirror)


def point_text(point):
    widen = point.get("widen") or {}
    church = point.get("church") or {}
    guard = point.get("guard") if isinstance(point.get("guard"), dict) else {}
    parts = ([word.get("say", "") for word in point.get("words", [])] + then_text(point) + paragraphs(point.get("observe"))
             + paragraphs(point.get("ask")) + paragraphs(point.get("meaning")) + paragraphs(point.get("number")) + paragraphs(point.get("declare"))
             + paragraphs(point.get("explain")) + paragraphs((point.get("imagine") or {}).get("say"))
             + [text for item in point.get("rest", []) for text in [word.get("say", "") for word in item.get("words", [])] + paragraphs(item.get("ask")) + paragraphs(item.get("say"))]
             + paragraphs((point.get("practice") or {}).get("say")) + paragraphs(guard.get("say"))
             + [item.get("say", "") for item in point.get("context", [])]
             + [text for item in point.get("found", []) for text in paragraphs(item.get("say")) + paragraphs((item.get("link") or {}).get("why"))]
             + [link.get("why", "") for link in point.get("links", [])]
             + paragraphs(church.get("say")) + paragraphs(widen.get("body"))
             + story_text(point.get("story")) + mirror_inner(point) + mirror_asks(point)
             + paragraphs(point.get("exhort")) + paragraphs(point.get("confess")) + paragraphs(point.get("bless")))
    return [text for text in parts if text]


def segments(message):
    hook = message.get("hook") or {}
    closing = message.get("closing") or {}
    opening = (story_text(hook) + paragraphs(hook.get("bridge"))
               + [text for card in message.get("scene", []) for text in paragraphs(card.get("body"))]
               + paragraphs(message.get("bigIdea")))
    ending = (paragraphs(closing.get("echo")) + paragraphs(closing.get("recap")) + paragraphs(closing.get("prayer")) + paragraphs(closing.get("blessing"))
              + paragraphs(closing.get("thisWeek")))
    return ([("들어가며", opening)] + [(ORDINALS[i], point_text(point)) for i, point in enumerate(message.get("points", []))]
            + [("오늘", apply_text(message)), ("맺으며", ending)])


def verse_index(packets):
    index = {}
    for packet in packets:
        for verse in packet.get("verses", []) + packet.get("comparison", []):
            index[verse["id"]] = verse
    return index


def parallel_index(packets):
    index = {}
    for packet in packets:
        for entry in packet.get("parallelText", []):
            if entry.get("status") == "verified" and entry.get("text"):
                index.setdefault(entry["baseId"], {})[entry["role"]] = entry
    return index


def verse_number(verse_id):
    chapter, verse = verse_id.rsplit(".", 2)[-2:]
    return int(chapter), int(re.match(r"\d+", verse).group())


def check_source(story, label, problems):
    kind = story.get("kind")
    problems.need(kind in HOOK_KINDS, f"{label}: kind는 {sorted(HOOK_KINDS)} 중 하나입니다.")
    problems.need(paragraphs(story.get("body")), f"{label}: 이야기 본문이 비었습니다.")
    if kind == "scene":
        problems.need(not story.get("source"), f"{label}: 지어낸 장면에는 출처를 달지 않습니다. 실제 이야기면 kind를 바꾸세요.")
        return
    if kind == "witness":
        problems.need(story.get("material"), f"{label}: 현장의 이야기(witness)는 준비서 materials에 적힌 것만 씁니다. 그 id를 material에 적으세요. 받은 것이 없으면 지어내지 않습니다.")
        return
    source = story.get("source") or {}
    problems.need(source.get("title"), f"{label}: 실제 책·인물 이야기에는 출처 제목이 필요합니다.")
    problems.need(source.get("url") or source.get("locator"), f"{label}: 출처를 열어 볼 주소나 쪽수(locator)가 필요합니다.")
    problems.need(len(source.get("checked", "")) >= 15,
                  f"{label}: source.checked에 무엇을 열어 어떤 사실을 확인했는지 적으세요. 확인하지 못했다면 지어낸 장면(scene)으로 바꿉니다.")


def scene_refs(card, verses):
    refs = [verses[verse_id].get("address", "") for verse_id in card.get("verses", []) if verse_id in verses]
    return " · ".join(dict.fromkeys(ref for ref in refs if ref))


FIGURE = re.compile(r"\d[\d,.]*|(?:[한두세네]|다섯|여섯|일곱|여덟|아홉|열|스무|서른|마흔|쉰|[일이삼사오육칠팔구십백천]+)\s?(?:번|차례|절|명|곳|권|퍼센트|분의)")


def figures(value):
    return len(FIGURE.findall(" ".join(paragraphs(value))))


CONTESTED = re.compile(r"의롭다 하심|칭의|공로|견인|끝까지 (?:보존|지키|붙드|견디게)|반드시 (?:지키|보존)|떨어지지 않|예정|택하심|선택하|유기|성례|성사|연옥|성인 공경|전가")


CONTESTED_LOCI = re.compile(
    r"웨스트민스터 신앙고백 (?:3|10|11|17)(?:[.장 ,]|$)|대요리문답 (?:6[78]|7[0-3])문|아우크스부르크 신앙고백 (?:IV|4)(?:[ ·,]|$)"
    r"|일치신조[^·]{0,12}(?:III|XI)(?:[ ·,.§]|$)|교리서 (?:198[7-9]|199[0-5]|200[6-9]|201[01])|종교강령 (?:IX|9)(?:[ ·,]|$)")
COMMON_STEMS = {"그리", "것이", "것을", "것은", "하는", "있는", "이것", "그것", "말한", "본다", "한다", "우리", "하나", "기도", "드리", "구한", "말씀", "예수", "교회", "사람", "아버"}


def stems(text):
    """First two syllables of each word, without the words every sermon on any passage shares."""
    return {word[:2] for word in re.findall(r"[가-힣]{2,}", text)} - COMMON_STEMS


def leans_on(say, distinct, grounds):
    """True when the common-voice card repeats what only one tradition adds: a cheap overlap test, for a warning only."""
    own = stems(distinct) - set().union(*[stems(text) for text in grounds]) if grounds else stems(distinct)
    hit = own & stems(say)
    return len(own) >= 4 and len(hit) >= 3 and len(hit) / len(own) >= 0.5


def knot_indexes(item):
    value = item.get("knot")
    return value if isinstance(value, list) else [] if value is None else [value]


def check_quote(item, verses, label, problems):
    verse = verses.get(item.get("verseId"))
    problems.need(verse is not None, f"{label}: {item.get('verseId')}를 reader.py passage로 확인해 --evidence에 주세요.")
    if verse and item.get("quote"):
        problems.need(item["quote"] in verse["text"], f"{label}: '{item['quote']}'이 {verse['address']} 본문과 글자 그대로 맞지 않습니다.")
    problems.need(item.get("quote") or item.get("summary"), f"{label}: 본문의 인용이나 풀이가 필요합니다.")


def check(message, packets, brief=None):
    problems = Problems()
    verses = verse_index(packets)
    points = message.get("points", [])
    v5 = message.get("schemaVersion") == 5
    if v5:
        problems.need(brief is None or brief.get("schemaVersion") == 5,
                      f"원고는 5판(schemaVersion 5)인데 준비서는 {(brief or {}).get('schemaVersion', 3)}판입니다. 5판 원고는 5판 준비서(본문 충실 표, 이야기 재료, 찾은 기록)에서 씁니다. 준비서를 5판으로 올리세요(references/brief.md).")
    else:
        problems.need(message.get("schemaVersion") == 3, "설교 원고는 schemaVersion 3입니다. 본문의 세계, 모든 절의 풀이, 정론과 정행, 현대 적용 세 자리가 들어가는 규격입니다(references/message.md).")
        if brief is not None and brief.get("schemaVersion") == 5:
            problems.need(False, "준비서는 5판(schemaVersion 5)인데 원고는 5판이 아닙니다. 원고의 schemaVersion을 5로 적고 1.1의 규격(references/message.md의 '1.1에서 바뀐 것')대로 쓰세요.")
    world = (brief or {}).get("world", [])
    misreadings = (brief or {}).get("misreadings", [])
    voiced_world, voiced_misreadings = set(), set()

    def world_indexes(value, label, unit):
        indexes = value if isinstance(value, list) else []
        ok = bool(indexes) and all(isinstance(index, int) and 0 <= index < len(world) for index in indexes)
        problems.need(brief is None or ok, f"{label}: world에는 준비서 world의 차례(0부터)를 목록으로 적으세요.")
        if ok:
            problems.need(all(world[index].get("unit") == unit for index in indexes), f"{label}: 다른 자리의 배경이 섞였습니다. 준비서 world의 unit을 보세요.")
            voiced_world.update(indexes)
        return indexes if ok else []

    problems.need(message.get("title") and message.get("bigIdea"), "제목과 주제 한 문장(bigIdea)이 필요합니다. 첫 화면에 나오고 끝까지 따라갑니다.")
    problems.need(len(paragraphs(message.get("bigIdea"))) == 1 and len(message.get("bigIdea", "")) <= 90, "주제는 한 문장, 90자 이내로 씁니다.")
    problems.need(len(points) == 3 or (2 <= len(points) <= 4 and message.get("pointsNote")),
                  "포인트는 셋입니다. 본문이 둘이나 넷으로만 나뉘면 pointsNote에 까닭을 적으세요.")
    hook = message.get("hook") or {}
    if v5:
        check_story5(hook, "도입 이야기", brief, problems, hook=True)
    else:
        check_source(hook, "도입 이야기", problems)
    told = [hook.get("kind")] + [(point.get("story") or {}).get("kind") for point in message.get("points", []) if isinstance(point, dict) and point.get("story")]
    problems.prefer(v5 or any(kind and kind != "scene" for kind in told),
                    "이야기가 모두 지어낸 장면입니다. 들어가는 이야기나 말씀의 이야기 가운데 하나는 실제 책, 사람, 사건에서 가져오십시오. "
                    "출처를 열어 확인해야 하는 수고를 피하면 글이 안전해지는 만큼 가벼워집니다.")
    problems.need(hook.get("bridge"), "도입 이야기에서 본문으로 넘어가는 한 문장(bridge)이 필요합니다.")
    scene = message.get("scene", [])
    problems.need(len(scene) >= 3, "본문의 그때 그 자리(scene)를 세 장 이상 그리세요. 어디서, 누가, 무슨 일 뒤에 한 말인지, 그 사람들에게 이 일이 무엇이었는지입니다.")
    for card in scene:
        problems.need(card.get("title") and paragraphs(card.get("body")) and card.get("kind") in {"본문", "역사"},
                      "scene의 장마다 title, body, kind(본문 또는 역사)를 적으세요.")
        if card.get("kind") == "본문":
            cited = card.get("verses", [])
            problems.need(cited and all(verse_id in verses for verse_id in cited),
                          f"그때 그 자리 '{card.get('title')}': 이 장면이 말하는 성경의 절을 verses에 적고 reader.py passage로 받아 --evidence에 주세요. 받아 오지 않은 장의 줄거리를 아는 대로 쓰지 않습니다.")
        if card.get("kind") == "역사":
            problems.need(card.get("world") is not None, f"그때 그 자리 '{card.get('title')}': 역사 장은 준비서 world에서 조사한 것만 말합니다. world에 차례를 적으세요.")
            world_indexes(card.get("world"), f"그때 그 자리 '{card.get('title')}'", "scene")
            for verse_id in card.get("verses", []):
                problems.need(verse_id in verses, f"그때 그 자리 '{card.get('title')}': {verse_id}를 받아 오세요.")

    brief_words = {}
    knots = []
    ground_ids = set()
    if brief is not None:
        for word in brief.get("words", []):
            brief_words.setdefault(word.get("verseId", brief.get("focus")), {})[word.get("quote")] = word
        knots = brief.get("knots", [])
        ground_ids = {unit.get("id") for unit in brief.get("commonGround", [])}

    last_position, stories, links, contexts, churches, practices, states = (0, 0), 0, 0, 0, 0, 0, set()
    for i, point in enumerate(points):
        label = ORDINALS[i]
        anchors = point.get("anchor", [])
        problems.need(anchors, f"{label}: 붙드는 절(anchor)이 필요합니다.")
        for anchor in anchors:
            check_quote(anchor, verses, f"{label} 붙드는 절", problems)
            problems.need(anchor.get("quote"), f"{label}: 붙드는 절은 풀이가 아니라 글자 그대로 인용합니다.")
        anchor_ids = [anchor.get("verseId") for anchor in anchors]
        if anchor_ids and anchor_ids[0] in verses:
            position = verse_number(anchor_ids[0])
            problems.need(position >= last_position, f"{label}: 포인트는 본문 순서대로 놓습니다.")
            last_position = position
        available = {quote for verse_id in anchor_ids for quote in brief_words.get(verse_id, {})}
        words = point.get("words", [])
        if available:
            problems.need(words, f"{label}: 붙드는 절에서 눌러 볼 낱말(words)을 하나 이상 고르세요. 준비서에 있는 낱말: {sorted(available)}")
        for word in words:
            problems.need(not available or word.get("quote") in available, f"{label}: 낱말 '{word.get('quote')}'은 준비서의 words에 있어야 합니다.")
            problems.need(word.get("say") and len(word["say"]) <= 220, f"{label}: 낱말 '{word.get('quote')}'을 설교하듯 두세 문장(220자 이내)으로 말하세요(say).")
        unit_world = [index for index, item in enumerate(world) if item.get("unit") == i]
        then = point.get("then")
        if unit_world:
            problems.need(then and paragraphs(then.get("say")), f"{label}: 준비서에 이 말씀의 배경이 있습니다. '그때 사람들에게는'(then)에서 말하세요. 그 사람들에게 이 말이 어떻게 들렸는지입니다.")
        if then:
            used = world_indexes(then.get("world"), f"{label} 그때 사람들에게는", i)
            if then.get("today"):
                problems.need(not then["today"].lstrip().startswith("오늘로 치면"), f"{label}: then.today에는 '오늘로 치면'이라는 말을 쓰지 않습니다. 화면이 붙입니다.")
                problems.need(any(world[index].get("today") for index in used),
                              f"{label}: '오늘로 치면'은 준비서 world의 today에 견준 근거가 있을 때만 말합니다.")
        for index in unit_world:
            problems.need(index in voiced_world, f"{label}: 준비서의 배경 '{world[index].get('fact', '')[:24]}…'을 then에서 말하세요.")
        explain = "".join(paragraphs(point.get("explain")))
        problems.need(150 <= len(explain) <= 900, f"{label}: 뜻을 한 줄로 말한 뒤 풀이(explain)를 150~900자로 쓰세요. 왜 그런 뜻인지, 본문의 어디서 그것이 보이는지입니다. 지금 {len(explain)}자.")
        if point.get("imagine") and v5:
            problems.need(False, f"{label}: '그 사람의 자리에서'(imagine)는 1.1에서 없앴습니다. 본문 인물의 장면과 속마음은 그리지 않습니다. "
                                 "그때 사람들의 사정은 '그때 사람들에게는'(then)에서 확인한 배경으로 말하고, 이 칸을 지우세요.")
        elif point.get("imagine"):
            problems.need(point["imagine"].get("who") and paragraphs(point["imagine"].get("say")), f"{label}: 그 사람의 자리에서(imagine)에는 누구인지(who)와 장면(say)을 적으세요. 화면에 재구성이라고 표시됩니다.")
        covers = ((brief or {}).get("units", [{}] * (i + 1))[i].get("covers", []) if brief and i < len(brief.get("units", [])) else [])
        treated = set(anchor_ids) | {item.get("verseId") for item in point.get("rest", [])}
        for verse_id in covers:
            problems.need(verse_id in treated, f"{label}: {verse_id}를 풀이하세요. 붙드는 절이 아니면 '이어지는 말씀'(rest)에서 다룹니다. 단락의 절을 건너뛰지 않습니다.")
        for item in point.get("rest", []):
            check_quote(item, verses, f"{label} 이어지는 말씀", problems)
            for word in item.get("words", []):
                problems.need(word.get("quote") in brief_words.get(item.get("verseId"), {}) and word.get("say") and len(word["say"]) <= 220,
                              f"{label}: 이어지는 말씀의 낱말 '{word.get('quote')}'은 준비서의 words에 있어야 하고 220자 이내로 말합니다.")
            problems.need(item.get("quote") and 40 <= len("".join(paragraphs(item.get("say")))) <= 900,
                          f"{label}: 이어지는 말씀은 문구를 글자 그대로 놓고 40~900자로 풀이합니다. 장면을 잇는 절은 두세 문장이면 됩니다. 늘리려고 말을 보태지 않습니다.")
        problems.need(paragraphs(point.get("observe")), f"{label}: 절에서 눈여겨볼 것(observe)을 짚으세요.")
        problems.need(point.get("ask", "").rstrip().endswith("?"), f"{label}: 뜻을 말하기 전에 던지는 물음(ask)이 물음표로 끝나야 합니다.")
        meaning = point.get("meaning", "")
        problems.need(meaning and len(sentences(meaning)) <= 2 and len(meaning) <= 110, f"{label}: 이 절이 무슨 말인지 한두 문장(110자 이내)으로 말하세요(meaning).")
        declare = point.get("declare", "")
        problems.need(declare and len(declare) <= 50, f"{label}: 포인트 선언(declare)은 50자 이내 한 문장입니다.")
        for item in point.get("context", []):
            contexts += 1
            check_quote(item, verses, f"{label} 앞뒤 문맥", problems)
            problems.need(item.get("say"), f"{label}: 앞뒤 절이 이 절을 어떻게 밝혀 주는지(say) 말하세요.")
        voiced = set()
        for item in point.get("found", []):
            indexes = knot_indexes(item)
            valid = bool(indexes) and all(isinstance(index, int) and 0 <= index < len(knots) for index in indexes)
            problems.need(brief is None or valid, f"{label}: found의 knot에는 준비서 knots의 차례(0부터)를 적으세요. 한 장에서 둘을 말하면 [0, 2]처럼 적습니다.")
            if valid:
                voiced.update(indexes)
                problems.need(all(knots[index].get("unit") == i for index in indexes), f"{label}: 다른 토막의 매듭이 섞였습니다.")
            problems.need(paragraphs(item.get("say")), f"{label}: 조사해서 알게 된 것을 설교하듯 말하세요(found.say).")
            if item.get("link"):
                links += 1
                problems.need(item["link"].get("relation") in RELATIONS and item["link"].get("why"), f"{label}: 찾아낸 본문에도 관계와 까닭을 적으세요. link.relation은 {sorted(RELATIONS)} 가운데 하나이고(매듭의 종류와 다릅니다), link.why에 까닭을 적습니다.")
                check_quote(item["link"], verses, f"{label} 찾아낸 본문", problems)
        for index, knot in enumerate(knots):
            if knot.get("unit") == i:
                problems.need(index in voiced, f"{label}: 준비서의 매듭 '{knot.get('where')}'({knot.get('type')})을 found에서 말하세요. 조사한 것이 사라지면 안 됩니다.")
        for link in point.get("links", []):
            links += 1
            problems.need(link.get("relation") in RELATIONS, f"{label}: 다른 본문과의 관계는 {sorted(RELATIONS)} 중 하나입니다.")
            problems.need(link.get("why"), f"{label}: 다른 본문을 왜 함께 읽는지(why) 말하세요.")
            check_quote(link, verses, f"{label} 다른 성경", problems)
        for item in point.get("found", []):
            problems.prefer(figures(item.get("say")) <= 2,
                            f"{label}: '찾아보니' 한 장에 수가 {figures(item.get('say'))}개 나옵니다. 조사표처럼 읽히니 꼭 필요한 하나만 듣기 쉬운 말로 남기세요.")
        if (point.get("story") or {}).get("kind") != "scene":
            problems.prefer(figures((point.get("story") or {}).get("body")) <= 3,
                            f"{label}: 오늘의 이야기에 수가 많습니다. 보도자료처럼 읽히니 하나만 남기고 바로 읽는 사람의 자리로 돌아오세요.")
        problems.prefer(len(point.get("found", [])) + len(point.get("links", [])) <= 4,
                        f"{label}: '찾아보니'와 '다른 성경에서 보면'이 {len(point.get('found', [])) + len(point.get('links', []))}장 이어집니다. 네 장을 넘으면 사전처럼 읽히니 매듭을 묶거나 본문을 줄이세요.")
        problems.need(point.get("context") or point.get("links") or any(item.get("link") for item in point.get("found", [])),
                      f"{label}: 앞뒤 절이든 다른 성경이든 한 번은 이 절 밖으로 나가서 보세요.")
        church = point.get("church")
        if church is not None:
            churches += 1
            problems.need(paragraphs(church.get("say")), f"{label}: 교회가 이 대목에서 함께 고백해 온 것(church.say)을 한 목소리로 말하세요.")
            for item in (brief or {}).get("distinct", []):
                if item.get("unit") in (None, i) and leans_on(" ".join(paragraphs(church.get("say"))), item.get("statement", ""),
                                                              [g.get("statement", "") for g in (brief or {}).get("commonGround", [])]):
                    problems.need(False, f"{label}: 교회의 고백이 준비서에서 {TRADITIONS.get(item.get('tradition'), '한 전통')}만 더 말한다고 적은 내용과 겹칩니다 "
                                         f"('{item.get('statement', '')[:40]}…'). 한 전통의 말이면 빼세요. 화면의 '더 말하는 것'에 따로 나옵니다. "
                                         f"두 전통 이상의 문헌에서 확인했다면 준비서의 commonGround에 문헌 위치와 함께 올리고 distinct에서 내리세요.")
            word = CONTESTED.search(" ".join(paragraphs(church.get("say"))))
            if word and brief is not None:
                full = all(all(source_label((g.get("sources") or {}).get(name)) for name in TRADITIONS)
                           for g in brief.get("commonGround", []) if g.get("id") in (church.get("ground") or []))
                problems.prefer(full, f"{label}: 교회의 고백에 '{word.group(0)}'이 나옵니다. 전통 사이에 다투는 주제입니다. 네 전통의 문헌이 모두 그렇게 말하는 것을 확인하지 못했다면 한 목소리로 말하지 마세요.")
            problems.need(not re.search(r"한 교회는|어떤 교회는|한 전통은|어떤 전통은", " ".join(paragraphs(church.get("say")))),
                          f"{label}: 교회의 고백에는 전통들이 함께 말하는 것만 씁니다. 한 전통만 하는 말은 준비서의 distinct에 두면 화면의 '더 말하는 것'에 나옵니다.")
            if brief is not None:
                problems.need(church.get("ground") and set(church["ground"]) <= ground_ids,
                              f"{label}: church.ground에 준비서 공통 범위의 id를 적으세요. 화면에서 전통별 문헌이 그 아래 펼쳐집니다.")
        elif brief is not None and brief.get("focus") in anchor_ids:
            problems.need(False, f"{label}: 받은 절을 붙드는 말씀에는 교회의 고백(church)이 있어야 합니다.")
        practice = point.get("practice")
        if practice is not None:
            practices += 1
            said = " ".join(paragraphs(practice.get("say")))
            problems.need(len(said) >= 100, f"{label}: 정행(practice.say)은 믿는 대로 사는 법을 100자 이상으로 말합니다. 혼자의 결심이 아니라 교회가 함께 해 온 일입니다.")
            grounded = (practice.get("ground") and set(practice["ground"]) <= ground_ids) or (practice.get("verses") and all(v in verses for v in practice["verses"]))
            problems.need(brief is None or grounded, f"{label}: 정행이 서 있는 자리를 적으세요. 준비서 공통 범위의 id(ground)나 받아 온 절(verses)입니다.")
            for item in (brief or {}).get("distinct", []):
                if item.get("unit") in (None, i) and leans_on(said, item.get("statement", ""), [g.get("statement", "") for g in (brief or {}).get("commonGround", [])]):
                    problems.need(False, f"{label}: 정행이 {TRADITIONS.get(item.get('tradition'), '한 전통')}만 더 말하는 내용과 겹칩니다. 함께 하는 일만 말하세요.")
        guard = point.get("guard")
        unit_misreadings = [index for index, item in enumerate(misreadings) if item.get("unit") == i]
        problems.need(guard is None or isinstance(guard, dict), f"{label}: guard는 {{misreading: [차례], say: [문단]}}입니다. 한 장을 차지합니다.")
        if isinstance(guard, dict):
            indexes = guard.get("misreading") if isinstance(guard.get("misreading"), list) else []
            ok = bool(indexes) and all(isinstance(index, int) and 0 <= index < len(misreadings) and misreadings[index].get("unit") == i for index in indexes)
            problems.need(brief is None or ok, f"{label}: guard.misreading에 준비서 misreadings의 차례를 적으세요. 이 말씀의 것이어야 합니다.")
            if ok:
                voiced_misreadings.update(indexes)
            problems.need(len("".join(paragraphs(guard.get("say")))) >= 80, f"{label}: 오해를 막는 말(guard.say)을 80자 이상으로 쓰세요. 무엇이 아닌지, 그러면 무엇인지입니다.")
        for index in unit_misreadings:
            problems.need(index in voiced_misreadings, f"{label}: 준비서가 적은 오해 '{misreadings[index].get('wrong', '')[:24]}…'를 guard에서 막으세요.")
        widen = point.get("widen") or {}
        problems.need(2 <= len(widen.get("steps", [])) <= 3,
                      f"{label}: 다시 읽기(widen)에 글자 그대로의 뜻에서 마음의 태도까지 가는 걸음 2~3개가 필요합니다. 설명(body)은 풀이에서 하지 않은 말이 있을 때만 붙입니다.")
        problems.prefer(len("".join(paragraphs(widen.get("body")))) <= 260,
                        f"{label}: 다시 읽기의 설명이 깁니다. 풀이에서 한 말을 되풀이하면 틀만 돌아가는 것처럼 읽힙니다.")
        if not v5:   # 5판의 mirror는 {inner, ask}이고 check5가 본다
            mirror = paragraphs(point.get("mirror"))
            problems.need(mirror and all(text.rstrip().endswith("?") for text in mirror), f"{label}: 읽는 사람이 자신을 돌아볼 질문(mirror)이 물음표로 끝나야 합니다.")
        problems.need(paragraphs(point.get("exhort")), f"{label}: 포인트를 맺는 권면(exhort)이 필요합니다.")
        states.update(point.get("for", []))
        if point.get("imagine") and not point.get("story"):
            stories += 1
        if point.get("story"):
            stories += 1
            if v5:
                check_story5(point["story"], f"{label} 이야기", brief, problems)
            else:
                check_source(point["story"], f"{label} 이야기", problems)
            problems.need(point["story"].get("back"), f"{label} 이야기: 본문으로 돌아오는 문장(back)이 필요합니다.")
    given = {item.get("id"): item for item in (brief or {}).get("materials", []) if item.get("kind") == "witness"}
    for name, story in [("도입 이야기", hook)] + [(f"{ORDINALS[i]} 이야기", point.get("story") or {}) for i, point in enumerate(points)]:
        if story.get("kind") == "witness" and brief is not None:
            item = given.get(story.get("material"))
            problems.need(item and item.get("origin") == "user" and item.get("given") and item.get("anonymized") is True,
                          f"{name}: 현장의 이야기는 사용자가 건넨 글(준비서 materials의 kind witness, origin user, given)에 있고 이름과 사정을 가렸다고 확인한 것(anonymized: true)만 씁니다.")
    signatures = {(bool(point.get("context")), bool(point.get("imagine")), bool(point.get("rest")), bool(point.get("story")),
                   len(point.get("found", [])), len(point.get("links", []))) for point in points}
    problems.prefer(len(points) < 3 or len(signatures) >= 2,
                    "세 말씀이 같은 장을 같은 차례로 갖추었습니다. 틀이 보이면 설교가 아니라 교재로 읽힙니다. 본문이 요구하는 장만 넣어 말씀마다 짜임이 달라지게 하세요.")
    for i, point in enumerate(points):
        problems.prefer(len(mirror_asks(point)) <= 2, f"{ORDINALS[i]}: 나에게 묻는 질문은 둘이면 충분합니다.")
        problems.prefer(sum(1 for link in point.get("links", []) if link.get("with") != "rest") <= 2,
                        f"{ORDINALS[i]}: 다른 성경을 따로 펴는 장이 셋 이상입니다. 같은 요지를 거듭 확인하는 본문은 빼거나 찾아보니에 붙이세요.")
    if v5:   # 이야기는 찾아 확인한 만큼만 있다. 수를 채우려고 넣지 않는다.
        problems.prefer(stories >= 1, "말씀에 이야기가 하나도 없습니다. 찾은 기록을 다시 보십시오. 없으면 그대로 둡니다.")
    else:
        problems.need(stories >= 2, "포인트 가운데 둘 이상에 이야기를 넣으세요. 설명만 이어지면 읽는 사람이 자기 삶으로 옮기지 못합니다. '그 사람의 자리에서'도 이야기로 셉니다.")
    problems.need(links >= 2, "다른 성경 본문을 둘 이상 함께 읽으세요. 준비서에서 확인한 본문을 씁니다.")
    problems.need(churches >= 2, "정론: 교회가 함께 고백해 온 것(church)을 두 말씀 이상에서 말하세요.")
    problems.need(practices >= 2, "정행: 믿는 대로 사는 법(practice)을 두 말씀 이상에서 말하세요.")
    for index, item in enumerate(world):
        if item.get("unit") == "scene":
            problems.need(index in voiced_world, f"준비서의 배경 '{item.get('fact', '')[:24]}…'을 그때 그 자리(scene)에서 말하세요. 조사한 것이 사라지면 안 됩니다.")
    apply = message.get("apply") or {}
    for key, name in APPLY:
        part = apply.get(key) or {}
        size = len("".join(paragraphs(part.get("say"))))
        low, high = (80, 450) if key == "personal" else (120, 800)
        problems.need(low <= size <= high, f"현대 적용 '{name}'(apply.{key}.say)을 {low}~{high}자로 쓰세요. 지금 {size}자."
                      + (" 말씀마다 한 권면을 되풀이하지 말고 하루의 흐름으로 한 번만 묶습니다." if key == "personal" else ""))
    problems.need(paragraphs((apply.get("public") or {}).get("limit")),
                  "현대 적용 '세상 속에서'에는 이 본문이 정해 주지 않는 것이 무엇인지 한 문장(apply.public.limit)을 적으세요. 내 생각을 본문의 명령처럼 말하지 않기 위해서입니다.")
    hook_chars = len("".join(paragraphs((message.get("hook") or {}).get("body"))))
    problems.prefer(hook_chars <= 650, f"들어가는 이야기가 {hook_chars}자입니다. 길면 본문에 닿기 전에 지칩니다. 본문의 물음으로 이어지는 대목만 남기세요.")
    problems.need(contexts >= 1, "앞뒤 문맥(context)을 한 번은 읽으세요. 본문 바로 앞이나 뒤의 절이 이 말씀을 어떻게 밝혀 주는지입니다.")
    problems.need(len(states) >= 3, "포인트의 for에 서로 다른 처지의 사람을 셋 이상 적으세요. 한 사람의 사정에만 묶이지 않게 합니다.")

    gospel = message.get("gospel") or {}
    problems.need(gospel.get("text") and gospel.get("where"),
                  "하나님이 먼저 하신 일을 말한 문장(gospel.text)과 그 자리(gospel.where)를 적으세요. 권면만 있고 은혜가 없으면 도덕 훈계가 됩니다.")
    if gospel.get("text"):
        flat = re.sub(r"\s+", "", "".join(text for _, texts in segments(message) for text in texts))
        problems.need(re.sub(r"\s+", "", gospel["text"]) in flat, "gospel.text는 원고에 실제로 있는 문장이어야 합니다.")

    closing = message.get("closing") or {}
    problems.need(len(paragraphs(closing.get("recap"))) == len(points), "맺음의 recap은 포인트마다 한 줄씩 되짚습니다.")
    problems.need(closing.get("response") in RESPONSES, f"맺음의 response는 {sorted(RESPONSES)} 중 하나입니다.")
    prayer = " ".join(paragraphs(closing.get("prayer")))
    problems.need(2 <= len(sentences(prayer)) <= 7, "맺음 기도는 읽는 사람이 그대로 드릴 수 있게 2~7문장으로 씁니다.")
    problems.need(closing.get("blessing"), "맺음의 축복 한 문장(blessing)이 필요합니다.")
    problems.prefer(paragraphs(closing.get("echo")), "맺음에서 들어가는 이야기로 한 번 돌아오세요(closing.echo). 처음의 물음에 본문이 준 답을 두세 문장으로 말하면 한 편이 하나로 묶입니다.")
    recap = paragraphs(closing.get("recap"))
    if len(recap) >= 2:
        heads = {line.split()[0] for line in recap if line.split()}
        tails = {line.rstrip(".").split()[-1] for line in recap if line.split()}
        problems.prefer(len(heads) == 1 or len(tails) == 1, "recap의 줄들이 같은 말머리나 같은 끝말로 묶이면 기억에 남습니다.")

    parts = segments(message)
    prose = "\n".join(text for _, texts in parts for text in texts)
    all_sentences = sentences(prose)
    total = sum(len(text) for _, texts in parts for text in texts)
    stats = {"chars": total, "sentences": len(all_sentences)}
    problems.need(BUDGET["chars"][0] <= total <= BUDGET["chars"][1], f"전체 분량은 {BUDGET['chars'][0]}~{BUDGET['chars'][1]}자입니다. 지금 {total}자.")
    if all_sentences:
        lengths = [len(text) for text in all_sentences]
        stats["medianSentence"] = statistics.median(lengths)
        stats["longShare"] = round(sum(length > 70 for length in lengths) / len(lengths), 3)
        stats["questionShare"] = round(sum(text.endswith("?") for text in all_sentences) / len(lengths), 3)
        stats["permissionShare"] = round(sum(bool(re.search(r"수(도)? 있습니다\.?$", text)) for text in all_sentences) / len(lengths), 3)
        stats["address"] = prose.count("여러분")
        problems.need(stats["medianSentence"] <= BUDGET["median_sentence"], f"문장이 깁니다. 중앙값 {stats['medianSentence']}자, 기준 {BUDGET['median_sentence']}자 이하.")
        problems.need(stats["longShare"] <= BUDGET["long_sentence_share"], f"70자를 넘는 문장이 {stats['longShare']:.0%}입니다. 두 문장으로 나누세요.")
        problems.need(stats["questionShare"] >= BUDGET["question_share"], f"읽는 사람에게 묻는 문장이 {stats['questionShare']:.0%}뿐입니다.")
        problems.need(stats["permissionShare"] <= BUDGET["permission_share"],
                      f"'~수 있습니다'로 끝나는 문장이 {stats['permissionShare']:.0%}입니다. 허락하는 말을 권하는 말로 바꾸세요.")
        problems.need(stats["address"] >= BUDGET["address_min"], "'여러분'이라고 부르는 말이 너무 적습니다. 처음부터 끝까지 한 사람이 건네는 설교입니다.")
        letters = max(1, len(re.sub(r"\s", "", prose)))
        stepping = [text for text in all_sentences if HEDGE.search(text)]
        stats["hedgesPer10k"] = round(len(HEDGE.findall(prose)) / letters * 10000, 1)
        stats["negationsPer1k"] = round(len(NEGATION.findall(prose)) / letters * 1000, 1)
        problems.prefer(stats["hedgesPer10k"] <= BUDGET["hedges_per_10k"],
                        f"물러서는 말이 만 자에 {stats['hedgesPer10k']}번입니다(실제 설교 0.2번). 본문이 그 일을 말하는 곳이 아니면, 말하지 않을 것을 밝히는 문장을 빼고 "
                        f"말할 것을 말하십시오: " + " / ".join(text[:60] for text in stepping[:5]))
        stats["evenShare"] = round(sum(25 <= length <= 45 for length in lengths) / len(lengths), 3)
        problems.prefer(stats["evenShare"] <= BUDGET["even_share"],
                        f"문장의 {stats['evenShare']:.0%}가 25~45자입니다(시험한 열세 편 평균 49%). 길이 기준에 맞춰 고르게 채우면 읽어 주는 글로 들립니다. "
                        "열두 자 안쪽의 짧은 문장으로 끊고, 풀어야 할 곳은 길게 풀어 숨을 다르게 하십시오.")
        reporting = [text for text in all_sentences if REPORTING.search(text)]
        stats["reportingPer1k"] = round(len(reporting) / letters * 1000, 1)
        problems.prefer(stats["reportingPer1k"] <= BUDGET["reporting_per_1k"],
                        f"본문이 무엇을 하는지 보고하는 문장이 천 자에 {stats['reportingPer1k']}번입니다(시험한 열세 편 평균 0.8번). '편지는 …라고 말합니다', "
                        "'8절에는 …이 놓입니다' 대신 그 말을 직접 하십시오: " + " / ".join(text[:44] for text in reporting[:4]))
        stats["addressPer1k"] = round(stats["address"] / letters * 1000, 1)
        problems.prefer(stats["addressPer1k"] <= BUDGET["address_per_1k"],
                        f"'여러분'이 천 자에 {stats['addressPer1k']}번입니다(실제 설교 3.4번). 수를 채우려고 문장 앞에 끼우면 기계가 쓴 글로 들립니다. 묻거나 권할 때만 부르십시오.")
        long_paragraphs = [text for _, texts in parts for text in texts if len(text) >= 60]
        pairs = [{text[k:k + 3] for k in range(len(text) - 2)} for text in (re.sub(r"\s", "", text) for text in long_paragraphs)]
        twice = [(long_paragraphs[a], long_paragraphs[b]) for a in range(len(pairs)) for b in range(a + 1, len(pairs))
                 if len(pairs[a] & pairs[b]) / max(1, len(pairs[a] | pairs[b])) >= BUDGET["echo_overlap"]]
        stats["echoedParagraphs"] = len(twice)
        problems.prefer(not twice, "같은 말을 두 번 한 문단이 있습니다. 한쪽을 지우거나 새로 말할 것을 담으십시오: "
                        + " / ".join(f"'{first[:28]}…' 와 '{second[:28]}…'" for first, second in twice[:4]))
        problems.prefer(stats["negationsPer1k"] <= BUDGET["negations_per_1k"],
                        f"아니라고 맺는 서술이 천 자에 {stats['negationsPer1k']}번입니다(실제 설교 3.2번). '~이 아니라 ~'는 읽는 사람이 정말 그렇게 잘못 읽을 때만 쓰고, "
                        "나머지는 그렇다고 바로 말하십시오.")
    # The sermons the voice was learned from are carried in data/voice. A manuscript may sound like them;
    # it may not carry their sentences. Scripture, which both quote, is left out of the comparison.
    try:
        import voice
        heard = FORMULA.sub(" 〃 ", prose) if v5 else prose   # 5판: 예배에서 누구나 쓰는 축원 문구는 끊어 놓고 견준다
        carried = voice.borrowed(heard, [verse.get("text", "") for verse in verse_index(packets).values()]) if voice.available() else None
    except (OSError, ValueError, KeyError):
        carried = None
    if carried is not None:
        stats["carriedOver"] = len(carried)
        for run in carried:
            line = (f"설교 원문과 {run['letters']}글자가 같습니다({run['sermon']}): '{run['text'][:40]}'. 목소리를 듣고 배우되 문장은 새로 씁니다.")
            (problems.errors if run["letters"] >= voice.BLOCK else problems.warnings).append(line)
    shares = {name: round(sum(len(text) for text in texts) / total, 3) if total else 0 for name, texts in parts}
    stats["shares"] = shares
    world_chars = sum(len(text) for card in message.get("scene", []) for text in paragraphs(card.get("body"))) + sum(len(text) for point in points for text in then_text(point))
    stats["worldShare"] = round(world_chars / total, 3) if total else 0
    problems.need(stats["worldShare"] >= BUDGET["world_share"],
                  f"그때 그 자리와 '그때 사람들에게는'이 전체의 {stats['worldShare']:.0%}입니다. {BUDGET['world_share']:.0%} 이상으로 그리세요. 본문의 세계가 얕으면 뜻도 얕게 들립니다.")
    for name, share in shares.items():
        low, high = {"맺으며": (0.02, 0.12), "들어가며": (0.10, 0.28), "오늘": (0.05, 0.16)}.get(name, (0.14, 0.36))
        problems.prefer(low <= share <= high, f"{name}의 분량이 {share:.0%}입니다. 세 포인트는 비슷한 무게로 둡니다.")
    problems.need(not RESEARCH_ONLY.search(prose), "교단과 교리 문헌 이름은 원고에 쓰지 않습니다. 한 목소리로 말하고, 전통별 문헌은 준비서에서 화면으로 펼쳐집니다.")
    problems.need(not GRAMMAR.search(prose), "문법 용어는 쓰지 않습니다. 뜻만 건넵니다.")
    problems.need(not ORIGINAL_SCRIPT.search(prose), "원어 글자는 원고에 쓰지 않습니다. 낱말 카드가 준비서에서 원어를 보여 줍니다. 필요하면 한글로 소리를 적습니다.")

    if brief is not None:
        covered = {item.get("item"): item for item in message.get("briefCoverage", [])}
        for item in brief.get("mustKeep", []):
            entry = covered.get(item["id"])
            problems.need(entry and (entry.get("where") or entry.get("reason")),
                          f"준비서의 '{item['id']}'({item.get('thought', '')[:30]}…)를 어디서 말했는지, 뺐다면 왜 뺐는지 briefCoverage에 적으세요.")
        problems.need(len(message.get("doctrine", [])) >= 2,
                      "원고가 하나님과 믿음에 관해 단정한 문장을 doctrine에 적고, 각각 준비서의 어느 공통 범위(ground)에 서 있는지 밝히세요.")
        problems.need(gospel.get("ground") in ground_ids, "gospel.ground에 준비서 공통 범위의 id를 적으세요.")
        for claim in message.get("doctrine", []):
            problems.need(claim.get("ground") in ground_ids, f"교리 문장 '{claim.get('text', '')[:30]}…'의 근거가 준비서의 공통 범위에 없습니다.")
    if v5:
        check5(message, packets, brief, problems, stats)
    return problems, stats


def check_brief(brief, packets):
    """The brief is the bridge: what research found, narrowed to what the sermon may and must say."""
    problems = Problems()
    verses = verse_index(packets)
    units = brief.get("units", [])
    knots = brief.get("knots", [])
    problems.need(knots, "이 단락이 어디서 막히는지(knots)를 하나 이상 진단하세요.")
    for knot in knots:
        problems.need(knot.get("type") in KNOTS, f"매듭의 종류는 {sorted(KNOTS)} 중 하나입니다.")
        problems.need(knot.get("where") and knot.get("finding"), "매듭마다 어느 말에서 막히는지(where)와 조사로 알게 된 것(finding)을 적으세요.")
        problems.need(knot.get("evidence"), f"매듭 '{knot.get('where')}': 근거 파일이나 출처(evidence)가 필요합니다.")
        cited = knot.get("verses", [])
        problems.need(all(verse_id in verses for verse_id in cited),
                      f"매듭 '{knot.get('where')}': verses에 적은 절을 reader.py passage로 받아 --evidence에 주세요.")
        if knot.get("type") in KNOTS_WITH_VERSES:
            problems.need(cited, f"매듭 '{knot.get('where')}': 이 매듭이 기대는 다른 절을 verses에 적으세요. 관주 표나 용례 표는 그 절이 있다는 것만 알려 줍니다. 무슨 말을 하는지는 받아 온 본문으로 확인합니다.")
        problems.need(isinstance(knot.get("unit"), int) and 0 <= knot["unit"] < max(1, len(units)),
                      f"매듭 '{knot.get('where')}': 몇째 토막의 일인지 unit에 0부터 세어 적으세요. 그 포인트에서 말하게 됩니다.")
    problems.need(2 <= len(units) <= 4, "단락을 본문 순서대로 세 토막(units) 내세요. 둘이나 넷이면 까닭을 boundary에 적습니다.")
    world = brief.get("world", [])
    problems.need(len(world) >= 4 and len({item.get("kind") for item in world}) >= 3,
                  f"본문의 세계(world)를 넷 이상, 세 종류 이상 조사하세요. 종류는 {sorted(WORLD_KINDS)}입니다. 그 사람들이 누구였고 어디서 무슨 일 뒤에 이 말을 들었는지입니다.")
    for item in world:
        name = f"배경 '{item.get('fact', '')[:20]}…'"
        problems.need(item.get("kind") in WORLD_KINDS and item.get("fact") and len(item["fact"]) <= 280, f"{name}: kind와 사실(fact, 280자 이내)을 적으세요.")
        problems.need(item.get("unit") == "scene" or (isinstance(item.get("unit"), int) and 0 <= item["unit"] < max(1, len(units))),
                      f"{name}: 어디서 말할지 unit에 적으세요. 들어가는 장면이면 \"scene\", 말씀이면 0부터 센 차례입니다.")
        cited = item.get("verses", [])
        problems.need(all(verse_id in verses for verse_id in cited), f"{name}: verses에 적은 절을 reader.py passage로 받아 --evidence에 주세요.")
        source = item.get("source") or {}
        sourced = bool(source.get("label") and source.get("url") and len(item.get("checked", "")) >= 15)
        problems.need(cited or sourced, f"{name}: 성경의 절(verses)이나 직접 연 출처(source.label, source.url)와 확인한 내용(checked)이 필요합니다. 아는 대로 쓰지 않습니다.")
        problems.need(not source or sourced, f"{name}: 출처를 적었으면 주소와 확인한 내용(checked)까지 적으세요.")
        if item.get("today"):
            problems.need(len(item["today"]) <= 160 and item.get("todayBasis"),
                          f"{name}: 오늘로 치면(today)은 160자 이내로 쓰고, 어떻게 견주었는지(todayBasis: 계산식이나 닮은 점)를 적으세요. 비유이지 사실이 아닙니다.")
    problems.need(any(item.get("unit") == "scene" for item in world), "들어가는 장면(unit: \"scene\")에서 말할 배경이 하나 이상 있어야 합니다.")
    problems.need(sum(any(item.get("unit") == index for item in world) for index in range(len(units))) >= min(2, len(units)),
                  "말씀 둘 이상에 그 말씀의 배경(world의 unit)이 있어야 합니다. 포인트 안에서도 그때 사람들에게 이 말이 어떻게 들렸는지 말합니다.")
    problems.prefer(any(item.get("today") for item in world), "배경 가운데 하나는 오늘의 것에 견주어 보세요(today). 돈, 거리, 사람의 자리가 견주기 좋습니다.")
    problems.prefer(any(isinstance(item.get("source"), dict) and item["source"].get("url") for item in world),
                    "배경이 모두 성경 절에서만 나왔습니다. 그 도시, 그 풍습, 그 돈의 크기 가운데 하나는 성경 밖 자료를 열어 확인하세요(sources.md의 \"본문의 세계를 조사할 때 여는 곳\"). "
                    "절에 종류 이름만 붙이면 본문의 세계를 조사한 것이 아닙니다.")
    passage_ids = [verse["id"] for verse in packets[0].get("verses", [])] if packets else []
    explained = set(brief.get("setting", []))
    for unit in units:
        problems.need(set(unit.get("verses", [])) <= set(unit.get("covers", unit.get("verses", []))), "토막이 붙드는 절(verses)은 그 토막이 풀이하는 절(covers) 안에 있어야 합니다.")
        explained.update(unit.get("covers", unit.get("verses", [])))
    missing = [verse_id for verse_id in passage_ids if verse_id not in explained]
    problems.need(not missing, f"단락의 모든 절을 풀이합니다. {missing}를 어느 토막이 풀이하는지 units[].covers에 적으세요. 장면만 여는 절이면 setting에 적습니다.")
    misreadings = brief.get("misreadings", [])
    problems.need(misreadings, "이 본문이 자주 잘못 읽히는 곳(misreadings)을 하나 이상 적으세요. 원고가 그 말씀의 '오해하지 마십시오'에서 막습니다.")
    for item in misreadings:
        problems.need(isinstance(item.get("unit"), int) and 0 <= item["unit"] < max(1, len(units)) and item.get("wrong") and item.get("right"),
                      "misreadings에는 몇째 토막의 일인지(unit), 잘못 읽는 말(wrong), 바로잡는 말(right)을 적으세요.")
        cited = item.get("verses", [])
        problems.need(cited and all(verse_id in verses for verse_id in cited),
                      f"오해 '{item.get('wrong', '')[:20]}…': 바로잡는 근거가 되는 절(verses)을 받아 --evidence에 주세요. 성경으로 바로잡습니다.")
    last = (0, 0)
    for unit in units:
        ids = unit.get("verses", [])
        problems.need(ids and all(verse_id in verses for verse_id in ids), "토막의 절은 확인한 본문 파일에 있어야 합니다.")
        problems.need(unit.get("feature") and unit.get("observation"), "토막마다 절의 무엇을 붙잡는지(feature)와 눈여겨볼 것(observation)을 적으세요.")
        if ids and ids[0] in verses:
            problems.need(verse_number(ids[0]) >= last, "토막은 본문 순서대로 놓습니다.")
            last = verse_number(ids[0])
    problems.need(len(brief.get("links", [])) >= 3, "함께 읽을 본문(links)을 셋 이상 확인하세요. crossrefs.py 결과에서 고르고 각 본문을 열어 관계를 적습니다.")
    for link in brief.get("links", []):
        if not isinstance(link, dict):
            problems.need(False, "links의 항목은 {verseId, relation, why, basis} 객체입니다.")
            continue
        problems.need(link.get("verseId") in verses, f"함께 읽을 {link.get('verseId')}를 reader.py passage로 확인해 --evidence에 주세요.")
        problems.need(link.get("relation") in RELATIONS and link.get("why") and link.get("basis"),
                      "함께 읽을 본문마다 관계(relation), 까닭(why), 근거(basis: 관주 표의 표 수, 문맥, 교리 문헌)를 적으세요.")
    ground = brief.get("commonGround", [])
    problems.need(len(ground) >= 2, "전통들이 함께 말하는 범위(commonGround)를 둘 이상 적으세요. 원고의 교리 문장은 이 안에서만 나옵니다.")
    for item in ground:
        backed = [name for name in TRADITIONS if source_label((item.get("sources") or {}).get(name))]
        problems.need(item.get("id") and item.get("statement") and len(backed) >= 2,
                      f"공통 범위 '{item.get('id')}': 두 전통 이상의 문헌 위치가 필요합니다. 한 전통만 말하는 내용은 distinct에 둡니다.")
    for item in ground:
        word = CONTESTED.search(item.get("statement", ""))
        backed = [name for name in TRADITIONS if source_label((item.get("sources") or {}).get(name))]
        problems.prefer(not word or len(backed) == len(TRADITIONS),
                        f"공통 범위 '{item.get('id')}': '{word.group(0) if word else ''}'는 전통 사이에 다투는 주제입니다. 네 전통의 문헌이 모두 그렇게 말하는 것을 확인하지 못했다면 distinct에 전통별로 두세요.")
    # A common statement can avoid every contested word and still rest on the articles where the traditions part:
    # justification, effectual calling and election, perseverance, merit. The wording may be common; a reviewer must open them.
    for item in ground:
        loci = [f"{TRADITIONS[name]}: {source_label(source)[:34]}" for name, source in (item.get("sources") or {}).items()
                if name in TRADITIONS and CONTESTED_LOCI.search(source_label(source))]
        problems.prefer(not loci, f"공통 범위 '{item.get('id')}'의 근거가 전통 사이에 다투는 주제의 조항입니다({' / '.join(loci)}). "
                                  "문장이 그 조항들이 함께 말하는 데까지만 말하는지 검토자가 조항을 열어 확인하고, 갈리는 내용은 distinct에 둡니다.")
    for item in brief.get("distinct", []):
        for other in ground:
            label = source_label((other.get("sources") or {}).get(item.get("tradition")))
            own = stems(item.get("statement", ""))
            problems.prefer(not label or len(own) < 5 or len(own & stems(label)) / len(own) < 0.6,
                            f"distinct의 {TRADITIONS.get(item.get('tradition'), '')} 항이 공통 범위 '{other.get('id')}'의 같은 전통 문헌 요지와 겹칩니다. 요지에는 공통 문장을 받치는 부분만, distinct에는 그 너머만 적으세요.")
        problems.need(item.get("tradition") in TRADITIONS and item.get("statement") and source_label(item.get("source")),
                      "distinct에는 한 전통이 더 말하는 내용마다 tradition, statement, source를 적으세요.")
    problems.need(brief.get("mustKeep"), "쉽게 쓰다가 빠뜨리면 안 되는 어려운 생각(mustKeep)을 하나 이상 적으세요.")
    for item in brief.get("mustKeep", []):
        problems.need(item.get("id") and item.get("thought") and item.get("source"), "mustKeep마다 id, 생각, 출처가 필요합니다.")
    paths = brief.get("widenPaths", [])
    problems.need(len(paths) == len(units) and all(2 <= len(path.get("steps", [])) <= 3 and path.get("basis") for path in paths),
                  "토막마다 글자 뜻에서 마음의 태도까지 가는 길(widenPaths)과 그 근거를 적으세요.")
    problems.need(len(set(brief.get("audienceStates", []))) >= 3, "이 말씀을 듣는 서로 다른 처지의 사람(audienceStates)을 셋 이상 적으세요.")
    parallels = parallel_index(packets)
    words = brief.get("words", [])
    focus = brief.get("focus")
    for unit in units:
        for verse_id in unit.get("verses", []):
            if parallels.get(verse_id):
                problems.need(any(word.get("verseId", focus) == verse_id for word in words),
                              f"{verse_id}: 포인트가 붙드는 절마다 눌러 볼 낱말(words)을 하나 이상 적으세요.")
    for word in words:
        verse_id = word.get("verseId", focus)
        verse = verses.get(verse_id)
        problems.need(verse is not None and word.get("quote") and word["quote"] in (verse or {}).get("text", ""),
                      f"낱말 '{word.get('quote')}'이 {verse_id} 본문에 글자 그대로 있어야 합니다.")
        problems.need(word.get("note") and len(word["note"]) <= 90, f"낱말 '{word.get('quote')}': 뜻을 90자 이내 한 줄(note)로 적으세요.")
        for role in ("english", "original"):
            other = parallels.get(verse_id, {}).get(role)
            if other and word.get(role):
                problems.need(word[role] in other["text"], f"낱말 '{word.get('quote')}': {role} 문구 '{word[role]}'가 {other['id']} 본문과 맞지 않습니다. 본문 파일의 글자를 그대로 옮기세요.")
    return problems


# ---------------------------------------------------------------- 5판 (1.1): 뜻 없는 말

PAIRS_FILE = Path(__file__).resolve().parents[1] / "data" / "hangul-pairs.txt"
HANGUL_RUN = re.compile(r"[가-힣]+")
_PAIRS = None


def hangul_pairs():
    """{'1': syllables, '2': neighbours, '^': first two, '$': last two} from data/hangul-pairs.txt; None when the file is missing."""
    global _PAIRS
    if _PAIRS is None:
        if not PAIRS_FILE.exists():
            return None
        table = {"1": set(), "2": set(), "^": set(), "$": set()}
        for line in PAIRS_FILE.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            head, _, tail = line.partition("\t")
            if head == "1":
                table["1"].update(tail)
            elif len(head) == 2 and head[0] in table:
                table[head[0]].update(head[1] + second for second in tail)
        # A particle or an ending meets every stem: (the final consonant of the syllable before it, the syllable) is what the list must know.
        table["tail"] = {(final(pair[0]), pair[1]) for pair in table["2"] if pair[1] in ENDINGS}
        _PAIRS = table
    return _PAIRS


# First syllables of particles and endings (조사와 어미). Where a stem meets one of these the pair itself may be unseen
# (며칠+처럼, 나눔+으로, 겨냥+합니다, 짚+습니다) while the meeting is ordinary Korean.
ENDINGS = set("처럼으로부터입니다에서합습됩했하해한할함이가은는을를도의와과만까조마밖뿐께고며면게지기던든요죠잖였었았겠시십셨세"
              "라랑야예엔되된될돼됐인일임나냐건들짜대째보같씩쯤")


def final(letter):
    """The final consonant of a Hangul syllable as a number (0 when it has none)."""
    return (ord(letter) - 0xAC00) % 28


def strangeness(word, table):
    """0 when every letter pair of the eojeol is one Korean text uses; 1 for an unseen pair; 2 for a letter never seen at all."""
    score = 0
    for k, letter in enumerate(word):
        if letter in table["1"]:
            continue
        bare = chr(ord(letter) - final(letter))
        if final(letter) == 17 and word[k + 1:k + 2] == "니" and bare in table["1"]:
            continue                                  # 뜹니다, 켭니다: 뜨 + -ㅂ니다
        if final(letter) == 20 and (ord(letter) - 0xAC00) // 28 % 21 in (1, 6, 9, 10, 11, 14):
            score = max(score, 1)                     # 다퉜습니까: 투 + 었, a contraction the list may not hold
            continue
        return 2
    for k in range(len(word) - 1):
        a, b = word[k], word[k + 1]
        if a + b in table["2"]:
            continue
        if final(a) == 17 and b == "니":         # the ㅂ of -ㅂ니다 sits on the stem
            continue
        if final(b) == 17 and b != "습" and word[k + 2:k + 3] == "니" and a + chr(ord(b) - 17) in table["2"]:
            continue                                  # 머뭅니다: 머무 + -ㅂ니다
        if b in ENDINGS and (final(a), b) in table["tail"] and not (final(a) == 8 and b == "습"):   # ㄹ never meets 습니다 (삽니다, not 살습니다)
            continue
        if (k >= 1 and k + 2 < len(word) and b not in ENDINGS and b not in "어아"
                and word[k - 1:k + 1] in table["$"] and word[k + 1:k + 3] in table["^"]):
            continue                                  # 낙인|찍지, 책망|거리로: two words written as one
        return 1
    return score


def brief_names(brief):
    """Eojeol of the brief that the pair list does not know: names and transliterations (materials, word sounds, world, source labels)."""
    table = hangul_pairs()
    texts = []
    for item in (brief or {}).get("materials", []) or []:
        if isinstance(item, dict):
            texts += [item.get("title", ""), item.get("given", ""), source_label(item.get("source"))]
            texts += [text for text in (item.get("facts") or []) if isinstance(text, str)]
    for item in (brief or {}).get("words", []) or []:
        if isinstance(item, dict):
            texts += [item.get("sound", ""), item.get("note", "")]
    for item in (brief or {}).get("world", []) or []:
        if isinstance(item, dict):
            texts += [item.get("fact", ""), item.get("today", ""), source_label(item.get("source"))]
    for item in (brief or {}).get("commonGround", []) + (brief or {}).get("distinct", []):
        if isinstance(item, dict):
            texts += [source_label(source) for source in (item.get("sources") or {}).values()] + [source_label(item.get("source"))]
    words = {word for text in texts if isinstance(text, str) for word in HANGUL_RUN.findall(text)}
    return {word for word in words if len(word) >= 2 and table and strangeness(word, table)}


def named(word, names):
    """The eojeol shares its stem with a name in the brief (바흠 / 바흠은 / 바흠이)."""
    for name in names:
        common = 0
        for a, b in zip(word, name):
            if a != b:
                break
            common += 1
        if common >= 2 and common >= len(name) - 1:
            return True
    return False


def nonsense(texts, brief, problems):
    """Sentences whose eojeol use letter pairs no Korean text uses: two in one sentence block, one is a warning."""
    table = hangul_pairs()
    if table is None:
        problems.warnings.append("data/hangul-pairs.txt가 없어 뜻 없는 말 찾기를 건너뛰었습니다. 검토자가 끝까지 읽어 글자가 뭉개진 곳을 찾으십시오.")
        return {"blocked": [], "warned": []}
    names = brief_names(brief)
    found = []
    for text in texts:
        for sentence in sentences(text) if isinstance(text, str) else []:
            odd = [(word, strangeness(word, table)) for word in HANGUL_RUN.findall(sentence)]
            found.append((sentence, [(word, score) for word, score in odd if score and not named(word, names)]))
    # A word the writer chose comes back (핏줄, 말실수, 외식자); a slip of the letters does not. An unseen pair whose stem
    # stands in two or more sentences is the writer's vocabulary, not a broken word.
    recurring = {}
    for _, odd in found:
        for stem in {word[:2] for word, score in odd if score == 1}:
            recurring[stem] = recurring.get(stem, 0) + 1
    blocked, warned = [], []
    for sentence, odd in found:
        odd = [(word, score) for word, score in odd if score == 2 or recurring.get(word[:2], 0) < 2]
        if odd:
            if sum(score for _, score in odd) >= 2:
                blocked.append((sentence, [word for word, _ in odd]))
            else:
                warned.append((sentence, [word for word, _ in odd]))
    for sentence, words in blocked:
        problems.errors.append(f"뜻이 통하지 않는 문장입니다. 글자가 뭉개진 것 같습니다('{'·'.join(words)}'): '{sentence[:80]}'. 그 문단을 다시 쓰고 다시 읽으십시오.")
    if warned:
        problems.warnings.append("뜻이 통하지 않는 말일 수 있습니다. 글자가 뭉개졌는지 보십시오: "
                                 + " / ".join(f"'{'·'.join(words)}' ({sentence[:40]}…)" for sentence, words in warned[:8]))
    return {"blocked": blocked, "warned": warned}


# ---------------------------------------------------------------- 5판 (1.1): 준비서

def plain(text):
    """글자만 남긴다. 띄어쓰기와 문장 부호, 따옴표 꼴이 달라도 같은 말이면 같다."""
    return re.sub(r"[^가-힣A-Za-z0-9]", "", text or "")


def slot_of(fits):
    """이야기가 들어갈 자리: "hook"이나 말씀의 차례(0부터). 현장의 이야기는 "첫째 포인트"처럼 적기도 한다."""
    if fits == "hook" or fits in ("도입", "들어가며"):
        return "hook"
    if isinstance(fits, int) and not isinstance(fits, bool):
        return fits
    if isinstance(fits, str):
        for n, word in enumerate(ORDINALS):
            if fits.startswith(word):
                return n
    return None


def slot_name(slot):
    return "들어가는 이야기" if slot == "hook" else f"{ORDINALS[slot]} 말씀의 이야기" if isinstance(slot, int) and 0 <= slot < len(ORDINALS) else f"자리 {slot!r}"


def materials_by_id(brief):
    return {item.get("id"): item for item in (brief or {}).get("materials", []) or [] if isinstance(item, dict) and item.get("id")}


def check_story5(story, label, brief, problems, hook=False):
    """5판의 이야기: 준비서 재료(materials)에서 온 것만. 출처는 재료에 있고 원고에 따로 적지 않는다."""
    kind = story.get("kind")
    if kind == "scene":
        problems.need(False, f"{label}: 지어낸 장면은 1.1에서 없앴습니다. 이야기는 지어내지 않습니다. 웹 검색 도구로 찾아 원문을 열어 확인하고 준비서의 이야기 재료에 적으십시오. "
                             + ("들어가는 이야기는 반드시 찾습니다." if hook else "끝내 없으면 이 이야기를 빼고 그 자리를 비웁니다."))
        return
    problems.need(kind in MATERIAL_KINDS, f"{label}: kind는 {sorted(MATERIAL_KINDS)} 가운데 하나입니다.")
    problems.need(paragraphs(story.get("body")), f"{label}: 이야기 본문이 비었습니다.")
    if kind == "witness":
        problems.need(story.get("material"), f"{label}: 현장의 이야기(witness)는 준비서 materials에 적힌 것만 씁니다. 그 id를 material에 적으세요. 받은 것이 없으면 지어내지 않습니다.")
        return
    problems.need(story.get("material"), f"{label}: material에 준비서 이야기 재료(materials)의 id를 적으세요. 출처와 사실은 그 재료에서 옵니다.")
    problems.prefer(not story.get("source"), f"{label}: 원고에 source를 따로 적지 않습니다. 화면의 출처 줄은 준비서 재료의 source.label과 url에서 나옵니다. 이 칸을 지우세요.")
    if brief is None or not story.get("material"):
        return
    item = materials_by_id(brief).get(story["material"])
    problems.need(item is not None and item.get("kind") in MATERIAL_KINDS - {"witness"},
                  f"{label}: '{story['material']}'는 준비서 이야기 재료(materials)에 없습니다. 찾아서 확인한 재료만 씁니다. 재료를 먼저 적고 그 id를 적으세요.")
    if hook and item is not None:
        problems.need(item.get("fits") == "hook", f"{label}: 재료 '{story['material']}'의 fits가 \"hook\"이 아닙니다. 들어가는 이야기는 fits가 \"hook\"인 재료로 엽니다.")


def check_brief5(brief, packets):
    """3판의 준비서 검사를 모두 돌린 뒤 1.1에서 더한 것을 본다: 이야기 재료, 찾은 기록, 본문에서 먼저 찾는 것, 본문 속의 말, 본문 충실 표."""
    problems = check_brief(brief, packets)
    verses = verse_index(packets)
    passage_ids = [verse["id"] for verse in packets[0].get("verses", [])] if packets else []
    passage = set(passage_ids)
    units = brief.get("units", [])

    def inside(verse_id, quote):
        return verse_id in verses and bool(quote) and isinstance(quote, str) and quote in verses[verse_id]["text"]

    problems.need(brief.get("schemaVersion") == 5, "1.1의 준비서는 schemaVersion 5입니다.")

    # ---- 이야기 재료
    materials = brief.get("materials")
    problems.need(isinstance(materials, list), "materials에 찾아서 확인한 이야기 재료를 목록으로 적으세요. 들어가는 이야기는 반드시 찾습니다.")
    materials = [item for item in materials if isinstance(item, dict)] if isinstance(materials, list) else []
    ids = [item.get("id") for item in materials]
    problems.need(len(ids) == len(set(ids)), f"이야기 재료의 id가 겹칩니다: {sorted(i for i in set(ids) if ids.count(i) > 1 and i)}")
    slots = ["hook"] + list(range(max(len(units), 3)))
    filled, given = set(), set()
    for item in materials:
        name = f"이야기 재료 '{item.get('id') or str(item.get('title', ''))[:20]}'"
        kind = item.get("kind")
        if kind == "scene":
            problems.need(False, f"{name}: 이야기는 지어내지 않습니다. 웹 검색 도구로 찾아 원문을 열어 확인하십시오. 끝내 없으면 그 자리를 비웁니다.")
            continue
        problems.need(kind in MATERIAL_KINDS, f"{name}: kind는 {sorted(MATERIAL_KINDS)} 가운데 하나입니다.")
        slot = slot_of(item.get("fits"))
        if kind == "witness":
            problems.need(item.get("id") and item.get("origin") == "user" and item.get("given"),
                          f"{name}: 현장의 이야기는 사용자가 건넌 글만 씁니다. id, origin(\"user\"), given(받은 글 그대로)을 적으세요.")
            if slot is not None:
                given.add(slot)
            continue
        problems.need(item.get("id") and item.get("title"), f"{name}: 재료마다 id와 title이 있어야 합니다. 원고가 id로 부릅니다.")
        fits = item.get("fits")
        problems.need(fits == "hook" or (isinstance(fits, int) and not isinstance(fits, bool) and 0 <= fits < len(slots) - 1),
                      f"{name}: fits에 이 재료가 들어갈 자리를 적으세요. 들어가는 이야기면 \"hook\", 말씀이면 0부터 센 차례(0~2)입니다.")
        source = item.get("source") if isinstance(item.get("source"), dict) else {}
        problems.need(source.get("label"), f"{name}: source.label에 출처의 이름(누가, 어디에, 언제)을 적으세요. 화면의 출처 줄이 됩니다.")
        problems.need(str(source.get("url", "")).startswith("http"), f"{name}: source.url에 직접 연 페이지의 주소(http로 시작)를 적으세요.")
        problems.need(isinstance(source.get("quote"), str) and len(source["quote"].strip()) >= 12,
                      f"{name}: source.quote에 그 페이지에 실제로 있는 문장 한 줄을 글자 그대로 옮기세요(12자 이상). sources.py verify가 이 문장으로 주소를 확인합니다.")
        problems.need(source.get("checked"), f"{name}: source.checked에 무엇을 열어 어떤 사실을 확인했는지 적으세요.")
        facts = item.get("facts")
        problems.need(isinstance(facts, list) and any(isinstance(fact, str) and fact.strip() for fact in facts),
                      f"{name}: facts에 그 페이지에서 확인한 사실을 하나 이상 글의 목록으로 적으세요. 원고는 여기 적힌 사실만 말합니다.")
        if slot is not None:
            filled.add(slot)
    problems.need("hook" in filled or any(item.get("kind") == "witness" for item in materials),
                  "들어가는 이야기의 재료(fits: \"hook\")가 하나 이상 있어야 합니다. 들어가는 이야기는 반드시 찾습니다. 웹 검색 도구로 찾고 원문을 열어 확인하십시오.")

    # ---- 찾은 기록
    search = brief.get("storySearch")
    problems.need(isinstance(search, list), "storySearch에 자리마다(\"hook\", 0, 1, 2) 찾은 기록을 {for, queries, opened, none}으로 적으세요. 찾아본 것이 남아야 검토자가 다시 봅니다.")
    recorded = set()
    for record in search if isinstance(search, list) else []:
        record = record if isinstance(record, dict) else {}
        slot = record.get("for")
        name = f"찾은 기록({slot_name(slot)})"
        problems.need(slot == "hook" or (isinstance(slot, int) and not isinstance(slot, bool) and 0 <= slot < len(slots) - 1),
                      f"{name}: for에 자리를 적으세요. \"hook\"이나 말씀의 차례(0~2)입니다.")
        recorded.add(slot)
        queries = record.get("queries")
        problems.need(isinstance(queries, list) and len([q for q in queries if isinstance(q, str) and q.strip()]) >= 2,
                      f"{name}: 검색한 질의(queries)를 둘 이상 적으세요. 한 질의의 첫 결과로 끝내지 않습니다.")
        opened = record.get("opened")
        problems.need(isinstance(opened, list) and opened, f"{name}: 직접 열어 읽은 페이지(opened)를 하나 이상 {{url, title, verdict}}로 적으세요.")
        for page in opened if isinstance(opened, list) else []:
            page = page if isinstance(page, dict) else {}
            where = f"{name} '{str(page.get('title') or page.get('url') or '')[:30]}'"
            problems.need(str(page.get("url", "")).startswith("http") and page.get("title"), f"{where}: 열어 본 페이지의 url과 title을 적으세요.")
            verdict = page.get("verdict")
            problems.need(verdict in ("씀", "버림"), f"{where}: verdict는 \"씀\"이나 \"버림\"입니다.")
            if verdict == "씀":
                problems.need(page.get("material") in ids, f"{where}: 쓴 페이지면 material에 그 페이지에서 적은 이야기 재료의 id를 적으세요.")
            if verdict == "버림":
                problems.need(page.get("why"), f"{where}: 버린 페이지면 왜 버렸는지(why) 적으세요. 확인할 수 없었는지, 본문과 맞지 않았는지입니다.")
        if slot not in filled and slot not in given:
            problems.need(record.get("none"), f"{name}: 이 자리에 쓸 재료가 없습니다. 찾지 못했으면 none에 까닭을 적고 그 자리를 비웁니다. 지어낸 장면으로 채우지 않습니다.")
    for slot in slots[:1 + max(len(units), 1)]:
        if slot not in given:
            problems.need(slot in recorded, f"{slot_name(slot)}: 찾은 기록(storySearch)이 없습니다. for: {json.dumps(slot)}로 질의 둘 이상과 열어 본 페이지를 적으세요. "
                                                "찾지 못했으면 그 기록의 none에 까닭을 적습니다.")

    # ---- 본문에서 먼저 찾는 것 (2.0의 check_brief4에서 옮김. genre, principle, refrain, plan은 없다)
    repeats = brief.get("repeats")
    problems.need(isinstance(repeats, list) and repeats,
                  "repeats에 본문에서 눈에 띄는 것(되풀이되는 말, 두 번 다르게 말한 곳, 작은 말)을 하나 이상 {what, verses, note}로 적으세요. 선언과 되짚기의 말머리가 여기서 나옵니다.")
    for item in repeats if isinstance(repeats, list) else []:
        cited = item.get("verses", []) if isinstance(item, dict) else []
        problems.need(isinstance(item, dict) and item.get("what") and cited and all(verse_id in verses for verse_id in cited),
                      f"repeats '{item.get('what', '') if isinstance(item, dict) else item}': what과, 그 말이 나오는 받아 온 절(verses)을 적으세요.")
    hearers = brief.get("hearers")
    problems.need(isinstance(hearers, dict) and hearers.get("then") and hearers.get("seat"),
                  "hearers.then에 이 말을 처음 들은 사람을, hearers.seat에 읽는 사람이 그 가운데 누구의 자리에 서는지 적으세요. 하나님이나 예수의 자리에 세우지 않습니다.")
    gods = brief.get("godVerses")
    problems.need(isinstance(gods, list), "godVerses에 단락에서 하나님, 그리스도, 성령이 주어인 절을 모두 {verseId, quote, actor, where}로 적으세요.")
    problems.prefer(not isinstance(gods, list) or gods, "godVerses가 비었습니다. 하나님이 주어인 절이 정말 단락에 하나도 없는지 다시 보십시오.")
    for item in gods if isinstance(gods, list) else []:
        item = item if isinstance(item, dict) else {}
        verse_id = item.get("verseId")
        name = f"godVerses {verse_id}"
        problems.need(verse_id in passage or verse_id in verses, f"{name}: 단락 안의 절이거나 받아 온 절이어야 합니다. reader.py passage로 받아 --evidence에 주세요.")
        problems.need(inside(verse_id, item.get("quote")), f"{name}: quote에 그 절 안의 주어와 동사가 든 문구를 글자 그대로 적으세요.")
        problems.need(item.get("actor"), f"{name}: actor에 그 절의 주어(하나님, 그리스도, 성령)를 적으세요.")
        problems.need(item.get("where") in GOD_WHERE, f"{name}: where는 {sorted(GOD_WHERE)} 가운데 하나입니다. 원고의 어디서 그분의 일로 말할지입니다.")
        if item.get("where") == "지나감":
            problems.need(item.get("why"), f"{name}: 지나가는 절이면 왜 지나가는지 why에 적으세요. 단락에서 가장 무거운 절은 지나가지 않습니다.")
    grace = brief.get("grace")
    if isinstance(grace, dict) and "none" in grace:
        problems.need(grace.get("none"), "grace.none에 본문이 은혜를 받쳐 주지 않는 까닭을 적으세요.")
    else:
        grace = grace if isinstance(grace, dict) else {}
        problems.need(inside(grace.get("verseId"), grace.get("quote")) and paragraphs(grace.get("say")),
                      "grace에 권면 앞에 놓을, 하나님이 먼저 하신 일을 {verseId, quote(절 안의 문구), say(한 문장)}로 적으세요. 본문이 받쳐 주지 않으면 {\"none\": \"까닭\"}으로 적습니다.")
    christ = brief.get("christ") if isinstance(brief.get("christ"), dict) else {}
    problems.need(christ.get("path") in CHRIST_PATHS, f"christ.path는 {sorted(CHRIST_PATHS)} 가운데 하나입니다. 이 본문에서 그리스도로 가는 길입니다.")
    if christ.get("path") == "신약이 인용한 곳":
        cited = christ.get("verses") or []
        problems.need(cited and all(verse_id in verses for verse_id in cited),
                      "christ.path가 \"신약이 인용한 곳\"이면 그 신약의 절을 christ.verses에 적고 reader.py passage로 받아 --evidence에 주세요.")
    judgment = brief.get("judgment")
    problems.need(isinstance(judgment, list), "judgment에 단락 안의 심판, 경고, 저주의 절을 {verseId, quote, word, rescue}로 적으세요. 없으면 빈 목록입니다.")
    for item in judgment if isinstance(judgment, list) else []:
        item = item if isinstance(item, dict) else {}
        problems.need(inside(item.get("verseId"), item.get("quote")), f"judgment {item.get('verseId')}: 받아 온 절과 그 절 안의 문구(quote)를 적으세요.")
        problems.need(item.get("word") and item["word"] in (item.get("quote") or ""),
                      f"judgment {item.get('verseId')}: word에 그 절이 스스로 쓴 심판의 낱말(진노, 저주, 멸하리라, 끊어지리라 …)을 quote 안에서 골라 적으세요. "
                      "본문이 심판이라 하지 않은 일(흉년, 병, 실패)을 심판으로 적지 않습니다. 그런 낱말이 없으면 이 항목을 지우십시오.")
        rescue = item.get("rescue")
        problems.need(rescue is None or (isinstance(rescue, str) and rescue in verses),
                      f"judgment {item.get('verseId')}: rescue에는 그 심판 안에 든 건짐의 절(받아 온 절)을 적고, 없으면 null로 적으세요.")

    # ---- 본문 속의 말
    speech = brief.get("speech")
    problems.need(isinstance(speech, list), "speech에 단락 안에서 누가 한 말인지가 정해진 문구를 {verseId, quote, speaker, to, kind}의 목록으로 적으세요. 없으면 빈 목록입니다.")
    for item in speech if isinstance(speech, list) else []:
        item = item if isinstance(item, dict) else {}
        name = f"speech '{str(item.get('quote', ''))[:20]}'"
        problems.need(item.get("verseId") in passage, f"{name}: verseId는 단락 안의 절입니다({item.get('verseId')}).")
        problems.need(inside(item.get("verseId"), item.get("quote")), f"{name}: quote는 그 절 안의 이어진 문구를 글자 그대로 적습니다. 줄임표를 넣지 않습니다.")
        problems.need(item.get("speaker") and item.get("to"), f"{name}: 누가(speaker) 누구에게(to) 한 말인지 적으세요.")
        problems.need(item.get("kind") in SPEECH_KINDS, f"{name}: kind는 {list(SPEECH_KINDS)} 가운데 하나입니다.")
    if isinstance(speech, list) and not speech:
        spoken = [verses[verse_id]["address"] for verse_id in passage_ids if verse_id in verses and SPOKEN.search(verses[verse_id]["text"])]
        problems.prefer(not spoken, f"{', '.join(spoken[:4])}에 누가 한 말이 있습니다(따옴표나 '이르시되' 같은 말). speech가 비었습니다. 누가 누구에게 한 말인지 적으세요.")

    # ---- 본문 충실 표 (2.0의 check_brief4에서 그대로)
    same_event = {link.get("verseId") for link in brief.get("links", []) if isinstance(link, dict) and link.get("relation") == "같은 사건의 다른 기록"}
    for n, unit in enumerate(units):
        unit = unit if isinstance(unit, dict) else {}
        name = f"units[{n}]"
        text = unit.get("text") if isinstance(unit.get("text"), dict) else {}
        declare = unit.get("declare") if isinstance(unit.get("declare"), dict) else {}
        anchors = [verses[verse_id]["text"] for verse_id in unit.get("verses", []) if verse_id in verses]
        problems.need(text.get("subject") and text.get("scope"), f"{name}: text.subject(붙드는 절의 주어)와 text.scope(본문이 누구에게 한 말인가)를 적으세요.")
        problems.need(text.get("verb") and any(text["verb"] in verse for verse in anchors),
                      f"{name}: text.verb에 붙드는 절 안의 동사 문구를 글자 그대로 적으세요.")
        problems.need(declare.get("say"), f"{name}: declare.say에 이 포인트의 선언 한 문장을 적으세요. 원고는 이 문장을 그대로 씁니다.")
        problems.need(declare.get("subject") in SUBJECTS, f"{name}: declare.subject는 {sorted(SUBJECTS)} 가운데 하나입니다.")
        problems.need(declare.get("form") in FORMS, f"{name}: declare.form은 {sorted(FORMS)} 가운데 하나입니다.")
        problems.need(declare.get("scope"), f"{name}: declare.scope에 선언이 누구에게 하는 말인지(개인, 공동체 …) 적으세요.")
        problems.need(unit.get("relation") in TIES, f"{name}: relation은 {sorted(TIES)} 가운데 하나입니다. 선언과 본문의 사이입니다.")
        problems.need(text.get("mood") in {"명령", "서술"},
                      f"{name}: text.mood에 붙드는 절이 사람에게 하는 명령인지(\"명령\"), 누가 무엇을 했다는 서술인지(\"서술\") 적으세요.")
        divine = bool(DIVINE.search(text.get("subject") or "")) and text.get("mood") != "명령"
        if divine and declare.get("subject") == "신자":
            problems.need(unit.get("relation") != "같다",
                          f"{name}: 본문의 주어는 '{text.get('subject')}'인데 선언의 주어는 신자입니다. 그러면 relation은 \"같다\"일 수 없습니다. \"받음\"이나 \"넓힘\"으로 적으세요.")
            problems.need(unit.get("hisWork"),
                          f"{name}: 본문의 주어가 '{text.get('subject')}'입니다. 그분이 하신 일을 본문의 동사로 말하는 한 문장을 hisWork에 적으세요. 원고의 그 말씀에 그대로 들어갑니다.")
        if unit.get("relation") == "넓힘":
            basis = unit.get("basis") or []
            problems.need(isinstance(basis, list) and basis and all(verse_id in verses for verse_id in basis),
                          f"{name}: relation이 \"넓힘\"이면 넓힌 뜻을 받치는 절을 basis에 목록으로 적고 받아 오세요.")
        word = CONDITION.search(declare.get("say") or "")
        if word:
            condition = unit.get("condition") if isinstance(unit.get("condition"), dict) else {}
            problems.need(inside(condition.get("verseId"), condition.get("quote")),
                          f"{name}: 선언에 조건의 말 '{word.group(0)}'이 있습니다. 그 조건이 있는 본문의 절과 문구를 condition에 {{verseId, quote}}로 적으세요. "
                          "본문이 조건 없이 준 것이면 선언에서 조건을 빼십시오.")
        proof = unit.get("proof") if isinstance(unit.get("proof"), dict) else {}
        problems.need(inside(proof.get("verseId"), proof.get("quote")),
                      f"{name}: proof에 근거로 댄 성경 한 절을 {{verseId, quote}}로 적으세요. 받아 온 절이고 quote는 그 절 안의 문구입니다.")
        problems.need(proof.get("verseId") not in same_event,
                      f"{name}: proof {proof.get('verseId')}는 준비서 links에서 같은 사건의 다른 기록입니다. 평행 본문은 '찾아보니'에서 나란히 놓을 뿐 이 본문의 근거가 되지 못합니다. 다른 절을 고르세요.")
        # 본문 속 사람이 한 명령(바로가 애굽 백성에게 "요셉에게 가서 … 하라")을 오늘 읽는 사람에게 주는 하나님의 명령으로 삼지 않는다.
        verb = text.get("verb") or ""
        spoken = [item for item in (speech if isinstance(speech, list) else []) if isinstance(item, dict) and item.get("quote") and verb
                  and (verb in item["quote"] or item["quote"] in verb)]
        human = [item for item in spoken if not DIVINE.search(item.get("speaker") or "") and item.get("kind") != "서술"]
        if human and declare.get("form") == "명령":
            said = human[0]
            command = unit.get("commandFrom") if isinstance(unit.get("commandFrom"), dict) else {}
            human_verses = {item.get("verseId") for item in (speech if isinstance(speech, list) else [])
                            if isinstance(item, dict) and not DIVINE.search(item.get("speaker") or "")}
            ok = (inside(command.get("verseId"), command.get("quote")) and command.get("verseId") not in same_event
                  and command.get("verseId") not in human_verses)
            who = said.get("speaker", "")
            problems.need(ok, f"{name}: 붙드는 문구 '{verb}'는 본문에서 {who}{josa(who, '이', '가')} {said.get('to', '')}에게 한 {said.get('kind', '말')}입니다. "
                          "그런데 선언은 읽는 사람에게 하는 명령(form: \"명령\")입니다. 본문 속 사람이 그때 그 사람들에게 한 말이 오늘 하나님의 명령이 되었습니다. "
                          "길은 둘입니다. 하나, 선언을 본문이 실제로 말하는 것(누가 무엇을 했는가)으로 다시 세우십시오. "
                          "둘, 하나님이나 그리스도나 성경의 지은이가 읽는 사람에게 그렇게 명령하는 절을 commandFrom에 {verseId, quote}로 대고 reader.py passage로 받아 오십시오. "
                          "그 절은 같은 사건의 다른 기록(평행 본문)이 아니어야 하고, speech에 사람의 말로 적힌 절이 아니어야 합니다.")
        if unit.get("hisWork") and not bool(DIVINE.search(text.get("subject") or "")):
            source = unit.get("hisWorkFrom") if isinstance(unit.get("hisWorkFrom"), dict) else {}
            problems.need(inside(source.get("verseId"), source.get("quote")) and bool(DIVINE.search(source.get("quote") or "")),
                          f"{name}: 붙드는 절에서 이 일을 한 것은 '{text.get('subject')}'입니다. 그런데 hisWork는 하나님이 하셨다고 말합니다. "
                          "성경이 그렇게 말하는 절을 hisWorkFrom에 {verseId, quote}로 적으세요(하나님, 주, 그리스도, 성령이 주어로 든 문구). "
                          "그런 절이 없으면 hisWork를 비우고, 사람이 한 일을 사람이 한 일로 말하십시오. 사람이 한 일을 하나님이 하신 일로 바꾸는 것도 본문을 벗어나는 것입니다.")
        if unit.get("once") is True:
            problems.need(unit.get("hisWork"), f"{name}: 단 한 번의 구원 사건(once)이면 hisWork에 그분이 하신 일을 먼저 적으세요. 그 뒤에 오늘로 건너갑니다.")
        if MANY.search(text.get("scope") or "") and declare.get("scope") == "개인":
            problems.need(unit.get("narrowedSay"),
                          f"{name}: 본문은 '{text.get('scope')}'에게 한 말인데 선언은 개인에게 합니다. 좁힌다고 말하는 한 문장을 narrowedSay에 적으세요. 원고에 그대로 들어갑니다.")
    return problems


# ---------------------------------------------------------------- 5판 (1.1): 원고

def josa(word, with_final, without_final):
    """이/가, 은/는: 끝 글자에 받침이 있으면 앞의 것."""
    last = word.rstrip()[-1:] if word else ""
    return with_final if last and "가" <= last <= "힣" and final(last) else without_final


def short_name(name):
    """'제자 중 하나' → '제자', '제자들' → '제자', '예수님' → '예수'."""
    head = (name or "").split()[0] if (name or "").split() else ""
    for tail in ("들", "님"):
        if len(head) > 2 and head.endswith(tail):
            head = head[: -len(tail)]
    return head


def subjects_in(text, names):
    """(끝 자리, 이름) of every name standing as a subject: 제자도, 제자들이, 예수님은, 예수께서."""
    found = []
    for name in names:
        for match in re.finditer(re.escape(name) + r"(?:들|님)?(?:께서는|께서|이|가|은|는|도)(?=[\s,.]|$)", text):
            found.append((match.end(), name))
    return sorted(found)


def misattributed(texts, speech):
    """A line of speech quoted as if another person had said it: '제자도 이렇게 구했습니다. "우리에게 날마다 …"'."""
    items = [item for item in speech or [] if isinstance(item, dict) and item.get("quote") and item.get("speaker")]
    people = {short_name(item.get(key)) for item in items for key in ("speaker", "to")} - {""}
    out = []
    for item in items:
        own = short_name(item["speaker"])
        others = sorted(people - {own})
        quote = plain(item["quote"])
        if len(quote) < 8:
            continue
        runs = {quote[k:k + 8] for k in range(len(quote) - 7)}
        for text in texts:
            letters = [(n, ch) for n, ch in enumerate(text) if re.match(r"[가-힣A-Za-z0-9]", ch)]
            flat = "".join(ch for _, ch in letters)
            starts = sorted({flat.find(run) for run in runs if run in flat})
            for start in starts[:1] if starts else []:
                at = letters[start][0]
                before = text[max(0, at - 60):at]
                subjects = subjects_in(before, others + [own])
                if not subjects:
                    continue
                end, who = subjects[-1]
                if who == own or not SAYING.search(before[end:]):
                    continue
                verb = SPEECH_KINDS.get(item.get("kind"), ("말했습니다", "말씀하셨습니다"))[1 if DIVINE.search(item["speaker"]) else 0]
                speaker, to = item["speaker"], item.get("to", "")
                out.append(f"'{text[max(0, at - 30):at + 24].strip()}…': 이 말은 본문에서 {speaker}{josa(speaker, '이', '가')} {to}에게 한 {item.get('kind', '말')}입니다. "
                           f"{who}{josa(who, '이', '가')} 한 말처럼 쓰였습니다. 본문은 그렇게 말하지 않습니다. '{speaker}{josa(speaker, '이', '가')} 이렇게 {verb}' 꼴로 고치십시오.")
    return out


def cited_verses(message):
    """원고가 인용한 절: 읽기, 앞뒤에서 보면, 찾아보니, 다른 성경, 이어지는 말씀."""
    ids = set()
    for point in message.get("points", []):
        if not isinstance(point, dict):
            continue
        ids.update(item.get("verseId") for item in point.get("anchor", []) + point.get("context", []) + point.get("links", []) + point.get("rest", []))
        ids.update((item.get("link") or {}).get("verseId") for item in point.get("found", []))
    return ids - {None}


def check5(message, packets, brief, problems, stats):
    """5판(1.1)에서 더한 원고 검사. 3판의 검사를 모두 돌린 뒤에 부른다."""
    verses = verse_index(packets)
    points = [point for point in message.get("points", []) if isinstance(point, dict)]
    units = (brief or {}).get("units", [])
    confess, bless = 0, 0
    for i, point in enumerate(points):
        label = ORDINALS[i]
        number = point.get("number")
        problems.need(isinstance(number, str) and number.strip() and len(number) <= 30,
                      f"{label}: 선언 위에 붙는 번호(number)를 30자 이내로 적으세요. 예: \"첫 번째로 주시는 말씀입니다.\"")
        unit = units[i] if i < len(units) and isinstance(units[i], dict) else {}
        if brief is not None:
            say = (unit.get("declare") or {}).get("say") if isinstance(unit.get("declare"), dict) else None
            problems.need(say and plain(point.get("declare")) == plain(say),
                          f"{label}: 선언(declare)은 준비서 units[{i}].declare.say를 글자 그대로 씁니다: '{say}'. 다르게 말하고 싶으면 준비서의 본문 충실 표부터 고치십시오.")
            body = plain("".join(point_text(point)))
            for key, name in (("hisWork", "그분이 하신 일(hisWork)"), ("narrowedSay", "좁힌다는 말(narrowedSay)")):
                if unit.get(key):
                    problems.need(plain(unit[key]) in body, f"{label}: 준비서의 {name} '{unit[key]}'을 이 말씀 안에서 글자 그대로 말하세요. "
                                                                + ("풀이의 첫머리에서 그분이 하신 일을 말하고 나서 우리의 일로 건너갑니다." if key == "hisWork" else "선언 바로 뒤에서 말합니다."))
        mirror = point.get("mirror")
        problems.need(isinstance(mirror, dict), f"{label}: 나에게 묻기(mirror)는 {{inner: [속말], ask: [물음]}}입니다. 1.1에서는 속말이 질문보다 먼저 옵니다.")
        inner, asks = mirror_inner(point), mirror_asks(point) if isinstance(mirror, dict) else []
        problems.need(inner, f"{label}: 속말(mirror.inner)을 한 줄 이상 적으세요. 읽는 사람이 속으로 하는 말을 반말로 대신 소리 내 줍니다. \"내가 요즘 힘들잖아. 왜 나만 이런 거야.\"")
        said = [sentence for line in inner for sentence in (sentences(line) or [line])]
        problems.need(not inner or any(not POLITE_END.search(sentence.strip()) for sentence in said),
                      f"{label}: 속말은 반말입니다. '~니다, ~니까, ~시오, ~세요, ~요, ~죠'로 끝나지 않는 문장이 하나 이상 있어야 합니다. 설교자가 들려주는 말이 아니라 읽는 사람의 속에서 나오는 말입니다.")
        problems.need(1 <= len(asks) <= 2 and all(text.rstrip().endswith("?") for text in asks),
                      f"{label}: 속말 다음에 처지를 꼭 집어 묻는 질문(mirror.ask)을 하나나 둘 적고, 물음표로 끝냅니다.")
        if point.get("confess") is not None:
            confess += 1
            problems.need(isinstance(point["confess"], str) and point["confess"].strip() and len(point["confess"]) <= 120,
                          f"{label}: 고백문(confess)은 읽는 사람이 그대로 따라 할 일인칭 한 문장입니다(120자 이내).")
        if point.get("bless") is not None:
            bless += 1
            problems.need(isinstance(point["bless"], str) and point["bless"].strip() and len(point["bless"]) <= 140,
                          f"{label}: 축원(bless)은 방금 한 권면을 빌어 주는 말로 바꾼 한 문장입니다(140자 이내).")
    problems.need(confess >= 1, "고백문(confess)이 한 편에 하나 이상 있어야 합니다. 정행 장을 읽는 사람이 그대로 따라 할 한 문장으로 닫습니다(\"하나님, 오늘 하루치를 구합니다\").")
    problems.need(bless >= 2, f"축원(bless)이 한 편에 둘 이상 있어야 합니다(맺음의 축복은 따로입니다). 지금 {bless}개. 방금 한 권면을 빌어 주는 말로 바꾸어 정행 장을 닫습니다.")

    parts = segments(message)
    texts = [text for _, items in parts for text in items]
    prose = "\n".join(texts)
    # ---- 하나님, 예수님, 성령의 말은 지어내지 않는다 (2.0의 DIVINE_SPEECH). 본문 인용 칸은 texts에 들어 있지 않다.
    bible = plain(" ".join(verse.get("text", "") for verse in verses.values()))
    for text in texts:
        for found in DIVINE_SPEECH.finditer(text):
            spoken = text[found.end():found.end() + 50]
            if not re.search(r"^\s*['\"‘“]|내가|나는|나를|내게|나의|너는|너를|네가|너희|너의", spoken):
                continue                    # "예수님은 죄를 빚의 말로 말씀하십니다" describes; it does not put words in his mouth
            after = plain(text[found.end():found.end() + 90])
            real = any(after[k:k + 8] in bible for k in range(0, max(1, len(after) - 7))) if len(after) >= 8 else False
            problems.need(real, f"'{text[max(0, found.start() - 4):found.end() + 30]}…': 하나님, 예수님, 성령이 하신 말은 본문과 받아 온 절에 있는 말만 옮깁니다. "
                                "뒤따르는 말이 어느 절에도 없습니다. 그 절을 받아 와 인용하거나, 지어낸 말을 빼십시오.")
    # ---- 심판: 본문과 받아 온 절에 그 낱말이 없으면 그렇게 부르지 않는다
    # 2.0은 받아 온 절에 그 가운데 한 낱말이라도 있으면 넘어갔다. 1.1은 원고가 쓴 그 낱말이 절에 있어야 한다("진노"가 있다고 "심판"을 부를 수 없다).
    scripture = " ".join(verse.get("text", "") for verse in verses.values())
    doom = [text for text in texts if any(word not in scripture for word in DOOM.findall(text))]
    if doom:
        problems.need(False, "원고가 심판, 진노, 저주를 말하는데 본문과 받아 온 절 어디에도 그런 낱말이 없습니다. 본문이 심판이라 하지 않은 일(흉년, 병, 실패)을 심판이라 부르지 않습니다: "
                      + " / ".join(text[:44] for text in doom[:3]))
    # ---- 횟수와 단정
    counted = [found.group(0).strip() for text in texts for found in COUNTING.finditer(text)]
    problems.prefer(not counted, "성경 안의 횟수나 '처음', '전에 없던', '유일', '가장'을 단정한 문장입니다. usage.py로 센 결과와 하나씩 맞춰 보십시오(책 이름과 범위까지): "
                    + " / ".join(text[:50] for text in counted[:6]))
    if brief is None:
        nonsense(texts, brief, problems)
        return
    # ---- 본문 속의 말은 그 사람의 말로만
    for line in misattributed(texts, brief.get("speech")):
        problems.need(False, line)
    # ---- 뜻 없는 말
    found = nonsense(texts, brief, problems)
    stats["unknownWords"] = {"blocked": len(found["blocked"]), "warned": len(found["warned"])}
    # ---- 하나님이 주어인 절과 심판의 절은 원고가 인용한다
    cited = cited_verses(message)
    for item in brief.get("godVerses") or []:
        if isinstance(item, dict) and item.get("where") != "지나감":
            problems.need(item.get("verseId") in cited, f"하나님이 주어인 절 {verses.get(item.get('verseId'), {}).get('address', item.get('verseId'))}('{item.get('quote')}')을 원고가 인용하지 않았습니다. "
                                                       f"준비서는 '{item.get('where')}'에서 그분의 일로 말한다고 했습니다. 읽기, 앞뒤에서 보면, 찾아보니, 다른 성경, 이어지는 말씀 가운데 한 곳에서 인용하세요.")
    for item in brief.get("judgment") or []:
        if isinstance(item, dict):
            problems.need(item.get("verseId") in cited, f"심판의 절 {item.get('verseId')}('{item.get('quote')}')을 원고가 인용하고 심판으로 말하세요. 위로의 말로 바꾸지 않습니다.")
    christ = brief.get("christ") if isinstance(brief.get("christ"), dict) else {}
    if christ.get("path") == "없음":
        places = [name for name, items in parts if CROSS.search(" ".join(items))]
        problems.prefer(places != ["맺으며"], "준비서는 이 본문에서 그리스도로 가는 길이 없다고 했는데, 십자가와 보혈이 맺음에만 나옵니다. 이름만 한 줄 붙인 것이 아닌지 보십시오.")


# ---------------------------------------------------------------- 5판 (1.1): 검수 기록과 도장

def fingerprint(data):
    """내용 지문: JSON을 키를 정렬해 다시 쓴 글의 sha256. 띄어쓰기나 키의 차례만 바꾼 파일은 같은 지문을 갖는다."""
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def told_materials(message):
    """[(자리 이름, 재료 id)] 원고가 쓴 이야기 재료. 현장의 이야기는 열어 볼 주소가 없어 빠진다."""
    stories = [("들어가는 이야기", message.get("hook") or {})] + [(f"{ORDINALS[i]} 말씀의 이야기", point.get("story") or {})
                                                         for i, point in enumerate(message.get("points", [])) if isinstance(point, dict)]
    return [(name, story.get("material")) for name, story in stories if story.get("material") and story.get("kind") != "witness"]


def check_audit(audit, message):
    """references/korean-review.md의 '1.1에서 더한 검수'. 모든 항목이 닫혀야 도장을 찍는다."""
    problems = Problems()
    if not isinstance(audit, dict):
        problems.need(False, "검수 기록은 JSON 객체입니다(references/korean-review.md).")
        return problems
    problems.need(isinstance(audit.get("reviewer"), str) and audit["reviewer"].strip(), "reviewer에 검토자가 누구인지 적으세요. 쓴 사람이 아닌 검토자(다른 작업자나 사람)입니다.")
    problems.need(audit.get("readThrough") is True, "readThrough가 true가 아닙니다. 검토자가 본문과 완성된 글을 처음부터 끝까지 읽은 뒤에 true로 적습니다.")
    problems.need(isinstance(audit.get("remains"), str) and audit["remains"].strip(), "remains에 검토자가 끝까지 읽고 무엇이 남았는지 한 문장으로 적으세요.")
    for key, name in (("broken", "뜻이 통하지 않는 문장(broken)"), ("departures", "본문을 벗어난 곳(departures)")):
        items = audit.get(key)
        problems.need(isinstance(items, list), f"{name}을 목록으로 적으세요. 하나도 없으면 빈 목록입니다.")
        for item in items if isinstance(items, list) else []:
            item = item if isinstance(item, dict) else {}
            where = f"{name} '{str(item.get('sentence', ''))[:30]}'"
            status = item.get("status")
            problems.need(status in AUDIT_STATUS, f"{where}: 아직 열려 있습니다. 쓴 사람이 고치고 검토자가 다시 읽은 뒤 status를 \"고침\"으로, 고치지 않으면 \"그대로 둠\"과 까닭(note)으로 닫으세요.")
            if status == "그대로 둠":
                problems.need(isinstance(item.get("note"), str) and item["note"].strip(), f"{where}: 그대로 두는 까닭을 note에 적으세요.")
            if key == "departures":
                problems.need(item.get("weight") in WEIGHTS, f"{where}: weight는 {sorted(WEIGHTS)} 가운데 하나입니다.")
                problems.need(not (item.get("weight") == "무거움" and status == "그대로 둠"),
                              f"{where}: 무거운 항목은 그대로 둘 수 없습니다. 본문이 말하지 않는 것을 본문의 말처럼 한 곳입니다. 고치고 다시 읽으십시오.")
    sources = [item for item in audit.get("sources") or [] if isinstance(item, dict)]
    problems.need(isinstance(audit.get("sources"), list), "sources에 원고가 쓴 이야기마다 검토자가 그 주소를 직접 열어 본 기록을 적으세요.")
    for name, material in told_materials(message):
        seen = [item for item in sources if item.get("material") == material]
        if any(item.get("status") == "찾지 못함" for item in seen):
            problems.need(False, f"{name}({material}): 검토자가 출처에서 찾지 못했습니다. 그 이야기를 원고에서 빼십시오.")
        else:
            problems.need(any(item.get("status") == "확인함" for item in seen),
                          f"{name}({material}): 검토자가 그 출처를 직접 열어 확인한 기록이 없습니다. sources에 {{material: \"{material}\", url, status: \"확인함\", saw}}를 적으세요.")
    return problems


def seal_problems(audit, message, brief):
    """도장이 지금의 원고와 준비서에 찍혔는가."""
    seal = audit.get("seal") if isinstance(audit, dict) else None
    if not isinstance(seal, dict) or not seal.get("message"):
        return ["검수 기록에 도장(seal)이 없습니다. 모든 항목이 닫히면 검토자가 message.py seal을 돌려 도장을 찍습니다."]
    if seal.get("message") != fingerprint(message) or seal.get("brief") != fingerprint(brief):
        return ["검수한 뒤에 원고가 바뀌었습니다. 고친 곳을 검토자가 다시 읽고 seal을 다시 하십시오."
                + ("" if seal.get("message") != fingerprint(message) else " (바뀐 것은 준비서입니다.)")]
    return []


def audit_line(audit):
    departures = [item for item in audit.get("departures") or [] if isinstance(item, dict)]
    fixed = sum(item.get("status") == "고침" for item in departures)
    kept = sum(item.get("status") == "그대로 둠" for item in departures)
    return f"검수: {audit.get('reviewer', '')} · 본문 대조에서 고친 곳 {fixed}곳, 그대로 둔 곳 {kept}곳"


# ---------------------------------------------------------------- 5판 (1.1): 검토자가 먼저 볼 문장
# 검사를 다 통과한 글에서 더 센 검토자가 한 편에 여섯에서 열 곳을 더 찾았다. 막지는 않고, 검수용 초안의 맨 위에 꼴이 있는 문장을 모아 보인다.

INNER_VERB = re.compile(r"(여겼|생각했|느꼈|마음먹|바랐|두려워|믿었|알았|알고 있었|깨달았|결심|결정하|원했|기뻐했|슬퍼했|망설였)[^.?!]{0,14}[.?!]?$"
                        r"|(였|었|았)을까요\??$")
GUESS_END = re.compile(r"([가-힣]) (것입니다|거예요)[.?!]?$")


def guessed(sentence):
    """속마음의 동사로 맺거나, '~을 것입니다, ~ㄹ 거예요'로 짐작해 말하는 문장."""
    end = GUESS_END.search(sentence)
    return bool(INNER_VERB.search(sentence)) or bool(end and final(end.group(1)) == 8)
READER_SUBJECT = re.compile(r"^(\S+\s)?(우리|여러분|나|저|너|당신)(는|은|가|이|도|들은|들이|들도)\s")
SUBJECT_MARK = re.compile(r"[가-힣]+(이|가|은|는|도|께서)\s")
ELSEWHERE = re.compile(r"미쉬나|요세푸스|탈무드|백과|교리서|주석")
THIS_TEXT = re.compile(r"^(\S+\s)?(이 명령은|본문은|이 절은|이 말씀은)")
ONLY_IF = re.compile(r"[어아여해]야\s*(합니다|하며|하고|,)|[어아여해]야만|일 때만|에만 적용")
PROMISE = re.compile(r"반드시|틀림없이|언제나|누구나|그러면 [^.?!]*게 됩니다|만나게 됩니다|주십니다")
WATCH = [("inner", "인물의 속마음과 뜻", "본문이 그 사람의 생각이나 느낌을 말하는가"),
         ("elsewhere", "다른 곳의 말을 끌어온 문장", "그 출처와 이 본문이 실제로 그렇게 말하는가, 조건을 보태지 않았는가"),
         ("counting", "횟수와 단정", "usage.py로 센 것과 같은가"),
         ("promise", "약속과 보장", "본문이 그 약속을 하는가, 조건 없이 하는가")]


def places(message, brief):
    """[(자리, 칸의 갈래, 바깥 출처에 기댄 장인가, 글)] 원고의 글을 화면의 장 이름과 함께. 인용 칸은 들어 있지 않다."""
    world = (brief or {}).get("world", [])
    sourced = lambda indexes: any(isinstance(n, int) and 0 <= n < len(world) and isinstance(world[n], dict) and world[n].get("source")
                                  for n in (indexes if isinstance(indexes, list) else []))
    out = []
    add = lambda where, kind, outside, value: out.extend((where, kind, outside, text) for text in paragraphs(value))
    hook = message.get("hook") or {}
    add("들어가며 · 이야기", "story", False, hook.get("body"))
    add("들어가며 · 그때 그 자리", "other", False, hook.get("bridge"))
    for card in message.get("scene", []):
        add(f"들어가며 · 그때 그 자리 '{card.get('title', '')}'", "other", sourced(card.get("world")), card.get("body"))
    for i, point in enumerate(message.get("points", [])):
        if not isinstance(point, dict):
            continue
        at = lambda card: f"{ORDINALS[i]} 말씀 · {card}"
        then = point.get("then") or {}
        for word in point.get("words", []):
            add(at("읽기"), "other", False, word.get("say"))
        add(at("그때 사람들에게는"), "other", sourced(then.get("world")), then_text(point))
        add(at("무슨 뜻인가"), "other", False, paragraphs(point.get("observe")) + paragraphs(point.get("ask")))
        add(at("무슨 뜻인가"), "declare", False, paragraphs(point.get("meaning")) + paragraphs(point.get("declare")) + paragraphs(point.get("explain"))[:1])
        add(at("무슨 뜻인가"), "other", False, paragraphs(point.get("explain"))[1:])
        add(at("앞뒤에서 보면"), "other", False, [item.get("say", "") for item in point.get("context", [])])
        for item in point.get("found", []):
            add(at("찾아보니"), "other", False, paragraphs(item.get("say")) + paragraphs((item.get("link") or {}).get("why")))
        add(at("다른 성경에서 보면"), "other", False, [link.get("why", "") for link in point.get("links", [])])
        for item in point.get("rest", []):
            add(at("이어지는 말씀"), "other", False, [w.get("say", "") for w in item.get("words", [])] + paragraphs(item.get("ask")) + paragraphs(item.get("say")))
        guard = point.get("guard") if isinstance(point.get("guard"), dict) else {}
        add(at("오해하지 마십시오"), "other", False, guard.get("say"))
        add(at("정론"), "other", True, (point.get("church") or {}).get("say"))     # 교회의 문헌에 기댄 장
        widen = point.get("widen") or {}
        add(at("다시 읽기"), "exhort", False, paragraphs(widen.get("steps")) + paragraphs(widen.get("body")))
        add(at("오늘의 이야기"), "story", False, story_text(point.get("story")))
        add(at("나에게 묻기"), "inner", False, mirror_inner(point))
        add(at("나에게 묻기"), "other", False, mirror_asks(point))
        practice = point.get("practice") or {}
        add(at("정행"), "exhort", bool(practice.get("ground")), practice.get("say"))
        add(at("정행"), "exhort", False, paragraphs(point.get("exhort")) + paragraphs(point.get("confess")) + paragraphs(point.get("bless")))
    apply = message.get("apply") or {}
    for key, name in APPLY:
        part = apply.get(key) or {}
        add(f"오늘 · {name}", "exhort", False, paragraphs(part.get("say")) + paragraphs(part.get("ask")) + paragraphs(part.get("limit")))
    closing = message.get("closing") or {}
    add("맺으며", "other", False, paragraphs(closing.get("echo")) + paragraphs(closing.get("recap")) + paragraphs(closing.get("prayer")))
    add("맺으며", "exhort", False, paragraphs(closing.get("blessing")) + paragraphs(closing.get("thisWeek")))
    return out


def book_names(message):
    """본문이 아닌 성경 책 이름(references/books.tsv). 본문의 책은 뺀다."""
    path = Path(__file__).resolve().parents[1] / "references" / "books.tsv"
    own = {verse_id.split(":")[-1].split(".")[0] for verse_id in message.get("reading", []) if isinstance(verse_id, str)}
    names = set()
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        cells = line.split("\t")
        if len(cells) < 6 or cells[0] in own:
            continue
        for name in [cells[4]] + cells[5].split(","):
            # 두 글자 줄임말(창, 출, 아가)은 보통 낱말과 걸린다. 세 글자 이상이거나 '~기'로 끝나는 두 글자(욥기, 룻기)만 쓴다.
            if re.fullmatch(r"[가-힣]+", name) and (len(name) >= 3 or (len(name) == 2 and name.endswith("기"))):
                names.add(name)
    return sorted(names, key=len, reverse=True)


def watch_list(message, brief):
    """{갈래: [(자리, 문장)]} 검토자가 본문과 반드시 맞춰 볼 문장."""
    books = book_names(message)
    elsewhere = re.compile("|".join(map(re.escape, books)) + "|" + ELSEWHERE.pattern) if books else ELSEWHERE
    found = {kind: [] for kind, _, _ in WATCH}
    for where, kind, outside, text in places(message, brief):
        for sentence in sentences(text) or [text]:
            if kind not in ("inner", "story") and guessed(sentence.strip()) and not READER_SUBJECT.search(sentence) and SUBJECT_MARK.search(sentence + " "):
                found["inner"].append((where, sentence))
            if kind not in ("inner", "story") and (elsewhere.search(sentence) or (outside and (THIS_TEXT.search(sentence) or ONLY_IF.search(sentence)))):
                found["elsewhere"].append((where, sentence))
            if COUNTING.search(sentence):
                found["counting"].append((where, sentence))
            if kind in ("declare", "exhort") and PROMISE.search(sentence):
                found["promise"].append((where, sentence))
    # 같은 문장이 두 칸에 있으면(뜻 한 문장과 풀이의 첫 문장) 한 번만 보인다.
    return {kind: list({sentence: (where, sentence) for where, sentence in reversed(items)}.values())[::-1] for kind, items in found.items()}


def watch_markdown(message, brief, limit=12):
    found = watch_list(message, brief)
    total = sum(len(items) for items in found.values())
    out = ["## 검토자가 먼저 볼 문장", "",
           f"끝까지 읽되, 아래 {total}문장은 반드시 본문과 맞춰 보십시오. 문장마다 '본문의 어느 절이 이 말을 하는가'를 검수 기록에 적습니다. "
           "검사기가 꼴만 보고 모은 것이라 막지는 않습니다. 목록에 없는 곳도 끝까지 읽습니다.", ""]
    for kind, name, ask in WATCH:
        items = found[kind]
        out += [f"### {name} ({len(items)}) · {ask}", ""]
        out += [f"- {where}: {sentence}" for where, sentence in items[:limit]]
        if len(items) > limit:
            out.append(f"- 그 밖에 {len(items) - limit}문장")
        if not items:
            out.append("- 없음")
        out.append("")
    return out


def material_line(story, brief, linked=False):
    """5판 이야기의 출처 줄: 준비서 재료의 source.label과 url."""
    if story.get("kind") == "witness":
        return WITNESS_LINE
    source = (materials_by_id(brief).get(story.get("material")) or {}).get("source") or {}
    label, url = source.get("label", ""), source.get("url", "")
    if linked:
        return f"<a href=\"{html.escape(url)}\">{html.escape(label)}</a>" if url else html.escape(label)
    return f"[{label}](<{url}>)" if url else label


def source_line(story):
    if story.get("kind") == "scene":
        return "지어낸 장면입니다."
    if story.get("kind") == "witness":
        return WITNESS_LINE
    source = story.get("source", {})
    label = " · ".join(part for part in (source.get("author"), source.get("title"), source.get("year"), source.get("locator")) if part)
    return f"[{label}](<{source['url']}>)" if source.get("url") else label


def quote_md(verse, quote=None, summary=None):
    tail = " · 풀이" if summary and not quote else ""
    return f"> {quote or summary or verse['text']}\n> — [{verse['address']}{tail}](<{verse['url']}>)"


def world_refs(items, verses, linked=False):
    """Where the background of a card comes from: fetched verses and opened sources."""
    parts = []
    for item in items:
        for verse_id in item.get("verses", []):
            if verse_id in verses:
                verse = verses[verse_id]
                parts.append(f'<a href="{html.escape(verse["url"])}">{html.escape(verse["address"])}</a>' if linked else verse["address"])
        if item.get("source"):
            parts.append(source_html(item["source"]) if linked else source_label(item["source"]))
    return " · ".join(dict.fromkeys(parts))


def tradition_rows(brief, ids, unit):
    """Yield (heading, statement, [(tradition name, source)]) for the church card of one point."""
    for item in brief.get("commonGround", []):
        if item["id"] in ids:
            yield "함께 말하는 것", item["statement"], [(name, item["sources"][key]) for key, name in TRADITIONS.items()
                                                    if source_label((item.get("sources") or {}).get(key))]
    extra = [item for item in brief.get("distinct", []) if item.get("unit") == unit]
    for item in extra:
        yield "더 말하는 것", item["statement"], [(TRADITIONS[item["tradition"]], item["source"])]


def render_markdown(message, packets, brief, audit=None, draft=False):
    verses = verse_index(packets)
    knots, world, misreadings = brief.get("knots", []), brief.get("world", []), brief.get("misreadings", [])
    hook, closing = message["hook"], message["closing"]
    v5 = message.get("schemaVersion") == 5
    source_line_of = (lambda story: material_line(story, brief)) if v5 else source_line
    appendix, glossary = [], []
    out = [f"# {message['title']}", "", f"**주제** {message['bigIdea']}", "", f"**본문** {message.get('passageRef', '')}", ""]
    if draft:
        out = (["> **검수 전 초안** · 검토자가 본문과 대조해 읽고 도장(seal)을 찍기 전의 글입니다. 화면(reading.html)은 만들지 않았습니다.", ""]
               + (watch_markdown(message, brief) if v5 else []) + out)
    for verse_id in message.get("reading", []):
        if verse_id in verses:
            out.append(f"> {verse_number(verse_id)[1]} {verses[verse_id]['text']}")
    out += ["", f"## 들어가며: {hook.get('title', '')}", "", *[f"{text}\n" for text in paragraphs(hook["body"])], f"*{source_line_of(hook)}*", "", hook["bridge"], ""]
    for card in message.get("scene", []):
        out += [f"### 그때 그 자리: {card['title']}", "", *[f"{text}\n" for text in paragraphs(card["body"])]]
        refs = " · ".join(part for part in (scene_refs(card, verses), world_refs([world[n] for n in card.get("world", [])], verses)) if part)
        if refs:
            out += [f"*{refs}*", ""]
    out += [f"**{message['bigIdea']}**", ""]
    for i, point in enumerate(message["points"]):
        out += [f"## {ORDINALS[i]} 말씀", ""]
        for anchor in point["anchor"]:
            out += [quote_md(verses[anchor["verseId"]], anchor["quote"]), ""]
        if point.get("words"):
            out += ["*눌러 볼 낱말: " + " · ".join(word["quote"] for word in point["words"]) + "*", ""]
            glossary.extend(f"- {ORDINALS[i]} 말씀 · **{word['quote']}**: {word['say']}" for word in point["words"])
        if point.get("then"):
            then = point["then"]
            out += [f"{text}\n" for text in paragraphs(then["say"])]
            if then.get("today"):
                out.insert(len(out) - (len(paragraphs(then["say"])) - today_position(then, paragraphs(then["say"]))), f"오늘로 치면, {then['today']}\n")
            out += [f"*{world_refs([world[n] for n in then.get('world', [])], verses)}*", ""]
        if point.get("imagine") and not v5:
            out += [f"*{point['imagine']['who']}*", "", *[f"{text}\n" for text in paragraphs(point["imagine"]["say"])], "*본문에 없는 재구성입니다.*", ""]
        out += [f"{text}\n" for text in paragraphs(point["observe"])]
        number = [f"*{point['number']}*", ""] if v5 and point.get("number") else []
        out += [point["ask"], "", f"**{point['meaning']}**", "", *number, f"**{point['declare']}**", "", *[f"{text}\n" for text in paragraphs(point["explain"])]]
        if point.get("context"):
            for item in point["context"]:
                out += [quote_md(verses[item["verseId"]], item.get("quote"), item.get("summary")), "", item["say"], ""]
        for late in (False, True):
            if late:
                for item in point.get("rest", []):
                    out += [quote_md(verses[item["verseId"]], item["quote"]), ""]
                    if item.get("words"):
                        out += ["*눌러 볼 낱말: " + " · ".join(word["quote"] for word in item["words"]) + "*", ""]
                        glossary.extend(f"- {ORDINALS[i]} 말씀 · **{word['quote']}**: {word['say']}" for word in item["words"])
                    if item.get("ask"):
                        out += [item["ask"], ""]
                    out += [f"{text}\n" for text in paragraphs(item["say"])]
            for item in point.get("found", []):
                if (item.get("with") == "rest") == late:
                    out += [f"{text}\n" for text in paragraphs(item["say"])]
                    if item.get("link"):
                        link = item["link"]
                        out += [quote_md(verses[link["verseId"]], link.get("quote"), link.get("summary")), "", link["why"], ""]
            for link in point.get("links", []):
                if (link.get("with") == "rest") == late:
                    out += [quote_md(verses[link["verseId"]], link.get("quote"), link.get("summary")), "", link["why"], ""]
        if point.get("guard"):
            out += [f"{text}\n" for text in paragraphs(point["guard"]["say"])]
        if point.get("church"):
            out += ["**정론 · 교회의 고백**", "", *[f"{text}\n" for text in paragraphs(point["church"]["say"])]]
            for heading, statement, sources in tradition_rows(brief, point["church"].get("ground", []), i):
                refs = "; ".join(source_label(source) if source_label(source).startswith(name) else f"{name} {source_label(source)}" for name, source in sources)
                appendix.append(f"- {ORDINALS[i]} 말씀 · {heading}: {statement} ({refs})")
        out += ["**다시 읽기**", "", *[f"{n}. {step}" for n, step in enumerate(point["widen"]["steps"], 1)], "",
                *[f"{text}\n" for text in paragraphs(point["widen"].get("body"))]]
        if point.get("story"):
            story = point["story"]
            out += [*[f"{text}\n" for text in paragraphs(story["body"])], f"*{source_line_of(story)}*", "", story["back"], ""]
        inner = [f"　{line}  " for line in mirror_inner(point)] + [""] if mirror_inner(point) else []
        out += ["**나에게 묻기**", "", *inner, *[f"- {text}" for text in mirror_asks(point)], "",
                "**정행 · 이렇게 사십시오**" if point.get("practice") else "**이렇게 사십시오**", "",
                *[f"{text}\n" for text in paragraphs((point.get("practice") or {}).get("say"))], *[f"{text}\n" for text in paragraphs(point["exhort"])]]
        if v5 and point.get("confess"):
            out += [f"> {point['confess']}", ""]
        if v5 and point.get("bless"):
            out += [f"*{point['bless']}*", ""]
    out += ["## 현대 적용: 오늘 우리 자리에서", ""]
    for key, name in APPLY:
        part = message["apply"][key]
        out += [f"**{name}**", "", *[f"{text}\n" for text in paragraphs(part["say"])]]
        if part.get("limit"):
            out += [part["limit"], ""]
        if part.get("ask"):
            out += [f"- {part['ask']}", ""]
    out += ["## 맺으며", "", *[f"{text}\n" for text in paragraphs(closing.get("echo"))], *[f"- {line}" for line in paragraphs(closing["recap"])], "", "### 함께 드리는 기도", "",
            *[f"*{text}*\n" for text in paragraphs(closing["prayer"])], closing["blessing"], ""]
    if closing.get("thisWeek"):
        out += [f"**이번 주 한 가지** {closing['thisWeek']}", ""]
    if glossary:
        out += ["## 낱말 풀이", "", "화면에서는 낱말을 눌러야 보입니다.", "", *glossary, ""]
    if appendix:
        out += ["## 전통별 문헌", "", "화면에서는 '교회의 고백' 장 아래에 접혀 있습니다.", "", *appendix, ""]
    if v5 and audit and not draft:
        out += [f"*{audit_line(audit)}*", ""]
    return "\n".join(out).rstrip() + "\n"


ASSETS = Path(__file__).resolve().parents[1] / "assets"
THEME_BOOT = "try{var t=localStorage.getItem('bnoc:theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t}catch(e){}"


def theme_css(tokens):
    """Light colors by default, dark ones when the device asks or the reader chooses; one table feeds both."""
    rows = {mode: "".join(f"--{name}:{value};" for name, value in tokens[mode]["colors"].items()) for mode in ("light", "dark")}
    return (f":root{{color-scheme:light;{rows['light']}}}"
            f"@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{color-scheme:dark;{rows['dark']}}}}}"
            f":root[data-theme=dark]{{color-scheme:dark;{rows['dark']}}}")


def card_assets():
    tokens = json.loads((ASSETS / "message.tokens.json").read_text(encoding="utf-8"))
    return (theme_css(tokens) + (ASSETS / "message.css").read_text(encoding="utf-8"),
            (ASSETS / "message.js").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- 나눔 세트: 카카오톡 같은 곳에 주소를 붙이면 뜨는 미리보기 (references/design.md)
# 썸네일은 본문마다 만들지 않는다. assets/share의 브랜드 그림 하나다. 3판과 5판의 모든 화면에 건다.

SHARE = ASSETS / "share"
SHARE_DEFAULTS = {"siteName": "Achmage BNOC", "ogImageUrl": "", "ogImageWidth": 1200, "ogImageHeight": 630, "ogImageAlt": "Achmage BNOC",
                  "locale": "ko_KR", "themeColor": "#0f2137"}
# (assets/share의 파일, out 폴더에 쓸 이름)
SHARE_FILES = [("og-achmage-bnoc.png", "og.png"), ("apple-touch-icon.png", "apple-touch-icon.png"), ("favicon.svg", "favicon.svg")]
KAKAO_DEBUGGER = "https://developers.kakao.com/tool/debugger/sharing"


def share_settings():
    """assets/share/share.json(없으면 기본값)과, 빠진 자산의 경고."""
    settings, warnings = dict(SHARE_DEFAULTS), []
    path = SHARE / "share.json"
    if path.exists():
        try:
            settings.update(json.loads(path.read_text(encoding="utf-8-sig")))
        except ValueError:
            warnings.append("나눔 세트: assets/share/share.json을 읽지 못해 기본값을 씁니다.")
    else:
        warnings.append("나눔 세트: assets/share/share.json이 없습니다. 기본값을 씁니다.")
    if not settings.get("ogImageUrl"):
        warnings.append("나눔 세트: 썸네일의 고정 주소(share.json의 ogImageUrl)가 없습니다. --og-image-url이나 --url을 주지 않으면 미리보기에 그림이 뜨지 않습니다.")
    missing = [name for name, _ in SHARE_FILES if not (SHARE / name).exists()]
    if missing:
        warnings.append(f"나눔 세트: assets/share에 {', '.join(missing)}이 없어 그 파일은 건너뜁니다.")
    return settings, warnings, missing


def share_meta(message, url=None, og_image_url=None, settings=None, missing=()):
    """이 페이지의 미리보기 값: 제목(title · 장절, 60자를 넘으면 title만), 설명(bigIdea, 200자), 주소, 그림 주소."""
    settings = settings or dict(SHARE_DEFAULTS)
    title, ref = str(message.get("title") or "").strip(), str(message.get("passageRef") or "").strip()
    joined = f"{title} · {ref}" if ref else title
    description = str(message.get("bigIdea") or "").strip() or title
    if og_image_url:
        image = og_image_url
    elif url and "og-achmage-bnoc.png" not in missing:
        image = url.rsplit("/", 1)[0] + "/og.png"      # 이 페이지와 같은 폴더에 올린 og.png
    else:
        image = settings.get("ogImageUrl") or ""
    return {"title": joined if len(joined) <= 60 else title, "description": description[:200], "url": url or None, "image": image,
            "siteName": settings.get("siteName"), "passageRef": ref, "width": settings.get("ogImageWidth"), "height": settings.get("ogImageHeight"),
            "alt": settings.get("ogImageAlt"), "locale": settings.get("locale"), "themeColor": settings.get("themeColor")}


def share_head(meta):
    """<title> 바로 뒤에 놓는 한 벌(cmds-share와 같은 차례). 값은 모두 속성에 맞게 이스케이프한다."""
    a = lambda value: html.escape(str(value if value is not None else ""), quote=True)
    prop = lambda name, value: f'<meta property="{name}" content="{a(value)}">'
    tags = [f'<meta name="description" content="{a(meta["description"])}">']
    if meta.get("url"):
        tags += [f'<link rel="canonical" href="{a(meta["url"])}">', prop("og:url", meta["url"])]
    tags += ['<link rel="icon" type="image/svg+xml" href="favicon.svg">', '<link rel="apple-touch-icon" href="apple-touch-icon.png">',
             f'<meta name="theme-color" content="{a(meta["themeColor"])}">', prop("og:type", "article"), prop("og:site_name", meta["siteName"]),
             prop("og:title", meta["title"]), prop("og:description", meta["description"])]
    if meta.get("image"):
        tags += [prop("og:image", meta["image"]), prop("og:image:secure_url", meta["image"]), prop("og:image:type", "image/png"),
                 prop("og:image:width", meta["width"]), prop("og:image:height", meta["height"]), prop("og:image:alt", meta["alt"])]
    tags += [prop("og:locale", meta["locale"]), '<meta name="twitter:card" content="summary_large_image">',
             f'<meta name="twitter:title" content="{a(meta["title"])}">', f'<meta name="twitter:description" content="{a(meta["description"])}">']
    if meta.get("image"):
        tags.append(f'<meta name="twitter:image" content="{a(meta["image"])}">')
    return "".join(tags)


def write_share_set(out_dir, meta, missing):
    """out 폴더에 나눔 세트를 쓴다: og.png, apple-touch-icon.png, favicon.svg(있는 것만)과 이 페이지의 share.json."""
    files = []
    for source, target in SHARE_FILES:
        if source not in missing:
            (out_dir / target).write_bytes((SHARE / source).read_bytes())
            files.append(target)
    files.append("share.json")
    record = {key: meta[key] for key in ("title", "description", "url", "image", "siteName", "passageRef")}
    record["files"] = files
    (out_dir / "share.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return files


def share_command(args):
    """이미 만든 reading.html에 공개 주소를 찍는다. 머리의 canonical, og:url, (주면) 그림 주소만 고치고 본문은 건드리지 않는다."""
    errors = []
    if args.html is None or not args.html.exists():
        errors.append("--html에 render가 만든 reading.html을 주세요.")
    if not args.url or not args.url.startswith("http"):
        errors.append("--url에 이 페이지가 올라간 공개 주소(http로 시작)를 주세요.")
    if args.og_image_url and not args.og_image_url.startswith("http"):
        errors.append("--og-image-url은 http로 시작하는 절대 주소여야 합니다. 카카오톡은 절대 주소의 PNG만 받습니다.")
    if errors:
        print(json.dumps({"status": "blocked", "errors": errors}, ensure_ascii=False, indent=2))
        return 2
    text = args.html.read_text(encoding="utf-8")
    cut = text.find("</head>")
    if cut < 0:
        print(json.dumps({"status": "blocked", "errors": ["reading.html에 </head>가 없습니다. render가 만든 파일인지 보십시오."]}, ensure_ascii=False, indent=2))
        return 2
    head, body = text[:cut], text[cut:]
    a = lambda value: html.escape(value, quote=True)
    canonical, og_url = f'<link rel="canonical" href="{a(args.url)}">', f'<meta property="og:url" content="{a(args.url)}">'
    head = re.sub(r'<link rel="canonical"[^>]*>', "", head)
    head = re.sub(r'<meta property="og:url"[^>]*>', "", head)
    if re.search(r'<meta name="description"[^>]*>', head):
        head = re.sub(r'(<meta name="description"[^>]*>)', lambda m: m.group(1) + canonical + og_url, head, count=1)
    else:
        head = re.sub(r"(</title>)", lambda m: m.group(1) + canonical + og_url, head, count=1)
    if args.og_image_url:
        image = a(args.og_image_url)
        for pattern in (r'(<meta property="og:image" content=")[^"]*(">)', r'(<meta property="og:image:secure_url" content=")[^"]*(">)',
                        r'(<meta name="twitter:image" content=")[^"]*(">)'):
            head = re.sub(pattern, lambda m: m.group(1) + image + m.group(2), head)
    args.html.write_text(head + body, encoding="utf-8")
    record_path = args.html.with_name("share.json")
    record = json.loads(record_path.read_text(encoding="utf-8")) if record_path.exists() else {}
    record["url"] = args.url
    if args.og_image_url:
        record["image"] = args.og_image_url
    record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "ok", "kakao": args.url, "image": record.get("image"),
                      "say": f"카카오톡에 이 주소를 붙이십시오: {args.url}",
                      "cache": f"미리보기가 예전 것으로 뜨면 카카오 공유 디버거에서 캐시를 지웁니다({KAKAO_DEBUGGER})."},
                     ensure_ascii=False, indent=2))
    return 0


def render_html(message, packets, brief, guide_url=None, audit=None, share=""):
    verses, parallels = verse_index(packets), parallel_index(packets)
    v5 = message.get("schemaVersion") == 5
    knots, world, misreadings = brief.get("knots", []), brief.get("world", []), brief.get("misreadings", [])
    esc = html.escape
    para = lambda value, cls="": "".join(f"<p{' class=' + chr(34) + cls + chr(34) if cls else ''}>{esc(text)}</p>" for text in paragraphs(value))
    cards = []

    def add(section, step, body):
        cards.append((section, step, body))

    def quote(verse, text, big=False, summary=False):
        tail = " · 풀이" if summary else ""
        return f"<blockquote{' class=' + chr(34) + 'big' + chr(34) if big else ''}>{esc(text)}<cite><a href=\"{esc(verse['url'])}\">{esc(verse['address'])}{tail}</a></cite></blockquote>"

    def story_line(story):
        if v5:   # 1.1: 출처는 준비서의 이야기 재료에서 온다. 지어낸 장면은 없다.
            return material_line(story, brief, linked=True)
        source = story.get("source", {})
        if story.get("kind") == "witness":
            return WITNESS_LINE
        line = "지어낸 장면입니다." if story.get("kind") == "scene" else " · ".join(
            esc(part) for part in (source.get("author"), source.get("title"), source.get("year"), source.get("locator")) if part)
        return f"<a href=\"{esc(source['url'])}\">{line}</a>" if source.get("url") else line

    def story_html(story):
        return para(story["body"]) + f"<p class=\"src\">{story_line(story)}</p>" + para(story.get("back"))

    hook, closing = message["hook"], message["closing"]
    reading = "".join(f"<p><sup>{verse_number(v)[1]}</sup>{esc(verses[v]['text'])}</p>" for v in message.get("reading", []) if v in verses)
    edition_name = next((verses[v].get("edition", "") for v in message.get("reading", []) if v in verses), "")
    edition_name = {"GAE": "개역개정", "CBCK": "성경(한국천주교주교회의)"}.get(edition_name, edition_name)
    opening = "들어가며"
    # The cover carries the day's passage, so a reader meets the text before anyone speaks about it.
    add(opening, "", f"<div class=\"eyebrow\">{esc(message.get('passageRef', ''))}</div><h1>{esc(message['title'])}</h1>"
                     f"<blockquote class=\"passage\">{reading}<cite>{esc(message.get('passageRef', ''))} · {esc(edition_name)}</cite></blockquote>"
                     f"<p class=\"theme-line\">{esc(message['bigIdea'])}</p><p class=\"src\">아래 '다음'을 눌러 한 걸음씩 읽습니다. 한 편의 설교를 처음부터 끝까지 따라갑니다.</p>")
    add(opening, "이야기", f"<div class=\"eyebrow\">들어가며</div><h2>{esc(hook.get('title', ''))}</h2>{story_html(hook)}")
    for n, card in enumerate(message.get("scene", [])):
        lead = f"<p>{esc(hook['bridge'])}</p>" if n == 0 else ""
        source = f"<p class=\"src\">{esc(scene_refs(card, verses))}</p>" if scene_refs(card, verses) else ""
        if card.get("world"):
            source += f"<p class=\"src\">{world_refs([world[k] for k in card['world']], verses, linked=True)}</p>"
        add(opening, "그때 그 자리", f"<div class=\"eyebrow\">그때 그 자리</div><h2>{esc(card['title'])}</h2>{lead}{para(card['body'])}{source}")
    add(opening, "본문", f"<div class=\"eyebrow\">본문을 함께 읽습니다</div><h2>{esc(message.get('passageRef', ''))}</h2><blockquote>{reading}</blockquote>"
                        f"<p class=\"src\">오늘 붙들 말씀</p><p class=\"theme-line\">{esc(message['bigIdea'])}</p>")

    lookup = {(word.get("verseId", brief.get("focus")), word["quote"]): word for word in brief.get("words", [])}

    def tap_html(words, verse_ids):
        """The words of a verse as buttons; each opens the Korean, English and original wording side by side."""
        chips, panels = "", ""
        for n, word in enumerate(words):
            record = next((lookup[(verse_id, word["quote"])] for verse_id in verse_ids if (verse_id, word["quote"]) in lookup), {})
            verse_id = record.get("verseId", brief.get("focus"))
            names = {role: parallels.get(verse_id, {}).get(role, {}).get("edition", "") for role in ("english", "original")}
            chips += f"<button data-i=\"{n}\" aria-pressed=\"false\">{esc(word['quote'])}</button>"
            rows = f"<dt>개역개정</dt><dd>{esc(word['quote'])}</dd>"
            if record.get("english"):
                rows += f"<dt>{esc(names['english'] or '영어')}</dt><dd>{esc(record['english'])}</dd>"
            if record.get("original"):
                sound = f" · {esc(record['sound'])}" if record.get("sound") else ""
                rows += f"<dt>{esc(names['original'] or '원전')}</dt><dd>{esc(record['original'])}{sound}</dd>"
            panels += f"<div class=\"word\" data-i=\"{n}\"><dl>{rows}</dl><p>{esc(word['say'])}</p></div>"
        return f"<p class=\"src\">낱말을 하나씩 눌러 보십시오.</p><div class=\"chips\">{chips}</div>{panels}" if chips else ""

    for i, point in enumerate(message["points"]):
        section = f"{ORDINALS[i]} 말씀"
        head = lambda step: f"<div class=\"eyebrow\">{section}{' · ' + step if step in SHOWN_STEPS else ''}</div>"
        anchors = point["anchor"]
        anchor_html = "".join(quote(verses[a["verseId"]], a["quote"], big=True) for a in anchors)
        tap = tap_html(point.get("words", []), [a["verseId"] for a in anchors])
        add(section, "읽기", head("읽기") + anchor_html + tap)
        if point.get("then"):
            then = point["then"]
            today = f"<p class=\"today\"><span class=\"tag\">오늘로 치면</span>{esc(then['today'])}</p>" if then.get("today") else ""
            said = paragraphs(then["say"])
            cut = today_position(then, said)
            add(section, "그때 사람들에게는", head("그때 사람들에게는") + para(said[:cut]) + today + para(said[cut:])
                + f"<p class=\"src\">{world_refs([world[k] for k in then.get('world', [])], verses, linked=True)}</p>")
        number = f"<p class=\"number\">{esc(point['number'])}</p>" if v5 and point.get("number") else ""
        if point.get("imagine") and not v5:
            add(section, "그 사람의 자리에서", head("그 사람의 자리에서") + f"<h2>{esc(point['imagine']['who'])}</h2>" + para(point["imagine"]["say"])
                + "<p class=\"src\">본문에 없는 재구성입니다. 받아 온 절과 확인한 배경에 기대어 그렸습니다.</p>")
        add(section, "무슨 뜻인가", head("무슨 뜻인가") + para(point["observe"]) + f"<p class=\"ask\">{esc(point['ask'])}</p><button class=\"more\">답 보기</button>"
            f"<div class=\"reveal\"><p class=\"meaning\">{esc(point['meaning'])}</p>{number}<p class=\"declare\">{esc(point['declare'])}</p>{para(point['explain'])}</div>")
        if point.get("context"):
            body = "".join(quote(verses[item["verseId"]], item.get("quote") or item.get("summary"), summary=not item.get("quote")) + f"<p>{esc(item['say'])}</p>"
                           for item in point["context"])
            add(section, "앞뒤에서 보면", head("앞뒤에서 보면") + body)
        def found_card(item):
            tags = "".join(f"<span class=\"tag\">{esc(knots[index]['type'])} · {esc(knots[index]['where'])}</span> " for index in knot_indexes(item))
            extra = ""
            if item.get("link"):
                link = item["link"]
                extra = quote(verses[link["verseId"]], link.get("quote") or link.get("summary"), summary=not link.get("quote")) + f"<p>{esc(link['why'])}</p>"
            add(section, "찾아보니", head("찾아보니") + para(item["say"]) + extra + f"<p>{tags}</p>")

        def link_card(link):
            add(section, "다른 성경에서 보면", head("다른 성경에서 보면") + f"<span class=\"tag\">{esc(link['relation'])}</span>"
                + quote(verses[link["verseId"]], link.get("quote") or link.get("summary"), summary=not link.get("quote")) + f"<p>{esc(link['why'])}</p>")

        for late in (False, True):
            if late:
                for item in point.get("rest", []):
                    ask = f"<p class=\"ask\">{esc(item['ask'])}</p>" if item.get("ask") else ""
                    add(section, "이어지는 말씀", head("이어지는 말씀") + quote(verses[item["verseId"]], item["quote"], big=True)
                        + tap_html(item.get("words", []), [item["verseId"]]) + ask + para(item["say"]))
            for item in point.get("found", []):
                if (item.get("with") == "rest") == late:
                    found_card(item)
            for link in point.get("links", []):
                if (link.get("with") == "rest") == late:
                    link_card(link)
        if point.get("guard"):
            basis = world_refs([{"verses": misreadings[k].get("verses", [])} for k in point["guard"].get("misreading", []) if k < len(misreadings)], verses, linked=True)
            add(section, "오해하지 마십시오", head("오해하지 마십시오") + para(point["guard"]["say"]) + (f"<p class=\"src\">{basis}</p>" if basis else ""))
        trad = ""
        for heading, statement, sources in (tradition_rows(brief, point["church"].get("ground", []), i) if point.get("church") else []):
            rows = "".join(f"<tr><td>{esc(name)}</td><td>{source_html(source)}</td></tr>" for name, source in sources)
            names = ", ".join(name for name, _ in sources)
            trad += f"<details class=\"trad\"><summary>{heading} · {esc(names)}</summary><p>{esc(statement)}</p><table>{rows}</table></details>"
        if point.get("church"):
            add(section, "정론", head("정론: 교회의 고백") + para(point["church"]["say"]) + (f"<p class=\"src\">전통별 문헌에서 확인하기</p>{trad}" if trad else ""))
        labels = ["글자 그대로", "넓혀 보면", "그래서 나는"] if len(point["widen"]["steps"]) == 3 else ["글자 그대로", "그래서 나는"]
        steps = "".join(f"<li class=\"reveal{' on' if n == 0 else ''}\"><small>{labels[n]}</small>{esc(step)}</li>" for n, step in enumerate(point["widen"]["steps"]))
        add(section, "다시 읽기", head("다시 읽기") + anchor_html + f"<div><ol class=\"steps\">{steps}</ol><button class=\"more\">한 걸음 더</button></div>" + para(point["widen"].get("body")))
        if point.get("story"):
            add(section, "오늘의 이야기", head("오늘의 이야기") + story_html(point["story"]))
        inner = f"<div class=\"inner\">{para(mirror_inner(point))}</div>" if mirror_inner(point) else ""
        add(section, "나에게 묻기", head("나에게 묻기") + inner + f"<div class=\"mirror\">{para(mirror_asks(point))}</div>"
            f"<textarea id=\"mirror{i}\" placeholder=\"내 대답을 적어 둡니다. 이 기기에만 남습니다.\"></textarea>")
        live = "정행: 이렇게 사십시오" if point.get("practice") else "이렇게 사십시오"
        confess = f"<p class=\"confess\">{esc(point['confess'])}</p>" if v5 and point.get("confess") else ""
        bless = f"<p class=\"bless\">{esc(point['bless'])}</p>" if v5 and point.get("bless") else ""
        add(section, "정행" if point.get("practice") else "이렇게 사십시오", head(live) + number + f"<p class=\"declare\">{esc(point['declare'])}</p>"
            + para((point.get("practice") or {}).get("say")) + para(point["exhort"]) + confess + bless)

    today_section = "오늘"
    for n, (key, name) in enumerate(APPLY):
        part = message["apply"][key]
        lead = "<h2>오늘 우리 자리에서</h2>" if n == 0 else ""
        limit = f"<p class=\"limit\">{esc(part['limit'])}</p>" if part.get("limit") else ""
        ask = (f"<div class=\"mirror\"><p>{esc(part['ask'])}</p></div><textarea id=\"apply{n}\" placeholder=\"내 대답을 적어 둡니다. 이 기기에만 남습니다.\"></textarea>"
               if part.get("ask") else "")
        add(today_section, name, f"<div class=\"eyebrow\">현대 적용 · {name}</div>{lead}{para(part['say'])}{limit}{ask}")

    ending = "맺으며"
    add(ending, "되짚기", "<div class=\"eyebrow\">맺으며</div>" + para(closing.get("echo")) + "<h2>오늘 붙든 말씀</h2><ul class=\"recap\">" + "".join(f"<li>{esc(line)}</li>" for line in paragraphs(closing["recap"]))
        + f"</ul><p class=\"theme-line\">{esc(message['bigIdea'])}</p>")
    week = f"<p><strong>이번 주 한 가지</strong> {esc(closing['thisWeek'])}</p>" if closing.get("thisWeek") else ""
    add(ending, "기도", f"<div class=\"eyebrow\">함께 드리는 기도</div>{para(closing['prayer'], 'prayer')}<p>{esc(closing['blessing'])}</p>{week}"
                        "<textarea id=\"keep\" placeholder=\"오늘 말씀에서 붙들 한 문장을 적어 둡니다. 이 기기에만 남습니다.\"></textarea>")
    stories = [("들어가며", hook)] + [(f"{ORDINALS[i]} 말씀", point["story"]) for i, point in enumerate(message["points"]) if point.get("story")]
    rows = "".join(f"<tr><td>{name}</td><td>{story_line(story)}</td></tr>" for name, story in stories)
    editions = {}
    for verse in verses.values():
        if verse.get("edition") and verse.get("url"):
            editions.setdefault(verse["edition"], verse["url"])
    for entries in parallels.values():
        for entry in entries.values():
            editions.setdefault(entry["edition"], entry["url"])
    texts = " · ".join(f"<a href=\"{esc(url)}\">{esc(edition)}</a>" for edition, url in editions.items())
    if any(verse.get("source") == "bundled" for verse in verses.values()):
        texts += " · 일부 본문은 인터넷 없이 스킬에 담긴 사본에서 읽었습니다. 인용하기 전에 위 주소에서 확인하십시오."
    guide = f"<p><a href=\"{esc(guide_url)}\">학습판 전체 보기</a></p>" if guide_url else ""
    if v5 and audit:
        guide += f"<p class=\"src\">{esc(audit_line(audit))}</p>"
    world_rows = "".join(f"<tr><td>{esc(item.get('kind', ''))}</td><td>{esc(item.get('fact', ''))}<br><span class=\"src\">{world_refs([item], verses, linked=True)}</span></td></tr>" for item in world)
    add(ending, "근거", f"<div class=\"eyebrow\">근거와 출처</div><h2>이 설교가 서 있는 자리</h2><p class=\"src\">성경 본문: {texts}</p>"
                        f"<details class=\"trad\" open><summary>이야기의 출처</summary><table>{rows}</table></details>"
                        f"<details class=\"trad\"><summary>그때 그 자리의 출처</summary><table>{world_rows}</table></details>"
                        "<p class=\"src\">함께 읽는 본문은 <a href=\"https://www.openbible.info/labs/cross-references/\">OpenBible.info Cross References</a>(CC BY)에서 찾고 "
                        f"각 본문을 직접 열어 관계를 확인했습니다. 전통별 문헌은 말씀마다 '정론: 교회의 고백'에 있습니다.</p>{guide}")

    names = list(dict.fromkeys(section for section, _, _ in cards))
    jump = "".join(f"<button data-section=\"{esc(name)}\"><span class=\"short\">{esc(name.replace(' 말씀', ''))}</span>"
                   f"<span class=\"full\">{esc(name)}</span><em></em></button>" for name in names)
    css, script = card_assets()
    shade = "<button class=\"shade\" aria-label=\"화면 밝기 바꾸기\"></button>"
    sections = "".join(f"<section class=\"card\" data-section=\"{esc(section)}\" data-step=\"{esc(step)}\">{body}</section>" for section, step, body in cards)
    return (f"<!doctype html><html lang=\"ko\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>{esc(message['title'])} · BNOC</title>{share}<script>{THEME_BOOT}</script><style>{css}</style></head><body>"
            f"<header class=\"bar\"><div class=\"brand\">BNOC · 말씀 읽기</div><div class=\"ref\">{esc(message.get('passageRef', ''))}</div>"
            f"<div class=\"theme\"><span class=\"title\">{esc(message['title'])}</span><span class=\"idea\">{esc(message['bigIdea'])}</span></div>"
            f"<div class=\"where\"><span id=\"where\"></span><b id=\"step\"></b>{shade}</div><div class=\"track\"><i></i></div><div class=\"jump\">{jump}</div>"
            f"<div class=\"hint\">{shade}<br>키보드의 좌우 화살표로도 넘깁니다.</div></header>"
            f"<main>{sections}</main><nav><button id=\"prev\" class=\"ghost\">이전</button><span id=\"count\"></span><button id=\"next\">다음</button></nav>"
            f"<script>{script}</script></body></html>")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check-brief", "check", "render", "seal", "share"])
    parser.add_argument("--message", type=Path)
    parser.add_argument("--passage", type=Path)
    parser.add_argument("--evidence", type=Path, action="append", default=[])
    parser.add_argument("--brief", type=Path)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--guide-url", help="낱말부터 차례로 읽는 긴 학습판(guide.html)이 따로 있으면 그 주소. 마지막 화면에서 잇는다.")
    parser.add_argument("--audit", type=Path, help="5판: 검수 기록(audit.json). render는 도장이 찍힌 검수 기록이 있어야 화면을 만든다.")
    parser.add_argument("--draft", action="store_true", help="검수용 초안: 검수 기록 없이 message.md만 만든다(reading.html은 만들지 않는다).")
    parser.add_argument("--url", help="이 화면이 올라갈 공개 주소(선택). canonical과 og:url에 들어가고, 썸네일은 그 폴더의 og.png가 된다.")
    parser.add_argument("--og-image-url", help="썸네일의 절대 주소. 주면 다른 것보다 이것을 쓴다.")
    parser.add_argument("--html", type=Path, help="share: 주소를 찍을 reading.html")
    args = parser.parse_args()
    load = lambda path: json.loads(path.read_text(encoding="utf-8-sig"))
    if args.command == "seal":
        return seal(args, load, parser)
    if args.command == "share":
        return share_command(args)
    if args.passage is None:
        parser.error(f"{args.command}에는 --passage가 필요합니다.")
    packets, skipped = [load(args.passage)], []
    for path in args.evidence:
        packet = load(path)
        # Only passage packets from reader.py carry verses. Cross-reference and usage reports are reading aids.
        verses = packet.get("verses") if isinstance(packet, dict) else None
        if isinstance(verses, list) and verses and all(isinstance(verse, dict) and "id" in verse for verse in verses):
            packets.append(packet)
        else:
            skipped.append(path.name)
    if skipped:
        print(f"참고: {', '.join(skipped)}은 본문 파일이 아니어서 건너뜁니다. --evidence에는 reader.py passage로 받은 파일만 줍니다.", file=sys.stderr)
    brief = load(args.brief) if args.brief else None
    if args.command == "check-brief":
        if brief is None:
            parser.error("check-brief에는 --brief가 필요합니다.")
        problems = check_brief5(brief, packets) if brief.get("schemaVersion") == 5 else check_brief(brief, packets)
        print(json.dumps({"status": "ok" if not problems.errors else "blocked", "errors": problems.errors, "warnings": problems.warnings}, ensure_ascii=False, indent=2))
        return 0 if not problems.errors else 2
    if not args.message:
        parser.error("--message가 필요합니다.")
    if args.command == "render" and brief is None:
        parser.error("render에는 --brief가 필요합니다. 낱말 카드와 전통별 문헌이 준비서에서 나옵니다.")
    message = load(args.message)
    problems, stats = check(message, packets, brief)
    if brief is not None:
        brief_problems = check_brief5(brief, packets) if brief.get("schemaVersion") == 5 else check_brief(brief, packets)
        problems.errors.extend("준비서: " + error for error in brief_problems.errors)
        problems.warnings.extend("준비서: " + warning for warning in brief_problems.warnings)
    v5 = message.get("schemaVersion") == 5
    audit = None
    if args.command == "render" and v5 and not args.draft:
        # 1.1: 검수가 관문이다. 도장이 찍힌 검수 기록이 없으면 화면을 만들지 않는다(references/korean-review.md).
        if args.audit is None or not args.audit.exists():
            problems.errors.append("검수 기록(--audit audit.json)이 없어 화면을 만들지 않았습니다. 쓴 사람이 아닌 검토자가 references/korean-review.md의 '본문 대조와 검수 기록'대로 읽고 "
                                   "message.py seal로 도장을 찍은 뒤에 render하십시오. 검수용 초안은 --draft로 만듭니다.")
        else:
            audit = load(args.audit)
            problems.errors.extend("검수 기록: " + error for error in check_audit(audit, message).errors)
            problems.errors.extend("검수 기록: " + error for error in seal_problems(audit, message, brief))
    if args.command == "render":
        for name, value in (("--url", args.url), ("--og-image-url", args.og_image_url)):
            if value is not None and not value.startswith("http"):
                problems.errors.append(f"{name}은 http로 시작하는 공개 주소여야 합니다: '{value}'. 카카오톡 미리보기는 절대 주소만 읽습니다.")
    report = {"status": "ok" if not problems.errors else "blocked", "errors": problems.errors, "warnings": problems.warnings, "stats": stats}
    if args.command == "render" and not problems.errors:
        if args.out_dir is None:
            parser.error("render에는 --out-dir가 필요합니다.")
        args.out_dir.mkdir(parents=True, exist_ok=True)
        if args.draft:
            (args.out_dir / "message.md").write_text(render_markdown(message, packets, brief, draft=True), encoding="utf-8")
            report["draft"] = "검수용 초안 message.md만 만들었습니다. 화면(reading.html)은 검수와 seal 뒤에 만듭니다."
        else:
            settings, share_warnings, missing = share_settings()
            meta = share_meta(message, args.url, args.og_image_url, settings, missing)
            report["warnings"].extend(share_warnings)
            report["share"] = {"files": write_share_set(args.out_dir, meta, missing), "title": meta["title"], "url": meta["url"], "image": meta["image"]}
            (args.out_dir / "message.md").write_text(render_markdown(message, packets, brief, audit=audit), encoding="utf-8")
            (args.out_dir / "reading.html").write_text(render_html(message, packets, brief, args.guide_url, audit=audit, share=share_head(meta)), encoding="utf-8")
            (args.out_dir / "message-receipt.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not problems.errors else 2


def seal(args, load, parser):
    """검토자의 도장: 검수 기록이 다 닫혔으면 지금의 원고와 준비서의 내용 지문과 시각을 audit.json의 seal에 쓴다."""
    if not (args.message and args.brief and args.audit):
        parser.error("seal에는 --message, --brief, --audit가 필요합니다.")
    message, brief = load(args.message), load(args.brief)
    audit = load(args.audit) if args.audit.exists() else None
    problems = Problems()
    if audit is None:
        problems.need(False, f"검수 기록 {args.audit.name}이 없습니다. references/korean-review.md의 보기대로 먼저 쓰십시오.")
    else:
        problems.need(message.get("schemaVersion") == 5, "도장은 5판 원고에 찍습니다. 3판 원고는 검수 기록 없이 render합니다.")
        problems.errors.extend(check_audit(audit, message).errors)
    if problems.errors:
        print(json.dumps({"status": "blocked", "errors": problems.errors, "warnings": problems.warnings}, ensure_ascii=False, indent=2))
        return 2
    audit["seal"] = {"message": fingerprint(message), "brief": fingerprint(brief),
                     "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}
    args.audit.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "ok", "seal": audit["seal"], "note": "이 뒤에 원고나 준비서를 한 글자라도 고치면 도장이 풀립니다."}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as error:
        # A manuscript whose shape is far from the spec should get a sentence to act on, not a stack trace.
        print(json.dumps({"status": "blocked", "errors": [
            f"원고나 준비서의 모양이 규격과 달라 검사를 끝내지 못했습니다({type(error).__name__}: {error}). "
            "목록이어야 할 칸에 글이 있거나, 차례 번호가 있어야 할 칸에 다른 것이 있는지 references/message.md의 뼈대와 견주어 보십시오."], "warnings": []},
            ensure_ascii=False, indent=2))
        code = 2
    raise SystemExit(code)
