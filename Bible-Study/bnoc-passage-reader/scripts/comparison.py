"""Validate shared reading questions and render their visible text for review."""
from __future__ import annotations

from render import indexed, md_text, require, string
from study import (CORE_TRADITIONS, DOCTYPE_KINDS, PHASES, SCOPES, TRADITIONS, UNITS, distinct_refs,
                   fields, item_md, normalized, paragraphs, piece_md, source_link)


def compile_comparison(manuscript, primer, histories, sources):
    comparison = manuscript.get("comparison")
    require(isinstance(comparison, dict) and not manuscript.get("courses"),
            "4판은 comparison에 세 전통이 함께 읽는 설명을 씁니다.")
    source_keys = set(sources)
    first = {item["id"]: item["first"] for stage in primer for item in stage["items"]}
    used_ids = first.keys() | histories.keys() | {"compare"}

    def check_card(card, label, compare_required, linked_ids):
        require(isinstance(card, dict), f"{label}: 설명이 필요합니다.")
        paragraphs(card, label)
        distinct_refs(card.get("sourceIds", []), source_keys, label, optional=True)
        if linked_ids is not None:
            distinct_refs(card.get("from"), linked_ids, label)
        if "takeaway" in card:
            paragraphs({"body": card["takeaway"]}, label + " takeaway")
        traditions = card.get("traditions", [])
        require(isinstance(traditions, list) and
                (not traditions and not compare_required
                 or list(indexed(traditions, label)) in (list(CORE_TRADITIONS), list(TRADITIONS))),
                f"{label}: 가톨릭, 장로교, 루터교 표기를 같은 질문 아래 순서대로 쓰세요. 감리교 문헌을 확인했으면 넷째로 덧붙입니다.")
        backed = False
        for branch in traditions:
            key = branch["id"]
            if "reason" in branch:
                fields(branch, label, "reason")
                require(not {"body", "sourceIds", "scope"} & branch.keys(),
                        f"{label}: 문헌 미확인 표기와 교단 설명을 한 칸에서 함께 사용할 수 없습니다.")
                continue
            paragraphs(branch, f"{label} {key}")
            refs = distinct_refs(branch.get("sourceIds"), source_keys, label)
            require(branch.get("scope") in SCOPES and any(
                sources[ref].get("tradition") == key and sources[ref]["kind"] in DOCTYPE_KINDS for ref in refs
            ), f"{label}: {TRADITIONS[key]}에서 확인한 문헌과 범위를 연결하세요.")
            backed = True
        require(not traditions or backed, f"{label}: 확인한 교단 문헌을 적어도 하나 연결하세요.")
        cases = card.get("examples", [])
        require(isinstance(cases, list), f"{label}: examples에 생활 장면의 배열을 쓰세요.")
        for example in cases:
            fields(example, label, "title")
            paragraphs(example, f"{label} {example['title']}")
        require(len({normalized(example["title"]) for example in cases}) == len(cases),
                f"{label}: 각 예에서 다른 상황임을 제목에서 알 수 있어야 합니다.")

    intro = comparison.get("intro", {})
    check_card(intro, "compare", True, None)
    fields(intro, "compare", "title")
    reread = comparison.get("reread")
    require(isinstance(reread, dict) and reread.keys() == first.keys(),
            "첫 읽기의 각 표현에 재독 풀이를 붙이세요.")
    previous = {normalized(value) for value in first.values()}
    for label, card in reread.items():
        check_card(card, label, False, used_ids - {label})
        value = normalized(" ".join(card["body"]))
        require(value and value not in previous, f"{label}: 재독이 더해 주는 설명을 씁니다.")
        previous.add(value)
    for stage in primer:
        require(any(reread[item["id"]].get("traditions") for item in stage["items"]),
                f"{stage['kind']}: 이 단계에서 함께 비교해 볼 표현을 고르세요.")
    phases = comparison.get("phases")
    require(isinstance(phases, dict) and phases.keys() == PHASES.keys(),
            "정론·정행·현대 적용을 모두 쓰세요.")
    ordered = {}
    for name in PHASES:
        cards = indexed(phases[name], PHASES[name])
        require(cards and not cards.keys() & used_ids, f"{name}: 카드 ID가 비었거나 겹칩니다.")
        for label, card in cards.items():
            check_card(card, label, True, used_ids)
            fields(card, label, "title")
            used_ids.add(label)
        ordered[name] = list(cards.values())
    examples = [normalized(example["title"]) for card in ordered["application"]
                for example in card.get("examples", [])]
    require(len(set(examples)) >= 2, "현대 적용에서 조건이 달라지는 두 생활 장면을 설명하세요.")
    return {"intro": intro, "reread": reread, "phases": ordered, "traditions": TRADITIONS}


def explanation(lines, card, data, source_names=None, depth=4):
    lines.extend(md_text(text) for text in card["body"])
    for branch in card.get("traditions", []):
        lines.append("#" * depth + " " + TRADITIONS[branch["id"]])
        if "reason" in branch:
            lines.append(md_text(branch["reason"]))
        else:
            lines.extend(md_text(text) for text in branch["body"])
            if source_names is not None:
                lines.append(" · ".join(source_link(ref, data) for ref in branch["sourceIds"]))
    lines.extend(md_text(text) for text in card.get("takeaway", []))
    for scene in card.get("examples", []):
        lines.append("**" + md_text(scene["title"]) + "**")
        lines.extend(md_text(text) for text in scene["body"])
    if source_names is not None:
        if card.get("from"):
            lines.append("다시 볼 대목 · " + " / ".join(md_text(source_names[ref]) for ref in card["from"]))
        if card.get("sourceIds"):
            lines.append(" · ".join(source_link(ref, data) for ref in card["sourceIds"]))


def write_comparison_md(lines, data, headings):
    comparison = data["comparison"]
    intro = comparison["intro"]
    names = {**headings, "compare": intro["title"]}
    for cards in comparison["phases"].values():
        names.update({card["id"]: card["title"] for card in cards})
    lines.append("## " + md_text(intro["title"]))
    explanation(lines, intro, data, names, depth=3)
    for stage in data["primer"]:
        lines.append("## 다시 읽기 · " + UNITS[stage["kind"]])
        if stage.get("rereadLead"):
            lines.append(md_text(stage["rereadLead"]))
        for item in stage["items"]:
            lines.append("### " + md_text(item["title"]))
            item_md(lines, item, data)
            explanation(lines, comparison["reread"][item["id"]], data, names)
    for phase, cards in comparison["phases"].items():
        lines.append("## " + PHASES[phase])
        for card in cards:
            lines.append("### " + md_text(card["title"]))
            explanation(lines, card, data, names)


def reader_sequence(data):
    """Screen IDs in reading order. Popup IDs are kept with the card they belong to."""
    comparison = data["comparison"]
    for index, stage in enumerate(data["primer"]):
        yield ("words" if index == 0 else "first-" + stage["kind"]), stage, "first"
    for index, record in enumerate(data["history"]):
        yield ("history" if index == 0 else "history-" + record["id"]), record, "history"
    yield "compare", comparison["intro"], "comparison"
    for stage in data["primer"]:
        yield "reread-" + stage["kind"], stage, "reread"
    for phase, cards in comparison["phases"].items():
        for record in cards:
            yield phase + "-" + record["id"], record, "comparison"


def render_reader_view(data):
    lines = ["# " + md_text(data["title"]), md_text(data["reference"])]
    for page_id, record, kind in reader_sequence(data):
        title = "다시 읽기 · " + UNITS[record["kind"]] if kind == "reread" else record["title"]
        lines.append(f"## [{page_id}] {md_text(title)}")
        if page_id == "words":
            lines.append(md_text(data["case"]))
            sentence = next(stage for stage in data["primer"] if stage["kind"] == "sentence")
            item_md(lines, sentence["items"][0], data)
        if kind == "reread" and record.get("rereadLead"):
            lines.append(md_text(record["rereadLead"]))
        if kind in {"first", "reread"}:
            lines.append(" · ".join(md_text(item["title"]) for item in record["items"]))
            quiz = record["quiz"]
            if kind == "first" and quiz:
                lines.extend([md_text(quiz["question"]), *(md_text(text) for text in quiz["choices"]),
                              md_text(quiz["hint"]), md_text(quiz["explanation"])])
            for item in record["items"]:
                lines.append(f"### [{page_id}/{item['id']}] {md_text(item['title'])}")
                item_md(lines, item, data)
                if kind == "first":
                    lines.append(md_text(item["first"]))
                else:
                    explanation(lines, data["comparison"]["reread"][item["id"]], data)
        elif kind == "history":
            lines.extend(md_text(text) for text in record["body"])
            lines.extend(piece_md(part, data) for part in record.get("related", []))
        else:
            explanation(lines, record, data)
    if data["usage"]:
        lines.append("## [usage] 원전의 다른 용례")
        for row in data["usage"]:
            lines.extend([f"### {md_text(row['lemma'])} · {row['tokens']}회 · {row['verseCount']}절", md_text(row["note"])])
            lines.extend(piece_md(part, data) for part in row["examples"])
    return "\n\n".join(lines) + "\n"
