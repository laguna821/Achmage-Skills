---
name: achmage-pele
description: "관계·과정·수량을 Pele 도식으로 설계하고 SameTone과 Achmage 색상으로 웹·발표·보고서에 적용한다. Mermaid 원고, 통계 도표, 노드 상세 탐색, hallym-kordoc HWPX 도식 연계에 사용한다."
aliases:
  - achmage-pele
tags:
  - skill
  - skill/achmage-pele
  - skill-category/visual-content-presentation
metadata:
  version: "1.0.0-rc.2"
  status: "candidate"
---
# Achmage Pele

목적과 독자의 판단에서 출발해 읽히는 도식을 만든다. Pele 1.6.0, SameTone 1.000과 공통 실행 모듈을 동봉한다. CMDS 테마·부트스트랩 코드를 포함하지 않는다.

## 제작 흐름

1. 전달할 한 문장, 원자료, 독자, 삽입할 실제 영역을 확인한다. ID·수치·분모·단위·시점·출처를 보존한다. 표가 더 정확하면 표를 선택한다.
2. [선택 기준](references/selection.md)과 `runtime/catalog.mjs`에서 해당 유형의 use/avoid/limits/fallback을 읽는다. 32종 콘텐츠와 info 진단을 구별한다. budget은 구성의 출발점이며 기계적인 노드 제한이 아니다.
3. [시각 설계](references/visual-design.md)로 주인공·읽는 순서·그룹·여백을 정한다. 실제 지면보다 큰 그림을 작게 줄여 해결하지 않는다. 좁은 화면은 재구성·분할·명시적 가로 탐색·표 중 의미를 보존하는 방법을 선택한다.
4. [공통 실행](references/runtime.md)의 `renderDiagram` 또는 `mountDiagram`을 사용한다. 기본은 SameTone 전 언어와 blue/teal/navy. `pretendard`는 명시적 호환 옵션이다. 폰트를 로드하고 실제 폭을 측정한다. 색상 전환에는 재렌더가 필요 없고 폰트 변경에는 재측정이 필요하다.
5. [매체 연계](references/surfaces.md)로 웹·발표·보고서·노트의 출력 프로필을 적용한다. 한글/HWPX 보고서의 Mermaid는 [hallym-kordoc 연결](references/hwpx.md)을 따른다. 원본 양식 편집은 한글 워크플로우가 담당하며 새 compose로 재구성하지 않는다.
6. 원자료·관계·누락 라벨을 대조한 뒤 실제 화면에서 잘림·겹침·글자 크기와 조작을 확인한다. [품질](references/quality.md), [검증 기록](evaluation-1.0.0-rc.2.md)을 참조한다. 파싱·렌더링·시각 검토·실제 호스트의 성공을 구분해 보고한다.

## 실행

```text
node scripts/render-diagram.mjs --input source.mmd --out result.svg --profile report
node scripts/build-gallery.mjs
```

명령은 이 스킬 폴더 기준이다. 설치 시 npm ci --ignore-scripts로 lockfile의 @napi-rs/canvas 0.1.100을 준비한다. 실행 중에는 자동 다운로드하지 않는다. 기존 설치는 --canvas-module 또는 ACHMAGE_CANVAS_MODULE로 명시할 수 있다. 추정 측정으로 성공 처리하지 않는다. 브라우저 실행은 canvas와 동봉 폰트를 사용한다. 내부 링크·외부 이미지는 공통 실행에서 꺼져 있다.

## 자료별 분기

- 일반 Mermaid: 원고를 기준으로 유지하고 `%% @key: ID`, `@interp`, `@aux`, `@caption`, `@alt` 주석으로 표현 의도를 전달한다. 원문의 점선 의미는 바꾸지 않는다. 고정색 style/classDef/linkStyle은 테마를 방해하므로 명시적 예외가 아니면 피한다.
- 통계: JSON/계산 결과를 기준으로 유지한다. 공통 XY 입력은 [실행 계약](references/runtime.md), 나머지 기존 18개 분석·의미 레시피는 [분석군별 계약](references/social-science-suite.md)·[과학 분석](references/scientific-analysis.md)을 읽는다. 모든 분석을 Mermaid로 바꾸지 않는다.
- 상세 탐색: 기존 `assets/explorer.mjs`와 정확한 data-key 바인딩을 재사용한다. [상호작용](references/interaction.md), [근거 탐색기](examples/evidence-note/RECIPE.md)를 조건에 맞게 읽는다.
- 복합 편집·학술 재현: [편집](references/editorial.md), [학회 벤치마크](references/conference-benchmark.md), [제품 연결](references/frontend-products.md)을 필요한 범위에서 읽는다.

이전 평가 문서와 예제는 버전별 증거다. 그 안의 Pretendard 기본값·선택적 측정·미설치 상태는 0.8.1 당시 기록이며 새 공통 경로의 기본값이 아니다. 기존 자료의 폰트·엔진 고정은 요청 없이 변경하지 않는다.

## 전달

원본과 생성 결과, 선택 이유, 실제 검사 결과, 남은 제약을 전달한다. HWPX 작업은 HWPX만 기본 전달하고 중간 SVG·PNG·원고는 작업 증거로 보존한다. 문서 본문의 기관·양식·서체 계약은 상위 스킬이 소유한다. 사용자가 명시한 브랜드와 형식이 우선한다.

## 여러 매체 갱신
원고 하나에서 여러 출력을 유지하려면 [프로젝트 갱신](references/project.md)을 읽고 build/status/update를 사용한다. current.json이 가리키는 검증된 세대만 전달한다. 기존 발표 엔진 고정과 사람이 수정한 결과를 보존한다.
