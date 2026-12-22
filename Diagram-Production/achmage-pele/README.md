# Achmage Pele 1.0.0-rc.2

Mermaid 원고와 통계 데이터를 웹·발표·보고서용 도식으로 만드는 독립 실행 후보판입니다. Pele 1.6.0 엔진, SameTone과 Pretendard 글꼴, 유형별 갤러리와 실행 도구를 포함합니다.

1. Node.js 20 이상과 npm을 준비하고 이 폴더에서 `npm ci --ignore-scripts --no-audit --no-fund`를 실행합니다.
2. `npm test`로 글꼴과 도식 생성이 작동하는지 확인합니다.
3. 설치 없이 예시만 보려면 [갤러리](gallery/index.html)를 브라우저에서 엽니다. 예시를 선택하면 원본 Mermaid를 펼쳐 볼 수 있습니다.

```sh
node scripts/render-diagram.mjs --input examples/first.mmd --out out/first.svg --profile report
```

`out`에 SVG, 원문이 포함된 HTML, 진단 JSON이 생깁니다. [스킬 사용법](SKILL.md) · [설치와 복원](INSTALL-AND-ROLLBACK.md) · [프로젝트 갱신](references/project.md) · [검증 범위](evaluation-1.0.0-rc.2.md) · [라이선스와 출처](THIRD-PARTY-NOTICES.md)
