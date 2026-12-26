/** The exam screen: connects questions, palette, timer, saving and submitting. */

import { api } from "../common/api.js";
import { hideMessage, showMessage } from "../common/ui.js";
import { AnswerSaver } from "./answer-saver.js";
import { ExamTimer } from "./exam-timer.js";
import { Proctoring } from "./proctoring.js";
import { createPalette, updatePaletteButton } from "./question-palette.js";
import { createEmptyAnswer, isAnswered, showQuestion } from "./question-view.js";

const TYPING_DELAY_MS = 800;
// The server shows a student as offline after 25 seconds without a heartbeat.
const HEARTBEAT_MS = 10000;
const SAVE_STATES = {
  saving: "Saving…",
  saved: "All answers saved",
  offline: "Offline. Answers are kept here and will be sent again.",
};

const getElement = (id) => document.getElementById(id);
const screen = getElement("exam-screen");
const submitDialog = getElement("submit-dialog");
const reviewCheckbox = getElement("review-checkbox");

let attempt = null;
let answers = new Map();
let currentIndex = 0;
let saver = null;
let timer = null;
let heartbeat = null;
let proctoring = null;
let isFinished = false;

/* Questions and answers */

function goToQuestion(index) {
  currentIndex = index;
  const question = attempt.questions[index];
  const answer = answers.get(question.id);
  showQuestion(question, answer, index + 1, changeAnswer);
  reviewCheckbox.checked = answer.is_marked_for_review;
  getElement("previous-button").disabled = index === 0;
  getElement("next-button").disabled = index === attempt.questions.length - 1;
  updatePalette();
}

function updatePalette() {
  attempt.questions.forEach((question, index) => {
    updatePaletteButton(index, answers.get(question.id), index === currentIndex);
  });
}

function changeAnswer(changes, isTyping = false) {
  const questionId = attempt.questions[currentIndex].id;
  const answer = { ...answers.get(questionId), ...changes };
  answers.set(questionId, answer);
  saver.add(questionId, answer, isTyping ? TYPING_DELAY_MS : 0);
  updatePalette();
}

function clearAnswer() {
  const isMarked = reviewCheckbox.checked;
  changeAnswer({ ...createEmptyAnswer(), is_marked_for_review: isMarked });
  goToQuestion(currentIndex);
}

/** Combine the saved answers with any that were not sent before a refresh. */
function loadAnswers() {
  answers = new Map(attempt.questions.map((question) => [question.id, createEmptyAnswer()]));
  for (const { question_id: questionId, ...answer } of attempt.answers) {
    answers.set(questionId, answer);
  }
  for (const [questionId, answer] of saver.unsent) {
    answers.set(questionId, answer);
  }
}

/* Saving and time */

function showSaveState(state) {
  const element = getElement("save-state");
  element.textContent = SAVE_STATES[state];
  element.classList.toggle("is-offline", state === "offline");
}

/** Tell the server that this page is open, and correct the timer. */
async function sendHeartbeat() {
  try {
    const reply = await api.post(`/attempts/${attempt.id}/heartbeat`, {
      session_token: attempt.session_token,
    });
    if (!isFinished) timer.setRemaining(reply.seconds_remaining);
  } catch (error) {
    // The saver already tells the student about connection problems.
    if (error.code) closeExam(error);
  }
}

function showViolationWarning(name) {
  showMessage(`Warning: "${name}" was recorded and shown to your teacher.`, "error");
}

/* Finishing */

function openSubmitDialog() {
  const answeredCount = [...answers.values()].filter(isAnswered).length;
  const markedCount = [...answers.values()].filter((item) => item.is_marked_for_review).length;
  getElement("submit-summary").textContent =
    `Answered: ${answeredCount} of ${answers.size}. Marked for review: ${markedCount}.`;
  submitDialog.showModal();
}

async function submitExam() {
  const button = getElement("submit-confirm-button");
  button.disabled = true;
  hideMessage();
  const isEverythingSaved = await saver.sendAll();
  if (!isFinished && isEverythingSaved) {
    try {
      await api.post(`/attempts/${attempt.id}/submit`, { session_token: attempt.session_token });
      finishExam("Exam submitted", "Your answers are saved. You can see the result after your teacher publishes it.");
    } catch (error) {
      handleSubmitError(error);
    }
  } else if (!isFinished) {
    showMessage("The exam was not submitted because the server cannot be reached. Try again.", "error");
  }
  submitDialog.close();
  button.disabled = false;
}

function handleSubmitError(error) {
  if (error.code) {
    closeExam(error);
  } else {
    showMessage(error.message, "error");
  }
}

/** The time is over. The server submits even if this page cannot reach it. */
async function handleTimeEnd() {
  getElement("answer-fields").disabled = true;
  submitDialog.close();
  await saver.sendAll();
  finishExam("Time is over", "Your saved answers are submitted automatically.");
}

function closeExam(error) {
  if (error.code === "session_replaced") {
    finishExam("Exam open in another tab", "Continue in the tab or browser where you opened it last.", false);
  } else {
    finishExam("Exam submitted", "The exam is over. Your saved answers were submitted.");
  }
}

function finishExam(title, text, isOver = true) {
  if (isFinished) return;
  isFinished = true;
  timer?.stop();
  clearInterval(heartbeat);
  proctoring?.stop();
  saver?.stop();
  if (isOver) saver?.clearStorage();
  submitDialog.close();
  screen.hidden = true;
  hideMessage();
  getElement("save-state").textContent = "";
  getElement("finished-title").textContent = title;
  getElement("finished-text").textContent = text;
  getElement("exam-finished").hidden = false;
}

/* Start */

function connectEvents() {
  getElement("previous-button").addEventListener("click", () => goToQuestion(currentIndex - 1));
  getElement("next-button").addEventListener("click", () => goToQuestion(currentIndex + 1));
  getElement("clear-button").addEventListener("click", clearAnswer);
  getElement("submit-button").addEventListener("click", openSubmitDialog);
  getElement("submit-cancel-button").addEventListener("click", () => submitDialog.close());
  getElement("submit-confirm-button").addEventListener("click", submitExam);
  getElement("answer-form").addEventListener("submit", (event) => event.preventDefault());
  reviewCheckbox.addEventListener("change", () =>
    changeAnswer({ is_marked_for_review: reviewCheckbox.checked }));
  window.addEventListener("online", () => saver.sendAll());
}

async function start() {
  try {
    attempt = await api.post("/attempts/resume", { exam_id: Number(screen.dataset.examId) });
    saver = new AnswerSaver(attempt, {
      onStateChange: showSaveState,
      onClosed: closeExam,
      onRejected: (error) => showMessage(`An answer was not saved. ${error.message}`, "error"),
    });
    loadAnswers();
    getElement("exam-title").textContent = attempt.exam_title;
    createPalette(attempt.questions, goToQuestion);
    connectEvents();
    goToQuestion(0);
    proctoring = new Proctoring(attempt, {
      onExamVisible: (isVisible) => { screen.hidden = !isVisible; },
      onCounted: showViolationWarning,
      onClosed: closeExam,
    });
    proctoring.showGate("Open exam in fullscreen");
    timer = new ExamTimer(getElement("timer"), handleTimeEnd);
    timer.setRemaining(attempt.seconds_remaining);
    heartbeat = setInterval(sendHeartbeat, HEARTBEAT_MS);
    await saver.sendAll();
  } catch (error) {
    if (error.code) {
      closeExam(error);
    } else {
      showMessage(error.message, "error");
    }
  } finally {
    getElement("exam-loading").hidden = true;
  }
}

start();
