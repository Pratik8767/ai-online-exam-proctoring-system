/** Score distribution and question difficulty of one exam. */

import { api } from "../common/api.js";
import { describeChart, drawBarChart } from "../common/charts.js";
import { formatLabel } from "../common/format.js";
import { createElement, createRow, showMessage } from "../common/ui.js";

const content = document.getElementById("analytics-content");
const status = document.getElementById("page-status");

function setText(elementId, text) {
  document.getElementById(elementId).textContent = text;
}

function showBands(bands) {
  const canvas = document.getElementById("band-chart");
  const labels = bands.map((band) => band.label);
  const counts = bands.map((band) => band.student_count);
  drawBarChart(canvas, labels, counts, { isPercentage: false });
  describeChart(canvas, "Number of students by score", labels, counts);
}

function showQuestions(questions) {
  drawBarChart(
    document.getElementById("question-chart"),
    questions.map((question, index) => `${index + 1}. ${question.text}`),
    questions.map((question) => question.average_percentage),
    { isRows: true },
  );
  document.getElementById("question-rows").replaceChildren(
    ...questions.map((question, index) => createRow([
      index + 1,
      createElement("div", { text: question.text, className: "question-text" }),
      question.topic,
      question.average_percentage ?? "–",
      formatLabel(question.expected_difficulty),
      question.actual_difficulty ? formatLabel(question.actual_difficulty) : "Not marked yet",
    ])),
  );
}

function showAnalytics(analytics) {
  setText("exam-title", `Analytics: ${analytics.exam_title}`);
  if (!analytics.attempt_count) {
    status.textContent = "Analytics appear here after the first student submits the exam.";
    return;
  }
  status.textContent = analytics.pending_count
    ? `${analytics.pending_count} descriptive answer(s) are not marked yet, so the scores can still rise.`
    : "";
  setText("attempt-count", analytics.attempt_count);
  setText("average-score", `${analytics.average_percentage}%`);
  setText("pass-rate", `${analytics.pass_rate}%`);
  content.hidden = false;
  showBands(analytics.score_bands);
  showQuestions(analytics.questions);
}

async function loadAnalytics() {
  try {
    showAnalytics(await api.get(`/analytics/exams/${content.dataset.examId}`));
  } catch (error) {
    status.textContent = "";
    showMessage(error.message, "error");
  }
}

loadAnalytics();
