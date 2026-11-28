"""Validate cited claims and render the same reading guide in two formats."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from passages import ATTRIBUTIONS, CBCK, EDITIONS, GAE, text_sha256

CHECKS = ("word", "context", "parallel", "cross_testament", "usage", "tradition")
SOURCE_KINDS = {"scripture", "original", "translation_note", "scholarship", "kbs_note",
                "catechism", "confession", "denominational_standard", "commentary"}
RELATIONS = {"context", "parallel", "direct_quotation", "possible_allusion", "thematic", "usage", "reception", "verbal_echo"}
HERE = Path(__file__).resolve().parents[1]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def string(value):
    return isinstance(value, str) and bool(value.strip())


def url_is_source(value):
    parsed = urlsplit(value)
    return parsed.scheme == "https" and bool(parsed.hostname) and not parsed.username and not re.search(r"[\s<>]", value)


def indexed(items, label):
    require(isinstance(items, list), f"{label}: 배열을 써 주세요.")
    out = {}
    for record in items:
        key = record.get("id")
        require(isinstance(key, str) and re.fullmatch(r"[a-zA-Z0-9_-]+", key) and key not in out,
                f"{label}: ID는 짧고 중복이 없어야 합니다. {key}")
        out[key] = record
    return out


def check_passage(passage):
    require(passage.get("schemaVersion") in {1, 2} and passage.get("status") == "verified" and not passage.get("inputDifferences"),
            "공식 본문 확인과 입력 대조를 먼저 완료하세요.")
    require(passage.get("edition") in EDITIONS and passage.get("verses"), "기준 판본과 절이 필요합니다.")
    for key in ("verses", "comparison"):
        seen = set()
        for unit in passage.get(key, []):
            expected = unit["edition"]
            url = urlsplit(unit["url"])
            hosts = {GAE: "www.bskorea.or.kr", CBCK: "bible.cbck.or.kr"}
            require(url_is_source(unit["url"]) and url.hostname == hosts.get(expected)
                    and (key != "verses" or expected == passage["edition"])
                    and unit["id"].startswith(expected + ":") and unit["id"] not in seen
                    and re.fullmatch(r"[a-f0-9]{64}", unit["pageSha256"])
                    and unit["textSha256"] == text_sha256(unit["text"]),
                    f"공식 본문 기록을 다시 확인하세요. {unit['id']}")
            seen.add(unit["id"])


def source_map(passage, manuscript, verified_sources=None):
    source_by_id = indexed(manuscript.get("sources", []), "sources")
    for key, field in (("base", "verses"), ("comparison", "comparison")):
        units = passage.get(field, [])
        if units:
            require(key not in source_by_id, f"기본 출처 ID {key}는 본문에서 자동으로 가져옵니다.")
            source_by_id[key] = {
                "id": key, "kind": "scripture", "title": EDITIONS[units[0]["edition"]],
                "locator": units[0]["address"] if len(units) == 1 else units[0]["address"] + " 등",
                "url": units[0]["url"], "observation": "공식 본문에서 확인한 절",
            }
    for key, source in (verified_sources or {}).items():
        require(key not in source_by_id, f"검증 자료 출처 ID 중복 {key}")
        source_by_id[key] = source
    for key, source in source_by_id.items():
        require(source.get("kind") in SOURCE_KINDS and
                all(string(source.get(x)) for x in ("title", "url", "locator", "observation"))
                and url_is_source(source["url"]), f"출처의 실제 링크와 위치를 기록하세요. {key}")
    return source_by_id


def validate_claims(passage, manuscript, verified_sources=None):
    check_passage(passage)
    require(string(manuscript.get("title")), "제목이 필요합니다.")
    sources = source_map(passage, manuscript, verified_sources)
    claims = indexed(manuscript.get("claims", []), "claims")
    require(bool(claims), "근거를 연결한 주장 하나 이상이 필요합니다.")
    checks = manuscript.get("checks", {})
    require(set(checks) == set(CHECKS), "여섯 가지 근거 탐색 결과를 기록하세요.")
    for key, check in checks.items():
        refs = check.get("sourceIds", [])
        require(check.get("status") in {"used", "checked", "not_applicable", "unresolved"} and
                string(check.get("note")) and isinstance(refs, list) and set(refs) <= sources.keys()
                and (check["status"] != "used" or refs), f"탐색 내용과 근거를 확인하세요. {key}")
    for key, claim in claims.items():
        refs = claim.get("sourceIds")
        require(string(claim.get("text")) and string(claim.get("anchor"))
                and claim.get("kind") in {"text", "lexical", "history", "relation", "tradition", "application"}
                and claim.get("certainty") in {"explicit", "supported", "possible", "unresolved"}
                and isinstance(refs, list) and refs and set(refs) <= sources.keys(),
                f"문장·근거·불확실성을 확인하세요. {key}")
        if claim["kind"] == "relation" or "relation" in claim:
            relation = claim.get("relation", {})
            require(relation.get("type") in RELATIONS and string(relation.get("target"))
                    and string(relation.get("reason")) and len(set(refs)) >= 2, f"두 근거와 연결 이유가 필요합니다. {key}")
            require(relation["type"] != "direct_quotation" or claim["certainty"] in {"explicit", "supported"},
                    f"직접 인용이 불확실한 경우 관계 자체를 재검토하세요. {key}")
        if "usage" in claim:
            data = claim["usage"]
            require(string(data.get("lemma")) and string(data.get("corpus")) and isinstance(data.get("matches"), list)
                    and all(string(x) for x in data["matches"]) and len(set(data["matches"])) == len(data["matches"]),
                    f"용례의 판본·검색 범위·일치 장절을 쓰세요. {key}")
        if claim["kind"] == "lexical" and "comparison" not in refs:
            require(any(sources[r]["kind"] in {"original", "translation_note", "scholarship"} for r in refs),
                    f"어휘 주장에는 원문이나 어휘 근거가 필요합니다. {key}")
    return sources, claims


def check_views(views, sources, claims, claim_group, newer=False):
    require(set(views) == {"catholic", "protestant"}, "가톨릭과 개신교 관점을 각각 기록하세요.")
    grounds = {"direct", "principle", "unverified"}
    if newer:
        grounds.add("parallel")
    for tradition, entries in views.items():
        require(isinstance(entries, list) and entries, f"{tradition}: 확인 결과를 기록하세요.")
        expected_kinds = {"catechism"} if tradition == "catholic" else {"confession", "denominational_standard"}
        for entry in entries:
            ground = entry.get("grounding")
            require(ground in grounds and string(entry.get("tradition")),
                    f"{tradition}: 전통 이름과 근거 관계가 필요합니다.")
            ids = claim_group(entry, tradition, optional=ground == "unverified")
            if ground == "unverified":
                require(string(entry.get("note")) and not ids, "미확인 근거의 조사 범위와 이유를 적으세요.")
            elif not any(sources[src]["kind"] in expected_kinds for key in ids for src in claims[key]["sourceIds"]):
                raise ValueError(f"{tradition}: 해당 교리서 또는 교단 문헌을 연결하세요.")
            elif newer:
                require(string(entry.get("note")), f"{tradition}: 문헌이 다룬 범위와 본문과의 관계를 밝히세요.")


def validate(passage, manuscript):
    sources, claims = validate_claims(passage, manuscript)

    used_claims = set()
    def claim_group(group, key, optional=False):
        ids = group.get("claimIds", [])
        require(isinstance(ids, list) and (optional or ids) and set(ids) <= claims.keys(),
                f"이 항목에 보여줄 근거 문장을 연결하세요. {key}")
        require(len(ids) == len(set(ids)), f"같은 문장이 이 항목에 중복됩니다. {key}")
        used_claims.update(ids)
        return ids

    opening = manuscript["opening"]
    require(string(opening.get("question")), "처음 답할 질문을 써 주세요.")
    first_claims = claim_group(opening, "opening")
    require(any(claims[key]["certainty"] in {"explicit", "supported"} for key in first_claims),
            "첫 답에 확실히 확인한 내용을 포함하세요.")
    excerpt = passage_excerpt(passage["verses"], opening.get("evidence"))
    for route in manuscript.get("routes", []):
        require(route.get("kind") in CHECKS and string(route.get("question")), "분기에 독자의 질문이 필요합니다.")
        claim_group(route, route["kind"])
    check_views(manuscript["views"], sources, claims, claim_group)
    require(used_claims == claims.keys(), "독자에게 전달할 위치가 정해지지 않은 문장이 있습니다.")
    return sources, claims, excerpt


def md_text(value):
    # Emit literal author text. Preserve punctuation and protect the two output formats from raw markup.
    return re.sub(r"([\\[\]*_<>])", r"\\\1", value).replace("\n", " ")


def esc(value):
    return html.escape(value, quote=True)


def source_label(source):
    return f"{source['title']} · {source['locator']}"


def passage_excerpt(verses, evidence):
    require(isinstance(evidence, list) and 1 <= len(evidence) <= 4,
            "첫 질문에 사용하는 실제 본문 문구를 opening.evidence에 쓰세요.")
    order = {verse["id"]: position for position, verse in enumerate(verses)}
    picks = []
    words = 0
    for item in evidence:
        key, quote = item.get("verseId"), item.get("quote")
        require(isinstance(key, str) and key in order and string(quote),
                "발췌에는 기준 판본의 절 ID와 문구가 필요합니다.")
        verse = verses[order[key]]
        start = verse["text"].find(quote)
        require(start >= 0 and quote == quote.strip(), f"공식 본문과 발췌 문구가 다릅니다. {verse['address']}")
        stop = start + len(quote)
        require(not any(position == order[key] and left < stop and start < right
                        for position, left, right, _, _ in picks), f"발췌 문구가 중복됩니다. {verse['address']}")
        words += len(quote.split())
        excerpt = ("…" if start else "") + quote + ("…" if stop < len(verse["text"]) else "")
        picks.append((order[key], start, stop, verse["address"], excerpt))
    require(words <= 25, "첫 화면의 공식 본문 발췌를 합계 25어절 이내로 줄여 주세요.")
    return [(address, excerpt) for _, _, _, address, excerpt in sorted(picks)]


def render_files(passage, manuscript):
    sources, claims, excerpt = validate(passage, manuscript)
    title = manuscript["title"]
    opening = manuscript["opening"]
    md = [f"# {md_text(title)}", "", f"**{md_text(passage['reference'])} · {md_text(passage['editionName'])}**", ""]
    lines = [f'<header><p class="reference">{esc(passage["reference"])} · {esc(passage["editionName"])}</p>',
             f'<h1>{esc(title)}</h1></header><section class="passage" aria-label="성경 본문">']
    for address, text in excerpt:
        md.append(f"> **{md_text(address)}** {md_text(text)}")
        lines.append(f'<p><span class="verse-label">{esc(address)}</span> {esc(text)}</p>')
    designation = ATTRIBUTIONS[passage["edition"]]
    if excerpt:
        md.extend(["", designation, ""])
        lines.append(f'<p class="credit">{esc(designation)}</p>')
    official = dict.fromkeys(unit["url"] for unit in passage["verses"])
    for i, link in enumerate(official, 1):
        label = "공식 본문 열기" if len(official) == 1 else f"공식 본문 열기 ({i})"
        md.append(f"[{label}](<{link}>)")
        lines.append(f'<p class="credit"><a href="{esc(link)}">{label}</a></p>')
    lines.append("</section>")

    md.extend(["", "## " + md_text(opening["question"]), ""])
    lines.append(f'<section class="opening"><h2>{esc(opening["question"])}</h2>')
    visible = []
    citation_numbers = {}

    def append_claims(ids):
        for key in ids:
            claim = claims[key]
            visible.append(key)
            refs = [(citation_numbers.setdefault(ref, len(citation_numbers) + 1), sources[ref])
                    for ref in claim["sourceIds"]]
            refs_md = " ".join(f"[{number}](<{item['url']}>)" for number, item in refs)
            refs_html = " ".join(f'<a href="{esc(item["url"])}" title="{esc(source_label(item))}" '
                                 f'aria-label="{esc(source_label(item))}">[{number}]</a>' for number, item in refs)
            md.extend([md_text(claim["text"]) + f"  \n{refs_md}", ""])
            lines.append(f'<div class="evidence"><p data-claim="{key}">{esc(claim["text"])}</p><p class="credit">{refs_html}</p></div>')

    append_claims(opening["claimIds"])
    lines.append("</section>")
    for route in manuscript.get("routes", []):
        question = route["question"]
        md.extend([f"### {md_text(question)}", ""])
        lines.append(f'<details><summary>{esc(question)}</summary><div class="details-body">')
        append_claims(route["claimIds"])
        lines.append("</div></details>")

    for tradition, label in (("catholic", "가톨릭에서는 어떻게 읽나"), ("protestant", "개신교에서는 어떻게 읽나")):
        md.extend([f"## {label}", ""])
        lines.append(f'<details class="tradition"><summary>{label}</summary><div class="details-body">')
        for entry in manuscript["views"][tradition]:
            md.extend([f"### {md_text(entry['tradition'])}", ""])
            lines.append(f"<h3>{esc(entry['tradition'])}</h3>")
            if entry.get("note"):
                md.extend([md_text(entry["note"]), ""])
                lines.append(f"<p>{esc(entry['note'])}</p>")
            append_claims(entry["claimIds"])
        lines.append("</div></details>")

    md.extend(["## 출처", ""])
    lines.append('<footer><h2>출처</h2><ul>')
    for ref in sources:
        citation_numbers.setdefault(ref, len(citation_numbers) + 1)
    for ref, number in citation_numbers.items():
        item = sources[ref]
        label = f"[{number}] {source_label(item)}"
        md.append(f"- [{md_text(label)}](<{item['url']}>)")
        lines.append(f'<li><a href="{esc(item["url"])}">{esc(label)}</a></li>')
    lines.append("</ul></footer>")

    css = (HERE / "assets" / "reader.css").read_text(encoding="utf-8")
    body = "\n".join(lines)
    web = (f'<!doctype html>\n<html lang="ko"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>{esc(title)}</title><style>\n{css}</style></head><body><main>\n{body}\n</main></body></html>\n')
    for key in visible:
        require(md_text(claims[key]["text"]) in "\n".join(md) and
                f'data-claim="{key}">{esc(claims[key]["text"])}</p>' in web,
                f"두 출력에서 문장이 달라졌습니다. {key}")
    return {"guide.md": "\n".join(md).rstrip() + "\n", "guide.html": web}
