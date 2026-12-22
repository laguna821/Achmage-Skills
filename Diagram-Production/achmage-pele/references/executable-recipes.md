# 실행 예제와 재사용 코드
글·방법·근거를 Markdown/좁은 영역에 섞는 요청은 [근거 탐색기 이식 레시피](../examples/evidence-note/RECIPE.md)를 먼저 검토한다. 비교할 수 없는 추정량을 차트 하나로 합치지 않는 실제 선택 과정은 [독립 적용](fresh-application.md)에 있다.

Node 기본 모듈과 호출자가 이미 준비한 Pele **1.6.0**으로 실행한다. 스크립트는 자동 설치하지 않는다.

```text
node scripts/build-examples.mjs --pele-module /absolute/pele/dist/pele.js --out /absolute/output
node scripts/check-examples.mjs --pele-module /absolute/pele/dist/pele.js --out /absolute/output
python scripts/check-svg.py /absolute/output/svg/single-0.svg
```

출력: single, narrow, detail, linked, theme, notes의 HTML, 정적 SVG, 원문/설명 JSON, manifest, 증분 측정. 좁은 영역 예제만 편집용 Pele 런타임을 읽는다. 정적 예제는 제작 시 생성한 SVG와 공통 호스트 코드로 작동한다. HTML에 원자료 표를 미리 넣어 JS 없이도 의미를 읽을 수 있게 한다. 런타임 예제는 상대 assets가 함께 필요하다.

## 무엇을 재사용하나
- assets/explorer.mjs: 이미 연결된 data-key와 설명 자료로 선택·Enter/Space·팝업·초점 복귀·관련 개체 강조·고정2개·초기화·정적 확대를 제공한다.
- assets/live.mjs: 호출자가 제공한 mount로 현재 오류/이전 정상 그림을 구분하고 update·숨김 복귀·종료를 처리한다.
- assets/theme.css: 상위 디자인으로 치환할 수 있는 의미 색과 상태 토큰. 선택의 stroke를 텍스트에 상속하지 않는다.
- scripts/bind-svg.mjs: Pele1.6.0의 생성 SVG에 한정한 ID/XY 어댑터. 외부 SVG 정화기나 범용 XML 파서가 아니다.
- scripts/measure.mjs: 리소스별 raw/gzip9. file,role 배열은 측정 스크립트의 로컬 입력 관례다.

예제의 item은 key,label,detail,evidence를 사용하고 필요하면 value,unit,denominator,period,group을 더한다. 다른 스킬의 자료를 이 형태로 강제하지 말고 연결 단계에서 변환한다. 같은 개체의 그룹과 개별 관측의 키를 구분한다.

## 데이터 교체
1. 실제 원자료·산식·설명을 함께 바꾼다. 완료율은 completed/received로 계산하고 분모가0/미확인이면 숫자를 만들지 않는다.
2. bindById는 class와 data-id가 정확히 하나일 때만 연결한다. 반복 라벨은 별도의 유일 ID 정책이 필요하다.
3. bindXY는 계열 순서·종류·개수·x방향·값/좌표 관계를 검사하는 제한된 어댑터다. 결측·로그축·음수 누적·재정렬·다른 버전은 별도 검증 대상이다. 모양이 같거나 값이 전부 같으면 좌표만으로 의미 대응을 증명할 수 없으므로 원문 배열/축 라벨 대조를 남긴다.
4. 고밀도로 점이 생략되면 연결을 거부한다. 명시적으로 listOnlyKeys를 넘겨 원자료 목록만으로 정확하게 선택하거나 검증된 다른 어댑터를 제공한다. 조용히 다른 점에 설명을 붙이지 않는다.
5. 생성 SVG는 Python 표준 XML 검사와 실제 화면을 함께 확인한다. 바인딩 성공이 미감·접근성 통과는 아니다.

## 상위 환경
이 코드는 예제용 재사용 자산이다. 페이지 레이아웃·Presentation 모드·PDF·실제 Obsidian 노트 라우팅은 상위 스킬이 담당한다. 내보낼 때 출력 위치·자료 공개 범위·폰트를 상위 계약에 맞춘다. 설명 자료는 textContent로 삽입하고, 외부 SVG를 받을 때는 별도의 호스트 검증 경계를 둔다.


생명주기 callback의 단위 회귀는 node scripts/check-live.mjs로 실행한다. 실제 attachLive 함수를 사용하지만 브라우저의 BFCache를 재현한 것은 아니므로 실기 결과와 구분한다. 독립 다운로드 SVG는 정적 title/desc와 데이터 ID를 남기고, button/tabindex는 attachExplorer가 실제 연결될 때만 추가한다.
## 0.5 미감 비교 예제
정교한 제작·환경 프로필 실험은 `scripts/build-craft.mjs`로 생성한다. Pele1.6.0 모듈과 출력 디렉터리를 지정한다. 선택적으로 `--font-dir`(PretendardVariable.woff2, AchmageSameTone-1.000.woff2)과 설치된 `@napi-rs/canvas/index.js`의 `--canvas-module` 경로를 함께 주면 실제 폰트로 측정한다. 폰트가 없는 기본 실행은 추정 메트릭임을 manifest에 기록한다. 패키지는 canvas나 폰트를 자동 설치하지 않는다.

```text
node scripts/build-craft.mjs --pele-module ABS/pele/dist/pele.js --out ABS/output
node scripts/check-craft.mjs ABS/output
```

출력은6과제×4조건+3변형의27개HTML, 고정 원자료, SVG, manifest, 용량 내역이다. 대조군은0.4스타일과배치조건의 통제 재현이다. 포트폴리오 폰트는 상위 환경에서 제공한다. 별도SVG 파일은 독립용 스타일을 포함하며 인라인SVG보다 크다. 이 실험 생성기는 새 렌더러나 Presentation 엔진 통합 API가 아니다.
