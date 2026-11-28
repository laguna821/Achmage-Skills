"""Resolve displayed English and original-language units for a verified passage."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import defaultdict
from xml.etree.ElementTree import ParseError

from bundle import kjv_chapter
from corpora import GREEK, HEBREW, corpus_location, fetch_bytes, hebrew_verses, load_book
from passages import CBCK, GAE, name_key, parse_reference, plain, text_sha256

VERSES = re.compile(r"""<span class=["']verse["'] id=["']V(\d+)["']>.*?</span>""", re.S)
ENGLISH = {
    "KJV": ("eng-kjv", "King James Version", "KJV · eBible.org, public domain"),
    "WEB": ("eng-web", "World English Bible Classic", "World English Bible Classic · eBible.org, public domain"),
    "BSB": ("engbsb", "Berean Standard Bible", "Berean Standard Bible · eBible.org, public domain"),
}
GREEK_OT = {"TOB", "JDT", "1MA", "2MA", "WIS", "SIR", "BAR"}
ALIASES = {
    "kjv": "KJV", "kingjamesversion": "KJV", "web": "WEB", "worldenglishbible": "WEB",
    "bsb": "BSB", "bereanstandardbible": "BSB",
    "sblgnt": "SBLGNT", "wlc": "WLC", "oshb": "WLC", "grcbre": "LXX",
    "brentonseptuagint": "LXX", "lxx": "LXX", "esv": "ESV", "net": "NET", "niv": "NIV",
}
ORIGINAL = {"SBLGNT", "WLC", "LXX"}
OTHER_LANGUAGE_IDS = {"bhs", "bhq", "tr", "na28", "byz", "mt", "thgnt", "lxx"}
# These chapters include changed divisions outside the explicitly audited cases below.
REVIEW_CHAPTERS = {
    "EST": None, "JOL": None, "MAL": None, "PSA": None,
    "DAN": {3, 4, 5, 6, 13, 14}, "ACT": {19}, "2CO": {13},
    "PHP": {1}, "3JN": {1}, "REV": {12, 13},
}
ALIGNMENT_SOURCE = "https://github.com/STEPBible/STEPBible-Data/tree/5de0a47f35f0fc13dfe1430d104e5db8a4285f9c/Versification"


def normalized_text(value):
    substitutions = str.maketrans({"’": "'", "ʼ": "'", "‘": "'", "¶": None})
    return "".join(unicodedata.normalize("NFC", value).translate(substitutions).split())


def ebible_chapter(catalog, book, chapter, fetch):
    width = 3 if book == "PSA" else 2
    url = f"https://ebible.org/{catalog}/{book}{chapter:0{width}d}.htm"
    carried = kjv_chapter(book, chapter) if catalog == "eng-kjv" else None
    if carried:
        return {marker: (text, "en") for marker, text in carried[0].items()}, url, carried[1]
    data = fetch(url)
    raw = data.decode("utf-8-sig")
    if f'rel="canonical" href="{url}"' not in raw:
        raise ValueError("eBible.org 판본과 장 주소가 일치하지 않습니다.")
    marks = list(VERSES.finditer(raw))
    verses = {}
    for i, mark in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(raw)
        block = re.split(r"<(?:ul|div)\s+class=['\"](?:tnav|footnote|copyright)\b", raw[mark.end():end], maxsplit=1)[0]
        text = plain(block, {"notemark", "popup", "xref", "s", "s1", "s2", "r", "d", "ms", "ms1", "cl", "mt", "mt1"})
        text = text.removeprefix("¶").strip()
        if not text or mark[1] in verses:
            raise ValueError("eBible.org에서 절 경계를 확인할 수 없습니다.")
        verses[mark[1]] = (text, "grc" if catalog == "grcbrent" else "en")
    if not verses:
        raise ValueError("해당 판본에서 장을 찾을 수 없습니다.")
    return verses, url, hashlib.sha256(data).hexdigest()


def original_book(version, book, fetch):
    if version == "WLC":
        _, url, link = corpus_location("morphhb", book)
        raw = fetch(url)
        chapters = defaultdict(dict)
        mappings = defaultdict(list)
        for chapter, marker, text, words, refs in hebrew_verses(raw, book):
            langs = {lang for _, _, lang in words}
            if text and langs:
                chapters[chapter][marker] = (text, next(iter(langs)) if len(langs) == 1 else "he-arc")
            for kjv_chapter, kjv_marker in refs:
                mappings[int(kjv_chapter), kjv_marker].append((chapter, marker))
        return chapters, link, hashlib.sha256(raw).hexdigest(), mappings
    _, link, checksum, rows = load_book("morphgnt", book, fetch)
    chapters = defaultdict(lambda: defaultdict(list))
    for chapter, verse, text, _, lang in rows:
        chapters[chapter][verse].append((text, lang))
    for number, units in chapters.items():
        for marker, tokens in units.items():
            langs = tuple(dict.fromkeys(lang for _, lang in tokens))
            language = langs[0] if len(langs) == 1 else "he-arc"
            units[marker] = (" ".join(text for text, _ in tokens), language)
    return chapters, link, checksum, {}


def alignment(base, version, book, chapter, marker, origins):
    if not marker.isdecimal() or base["status"] != "text":
        return None, "이 판본 단위의 절 경계를 확인해야 합니다."
    number = int(marker)
    if book == "PSA" and chapter == 3:
        if base["edition"] == GAE and 1 <= number <= 8:
            return (str(number + 1), ALIGNMENT_SOURCE) if version == "WLC" else (marker, "시편 3편 개역개정·KJV")
        if base["edition"] == CBCK and 2 <= number <= 9:
            return (str(number - 1), ALIGNMENT_SOURCE) if version in ENGLISH else (marker, ALIGNMENT_SOURCE)
        if base["edition"] == CBCK and number == 1 and version == "WLC":
            return marker, ALIGNMENT_SOURCE
        return None, "시편 머리글과 절 번호가 판본별로 다릅니다."
    if book == "2MA" and chapter == 12 and 43 <= number <= 45 and version in {"KJV", "LXX"}:
        return marker, "2마카 12:43–45의 주교회의·KJV 외경·Brenton 본문 대조"
    if book in REVIEW_CHAPTERS and (REVIEW_CHAPTERS[book] is None or chapter in REVIEW_CHAPTERS[book]):
        if not (book == "PSA" and len(origins) == base.get("chapterSize")):
            return None, "판본별 절 번호 또는 절 경계의 대응을 확인해야 합니다."
    if book in GREEK_OT:
        return None, "제2경전 판본 사이에서 해당 절의 대응을 확인해야 합니다."
    base_last = base.get("chapterLast")
    original_last = max(map(int, origins)) if origins else None
    if base_last is None or original_last != base_last:
        return None, "장의 절 범위가 달라 해당 절의 대응 확인이 필요합니다."
    return marker, "같은 장과 절 번호 대조"


def designated(blocks, role, default):
    for block in blocks:
        label = name_key(block["label"])
        version = ALIASES.get(label)
        if role == "english" and version in ENGLISH.keys() | {"ESV", "NET", "NIV"}:
            return version, block
        if role == "original" and (version in ORIGINAL or label in OTHER_LANGUAGE_IDS):
            return version or block["label"], block
    return default, None


def select_parallel(packet, fetch=fetch_bytes):
    def choose(version, book, chapter):
        if version in ENGLISH or version == "LXX":
            key = (version, book, chapter)
            if key not in content:
                catalog = "grcbrent" if version == "LXX" else ENGLISH[version][0]
                content[key] = ebible_chapter(catalog, book, chapter, fetch)
            return content[key]
        key = (version, book)
        if key not in content:
            content[key] = original_book(version, book, fetch)
        chapters, link, checksum, _ = content[key]
        return chapters.get(chapter, {}), link, checksum

    content = {}
    items = []
    blocks = packet["comparisonInput"]
    for base in packet["verses"]:
        book, raw_chapter, marker = base["id"].split(":")[1].split(".")
        chapter = int(raw_chapter)
        default_original = "SBLGNT" if book in GREEK else "WLC" if book in HEBREW else "LXX"
        for role, default in (("english", "KJV"), ("original", default_original)):
            version, block = designated(blocks, role, default)
            item = {"baseId": base["id"], "role": role, "edition": version, "status": "unavailable"}
            items.append(item)
            if version not in (ENGLISH if role == "english" else {default_original}):
                item["reason"] = "입력 판본에서 인용할 본문과 절 대응을 독립적으로 확인해야 합니다."
                continue
            try:
                verses, url, checksum = choose(version, book, chapter)
                target_chapter = chapter
                counterpart, basis = alignment(base, version, book, chapter, marker, verses)
                if version == "WLC" and base["edition"] == GAE and base["status"] == "text":
                    _, _, _, explicit = content[(version, book)]
                    offsets = explicit.get((chapter, marker), [])
                    if offsets:
                        kjv, _, _ = choose("KJV", book, chapter)
                        if len(offsets) != 1 or base.get("chapterSize") != len(kjv) or marker not in kjv:
                            counterpart, basis = None, "OSHB의 KJV 절 대응을 개역개정에 적용하려면 추가 확인이 필요합니다."
                        else:
                            target_chapter, counterpart = offsets[0]
                            verses, _, _ = choose(version, book, target_chapter)
                            basis = "OSHB 원전의 KJV 절 번호 대응 주기"
                if counterpart is None or counterpart not in verses:
                    item["reason"] = basis if counterpart is None else "선택한 판본에 대응하는 절을 확인하지 못했습니다."
                    continue
            except (OSError, ValueError, ParseError, KeyError):
                item["reason"] = "판본의 출처에서 해당 장·절을 확인할 수 없습니다."
                continue
            text, language = verses[counterpart]
            address = f"{book} {target_chapter}:{counterpart}"
            if version in ENGLISH:
                credit = ENGLISH[version][2]
                url += "#V" + counterpart
            elif version == "SBLGNT":
                credit = "The Greek New Testament: SBL Edition © 2010 Society of Biblical Literature and Logos Bible Software · CC BY 4.0"
            elif version == "WLC":
                credit = "Original work of the Open Scriptures Hebrew Bible · CC BY 4.0 · 형태 표지를 제외한 기록 본문"
            else:
                credit = "Brenton Greek Septuagint · eBible.org, public domain"
                url += "#V" + counterpart
            if block is not None:
                item["fromNote"] = True
            item.update({"id": f"{version}:{book}.{target_chapter}.{counterpart}", "status": "verified",
                         "address": address, "language": language, "url": url, "credit": credit,
                         "basis": basis, "text": text, "textSha256": text_sha256(text), "pageSha256": checksum})

    # Check a pasted edition against the complete ordered range. A wrong named verse
    # must never borrow the verified text of a different passage from the same note.
    for role in ("english", "original"):
        group = [item for item in items if item["role"] == role and item.get("fromNote")]
        if not group:
            continue
        _, block = designated(blocks, role, "")
        try:
            expected = [(item["id"].split(":")[1].rsplit(".", 1)[0], item["id"].rsplit(".", 1)[1]) for item in group]
            parsed = parse_reference(block["reference"])
            actual = [(f"{address.book.code}.{address.first_chapter}", address.first_verse,
                       f"{address.book.code}.{address.last_chapter}", address.last_verse) for _, address in parsed]
            scope_ok = bool(actual and (actual[0][0], actual[0][1]) == expected[0] and
                            (actual[-1][2], actual[-1][3]) == expected[-1])
        except (ValueError, KeyError):
            scope_ok = False
        current = " ".join(item["text"] for item in group)
        if not scope_ok or normalized_text(block["text"]) != normalized_text(current):
            for item in group:
                reason = "노트의 장절 또는 본문이 출처와 일치하지 않습니다. 원래 노트에서 확인하세요."
                saved = {key: item[key] for key in ("role", "baseId", "edition")}
                item.clear()
                item.update(saved, status="unavailable", reason=reason)
    packet["parallelText"] = items
    packet["schemaVersion"] = 2
    return packet
