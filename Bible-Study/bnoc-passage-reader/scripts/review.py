"""Check that the records of review belong to the exact rendered guide."""
from __future__ import annotations

import hashlib
import json
import re

from render import require, string

SCREEN = re.compile(r"^(##|###) \[([a-z][a-z0-9/-]*)]", re.MULTILINE)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def review_coverage(view):
    matches = SCREEN.findall(view.read_text(encoding="utf-8"))
    screens = {key for _, key in matches}
    require(screens and len(matches) == len(screens), "검토 자료의 화면 ID가 누락되거나 겹칩니다.")
    pages = [key for level, key in matches if level == "##" and key != "usage"]
    edges = {f"{left}>{right}" for left, right in zip(pages, pages[1:])}
    return screens, edges


def check_review(directory, report_path):
    receipt = load(directory / "receipt.json")
    report = load(report_path)
    require(receipt.get("schemaVersion") == 4 and report.get("schemaVersion") == 1,
            "4판 읽기 자료와 1판 독해 검수 기록을 연결하세요.")
    require(report.get("manuscriptSha256") == receipt["manuscriptSha256"],
            "검토한 원고와 이 결과의 원고 해시가 다릅니다.")
    outputs = receipt.get("outputs", {})
    require(set(outputs) == {"guide.md", "guide.html", "reader-view.md"} and all(
        digest(directory / name) == sha for name, sha in outputs.items()
    ), "읽기 자료가 생성 뒤 바뀌었거나 빠졌습니다.")
    view = outputs["reader-view.md"]
    require(report.get("readerViewSha256") == view, "최종 독자 자료의 해시를 확인하세요.")
    screens, edges = review_coverage(directory / "reader-view.md")

    def require_resolved(record, label):
        require(isinstance(record, dict) and record.get("unresolved") == [],
                f"{label}: 아직 설명이 끊기는 대목을 다시 읽고 고치세요.")

    humanizer = report.get("humanizer")
    require_resolved(humanizer, "Humanizer")
    require(humanizer.get("version") == "1.3.0" and string(humanizer.get("note")),
            "최종 원고에 적용한 한국어 Humanizer 검토를 기록하세요.")
    simplicity = report.get("simplicity")
    require_resolved(simplicity, "더 쉬운 문안 비교")
    require(string(simplicity.get("id")) and simplicity.get("readerViewSha256") == view
            and string(simplicity.get("note")),
            "최종 원고에서 더 쉬운 설명을 비교한 근거를 기록하세요.")
    sources = report.get("sources")
    require_resolved(sources, "원전과 교회 문헌")
    require(string(sources.get("note")), "고친 뜻을 원전 및 문헌과 다시 맞췄는지 기록하세요.")
    readers = report.get("readers")
    require(isinstance(readers, list) and len(readers) >= 2, "최종 원고를 새 독자 두 명에게 읽히세요.")
    reader_ids = set()
    for record in readers:
        require_resolved(record, "독자 검토")
        name = record.get("id")
        require(string(name) and name not in reader_ids and record.get("readerViewSha256") == view,
                "서로 다른 검토자가 같은 최종 자료를 읽었는지 확인하세요.")
        reader_ids.add(name)
        for field, expected in (("screenNotes", screens), ("transitionNotes", edges)):
            notes = record.get(field)
            require(isinstance(notes, dict) and notes.keys() == expected and all(
                string(note) for note in notes.values()
            ), f"{name}: 실제 읽은 화면과 연결을 빠짐없이 기록하세요. "
               f"빠진 항목 {', '.join(sorted(expected - set(notes or {})))}")
    return {"stage": "review-record-checked", "manuscriptSha256": receipt["manuscriptSha256"],
            "readerViewSha256": view, "readers": len(readers),
            "screensPerReader": len(screens), "transitionsPerReader": len(edges)}
