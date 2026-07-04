# English Blank Practice

나만을 위한 빈칸형 영어 연습 테스트 플랫폼입니다. 시험용 영어보다, 한국어로 떠올린 생각을 실제 영어 표현으로 바꾸는 회화 전환 훈련에 초점을 둡니다.

## Run

```bash
python3 server.py
```

Open:

```text
http://127.0.0.1:8787
```

## Windows Distribution

Windows 사용자에게 배포할 때는 패키지를 만든 뒤 zip 파일을 공유합니다.

```bash
python3 build_windows_package.py
```

생성물:

```text
dist/EnglishBlankPractice-windows.zip
```

받는 사람은 압축을 풀고 `install_windows.bat`를 실행해 본인의 Claude API key를 입력한 다음, 이후 `run_windows.bat`로 실행하면 됩니다. `.env`와 `data/`는 개인 정보라 패키지에 포함하지 않습니다.

## Claude API

이 프로젝트는 Claude API를 기본 provider로 사용합니다.

`.env.example`을 참고해서 `.env`를 만들고, 현재 사용 중인 Claude API key를 넣으면 됩니다.

```bash
PROVIDER=anthropic
ANTHROPIC_API_KEY=...
ANTHROPIC_MODEL=claude-sonnet-4-6
```

API key가 없으면 자동으로 `mock` 모드로 내려가서 UI 흐름만 테스트합니다.

## Optional OpenAI Provider

OpenAI API도 남겨두었지만 기본 경로는 아닙니다.

API key는 서버에서만 읽고 브라우저로 보내지 않습니다. 같은 Claude API key를 다른 POC와 공유하더라도, 각 프로젝트의 `.env`에만 넣고 코드에는 커밋하지 않는 방식이 안전합니다.

## Training Levels

답변 이력은 `data/attempts.jsonl`, 현재 진도는 `data/progress.json`에 저장됩니다. `data/`는 개인 학습 기록이라 Git에서 제외합니다.

승급은 연속 정답만으로 판단하지 않습니다. 최근 정답률, 의미 전달 가능 여부, 반복 오류 유형 감소, phrase 사용 안정성을 함께 봅니다.

1. Level 1: 전치사 감각 회복을 위한 짧은 워밍업 단계입니다. 전치사 자체보다 실제 문장 안에서 전치사가 어떻게 쓰이는지 노출하는 데 초점을 둡니다. 최근 100문항 기준 85% 이상이고 반복 오류 유형이 2개 이하이거나, 10연속 성공 블록 10회를 달성하면 Level 2로 이동합니다.
2. Level 2: 이 시스템의 핵심 훈련 단계입니다. 전치사 하나보다 실제 회화에서 자주 쓰이는 phrase 덩어리를 익힙니다. blank 비율은 전체 문장의 40% 이하이며, 최근 150문항 기준 약 88% 이상이고 반복 오류 유형이 3개 이하로 줄면 Level 3으로 이동합니다.
3. Level 3: 문장 재구성 단계입니다. 3-A는 50% 이하, 3-B는 65% 이하, 3-C는 80% 이하 blank로 나누지만, blank 비율 자체보다 영어 어순의 뼈대와 핵심 동사구를 직접 재구성하는지를 더 중요하게 봅니다. 과도하게 넓은 blank로 인해 문제가 추측 게임이 되지 않도록 합니다.
4. Level 4: 시스템이 한글 대화 문장을 생성하고, 사용자는 영어 전체 문장으로 답합니다. 대화 주제는 1주일 단위로 바뀝니다.

Level 4는 최종 단계이지만, 전체 문장 생성 연습을 마지막에만 몰아넣지 않습니다. Level 2부터는 기본적으로 5문항마다 한 번씩 짧은 한국어 문장을 영어 전체 문장으로 바꾸는 `mini production` 문제가 삽입됩니다. 이 문제는 출력 유창성을 위한 보너스 문제이며, Level 2/3 승급 accuracy 계산에서는 제외됩니다.

오답이나 의미 전달 수준의 답변에서 나온 focus는 간격 반복 큐에 들어갑니다. 서버가 몇 문항 뒤 같은 focus를 다른 문맥으로 다시 출제하도록 지정하므로, 취약 표현이 단순 기록에 머물지 않고 실제 복습 문제로 돌아옵니다.

채점은 `correct`, `acceptable`, `incorrect`를 구분합니다. 의미가 전달되면 `acceptable`로 기록하고, 피드백에는 쉬운 표현, 자연스러운 표현, 더 성숙한 표현, 한국어 설명을 함께 남깁니다.

화면의 `Answer results`는 현재 누적 결과를 보여줍니다. Level 1에서는 `정답 N회 / 오답 N회 / 전체 N회`로 표시하고, Level 2 이상에서는 `정답 N회 / 의미 전달 N회 / 오답 N회 / 전체 N회`로 표시합니다. Level 1의 마지막 퍼센트는 `최근 정답률`, Level 2 이상에서는 승급 판단에 쓰이는 `승급 기준 정확도`입니다.
