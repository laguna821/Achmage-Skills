# 공통 실행 계약

## Node와 정적 출력
`runtime/node.mjs`의 `await createNodeRenderer({canvasModule?})` → `engine.render(input, options)`를 사용한다. raw `renderDiagram`에는 실제 폭을 계산하는 measurer가 필수다.

입력은 Mermaid 문자열, `{kind:'mermaid',source,title?,description?,items?,bindings?}`, 또는 `{kind:'xy',labels,unit,series:[{type:'bar'|'line',values,items}],min?,max?}`다. XY 각 item의 key는 고유하며 value는 같은 위치의 원자료 값과 정확히 일치해야 한다. `label,detail,evidence,unit,denominator,period,group`으로 설명을 연결한다. 결측을 0으로 바꾸지 않는다. 지원하지 않는 통계군은 기존 레시피로 보낸다.

options: profile(web/slide/report/note/image), theme(light/dark), font(sametone/pretendard), width, fontSize, autoDirection, idPrefix, now, config. 동일 문서에 독립 생성한 SVG를 합칠 때 idPrefix를 고유하게 지정한다. 기본 now는 재현용 2026-10-21이며 일정의 오늘 표시가 필요하면 실제 기준일을 명시한다.

결과: ok, svg, width, height, type, source, title, description, items, diagnostics, profile,theme,font,measurement,version. 실패는 ok:false, svg:null. 오류를 정상 도식처럼 저장하지 않는다. `dataTable(items)`를 정적 HTML에 넣으면 JS 없이 원자료를 읽는다. CLI는 폰트가 포함된 SVG, 동반 HTML과 JSON 진단을 출력한다. SVG 안 웹폰트를 지원하지 않는 호스트는 PNG 경로를 사용한다.

## 브라우저
`const controller = await mountDiagram(element,input,options)` (`runtime/browser.mjs`). `update(input,options?)`, `refresh()`, `setTheme(theme)`, `setFont(font)`, `destroy()`와 result/error/source를 제공한다. `assets/brand.css`를 로드한다. HTTP localhost 또는 앱의 모듈 경로에서 사용한다. 갤러리 기본 검토 화면은 file://에서도 동작한다.

테마는 같은 SVG에 변수만 바꾼다. 폰트는 실제 FontFace 완료 뒤 재측정한다. 갱신 실패는 마지막 정상 그림과 현재 오류를 구분한다. ResizeObserver·이벤트·DOM은 destroy로 해제한다. data-key 선택은 같은 키가 남아 있을 때 갱신 후 복원한다. 원자료의 의미가 바뀌었으면 새 키를 부여한다.

## 의미 주석
`%% @key: final`은 결론/핵심 노드, `%% @interp: inference`는 해석 노드, `%% @aux: note`는 보조 노드다. 주석으로 간선을 추가·삭제하거나 기존 점선을 재해석하지 않는다. ID가 없거나 중복이면 경고한다. `%% @caption: 제목`, `%% @alt: 그림을 읽을 설명`은 정적 접근성 이름에 반영된다. 이 버전의 강조 연결은 Pele1.6.0 `pele-node[data-id]`가 있는 유형에 한정한다.

## 의존성과 출처
엔진과 폰트 해시는 PACKAGE-MANIFEST.json으로 확인한다. Node20+, 브라우저 FontFace/ResizeObserver를 사용한다. 기존 canvas 설치를 재사용하며 폰트 실패는 숨기지 않는다. 공식 API: https://pele.run/api / https://pele.run/theming. CMDS 코드는 포함하지 않는다.
# 재현 입력

[알려진 제약](known-failures.md)의 한글 Sankey·작은 treemap·좁은 XY 입력을 실제 매체 폭에서 확인한다. 정상 파일 생성만으로 제작 품질을 승인하지 않는다.
