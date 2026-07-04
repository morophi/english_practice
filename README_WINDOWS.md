# English Blank Practice for Windows

개인 회화 전환 훈련용 영어 빈칸 연습 앱입니다.

처음 실행하기 전에는 `실행전 읽어보세요.md`를 먼저 열어보세요.

프로그램 실행 후 화면 오른쪽 위의 `사용설명서`에서 학습 화면 사용법을 볼 수 있습니다.

## Before You Start

- Windows 10/11
- Python 3.9 or newer
- Your own Anthropic Claude API key

No Python packages need to be installed. This app uses only the Python standard library.

## Install

1. Unzip the package.
2. Double-click `install_windows.bat`.
3. Enter your Claude API key when prompted.
4. Double-click `run_windows.bat`.

The app opens at:

```text
http://127.0.0.1:8787
```

## Privacy

Your API key is saved only in `.env` inside this folder. Do not share your `.env` file.

Your learning history is saved in:

```text
data/attempts.jsonl
data/progress.json
```

These files are personal and are not included in the distribution package.

## If Python Is Missing

Install Python from:

```text
https://www.python.org/downloads/windows/
```

During installation, enable:

```text
Add python.exe to PATH
```
