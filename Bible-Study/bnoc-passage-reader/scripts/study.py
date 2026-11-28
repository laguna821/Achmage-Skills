"""Validate a BNOC learning manuscript and render it as Markdown and HTML."""
from __future__ import annotations

import base64
import json
import re
import unicodedata
from pathlib import Path
from string import Template

from article import (CREDITS, EDITION_NAMES, LANGS, RELATION_NAMES, check_parallel,
                     entry_report_key, register_verses, registered_report, verse_source_id)
from passages import ATTRIBUTIONS, CBCK
from render import HERE, esc, indexed, md_text, require, source_map, string, url_is_source

UNITS = {"word": "단어", "phrase": "구·표현", "sentence": "문장 전체",
         "context": "앞뒤 문맥", "cross": "다른 성경 본문"}
PHASES = {"orthodoxy": "정론 · 믿음", "orthopraxy": "정행 · 실천", "application": "현대 적용"}
TRADITIONS = {"catholic": "가톨릭", "presbyterian": "장로교", "lutheran": "루터교", "methodist": "감리교"}
CORE_TRADITIONS = ("catholic", "presbyterian", "lutheran")
SCOPES = {"direct": "이 본문의 해설", "parallel": "평행 본문·공통 전승", "principle": "교회 문헌의 원칙을 적용"}
ROLES = ("primary", "english", "original")
ROLE_LABELS = dict(zip(ROLES, ("한국어", "영어", "원전")))
DOCTYPE_KINDS = {"catechism", "confession", "denominational_standard", "commentary"}


def fields(record, label, *names):
    require(all(string(record.get(name)) for name in names),
            f"{label}: 빠진 문구가 있습니다. {', '.join(names)}")


def distinct_refs(value, available, label, optional=False):
    require(isinstance(value, list) and (value or optional) and all(isinstance(key, str) for key in value)
            and len(value) == len(set(value)) and set(value) <= available,
            f"{label}: 실제로 열 수 있는 ID를 연결하세요. {value}")
    return value


def paragraphs(record, label):
    body = record.get("body")
    require(isinstance(body, list) and body and all(string(p) for p in body),
            f"{label}: body에 문단 배열을 쓰세요.")


def word_character(char):
    return char.isalnum() or unicodedata.category(char).startswith("M")


def span(piece, units, word=False):
    key = piece.get("verseId")
    require(key in units, f"발췌할 절을 본문 또는 --evidence 입력에 포함하세요. {key}")
    unit = units[key]
    quote, summary = piece.get("quote"), piece.get("summary")
    result = {"verseId": key, "sourceId": verse_source_id(key), "edition": unit["edition"],
              "name": EDITION_NAMES[unit["edition"]], "address": unit["address"],
              "language": unit.get("language", "ko"), "basis": unit.get("basis")}
    if quote is None:
        require(string(summary) and unit.get("role", "primary") == "primary"
                and "occurrence" not in piece, f"한국어 풀이 또는 정확한 판본 발췌를 쓰세요. {key}")
        return {**result, "text": summary, "summary": True}
    require(summary is None and unit["edition"] != CBCK and unit["status"] in {"text", "verified", "combined"}
            and string(quote) and quote.strip() == quote,
            f"발췌를 확인하세요. 주교회의 본문은 풀이로 표시합니다. {key}")
    text = unit["text"]
    hits = list(re.finditer(re.escape(quote), text))
    if word:
        hits = [hit for hit in hits
                if (hit.start() == 0 or not word_character(text[hit.start() - 1]))
                and (hit.end() == len(text) or not word_character(text[hit.end()]))]
    occurrence = piece.get("occurrence", 1)
    require(type(occurrence) is int and 0 < occurrence <= len(hits)
            and (len(hits) == 1 or "occurrence" in piece),
            f"실제 연속 문구와 반복 위치를 확인하세요. {key} {quote}")
    return {**result, "text": quote, "start": hits[occurrence - 1].start(),
            "end": hits[occurrence - 1].end()}


def group_rows(item, groups, member, units, kind):
    focus = item.get("focus")
    label = item["id"]
    require(isinstance(focus, list) and focus, f"{label}: focus에서 읽을 절을 지정하세요.")
    grouped = {}
    for part in focus:
        key = part.get("verseId")
        require(key in member, f"{label}: focus는 요청한 본문과 그 대조 판본에서 가져오세요. {key}")
        base_id, role = member[key]
        grouped.setdefault((base_id, role), []).append(span(part, units, kind == "word"))

    absent = {}
    for gap in item.get("unpaired", []):
        key = (gap.get("baseId"), gap.get("role"))
        require(key[0] in groups and key[1] in ROLES[1:] and key not in absent
                and groups[key[0]][key[1]]["status"] == "verified"
                and key not in grouped and string(gap.get("reason")),
                f"{label}: 직접 대응 없음의 절과 이유를 확인하세요.")
        absent[key] = gap["reason"]

    rows = []
    used_absences = set()
    for base_id, group in groups.items():
        if not any((base_id, role) in grouped for role in ROLES):
            continue
        require((base_id, "primary") in grouped, f"{label}: 기준 한국어 절을 비교에 포함하세요. {base_id}")
        for role in ROLES:
            key = (base_id, role)
            unit = group[role]
            parts = grouped.get(key, [])
            if parts:
                require(len(parts) == 1 or not any(part.get("summary") for part in parts),
                        f"{label}: 같은 판본의 한 절에는 풀이를 한 번만 넣으세요.")
                parts.sort(key=lambda part: part.get("start", 0))
                require(all(a["end"] <= b["start"] for a, b in zip(parts, parts[1:])),
                        f"{label}: 한 항목에서 발췌 위치가 겹칩니다.")
            reason = absent.get(key) or unit.get("reason")
            require(parts or string(reason), f"{label}: {base_id}의 {ROLE_LABELS[role]} 대응 문구 또는 이유가 필요합니다.")
            if key in absent:
                used_absences.add(key)
            rows.append({"role": role, "label": ROLE_LABELS[role], "baseId": base_id,
                         "name": EDITION_NAMES.get(unit["edition"], unit["edition"]),
                         "address": unit.get("address"), "language": unit.get("language", "ko"),
                         "parts": parts, "reason": reason})
    require(used_absences == absent.keys(), f"{label}: 화면에서 쓰지 않는 대응 없음이 있습니다.")
    return rows


def normalized(text):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text)).casefold()


def canonical(verse_id):
    return verse_id.split(":", 1)[1]


def compile_courses(manuscript, item_index, histories, sources):
    source_keys = set(sources)
    courses = indexed(manuscript.get("courses"), "courses")
    require(courses and courses.keys() <= TRADITIONS.keys(), "근거를 확인한 교단 ID를 써 주세요.")
    course_cards = []
    for course_id, course in courses.items():
        intro = indexed(course.get("intro"), f"{course_id} intro")
        available = set(item_index) | set(histories)
        require(intro and not intro.keys() & available, f"{course_id}: 문헌 카드에 별도 ID가 필요합니다.")
        for key, card in intro.items():
            fields(card, key, "title")
            paragraphs(card, key)
            refs = distinct_refs(card.get("sourceIds"), source_keys, key)
            require(card.get("scope") in SCOPES and
                    any(sources[ref].get("tradition") == course_id and sources[ref]["kind"] in DOCTYPE_KINDS for ref in refs),
                    f"{key}: 해당 교단이 채택하거나 발행한 문헌과 적용 범위를 연결하세요.")
        available.update(intro)
        reread = course.get("reread")
        require(isinstance(reread, dict) and reread.keys() == item_index.keys(),
                f"{course_id}: 처음 읽은 항목마다 재독 풀이를 써야 합니다.")
        previous_readings = {normalized(item["first"]) for item in item_index.values()}
        for key, item in reread.items():
            fields(item, key, "insight")
            value = normalized(item["insight"])
            require(value and value not in previous_readings, f"{key}: 재독에서는 새로 이해한 점을 쓰세요.")
            previous_readings.add(value)
            distinct_refs(item.get("from"), available - {key}, key)
            distinct_refs(item.get("sourceIds", []), source_keys, key, optional=True)
            fields(item.get("today", {}), key, "scene", "reading", "boundary")
        phases = course.get("phases", {})
        require(phases.keys() == PHASES.keys(), f"{course_id}: 정론·정행·현대 적용을 모두 써 주세요.")
        phase_cards = {}
        for name in PHASES:
            ordered = indexed(phases[name], PHASES[name])
            require(ordered and not ordered.keys() & available, f"{course_id}: {PHASES[name]}의 카드 ID를 확인하세요.")
            for key, card in ordered.items():
                fields(card, key, "title")
                paragraphs(card, key)
                distinct_refs(card.get("from"), available, key)
                distinct_refs(card.get("sourceIds"), source_keys, key)
                if name == "application":
                    cases = card.get("cases", [])
                    require(isinstance(cases, list) and len(cases) >= 2, f"{key}: 두 조건에서 달라지는 판단을 씁니다.")
                    for case in cases:
                        fields(case, key, "condition", "action", "reason")
                    require(len({normalized(case["condition"]) for case in cases}) == len(cases)
                            and len({normalized(case["action"]) for case in cases}) == len(cases),
                            f"{key}: 서로 다른 조건과 그에 따른 행동을 써 주세요.")
                available.add(key)
            phase_cards[name] = list(ordered.values())
        course_cards.append({"id": course_id, "name": TRADITIONS[course_id], "intro": list(intro.values()),
                             "reread": reread, "phases": phase_cards})
    return course_cards


def compile_study(passage, manuscript, evidence=(), usage=()):
    units = register_verses(passage, evidence)
    parallels = check_parallel(passage)
    base_units = {unit["id"]: unit for unit in passage["verses"]}
    groups = {key: {"primary": base_units[key], **values} for key, values in parallels.items()}
    member = {unit["id"]: (base, role) for base, versions in groups.items()
              for role, unit in versions.items() if "id" in unit}
    source_by_verse = {verse_source_id(key): {"kind": "scripture" if unit.get("language", "ko") in {"ko", "en"} else "original",
                                             "title": EDITION_NAMES[unit["edition"]], "locator": unit["address"],
                                             "url": unit["url"], "observation": "판본에서 확인한 구절"}
                       for key, unit in units.items()}
    sources = source_map(passage, manuscript, source_by_verse)
    source_keys = set(sources)
    fields(manuscript, "원고", "title", "case")

    raw_primer = manuscript.get("primer", [])
    require([stage.get("kind") for stage in raw_primer] == list(UNITS),
            "primer는 단어, 구·표현, 문장, 앞뒤 문맥, 교차 본문 순서입니다.")
    item_index, primer = {}, []
    main_addresses = {canonical(key) for key in member}
    main_books = {key.split(".")[0] for key in main_addresses}
    for stage in raw_primer:
        kind = stage["kind"]
        fields(stage, UNITS[kind], "title")
        raw_items = indexed(stage.get("items"), UNITS[kind])
        require(raw_items and not set(raw_items).intersection(item_index), "첫 읽기의 항목 ID는 다섯 단위에서 서로 달라야 합니다.")
        items = []
        for label, item in raw_items.items():
            fields(item, label, "title", "first")
            refs = distinct_refs(item.get("sourceIds", []), source_keys, label, optional=True)
            rows = group_rows(item, groups, member, units, kind)
            related = [span(part, units) for part in item.get("related", [])]
            relation, scope = item.get("relation"), item.get("scopeNote")
            if related:
                valid_types = {"context"} if kind == "context" else set(RELATION_NAMES) - {"context"}
                require(kind in {"context", "cross"} and not scope and relation
                        and relation.get("type") in valid_types and string(relation.get("reason")),
                        f"{label}: 연결의 종류와 이유를 쓰세요.")
                other_addresses = {canonical(part["verseId"]) for part in related}
                require(not other_addresses.intersection(main_addresses), f"{label}: 기준 본문 밖의 장절을 연결하세요.")
                if kind == "context":
                    require(all(ref.split(".")[0] in main_books for ref in other_addresses),
                            f"{label}: 앞뒤 문맥은 같은 성경 책의 장절을 쓰세요.")
            elif kind in {"context", "cross"}:
                require(kind == "cross" and string(scope) and relation is None,
                        f"{label}: 실제 관련 장절이나 교차 본문의 조사 범위가 필요합니다.")
            else:
                require(not relation and not scope, f"{label}: 관계 근거는 앞뒤 또는 교차 카드에 씁니다.")
            saved = {"id": label, "title": item["title"], "first": item["first"], "rows": rows,
                     "related": related, "sourceIds": refs, "scopeNote": scope, "relation": relation}
            items.append(saved)
            item_index[label] = saved
        quiz = stage.get("quiz")
        if quiz is not None:
            fields(quiz, UNITS[kind], "question", "hint", "explanation")
            choices, correct = quiz.get("choices"), quiz.get("correct")
            require(isinstance(choices, list) and 2 <= len(choices) <= 4 and all(string(choice) for choice in choices)
                    and len(choices) == len(set(choices)) and type(correct) is int and 0 <= correct < len(choices),
                    f"{UNITS[kind]}: 선택지와 0부터 세는 정답 번호를 확인하세요.")
        prepared = {"kind": kind, "title": stage["title"], "items": items, "quiz": quiz}
        if manuscript.get("schemaVersion") == 4 and "rereadLead" in stage:
            fields(stage, UNITS[kind], "rereadLead")
            prepared["rereadLead"] = stage["rereadLead"]
        primer.append(prepared)

    histories = indexed(manuscript.get("history"), "history")
    require(histories and not histories.keys() & item_index.keys(), "역사·문맥 카드의 ID를 따로 지정하세요.")
    history_cards = []
    for key, card in histories.items():
        fields(card, key, "title")
        paragraphs(card, key)
        refs = distinct_refs(card.get("sourceIds"), source_keys, key)
        scope = card.get("scope")
        require(scope in {"historical", "textual"}
                and (scope != "historical" or any(sources[ref]["kind"] == "scholarship" for ref in refs)),
                f"{key}: 역사 정보에는 확인한 역사 자료를 연결하세요.")
        history_cards.append({**card, "related": [span(part, units) for part in card.get("related", [])]})

    comparison = None
    if manuscript.get("schemaVersion") == 4:
        from comparison import compile_comparison
        comparison = compile_comparison(manuscript, primer, histories, sources)
        course_cards = []
    else:
        course_cards = compile_courses(manuscript, item_index, histories, sources)

    reports = {}
    for report in usage:
        key = registered_report(report)
        require(key not in reports, "용례 파일은 코퍼스와 기본형마다 하나만 넣으세요.")
        reports[key] = report
    stats = []
    for item in manuscript.get("usage", []):
        key = entry_report_key(item)
        require(key in reports, f"실제 용례 파일을 --usage로 연결하세요. {key}")
        fields(item, key, "note")
        report = reports.pop(key)
        examples = [span(part, units) for part in item.get("examples", [])]
        require(not report["matches"] or examples, f"{key}: 문맥을 볼 실제 용례를 연결하세요.")
        require(all(canonical(part["verseId"]) in report["matches"] for part in examples),
                f"{key}: 그 절은 실제 검색 결과에 없습니다.")
        stats.append({**{k: report[k] for k in ("lemma", "corpus", "revision", "url", "tokens", "verseCount")},
                      "examples": examples, "note": item["note"]})
    require(not reports, "입력한 모든 용례 파일의 읽기 위치를 지정하세요.")

    credits = []
    for unit in units.values():
        edition = unit["edition"]
        credit = ATTRIBUTIONS.get(edition) or unit.get("credit")
        row = {"label": credit, "license": CREDITS.get(edition)}
        if credit and row not in credits:
            credits.append(row)

    data = {"schemaVersion": 4 if comparison else 3, "reference": passage["reference"], "title": manuscript["title"],
            "case": manuscript["case"], "primer": primer, "history": history_cards,
            "courses": course_cards, "sources": sources, "usage": stats, "credits": credits,
            "units": UNITS, "phases": PHASES, "scopes": SCOPES, "relations": RELATION_NAMES, "languages": LANGS}
    if comparison:
        data["comparison"] = comparison
    return data


def source_link(key, data):
    src = data["sources"][key]
    return f"[{md_text(src['title'])} · {md_text(src['locator'])}](<{src['url']}>)"


def piece_md(piece, data):
    status = " · 풀이" if piece.get("summary") else ""
    return f"> **{md_text(piece['name'])} · {md_text(piece['address'])}{status}**\n> {md_text(piece['text'])}\n> {source_link(piece['sourceId'], data)}"


def item_md(lines, item, data):
    for row in item["rows"]:
        if row["parts"]:
            lines.extend(piece_md(part, data) for part in row["parts"])
        else:
            lines.append(f"**{row['label']} · {md_text(row['name'])}** — {md_text(row['reason'])}")
    if item["relation"]:
        name = data["relations"][item["relation"]["type"]]
        lines.append(f"**{name}** — {md_text(item['relation']['reason'])}")
        lines.extend(piece_md(part, data) for part in item["related"])
    if item["scopeNote"]:
        lines.append(md_text(item["scopeNote"]))
    if item["sourceIds"]:
        lines.append(" · ".join(source_link(ref, data) for ref in item["sourceIds"]))


def render_study_md(data, cover):
    lines = [md_text(data["reference"]), "# " + md_text(data["title"]), md_text(data["case"])]
    headings = {item["id"]: item["title"] for stage in data["primer"] for item in stage["items"]}
    headings.update({card["id"]: card["title"] for card in data["history"]})
    if data.get("comparison"):
        sentence = next(stage for stage in data["primer"] if stage["kind"] == "sentence")
        item_md(lines, sentence["items"][0], data)
    lines.append("## 처음 읽기")
    for stage in data["primer"]:
        lines.append("### " + md_text(stage["title"]))
        for item in stage["items"]:
            lines.append("**" + md_text(item["title"]) + "**")
            item_md(lines, item, data)
            lines.append(md_text(item["first"]))
        if stage["quiz"]:
            lines.append(md_text(stage["quiz"]["explanation"]))
    lines.append("## 역사와 문맥")

    def add_card(card, scope=""):
        suffix = f" · {scope}" if scope else ""
        lines.append("#### " + md_text(card["title"]) + suffix)
        lines.extend(md_text(p) for p in card["body"])
        lines.extend(piece_md(part, data) for part in card.get("related", []))
        lines.append(" · ".join(source_link(ref, data) for ref in card["sourceIds"]))

    for card in data["history"]:
        add_card(card, "역사 자료" if card["scope"] == "historical" else "본문의 장면과 장르")
    if data.get("comparison"):
        from comparison import write_comparison_md
        write_comparison_md(lines, data, headings)
    for course in data["courses"]:
        curriculum = {**headings, **{card["id"]: card["title"] for card in course["intro"]}}
        for cards in course["phases"].values():
            curriculum.update({card["id"]: card["title"] for card in cards})
        lines.append("## " + course["name"] + " 코스")
        for card in course["intro"]:
            add_card(card, data["scopes"][card["scope"]])
        for stage in data["primer"]:
            lines.append("### 다시 읽기 · " + data["units"][stage["kind"]])
            for item in stage["items"]:
                deeper = course["reread"][item["id"]]
                lines.append("#### " + md_text(item["title"]))
                item_md(lines, item, data)
                lines.extend([f"**처음 확인한 뜻**  \n{md_text(item['first'])}",
                              f"**다시 읽어 보이는 점**  \n{md_text(deeper['insight'])}",
                              "앞서 읽은 근거 · " + " / ".join(md_text(curriculum[ref]) for ref in deeper["from"])])
                lines += [f"**{label}**  \n{md_text(deeper['today'][key])}" for label, key in
                          (("오늘의 장면", "scene"), ("요즘 말로 풀면", "reading"), ("판단할 때 살필 점", "boundary"))]
                lines.extend(source_link(ref, data) for ref in deeper.get("sourceIds", []))
        for phase, cards in course["phases"].items():
            lines.append("### " + data["phases"][phase])
            for card in cards:
                add_card(card)
                lines.append("다시 볼 표현 · " + " / ".join(md_text(curriculum[ref]) for ref in card["from"]))
                for case in card.get("cases", []):
                    lines.append(f"**{md_text(case['condition'])}**  \n{md_text(case['action'])} {md_text(case['reason'])}")
    if data["usage"]:
        lines.append("## 원전의 다른 용례")
    for row in data["usage"]:
        lines.extend([f"### {md_text(row['lemma'])} · {row['tokens']}회 · {row['verseCount']}절",
                      md_text(row["note"]), f"[{md_text(row['corpus'])} · 고정 판본](<{row['url']}>)"])
        lines.extend(piece_md(part, data) for part in row["examples"])
    lines.append("## 판본과 출처")
    for credit in data["credits"]:
        lines.append(md_text(credit["label"]))
        if credit["license"]:
            title, url = credit["license"]
            lines.append(f"[{md_text(title)}](<{url}>)")
    if cover:
        lines.append(f"[{md_text(cover['credit'])}](<{cover['url']}>)")
    lines.extend(source_link(ref, data) for ref in data["sources"])
    return "\n\n".join(lines) + "\n"


def cover_markup(cover, path):
    require(bool(cover) == bool(path), "표지 정보와 --cover 파일을 함께 지정하세요.")
    if not cover:
        return ""
    fields(cover, "표지", "alt", "credit", "url")
    require(url_is_source(cover["url"]), "표지 권리와 공개 출처 링크를 확인하세요.")
    content = Path(path).read_bytes()
    signature = "jpeg" if content.startswith(b"\xff\xd8\xff") else "png" if content.startswith(b"\x89PNG\r\n\x1a\n") else ""
    require(signature and len(content) < 2_000_000, "2MB 미만의 JPEG 또는 PNG 표지를 쓰세요.")
    encoded = base64.b64encode(content).decode("ascii")
    return (f'<figure class="cover"><img src="data:image/{signature};base64,{encoded}" alt="{esc(cover["alt"])}">'
            f'<figcaption><a href="{esc(cover["url"])}">{esc(cover["credit"])}</a></figcaption></figure>')


def render_study(passage, manuscript, evidence=(), usage=(), cover=None):
    data = compile_study(passage, manuscript, evidence, usage)
    artwork = cover_markup(manuscript.get("cover"), cover)
    assets = HERE / "assets"
    template = Template((assets / "study.html").read_text(encoding="utf-8"))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    result = template.substitute(title=esc(data["title"]), reference=esc(data["reference"]), cover=artwork,
                                 data=payload, css=(assets / "study.css").read_text(encoding="utf-8"),
                                 script=(assets / "study.js").read_text(encoding="utf-8"))
    outputs = {"guide.md": render_study_md(data, manuscript.get("cover")), "guide.html": result}
    if data.get("comparison"):
        from comparison import render_reader_view
        outputs["reader-view.md"] = render_reader_view(data)
    return outputs
