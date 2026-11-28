# 읽기 원고 규격

저장할 JSON은 다음 구성이다. 원고의 해설 문장은 `claims`에 한 번만 작성하고, 다른 항목은 ID를 참조한다. 렌더러가 해당 문장 뒤에 정확한 링크를 붙인다. 전체 테스트는 출처의 실제 뒷받침과 독자의 이해를 따로 평가한다.

| 필드 | 내용 |
|---|---|
| `title` | 성도가 읽을 제목 |
| `opening` | `{"question":"…","claimIds":["c1"],"evidence":[{"verseId":"GAE:LUK.11.3","quote":"날마다 일용할 양식을 주시옵고"}]}` |
| `checks` | 키는 `word, context, parallel, cross_testament, usage, tradition`. 각각 `{"status":"used|checked|not_applicable|unresolved","note":"무엇을 확인했는가","sourceIds":["…"]}`. 적용하지 않은 이유도 남긴다. `used`에는 근거 ID가 필수다. |
| `sources` | 실제로 읽은 출처 배열. 각각 `{"id":"s1","kind":"scripture|original|translation_note|scholarship|kbs_note|catechism|confession|denominational_standard|commentary","title":"…","url":"https://…","locator":"절·항·절 제목","observation":"직접 읽은 근거를 짧게 재서술"}`. 공식 입력에서 `base`와 필요한 경우 `comparison` ID가 이미 제공된다. |
| `claims` | `{"id":"c1","text":"…","kind":"text|lexical|history|relation|tradition|application","anchor":"장절 또는 표현","sourceIds":["base"],"certainty":"explicit|supported|possible|unresolved"}`. 논쟁할 만한 구절 연결이면 `relation` 객체를 추가한다. |
| `routes` | 더 읽을 분기 배열. 각 항목은 `{"kind":"parallel","question":"…","claimIds":["c2"]}`. kind는 checks의 여섯 키 중 하나이고 실제 질문과 답을 보인다. |
| `views` | `{"catholic":[…],"protestant":[…]}`. 각 항목은 `{"tradition":"…","grounding":"direct|principle|unverified","claimIds":[…],"note":"…" }`. `unverified`에는 확인한 범위와 이유를 기록한다. `direct`는 해당 본문·평행 전승의 직접 해설에 사용하고 주석이 다룬 위치를 밝힌다. `principle`은 해당 문헌의 교리·해석 원칙을 이 구절에 적용했음을 밝혀 쓴다. |

관계는 `"relation":{"type":"context|parallel|direct_quotation|possible_allusion|thematic|usage|reception","target":"판본을 붙인 장절 또는 문헌","reason":"무엇을 어떻게 비교하며 확인하는가"}`로 기록한다. 독자가 참고한 대목을 직접 확인할 수 있게 주장에는 원본문과 비교 자료를 연결한다. 전체 사용 횟수를 말할 경우 `"usage":{"lemma":"…","corpus":"판본과 범위","matches":["장절 1","장절 2"]}`를 추가한다. 파일에 적힌 모든 결과는 다시 확인할 수 있어야 한다. 번역 비교에서 본문 차이가 해석을 바꾸는 경우 두 역본의 단위 정보와 실제 표현을 확인한 후 설명한다.

`views`의 적용·독법은 확인한 문헌부터 읽는다. 본문을 바탕으로 독자에게 제안하는 적용은 `application` 문장으로 표시하고 전통의 직접 주장을 대신하지 않는다. 검토자가 확인해야 할 강한 주장은 실제 표현을 짚는다. 비교할 근거가 없는 부분은 성도 화면에서도 ‘이 자료에서 직접 확인할 수 있는 설명을 찾지 못했습니다’처럼 범위를 명시한다.

교단이 채택한 교리 표준이나 그 채택을 밝히는 공식 문서는 `denominational_standard`를 쓴다. 주해는 `commentary`로 두고 적용 근거가 되는 교단의 채택 문서를 함께 인용할 수 있다.

첫 답에 필요한 증거는 `opening.evidence`에 적는다. 기준 판본 `passage.json`에서 1–4개의 절 ID와 각 절의 연속 문구를 고른다. 발췌 합계는 25어절 이내다. 주어·부정 표현·말하는 사람이 바뀌어 오해할 수 있는 곳은 함께 남긴다. 예를 들어 같은 지시가 세 번 나오는 것이 첫 답의 근거라면 세 절에서 해당 지시를 하나씩 고른다. 렌더러는 실제 원문에 그대로 들어 있는 문구만 보여주고 발췌 밖의 문자는 말줄임표로 표시한다.

본문 확인에 실패하거나 입력 붙여넣기와 대조 결과가 일치하지 않으면 렌더링을 보류한다. 본문은 확인했지만 일부 해석의 방향을 확정하기 어려우면 첫 화면은 근거가 확인된 문장으로 쓰고, 필요한 미확인을 질문의 답에 기록한다.
