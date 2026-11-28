## 1.2.0 공개판 검증 범위

검증일: 2026-11-28. Windows, Python 3.13.12. 공개판 묶음(`bnoc-passage-reader-1.2.0.zip`, 65 파일)을 새 폴더에 풀고 그 폴더에서 돌렸습니다. 혼자 쓰는 판의 자료(개역개정, 가톨릭 『성경』, 설교 자료)는 쓰지 않았습니다. 인터넷이 되는 곳에서 돌렸습니다. 명령은 모두 `python -X utf8 scripts/…`이고 결과는 출력 그대로 줄였습니다.

## 공개판으로 돌려 본 것

| 명령 | 결과 |
| --- | --- |
| `design.py check` | `{"status": "ok", "problems": []}` |
| `voice.py status` | `{"available": false, "note": "data/voice가 없습니다. 설교체 기준(references/message.md)만으로 씁니다."}`. 자료가 없다고 답했습니다 |
| `voice.py hear --part intro --avoid "눅 11:1-4"` | 종료 코드 2, "설교 원문이 스킬에 담겨 있지 않습니다." 공개판에서는 돌지 않습니다 |
| `bundle.py status` | `bibles/GAE.json`과 `bibles/CBCK.json`은 `null`(없음). `bibles/KJV.json` 79항목, `morphgnt.zip` 27 파일, `morphhb.zip` 39 파일 |
| `reader.py passage --ref "눅 11:1-4" --out …` | `{"status": "verified", "edition": "GAE", "verses": 4, "comparison": 4, "source": ["official"]}`. 개역개정을 대한성서공회 사이트에서 받아 왔습니다 |
| `reader.py passage --ref "눅 11:1-4" --edition CBCK --out …` | `verified`, 4절, `source: ["official"]`. 주교회의 사이트에서 받아 왔습니다 |
| `reader.py passage --ref "신 24:19" --offline --out …` | 종료 코드 2, "확인이 필요합니다. 내장 자료에 없고 오프라인 모드입니다." 공개판은 인터넷 없이 한국어 본문을 읽지 못합니다 |

## 예시(`examples/deu-24-18-22`)를 다시 검사하고 화면 만들기

공개판의 예시에는 원고(`message.json`), 준비서(`brief.json`), 검수 기록(`audit.json`)과 만든 화면과 나눔 세트(`out/`)는 있지만, 그때 받아 둔 본문(`inputs/`)은 없습니다.

1. 본문 없이 `message.py check --message examples/deu-24-18-22/message.json --brief examples/deu-24-18-22/brief.json`: 종료 코드 2, "check에는 --passage가 필요합니다." 공개판 그대로는 예시를 검사할 수 없습니다.
2. 단락(`reader.py passage --ref "신 24:18-22"`, 5절 `verified`)과 원고가 인용한 열 군데를 `reader.py passage --ref … --primary-only`로 인터넷에서 받았습니다(신 10:18-19, 신 24:14-17, 신 15:12-15, 욥 24:9-11, 레 19:9-10, 레 23:22, 레 23:9-11, 룻 2:2-3, 룻 2:5-9, 룻 2:14-17. 모두 `verified`, `official`). 단락만 주면 "이 절을 받아 --evidence에 주세요"로 막히고, 열 군데를 `--evidence`로 하나씩 주면 아래와 같습니다.
   - `check`: `ok`, 오류 0, 경고 2("recap의 줄들이 같은 말머리나 같은 끝말로…", 성경 안의 횟수 "여덟 번뿐"을 usage.py로 맞춰 보라는 것). 설교 원문 겹침 검사는 자료가 없어 건너뜁니다.
   - `check-brief`: `{"status": "ok", "errors": [], "warnings": []}`
   - `render --audit examples/deu-24-18-22/audit.json --out-dir OUT`: `ok`. 도장이 지금의 원고와 맞아 화면을 만들었습니다.

`render`가 낸 것:

| 파일 | 크기 | 담긴 예시의 `out/`과 |
| --- | --- | --- |
| `message.md` | 27,136 | 바이트까지 같음 |
| `reading.html` | 64,071 | 한 줄 다름: 담긴 화면 끝의 "일부 본문은 인터넷 없이 스킬에 담긴 사본에서 읽었습니다"가 빠졌습니다. 이번에는 모든 본문을 공식 사이트에서 받았기 때문입니다 |
| `og.png` | 841,725 (1200×630 PNG) | 같음. `assets/share/og-achmage-bnoc.png`와도 같음 |
| `apple-touch-icon.png` | 39,129 | 같음 |
| `favicon.svg` | 1,778 | 같음 |
| `share.json` | 472 | 같음(`url`은 `null`) |
| `message-receipt.json` | 1,508 | 검사 기록 |

`reading.html` 머리에 나온 미리보기 태그: `description`, `icon`(favicon.svg), `apple-touch-icon`, `theme-color` `#0f2137`, `og:type` `article`, `og:site_name` `Achmage BNOC`, `og:title` `남겨두는 사람 · 신명기 24:18-22`, `og:description` `값없이 건져진 사람은 가진 것에서 약자의 몫을 남깁니다.`, `og:image`와 `og:image:secure_url` `https://laguna821.github.io/Achmage-Skills/Bible-Study/bnoc-passage-reader/assets/share/og-achmage-bnoc.png`, `og:image:type` `image/png`, `og:image:width` 1200, `og:image:height` 630, `og:image:alt`, `og:locale` `ko_KR`, `twitter:card` `summary_large_image`, `twitter:title`, `twitter:description`, `twitter:image`.

## 주소 찍기(`message.py share`)

만든 화면을 다른 폴더에 복사해 돌렸습니다.

- `share --html OUT/reading.html --url https://laguna821.github.io/Achmage-Skills/Bible-Study/bnoc-passage-reader/examples/deu-24-18-22/out/reading.html`: `ok`. 머리에 `<link rel="canonical" …>`과 `<meta property="og:url" …>` 두 줄만 더해졌고 다른 곳은 그대로입니다. `share.json`의 `url`에 그 주소가 적혔습니다. 같은 명령을 한 번 더 돌려도 파일이 바뀌지 않았습니다.
- `share … --url reading.html`(http로 시작하지 않는 주소): `blocked`, 종료 코드 2, "--url에 이 페이지가 올라간 공개 주소(http로 시작)를 주세요."

## 패키지

`python -X utf8 tools/verify_package.py`: `65 files in manifest, 65 in folder, 65 in zip, 0 problems`. 설치 ZIP의 SHA-256은 `b784b2afabdda2d9f3f29f911496c8aa1aa776aa825aeb646a4cd0b78ed98cee`입니다.

공개판 65 파일에서 글자 그대로 찾아 본 것: 설교자와 교회의 이름 0건, 이 PC의 절대 경로(`C:\Users\` 들) 0건, 비밀값으로 보이는 문자열(API 키, 토큰) 0건, 개역개정과 가톨릭 『성경』 본문 파일과 설교 자료 파일 0개. 압축 안의 압축(`data/*.zip`)과 그림 파일의 바이트, PNG의 글자 칸까지 보았습니다. 가장 큰 파일은 `data/morphhb.zip` 5.1MB와 `data/bibles/KJV.json` 5.0MB입니다.

## 돌려 보지 않은 것

- 실제 카카오톡 대화창에서 미리보기가 뜨는지는 보지 않았습니다. 썸네일 주소가 열리는지는 배포한 뒤에 따로 확인합니다.
- 새 본문으로 처음부터 끝까지(단락 정하기부터 검수와 화면까지) 공개판으로 한 편을 만들어 보지 않았습니다. 1.1 시험(세 본문, 판정 여섯 번)은 설교 자료가 든 혼자 쓰는 판으로 했고, 판정은 모두 모델이 했으며 사람이 읽은 적이 없습니다. 결과는 [README.md](README.md)의 "시험한 것"에 있습니다.
- 설교 자료가 없을 때 원고의 말투가 얼마나 달라지는지는 재 보지 않았습니다.
- Codex와 Gemini CLI에서 실제로 돌려 보지 않았습니다. 맥과 리눅스에서도 돌려 보지 않았습니다.
- 다른 PC에서의 플러그인 설치와 자동 선택은 확인하지 않았습니다.
- `sources.py verify`, `usage.py`의 결과가 맞는지는 이번에 따로 보지 않았습니다.
- 대한성서공회나 주교회의 사이트의 꼴이 바뀌면 본문 받기가 멈출 수 있습니다. 공개판에는 넘어갈 담긴 사본이 없습니다.

이번 공개는 검증한 파일의 배포입니다. 만들어진 설교 글이 본문에 충실하다는 것을 보증하지 않습니다. 건네기 전에 사람이 한 번 읽어 주세요.
