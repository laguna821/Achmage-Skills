"""Command line for official passage packets and Markdown/HTML reader guides."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from passages import EDITIONS, build_passage, note_edition, read_versedrop
from parallels import select_parallel
from render import render_files


def load_json(path):
    return Path(path).read_text(encoding="utf-8-sig")


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    resolve = sub.add_parser("passage", help="Verify the requested official passage.")
    source = resolve.add_mutually_exclusive_group(required=True)
    source.add_argument("--ref", help="Bible reference, e.g. 눅 11:3")
    source.add_argument("--note", type=Path, help="Markdown containing VerseDrop output")
    resolve.add_argument("--edition", choices=EDITIONS)
    resolve.add_argument("--primary-only", action="store_true", help="Fetch a related passage without the three-way view.")
    resolve.add_argument("--offline", action="store_true", help="Read only the texts carried in data/. No network request is made.")
    resolve.add_argument("--out", type=Path, required=True)
    render = sub.add_parser("render", help="Validate a manuscript and create paired reading guides.")
    render.add_argument("--passage", type=Path, required=True)
    render.add_argument("--manuscript", type=Path, required=True)
    render.add_argument("--evidence", type=Path, action="append", default=[], help="A checked related passage packet.")
    render.add_argument("--usage", type=Path, action="append", default=[], help="A corpus search report from usage.py.")
    render.add_argument("--out-dir", type=Path, required=True)
    render.add_argument("--cover", type=Path, help="Local cover artwork for a schema 3 or 4 guide.")
    verify = sub.add_parser("check-review", help="Check the reader review for a rendered schema 4 guide.")
    verify.add_argument("--out-dir", type=Path, required=True)
    verify.add_argument("--report", type=Path, required=True)
    args = cli.parse_args()
    try:
        if args.command == "check-review":
            from review import check_review
            result = check_review(args.out_dir, args.report)
            print(json.dumps(result, ensure_ascii=False))
            return 0
        if args.command == "passage":
            if args.offline:
                os.environ["BNOC_OFFLINE"] = "1"
            pasted = read_versedrop(args.note.read_text(encoding="utf-8-sig")) if args.note else None
            reference, inferred_edition = note_edition(pasted) if pasted else (args.ref, None)
            packet = build_passage(reference, args.edition or inferred_edition, pasted)
            if packet["status"] == "verified" and not args.primary_only:
                select_parallel(packet)
            write_json(args.out, packet)
            print(json.dumps({"status": packet["status"], "edition": packet["edition"], "reference": reference,
                              "verses": len(packet["verses"]), "comparison": len(packet["comparison"]),
                              "source": sorted({verse.get("source", "official") for verse in packet["verses"]})}, ensure_ascii=False))
            return 0 if packet["status"] == "verified" else 2
        passage_raw = load_json(args.passage)
        manuscript_raw = load_json(args.manuscript)
        passage = json.loads(passage_raw)
        manuscript = json.loads(manuscript_raw)
        version = manuscript.get("schemaVersion", 1)
        if args.cover and version not in {3, 4}:
            raise ValueError("--cover는 3판·4판 원고와 함께 쓰세요.")
        if version in {3, 4}:
            from study import render_study
            outputs = render_study(passage, manuscript,
                                   [json.loads(load_json(path)) for path in args.evidence],
                                   [json.loads(load_json(path)) for path in args.usage], args.cover)
        elif version == 2:
            from article import render_article
            outputs = render_article(passage, manuscript,
                                     [json.loads(load_json(path)) for path in args.evidence],
                                     [json.loads(load_json(path)) for path in args.usage])
        elif not args.evidence and not args.usage and manuscript.get("schemaVersion", 1) == 1:
            outputs = render_files(passage, manuscript)
        else:
            raise ValueError("해설 원고의 규격 버전과 검증 자료 옵션을 확인하세요.")
        args.out_dir.mkdir(parents=True, exist_ok=True)
        for name, value in outputs.items():
            (args.out_dir / name).write_text(value, encoding="utf-8", newline="\n")
        receipt = {"schemaVersion": 1, "stage": "structural-done",
                   "passageSha256": hashlib.sha256(args.passage.read_bytes()).hexdigest(),
                   "manuscriptSha256": hashlib.sha256(args.manuscript.read_bytes()).hexdigest(),
                   "outputs": {name: hashlib.sha256((args.out_dir / name).read_bytes()).hexdigest() for name in outputs}}
        if version in {2, 3, 4}:
            receipt["schemaVersion"] = version
            receipt["evidenceSha256"] = [hashlib.sha256(path.read_bytes()).hexdigest() for path in args.evidence]
            receipt["usageSha256"] = [hashlib.sha256(path.read_bytes()).hexdigest() for path in args.usage]
        if args.cover:
            receipt["coverSha256"] = hashlib.sha256(args.cover.read_bytes()).hexdigest()
        write_json(args.out_dir / "receipt.json", receipt)
        print(json.dumps(receipt, ensure_ascii=False))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(f"확인이 필요합니다. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

