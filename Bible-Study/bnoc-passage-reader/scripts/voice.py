"""The sermons this skill learned its voice from, carried inside the skill.

  python scripts/voice.py status
  python scripts/voice.py find --book 눅                     설교 목록에서 찾기
  python scripts/voice.py hear --part intro --avoid "눅 11:1-4"   실제 설교의 그 대목을 원문 그대로 듣기
  python scripts/voice.py read 2024-08-18 --from 05:00 --to 09:00
  python scripts/voice.py measure                            설교체 기준의 실측값을 원문에서 다시 재기
  python scripts/voice.py overlap --message message.json     원고가 설교 원문의 문장을 가져왔는지 보기
  python scripts/voice.py build --sermons DIR --analysis DIR 원문과 분석 자료를 data/voice에 담기

`hear` is for the ear: how an opening starts, how a story returns to the text, how a point is driven home.
The sentences stay where they are. `overlap` (and `message.py check`) blocks a manuscript that carries one over.
Sermons on the chapter being written are withheld by `--avoid`, so a new sermon is never a retelling of his.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import json
import random
import re
import shutil
import sys
import zipfile
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOICE = ROOT / "data" / "voice"
DOCS = ROOT / "references" / "voice"
WINDOW, STRIDE = 12, 5          # any shared run of WINDOW + STRIDE - 1 = 16 letters is certain to be seen
BLOCK, WARN = 20, 16            # letters (spaces and punctuation dropped) that count as a carried-over sentence
STAMP = re.compile(r"\*\*\[(\d+):(\d{2})(?::(\d{2}))?\]\([^)]*\)\*\*\s*")
PARTS = {"intro": "들어가는 이야기와 본문으로 넘어오는 말", "story": "이야기를 꺼내고 본문으로 돌아오는 대목", "declare": "포인트를 선언하는 대목",
         "mirror": "듣는 사람에게 묻는 대목", "exhort": "권하는 대목", "guard": "오해를 막는 대목", "widen": "뜻을 삶으로 넓히는 대목",
         "transition": "다음 포인트로 넘어가는 대목", "close": "맺음"}


def letters(text):
    return re.sub(r"[^가-힣0-9]", "", text)


def digest(text):
    return int.from_bytes(hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest(), "big")


def seconds(stamp):
    parts = [int(part) for part in stamp.split(":")] if stamp else [0]
    return sum(value * 60 ** power for power, value in enumerate(reversed(parts)))


def available():
    return (VOICE / "sermons.zip").exists() and (VOICE / "index.json").exists()


@functools.lru_cache(maxsize=None)
def index():
    return json.loads((VOICE / "index.json").read_text(encoding="utf-8")) if available() else []


@functools.lru_cache(maxsize=None)
def archive(name):
    path = VOICE / name
    return zipfile.ZipFile(path) if path.exists() else None


def front_matter(text):
    match = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    fields = {}
    for line in (match[1].splitlines() if match else []):
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip().strip('"')
    return fields


def script(text):
    """The transcript as [(seconds, words)], one entry per minute as the note stores it."""
    start = text.find("## 설교 스크립트")
    if start < 0:
        return []
    body = text[start:]
    marks = list(STAMP.finditer(body))
    chunks = []
    for n, mark in enumerate(marks):
        end = marks[n + 1].start() if n + 1 < len(marks) else len(body)
        hours = int(mark[1]) * 60 + int(mark[2]) if mark[3] is None else int(mark[1]) * 3600 + int(mark[2]) * 60 + int(mark[3])
        words = " ".join(body[mark.end():end].split())
        if words:
            chunks.append((hours, words))
    return chunks


def sermon(entry):
    text = archive("sermons.zip").read(entry["file"]).decode("utf-8-sig")
    return script(text)


def annotation(entry):
    notes = archive("annotations.zip")
    try:
        return json.loads(notes.read(f"deep/{entry['id']}.json").decode("utf-8-sig")) if notes else None
    except KeyError:
        return None


def chapter_of(reference):
    """(book code, chapter) of a reference written any of the ways the notes write it; None when it cannot be read."""
    from passages import parse_reference
    cleaned = re.sub(r"(\d+)\s*장\s*", r"\1:", reference or "").replace("절", "").replace("~", "-").replace("–", "-")
    try:
        _, address = parse_reference(cleaned)[0]
        return address.book.code, address.first_chapter
    except (ValueError, KeyError, IndexError):
        match = re.match(r"\s*(\D+?)\s*(\d+)", reference or "")
        if not match:
            return None
        try:
            _, address = parse_reference(f"{match[1].strip()} {match[2]}:1")[0]
            return address.book.code, address.first_chapter
        except (ValueError, KeyError, IndexError):
            return None


def excerpt(chunks, start, minutes=1):
    """The minute that holds `start` and the minutes after it."""
    at = max((n for n, (time, _) in enumerate(chunks) if time <= start), default=0)
    return chunks[at:at + minutes]


def clock(time):
    return f"{time // 60:02d}:{time % 60:02d}"


def cuts(entry, part):
    """Where a part sits in one sermon, from its annotation: [(start seconds, minutes, label)]."""
    note = annotation(entry)
    if not note:
        return []
    found = []
    arrangement = note.get("C_arrangement") or {}
    if part == "intro":
        end = seconds((arrangement.get("intro") or {}).get("hook_end_ts"))
        found.append((0, max(2, min(6, end // 60 + 2)), (arrangement.get("intro") or {}).get("hook_type", "")))
    elif part == "close":
        start = seconds((arrangement.get("closing") or {}).get("ts"))
        if start:
            found.append((start, 3, ""))
    elif part == "story":
        for item in note.get("D_materials") or []:
            if item.get("ts"):
                found.append((seconds(item["ts"]), max(1, min(4, int(item.get("length_paras") or 1) + 1)), f"{item.get('kind', '')} · {item.get('where', '')}"))
    elif part == "transition":
        for item in arrangement.get("transitions") or []:
            if item.get("ts"):
                found.append((seconds(item["ts"]), 1, item.get("from_to", "")))
    else:
        for point in note.get("points") or []:
            for move in point.get("moves") or []:
                if move.get("type") == part and move.get("ts"):
                    found.append((seconds(move["ts"]), 1, f"p{point.get('n', '')}"))
    return found


def hear(part, count=3, avoid=None, seed=None, book=None):
    blocked = chapter_of(avoid) if avoid else None
    pool = []
    for entry in index():
        where = tuple(entry.get("chapter") or ()) or None
        if not entry.get("deep") or (blocked and where == blocked) or (book and (not where or where[0] != book)):
            continue
        pool.append(entry)
    random.Random(seed).shuffle(pool)
    out = []
    for entry in pool:
        places = cuts(entry, part)
        if not places:
            continue
        start, minutes, label = random.Random(f"{seed}{entry['id']}").choice(places)
        chunks = excerpt(sermon(entry), start, minutes)
        if chunks:
            out.append({"date": entry["date"], "title": entry["title"], "passage": entry["passage"], "part": part, "label": label,
                        "from": clock(chunks[0][0]), "text": [words for _, words in chunks]})
        if len(out) >= count:
            break
    return out


def measure():
    from message import HEDGE, NEGATION
    total = negations = hedges = address = sermons = 0
    for entry in index():
        words = " ".join(text for _, text in sermon(entry))
        if not words:
            continue
        sermons += 1
        size = len(re.sub(r"\s", "", words))
        total += size
        negations += len(NEGATION.findall(words)) + len(re.findall(r"아니에요|아니예요|아니죠|않아요|않죠|없어요|없죠|못해요", words))
        hedges += len(HEDGE.findall(words))
        address += words.count("여러분")
    return {"sermons": sermons, "letters": total, "lettersPerSermon": round(total / max(1, sermons)),
            "negationsPer1k": round(negations / max(1, total) * 1000, 1), "hedgesPer10k": round(hedges / max(1, total) * 10000, 1),
            "addressPer1k": round(address / max(1, total) * 1000, 1), "addressPerSermon": round(address / max(1, sermons), 1)}


@functools.lru_cache(maxsize=None)
def fingerprints():
    path = VOICE / "runs.bin"
    if not path.exists():
        return frozenset()
    values = array("Q")
    values.frombytes(path.read_bytes())
    return frozenset(values)


@functools.lru_cache(maxsize=None)
def scripture():
    """Every verse of the carried 개역개정 as one run of letters: a sermon and a manuscript both quote it."""
    try:
        from bundle import _json
        table, _ = _json("GAE.json")
        return "|".join(letters(text) for text in (table or {}).values())
    except Exception:
        return ""


def trace(run):
    """Which sermon a carried-over run came from. Slow, so it is called only when a run was found."""
    for entry in index():
        if run in letters(" ".join(text for _, text in sermon(entry))):
            return f"{entry['date']} {entry['title']}"
    return ""


def borrowed(prose, quoted=()):
    """Runs of the manuscript that also stand in a sermon: [{letters, text, sermon}], scripture left out."""
    marks = fingerprints()
    if not marks:
        return []
    plain = letters(prose)
    own = "|".join(letters(text) for text in quoted)
    hits = [n for n in range(len(plain) - WINDOW + 1) if digest(plain[n:n + WINDOW]) in marks]
    runs, start, last = [], None, None
    for n in hits + [None]:
        if start is not None and (n is None or n > last + STRIDE):
            runs.append((start, last + WINDOW))
            start = None
        if n is not None:
            start = n if start is None else start
            last = n
    out = []
    for begin, end in runs:
        run = plain[begin:end]
        if len(run) < WARN or run in own or run in scripture():
            continue
        # A run can straddle a quoted verse; what counts is the longest stretch that is not scripture.
        longest = max((piece for piece in split_scripture(run, own)), key=len, default="")
        if len(longest) < WARN:
            continue
        source = trace(longest)
        if source:
            out.append({"letters": len(longest), "text": longest, "sermon": source})
    return out


def split_scripture(run, own):
    """Pieces of a run left after cutting out every stretch of WINDOW letters that is scripture."""
    keep = [True] * len(run)
    for n in range(len(run) - WINDOW + 1):
        piece = run[n:n + WINDOW]
        if piece in own or piece in scripture():
            for k in range(n, n + WINDOW):
                keep[k] = False
    return [piece for piece in re.split(r"\x00+", "".join(char if ok else "\x00" for char, ok in zip(run, keep))) if piece]


def build(sermons, analysis):
    sermons, analysis = Path(sermons), Path(analysis)
    VOICE.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    deep = {path.stem for path in (analysis / "주석 데이터" / "deep").glob("*.json")}
    entries, marks = [], set()
    with zipfile.ZipFile(VOICE / "sermons.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as out:
        for path in sorted(sermons.rglob("*.md")):
            relative = path.relative_to(sermons).as_posix()
            if not re.match(r"\d{4}/", relative):
                continue                                   # the list page and other preachers stay outside
            text = path.read_text(encoding="utf-8-sig")
            fields = front_matter(text)
            wanted = __import__("os").environ.get("BNOC_VOICE_PREACHER", "")      # 묶을 설교자의 이름. 비우면 가리지 않는다
            if wanted and wanted not in fields.get("preacher", ""):
                continue
            chunks = script(text)
            out.writestr(relative, text)
            plain = letters(" ".join(words for _, words in chunks))
            for n in range(0, max(0, len(plain) - WINDOW + 1), STRIDE):
                marks.add(digest(plain[n:n + WINDOW]))
            where = chapter_of(fields.get("passage", ""))
            entries.append({"id": fields.get("video_id", ""), "date": fields.get("date", ""), "title": fields.get("title", ""),
                            "passage": fields.get("passage", ""), "chapter": list(where) if where else None, "file": relative,
                            "minutes": len(chunks), "letters": len(plain), "deep": fields.get("video_id", "") in deep})
    with zipfile.ZipFile(VOICE / "annotations.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as out:
        for path in sorted((analysis / "주석 데이터").rglob("*")):
            if path.is_file():
                out.write(path, path.relative_to(analysis / "주석 데이터").as_posix())
        for path in sorted(analysis.glob("0[34]*.md")):
            out.write(path, path.name)
    for path in sorted(analysis.glob("0[12]*.md")):
        shutil.copyfile(path, DOCS / path.name)
    (VOICE / "runs.bin").write_bytes(array("Q", sorted(marks)).tobytes())
    (VOICE / "index.json").write_text(json.dumps(entries, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (VOICE / "SOURCES.json").write_text(json.dumps({
        "sermons.zip": {"what": "한 교회 주일 설교 재생목록의 설교 노트. 유튜브 자동 자막 원문이 '설교 스크립트'에 있다.",
                        "count": len(entries), "withScript": sum(1 for entry in entries if entry["minutes"]),
                        "license": "설교는 설교자의 저작물이다. 이 묶음은 쓰는 사람이 혼자 참고하려고 가진 것이며 다시 배포하지 않는다. 문장을 가져다 쓰지 않는다."},
        "annotations.zip": {"what": "설교 390편의 깊은 주석(deep), 집계, 본문 정렬, 사례집(03), 예화·책 색인(04)",
                            "note": "자동 자막에서 만든 것이라 오인식이 있다. 인용은 확인한 사실이 아니다."},
        "runs.bin": {"what": f"설교 원문의 {WINDOW}글자 조각 지문. 원고가 {WARN}글자 넘게 같은 대목을 가졌는지 본다.", "count": len(marks)},
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    index.cache_clear()
    archive.cache_clear()
    fingerprints.cache_clear()
    return status()


def status():
    if not available():
        return {"available": False, "note": "data/voice가 없습니다. 설교체 기준(references/message.md)만으로 씁니다."}
    entries = index()
    return {"available": True, "sermons": len(entries), "withScript": sum(1 for entry in entries if entry["minutes"]),
            "annotated": sum(1 for entry in entries if entry["deep"]), "letters": sum(entry["letters"] for entry in entries),
            "fingerprints": len(fingerprints()), "documents": sorted(path.name for path in DOCS.glob("*.md")) if DOCS.exists() else []}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["status", "find", "hear", "read", "measure", "overlap", "build"])
    parser.add_argument("target", nargs="?", help="read: 날짜(2024-08-18)나 영상 ID")
    parser.add_argument("--part", choices=sorted(PARTS), default="intro")
    parser.add_argument("--count", type=int, default=3)
    parser.add_argument("--avoid", help="지금 쓰는 본문. 같은 장의 설교는 들려주지 않는다.")
    parser.add_argument("--book", help="책 이름 (눅, 창세기 …)")
    parser.add_argument("--text", help="find: 제목이나 본문에 든 말")
    parser.add_argument("--seed")
    parser.add_argument("--from", dest="start", default="00:00")
    parser.add_argument("--to", dest="end")
    parser.add_argument("--message", type=Path)
    parser.add_argument("--sermons")
    parser.add_argument("--analysis")
    args = parser.parse_args()
    if args.command == "build":
        if not (args.sermons and args.analysis):
            parser.error("build에는 --sermons와 --analysis가 필요합니다.")
        print(json.dumps(build(args.sermons, args.analysis), ensure_ascii=False, indent=2))
        return 0
    if args.command == "status":
        print(json.dumps(status(), ensure_ascii=False, indent=2))
        return 0
    if not available():
        print("설교 원문이 스킬에 담겨 있지 않습니다. python scripts/voice.py build --sermons … --analysis …", file=sys.stderr)
        return 2
    book = (chapter_of(f"{args.book} 1:1") or (None,))[0] if args.book else None
    if args.command == "find":
        for entry in index():
            where = entry.get("chapter") or [None]
            if (book and where[0] != book) or (args.text and args.text not in entry["title"] + entry["passage"]):
                continue
            print(f"{entry['date']}  {entry['passage']:<22} {entry['title']}  ({entry['minutes']}분{'' if entry['deep'] else ', 주석 없음'})")
        return 0
    if args.command == "hear":
        if not args.avoid:
            print("참고: --avoid에 지금 쓰는 본문을 주면 같은 장의 설교를 빼고 들려줍니다.", file=sys.stderr)
        for item in hear(args.part, args.count, args.avoid, args.seed, book):
            print(f"\n## {item['date']} {item['title']} ({item['passage']}) · {PARTS[item['part']]} · {item['from']}부터" + (f" · {item['label']}" if item["label"] else ""))
            print("\n\n".join(item["text"]))
        print("\n(자동 자막 원문입니다. 말의 흐름과 숨을 듣고, 문장은 가져오지 않습니다. 가져오면 검사기가 막습니다.)")
        return 0
    if args.command == "read":
        entry = next((entry for entry in index() if args.target in (entry["date"], entry["id"])), None)
        if not entry:
            print("그 날짜나 ID의 설교가 없습니다. find로 찾아보십시오.", file=sys.stderr)
            return 2
        first, last = seconds(args.start), seconds(args.end) if args.end else 10 ** 9
        print(f"## {entry['date']} {entry['title']} ({entry['passage']})")
        for time, words in sermon(entry):
            if first - 59 <= time <= last:
                print(f"\n[{clock(time)}] {words}")
        return 0
    if args.command == "measure":
        print(json.dumps(measure(), ensure_ascii=False, indent=2))
        return 0
    from message import segments
    message = json.loads(args.message.read_text(encoding="utf-8-sig"))
    prose = "\n".join(text for _, texts in segments(message) for text in texts)
    runs = borrowed(prose)
    print(json.dumps({"status": "ok" if not any(run["letters"] >= BLOCK for run in runs) else "blocked", "runs": runs}, ensure_ascii=False, indent=2))
    return 0 if not any(run["letters"] >= BLOCK for run in runs) else 2


if __name__ == "__main__":
    sys.exit(main())
