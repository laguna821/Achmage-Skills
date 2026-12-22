# 의미와 유형 선택
먼저 “독자가 무엇을 알아야 하는가”를 한 문장으로 적는다. 방향 있는 관계인지, 시간 순서인지, 포함인지, 수량인지 구분한다. 가까이 배치했다고 같은 범주가 되거나 화살표를 그렸다고 인과가 증명되지는 않는다.

## 유형 찾기
2026-10-19 공식 호환성 목록을 찾기 위한 색인이다. 키워드는 문법 진입점이며 세부 문법은 [공식 호환성](https://pele.run/compatibility)과 해당 예시를 확인한다. 이 표는 지원 선언의 색인이지 모든 문법의 실측 통과표가 아니다.

|독자의 질문|유형 / 키워드|설계 시 구분|
|---|---|---|
|어떤 경로·조건으로 진행하는가|Flowchart / graph, flowchart|인과·순서·참조를 같은 화살표로 혼용하지 않음|
|누가 어느 일을 맡는가|Swimlane / swimlane-beta|책임 주체와 시간 축|
|누가 누구에게 무엇을 보내는가|Sequence / sequenceDiagram|병렬·분기·재시도 구분|
|객체의 구조는 무엇인가|Class / classDiagram|정적 구조와 실행 흐름 구분|
|어떤 조건에 상태가 바뀌는가|State / stateDiagram, stateDiagram-v2|상태와 행동 구분|
|데이터가 어떻게 연결되는가|ER / erDiagram|키·카디널리티 보존|
|일정과 선후 의존은 무엇인가|Gantt / gantt|날짜·기간·선후·저자 지정 중요도|
|분기와 병합은 어떻게 일어났는가|Git / gitGraph|실제 이력과 비유 구분|
|전체 중 몫은 얼마인가|Pie / pie|분모와 부분합|
|개념의 포함 구조는 무엇인가|Mindmap / mindmap|포함을 진행 순서로 오해하지 않게|
|현재 작업 상태는 무엇인가|Kanban / kanban|시간 축이 아닌 상태별 묶음|
|무슨 일이 언제 있었는가|Timeline / timeline|발생 시점과 지속 기간|
|사용자는 어떤 단계를 겪는가|Journey / journey|경험 평가의 근거와 척도|
|두 기준에서 어디에 위치하는가|Quadrant / quadrantChart|축 정의·방향·비교 기준|
|값이 어떻게 변하거나 비교되는가|XY / xychart, xychart-beta|단위·축·범례·관측값|
|요구와 검증이 연결되는가|Requirement / requirementDiagram|충족 주장과 실제 증거|
|수량이 어디로 이동하는가|Sankey / sankey, sankey-beta|동일 단위·유량 보존|
|서비스와 경계는 무엇인가|Architecture / architecture-beta|실제 연결·방향·경계|
|시스템을 어떤 수준에서 보는가|C4Context, C4Container, C4Component, C4Dynamic, C4Deployment|수준별 대상과 관계를 혼합하지 않음|
|구성 요소를 어떻게 배치하는가|Block / block, block-beta|격자 위치와 관계의 의미|
|에이전트 흐름은 무엇인가|Agentflow / agentflow-beta|설계 흐름과 관측된 실행 구분|
|어떤 문자열이 허용되는가|Railroad / railroad-beta, railroad-ebnf-beta, railroad-abnf-beta, railroad-peg-beta|선택·반복·필수 구분|
|어디에 속하는 항목인가|Tree / treeView-beta|깊이와 부모 관계|
|어떤 문제 상황인가|Cynefin / cynefin-beta|분류 판단의 근거|
|가치사슬·성숙도는 어떠한가|Wardley / wardley-beta|축과 위치가 해석임을 표시|
|어떤 사건이 상태를 바꾸는가|Event modeling / eventmodeling|사건·명령·읽기 모델 구분|
|누가 어떤 기능을 사용하는가|Use case / usecase-beta|사용자 목표와 구현 구조|
|집합이 어떻게 겹치는가|Venn / venn-beta|면적을 임의로 정량 해석하지 않음|
|원인 후보는 무엇인가|Ishikawa / ishikawa, ishikawa-beta|가설을 확정 원인으로 표시하지 않음|
|비트 필드가 어떻게 나뉘는가|Packet / packet, packet-beta|범위·오프셋·길이|
|여러 축에서 어떤 특성인가|Radar / radar-beta|척도·좋은 방향 통일, 면적을 총점화하지 않음|
|계층별 규모는 얼마인가|Treemap / treemap, treemap-beta|부모·자식 합계 및 면적 의미|
|렌더러 정보를 확인하는가|Info / info|독자용 내용 도식과 구분|

## 지원 증거 읽기
- 공식: 위 목록은 조회일의 선언. 외부 Mermaid 플러그인은 별개다.
- 로컬 실험: Bento의 45개 fixture 렌더 기록은 표본 검증이다. 별칭·설정·언어 조합 전체를 보증하지 않는다.
- 시각 검토: R-013의 13계열 15예시는 특정 화면 조건의 검토다. selection 목록 전체의 시각 합격으로 확장하지 않는다.
- 새 요청: 사용 버전을 확인하고 그 요청의 문법·데이터·환경을 검증한다. supports()는 구문 유효성 검사와 다르다.

## 도식보다 다른 형식이 나은 경우
항목별 정확한 값을 비교·조회하는 작업은 표를 우선한다. 긴 원문을 읽어야 하는 작업은 텍스트를 유지한다. 연결 근거가 없으면 목록/표로 사실과 미확인을 분리한다.
상위 스킬의 기존 통계 그래프가 오차·분포·분석 의미를 더 정확히 전달하면 유지한다. 모든 표·차트의 Pele 교체를 목표로 삼지 않는다.
