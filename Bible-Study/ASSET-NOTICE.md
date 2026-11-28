## 담긴 자료와 권리

이 분류에는 글, 파이썬 스크립트, CSS와 JS, 그림 몇 장, 그리고 아래 자료가 들어 있습니다. 영상과 소리는 없습니다. 스킬의 글과 코드는 MIT이고(`bnoc-passage-reader/references/bnoc-license.txt`), 아래 성경과 원전 자료에는 MIT가 적용되지 않으며 각 자료의 조건을 따릅니다.

| 파일 | 내용 | 출처와 판 | 권리 |
| --- | --- | --- | --- |
| `data/bibles/KJV.json` | King James Version 66권 | eBible.org `eng-kjv_vpl.zip` (원본 SHA-256 `0017af3b…d06bc`) | 공유 저작물(eBible.org 표기). 영국에서는 왕실의 특허(Crown patent)가 걸려 있습니다 |
| `data/morphgnt.zip` | SBLGNT 그리스어 신약 본문과 MorphGNT 형태 주석 27권 | github.com/morphgnt/sblgnt, 커밋 `aaed91e57c8e4a8dc9a2383e129ca5e75fe6393d` | SBLGNT 본문 CC BY 4.0, MorphGNT 형태 주석 CC BY-SA 3.0. 형태 주석을 고쳐 다시 내면 같은 조건(CC BY-SA)을 따라야 합니다 |
| `data/morphhb.zip` | Westminster Leningrad Codex 히브리어 구약 39권과 Open Scriptures Hebrew Bible 형태 주석 | github.com/openscriptures/morphhb, 커밋 `6a5db284c715c18b239422e57bb89684e6a19f00` | WLC 본문 공유 저작물, OSHB 형태 주석 CC BY 4.0 |
| `data/cross-references.zip` | 함께 읽는 본문 표(관주). 대부분 공유 저작물인 Treasury of Scripture Knowledge이고 독자 투표로 순서를 매겼습니다 | OpenBible.info Labs, openbible.info/labs/cross-references/ | CC BY (OpenBible.info) |
| `data/hangul-pairs.txt` | 한국어에 실제로 쓰이는 글자와 이어진 두 글자의 목록(348KB). 뜻 없는 글자 묶음을 찾는 데 씁니다 | 개역개정, 가톨릭 『성경』, 한 설교자의 설교 자동 자막, 이 스킬의 문서와 예시에서 어절마다 글자 하나, 이어진 두 글자, 어절의 첫 두 글자와 끝 두 글자를 모아 만들었습니다 | 글자 쌍의 목록일 뿐 문장이나 낱말의 차례가 남지 않아, 어느 원문도 이 파일에서 되살릴 수 없습니다. 만든 사람의 글(MIT)로 냅니다 |
| `data/bibles/SOURCES.json` | 위 자료를 어디서 언제 받았는지 | | 혼자 쓰는 판의 개역개정과 가톨릭 『성경』 항목(어디서 받았는지와 해시)이 기록으로 남아 있습니다. 본문은 들어 있지 않습니다 |

자료마다 출처 표기를 지켜 주세요. 스킬이 만드는 화면(`reading.html`)의 마지막 장에는 쓴 본문과 원전의 출처와 배포 조건이 붙습니다.

## 나눔 세트의 그림

`assets/share/`의 썸네일과 아이콘(`og-achmage-bnoc.svg`, `og-achmage-bnoc.png` 1200×630, `icon.svg`, `icon-512.png`, `apple-touch-icon.png`, `favicon.svg`)은 이 스킬을 위해 새로 그린 것입니다. 펼친 성경과 십자가, "Achmage BNOC" 글자를 SVG로 그리고 PNG로 옮겼습니다. 다른 그림이나 사진을 가져다 쓰지 않았고 글꼴 파일도 담지 않았습니다. 썸네일 SVG의 글자 한 줄("Achmage BNOC")은 글꼴 이름(Georgia, Times New Roman, Noto Serif KR, serif)으로만 적혀 있고, PNG는 그린 컴퓨터에 깔린 글꼴로 그 글자를 그림으로 옮긴 것입니다. 아이콘에는 글자가 없습니다. 스킬의 다른 부분과 같이 MIT로 냅니다. 다만 "Achmage" 이름과 이 그림은 만든 사람의 표지이니, 고쳐 쓸 때는 다른 이름과 그림으로 바꾸어 주세요.

예시 폴더의 `out/og.png`, `out/apple-touch-icon.png`, `out/favicon.svg`는 화면을 만들 때 위 그림을 그대로 옮긴 것입니다.

## 예시에 인용한 성경 본문

예시(`examples/deu-24-18-22/`)의 원고와 화면에는 개역개정 본문이 짧게 인용되어 있습니다. 성경전서 개역개정판 © 대한성서공회 1998. New Korean Revised Version © Korean Bible Society 1998.

- 한 절을 다 옮긴 것은 8절입니다(신명기 24:17-22, 룻기 2:16, 욥기 24:10). 띄어쓰기를 넣어 469자, 빼고 343자입니다.
- 그 밖에 레위기 19:9-10, 신명기 10:18-19, 신명기 14:29, 신명기 30:9, 욥기 24:9 들 몇 절의 일부를 옮겼습니다. 다 옮긴 절과 합쳐 띄어쓰기를 빼고 590자 이하입니다.

설교 글 안에서 본문을 읽고 풀이하는 인용이며, 각 장에 대한성서공회 장별 원문 주소를 달았습니다. 성경 전체나 책 단위의 본문은 들어 있지 않습니다.

## 들어 있지 않은 것

- 개역개정 본문 파일(© 대한성서공회)과 가톨릭 『성경』 본문 파일(© 한국천주교주교회의). 스킬은 쓸 때마다 공식 사이트에서 받아 옵니다.
- 한 설교자의 설교 원문, 깊은 주석, 분석 보고서. 설교는 설교자의 저작물이어서 뺐습니다. 설교자와 교회의 이름도 들어 있지 않습니다.
- 교리서, 요리문답, 미쉬나, 요세푸스 같은 문헌. 스킬은 이것들을 쓸 때마다 직접 열어 확인하며, 원고에는 짧은 인용과 주소만 남습니다.

## 스킬을 쓸 때 생기는 것

예시의 이야기와 스킬이 찾아오는 이야기는 웹에 공개된 기사와 자료에서 옵니다. 원고에는 확인한 사실, 짧은 인용, 출처 주소가 남습니다. 그 자료의 이용 조건은 자료마다 따로이며 이 패키지의 일부가 아닙니다.

설교 화면(`reading.html`)은 글꼴 파일을 담지도 불러오지도 않고 기기에 깔린 글꼴(Pretendard, Noto Sans KR, 맑은 고딕 들)로 보입니다. 옛 학습판의 CSS(`assets/study.css`)만 Pretendard를 만든 사람의 글꼴 서버(achmage-fonts.laguna821-c08.workers.dev)에서 불러옵니다. 미리보기 썸네일은 이 저장소의 GitHub Pages 주소에서 불러옵니다.

대한성서공회, 한국천주교주교회의, eBible.org, MorphGNT, Open Scriptures, OpenBible.info, 카카오, 예시에 인용한 매체와 단체는 이 프로젝트와 관계가 없습니다.
