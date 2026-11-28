## Bible-Study: BNOC 성경 읽기 (1.2.0)

성경 장절 하나를 받아 그 절이 속한 단락을 연구하고, 그 연구를 한 편의 설교 글로 건네는 스킬입니다. 결과물은 셋입니다. 처음부터 끝까지 읽는 Markdown 원고(`message.md`), 휴대폰에서 한 장씩 넘기며 읽는 HTML 화면(`reading.html`), 그리고 그 화면을 카카오톡으로 나눌 때 쓰는 나눔 세트입니다.

읽는 사람은 첫 화면에서 주제 한 문장을 듣고 마지막 화면까지 그 주제를 따라갑니다. 그 사이에 낱말을 눌러 원어를 보고, 앞뒤 절과 다른 성경을 펴 보고, 처음 이 말을 들은 사람들의 자리를 보고, 가톨릭, 장로교, 루터교, 감리교가 함께 고백해 온 것을 듣고, 같은 절을 다시 읽은 뒤 이야기와 물음과 권면을 받습니다.

## 지키는 두 가지

- 본문이 말하지 않는 것을 본문의 말처럼 하지 않습니다. 본문 인물의 속마음, 하나님과 예수님의 말, 본문에 없는 조건과 심판을 지어내지 않습니다.
- 이야기는 지어내지 않고 찾아옵니다. 웹 검색으로 찾고, 출처를 직접 열어 확인한 것만 씁니다. 찾지 못한 자리는 비웁니다.

검사기(`scripts/message.py check`)가 이 두 가지를 기계로 볼 수 있는 만큼 봅니다. 출처 없는 이야기, 준비서와 다른 선언, 본문에 없는 조건, 지어낸 하나님의 말, 본문 속 사람의 명령을 하나님의 명령으로 바꾼 것, 뜻 없는 글자 묶음 들을 막습니다. 그리고 쓴 사람이 아닌 검토자가 읽고 도장(`seal`)을 찍지 않으면 화면을 만들지 않습니다.

## 나눔 세트

화면을 만들면(`message.py render`) 같은 폴더에 나눔 세트가 함께 나옵니다. 화면 주소를 카카오톡이나 다른 메신저에 붙였을 때 썸네일과 제목이 미리보기로 뜨게 하는 것들입니다.

| 나오는 것 | 내용 |
| --- | --- |
| `reading.html` 머리의 미리보기 태그 | 제목(원고의 제목과 장절), 설명(주제 한 문장), 사이트 이름, 썸네일 주소와 크기, 트위터 카드, 아이콘 |
| `og.png` | 1200×630 썸네일. 본문마다 만들지 않고, 펼친 성경과 십자가를 그린 "Achmage BNOC" 그림 하나를 늘 씁니다. 장절이나 제목 글자는 그림에 넣지 않습니다 |
| `apple-touch-icon.png`, `favicon.svg` | 휴대폰 홈 화면과 브라우저 탭의 아이콘 |
| `share.json` | 제목, 설명, 주소, 썸네일 주소의 기록 |

미리보기의 썸네일은 인터넷의 정해진 주소에서 불러옵니다. 기본 주소는 이 저장소의 GitHub Pages에 올린 그림입니다(`assets/share/share.json`의 `ogImageUrl`). 다른 곳에 올려 두고 쓰려면 이 값을 바꿉니다.

화면을 올릴 주소를 알면 `render`에 `--url https://…/reading.html`을 붙입니다. 나중에 정해지면 이렇게 주소만 찍습니다. 본문은 건드리지 않습니다.

```bash
python -X utf8 scripts/message.py share --html OUT/reading.html --url https://example.com/reading.html
```

웹에 올릴 때는 `reading.html`, `og.png`, `apple-touch-icon.png`, `favicon.svg`를 같은 폴더에 함께 올립니다. 미리보기가 예전 것으로 뜨면 카카오 공유 디버거에서 캐시를 지웁니다. 실제 카카오톡 대화창에서 미리보기가 뜨는 것은 아직 확인하지 않았습니다. 태그와 파일이 맞게 나오는 것까지 확인했습니다.

## 어느 CLI에서나

특정 모델이나 도구에 매이지 않게 썼습니다. Claude Code, Codex, Gemini CLI 어디서든 스킬을 실행한 그 모델이 처음부터 끝까지 합니다. 스킬 문서는 도구 이름 대신 "지금 쓰는 도구의 웹 검색과 페이지 열기"라고 적습니다. 검토자는 기본으로 같은 모델의 새 대화입니다(하위 작업자를 부를 수 있으면 하위 작업자, 없으면 같은 도구를 한 번 더 실행). Codex용 `agents/openai.yaml`도 들어 있습니다. 다만 Codex와 Gemini CLI에서 실제로 돌려 보지는 않았습니다. 문서와 스크립트에서 특정 도구에 매인 곳을 뺀 것까지입니다.

## 필요한 것

- 파이썬 3.10 이상. 스크립트는 표준 라이브러리만 씁니다. 다른 패키지는 필요 없습니다.
- 지금 쓰는 도구의 웹 검색과 웹 페이지 열기. 이야기 찾기와 교리서, 미쉬나 같은 자료 확인에 씁니다. 웹 검색이 없으면 이야기 자리를 비우고 그렇게 알립니다.
- 인터넷. 공개판에는 한국어 성경 본문이 없어서 본문을 공식 사이트에서 받아 옵니다(아래 "공개판에서 빠진 것").

## 설치

```text
# A: Claude Code 플러그인 마켓플레이스
/plugin marketplace add laguna821/Achmage-Skills
/plugin install bnoc-passage-reader@achmage-skills
```

```bash
# B: npx
npx skills add laguna821/Achmage-Skills --skill bnoc-passage-reader

# C: 수동 복사
git clone https://github.com/laguna821/Achmage-Skills
# Claude Code
cp -r Achmage-Skills/Bible-Study/bnoc-passage-reader ~/.claude/skills/bnoc-passage-reader
# Codex
cp -r Achmage-Skills/Bible-Study/bnoc-passage-reader ~/.codex/skills/bnoc-passage-reader
```

Gemini CLI처럼 스킬 폴더를 따로 읽지 않는 도구에서는 폴더를 작업 폴더 옆에 두고 "bnoc-passage-reader/SKILL.md를 읽고 그대로 해 줘"라고 시작하면 됩니다.

D: 설치 ZIP: [downloads/bnoc-passage-reader-1.2.0.zip](downloads/bnoc-passage-reader-1.2.0.zip) (SHA-256: [downloads/SHA256SUMS](downloads/SHA256SUMS)). 압축을 풀면 `bnoc-passage-reader/` 폴더 하나가 나옵니다.

명령은 스킬 폴더에서 `python -X utf8 scripts/…`로 돌립니다(맥과 리눅스에서는 `python3`). 담긴 자료는 `python -X utf8 scripts/bundle.py status`로 봅니다.

## 이렇게 요청하세요

- "신명기 24:19로 설교 글 만들어줘"
- "눅 11:3이 속한 단락을 연구해서 한 장씩 넘기는 화면으로 만들어줘"
- "이번 주 큐티 글 써줘. 본문은 엡 2:1-10"
- VerseDrop 노트를 건네며 "이 노트의 절로 묵상 글 써줘"

그 주에 듣거나 겪은 일을 함께 건네면 "오늘의 이야기"에 씁니다. 건네지 않으면 묻지 않고, 지어내지도 않습니다.

## 공개판에서 빠진 것

만든 사람이 혼자 쓰는 판에는 다시 배포할 수 없는 자료가 들어 있어서, 공개판에서는 뺐습니다.

| 빠진 것 | 그래서 달라지는 것 |
| --- | --- |
| 개역개정 본문(© 대한성서공회) | 본문을 대한성서공회 장별 원문에서 그때그때 받아 옵니다. 인터넷이 없으면 개역개정 본문을 받지 못합니다(`--offline`은 "확인이 필요합니다"로 끝납니다) |
| 가톨릭 『성경』 본문(© 한국천주교주교회의) | `--edition CBCK`도 주교회의 사이트에서 받아 옵니다 |
| 한 설교자의 설교 원문과 분석 | 설교 듣기 도구(`voice.py hear`, `find`, `read`, `measure`)가 돌지 않습니다. 원고는 설교체 기준 문서(`references/message.md`)만으로 씁니다. 원고가 설교 원문의 문장을 옮겨 왔는지 보는 겹침 검사는 건너뜁니다. 다른 검사기와 검수 관문은 그대로 돕니다 |
| 예시가 받아 둔 본문(`examples/*/inputs/`) | 예시의 원고를 다시 검사하려면 본문을 먼저 받아 와야 합니다. 방법은 [VALIDATION.md](VALIDATION.md)에 있습니다 |
| 1.0의 옛 예시와 옛 스킬 문서 | 공개판에는 1.1 이후의 예시 하나(`examples/deu-24-18-22/`)만 있습니다 |

영어(KJV), 그리스어 신약(SBLGNT와 MorphGNT), 히브리어 구약(WLC와 OSHB), 함께 읽을 본문 표(OpenBible.info)는 담겨 있어서 인터넷 없이도 씁니다. 각 자료의 권리는 [ASSET-NOTICE.md](ASSET-NOTICE.md)에 적었습니다.

## 시험한 것

세 본문(창세기 41:46-57, 신명기 24:18-22, 에베소서 2:1-10)으로 1.0과 1.1을 견주었습니다. 쓰는 쪽과 검토자는 서로 다른 Sonnet이고, 판정은 Opus가 어느 판인지 모른 채 했습니다.

- 같은 급의 검토자(Sonnet)만 거쳤을 때: 더 읽히는 쪽은 세 본문 가운데 둘에서 1.1이었습니다. 본문을 벗어난 곳은 1.1이 24곳, 1.0이 23곳으로 비슷했습니다. 지어낸 하나님의 말, 그려 넣은 장면은 1.1에서 없어졌지만, 다른 문헌의 말을 이 본문의 말처럼 붙인 곳이 남았습니다. Sonnet 검토자가 찾은 것은 세 편에서 8곳이었고, 도장 찍은 글을 Opus가 읽으니 24곳이 더 나왔습니다.
- 더 센 검토자의 지적으로 한 번 더 고쳤을 때: 세 본문 모두 1.1이 더 읽힌다고 했습니다(확신은 모두 "보통"). 본문을 벗어난 곳은 1.1이 11곳, 1.0이 24곳이었습니다. 창세기 편에는 "앞뒤와 이어지지 않는다"는 문장 둘이 남았습니다.
- 이야기는 세 편 모두 웹에서 찾아왔고 지어낸 장면은 없었습니다. 검토자가 출처를 열어 대조해 출처와 다른 세부 둘을 찾았고 고쳤습니다.

이 시험이 말해 주지 않는 것도 적어 둡니다.

- 기본 설정(같은 모델의 새 대화가 검토)으로는 첫째 결과에 가깝습니다. 둘째 결과는 더 센 모델이 한 번 더 읽은 경우입니다. 그래서 스킬은 건넬 때 사람이 한 번 읽어 보기를 권한다고 알립니다.
- 판정은 모두 모델이 했습니다. 사람이 읽은 적이 없고, 신학을 아는 사람의 검토도 없습니다.
- 본문 셋, 판정 여섯 번입니다. 수가 적습니다.
- 시험은 설교 자료가 든 혼자 쓰는 판으로 했습니다. 1.2.0의 나눔 세트는 원고 쓰기에 손대지 않으므로 이 시험을 다시 하지 않았습니다. 공개판으로는 [VALIDATION.md](VALIDATION.md)에 적은 것만 돌려 보았습니다.

알려진 한계: 뜻 없는 말 찾기는 실제로 나갔던 깨진 네 문장 가운데 셋을 막고 하나는 경고에 그칩니다. 출처 확인 도구가 문장이 있는데 없다고 답한 적이 한 번 있습니다. 이야기가 본문과 닿는지(견줌이 지나치지 않은지)는 검사하지 못합니다. 칠십인역 낱말 검색은 없습니다. 한 편에 쓰기 한 시간 남짓, 그 뒤에 검수와 고치기가 붙습니다.

## 패키지 구성

| 경로 | 내용 |
| --- | --- |
| [`bnoc-passage-reader/`](bnoc-passage-reader) | 스킬 본체: `SKILL.md`, `references/`(규격과 출처 원칙), `scripts/`(파이썬 16개), `assets/`(화면의 CSS와 JS, 나눔 세트의 그림 `assets/share/`), `data/`(KJV, 원전, 함께 읽을 본문 표, 글자 쌍 목록), `examples/deu-24-18-22/`, `agents/openai.yaml` |
| [`downloads/`](downloads) | 설치 ZIP과 SHA-256 |
| [`PACKAGE-MANIFEST.json`](PACKAGE-MANIFEST.json) | 스킬 파일별 SHA-256 |
| [`tools/verify_package.py`](tools/verify_package.py) | 폴더, 매니페스트, ZIP이 서로 같은지 확인 |
| [`VALIDATION.md`](VALIDATION.md) | 공개판으로 돌려 본 것과 돌려 보지 않은 것 |
| [`ASSET-NOTICE.md`](ASSET-NOTICE.md) | 담긴 자료와 그 권리, 빠진 자료 |

이 폴더는 나눔 세트의 썸네일 주소가 가리키는 곳이기도 합니다. `bnoc-passage-reader/assets/share/og-achmage-bnoc.png`의 자리를 옮기면 이미 만든 화면들의 미리보기 그림이 뜨지 않습니다.

예시 화면: [신명기 24:18-22 "남겨두는 사람"](https://laguna821.github.io/Achmage-Skills/Bible-Study/bnoc-passage-reader/examples/deu-24-18-22/out/reading.html)

## 판 기록

- 1.2.0 (2026-11-28): 첫 공개판. 나눔 세트(미리보기 태그, 썸네일, 아이콘, `message.py share`)를 더했습니다. 설명문에 찾는 말(설교, 말씀, 묵상, 본문, 성경공부, 큐티)을 넣었습니다. 공개판의 스킬 문서를 공개판에 맞게 고쳤고, 1.0의 옛 예시와 옛 스킬 문서를 공개판에서 뺐습니다.
- 1.1.1: 특정 도구 이름을 스킬 문서에서 빼고, 검토자를 같은 모델의 새 대화로 정했습니다. Codex용 `agents/openai.yaml`을 넣었습니다.
- 1.1.0: 1.0의 화면과 흐름에 본문 충실 표, 본문에서 먼저 찾는 것, 걸음 넷(번호 붙인 선언, 속말로 묻기, 고백문, 축원), 검수 관문과 이야기 찾기를 얹었습니다. 지어낸 장면과 "그 사람의 자리에서"를 없앴습니다.

## 라이선스

스킬의 글과 코드는 MIT입니다(`bnoc-passage-reader/references/bnoc-license.txt`). 담긴 성경 본문과 원전 자료에는 MIT가 적용되지 않고 각 자료의 조건을 따릅니다. 자세한 것은 [ASSET-NOTICE.md](ASSET-NOTICE.md)에 있습니다. 대한성서공회, 한국천주교주교회의, 카카오, 예시에 인용한 매체와 단체는 이 프로젝트와 관계가 없습니다.
