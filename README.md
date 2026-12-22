# Achmage-Skills

안창현 (Achmage) 의 AI 스킬 모음. 스킬별로 지원하는 실행 환경과 설치 방법을 확인하세요.

## 📦 수록 스킬

### [Diagram-Production/achmage-pele](Diagram-Production) — Mermaid와 통계 데이터를 웹·발표·보고서용 도식으로 (1.0.0-rc.2)

원고 하나로 웹용 HTML, 발표용 SVG, 보고서용 PNG를 만듭니다. 유형별 갤러리에서 흐름도·시퀀스·타임라인 등 32가지 도식의 원문과 사용 조건을 볼 수 있습니다. Pele 1.6.0 엔진과 SameTone·Pretendard 글꼴을 포함합니다. 도식 생성에는 Node.js 20 이상과 npm이 필요합니다.

[설치와 첫 예제](Diagram-Production/README.md) · [도식 갤러리](https://laguna821.github.io/Achmage-Skills/Diagram-Production/achmage-pele/gallery/) · [검증 범위](Diagram-Production/VALIDATION.md)

### [Bible-Study/bnoc-passage-reader](Bible-Study): 성경 단락을 연구해 한 편의 설교 글과 한 장씩 넘기는 읽기 화면으로 (1.2.0)

성경 장절이나 VerseDrop 노트를 받아 그 절이 속한 단락을 연구하고 한 편의 설교로 건넵니다. 처음 들은 사람들의 자리, 그리스어와 히브리어 낱말, 앞뒤 절과 함께 읽을 본문, 가톨릭·장로교·루터교·감리교가 함께 고백해 온 것을 거쳐, 웹에서 찾아 출처를 연 이야기와 물음과 권면으로 맺습니다. 화면 주소를 카카오톡에 붙이면 썸네일과 제목이 미리보기로 뜨는 나눔 세트가 함께 나옵니다. 검사기가 지어낸 장면, 지어낸 하나님의 말, 본문에 없는 조건을 막고, 쓴 사람이 아닌 검토자의 도장이 없으면 화면을 만들지 않습니다. Claude Code, Codex, Gemini CLI에서 파이썬 3.10 이상과 웹 검색으로 돕니다. 공개판에는 한국어 성경 본문과 설교 자료가 없어 본문은 공식 사이트에서 받아 옵니다.
→ [설치·사용 안내](Bible-Study/README.md) · [설치 ZIP](Bible-Study/downloads/bnoc-passage-reader-1.2.0.zip) · [예시 화면](https://laguna821.github.io/Achmage-Skills/Bible-Study/bnoc-passage-reader/examples/deu-24-18-22/out/reading.html) · [검증 범위](Bible-Study/VALIDATION.md)

### [Video-Script/achmage-video-script](Video-Script): 내레이션 없는 화면 문장 영상 대본과 가편집 시트 (1.3.0)

EBS 지식채널e처럼 화면 문장과 장면만으로 한 편을 완결하는 영상의 대본을 씁니다. 갈래 8개의 비트 시트, 한 문장을 여러 카드에 나누는 카드 규격, 카드마다 맞춘 장면 제안과 제작 인계 칸, 자동 검수 61항목, 실제 시간대로 재생되는 오프라인 가편집 시트, 규칙의 근거가 된 27개 채널 159편의 사례집과 조사 원자료(화면 문장 원문 로그, 자막 전사)를 포함합니다. 1.3.0부터 이야깃거리를 찾는 질문 모음과 그 근거인 취재 사례집 117건, 받침 판정표로 걸린 카드만 고치는 절차가 들어 있습니다. 한국어와 영어 대본을 씁니다. 렌더는 하지 않고 [Motion Art Director](Video-Production/motion-art-director)에 넘깁니다. Python 표준 라이브러리만 씁니다.
→ [설치·사용 안내](Video-Script/README.md) · [설치 ZIP](Video-Script/downloads/achmage-video-script-1.3.0.zip) · [예제 영상 두 편](https://laguna821.github.io/Achmage-Skills/Video-Script/examples/) · [검증 범위](Video-Script/VALIDATION.md)

[<img src="Video-Script/examples/norman-door/poster.jpg" width="49%" alt="노먼 도어 90초">](https://laguna821.github.io/Achmage-Skills/Video-Script/examples/#norman-door) [<img src="Video-Script/examples/espresso/poster.jpg" width="49%" alt="Espresso 150초">](https://laguna821.github.io/Achmage-Skills/Video-Script/examples/#espresso)

### [Story-Research/achmage-story-research](Story-Research): 영상 대본의 초고를 카드마다 원자료로 받치는 받침 취재 (0.5.0)

`achmage-video-script`가 쓴 초고를 받아 카드 한 장 한 장을 원자료까지 추적합니다. 카드마다 받쳐진다, 세다, 없다, 틀리다로 판정하고, 문장과 장면을 가장 덜 건드리는 고칠 길을 하나씩 짚고, 꺾임과 마지막 한 줄을 반대 서술로 뒤집어 보고, 인용을 원문과 맞추고, 화면 자료를 갈무리합니다. 대본을 고쳐 쓰지는 않습니다. 세 주제의 비교 시험에서 나온 설계이며 규칙의 근거가 된 취재 사례집 117건을 포함합니다.
→ [설치·사용 안내](Story-Research/README.md) · [설치 ZIP](Story-Research/downloads/achmage-story-research-0.5.0.zip) · [검증 범위](Story-Research/VALIDATION.md)

### [Product-Design/apple-hig-design](Product-Design): Apple HIG 기준 제품 UI, 기획부터 구현·검토·출시 자료까지 (1.0.0)

Apple Human Interface Guidelines만을 디자인 판단의 근거로 삼아 앱·웹 제품 UI를 만듭니다. 기능이 왜 필요한지부터 컴포넌트 선택, 화면 구성, 색·글꼴·아이콘·재질, 실제로 동작하는 프론트엔드, HIG 검토, 출시 자료(랜딩, 카드뉴스, 실제 제품을 띄우는 데모 덱)까지 한 흐름입니다. HIG 규칙 2,341개를 자체 요약과 규칙 ID로 정리했고(Apple 원문 미포함), 판단마다 규칙 ID를 인용하고 검사 스크립트로 확인합니다. HIG Kit 웹 부품 34종, Lucide 아이콘 102종, DESIGN.md 읽기·쓰기를 포함합니다.
→ [설치·사용 안내](Product-Design/README.md) · [설치 ZIP](Product-Design/downloads/apple-hig-design-1.0.0.zip) · [쇼케이스 '하루'](Product-Design/examples/haru) · [검증 범위](Product-Design/VALIDATION.md)

### [Web-Portfolio/achmage-portfolio-site](Web-Portfolio) — 포트폴리오·학습 사이트 기획부터 구현·검수까지 (1.0.0)

Achmage Field Guide의 정보 배치와 브랜드를 재사용해, 첫 화면의 전체 개요부터 상세 설명·제작 과정·원문까지 연결합니다. **Google DESIGN.md, SameTone 웹폰트, 네이비·블루·틸·화이트**, 한국어·영어, 반응형 목차·검색·모음집과 전체 Markdown을 포함한 정적 React/TypeScript 템플릿입니다. 설명은 구체적인 상황과 예시로 풀어 쓰며 도식·그림을 고르는 기준도 제공합니다. 기본 제작에는 Achmage OS/MCP가 필요하지 않습니다.
→ [설치·사용 안내](Web-Portfolio/README.md) · [설치 ZIP](Web-Portfolio/downloads/achmage-portfolio-site-1.0.0.zip) · [기준 사이트](https://achmage-fieldguide.achmage2.chatgpt.site) · [검증 범위](Web-Portfolio/VALIDATION.md)

### [Poster-Design/hallym-poster-system](Poster-Design) — 모바일 HTML · A2 인쇄 포스터 (1.2.0-rc.5)

각 장이 완결된 **4초 순환·라이트/다크 교차 HTML**과 **별도로 편집하는 A2 한 장 PDF**를 만듭니다. 장 사이 폭·여백 고정, 작은 ⋯ 도구, 카카오 공유 이미지·공개 파일 검사를 포함합니다. OS/MCP 없이 설치하는 전체 ZIP입니다.
→ [설치·사용 안내](Poster-Design/hallym-poster-system/README.md) · [전체 설치 ZIP](Poster-Design/downloads/hallym-poster-system-1.2.0-rc.5.zip) · [실제 공개 시험본](https://achmage-slides.vercel.app/experiments/pkm-speaker-posters-2026/) · [검증 범위](Poster-Design/hallym-poster-system/VALIDATION.md)

### [Hallym-Documents/hallym-kordoc](Hallym-Documents) — 한림대 문서 작성·HWPX 양식 자동화 (1.0.0-rc.1)

34개 문서군의 양식 선택부터 Markdown 작성·HWPX 생성·검사까지 연결합니다. 공개 원문 참고 재구성 13개와 공통 초안 21개, 개인 양식 등록·재사용을 포함한 **독립 설치 ZIP 약 1.66MB**입니다. Windows Codex·Claude Code의 새 세션 재사용을 확인했으며 한컴 직접 열기·편집·저장은 미검증입니다.
→ [설치·사용 안내](Hallym-Documents/README.md) · [설치 ZIP](Hallym-Documents/downloads/hallym-kordoc-1.0.0-rc.1.zip) · [검증 범위](Hallym-Documents/VALIDATION.md)

### [Document-Processing/kordoc-workbench](Document-Processing) — 한글 양식 분석·HWPX 보고서 (0.2.0)

참조 HWP/HWPX 양식을 분석하고 Markdown을 같은 스타일의 보고서로 조판합니다. **기본 ZIP 1.04MB**에 공식 kordoc 4.18.13 엔진과 공문서·양식·검증 기능을 포함하며 OCR·PDF 확장은 필요할 때 준비합니다. Codex·Claude Code·코드 실행 가능한 Claude/ChatGPT 웹에서 사용합니다.
→ [설치·사용 안내](Document-Processing/README.md) · [기본 ZIP](Document-Processing/downloads/kordoc-workbench-0.2.0-core.zip) · [검증 범위](Document-Processing/VALIDATION.md)


### [Video-Production/motion-art-director](Video-Production/motion-art-director) — 기획부터 영상·음향·수정까지 (4.0.0)

내용에 맞는 사물과 행동을 그리는 연출, SVG·CPU 제작, 선택 Skia·공간 카메라, 음악과 효과음, 정지·무음·로고 엔딩, 부분 수정과 검수를 연결합니다. awesome-ai-motion의 637개 카드·128개 클립·11개 레시피도 출처와 함께 보존합니다.

**[공개 영상 갤러리](https://laguna821.github.io/Achmage-Skills/Video-Production/examples/motion-art-director/)** · [자동차 150초](https://motion-art-director-review-oct05.achmage2.chatgpt.site/car.html) · [책 150초](https://motion-art-director-review-oct05.achmage2.chatgpt.site/#book) · [항공](https://motion-art-director-review-oct05.achmage2.chatgpt.site/#flight) · [물 거르기](https://motion-art-director-review-oct05.achmage2.chatgpt.site/#water) · [Release·설치 ZIP](https://github.com/laguna821/Achmage-Skills/releases/tag/motion-art-director-v4.0.0)

[Claude Code · 남는 것 60초](https://achmage-os-film.achmage2.chatgpt.site/) · [요리 180초](https://laguna821.github.io/Achmage-Skills/Video-Production/examples/motion-art-director/#meal) · [레이싱 180초](https://laguna821.github.io/Achmage-Skills/Video-Production/examples/motion-art-director/#racing) · [페달 180초](https://laguna821.github.io/Achmage-Skills/Video-Production/examples/motion-art-director/#pedal) · [도시 180초](https://laguna821.github.io/Achmage-Skills/Video-Production/examples/motion-art-director/#city) · [커피 30초](https://laguna821.github.io/Achmage-Skills/Video-Production/examples/motion-art-director/#coffee)

[<img src="Video-Production/examples/motion-art-director/grandeur-poster.jpg" width="49%" alt="자동차 150초 제작 연구작">](https://motion-art-director-review-oct05.achmage2.chatgpt.site/car.html) [<img src="Video-Production/examples/motion-art-director/book.png" width="49%" alt="책 제작 150초">](https://motion-art-director-review-oct05.achmage2.chatgpt.site/#book)

Codex·Claude Code 공통 설치와 Claude 플러그인을 제공합니다. 전용 GPU·Blender는 필수가 아닙니다. **4.0.0**이며 실제 내장 그래픽·16GB 노트북 실측은 남아 있습니다. 자동차는 공간 렌더 확장을 쓴 비공식 연구작입니다. [설치·검증 범위](Video-Production/motion-art-director/README.md).

### [Presentation/achmage-presentation](Presentation/achmage-presentation) — 독립 발표자료 전체 세트 (1.0.0)

컨설팅·논증·Hallym 프로필·Impeccable·UI/UX·렌더 감사를 한 진입점으로 묶습니다. Achmage OS/MCP 없이 Python/Node 환경에서 오프라인 HTML과 PDF를 만들며, 모바일은 세로 재배치 후 한 장 전체를 맞춥니다. 승인 엔진과 코퍼스를 함께 배포하고 원본 보존·대안 재검토·실제 화면 검증 규칙을 포함합니다.
설치는 [전체 폴더 설치 안내](Presentation/achmage-presentation/README.md)를 따릅니다. Codex·Claude Code·Gemini용 복사 설치 도구를 포함하며, 호스트별 자동 선택은 실제 클라이언트 설정에 따릅니다.

기존 Raw5 등 별도 빌더를 명시적으로 요청하면 그 선택이 우선합니다. 일반 발표자료 요청에는 이 세트 한 개를 사용하고 경쟁 빌더를 겹쳐 실행하지 않습니다.

### [`Image-HTML/raw-5-html`](Image-HTML/raw-5-html) — Raw5 이미지 임베드 HTML 덱
이미지를 **배경 재료**로만 쓰고 텍스트·숫자·차트는 전부 **HTML/SVG**로 유지하는 1920×1080 HTML 발표 덱(HTML PPT / 카드뉴스 / 키노트) 제작 스킬. GPTs “Raw5 v4” 프롬프트 팩을 Claude 스킬로 포팅했다. 4개 모드(V7 밝은 리포트 / V8 다크 / University AX / Street 에디토리얼) · 3단계 워크플로우(기획 → 이미지 5장 프롬프트[HARD STOP] → HTML 빌드).
→ 상세: **[Image-HTML/README.md](Image-HTML/README.md)**

### [`Design-Consulting/component-consulting-v3`](Design-Consulting/component-consulting-v3) — 페이지를 글처럼 설계하는 컴포넌트 컨설팅 (3.6.0)
로딩된 HTML 페이지 한 장 = 완결된 글 한 편. 독자(R1) → 장르(R2) → 비트 열(R3)을 먼저 판정하고, 각 비트를 **4,275행 vendored 컴포넌트 코퍼스**(uiverse · smoothui · magicui · tailark — 전량 MIT, 커밋 pin, 저자 귀속)에서 **결정적 retrieval** 로 채운다. live-scan 소싱도, 모델 기억 스텁도 없다 — 모든 STUB 은 `code_path` 실코드 복사. 5축 gates-first rubric + 밀도 하한 + 슬롭 밴 + 처방 완결성 게이트, 그리고 빌드 세션에 **§8 Render QA 인수인계 계약**을 emit 한다. v1/v2 를 승계·대체. Design.md posture: **consumes**.
→ 상세: **[Design-Consulting/README.md](Design-Consulting/README.md)**

### [`Design-Consulting/render-audit`](Design-Consulting/render-audit) — 렌더 실측 QA 검사관 (1.0.1)
빌드된 페이지의 **렌더된 픽셀**을 실측해 완료 선언을 게이트하는 검사관 스킬. RQ1 구조 9항(결정적 JS 하네스) · RQ2 캔버스 최악-픽셀 WCAG 대비 · RQ2-OBS 씬 관측성/커버리지 회계(스크림 단조 상승을 반대편에서 무는 쌍대 게이트) · RQ3 스크린샷 순회 + 섹션×스킴 매트릭스 기록 의무. **full(3폭×2스킴)이 기본값**, 축소는 선언식 예외. component-consulting-v3 와 짝이지만 어떤 프론트엔드 빌드에도 단독 사용 가능.
→ 상세: **[Design-Consulting/README.md](Design-Consulting/README.md)**

### [`Card-News/insta-cardnews`](Card-News/insta-cardnews) — 인스타그램 사진 카드뉴스
카드마다 **전용 AI 사진 1장 + 필터 1겹**을 씌워 만드는 **1080×1440 (3:4) 인스타 카드뉴스** 스킬. `raw-5-html`의 **정반대** — 이미지 5장 재사용이 아니라 **카드당 사진 1장** + wash/tone/blend/material 필터로 한글 가독성을 잡고, 텍스트·차트는 HTML/SVG 유지. 한 번의 빌드로 **카세로셀 PNG(1080×1440) + 모바일 한-장-씩 HTML 뷰어** 두 결과물이 나온다. 3 프리셋(Dark Wash / Brand Tone / Light Editorial) · 3단계 HARD-STOP 워크플로우.
→ 상세: **[Card-News/README.md](Card-News/README.md)** · 라이브 데모: [여름밤 카드뉴스(모바일)](https://laguna821.github.io/Achmage-Skills/Card-News/insta-cardnews/examples/summer-night/cardnews-proof.html)

### [`Video-Production/achmage-whiteboard-video`](Video-Production/achmage-whiteboard-video) — Achmage 화이트보드 비디오 (⚠ Codex CLI 전용)
한국어 마크다운·강의 원고 한 편을 **음성·번인 자막 포함 4K 화이트보드 강의 영상**으로 만드는 올인원 파이프라인. 장면별 이미지(Codex 네이티브 생성, 한글은 Noto Sans KR 로컬 합성) → **line-trace** 선 추적 애니메이션 → ElevenLabs/Typecast TTS(**음성 오디션 1회가 유일한 사람 게이트**, 3중 비용 보호) → 자막 번인 → 4K 병합, 프리미어식 **편집 패키지 내보내기**까지. `workflow-state.json` 상태머신 + `resume` 재진입으로 중단 안전. **Claude 플러그인이 아니므로** 마켓플레이스 미등록 — 설치·호출은 폴더 README 참조.
→ 상세: **[Video-Production/README.md](Video-Production/README.md)** · 쇼케이스: [4K 오프닝 시퀀스(53MB)](Video-Production/examples/opening-001-003-master-voiced-line-trace.mp4)

## 🚀 빠른 설치 (Claude Code)

> 아래는 Claude Code용 설치 방법입니다. kordoc-workbench의 1.04MB ZIP·Codex·웹 설치는 [전용 안내](Document-Processing/README.md)를 참조하세요. Motion Art Director의 Node·Chromium·FFmpeg 설정은 [설치 안내](Video-Production/motion-art-director/README.md)를 따릅니다. 다른 스킬도 각 폴더의 지원 환경을 확인하세요.

```bash
# 방법 A — npx (가장 간단)
npx skills add laguna821/Achmage-Skills
```

```text
# 방법 B — 플러그인 마켓플레이스 (공식 배포 경로)
/plugin marketplace add laguna821/Achmage-Skills
/plugin install achmage-pele@achmage-skills
/plugin install hallym-poster-system@achmage-skills
/plugin install achmage-portfolio-site@achmage-skills
/plugin install bnoc-passage-reader@achmage-skills
/plugin install apple-hig-design@achmage-skills
/plugin install raw-5-html@achmage-skills
/plugin install component-consulting-v3@achmage-skills
/plugin install render-audit@achmage-skills
/plugin install insta-cardnews@achmage-skills
/plugin install kordoc-workbench@achmage-skills
/plugin install hallym-kordoc@achmage-skills
/plugin install motion-art-director@achmage-skills
```

```bash
# 방법 C — 수동 복사
git clone https://github.com/laguna821/Achmage-Skills
cp -r Achmage-Skills/Image-HTML/raw-5-html ~/.claude/skills/raw5-deck
```

설치 후엔 **“HTML 덱 / 카드뉴스 / 발표자료 만들어줘”** 라고 요청하면 자동 로드된다(또는 `/raw5-deck` 로 직접 호출). 옵션·상세는 [Image-HTML/README.md](Image-HTML/README.md#-설치-installation).

## 🖼 예시

- **Motion Art Director 4.1.0** — [정식 Release](https://github.com/laguna821/Achmage-Skills/releases/tag/motion-art-director-v4.1.0) · [제작·설치·검증 안내](Video-Production/motion-art-director).
- [Motion Art Director 공개 갤러리](https://laguna821.github.io/Achmage-Skills/Video-Production/examples/motion-art-director/) — 요리·레이싱·페달·도시·커피·자동차·책·항공·물, 10작품과 제작 과정. [저장소 영상 파일](Video-Production/examples/motion-art-director).

- [`Product-Design/examples/haru/`](Product-Design/examples/haru): Apple HIG Design 통합 시험 '하루'(할 일·프로젝트 웹앱): [웹앱](https://laguna821.github.io/Achmage-Skills/Product-Design/examples/haru/04-build/?sample=1) · [랜딩](https://laguna821.github.io/Achmage-Skills/Product-Design/examples/haru/06-media/landing/) · [카드뉴스](https://laguna821.github.io/Achmage-Skills/Product-Design/examples/haru/06-media/cards/cards.html) · [데모 덱 PC](https://laguna821.github.io/Achmage-Skills/Product-Design/examples/haru/07-deck/web/) · [데모 덱 휴대폰](https://laguna821.github.io/Achmage-Skills/Product-Design/examples/haru/07-deck/app/) · [HIG Kit 부품 갤러리](https://laguna821.github.io/Achmage-Skills/Product-Design/apple-hig-design/assets/kit/)

- [`Image-HTML/examples/`](Image-HTML/examples) — 정전 샘플 덱(V7 / V8 / University AX / Street) + 원본 GPTs Raw5 프롬프트 팩 + 검증용 “민주주의” · “행동경제학” 덱
- [`Design-Consulting/examples/`](Design-Consulting/examples) — **v3 풀 파이프라인 쇼케이스 2종**: [잔광 殘光 — 가상 전시 full exhibition](https://laguna821.github.io/Achmage-Skills/Design-Consulting/examples/janggwang-exhibition/) (방 8개 × 상이한 감상 장치 + 3D 복도) · [Educational Harness Engineering](https://laguna821.github.io/Achmage-Skills/Design-Consulting/examples/educational-harness-engineering/) (Mode A 논증형 + 프릭션 로그) — 각각 도록/처방문/DESIGN.md/RAW-PROMPTS 전 과정 동봉. v1 계보: [골목 베이커리](https://laguna821.github.io/Achmage-Skills/Design-Consulting/examples/golmok-bakery-deck/) · [SURGE EV](https://laguna821.github.io/Achmage-Skills/Design-Consulting/examples/surge-ev/) · [Skill Landing](https://laguna821.github.io/Achmage-Skills/Design-Consulting/examples/skill-landing-ach/)

  [<img src="Design-Consulting/examples/janggwang-exhibition/assets/images/raw-08.webp" width="49%" alt="잔광 — 가상 전시 full exhibition">](https://laguna821.github.io/Achmage-Skills/Design-Consulting/examples/janggwang-exhibition/) [<img src="Design-Consulting/examples/educational-harness-engineering/assets/images/raw-01.webp" width="49%" alt="Educational Harness Engineering">](https://laguna821.github.io/Achmage-Skills/Design-Consulting/examples/educational-harness-engineering/)
- [`Card-News/insta-cardnews/examples/`](Card-News/insta-cardnews/examples) — [여름밤 카드뉴스(모바일 뷰어)](https://laguna821.github.io/Achmage-Skills/Card-News/insta-cardnews/examples/summer-night/cardnews-proof.html) + 카세로셀 PNG 8장
- [`Video-Production/examples/`](Video-Production/examples) — [4K 화이트보드 오프닝 시퀀스 mp4](https://laguna821.github.io/Achmage-Skills/Video-Production/examples/opening-001-003-master-voiced-line-trace.mp4) (47.5s, line-trace + ElevenLabs 음성 + 번인 자막) + 스틸 WebP 3장

## License

기본 라이선스는 Apache-2.0 — [LICENSE](LICENSE). 개별 스킬과 포함된 외부 코드에는 해당 폴더의 라이선스·고지가 우선합니다. kordoc-workbench는 MIT와 포함된 의존성 라이선스를 따릅니다.

Apple HIG Design은 Apache-2.0이며 Lucide 아이콘(ISC), Pretendard(OFL, CDN 링크), Apple 상표 고지는 [Product-Design/ASSET-NOTICE.md](Product-Design/ASSET-NOTICE.md)를 따릅니다. Apple Inc.와 관계없는 프로젝트입니다.

Motion Art Director 신규 코드는 MIT이며, 도감·폰트·음악·상표는 [개별 고지](Video-Production/motion-art-director/THIRD_PARTY_NOTICES.md)를 따릅니다.
