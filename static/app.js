const koreanInput = document.querySelector("#koreanInput");
const generateButton = document.querySelector("#generateButton");
const partialOutput = document.querySelector("#partialOutput");
const focusOutput = document.querySelector("#focusOutput");
const answerInput = document.querySelector("#answerInput");
const checkButton = document.querySelector("#checkButton");
const resultOutput = document.querySelector("#resultOutput");
const providerStatus = document.querySelector("#providerStatus");
const resetButton = document.querySelector("#resetButton");
const levelStatus = document.querySelector("#levelStatus");
const streakStatus = document.querySelector("#streakStatus");
const blockStatus = document.querySelector("#blockStatus");
const accuracyStatus = document.querySelector("#accuracyStatus");
const levelDescription = document.querySelector("#levelDescription");
const historyList = document.querySelector("#historyList");

let currentExercise = null;
let currentState = null;

async function postJson(path, payload) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || data.error || "Request failed.");
  }
  return data;
}

function setBusy(button, label, busy) {
  button.disabled = busy;
  button.dataset.originalLabel ||= button.textContent;
  button.textContent = busy ? label : button.dataset.originalLabel;
}

function renderExercise(exercise) {
  currentExercise = exercise;
  const isProduction = exercise.task_type === "mini_production" || exercise.task_type === "full_production" || exercise.level === 4 || exercise.mode === "conversation";
  partialOutput.textContent = exercise.partial || "문제를 만들지 못했습니다.";
  const defaultHint = isProduction
    ? "한국어 의미를 자연스러운 영어 전체 문장으로 표현하세요."
    : "빈칸 앞뒤 문맥을 보고 가장 자연스러운 표현을 떠올리세요.";
  focusOutput.textContent = `Hint: ${exercise.hint || defaultHint}`;
  answerInput.value = "";
  answerInput.placeholder = isProduction ? "영어 전체 문장으로 답변" : "빈칸에 들어갈 영어를 입력";
  resultOutput.textContent = isProduction
    ? "영어 문장으로 답하면 해설이 여기에 표시됩니다."
    : "답을 입력하면 해설이 여기에 표시됩니다.";
  checkButton.disabled = false;
  answerInput.focus();
}

function renderResult(result) {
  const verdict = result.is_correct ? "정답" : (result.is_acceptable ? "의미 전달" : "다시 보기");
  const alternatives = Array.isArray(result.alternative_answers) && result.alternative_answers.length
    ? `\n\n가능한 다른 답: ${result.alternative_answers.join(", ")}`
    : "";

  resultOutput.innerHTML = "";

  const status = document.createElement("div");
  status.className = result.is_correct || result.is_acceptable ? "good" : "bad";
  status.textContent = verdict;

  const details = document.createElement("div");
  details.textContent = [
    result.meaning_check ? `Meaning Check: ${result.meaning_check}` : "",
    `정답: ${result.correct_answer}`,
    result.corrected_sentence ? `Corrected: ${result.corrected_sentence}` : "",
    result.full_sentence ? `완성 문장: ${result.full_sentence}` : "",
    result.easy_sentence ? `Easy: ${result.easy_sentence}` : "",
    result.natural_sentence ? `Natural: ${result.natural_sentence}` : "",
    result.mature_sentence ? `More Mature: ${result.mature_sentence}` : "",
    "",
    result.feedback,
    result.feedback_ko,
    result.why,
    alternatives,
    result.progress?.completed_block ? "\n연속 정답 블록을 하나 완료했습니다." : "",
    result.progress?.promotion_message ? `\n${result.progress.promotion_message}` : "",
  ].filter(Boolean).join("\n");

  resultOutput.append(status, details);
  if (result.progress?.state) {
    renderState(result.progress.state, result.recent_attempts || []);
  }
}

function renderHistoryReview(attempt) {
  resultOutput.innerHTML = "";

  const status = document.createElement("div");
  status.className = attempt.is_correct || attempt.is_acceptable ? "good" : "bad";
  status.textContent = attempt.is_correct ? "이력 다시 보기: 정답" : (attempt.is_acceptable ? "이력 다시 보기: 의미 전달" : "이력 다시 보기: 오답");

  const details = document.createElement("div");
  details.textContent = [
    attempt.korean_prompt ? `한국어: ${attempt.korean_prompt}` : "",
    attempt.blanked_sentence ? `문제: ${attempt.blanked_sentence}` : "",
    attempt.user_answer ? `내 답: ${attempt.user_answer}` : "",
    attempt.expected_answer || attempt.correct_answer ? `기준 답: ${attempt.expected_answer || attempt.correct_answer}` : "",
    attempt.meaning_check ? `의미 확인: ${attempt.meaning_check}` : "",
    attempt.corrected_sentence ? `교정 문장: ${attempt.corrected_sentence}` : "",
    attempt.target_sentence ? `완성 문장: ${attempt.target_sentence}` : "",
    attempt.easy_sentence ? `Easy: ${attempt.easy_sentence}` : "",
    attempt.natural_sentence ? `Natural: ${attempt.natural_sentence}` : "",
    attempt.mature_sentence ? `More Mature: ${attempt.mature_sentence}` : "",
    attempt.feedback ? `피드백: ${attempt.feedback}` : "",
    attempt.feedback_ko ? `한국어 설명: ${attempt.feedback_ko}` : "",
    attempt.why ? `이유: ${attempt.why}` : "",
    Array.isArray(attempt.alternative_answers) && attempt.alternative_answers.length
      ? `가능한 다른 답: ${attempt.alternative_answers.join(", ")}`
      : "",
    Array.isArray(attempt.error_types) && attempt.error_types.length
      ? `오류 유형: ${attempt.error_types.join(", ")}`
      : "",
  ].filter(Boolean).join("\n");

  resultOutput.append(status, details);
}

function renderState(state, attempts = null) {
  currentState = state;
  const threshold = state.streak_threshold ? ` / ${state.streak_threshold}` : "";
  const total = state.total_attempts || 0;
  const correct = state.correct_attempts || 0;
  const acceptable = state.acceptable_attempts || 0;
  const incorrect = state.incorrect_attempts || Math.max(total - correct - acceptable, 0);

  const levelLabel = state.sub_level ? `${state.level}-${state.sub_level}` : `${state.level}`;
  levelStatus.textContent = `${levelLabel}. ${state.name}`;
  streakStatus.textContent = `${state.current_streak}${threshold}`;
  if (state.level === 4) {
    blockStatus.textContent = "Conversation";
  } else if (state.level === 1) {
    blockStatus.textContent = `Blocks ${state.pass_blocks} / ${state.required_blocks_exclusive + 1}`;
  } else {
    blockStatus.textContent = `Accuracy window ${state.accuracy_window}`;
  }
  const recentAccuracy = Math.round((state.recent_accuracy || 0) * 100);
  const resultCounts = state.level <= 1
    ? `정답 ${correct}회 / 오답 ${incorrect}회 / 전체 ${total}회`
    : `정답 ${correct}회 / 의미 전달 ${acceptable}회 / 오답 ${incorrect}회 / 전체 ${total}회`;
  let accuracyLabel = "";
  if (state.accuracy_window) {
    accuracyLabel = state.level <= 1
      ? `최근 정답률 ${recentAccuracy}%`
      : `승급 기준 정확도 ${recentAccuracy}%`;
  }
  accuracyStatus.textContent = accuracyLabel
    ? `${resultCounts} · ${accuracyLabel}`
    : resultCounts;
  levelDescription.textContent = state.level === 4 && state.weekly_topic
    ? `${state.description} 이번 주 주제: ${state.weekly_topic}`
    : state.description;

  koreanInput.disabled = state.level === 4;
  koreanInput.placeholder = state.level === 4
    ? "Level 4에서는 시스템이 한글 대화 문장을 생성합니다."
    : "예: 나는 매일 영어를 연습해야 해.";
  generateButton.textContent = state.level === 4 ? "Next conversation" : "Make blank";

  if (attempts === null) {
    return;
  }

  historyList.innerHTML = "";
  if (!attempts.length) {
    const empty = document.createElement("p");
    empty.className = "empty-history";
    empty.textContent = "아직 답변 이력이 없습니다.";
    historyList.append(empty);
    return;
  }

  for (const attempt of attempts) {
    const item = document.createElement("article");
    item.className = `history-item ${attempt.is_correct || attempt.is_acceptable ? "correct" : "incorrect"}`;
    item.tabIndex = 0;
    item.setAttribute("role", "button");
    item.setAttribute("aria-label", "답변 이력 해설 다시 보기");
    const flag = document.createElement("strong");
    flag.textContent = attempt.is_correct ? "정답" : (attempt.is_acceptable ? "전달" : "오답");
    const body = document.createElement("span");
    const sub = attempt.sub_level ? `-${attempt.sub_level}` : "";
    const task = attempt.task_type === "mini_production" ? "mini" : "blank";
    body.textContent = `L${attempt.level}${sub} · ${task} · ${attempt.focus || "practice"} · 내 답: ${attempt.user_answer} · 기준: ${attempt.correct_answer || attempt.expected_answer}`;
    item.append(flag, body);
    item.addEventListener("click", () => renderHistoryReview(attempt));
    item.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        renderHistoryReview(attempt);
      }
    });
    historyList.append(item);
  }
}

async function loadConfig() {
  try {
    const response = await fetch("/api/config");
    const config = await response.json();
    const mockNote = config.mock ? " / mock mode" : "";
    providerStatus.textContent = `${config.provider} · ${config.model}${mockNote}`;
    if (config.mock) {
      providerStatus.classList.add("warn");
    }
  } catch {
    providerStatus.textContent = "Provider 상태를 불러오지 못했습니다.";
    providerStatus.classList.add("warn");
  }
}

async function loadState() {
  try {
    const response = await fetch("/api/state");
    const data = await response.json();
    renderState(data.state, data.recent_attempts || []);
  } catch {
    levelDescription.textContent = "진도 정보를 불러오지 못했습니다.";
  }
}

generateButton.addEventListener("click", async () => {
  const korean = koreanInput.value.trim();
  const miniDue = currentState?.level >= 2
    && currentState?.level < 4
    && currentState.blank_attempts_since_mini >= currentState.mini_production_interval - 1;
  if (!korean && currentState?.level !== 4 && !miniDue) {
    koreanInput.focus();
    return;
  }

  setBusy(generateButton, "Making...", true);
  checkButton.disabled = true;
  resultOutput.textContent = "";
  partialOutput.textContent = "문제를 만드는 중...";
  focusOutput.textContent = "";

  try {
    const data = await postJson("/api/generate", { korean });
    if (data.state) {
      renderState(data.state);
    }
    renderExercise(data.exercise);
  } catch (error) {
    partialOutput.textContent = `오류: ${error.message}`;
  } finally {
    setBusy(generateButton, "Making...", false);
  }
});

checkButton.addEventListener("click", async () => {
  const answer = answerInput.value.trim();
  if (!currentExercise || !answer) {
    answerInput.focus();
    return;
  }

  setBusy(checkButton, "Checking...", true);
  resultOutput.textContent = "해설을 만드는 중...";

  try {
    const data = await postJson("/api/check", { exercise: currentExercise, answer });
    renderResult(data.result);
  } catch (error) {
    resultOutput.textContent = `오류: ${error.message}`;
  } finally {
    setBusy(checkButton, "Checking...", false);
  }
});

answerInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !checkButton.disabled) {
    event.preventDefault();
    checkButton.click();
  }
});

resetButton.addEventListener("click", () => {
  currentExercise = null;
  koreanInput.value = "";
  answerInput.value = "";
  partialOutput.textContent = "아직 문제가 없습니다.";
  focusOutput.textContent = "";
  resultOutput.textContent = "답을 입력하면 해설이 여기에 표시됩니다.";
  checkButton.disabled = true;
  koreanInput.focus();
});

loadConfig();
loadState();
