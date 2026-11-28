"""Bible texts carried inside the skill, so a passage can be read with no network.

`data/` may hold:
  bibles/GAE.json   개역개정, keyed "창1:1" (the VerseDrop custom-translation format)
  bibles/KJV.json   {"GEN": {"1": {"1": "In the beginning ..."}}}
  bibles/CBCK.json  한국천주교주교회의 『성경』 73권, the same shape as KJV.json with the publisher's verse markers
  morphgnt.zip      the 27 MorphGNT SBLGNT files at the pinned revision
  morphhb.zip       the 39 OSHB WLC files at the pinned revision

Every reader asks here first and falls back to the official site when a file is missing.
`python scripts/bundle.py status` lists what is present; `python scripts/bundle.py build` fetches the
open texts again and, with `--gae PATH`, copies a 개역개정 JSON you are licensed to use.
`python scripts/bundle.py cbck PATH` turns a folder or zip of chapter Markdown files
(구약/1_오경/1_창세/chap1.md, one verse per line) into bibles/CBCK.json.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
BIBLES = DATA / "bibles"
KJV_SOURCE = "https://ebible.org/Scriptures/eng-kjv_vpl.zip"
RAW = re.compile(r"https://raw\.githubusercontent\.com/(morphgnt/sblgnt|openscriptures/morphhb)/[0-9a-f]{40}/(.+)")
ARCHIVES = {"morphgnt/sblgnt": "morphgnt.zip", "openscriptures/morphhb": "morphhb.zip"}
# The verse-per-line file names eleven books differently from the codes used everywhere else here.
VPL_CODES = {"SOL": "SNG", "EZE": "EZK", "JOE": "JOL", "NAH": "NAM", "MAR": "MRK", "JOH": "JHN",
             "PHI": "PHP", "JAM": "JAS", "1JO": "1JN", "2JO": "2JN", "3JO": "3JN"}


@functools.lru_cache(maxsize=None)
def _json(name):
    path = BIBLES / name
    if not path.exists():
        return None, None
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8-sig")), hashlib.sha256(raw).hexdigest()


@functools.lru_cache(maxsize=None)
def _archive(name):
    path = DATA / name
    return zipfile.ZipFile(path) if path.exists() else None


def gae_chapter(abbreviation, chapter):
    """Verses of one 개역개정 chapter as {marker: text}, with the file checksum; None when not bundled."""
    table, checksum = _json("GAE.json")
    if table is None:
        return None
    prefix = f"{abbreviation}{chapter}:"
    units = {key[len(prefix):]: text.strip() for key, text in table.items() if key.startswith(prefix) and text and text.strip()}
    units = dict(sorted(units.items(), key=lambda item: int(re.match(r"\d+", item[0]).group())))
    return (units, checksum) if units else None


def cbck_chapter(book, chapter):
    """Units of one chapter of the Catholic 『성경』 as {marker: text}, with the file checksum; None when not bundled."""
    table, checksum = _json("CBCK.json")
    if table is None:
        return None
    units = table.get(book, {}).get(str(chapter))
    return (dict(units), checksum) if units else None


CBCK_FOLDERS = {
    "창세": "GEN", "탈출": "EXO", "레위": "LEV", "민수": "NUM", "신명": "DEU", "여호": "JOS", "판관": "JDG", "룻": "RUT",
    "1사무": "1SA", "2사무": "2SA", "1열왕": "1KI", "2열왕": "2KI", "1역대": "1CH", "2역대": "2CH", "에즈": "EZR", "느헤": "NEH",
    "토빗": "TOB", "유딧": "JDT", "에스": "EST", "1마카": "1MA", "2마카": "2MA", "욥": "JOB", "시편": "PSA", "잠언": "PRO",
    "코헬": "ECC", "아가": "SNG", "지혜": "WIS", "집회": "SIR", "이사": "ISA", "예레": "JER", "애가": "LAM", "바룩": "BAR",
    "에제": "EZK", "다니": "DAN", "호세": "HOS", "요엘": "JOL", "아모": "AMO", "오바": "OBA", "요나": "JON", "미카": "MIC",
    "나훔": "NAM", "하바": "HAB", "스바": "ZEP", "하까": "HAG", "즈카": "ZEC", "말라": "MAL", "마태": "MAT", "마르": "MRK",
    "루카": "LUK", "요한": "JHN", "사도": "ACT", "로마": "ROM", "1코린": "1CO", "2코린": "2CO", "갈라": "GAL", "에페": "EPH",
    "필리": "PHP", "콜로": "COL", "1테살": "1TH", "2테살": "2TH", "1티모": "1TI", "2티모": "2TI", "티토": "TIT", "필레": "PHM",
    "히브": "HEB", "야고": "JAS", "1베드": "1PE", "2베드": "2PE", "1요한": "1JN", "2요한": "2JN", "3요한": "3JN", "유다": "JUD",
    "묵시": "REV",
}
CBCK_PATH = re.compile(r"(?:^|/)(?:구약|신약)/[^/]+/\d+_([^/]+)/chap(\d+)\.md$")


def cbck_units(text):
    """One chapter file: `12 본문` per line, headings start with #. Returns {marker: text} in printed order."""
    units = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        marker, _, body = line.partition(" ")
        body = " ".join(body.split())
        marker = marker.rsplit(",", 1)[-1]                      # "5,1(1)" carries the chapter again
        joined = re.fullmatch(r"\((\d+)\)(\d+)", marker)        # "(44)45": verse 44 is not printed, 45 follows
        if joined:
            marker = joined[2]
        half = re.match(r"([ㄱ-ㅎ]) (.+)", body)                # "24 ㄱ …": half verses printed out of order
        if marker.isdecimal() and half:
            marker, body = marker + half[1], half[2]
        if not re.fullmatch(r"\d+[ㄱ-ㅎ]?|\d+-\d+|\d+\(\d+\)|\(\d+\)", marker) or not body:
            continue                                            # an unnumbered foreword line
        units[marker] = (units[marker] + " " + body) if marker in units else body
    return units


def build_cbck(source):
    path = Path(source)
    files = {}
    if path.is_dir():
        for item in path.rglob("chap*.md"):
            files[item.as_posix()] = item.read_bytes()
    else:
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.endswith(".md"):
                    files[name] = archive.read(name)
    table, digest = {}, hashlib.sha256()
    for name in sorted(files):
        match = CBCK_PATH.search(name)
        if not match or "/example/" in name or match[1] not in CBCK_FOLDERS:
            continue
        units = cbck_units(files[name].decode("utf-8-sig"))
        if units:
            table.setdefault(CBCK_FOLDERS[match[1]], {})[match[2]] = units
            digest.update(files[name])
    if len(table) != 73:
        raise ValueError(f"73권이 아니라 {len(table)}권을 읽었습니다. 폴더 이름을 확인하십시오.")
    table = {code: dict(sorted(chapters.items(), key=lambda item: int(item[0]))) for code, chapters in table.items()}
    BIBLES.mkdir(parents=True, exist_ok=True)
    (BIBLES / "CBCK.json").write_text(json.dumps(table, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    notes = BIBLES / "SOURCES.json"
    record = json.loads(notes.read_text(encoding="utf-8")) if notes.exists() else {}
    record["bibles/CBCK.json"] = {
        "from": "사용자가 받아 둔 장별 Markdown (github.com/kenshin579/app-korean-catholic-bible, 주교회의 사이트를 긁어 만든 것)",
        "sourceSha256": digest.hexdigest(), "chapters": sum(len(chapters) for chapters in table.values()),
        "verses": sum(len(units) for chapters in table.values() for units in chapters.values()),
        "license": "성경 © 한국천주교주교회의. 개인이 가진 사본이며 다시 배포하지 않는다. 공식 원문보다 오래된 판이라 띄어쓰기가 다른 절이 있다."}
    notes.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _json.cache_clear()
    return status()


def kjv_chapter(book, chapter):
    table, checksum = _json("KJV.json")
    if table is None:
        return None
    verses = table.get(book, {}).get(str(chapter))
    return (verses, checksum) if verses else None


def bundled_bytes(url):
    """The pinned MorphGNT or OSHB file behind a raw GitHub URL, when the archive is carried."""
    match = RAW.fullmatch(url)
    archive = _archive(ARCHIVES[match.group(1)]) if match else None
    if archive is None:
        return None
    try:
        return archive.read(match.group(2))
    except KeyError:
        return None


def status():
    report = {}
    for name in ("GAE.json", "CBCK.json", "KJV.json"):
        table, checksum = _json(name)
        report[f"bibles/{name}"] = None if table is None else {"sha256": checksum, "entries": len(table)}
    for name in ARCHIVES.values():
        archive = _archive(name)
        report[name] = None if archive is None else {"files": len(archive.namelist())}
    notes = BIBLES / "SOURCES.json"
    report["sources"] = json.loads(notes.read_text(encoding="utf-8")) if notes.exists() else None
    return report


def _get(url, limit=40_000_000):
    request = urllib.request.Request(url, headers={"User-Agent": "BNOC Passage Reader"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError(f"받은 자료의 크기를 확인할 수 없습니다. {url}")
    return data


def build(gae=None):
    from corpora import GREEK, HEBREW, corpus_location  # local import: corpora asks this module for bytes

    BIBLES.mkdir(parents=True, exist_ok=True)
    sources = {}
    for corpus, codes, name in (("morphgnt", GREEK, "morphgnt.zip"), ("morphhb", HEBREW, "morphhb.zip")):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for code in codes:
                relative, url, link = corpus_location(corpus, code)
                archive.writestr(relative, _get(url))
        (DATA / name).write_bytes(buffer.getvalue())
        sources[name] = {"from": link.rsplit("/blob/", 1)[0], "revision": link.split("/blob/")[1].split("/")[0],
                         "license": "CC BY-SA 3.0 (MorphGNT), SBLGNT CC BY 4.0" if corpus == "morphgnt" else "CC BY 4.0 (OSHB), WLC public domain"}
    raw = _get(KJV_SOURCE)
    table = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        member = next(name for name in archive.namelist() if name.endswith("_vpl.txt"))
        for line in archive.read(member).decode("utf-8-sig").splitlines():
            match = re.match(r"([1-3A-Z]{3}) (\d+):(\d+) (.+)", line)
            if match:
                # The verse-per-line file marks paragraphs with a pilcrow and supplied words with brackets.
                # The chapter pages print neither, and the readers quote the plain wording.
                table.setdefault(VPL_CODES.get(match[1], match[1]), {}).setdefault(match[2], {})[match[3]] = " ".join(re.sub(r"[¶\[\]]", "", match[4]).split())
    (BIBLES / "KJV.json").write_text(json.dumps(table, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    sources["bibles/KJV.json"] = {"from": KJV_SOURCE, "sha256": hashlib.sha256(raw).hexdigest(), "license": "public domain (eBible.org)"}
    if gae:
        text = Path(gae).read_bytes()
        json.loads(text.decode("utf-8-sig"))
        (BIBLES / "GAE.json").write_bytes(text)
        sources["bibles/GAE.json"] = {"from": "사용자가 가진 VerseDrop 사용자 번역 파일", "sha256": hashlib.sha256(text).hexdigest(),
                                      "license": "성경전서 개역개정판 © 대한성서공회. 개인이 가진 사본이며 다시 배포하지 않는다."}
    previous = json.loads((BIBLES / "SOURCES.json").read_text(encoding="utf-8")) if (BIBLES / "SOURCES.json").exists() else {}
    previous.update(sources)
    (BIBLES / "SOURCES.json").write_text(json.dumps(previous, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _json.cache_clear()
    _archive.cache_clear()
    return status()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["status", "build", "cbck"])
    parser.add_argument("source", nargs="?", help="cbck: 장별 Markdown이 든 폴더나 zip")
    parser.add_argument("--gae", help="개역개정 JSON(키가 '창1:1' 꼴)의 경로. 가진 사본이 있을 때만 준다.")
    args = parser.parse_args()
    if args.command == "cbck" and not args.source:
        parser.error("cbck에는 폴더나 zip의 경로가 필요합니다.")
    report = build(args.gae) if args.command == "build" else build_cbck(args.source) if args.command == "cbck" else status()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
