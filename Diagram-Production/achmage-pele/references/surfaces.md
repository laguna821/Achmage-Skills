# 같은 원본에서 매체별 출력

| 프로필 | 기본 폭/글자 | 사용 경로 |
|---|---|---|
| web | 960/18 | 정적 SVG; 편집·동기화가 필요할 때 mountDiagram |
| slide | 1200/24 | 사전 SVG, 자동 방향 변경 꺼짐. 실제 장표 영역을 width로 전달 |
| report | 760/18 | 사전 SVG + 설명/표. HWPX 삽입은 같은 SVG에서 PNG |
| note | 640/18 | 호스트 Mermaid 호환 확인, 불일치하면 SVG/설명 |
| image | 960/20 | SVG에서 2배 PNG; 이미지에도 설명 제공 |

기존 발표 엔진과 deckId/해시를 유지하고 도식 asset만 삽입한다. 새 발표는 fresh presentationPolicy를 읽는다. 이 패키지의 slide 프로필 테스트는 전체 발표 엔진의 present/read/fit·PDF 통과를 뜻하지 않는다.

PNG: `runtime/raster.mjs`의 `rasterize(renderResult, engine.canvasModule)`은 이미 배치한 SVG를 변환한다. 이미지 변환을 새로운 레이아웃이나 별도 데이터 분석으로 취급하지 않는다. 긴 도식은 무조건 축소하지 말고 지면 분할을 설계한다.

노트 앱의 Mermaid 버전과 Pele 엔진은 별개다. catalog의 noteCompatibility를 확인하고 미검증 앱의 지원을 약속하지 않는다. 블로그/뉴스레터는 실제 본문 폭과 이미지 전달 경로에서 확인한다. 자동 공개 업로드는 포함하지 않는다.
