# 3판의 학습 원고

입력 `passage`는 2번 본문 파일이다. `--evidence`에 관련 장절을 더한다. 한 원고에서 Markdown과 단일 HTML을 만든다. 버전 1·2 원고는 해당 렌더러로 처리한다.

| 필드 | 값 |
|---|---|
| `schemaVersion`, `title`, `case` | `3`, 독자가 읽을 제목, 재독을 이끌 생활 질문. |
| `sources` | `[{id,kind,title,locator,url,observation,tradition?}]`. 기존 [출처 종류](manuscript.md)를 쓴다. 역사 자료에는 `scholarship`을 쓴다. 교단 문헌에는 해당 코스 ID를 `tradition`에 넣는다. |
| `primer` | 순서대로 `word, phrase, sentence, context, cross`인 `[{kind,title,items,quiz?}]`. |
| `history` | `[{id,title,body,scope,sourceIds,related?}]`. `scope`는 `historical` 또는 `textual`. `body`는 배열에 넣은 문단들. 역사적 사실을 제시하는 경우 해당 사실을 확인한 자료를 붙인다. `textual`은 성경의 장면·장르를 읽거나 당시 자료를 확보한 범위를 밝힌다. |
| `courses` | `[{id,intro,reread,phases}]`. ID `catholic`, `presbyterian`, `lutheran` 중 확인한 문헌이 있는 코스를 넣는다. 루카 파일럿은 세 코스를 갖춘다. |
| `usage` | 선택 `[{report,examples,note}]`. 2판 [코퍼스 검색 규격](article.md)과 같은 `report`와 실제 절의 발췌·풀이 배열을 쓴다. `note`에는 검색 수치에서 무엇을 확인했는지를 쓴다. |
| `cover` | 선택 `{alt,credit,url}`. 로컬에서 사용할 수 있는 JPEG/PNG를 `render --cover FILE`로 넣으면 HTML에 포함된다. |

## 비교할 본문

`primer[].items`는 서로 다른 `id`를 갖는다. 다섯 읽기 단위마다 최소 한 개를 쓴다.

```json
{
  "id": "recipient",
  "title": "받는 사람",
  "focus": [
    {"verseId": "GAE:LUK.11.3", "quote": "우리에게"},
    {"verseId": "KJV:LUK.11.3", "quote": "us"},
    {"verseId": "SBLGNT:LUK.11.3", "quote": "ἡμῖν"}
  ],
  "first": "이 문장에서 양식을 받는 사람은 복수다."
}
```

- `quote`는 실제 절 안의 연속 문자열이다. 같은 글자가 반복되면 절 안에서 왼쪽부터 세어 `occurrence`에 1부터 명시한다. 단어는 실제 단어 경계에 맞춘다. 여러 위치에 흩어진 표현은 같은 `verseId`와 각자의 `quote`를 반복한다. 렌더러는 판본·구절 순서와 발췌 위치를 검증한다.
- 기준 절과 영어·원전의 실제 대응을 `focus`에 함께 쓴다. 확인 상태가 `unavailable`이면 이유가 자동으로 표시된다. 판본은 확인했으나 해당 말의 직접 상대가 없을 때에는 `unpaired: [{baseId,role,reason}]`의 `role`에 `english` 또는 `original`을 넣는다. 원문 전체와 뜻을 알고 난 뒤 선택한다.
- 한국어 전문 인용 조건이 제한된 경우 `{"verseId":"…","summary":"한국어 풀이"}`를 쓴다. 한국천주교주교회의 성경은 이 패키지에서 풀이와 공식 링크로 제공한다. 영어와 원전은 해당 판본 표기로 제공한다.
- `context` 항목과 `cross` 항목에는 `related:[{verseId,quote|summary}]`와 `relation:{type,reason}`을 쓴다. `context`는 이웃 문맥의 다른 절을 링크한다. `cross`의 유형에는 `parallel`, `direct_quotation`, `possible_allusion`, `verbal_echo`, `thematic`, `usage`, `reception`을 쓸 수 있다. 관계를 확인할 수 없는 교차 카드에는 `scopeNote`에 어디까지 조사했는지 쓰고 `related`와 `relation`을 생략한다.
- 선택 `sourceIds`에는 실제 번역 주석 등 추가 출처를 쓴다. 성경 절은 자동으로 원문과 출처를 연결한다. 그 절을 문단 출처로도 쓰려면 `v_GAE_LUK_11_3`처럼 절 ID의 기호를 밑줄로 바꾼다. 기준 범위의 시작은 `base`로도 링크한다.
- 전반부의 선택형 질문 `quiz:{question,choices,correct,hint,explanation}`는 읽은 표현에 관한 확인이다. `choices`에는 2–4개 문구를 넣고 `correct`는 0부터 세는 번호다.

## 교단별 읽기

`intro`는 `[{id,title,body,scope,sourceIds}]` 배열이다. `scope`는 해당 구절을 직접 해설한 `direct`, 평행 본문·공통 전승을 다룬 `parallel`, 전통의 일반 원칙을 적용한 `principle` 중에서 고른다. `body`에서 해당 문헌이 다룬 대목과 이번 구절을 연결한다. 적어도 한 개의 문헌은 해당 교단 출처로 등록한다.

`reread` 객체의 키는 첫 독서의 모든 항목 ID다. 각 항목은 `{insight,from,sourceIds?,today:{scene,reading,boundary}}`를 갖는다. `from`은 실제로 먼저 읽은 역사 카드, 코스 문헌 카드, 또는 첫 읽기의 본문 항목 ID 배열이다. `insight`에는 처음 읽었을 때에 비해 무엇이 더 보이는지, 왜 그런지 쓴다. `today`의 세 필드는 그 고민을 겪는 사람, 새로 이해할 수 있는 점, 판단에 필요한 조건이나 적용의 범위를 담는다. 지금 이야기하는 인물은 가상의 예임을 알 수 있게 쓴다.

`phases`는 `orthodoxy`, `orthopraxy`, `application`의 키를 갖고 각각 `[{id,title,body,from,sourceIds}]` 카드 배열을 넣는다. `from`은 먼저 읽은 재독 항목이나 문헌·역사·앞선 정론·정행 카드의 ID다. `body`에는 한 장에서 전개할 이야기를 문단 배열로 쓴다. 각 적용 카드에는 조건이 바뀌는 두 장면 이상을 `cases:[{condition,action,reason}]`으로 쓴다.

## 집필 후 확인

두 판본의 단어가 겉모양이 비슷해도 실제 문장에서 같은 기능을 하는지 점검한다. 역사 카드와 문헌의 위치를 한 번 더 열어 본다. 같은 뜻을 제목만 바꿔 재독하지 않는다. 오늘 이야기는 본문의 호칭과 기도 순서, 교회 문헌의 권고 범위, 작성자의 사례 판단이 각각 어느 문장인지를 알 수 있게 쓴다. 기부·예배·생계처럼 판단이 달라질 수 있는 예에서는 조건에 따라 가능한 행동을 설명한다. 실제 용례 수는 검색 입력에서만 받아 출력한다.
