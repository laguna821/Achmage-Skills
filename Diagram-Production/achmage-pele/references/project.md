# 여러 매체의 보존 갱신

원고의 Mermaid 블록에 고유한 %% @id: process 같은 주석을 넣는다. JSON 통계는 diagrams[].input 또는 sourceFile + format:json으로 유지한다.

프로젝트 JSON은 schemaVersion:1, manuscript 또는 diagrams, outputs, outputDir를 받는다. 각 outputs 항목은 diagramId, path, format(svg/png/html/hwpx), profile(web/slide/report/note/image), width, theme, font를 갖는다. 사용자 파일은 직접 덮어쓰지 않는다.

node scripts/project.mjs build project.json
node scripts/project.mjs status project.json
node scripts/project.mjs update project.json
node scripts/project.mjs recover project.json

성공한 현재 결과는 outputDir/current.json의 files에 있다. 각 생성물은 generations/<id>/ 아래에 보존된다. 실패한 후보는 .stage-<id>로 남고 현재 포인터는 바뀌지 않는다. 동시 실행은 .build-lock으로 거부한다. 수동 수정·삭제가 있으면 OUTPUT_CONFLICT로 중단한다. 파일과 원고의 변경 이유를 확인한 뒤 새 프로젝트 사본에서 작업한다.

HWPX는 기존 그림을 교체하는 출력이다. hallymModule은 hallym-kordoc/scripts/preserving-edit.mjs, pythonExecutable은 Python 3.11+ 실행 파일이다. input, sourceSha256, target은 hallym inspect가 돌려준 문서/그림 값이다. 그림은 원래 틀에 여백을 넣어 비율을 보존하며 minFontPt 기본 8 미만이면 거부한다. 본문은 새로 조판하지 않는다.

이 명령의 HTML은 설명과 원자료 표를 포함하는 정적 도표다. 기존 탐색형 웹에는 mountDiagram을 사용한다. 발표 엔진이나 보고서 전체의 임의 파일을 자동 수정하지 않는다. 호스트는 current.json의 새 자산을 적용하고 자기 검증을 수행해야 한다.

기존 HTML의 지정 영역만 갱신하려면 format:html-host, input을 사용한다. 유일한 <!-- pele:도표ID --> 와 <!-- /pele:도표ID --> 사이만 교체하며 나머지는 보존한다. 발표 프로필은 enginePin.rendererPath와 packageSha256을 요구한다. 이 핀은 기존 엔진 기록이며 호스트 전체의 렌더 검증을 대신하지 않는다.

recover는 기록된 소유 프로세스가 사라진 잠금만 해제한다. 살아 있는 프로세스와 소유 기록 없는 잠금은 해제하지 않는다. 이전 정상 세대와 중단된 후보를 보존한다.
