"""Check the colors of the sermon screen: contrast, stray colors in the stylesheet, and the table in design.md.

  python scripts/design.py check    exit 0 when every rule holds
  python scripts/design.py table    print the color table to paste into references/design.md
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = ROOT / "assets" / "message.tokens.json"
STYLES = ROOT / "assets" / "message.css"
SPEC = ROOT / "references" / "design.md"
# (글자, 바탕, 최소 명암비). 본문 글은 7, 작은 글과 단추는 4.5, 글이 아닌 표시는 3.
PAIRS = [
    ("ink", "paper", 7), ("ink", "surface", 7), ("soft", "paper", 4.5), ("soft", "surface", 4.5),
    ("accent", "paper", 4.5), ("accent", "surface", 4.5), ("link", "paper", 4.5), ("link", "surface", 4.5),
    ("on-solid", "solid", 4.5), ("tag-ink", "tag", 4.5), ("bar-ink", "bar", 7), ("bar-soft", "bar", 4.5),
    ("on-mark", "mark", 4.5), ("mark", "bar", 3), ("focus", "paper", 3),
]
NAMES = {
    "paper": "바탕", "surface": "한 단 올린 면(본문 인용, 낱말 풀이, 접힌 표)", "ink": "글", "soft": "작은 글(출처, 안내)",
    "line": "선", "accent": "강조 글(머리표, 선언, 절 번호)", "link": "이음 글", "solid": "채운 단추", "on-solid": "채운 단추의 글",
    "tag": "꼬리표 바탕", "tag-ink": "꼬리표 글", "bar": "띠와 기둥의 바탕", "bar-ink": "띠의 글", "bar-soft": "띠의 작은 글",
    "bar-line": "띠의 선", "mark": "진행 표시와 지금 있는 자리", "on-mark": "지금 있는 자리의 글", "focus": "글쇠로 고른 자리의 테두리",
}


def luminance(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(first, second):
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def table(tokens):
    lines = ["| 이름 | 쓰는 곳 | 밝은 화면 | 어두운 화면 |", "|---|---|---|---|"]
    for name, use in NAMES.items():
        lines.append(f"| `{name}` | {use} | `{tokens['light']['colors'][name]}` | `{tokens['dark']['colors'][name]}` |")
    return "\n".join(lines)


def check():
    tokens = json.loads(TOKENS.read_text(encoding="utf-8"))
    problems = []
    for mode in ("light", "dark"):
        colors = tokens[mode]["colors"]
        for name in NAMES:
            if not re.fullmatch(r"#[0-9A-Fa-f]{6}", colors.get(name, "")):
                problems.append(f"{mode}: {name} 값이 없거나 #RRGGBB 꼴이 아닙니다.")
        if set(colors) - set(NAMES):
            problems.append(f"{mode}: 약속에 없는 이름 {sorted(set(colors) - set(NAMES))}")
        if problems:
            continue
        for text, ground, least in PAIRS:
            ratio = contrast(colors[text], colors[ground])
            if ratio < least:
                problems.append(f"{mode}: {text} {colors[text]} / {ground} {colors[ground]} 명암비 {ratio:.2f} (최소 {least})")
    styles = STYLES.read_text(encoding="utf-8")
    screen = styles.split("@media print", 1)[0]
    stray = sorted(set(re.findall(r"#[0-9A-Fa-f]{3,8}\b", screen)))
    if stray:
        problems.append(f"message.css에 색 이름 없이 쓴 색이 있습니다: {stray}")
    unknown = sorted(set(re.findall(r"var\(--([a-z-]+)\)", styles)) - set(NAMES) - {"sans", "serif", "rail", "column", "radius"})
    if unknown:
        problems.append(f"message.css가 약속에 없는 이름을 씁니다: {unknown}")
    spec = SPEC.read_text(encoding="utf-8") if SPEC.exists() else ""
    if table(tokens) not in spec:
        problems.append("references/design.md의 색 표가 message.tokens.json과 다릅니다. python scripts/design.py table의 결과로 바꾸십시오.")
    for mode in ("light", "dark"):
        if tokens[mode]["from"]["id"] not in spec:
            problems.append(f"design.md에 {mode} 팔레트의 출처({tokens[mode]['from']['id']})가 없습니다.")
    return problems


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "check"
    if command == "table":
        print(table(json.loads(TOKENS.read_text(encoding="utf-8"))))
        return 0
    problems = check()
    print(json.dumps({"status": "ok" if not problems else "blocked", "problems": problems}, ensure_ascii=False, indent=2))
    return 0 if not problems else 2


if __name__ == "__main__":
    sys.exit(main())
