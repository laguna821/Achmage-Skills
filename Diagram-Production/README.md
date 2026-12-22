# Achmage Pele · 1.0.0-rc.2

Mermaid로 쓴 흐름도나 시퀀스 다이어그램, JSON에 담긴 통계값을 독자가 볼 화면에 맞게 그립니다. 한 원고에서 웹용 HTML, 발표용 SVG, 보고서용 PNG를 만들고, 원고를 고쳤을 때 직접 편집한 출력 파일이 있으면 덮어쓰기 전에 멈춥니다.

[**도식 갤러리 열기**](https://laguna821.github.io/Achmage-Skills/Diagram-Production/achmage-pele/gallery/) · [스킬 원본](achmage-pele/SKILL.md) · [검증 범위](VALIDATION.md)

갤러리에서 유형을 고르고 **원본 Mermaid**를 펼치면 예제를 복사할 수 있습니다. 출력 폭을 360, 768, 1440px로 바꿔 보고 같은 그림을 밝은 배경과 어두운 배경에서 비교해 보세요. 32가지 도식과 엔진 정보를 보여 주는 진단 화면이 있습니다.

## 설치

기본 도식 제작에는 **Node.js 20 이상과 npm**이 필요합니다. Pele 1.6.0 엔진과 SameTone·Pretendard 글꼴은 폴더에 포함되어 있습니다. Achmage OS나 별도 문서 앱 없이 쓸 수 있습니다.

### 필요한 폴더만 받기

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/laguna821/Achmage-Skills.git
cd Achmage-Skills
git sparse-checkout set Diagram-Production
cd Diagram-Production/achmage-pele
npm ci --ignore-scripts --no-audit --no-fund
```

AI 앱에서 사용하려면 `achmage-pele` 폴더 전체를 해당 앱의 스킬 디렉터리에 복사하고 그 위치에서 위의 `npm ci` 명령을 실행하세요. 다른 운영체제에서 받은 `node_modules`는 복사하지 마세요. [설치와 복원 안내](achmage-pele/INSTALL-AND-ROLLBACK.md)에 기존 설치를 보존하는 방법을 적었습니다.

### Claude Code에서 플러그인으로 설치하기

```text
/plugin marketplace add laguna821/Achmage-Skills
/plugin install achmage-pele@achmage-skills
```

플러그인 설치 후에도 도식을 생성하려면 설치된 `achmage-pele` 폴더에서 위의 `npm ci` 명령으로 글꼴 측정 모듈을 준비하세요. 스킬 실행 중에는 의존성을 자동으로 내려받지 않습니다.

## 한글 흐름도 그리기

`achmage-pele` 폴더에서 다음 명령으로 [첫 예제](achmage-pele/examples/first.mmd)를 실행합니다.

```sh
node scripts/render-diagram.mjs --input examples/first.mmd --out out/first.svg --profile report
```

`out/first.svg.html`을 브라우저에서 열면 **원고 작성 → 사실 확인 → 발행** 순서와 원문이 보입니다. `out/first.svg`는 글꼴을 내장한 그림이고 `out/first.svg.json`에는 크기와 진단 결과가 들어 있습니다.

직접 만든 `.mmd` 파일을 `--input`에 지정해도 됩니다. 예를 들어 앱에는 이렇게 요청할 수 있습니다.

> 회의록에서 확정된 단계만 뽑아 한글 흐름도로 그려 줘. 제안 단계는 별도로 표시하고, 보고서용 SVG와 원본 Mermaid를 함께 줘.

## 용도별 안내

- [도식 선택 기준](achmage-pele/references/selection.md)과 [알려진 제약](achmage-pele/references/known-failures.md)에서 유형과 대안을 확인합니다. 한글 Sankey 입력은 이 버전에서 지원하지 않습니다.
- [통계 데이터와 브라우저 사용법](achmage-pele/references/runtime.md)은 XY 데이터의 값과 식별자를 맞추는 방법, 글꼴과 테마를 바꾸는 방법을 설명합니다.
- [여러 매체에 함께 반영하기](achmage-pele/references/project.md)에서 `build`, `status`, `update`, `recover` 명령을 확인할 수 있습니다.
- [한글 문서 연계](achmage-pele/references/hwpx.md)에는 호환되는 문서 도구가 따로 필요합니다. 이 후보판에는 한글 문서 앱이나 자동 설치기가 들어 있지 않습니다.

## 배포 범위와 출처

독립 도식 스킬의 **공개 후보판**입니다. 저장소의 소스 폴더에서 설치할 수 있습니다. 실제 기기와 문서 앱의 검증 범위는 [검증 기록](VALIDATION.md)에 구분해 두었습니다.

[스킬 라이선스](achmage-pele/LICENSE) · [Pele 엔진 라이선스](achmage-pele/vendor/pele/LICENSE) · [글꼴과 외부 코드 고지](achmage-pele/THIRD-PARTY-NOTICES.md) · [파일별 SHA-256](achmage-pele/PACKAGE-MANIFEST.json)
