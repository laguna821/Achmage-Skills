"""Validate a connected BNOC article and write equivalent Markdown and HTML."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from corpora import CORPORA, corpus_location
from parallels import ENGLISH
from passages import ATTRIBUTIONS, CBCK, EDITIONS, GAE, text_sha256
from render import (HERE, check_passage, check_views, esc, md_text, passage_excerpt,
                    require, source_label, string, url_is_source, validate_claims)
from usage import normalize

SECTIONS = ("comparison", "context", "cross_reading", "usage", "tradition",
            "orthodoxy", "orthopraxy", "application", "reread")
PHASES = {"orthodoxy": "정론", "orthopraxy": "정행", "application": "현대 적용"}
NAV = {"comparison": "번역 비교", "cross_reading": "교차 읽기", **PHASES}
LANGS = {"ko": "한국어", "en": "영어", "grc": "그리스어", "he": "히브리어",
         "arc": "아람어", "he-arc": "히브리어·아람어"}
EDITION_NAMES = {**EDITIONS, **{code: info[1] for code, info in ENGLISH.items()},
                 "SBLGNT": "SBLGNT", "WLC": "WLC · Open Scriptures Hebrew Bible", "LXX": "Brenton 그리스어 칠십인역"}
RELATION_NAMES = {
    "context": "문맥", "parallel": "평행 본문", "direct_quotation": "직접 인용",
    "possible_allusion": "가능한 암시", "verbal_echo": "어구의 유사성", "thematic": "주제 연결",
    "usage": "다른 용례", "reception": "교회의 독법",
}
CREDITS = {
    "SBLGNT": ("SBLGNT 배포 조건 · CC BY 4.0", "https://sblgnt.com/license/"),
    "WLC": ("OSHB 배포 조건 · CC BY 4.0", "https://github.com/openscriptures/morphhb/blob/master/LICENSE.md"),
    GAE: ("개역개정 출처 안내", "https://bible.bskorea.or.kr/copyright_notice"),
    CBCK: ("주교회의 성경 출처 안내", "https://bible.cbck.or.kr/"),
}
ORIGINAL_URLS = {"SBLGNT": "github.com", "WLC": "github.com", "LXX": "ebible.org"}
ADDRESS_RE = re.compile(r"[A-Z0-9]{3}\.\d+\.\d+")
SHA_RE = re.compile(r"[a-f0-9]{64}")


def verse_source_id(verse_id):
    return "v_" + re.sub(r"[^A-Za-z0-9_]", "_", verse_id)


def usage_key(corpus, lemma):
    require(corpus in CORPORA and string(lemma), "용례 결과의 코퍼스와 기본형을 확인하세요.")
    return f"{corpus}:{normalize(lemma, corpus)}"


def entry_report_key(entry):
    corpus, _, lemma = entry.get("report", "").partition(":")
    return usage_key(corpus, lemma)


def check_parallel(passage):
    require(passage.get("schemaVersion") == 2, "세 판본을 조회한 본문 파일이 필요합니다.")
    base_units = {unit["id"]: unit for unit in passage["verses"]}
    by_base = {key: {} for key in base_units}
    for item in passage.get("parallelText", []):
        base_id, role = item.get("baseId"), item.get("role")
        require(base_id in by_base and role in {"english", "original"} and role not in by_base[base_id],
                "대조 판본의 기준 절 또는 역할이 잘못되었습니다.")
        require(string(item.get("edition")), "대조 판본 이름이 필요합니다.")
        by_base[base_id][role] = item
        if item.get("status") == "unavailable":
            require(string(item.get("reason")), "대조할 수 없는 판본의 이유를 기록하세요.")
            continue
        edition = item["edition"]
        ref = item.get("id", "").split(":", 1)
        expected_host = "ebible.org" if edition in ENGLISH else ORIGINAL_URLS.get(edition)
        require(item.get("status") == "verified" and item.get("language") in LANGS and
                (edition in ENGLISH) == (role == "english") and len(ref) == 2 and
                ref[0] == edition and ADDRESS_RE.fullmatch(ref[1]) and
                ref[1].split(".")[0] == base_id.split(":", 1)[1].split(".")[0] and
                all(string(item.get(key)) for key in ("address", "url", "text", "credit", "basis")) and
                url_is_source(item["url"]) and urlsplit(item["url"]).hostname == expected_host and
                SHA_RE.fullmatch(item.get("pageSha256", "")) and
                item.get("textSha256") == text_sha256(item["text"]),
                f"대조 판본의 본문·출처·대응 여부를 확인하세요. {base_id} {edition}")
        require(base_units[base_id]["status"] == "text", "합절·생략절에는 동일 번호만으로 역본을 짝지을 수 없습니다.")
    require(all(set(items) == {"english", "original"} for items in by_base.values()),
            "모든 기준 절에 영어와 원어의 확인 상태가 필요합니다.")
    return by_base


def register_verses(passage, packets):
    units = {}
    for packet in [passage, *packets]:
        check_passage(packet)
        fields = [*packet["verses"]]
        if packet.get("schemaVersion") == 2:
            check_parallel(packet)
            fields.extend(item for item in packet["parallelText"] if item["status"] == "verified")
        for item in fields:
            previous = units.get(item["id"])
            require(previous is None or (previous["text"] == item["text"] and previous["url"] == item["url"]),
                    f"같은 판본과 절에 두 다른 본문이 있습니다. {item['id']}")
            units[item["id"]] = item
    return units


def registered_report(report):
    corpus = report.get("corpusId")
    require(report.get("schemaVersion") == 2 and corpus in CORPORA and string(report.get("lemma")),
            "usage.py에서 생성한 용례 결과를 사용하세요.")
    info = CORPORA[corpus]
    books = report.get("books", [])
    require(report.get("revision") == info["revision"] and report.get("url") == info["url"]
            and report.get("corpus") == info["name"] and len(books) == len(info["codes"]),
            "검색한 원전의 판본과 범위를 확인하세요.")
    hits = []
    for code, book in zip(info["codes"], books):
        name, _, _ = corpus_location(corpus, code)
        require(book.get("file") == name and SHA_RE.fullmatch(book.get("sha256", "")) and
                isinstance(book.get("hits"), list) and
                all(isinstance(item, str) and ADDRESS_RE.fullmatch(item) and item.startswith(code + ".")
                    for item in book["hits"]),
                f"검색한 책과 일치 장절을 확인하세요. {code}")
        hits.extend(book["hits"])
    matches = list(dict.fromkeys(hits))
    require(report.get("matches") == matches and report.get("verseCount") == len(matches)
            and report.get("tokens") == len(hits), "검색 결과의 출현 횟수와 해당 절 수가 일치해야 합니다.")
    return usage_key(corpus, report["lemma"])


def evidence_unit(item, units):
    key = item.get("verseId")
    require(key in units, f"발췌할 절을 본문 또는 --evidence 입력에 포함하세요. {key}")
    unit = units[key]
    quote, summary = item.get("quote"), item.get("summary")
    if quote is not None:
        require(summary is None and string(quote) and quote == quote.strip() and quote in unit["text"],
                f"실제 절에서 연속한 표현을 정확히 옮기세요. {key}")
        return unit, quote, False
    require(string(summary), f"비교 대상으로 가져온 절의 문구나 요약이 필요합니다. {key}")
    return unit, summary, True


def validate_article(passage, manuscript, evidence, usage):
    units = register_verses(passage, evidence)
    parallels = check_parallel(passage)
    original_ids = {item["id"] for unit in parallels.values() for item in unit.values() if item["status"] == "verified"}
    main_ids = set(parallels) | original_ids
    base_ids = {item["id"].split(":", 1)[1] for item in passage["verses"]}
    groups = {key: key for key in parallels}
    groups.update({item["id"]: key for key, rows in parallels.items() for item in rows.values()
                   if item["status"] == "verified"})

    reports = {}
    for report in usage:
        key = registered_report(report)
        require(key not in reports, "같은 판본과 단어의 검색 결과가 중복됩니다.")
        reports[key] = report

    def scripture_source(unit):
        edition = unit["edition"]
        return {"kind": "scripture" if edition in set(EDITIONS) | set(ENGLISH) else "original",
                "title": EDITION_NAMES[edition], "locator": unit["address"], "url": unit["url"],
                "observation": "판본의 장절에서 확인한 본문"}

    auto_sources = {verse_source_id(key): scripture_source(unit) for key, unit in units.items()}
    sources, claims = validate_claims(passage, manuscript, auto_sources)
    collected = set()

    def claim_group(group, label, optional=False):
        ids = group.get("claimIds", [])
        require(isinstance(ids, list) and (optional or ids) and len(ids) == len(set(ids)) and
                set(ids) <= claims.keys() and not collected.intersection(ids),
                f"해당 문단에서 한 번만 사용할 출처 있는 문장을 연결하세요. {label}")
        collected.update(ids)
        return ids

    opening = manuscript["opening"]
    require(string(opening.get("question")), "첫 질문을 쓰세요.")
    first = claim_group(opening, "opening")
    require(any(claims[key]["certainty"] in {"explicit", "supported"} for key in first), "첫 답의 본문 근거가 필요합니다.")
    passage_excerpt(passage["verses"], opening.get("evidence"))
    summaries = opening.get("primarySummaries", {})
    require(isinstance(summaries, dict) and set(summaries) <= parallels.keys() and all(string(summary) for summary in summaries.values()),
            "한국어 요약에는 이 본문의 절 ID를 쓰세요.")

    sections = manuscript.get("sections", [])
    require(tuple(section.get("kind") for section in sections) == SECTIONS, "번역·문맥·교차·용례·전통·세 해설·다시 읽기를 순서대로 쓰세요.")
    used_reports = set()
    def check_refs(rows, required=True):
        require(isinstance(rows, list), "발췌와 풀이는 한 절이라도 절 객체 배열로 쓰세요.")
        require(rows or not required, "독자가 바로 읽을 수 있는 절 문구나 요약을 붙이세요.")
        for item in rows:
            evidence_unit(item, units)

    for section in sections:
        kind = section["kind"]
        require(string(section.get("title")), f"읽을 문단의 제목이 필요합니다. {kind}")
        ids = claim_group(section, kind, optional=kind in {"cross_reading", "tradition"})
        if kind == "comparison":
            pairs = section.get("correspondences", [])
            require(isinstance(pairs, list) and pairs, "같은 절에서 대응하는 표현을 제시하세요.")
            for pair in pairs:
                require(string(pair.get("label")), "비교하는 표현이 무엇인지 이름을 붙이세요.")
                rows = pair.get("excerpts", [])
                check_refs(rows)
                require(all(item["verseId"] in main_ids and
                            ("quote" in item or item["verseId"] in summaries) for item in rows),
                        "번역 비교에는 해당 판본의 표현이나 첫 화면에서 풀이로 표시한 한국어 구절을 쓰세요.")
                corresponding = {groups[item["verseId"]] for item in rows}
                distinct = {item["verseId"] for item in rows}
                require(len(corresponding) == 1, "같은 기준 절에 속한 판본끼리 나란히 놓으세요.")
                candidates = parallels[next(iter(corresponding))]
                possible = {key for key in ("english", "original") if candidates[key]["status"] == "verified"}
                displayed = {units[key].get("role", "primary") for key in distinct}
                require("primary" in displayed and possible <= displayed,
                        "한국어 본문과 확인된 영어·원어 표현을 함께 제시하세요.")
        elif kind == "context":
            check_refs(section.get("evidence", []))
        elif kind == "cross_reading":
            reads = section.get("reads", [])
            require(isinstance(reads, list) and (reads or string(section.get("note"))),
                    "교차 본문이나 연결을 확인하지 못한 이유를 적으세요.")
            for read in reads:
                require(string(read.get("title")), "교차 읽기를 이어갈 질문이나 제목을 쓰세요.")
                here, there = read.get("here", []), read.get("there", [])
                check_refs(here)
                check_refs(there)
                require(all(item["verseId"] in main_ids for item in here) and
                        all(item["verseId"].split(":", 1)[1] not in base_ids and item["verseId"] not in main_ids
                            for item in there), "교차 읽기에는 다른 성경 대목이 필요합니다.")
                relations = [claims[key]["relation"] for key in claim_group(read, "cross_reading") if "relation" in claims[key]]
                require(len(relations) == 1, "각 교차 읽기에 유형과 이유가 있는 관계 주장 하나를 연결하세요.")
        elif kind == "usage":
            entries = section.get("entries", [])
            require(isinstance(entries, list) and (entries or string(section.get("note"))),
                    "실제로 센 원어 용례나 확인하지 못한 이유를 기록하세요.")
            for entry in entries:
                key = entry_report_key(entry)
                require(key in reports and key not in used_reports, f"용례 검색 파일을 --usage에 포함하세요. {key}")
                used_reports.add(key)
                examples = entry.get("examples", [])
                check_refs(examples, required=bool(reports[key]["matches"]))
                require(all(item["verseId"].split(":", 1)[1] in reports[key]["matches"] for item in examples),
                        "예시는 해당 판본의 검색 결과와 같은 장절이어야 합니다.")
        elif kind == "tradition":
            check_views(manuscript["views"], sources, claims, claim_group, newer=True)
        elif kind == "application":
            require(any(claims[key]["kind"] == "application" for key in ids), "현대 적용의 구체적 상황과 선택을 쓰세요.")

    require(collected == claims.keys() and used_reports == reports.keys(), "모든 주장과 검색 결과의 독자 위치를 연결하세요.")
    return units, parallels, reports, sources, claims


class Article:
    """Append paired reader elements to two plain, offline documents."""

    def __init__(self, units, sources, claims):
        self.units, self.sources, self.claims = units, sources, claims
        self.md, self.html = [], []
        self.citations = {}
        self.shown_sources = set()

    def title(self, text, level, anchor=None):
        self.md.extend(["#" * level + " " + md_text(text), ""])
        handle = f' id="{anchor}"' if anchor else ""
        self.html.append(f"<h{level}{handle}>{esc(text)}</h{level}>")

    def paragraph(self, text, refs=(), claim=None):
        label = f' data-claim="{claim}"' if claim is not None else ""
        self.md.extend([md_text(text), ""])
        self.html.append(f"<p{label}>{esc(text)}</p>")
        if refs:
            links = []
            for ref in refs:
                number = self.citations.setdefault(ref, len(self.citations) + 1)
                source = self.sources[ref]
                links.append((f"[{number}]", source["url"], source_label(source)))
            self.links(links)

    def links(self, links):
        self.md.extend([" · ".join(f"[{md_text(label)}](<{url}>)" for label, url, _ in links), ""])
        self.html.append('<p class="source-links">' + " · ".join(
            f'<a href="{esc(url)}" aria-label="{esc(label if not title else title)}">{esc(label)}</a>'
            for label, url, title in links) + "</p>")

    def quoted(self, unit, text, summary=False):
        edition = unit["edition"]
        lang = unit.get("language", "ko")
        name = EDITION_NAMES[edition]
        label = f"{name} · {unit['address']}" + (" · 풀이" if summary else "")
        self.shown_sources.add(edition)
        self.md.extend([f"> **{md_text(label)}**", f"> {md_text(text)}",
                        f"> [판본 본문](<{unit['url']}>)", ""])
        direction = ' dir="rtl"' if lang in {"he", "arc", "he-arc"} and not summary else ""
        kind = "p" if summary else "blockquote"
        language = "ko" if summary else "he" if lang == "he-arc" else lang
        self.html.append(f'<div class="quotation" data-verse="{esc(unit["id"])}"><p class="verse-label">'
                         f'<a href="{esc(unit["url"])}">{esc(label)}</a></p>'
                         f'<{kind} lang="{language}"{direction}>{esc(text)}</{kind}></div>')

    def excerpts(self, rows):
        for row in rows:
            self.quoted(*evidence_unit(row, self.units))

    def paragraphs(self, group):
        for key in group.get("claimIds", []):
            claim = self.claims[key]
            self.paragraph(claim["text"], claim["sourceIds"], claim=key)

    def credits(self):
        for edition in sorted(self.shown_sources):
            sample = next(unit for unit in self.units.values() if unit["edition"] == edition)
            self.paragraph(ATTRIBUTIONS.get(edition) or sample["credit"])
            if edition in CREDITS:
                label, url = CREDITS[edition]
                self.links([(label, url, None)])

    def bibliography(self):
        self.title("출처", 2, "sources")
        self.html.append("<ol>")
        for ref, number in self.citations.items():
            source = self.sources[ref]
            self.md.append(f"{number}. [{md_text(source_label(source))}](<{source['url']}>)")
            self.html.append(f'<li><a href="{esc(source["url"])}">{esc(source_label(source))}</a></li>')
        self.html.append("</ol>")


def add_passage(page, passage, opening, parallels):
    base = passage["verses"]
    summaries = opening.get("primarySummaries", {})
    short = passage_excerpt(base, opening["evidence"])
    excerpts = {address: text for address, text in reversed(short)}
    paragraphs = sum(len(unit["text"].split()) for unit in base if unit["id"] not in summaries)
    quote_whole = paragraphs <= 25
    page.html.append('<section class="parallel" id="passage" aria-label="세 판본 본문">')
    page.title("세 판본으로 읽기", 2)
    for unit in base:
        key = unit["id"]
        page.html.append('<div class="translation-group">')
        if key in summaries:
            page.quoted(unit, summaries[key], summary=True)
        elif quote_whole:
            page.quoted(unit, unit["text"])
        elif unit["address"] in excerpts:
            page.quoted(unit, excerpts[unit["address"]])
        else:
            page.links([("한국어 전체 절", unit["url"], unit["address"])])
        for parallel in parallels[key].values():
            if parallel["status"] == "verified":
                page.quoted(parallel, parallel["text"])
            else:
                page.paragraph(f"{parallel['edition']} · {parallel['reason']}")
        page.html.append("</div>")
    page.html.append("</section>")


def add_usage(page, section, reports):
    if section.get("note"):
        page.paragraph(section["note"])
    for entry in section.get("entries", []):
        report = reports[entry_report_key(entry)]
        tag = "기본형" if report["corpusId"] == "morphgnt" else "OSHB 어휘 번호"
        page.paragraph(f"{report['corpus']}에서 {tag} {report['lemma']} · {report['tokens']}회 · {report['verseCount']}절")
        page.excerpts(entry["examples"])
        page.md.extend(["**검색한 판본과 전체 결과**", ""])
        page.html.append("<details><summary>검색한 판본과 전체 결과</summary>")
        page.paragraph(", ".join(report["matches"]) or "검색 결과 0건")
        page.links([("코퍼스 원본", report["url"], None)])
        page.html.append("</details>")


def render_article(passage, manuscript, evidence=(), usage=()):
    units, parallels, reports, sources, claims = validate_article(passage, manuscript, evidence, usage)
    page = Article(units, sources, claims)
    page.html.append('<header class="mast">')
    page.paragraph(passage["reference"])
    page.title(manuscript["title"], 1)
    page.html.append("</header>")
    add_passage(page, passage, manuscript["opening"], parallels)

    nav = "".join(f'<a href="#{key}">{label}</a>' for key, label in NAV.items())
    page.html.append(f'<nav aria-label="읽기 목차">{nav}</nav>')
    page.title(manuscript["opening"]["question"], 2, "opening")
    page.paragraphs(manuscript["opening"])
    for section in manuscript["sections"]:
        kind = section["kind"]
        page.html.append(f'<section class="chapter" data-stage="{kind}">')
        prefix = PHASES[kind] + " · " if kind in PHASES else ""
        page.title(prefix + section["title"], 2, kind)
        if kind == "comparison":
            for pair in section["correspondences"]:
                page.title(pair["label"], 3)
                page.html.append('<div class="translation-group terms">')
                page.excerpts(pair["excerpts"])
                page.html.append("</div>")
        elif kind == "context":
            page.excerpts(section["evidence"])
        elif kind == "cross_reading":
            if section.get("note"):
                page.paragraph(section["note"])
            for read in section.get("reads", []):
                claim = next(claims[key] for key in read["claimIds"] if "relation" in claims[key])
                relation = claim["relation"]
                page.title(read["title"], 3)
                page.paragraph(RELATION_NAMES[relation["type"]])
                page.html.append('<div class="translation-group">')
                page.excerpts(read["here"])
                page.excerpts(read["there"])
                page.html.append("</div>")
                page.paragraphs(read)
        elif kind == "usage":
            add_usage(page, section, reports)
        elif kind == "tradition":
            for tradition in ("catholic", "protestant"):
                for entry in manuscript["views"][tradition]:
                    page.title(entry["tradition"], 3)
                    page.paragraph(entry["note"])
                    page.paragraphs(entry)
        page.paragraphs(section)
        page.html.append("</section>")

    page.html.append("<footer>")
    page.title("본문 표기와 판본", 2, "editions")
    page.credits()
    page.bibliography()
    page.html.append("</footer>")
    css = (HERE / "assets" / "article.css").read_text(encoding="utf-8")
    web = (f'<!doctype html>\n<html lang="ko"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>{esc(manuscript["title"])}</title><style>\n{css}</style></head><body><main>\n'
           + "\n".join(page.html) + "\n</main></body></html>\n")
    markdown = "\n".join(page.md).rstrip() + "\n"
    for key, claim in claims.items():
        require(markdown.count(md_text(claim["text"])) >= 1 and
                web.count(f'data-claim="{key}">{esc(claim["text"])}</p>') == 1,
                f"해설 표현이 두 출력에 있어야 합니다. {key}")
    return {"guide.md": markdown, "guide.html": web}
