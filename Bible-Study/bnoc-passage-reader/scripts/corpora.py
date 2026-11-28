"""Pinned Greek and Hebrew/Aramaic sources shared by verses and concordance."""
from __future__ import annotations

import hashlib
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

from bundle import bundled_bytes

GREEK_REV = "aaed91e57c8e4a8dc9a2383e129ca5e75fe6393d"
HEBREW_REV = "6a5db284c715c18b239422e57bb89684e6a19f00"
GREEK_REPO = "https://github.com/morphgnt/sblgnt"
HEBREW_REPO = "https://github.com/openscriptures/morphhb"
GREEK = dict(zip(
    "MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV".split(),
    "Mt Mk Lk Jn Ac Ro 1Co 2Co Ga Eph Php Col 1Th 2Th 1Ti 2Ti Tit Phm Heb Jas 1Pe 2Pe 1Jn 2Jn 3Jn Jud Re".split(),
))
HEBREW = dict(zip(
    "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL".split(),
    "Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal".split(),
))
CORPORA = {
    "morphgnt": {"name": "MorphGNT · SBLGNT 그리스어 신약 27권",
                 "revision": GREEK_REV, "url": f"{GREEK_REPO}/tree/{GREEK_REV}", "codes": GREEK},
    "morphhb": {"name": "Open Scriptures Hebrew Bible · WLC 39권 (히브리어·아람어)",
                "revision": HEBREW_REV, "url": f"{HEBREW_REPO}/tree/{HEBREW_REV}", "codes": HEBREW},
}


def offline():
    """BNOC_OFFLINE=1 forbids every network request: only the texts carried in data/ are read."""
    return os.environ.get("BNOC_OFFLINE", "") not in ("", "0")


def fetch_bytes(url):
    carried = bundled_bytes(url)
    if carried is not None:
        return carried
    if offline():
        raise OSError(f"내장 자료에 없고 오프라인 모드입니다. {url}")
    request = urllib.request.Request(url, headers={"User-Agent": "BNOC Passage Reader/0.2"})
    with urllib.request.urlopen(request, timeout=15) as response:
        data = response.read(4_000_001)
    if not data or len(data) > 4_000_000:
        raise ValueError("원문 자료의 크기를 확인할 수 없습니다.")
    return data


def corpus_location(corpus, code):
    if corpus == "morphgnt":
        ordinal = list(GREEK).index(code) + 1
        relative = f"{60 + ordinal}-{GREEK[code]}-morphgnt.txt"
        raw_url = f"https://raw.githubusercontent.com/morphgnt/sblgnt/{GREEK_REV}/{relative}"
        link = f"{GREEK_REPO}/blob/{GREEK_REV}/{relative}"
    else:
        relative = f"wlc/{HEBREW[code]}.xml"
        raw_url = f"https://raw.githubusercontent.com/openscriptures/morphhb/{HEBREW_REV}/{relative}"
        link = f"{HEBREW_REPO}/blob/{HEBREW_REV}/{relative}"
    return relative, raw_url, link


def greek_rows(raw, code):
    ordinal = list(GREEK).index(code) + 1
    for line in raw.decode("utf-8-sig").splitlines():
        fields = line.split()
        if len(fields) != 7 or not re.fullmatch(r"[0-9]{6}", fields[0]) or int(fields[0][:2]) != ordinal:
            raise ValueError(f"SBLGNT의 절과 단어를 확인할 수 없습니다. {code}")
        yield int(fields[0][2:4]), str(int(fields[0][4:6])), fields[3], (fields[-1],), "grc"


def hebrew_verses(raw, code):
    osis_book = HEBREW[code]
    root = ET.fromstring(raw)
    for verse in root.findall(".//{*}verse"):
        native = verse.attrib.get("osisID", "")
        location = re.fullmatch(rf"{re.escape(osis_book)}\.(\d+)\.(\d+)", native)
        if location is None:
            raise ValueError(f"WLC의 절을 확인할 수 없습니다. {native}")
        chapter, number = location.groups()
        chapter, number_int = int(chapter), int(number)
        aramaic = (code == "DAN" and (2, 4) < (chapter, number_int) < (8, 1)
                   or code == "EZR" and (4, 8) <= (chapter, number_int) <= (6, 18)
                   or code == "EZR" and chapter == 7 and 12 <= number_int <= 26
                   or code == "JER" and (chapter, number_int) == (10, 11))
        # Direct words are the written text. Reading variants live inside note elements.
        written = []
        words = []
        for element in verse:
            tag = element.tag.rsplit("}", 1)[-1]
            if tag == "w":
                lang = "arc" if element.attrib.get("morph", "").startswith("A") or aramaic else "he"
                lemmas = tuple(piece.replace(" ", "") for piece in element.attrib.get("lemma", "").split("/") if piece.strip())
                word = "".join(element.itertext()).replace("/", "")
                words.append((word, lemmas, lang))
                written.append(("" if not written or written[-1].endswith("־") else " ") + word)
            elif tag == "seg" and written and element.attrib.get("type") in {"x-maqqef", "x-sof-pasuq", "x-paseq"}:
                written[-1] += element.text or ""
        refs = [match.groups() for note in verse.findall("{*}note")
                if (match := re.fullmatch(rf"KJV:{re.escape(osis_book)}\.(\d+)\.(\d+)", note.text or ""))]
        yield chapter, number, "".join(written), words, refs


def hebrew_rows(raw, code):
    for chapter, number, _, words, _ in hebrew_verses(raw, code):
        for word, lemmas, lang in words:
            yield chapter, number, word, lemmas, lang


def load_book(corpus, code, fetch=fetch_bytes):
    relative, url, link = corpus_location(corpus, code)
    raw = fetch(url)
    parser = greek_rows if corpus == "morphgnt" else hebrew_rows
    rows = list(parser(raw, code))
    if not rows:
        raise ValueError(f"빈 원문 자료입니다. {code}")
    return relative, link, hashlib.sha256(raw).hexdigest(), rows
