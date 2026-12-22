# 적용 예: 명세를 작동으로 연결
Pele 1.6.0 기준. 호스트가 설치된 동일 버전에서 import하고, 컨테이너는 도식 자연 폭에 따라 늘어나지 않게 잡는다. 필요한 예만 사용한다.

## 색만 변경
```css
.diagram { --pele-font: Pretendard; --pele-bg:#fff; --pele-fg:#173653;
  --pele-surface:#e9f4fa; --pele-line:#356d8a; --pele-border:#6e9cb6; }
.diagram.dark { --pele-bg:#0d2036; --pele-fg:#e9f3ff;
  --pele-surface:#193752; --pele-line:#8eabc9; --pele-border:#7296bb; }
```
색 전환 버튼은 class만 변경한다. SVG 참조와 onRender 횟수를 전후 비교한다. 원문에 고정색이 있으면 의도된 예외인지 먼저 결정한다. 이 검증은 폰트 변경에 적용하지 않는다.

## 편집과 탐색
```js
import {mount} from 'pele';
await document.fonts.load('18px Pretendard');
const mounted = mount(container, source, {
  fontFamily:'Pretendard', fontSize:18,
  links:false, images:false,
  zoom:{labels:{zoomIn:'확대',zoomOut:'축소',reset:'전체맞춤'}},
  onError(error){ status.textContent = '현재 입력 오류: '+error.message; },
  onRender(){ status.textContent = '현재 입력 렌더 성공'; }
});
function update(nextSource){ mounted.update(nextSource); }
function dispose(){ mounted.destroy(); /* 호스트 listener/timer도 별도 정리 */ }
```
두 번째 update 인수는 옵션을 교체할 수 있으므로 일부 키만 전달해 나머지가 유지될 것이라 가정하지 않는다. 새 옵션 세트가 필요하면 전체 계약을 구성한다. 오류 시 mounted.error와 source를 확인한다. mounted.result는 이전 성공 결과일 수 있다.

## 하나의 의미 모델에서 여러 정적 출력
```js
import {parse,render} from 'pele';
const model = parse(source,{limit:5000,maxEdges:100}); // 예시의 작업별 한도
const widths=[960,480,320];
const outputs=widths.map(w=>render(model,{
  maxWidth:w,fontFamily:'Pretendard',idPrefix:'note-'+w+'-'
}));
const svgText=outputs[0].svg; // RenderResult.svg는 SVG 문자열
```
예시 한도를 모든 작업에 강제하지 않는다. 다운로드할 SVG의 CSS 변수·폰트 의존성을 설명하고 독립 열람 환경을 확인한다. 여러 그림을 합치면 idPrefix를 문서 전체에서 고유하게 만든다. 구조 재배치는 각 render 호출 때 수행되고 완성 SVG를 축소하는 것과 다르다.

## 호스트 복귀와 검사 실패
pagehide에서 정리하는 웹 페이지라면 BFCache pageshow(event.persisted) 복귀 때 mount와 다운로드 Blob URL을 재구성한다. 단순 SPA 탭 전환과 뒤로가기 캐시 복귀를 별도 시험한다.
테마 검증 전에 예상한 도식 개수만큼 result가 있고 error가 없는지 확인한다. 빈 SVG 배열의 every()가 true라는 이유로 성공을 표시하지 않는다. Zoom 버튼의 아이콘 SVG를 도식 개수에 포함하지 않도록 루트 .pele만 선택한다.
고밀도 개요를 너무 넓게 만들면 전체맞춤이 사실상 가는 선으로 보일 수 있다. 그룹 방향·전체 비율부터 수정하고 상세보기 버튼은 fit의 배수만이 아니라 읽을 수 있는 실제 배율(예: zoomTo(1))을 검토한다. 확대 범위와 전체맞춤의 세로 잘림도 확인한다.

## 재현 결과에 붙일 최소 정보
원문, 정확한 버전과 자산 hash, 선택한 옵션, 컨테이너 실제 폭, 폰트 로드/측정 방식, 조작 결과, 미검증 항목. 출력 코드와 검증 상태를 함께 넘긴다. 이 예를 복사했다고 실제 화면·모바일 통과를 선언하지 않는다.
