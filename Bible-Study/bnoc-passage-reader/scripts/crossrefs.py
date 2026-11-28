"""List the customary cross references for a passage from the bundled OpenBible.info table.

The table is mostly the public-domain Treasury of Scripture Knowledge, ranked by reader votes.
It answers "which other passages does the church usually read with this one?".
It does not say why: the writer still has to open each passage and name the relation.
"""
from __future__ import annotations

import argparse
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path

from passages import BOOKS, parse_reference

DATA = Path(__file__).resolve().parents[1] / "data" / "cross-references.zip"
SOURCE = {"name": "OpenBible.info Cross References (Treasury of Scripture Knowledge 기반)",
          "license": "CC BY", "url": "https://www.openbible.info/labs/cross-references/"}
OSIS = {
    "GEN": "Gen", "EXO": "Exod", "LEV": "Lev", "NUM": "Num", "DEU": "Deut", "JOS": "Josh", "JDG": "Judg",
    "RUT": "Ruth", "1SA": "1Sam", "2SA": "2Sam", "1KI": "1Kgs", "2KI": "2Kgs", "1CH": "1Chr", "2CH": "2Chr",
    "EZR": "Ezra", "NEH": "Neh", "EST": "Esth", "JOB": "Job", "PSA": "Ps", "PRO": "Prov", "ECC": "Eccl",
    "SNG": "Song", "ISA": "Isa", "JER": "Jer", "LAM": "Lam", "EZK": "Ezek", "DAN": "Dan", "HOS": "Hos",
    "JOL": "Joel", "AMO": "Amos", "OBA": "Obad", "JON": "Jonah", "MIC": "Mic", "NAM": "Nah", "HAB": "Hab",
    "ZEP": "Zeph", "HAG": "Hag", "ZEC": "Zech", "MAL": "Mal", "MAT": "Matt", "MRK": "Mark", "LUK": "Luke",
    "JHN": "John", "ACT": "Acts", "ROM": "Rom", "1CO": "1Cor", "2CO": "2Cor", "GAL": "Gal", "EPH": "Eph",
    "PHP": "Phil", "COL": "Col", "1TH": "1Thess", "2TH": "2Thess", "1TI": "1Tim", "2TI": "2Tim", "TIT": "Titus",
    "PHM": "Phlm", "HEB": "Heb", "JAS": "Jas", "1PE": "1Pet", "2PE": "2Pet", "1JN": "1John", "2JN": "2John",
    "3JN": "3John", "JUD": "Jude", "REV": "Rev",
}
CODE = {value: key for key, value in OSIS.items()}
NEW_TESTAMENT = set(list(OSIS)[39:])


def book_name(code):
    books = BOOKS.values() if isinstance(BOOKS, dict) else BOOKS
    return next(book.aliases[0] for book in books if book.code == code)


def korean(target):
    """Turn 'Exod.16.15-Exod.16.22' into ('EXO', '출애굽기 16:15-22')."""
    first, _, last = target.partition("-")
    book, chapter, verse = first.split(".")
    code = CODE[book]
    label = f"{book_name(code)} {chapter}:{verse}"
    if last:
        _, last_chapter, last_verse = last.split(".")
        label += f"-{last_verse}" if last_chapter == chapter else f"-{last_chapter}:{last_verse}"
    return code, label


def load_table():
    table = defaultdict(list)
    with zipfile.ZipFile(DATA) as archive:
        name = next(item for item in archive.namelist() if item.endswith(".txt"))
        with io.TextIOWrapper(archive.open(name), encoding="utf-8") as rows:
            next(rows)
            for row in rows:
                source, target, votes = row.rstrip("\n").split("\t")[:3]
                table[source].append((target, int(votes)))
    return table


def cross_references(reference, min_votes=2, limit=40):
    addresses = parse_reference(reference)
    table = load_table()
    found = {}
    asked = []
    for _, address in addresses:
        if address.book.code not in OSIS:
            raise ValueError("이 표는 66권만 다룹니다. 제2경전은 교리서 색인이나 전례 독서 짝으로 확인하세요.")
        if address.first_chapter != address.last_chapter:
            raise ValueError("한 장 안의 범위를 주세요. 여러 장이면 장별로 나눠 조회합니다.")
        chapter = address.first_chapter
        for verse in range(int(address.first_verse), int(address.last_verse) + 1):
            key = f"{OSIS[address.book.code]}.{chapter}.{verse}"
            source_label = f"{address.book.aliases[0]} {chapter}:{verse}"
            asked.append(source_label)
            for target, votes in table.get(key, []):
                if votes < min_votes:
                    continue
                code, label = korean(target)
                entry = found.setdefault(target, {"ref": label, "book": code, "votes": 0, "from": []})
                entry["votes"] = max(entry["votes"], votes)
                entry["from"].append(source_label)
    own_new = addresses[0][1].book.code in NEW_TESTAMENT
    ranked = sorted(found.values(), key=lambda entry: -entry["votes"])[:limit]
    for entry in ranked:
        entry["testament"] = "신약" if entry["book"] in NEW_TESTAMENT else "구약"
        entry["crossesTestament"] = (entry["book"] in NEW_TESTAMENT) != own_new
    return {"schemaVersion": 1, "reference": reference, "verses": asked, "source": SOURCE,
            "minVotes": min_votes, "count": len(ranked), "references": ranked,
            "note": "표는 함께 읽는 관행을 알려 줄 뿐입니다. 각 본문을 열어 관계의 종류(같은 사건, 직접 인용, 같은 표현, 같은 주제)를 확인한 뒤에 씁니다."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", help="예: '눅 11:3' 또는 '눅 11:1-4'")
    parser.add_argument("--min-votes", type=int, default=2)
    parser.add_argument("--limit", type=int, default=40)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = json.dumps(cross_references(args.reference, args.min_votes, args.limit), ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
