# hallym-kordoc 연계

이 문서는 호환되는 문서 도구가 설치된 환경에서의 연계 규약이다. 독립 Pele 설치만으로 한글 문서 도구나 MCP가 연결되지는 않는다.

한글/HWPX 보고서 작성에 과정·관계·구조·수량 도식이 필요하면 이 스킬을 함께 사용한다. 스킬 이름을 사용자가 다시 말할 필요는 없다. 문서 라우팅·원본 양식 보존·작성·검증은 설치된 hallym-kordoc과 document_prepare → document_execute → document_validate가 담당한다.

## 원고 한 번, 도식 한 번
compose의 markdown/markdownFile 또는 sections 본문에 Mermaid fenced block을 둔다. 설치된 연계는 compose 직전에 원문을 읽어 report 프로필과 SameTone으로 SVG를 만들고, 그 SVG를 2배 PNG로 변환한다. 블록을 이미지 참조로 바꾸고 images 매핑을 기존 kordoc 실행기로 전달한다. 별도 PNG를 사용자가 만들 필요가 없다.

`%% @caption: 도표 제목`, `%% @alt: 핵심 내용과 한계`를 원문 안에 쓴다. 원문 mmd·SVG·PNG와 sourceSha256/svgSha256/pngSha256·서체 해시는 outputDir-pele-assets/manifest.json에 보존한다. 같은 원고의 여러 블록은 각각 처리한다. 비Mermaid 코드, 기존 이미지, 단순 텍스트 수정은 그대로 둔다.

compose 선택 옵션은 `pele:{font:'sametone',theme:'light',width:680,canvasModule?:ABS}`다. 명시적으로 원문 코드 자체를 싣는 요청이면 `pele:false`. 이미지 변환 오류가 나면 보고서를 성공 처리하지 않는다. 한글 Sankey처럼 지원하지 않는 입력은 표/다른 도식으로 고친 뒤 새 작업으로 실행한다. 원문을 영문화하거나 내용을 버리지 않는다.

HWPX에는 PNG가 들어가므로 도형 개별 편집은 제공하지 않는다. 변경은 보존한 Mermaid를 수정해 다시 생성한다. 문서 본문의 폰트와 기관 양식은 kordoc이 유지하고 도식 내부는 요청한 SameTone을 사용한다. 공식 서식·소속을 임의로 만들지 않는다.

## 설치 범위

독립 설치에는 `runtime/hwpx.mjs`의 Mermaid 변환 모듈이 포함된다. 문서 생성과 보존 편집에는 그 모듈을 호출하는 별도 실행기가 필요하다. 기존 문서 스킬의 코드를 임의로 변경하지 않는다. 연결이 없는 환경에서는 원본과 SVG 또는 PNG를 전달한다.

기존 HWPX 양식에 새 그림을 삽입하는 요청은 이 compose 연결만으로 충족되지 않는다. 원본 편집 기능의 지원을 확인하고 원본을 재작성하지 않는다. 최종 사용자에게는 기본 HWPX만 전달한다. native 재열기와 시각 조판 검수 상태를 구별한다.
