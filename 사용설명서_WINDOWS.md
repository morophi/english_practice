# English Blank Practice 사용설명서

개인 영어 회화 전환 훈련용 로컬 앱입니다.

한국어 문장을 입력하면 영어 빈칸 문제를 만들고, 답을 입력하면 Claude가 정답 여부와 더 자연스러운 표현을 설명합니다.

## 이 프로그램은 무엇을 훈련하나요?

이 앱은 시험 문제를 많이 맞히기 위한 앱이 아닙니다.

한국어로 떠올린 생각을 영어 문장으로 바꾸는 연습을 돕는 앱입니다.

처음에는 부담이 적은 빈칸 문제로 시작하고, 점점 phrase 조립, 문장 재구성, 전체 문장 말하기에 가까운 연습으로 이동합니다.

큰 흐름은 다음과 같습니다.

```text
전치사 감각 회복
→ phrase 덩어리 익히기
→ 영어 어순과 문장 뼈대 재구성
→ 한국어 문장을 영어 전체 문장으로 표현
```

## 레벨 구성

### Level 1: 전치사 감각 회복

짧은 영어 문장에서 전치사 하나를 채우는 단계입니다.

예:

```text
I made some improvements ____ my English study system today.
Answer: to
```

목표는 전치사를 외우는 것이 아니라, 실제 문장 안에서 `in`, `on`, `at`, `to`, `for`, `with` 같은 전치사가 어떤 느낌으로 쓰이는지 익히는 것입니다.

이 단계는 가볍게 몸을 푸는 워밍업에 가깝습니다.

### Level 2: 전치사 + phrase 조립

이 앱에서 가장 중요한 훈련 단계입니다.

전치사 하나만 맞히는 것이 아니라, 실제 회화에서 자주 쓰이는 표현 덩어리를 익힙니다.

예:

```text
I finally figured ____ how to use Codex with VSCode.
Answer: out
```

또는:

```text
I am interested ____ building my own English practice system.
Answer: in
```

이 단계에서는 `figure out`, `find a way to`, `be interested in`, `depend on`, `work on`, `help me with` 같은 표현을 여러 문맥에서 반복해서 만나게 됩니다.

### Level 3: 문장 재구성

빈칸이 더 넓어지고, 영어 어순과 핵심 동사구를 직접 세우는 단계입니다.

Level 3은 다시 세 단계로 나뉩니다.

```text
3-A: blank 비율 50% 이하
3-B: blank 비율 65% 이하
3-C: blank 비율 80% 이하
```

하지만 중요한 것은 blank 비율 자체가 아닙니다.

이 단계의 핵심은 사용자가 영어 문장의 뼈대를 직접 재구성하는 것입니다.

좋은 문제 예:

```text
I finally ______ why planning ______ so much.
Answer: understood / matters
```

이런 문제는 단어 하나보다 `understand why + 문장`, `planning matters` 같은 구조를 익히게 합니다.

### Level 4: 전체 문장 생성

시스템이 한글 문장을 제시하면, 사용자가 영어 전체 문장으로 답하는 단계입니다.

예:

```text
Korean:
오늘 아침에 영어로 말할 자신감이 조금 생겼어.

User answer:
I felt a little more confident speaking English this morning.
```

Level 4는 실제 대화에 가장 가까운 단계입니다.

## Mini production 문제

Level 2부터는 가끔 `mini production` 문제가 나옵니다.

이 문제는 빈칸을 채우는 문제가 아니라, 짧은 한국어 문장을 영어 전체 문장으로 바꾸는 문제입니다.

예:

```text
Korean:
오늘 아침에 VSCode와 Codex를 함께 쓰는 방법을 알게 됐다.

User answer:
This morning, I figured out how to use VSCode with Codex.
```

이 기능이 있는 이유는 간단합니다.

빈칸 문제만 계속 풀면 빈칸은 잘 풀지만, 실제로 한 문장을 통째로 말할 때 멈출 수 있습니다.

그래서 Level 2부터 낮은 부담으로 전체 문장 생성 연습을 조금씩 섞습니다.

Mini production 문제는 승급 점수 계산에는 직접 반영되지 않습니다. 말문을 여는 연습을 위한 보너스 문제라고 생각하면 됩니다.

## 채점 방식

답변은 세 가지로 나뉩니다.

```text
correct: 정답
acceptable: 정답과 완전히 같지는 않지만 의미가 전달됨
incorrect: 의미나 표현이 목표와 다름
```

이 앱은 무조건 하나의 정답만 강요하지 않습니다.

의미가 전달되는 답이라면 `acceptable`로 기록하고, 더 자연스러운 표현을 함께 알려줍니다.

피드백에는 보통 다음 내용이 포함됩니다.

- Meaning Check: 의미가 전달되는지
- Corrected Sentence: 문법적으로 고친 문장
- Easy Sentence: 바로 따라 말하기 쉬운 문장
- Natural Sentence: 실제 대화에서 자연스러운 문장
- More Mature Sentence: 조금 더 성숙한 표현
- Korean Explanation: 왜 그렇게 고치는지 한국어 설명

## 화면의 상태 표시

화면 위쪽에는 현재 학습 상태가 표시됩니다.

```text
Level: 현재 단계
Streak: 현재 연속 성공 수
Progress gate: Level 1에서는 연속 성공 블록, Level 2 이상에서는 정확도 판단 구간
Answer results: 정답 / 오답 / 전체 시도 수
```

Level 1에서는 아래처럼 표시됩니다.

```text
정답 3회 / 오답 2회 / 전체 5회
```

Level 2 이상에서는 의미가 전달되는 답변도 따로 표시됩니다.

```text
정답 3회 / 의미 전달 1회 / 오답 2회 / 전체 6회
```

각 항목의 의미는 다음과 같습니다.

```text
정답: 목표 답과 맞는 답
의미 전달: 정답은 아니지만 뜻이 통하는 답, Level 2 이상에서 표시
오답: 의미나 표현이 목표와 다른 답
전체: 지금까지 시도한 전체 답변 수
```

마지막에 표시되는 퍼센트는 레벨에 따라 의미가 다릅니다.

```text
Level 1: 최근 정답률
Level 2 이상: 승급 기준 정확도
```

Level 1은 워밍업 단계라 최근 정답률은 현재 감각을 확인하는 참고값에 가깝습니다. Level 2부터는 phrase와 문장 재구성 훈련이 본격화되므로, 이 값이 승급 판단에 더 직접적으로 사용됩니다.

오답이 나오거나 의미는 전달됐지만 표현이 불안정한 경우, 그때의 학습 focus는 자동으로 복습 대기열에 들어갑니다. 이후 몇 문항 뒤 같은 표현 감각을 다른 문맥에서 다시 만나게 됩니다.

아래쪽 `Answer history`에는 최근 답변 기록이 표시됩니다.

각 답변 이력 항목을 클릭하면, 그 답변을 제출했을 때 생성된 해설이 다시 표시됩니다.

이 기능은 이전 오답을 다시 확인하거나, 맞혔지만 표현 설명을 다시 보고 싶을 때 사용하면 됩니다.

학습 기록은 앱을 껐다 켜도 유지됩니다.

## 사용 방법

1. `Korean sentence` 칸에 한국어 문장을 입력합니다.
2. `Make blank` 버튼을 누릅니다.
3. 오른쪽에 나온 영어 문장의 빈칸 `____`에 들어갈 답을 생각합니다.
   `Hint`는 정답을 직접 알려주는 정보가 아니라, 어떤 관계나 문장 구조를 생각해야 하는지 알려주는 방향 표시입니다.
4. `Your answer` 칸에 답을 입력합니다.
5. `Check answer` 버튼을 누릅니다.
6. 해설을 읽고 다음 문제로 넘어갑니다.
7. 이전 해설을 다시 보고 싶으면 아래쪽 `Answer history` 항목을 클릭합니다.

Level 2 이상에서는 가끔 짧은 한국어 문장을 영어 전체 문장으로 바꾸는 `mini production` 문제가 나옵니다. 이 문제는 빈칸 풀이에만 익숙해지는 것을 막기 위한 연습입니다.

## 학습 기록

학습 기록은 같은 폴더의 `data` 폴더에 저장됩니다.

```text
data/attempts.jsonl
data/progress.json
```

이 폴더를 지우면 학습 기록과 진도가 초기화됩니다.

설치, API key, 실행 전 준비에 대한 설명은 배포 폴더의 `실행전 읽어보세요.md`를 확인하세요.
