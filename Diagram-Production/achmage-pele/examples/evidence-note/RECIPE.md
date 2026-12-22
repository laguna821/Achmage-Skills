# 근거 탐색기 이식 레시피

원래 독립 적용과 같은 정적 SVG·데스크톱/360px HTML·Markdown·방법 상세 동작을 별도 출력 폴더에 재생성한다. 새 UI 기능을 추가하지 않았다. 이 폴더를 다른 위치로 복사해 사용할 수 있다. 기존 Achmage 설치 경로나 현재 작업 디렉터리를 입력 위치로 가정하지 않는다.

필요한 기존 도구는 Node 20 이상, Pele **1.6.0**, @napi-rs/canvas, Python 3 표준 라이브러리다. 설치와 네트워크 작업을 수행하지 않는다. 폰트는 호출자가 사용할 권한이 있는 `Pretendard400.woff2`, `Pretendard700.woff2` 두 파일을 제공한다. 이 레시피에는 폰트 바이너리가 없다.

## 생성

아래 경로는 예시이며 실제 기존 파일 경로로 바꾼다. 네 플래그 모두 필수이고 기본 출력 경로는 없다. 상대 경로를 주면 호출 시 작업 디렉터리를 기준으로 해석한다. 원자료·Pele 원문·호스트 CSS/JS는 생성기 옆의 레시피 파일을 사용한다.

```powershell
node './generate.mjs' `
  --pele-module 'D:/local-deps/pele/dist/pele.js' `
  --canvas-module 'D:/local-deps/@napi-rs/canvas/index.js' `
  --font-dir 'D:/caller-fonts' `
  --out 'D:/work/evidence-output'
```

출력에는 `index.html`, `sidebar.html`, `embed-host.html`, `note.md`, 원자료·Pele 원문, `svg/`, `assets/`, manifest와 용량 기록이 생긴다. 폰트 두 파일은 `--font-dir`에서 출력 `assets/`로 복사된다. HTML은 fetch·런타임 렌더러 없이 로컬 파일에서 열 수 있다.

레시피 자체와 그 상위/하위 폴더, 또는 상위 경로에 `SKILL.md`가 있는 위치에는 출력하지 않는다. 심볼릭 링크의 기존 경로도 확인한다. 출력 위치는 레시피/스킬 설치 폴더와 분리해서 지정한다. 이 보호는 출력 위치에 대한 규칙이며 별도 설치 폴더를 탐색하거나 변경하지 않는다.

## 정적 검증

```powershell
python './validate.py' --out 'D:/work/evidence-output'
node --check './generate.mjs'
node --check 'D:/work/evidence-output/assets/evidence-explorer.js'
```

검증기는 XML, 화살촉 없는 관계, 고유 ID, 방법 연결, 정확한 수치·보정, 정성 주제, no-JS 원문, 로컬 파일 참조, 소스 복사 일치를 확인한다. `validation/static-checks.json`은 출력 폴더에만 기록한다. 원본 산출물이 있을 때 `--baseline 'D:/preserved-original'`을 추가하면 원래 전달물 13개의 바이트 일치와 원본 파일 18개의 보존 해시를 확인한다. `original-hashes.json`은 이번 독립 적용의 원본 증거이며 일반 입력 검증에는 필요하지 않다.

이 검사는 브라우저 표시·키보드·초점/스크롤 복귀·스크린리더·실제 Markdown 호스트의 통과를 뜻하지 않는다. 현재 이식성 검증에서는 브라우저를 실행하지 않았다.

## 포함된 원문

- `evidence.json`: 요청에 제공된 합성 데이터와 방법·한계.
- `claim-wide.pele`, `claim-narrow.pele`: 실제 Pele 입력. 생성기는 이 파일을 읽는다.
- `assets/evidence-explorer.css`, `assets/evidence-explorer.js`: 원래와 같은 호스트 표현·동작.
- `generate.mjs`, `validate.py`: 경로 인수를 받는 생성·정적 검증 코드.
- `rationale-validation.md`, `validation/experiment-log.md`: 전달물의 근거와 원래 적용의 수정 기록.

실제 이식 실행 결과와 한계는 상위 폴더의 `portable-validation.md`에 별도로 기록한다.
