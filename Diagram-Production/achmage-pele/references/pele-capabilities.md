# Pele 기능 선택과 적용
기준: Pele 1.6.0 설치 API와 2026-10-19 공식 문서. 버전이 바뀌면 해당 계약을 재확인한다. Mermaid 문법을 쓰는 렌더러이며 새로운 전용 도식 문법의 집합으로 설명하지 않는다.

## 주장 구분
- **문서상 배치 차이**: 외부에 연결된 하위 그룹의 direction을 유지한다. Mermaid 공식은 외부 연결 시 하위 방향이 부모 방향을 상속하는 제한을 설명한다. 같은 원문·고정 버전·레이아웃 설정으로 실증하기 전에는 문서상 차이라고 쓴다.
- **Pele 기본 API**: CSS 변수 테마, 폭 적응, mount/zoom/모델 재사용. 다른 엔진에 호스트 코드를 추가해 구현할 수 없다는 뜻이 아니다.
- **공통 능력**: SVG, 도식 유형, class/style, 링크, 아이콘 자체를 Pele 독점으로 주장하지 않는다. 문법 파싱 성공은 시각적 우월성 증거가 아니다.

## 기능을 선택하는 표
각 행은 필요한 경우에만 읽고 적용한다. ‘확인’은 자동 통과 선언이 아닌 요청의 테스트 기준이다.

|기능 / 사용 조건|적용 위치|실패 조건·확인|
|테마 전환: 기존 페이지/노트 색을 따라야 함|호스트 CSS --pele-bg/fg/surface/line/border/series-*|themeVariables 색은 적용 안 됨. 원문의 고정색 style/classDef는 테마보다 우선. 색만 바꾼 뒤 SVG identity와 렌더 횟수 유지·대비 확인|
|요소 강조: 현재 판단/근거를 드러냄|공식 pele-node/edge/label 및 data-id CSS|호스트 선택 상태를 표현한다. 관계를 바꾸지 않고 색 외 라벨도 유지. 강조 기능을 Pele 자동 의미 해석으로 주장하지 않음|
|좁은 영역: 노드·라벨을 모두 읽어야 함|render maxWidth 또는 mount의 컨테이너 폭|responsive 축소와 구조 재배치는 별개. autoDirection/directionBreakpoint 선택. 순서·방향 자체가 의미면 autoDirection:false 검토. 지원 유형도 maxWidth 초과 가능|
|복합 그룹: 내부와 외부 읽기 방향이 다름|flowchart subgraph direction + 교차 연결|부모 방향·각 그룹 방향·외부 간선을 함께 확인. 노드 수/관계 집합과 원문 대조|
|고밀도 탐색: 개요와 세부가 모두 필요|mount zoom 또는 정적 SVG에 enableZoom|auto는 축소 시 활성. always/maxScale/한국어 labels 선택. 버튼·키보드·초기화·실기기 핀치를 각각 확인. 단순 정적 그림에 탐색 약속 금지|
|현장 편집·갱신|mount → update(source), error/onError/result|update는 오류를 throw하지 않을 수 있음. 마지막 정상 그림이 현재 입력의 성공을 뜻하지 않는다. 오류→정상 복원 시험|
|폭·폰트·숨김 탭 변경|mount 자동 관측, 필요 시 refresh|폰트는 색과 달리 재측정 필요. 로드된 폰트와 fontFamily/--pele-font를 일치. 숨긴 탭 표시 후 실제 그림 확인|
|컴포넌트 교체·종료|Mounted.destroy, Zoom.destroy + 호스트 정리|destroy는 SVG를 남긴다. 직접 만든 이벤트·타이머·Blob URL은 호스트가 별도 해제. 반복 전환 후 중복 호출 검사|
|한 원문 여러 출력 폭|parse(source) 한 번 → render(model,options)|parse 시 limit/maxEdges/config 지정. 출력마다 고유 idPrefix. 정적 SVG는 제작 당시 배치이며 런타임 적응 없음|
|가벼운 초기 로드|pele/core+register 또는 pele/lazy|같은 entrypoint에서 supports/등록 상태 관리. lazy 로딩 실패·유형 전환 처리. 전체 번들로 만든 데모를 분할 로딩 증거로 쓰지 않음|
|렌더 환경·사용자 글꼴|브라우저 canvas / 서버 내장 너비표 / 필요 시 measurer|실측과 추정 구분. measurer의 bold/italic/mono 플래그와 실제 font 일치. Node 성공을 한글 화면 가독성 통과로 바꾸지 않음|
|문법 진입·오류 안내|detectType/supports → parse/render → PeleError|supports는 문법검사가 아니다. unsupported/syntax/semantic/limit를 구별하고 오류문은 textContent. 정상 사례만으로 복구 성공 주장 금지|
|노트·URL 탐색|RenderResult.links + 호스트 라우팅|internal:true의 href는 URL 아닌 노트명. 허용된 노트/스킴으로 연결. 공개 회차/사용자 범위 필터는 렌더 이전 수행|
|아이콘·이미지·외부 입력|검증된 icons resolver, images/links/스킴, mount sanitize|icons 반환 SVG는 미필터링. 외부 이미지는 네트워크 요청. 신뢰하지 않는 원문에 렌더 옵션을 맡기지 않음. 입력 한도는 실행시간 제한이 아님|
|다중 도식·시간 의존 산출물|idPrefix, Gantt now, 호스트 캡션|ID 충돌과 기준일 변화 방지. URL 링크·accessibility title/description·대안 텍스트를 출력 환경에서 확인|

## 실행 책임
이 스킬은 설계와 적용 지침을 제공한다. 프론트엔드·Presentation·문서 스킬이 실제 페이지·장표·파일을 구성한다. 정적 전달을 먼저 검토하되 편집/탐색 요구가 있으면 런타임 계약을 명시한다. API 예시를 포함해도 새 렌더러나 자동 활성화 기능을 설치하지 않는다.

## 실험에서 얻은 현재 증거
pilot-02의 장면 01~07은 폭 적응, 그룹 배치, 테마, 확대, 오류 복원, 링크, 모델 재사용을 대상으로 한다. 링크 예시는 일반 fragment이며 internal 노트명의 실증이 아니다. 전체 번들 사용으로 core/lazy는 미실증. 사용자 measurer·아이콘·sanitizer·실기기 핀치도 별도 확인이 필요하다. 최종 실행/화면 상태는 패키지의 evaluation-0.2.md를 따른다. 이 표의 모든 행을 시험했다고 주장하지 않는다.

근거: [API](https://pele.run/api), [테마](https://pele.run/theming), [호환성](https://pele.run/compatibility), [보안](https://pele.run/security), [Mermaid 그룹 방향 제한](https://mermaid.js.org/syntax/flowchart.html#direction-in-subgraphs). 초기 실험 R-001.
