"""Edition-aware reference parsing and bounded official chapter extraction."""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import unicodedata
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

from bundle import cbck_chapter, gae_chapter

GAE = "GAE"
CBCK = "CBCK"
EDITIONS = {GAE: "성경전서 개역개정판", CBCK: "한국천주교주교회의 성경"}
ATTRIBUTIONS = {GAE: "성경전서 개역개정판 © 대한성서공회", CBCK: "성경 © 한국천주교주교회의"}
TABLE = Path(__file__).resolve().parents[1] / "references" / "books.tsv"
VERSE = r"(?:[0-9]+(?:\([0-9]+\))?|\([0-9]+\))"
SPAN = re.compile(rf"(?P<start>{VERSE})(?:-(?:(?P<last_chapter>[0-9]+)[:.])?(?P<end>{VERSE}))?")
GAE_MARKER = re.compile(r'<span\s+class=["\x27]number["\x27]>([0-9]+(?:-[0-9]+)?).*?</span>', re.S | re.I)


def text_sha256(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def name_key(value):
    return re.sub(r"[\s.]", "", unicodedata.normalize("NFKC", value)).casefold()


@dataclass(frozen=True)
class Book:
    code: str
    gae: str
    cbck: str
    chapters: int
    title: str
    aliases: tuple[str, ...]

    def limit(self, edition):
        if edition == CBCK:
            return self.chapters
        if self.gae == "-":
            return 0
        return {"JOL": 3, "DAN": 12, "MAL": 4}.get(self.code, self.chapters)

    def label(self, edition):
        return self.title if edition == CBCK else self.aliases[0]


def load_books():
    books = {}
    for line in TABLE.read_text(encoding="utf-8").splitlines():
        code, gae, cbck, chapters, title, aliases = line.split("\t")
        books[code] = Book(code, gae, cbck, int(chapters), title, tuple(x.strip() for x in aliases.split(",")))
    return books


BOOKS = load_books()
ALIASES = {}
for book in BOOKS.values():
    for alias in (book.code, book.gae, book.cbck, book.title, *book.aliases):
        if alias != "-":
            key = name_key(alias)
            if key in ALIASES and ALIASES[key] != book:
                raise ValueError(f"Book alias collision: {alias}")
            ALIASES[key] = book
BOOK_NAMES = sorted(ALIASES, key=len, reverse=True)
ADDITION_ALIASES = {
    "수산나": ("DAN", 13), "susanna": ("DAN", 13), "sus": ("DAN", 13),
    "벨과용": ("DAN", 14), "벨과뱀": ("DAN", 14), "belandthedragon": ("DAN", 14),
    "예레미야의편지": ("BAR", 6), "letterofjeremiah": ("BAR", 6),
}
EXPLICIT_CBCK = {"에스테르기그리스어", "에스더부록", "esg"}


@dataclass(frozen=True)
class Address:
    book: Book
    first_chapter: int
    first_verse: str | None
    last_chapter: int
    last_verse: str | None


def parse_segment(value, inherited=None):
    value = re.sub(r"(?<=[0-9])(?:장|편)", ":", name_key(value))
    value = re.sub(r"(?<=[0-9)])절", "", value)
    value = value.rstrip(":")
    alias = next((candidate for candidate in sorted(ADDITION_ALIASES, key=len, reverse=True)
                  if value.startswith(candidate)), None)
    if alias:
        code, chapter = ADDITION_ALIASES[alias]
        remainder = value[len(alias):]
        if remainder.startswith("1:"):
            remainder = remainder[2:]
        return verse_span(BOOKS[code], chapter, remainder, CBCK)

    for candidate in BOOK_NAMES:
        if not value.startswith(candidate) or not value[len(candidate):][:1].isdigit():
            continue
        book = ALIASES[candidate]
        remainder = value[len(candidate):]
        # In a one-chapter book, a naked non-1 numeric reference is a verse.
        if book.chapters == 1 and ":" not in remainder and remainder != "1":
            return verse_span(book, 1, remainder, None)
        preferred = CBCK if candidate in EXPLICIT_CBCK or (candidate == name_key(book.title) and book.title != book.aliases[0]) else None
        chapter, sep, rest = remainder.partition(":")
        if not sep and re.fullmatch(r"\d+-\d+", chapter):
            start, end = map(int, chapter.split("-"))
            return Address(book, start, None, end, None), preferred
        if not chapter.isdecimal():
            raise ValueError(f"장 번호를 확인하세요. {value}")
        return verse_span(book, int(chapter), rest, preferred)
    if inherited:
        if ":" in value:
            chapter, rest = value.split(":", 1)
            if chapter.isdecimal():
                return verse_span(inherited.book, int(chapter), rest, None)
        return verse_span(inherited.book, inherited.last_chapter, value, None)
    raise ValueError(f"성경 책 이름과 장절을 확인하세요. {value}")


def verse_span(book, chapter, remainder, preferred):
    if not remainder:
        return Address(book, chapter, None, chapter, None), preferred
    match = SPAN.fullmatch(remainder)
    if not match:
        raise ValueError(f"절 번호를 확인하세요. {remainder}")
    first, last_chapter, end = match.groups()
    return Address(book, chapter, first, int(last_chapter or chapter), end or first), preferred


def parse_reference(reference, edition=None):
    value = unicodedata.normalize("NFKC", reference).strip()
    value = re.sub(r"[–—−~〜]", "-", value)
    # Convert only the chapter/verse separator. A period in a book abbreviation is ignored.
    value = re.sub(r"(?<=[0-9])\.(?=[0-9])", ":", value)
    pieces = re.split(r"\s*[;,，；+]\s*", value)
    if not value or any(not piece for piece in pieces):
        raise ValueError("책과 장절을 써 주세요. 예를 들어 눅 11:3, 마 6:11입니다.")
    parsed = []
    inherited = None
    for part in pieces:
        address, preferred = parse_segment(part, inherited)
        cbck_only = (address.book.gae == "-" or
                     address.book.code == "DAN" and address.last_chapter > 12 or
                     any("(" in v for v in (address.first_verse or "", address.last_verse or "")))
        selected = edition or (CBCK if cbck_only else preferred or (parsed[-1][0] if inherited and inherited.book == address.book else GAE))
        if selected == GAE and cbck_only:
            raise ValueError("이 장절은 주교회의 판본(CBCK) 주소를 사용합니다.")
        if not (1 <= address.first_chapter <= address.last_chapter <= address.book.limit(selected)):
            raise ValueError(f"{EDITIONS[selected]}의 장 번호를 확인하세요. {part}")
        parsed.append((selected, address))
        inherited = address
    if len({selected for selected, _ in parsed}) != 1:
        raise ValueError("한 읽기 안내에 쓸 기준 판본을 지정하거나 판본별로 나눠 주세요.")
    return parsed


class PlainText(HTMLParser):
    """Drop publisher note markers and preserve text across inline elements."""
    def __init__(self, skip=()):
        super().__init__(convert_charrefs=True)
        self.skip = set(skip)
        self.stack = []
        self.parts = []

    def handle_starttag(self, tag, attrs):
        options = dict(attrs)
        if tag == "br":
            self.parts.append(" ")
        if tag not in {"br", "img", "input", "meta", "link", "hr"}:
            hide = (
                tag in {"script", "style"} or
                bool(set(options.get("class", "").split()) & self.skip) or
                "display:none" in options.get("style", "").replace(" ", "")
            )
            self.stack.append((tag, hide))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, value):
        if not any(hidden for _, hidden in self.stack):
            self.parts.append(value)


def plain(value, skip=()):
    parser = PlainText(skip)
    parser.feed(value)
    return " ".join("".join(parser.parts).split())


def parse_gae(raw, book, chapter):
    # The verse-marker and containing-span strategy follows BNOC automation/bible.py.
    # Its MIT license and exact source are recorded in references/bnoc-license.txt.
    if not re.search(r"<b>\s*개역개정\s*</b>", raw):
        raise ValueError("대한성서공회: 개역개정 표기를 확인하지 못했습니다.")
    header = re.search(r'class=["\x27]chapNum["\x27]>(.*?)</font>', raw, re.S)
    heading = re.search(r'class=["\x27]titleBg["\x27]>(.*?)</div>', raw, re.S)
    names = {book.label(GAE), *book.aliases[:3]}
    expected = f"제{chapter}" + ("편" if book.code == "PSA" else "장")
    single_address = (not header and chapter == book.limit(GAE) == 1 and heading
                      and re.search(r"\s1:\d+\s*\]$", plain(heading[1])))
    if not single_address and (not header or name_key(plain(header[1])) != expected):
        raise ValueError(f"대한성서공회: 장 제목이 요청과 다릅니다. {book.code}.{chapter}")
    if not heading or not any(name_key(name) in name_key(plain(heading[1])) for name in names):
        raise ValueError(f"대한성서공회: 책 제목이 요청과 다릅니다. {book.code}.{chapter}")
    units = {}
    for marker in GAE_MARKER.finditer(raw):
        depth = 0
        for tag in re.finditer(r"</?span\b[^>]*>", raw[marker.end():], re.I):
            if not tag[0].startswith("</"):
                depth += 1
            elif depth:
                depth -= 1
            else:
                break
        else:
            raise ValueError("대한성서공회: 절 경계가 바뀌었습니다.")
        insert_unit(units, marker[1], plain(raw[marker.end():marker.end()+tag.start()], {"D2", "comment", "smallTitle"}))
    if book.code == "ACT" and chapter == 24 and "7" not in units and "6하반-8상반 없음" in units.get("6", ""):
        # The printed note covers the skipped marker. Preserve its source and absence.
        units = {key: val for marker, verse in units.items()
                 for key, val in (((marker, verse), ("7", "(없음)")) if marker == "6" else ((marker, verse),))}
    return units


CBCK_ROW = re.compile(
    r'<span class="highlight">\s*([^<]+)\s*</span>\s*</div>\s*'
    r'<div class="col-11">\s*<div class="text-justify">(.*?)</div>',
    re.S | re.I,
)


def parse_cbck(raw, book, chapter):
    suffix = "편" if book.code == "PSA" else "장"
    headers = [name_key(plain(x)) for x in re.findall(r"<h2\b[^>]*>(.*?)</h2>", raw, re.S)]
    expected = re.escape(name_key(f"{book.title}{chapter}"))
    # CBCK can display a second psalm number in parentheses. The first
    # number identifies the requested chapter and must still match exactly.
    numbered = expected + (r"(?:\([0-9]+\))?" if book.code == "PSA" else "") + suffix
    if not any(re.fullmatch(numbered, header) for header in headers):
        raise ValueError(f"주교회의: 책·장 제목이 요청과 다릅니다. {book.code}.{chapter}")
    units = {}
    for match in CBCK_ROW.finditer(raw):
        marker = html.unescape(match[1]).strip()
        if not re.fullmatch(rf"{VERSE}(?:-{VERSE})?", marker):
            raise ValueError(f"주교회의: 인식할 수 없는 절 표기 {marker}")
        text = plain(match[2], {"annotation"})
        if marker == next(reversed(units), None) and text:
            # The publisher repeats a verse number at a paragraph break inside the verse.
            units[marker] += " " + text
        else:
            insert_unit(units, marker, text)
    return units


def insert_unit(units, marker, text):
    if marker in units or not text:
        raise ValueError(f"빈 본문 또는 중복 절 주소 {marker}")
    units[marker] = text


def chapter_url(edition, book, chapter):
    if edition == GAE:
        return f"https://www.bskorea.or.kr/bible/korbibReadpage.php?version=GAE&book={book.gae}&chap={chapter}"
    return f"https://bible.cbck.or.kr/Knb/{book.cbck}/{chapter}"


def fetch_chapter(edition, book, chapter):
    url = chapter_url(edition, book, chapter)
    # The official page is the authority while it can be reached. The carried copy keeps the skill
    # working with no network; it is a personal copy and was found to differ from the official
    # wording in a small share of verses, so a packet records which one it was read from.
    carried = (next((found for alias in book.aliases if (found := gae_chapter(alias, chapter))), None) if edition == GAE
               else cbck_chapter(book.code, chapter))
    bundled = {"units": carried[0], "url": url, "pageSha256": carried[1], "source": "bundled"} if carried else None
    if os.environ.get("BNOC_OFFLINE", "") not in ("", "0"):
        if bundled:
            return bundled
        raise OSError(f"내장 자료에 없고 오프라인 모드입니다. {url}")
    try:
        return fetch_official(edition, book, chapter, url)
    except (OSError, ValueError):
        if bundled:
            return bundled
        raise


def fetch_official(edition, book, chapter, url):
    request = urllib.request.Request(url, headers={"User-Agent": "BNOC Passage Reader"})
    with urllib.request.urlopen(request, timeout=16) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("공식 페이지 크기가 예상 범위를 벗어났습니다.")
    source = raw.decode("utf-8-sig")
    parser = parse_gae if edition == GAE else parse_cbck
    units = parser(source, book, chapter)
    if not units:
        raise ValueError(f"공식 장에서 절을 읽지 못했습니다. {url}")
    return {"units": units, "url": url, "pageSha256": hashlib.sha256(raw).hexdigest(), "source": "official"}


def select_units(units, first, last):
    markers = list(units)
    def index(verse):
        if verse in units:
            return markers.index(verse)
        if verse.isdecimal():
            for i, marker in enumerate(markers):
                if re.fullmatch(r"\d+-\d+", marker):
                    start, end = map(int, marker.split("-"))
                    if start <= int(verse) <= end:
                        return i
        raise ValueError(f"공식 판본에서 해당 절 주소를 찾지 못했습니다. {verse}")
    start = index(first) if first else 0
    stop = index(last) if last else len(markers) - 1
    if start > stop:
        raise ValueError("선택한 판본의 절 순서에서 시작이 끝보다 뒤에 있습니다.")
    return [(marker, units[marker]) for marker in markers[start:stop+1]]


# These are separately confirmed examples. All other comparison addresses are candidates until inspected.
COMPARE_OFFSETS = {
    (GAE, "PSA", 3): (3, 1),
    (CBCK, "PSA", 3): (3, -1),
}
CAREFUL_BOOKS = {"EST", "DAN", "PSA", "JOL", "MAL"}
OMISSION = {"(없음)", "없음", "（없음）"}


def build_passage(reference, edition=None, pasted=None, fetch=fetch_chapter):
    parsed = parse_reference(reference, edition)
    selected = parsed[0][0]
    cache = {}
    def chapter(which, book, number):
        key = (which, book.code, number)
        if key not in cache:
            cache[key] = fetch(which, book, number)
        return cache[key]
    verses = {}
    candidates = {}
    unavailable = []
    for which, address in parsed:
        book = address.book
        for number in range(address.first_chapter, address.last_chapter + 1):
            entry = chapter(which, book, number)
            first = address.first_verse if number == address.first_chapter else None
            last = address.last_verse if number == address.last_chapter else None
            units = select_units(entry["units"], first, last)
            for marker, text in units:
                item = verse_record(which, book, number, marker, text, entry)
                verses[item["id"]] = item
            other = CBCK if which == GAE else GAE
            mapped_chapter, shift = COMPARE_OFFSETS.get((which, book.code, number), (number, 0))
            if book.code in CAREFUL_BOOKS and not shift:
                unavailable.append(f"{book.code}.{number}: 판본별 대응 구절을 직접 확인하세요.")
                continue
            if not (1 <= mapped_chapter <= book.limit(other)):
                continue
            try:
                alternate = chapter(other, book, mapped_chapter)
            except (OSError, ValueError) as error:
                unavailable.append(f"{book.code}.{number}: 대조판 조회 오류 ({type(error).__name__})")
                continue
            for marker, _ in units:
                counterpart = str(int(marker) + shift) if shift and marker.isdecimal() else marker
                if counterpart in alternate["units"] and marker.isdecimal():
                    candidate = verse_record(other, book, mapped_chapter, counterpart, alternate["units"][counterpart], alternate)
                    candidate["compareTo"] = f"{which}:{book.code}.{number}.{marker}"
                    candidate["alignment"] = "mapped" if shift else "candidate"
                    candidates[candidate["compareTo"]] = candidate
    result = {
        "schemaVersion": 1, "reference": reference, "edition": selected, "editionName": EDITIONS[selected],
        "verses": list(verses.values()), "comparison": list(candidates.values()),
        "comparisonNotes": list(dict.fromkeys(unavailable)), "comparisonInput": [],
        "inputDifferences": [], "status": "verified",
    }
    if pasted:
        match_note(result, pasted)
    return result


def verse_record(edition, book, chapter, marker, text, source):
    return {
        "id": f"{edition}:{book.code}.{chapter}.{marker}", "edition": edition,
        "address": f"{book.label(edition)} {chapter}:{marker}", "text": text,
        "status": "omitted" if text.strip() in OMISSION else "combined" if "-" in marker else
        "prologue" if marker.startswith("(") else "text",
        "url": source["url"], "pageSha256": source["pageSha256"], "textSha256": text_sha256(text),
        "source": source.get("source", "official"),
        "chapterLast": max((int(x.split("-")[-1]) for x in source.get("units", {})
                            if x.split("-")[-1].isdecimal()), default=None),
        "chapterSize": len(source.get("units", {})),
    }


CALLOUT = re.compile(r"^>\s*\[![^\]]+\][+-]?\s*(.+?)\s*\(([^()]+)\)\s*(?:·.*)?$")
PLAIN_HEADER = re.compile(r"^\*\*(.+?)\s*\(([^()]+)\)\*\*\s*(?:·.*)?$")
QUOTE_FOOTER = re.compile(r"^>\s*—\s*(.+?)\s*\(([^()]+)\)\s*(?:·.*)?$")
SUP = "⁰¹²³⁴⁵⁶⁷⁸⁹"
MORPH_SUFFIX = re.compile(r"(?<=[\u0370-\u03ff\u1f00-\u1fff·’])(?:[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+|PREP|CONJ|PRT|ADV|INJ|ARAM|HEB)\b")


def read_versedrop(text):
    blocks = []
    pending_quote = []
    active = None
    for line in text.splitlines():
        heading = CALLOUT.match(line) or PLAIN_HEADER.match(line) or QUOTE_FOOTER.match(line)
        if heading:
            content = pending_quote if QUOTE_FOOTER.match(line) else []
            active = {"reference": heading[1], "label": heading[2], "lines": content}
            blocks.append(active)
            pending_quote = []
        elif not line.strip():
            pending_quote, active = [], None
        elif line.startswith(">"):
            body = line[1:].strip()
            if body and not body.startswith("*"):
                (active["lines"] if active else pending_quote).append(body)
        elif active and line.strip() and not line.lstrip().startswith(("*", "#")):
            active["lines"].append(line.strip())
    if not blocks:
        raise ValueError("VerseDrop의 기본 형식 제목과 성경 본문을 함께 넣거나 장절을 직접 입력하세요.")
    for block in blocks:
        body = "\n".join(block.pop("lines"))
        body = re.sub(rf"(^|(?<=\s))[{SUP}]+\s*|(^|(?<=\n))\d+ +", "", body)
        if block["label"].upper() == "SBLGNT":
            body = MORPH_SUFFIX.sub("", body)
        block["text"] = " ".join(body.split())
    return blocks


def match_note(packet, blocks):
    edition_labels = {GAE: {"개역개정", "GAE", "NKRV"}, CBCK: {"CBCK", "가톨릭성경", "한국천주교주교회의성경", "성경"}}
    labels = {name_key(x) for x in edition_labels[packet["edition"]]}
    base = next((x for x in blocks if name_key(x["label"]) in labels), None)
    packet["comparisonInput"] = [x for x in blocks if x is not base]
    if base is None:
        return
    actual = " ".join(x["text"] for x in packet["verses"])
    # Strip only visible verse/address markers from the pasted transcript. Punctuation remains evidence.
    normalized = lambda s: re.sub(r"\s+", "", unicodedata.normalize("NFC", s))
    if normalized(base["text"]) != normalized(actual):
        packet["inputDifferences"].append({"label": base["label"], "pasted": base["text"], "official": actual})
        packet["status"] = "input_mismatch"


def note_edition(blocks):
    gae = next((b for b in blocks if name_key(b["label"]) in {"개역개정", "gae", "nkrv"}), None)
    catholic = next((b for b in blocks if name_key(b["label"]) in {"cbck", "가톨릭성경", "한국천주교주교회의성경", "성경"}), None)
    if gae:
        return gae["reference"], GAE
    if catholic:
        return catholic["reference"], CBCK
    return blocks[0]["reference"], None
