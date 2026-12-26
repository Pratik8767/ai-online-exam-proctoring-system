/** The student's published result. */

import { api } from "../common/api.js";
import { formatNumber } from "../common/format.js";
import { createElement, createRow, showMessage } from "../common/ui.js";

const content = document.getElementById("result-content");

function setText(elementId, text) {
  document.getElementById(elementId).textContent = text;
}

function describeOutcome(result) {
  if (result.is_disqualified) return "Disqualified";
  return result.is_passed ? "Pass" : "Fail";
}

function showResult(result) {
  setText("exam-title", result.exam_title);
  setText("score", `${formatNumber(result.score)} / ${formatNumber(result.max_score)}`);
  setText("percentage", `${formatNumber(result.percentage)}%`);
  setText("rank", result.rank ? `${result.rank} of ${result.ranked_count}` : "Not ranked");
  setText("outcome", describeOutcome(result));
  document.getElementById("certificate-link").hidden = !result.is_passed;
  document.getElementById("question-rows").replaceChildren(
    ...result.questions.map((question, index) => createRow([
      index + 1,
      createElement("div", { text: question.text, className: "question-text" }),
      formatNumber(question.awarded_marks),
      formatNumber(question.max_marks),
    ])),
  );
  content.hidden = false;
}

async function loadResult() {
  try {
    showResult(await api.get(`/results/${content.dataset.attemptId}`));
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    document.getElementById("result-loading").hidden = true;
  }
}

loadResult();
