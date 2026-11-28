"""Count the normalized lemma or lexical tag in a pinned corpus."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import unicodedata
from pathlib import Path

from corpora import CORPORA, load_book


def normalize(lemma, corpus="morphgnt"):
    value = unicodedata.normalize("NFC", lemma.strip()).casefold()
    if corpus == "morphhb":
        value = re.sub(r"^h(?=\d)", "", value)  # accept the common "H7458" spelling of a Strong-style number
        value = re.sub(r"(?<=\d) (?=[a-z]$)", "", value)
    if not value or any(ch.isspace() for ch in value):
        raise ValueError("Supply one exact lemma or OSHB lexical tag.")
    if corpus == "morphhb" and not re.fullmatch(r"[1-9][0-9]{0,3}[a-z]?", value):
        raise ValueError("Supply the numeric OSHB lexical tag including its letter suffix, if any.")
    return value


def lemma_usage(lemma, corpus="morphgnt", read_book=load_book):
    token = normalize(lemma, corpus)
    info = CORPORA[corpus]

    def scan(code):
        name, _, checksum, rows = read_book(corpus, code)
        hits = [f"{code}.{chapter}.{verse}" for chapter, verse, _, tags, _ in rows
                if any(unicodedata.normalize("NFC", tag).casefold() == token for tag in tags)]
        return {"file": name, "sha256": checksum, "hits": hits}

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        books = list(pool.map(scan, info["codes"]))
    hits = [hit for book in books for hit in book["hits"]]
    matches = list(dict.fromkeys(hits))
    return {"schemaVersion": 2, "corpusId": corpus, "lemma": lemma.strip(),
            "corpus": info["name"], "revision": info["revision"], "url": info["url"],
            "tokens": len(hits), "verseCount": len(matches), "matches": matches, "books": books}


def phrase_usage(lemmas, corpus="morphgnt", read_book=load_book):
    """Count places where the given lemmas stand next to each other, in order, inside one verse.

    A phrase such as κατά + ἡμέρα ("날마다") can be a writer's habit even when each word is common.
    """
    wanted = [normalize(lemma, corpus) for lemma in lemmas]
    if len(wanted) < 2:
        raise ValueError("구 검색에는 기본형을 두 개 이상 순서대로 주세요.")
    info = CORPORA[corpus]

    def scan(code):
        name, _, checksum, rows = read_book(corpus, code)
        hits = []
        for start in range(len(rows) - len(wanted) + 1):
            window = rows[start:start + len(wanted)]
            same_verse = len({(row[0], row[1]) for row in window}) == 1
            if same_verse and all(any(unicodedata.normalize("NFC", tag).casefold() == token for tag in row[3])
                                  for row, token in zip(window, wanted)):
                hits.append({"verse": f"{code}.{window[0][0]}.{window[0][1]}", "text": " ".join(row[2] for row in window)})
        return {"file": name, "sha256": checksum, "hits": hits}

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        books = list(pool.map(scan, info["codes"]))
    hits = [hit for book in books for hit in book["hits"]]
    by_book = {book["file"]: len(book["hits"]) for book in books if book["hits"]}
    return {"schemaVersion": 2, "corpusId": corpus, "phrase": [lemma.strip() for lemma in lemmas],
            "corpus": info["name"], "revision": info["revision"], "url": info["url"],
            "tokens": len(hits), "verseCount": len({hit["verse"] for hit in hits}),
            "matches": hits, "byBook": by_book}


def verse_words(reference, corpus="morphgnt", read_book=load_book):
    """List each word of one verse with its lemma or lexical number, so a number never has to be guessed.

    The reference uses the corpus's own numbering (WLC for Hebrew), which can differ from the Korean and
    English numbering by a verse or more: check the words against passage.json before using a number.
    """
    match = re.fullmatch(r"([1-3]?[A-Za-z]{2,3})\.(\d+)\.(\d+)", reference.strip())
    code = match.group(1).upper() if match else ""
    if not match or code not in CORPORA[corpus]["codes"]:
        raise ValueError("절은 LUK.11.3이나 EXO.8.22처럼 책 약어.장.절로 주세요. 책 약어는 이 자료의 것입니다.")
    name, _, checksum, rows = read_book(corpus, code)
    words = [{"text": text, "lemmas": list(tags)} for chapter, verse, text, tags, _ in rows
             if (int(chapter), str(verse)) == (int(match.group(2)), match.group(3))]
    return {"schemaVersion": 2, "corpusId": corpus, "verse": f"{code}.{match.group(2)}.{match.group(3)}",
            "corpus": CORPORA[corpus]["name"], "file": name, "sha256": checksum, "words": words}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lemma", nargs="*", help="기본형 하나, 또는 --phrase와 함께 순서대로 여러 개")
    parser.add_argument("--verse", help="이 절의 낱말과 기본형(히브리어는 어휘 번호)을 나열한다. 예: --verse EXO.8.22 --corpus morphhb")
    parser.add_argument("--phrase", action="store_true", help="여러 기본형이 한 절 안에서 연달아 나오는 자리를 센다")
    parser.add_argument("--corpus", choices=CORPORA, default="morphgnt")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.verse:
        result = verse_words(args.verse, args.corpus)
    elif args.phrase:
        result = phrase_usage(args.lemma, args.corpus)
    else:
        if len(args.lemma) != 1:
            parser.error("기본형 하나를 주거나 --phrase를 쓰세요.")
        result = lemma_usage(args.lemma[0], args.corpus)
    report = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
