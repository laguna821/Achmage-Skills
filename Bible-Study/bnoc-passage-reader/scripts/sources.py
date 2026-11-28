"""이야기 재료의 출처를 다시 연다: 준비서 materials의 source.url이 열리고, 그 페이지에 source.quote가 있는가.

  python -X utf8 scripts/sources.py verify --brief brief.json [--out sources-receipt.json]

재료마다 결과는 셋 가운데 하나다.
  확인함     주소가 열렸고 그 문장이 페이지에 있다
  문장 없음  주소는 열렸는데 그 문장이 없다. 원고가 그 페이지에 없는 것을 말하고 있지 않은지 본다
  열지 못함  상태 코드나 오류로 열리지 않았다. 사람을 막는 사이트가 있으니 실패가 아니다. 검토자가 브라우저로 직접 열어 본다
문장은 글자만 남기고 견준다. 태그, 띄어쓰기, 따옴표 꼴, 대소문자의 차이는 보지 않는다. 표준 라이브러리만 쓴다.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path

AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
         "Chrome/126.0 Safari/537.36")
TIMEOUT = 20
FOUND, MISSING, CLOSED = "확인함", "문장 없음", "열지 못함"


def letters(text: str) -> str:
    """글자만 남긴다(한글, 로마자, 숫자, 그 밖의 문자). 공백, 문장 부호, 따옴표 꼴은 지운다."""
    return "".join(ch for ch in text.casefold() if ch.isalnum())


def page_text(raw: bytes, charset: str | None) -> str:
    """HTML에서 글자만: 스크립트와 스타일을 빼고 태그를 지운 뒤 엔티티를 푼다."""
    for name in (charset, "utf-8", "cp949", "latin-1"):
        if not name:
            continue
        try:
            text = raw.decode(name)
            break
        except (LookupError, UnicodeDecodeError):
            continue
    text = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1\s*>", " ", text)
    text = re.sub(r"(?s)<!--.*?-->", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return html.unescape(text)


def fetch(url: str) -> tuple[str | None, str]:
    """(본문 글, 알림). 열지 못하면 본문은 None이다. urllib은 리다이렉트를 따라간다."""
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
                                                   "Accept-Language": "ko,en;q=0.8"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            raw = response.read()
            final = response.geturl()
            return page_text(raw, response.headers.get_content_charset()), (f"{final}로 넘어가 열었습니다." if final != url else "")
    except urllib.error.HTTPError as error:
        return None, f"상태 코드 {error.code}"
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, ValueError) as error:
        return None, f"{type(error).__name__}: {getattr(error, 'reason', error)}"


def online() -> bool:
    for host in ("www.google.com", "www.wikipedia.org"):
        try:
            socket.getaddrinfo(host, 443)
            return True
        except OSError:
            continue
    return False


def verify(brief: dict) -> dict:
    results = []
    for item in brief.get("materials", []) or []:
        if not isinstance(item, dict) or item.get("kind") == "witness":
            continue                                    # 현장의 이야기는 열어 볼 주소가 없다
        source = item.get("source") if isinstance(item.get("source"), dict) else {}
        url, quote = source.get("url", ""), source.get("quote", "")
        entry = {"material": item.get("id"), "title": item.get("title"), "url": url, "quote": quote}
        if not str(url).startswith("http"):
            entry.update(status=CLOSED, note="source.url이 없거나 http로 시작하지 않습니다.")
        elif not quote:
            entry.update(status=CLOSED, note="source.quote가 없어 무엇을 찾을지 모릅니다. 그 페이지의 문장 한 줄을 글자 그대로 적으세요.")
        else:
            text, note = fetch(url)
            if text is None:
                entry.update(status=CLOSED, note=f"{note}. 사람을 막는 사이트일 수 있습니다. 검토자가 브라우저로 직접 열어 그 문장을 찾아봅니다.")
            elif letters(quote) and letters(quote) in letters(text):
                entry.update(status=FOUND, note=note)
            else:
                entry.update(status=MISSING, note=(note + " " if note else "") + "페이지는 열렸는데 그 문장이 없습니다. 문장을 글자 그대로 옮겼는지, "
                             "글이 스크립트로 나중에 그려지는 페이지인지 브라우저로 열어 보고, 원고가 그 페이지에 없는 것을 말하지 않는지 봅니다.")
        results.append(entry)
    counts = {status: sum(entry["status"] == status for entry in results) for status in (FOUND, MISSING, CLOSED)}
    return {"status": "ok" if not counts[MISSING] else "check", "counts": counts, "materials": results,
            "next": "열지 못함은 실패가 아닙니다. 검토자가 브라우저로 직접 열어 확인하고 검수 기록의 sources에 적습니다." if counts[CLOSED] else ""}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["verify"])
    parser.add_argument("--brief", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    brief = json.loads(args.brief.read_text(encoding="utf-8-sig"))
    if not online():
        report = {"status": "offline", "message": "인터넷에 닿지 못해 출처를 열지 못했습니다. 인터넷이 되는 곳에서 다시 돌리거나, 검토자가 브라우저로 주소를 하나씩 열어 확인하십시오."}
    else:
        report = verify(brief)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    print(text)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
