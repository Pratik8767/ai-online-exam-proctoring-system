/** One student's answer sheet, with marks for descriptive answers. */

import { api } from "../common/api.js";
import { formatNumber, formatQuestionType } from "../common/format.js";
import { createButton, createElement, runWithDisabledSubmit, showMessage } from "../common/ui.js";

const content = document.getElementById("sheet-content");
const reviewPath = `/reviews/attempts/${content.dataset.attemptId}`;

function showHeader(sheet) {
  document.getElementById("back-link").href = `/teacher/exams/${sheet.exam_id}/results`;
  document.getElementById("student-name").textContent = sheet.student_name;
  const summary = [
    sheet.exam_title,
    `Score: ${formatNumber(sheet.score)} / ${formatNumber(sheet.max_score)}`,
  ];
  if (sheet.pending_count) summary.push(`${sheet.pending_count} answer(s) to mark`);
  if (sheet.is_locked) summary.push("Marks are locked");
  document.getElementById("sheet-summary").textContent = summary.join(" · ");
}

function createMarksText(answer) {
  const marks = answer.awarded_marks === null ? "not marked" : formatNumber(answer.awarded_marks);
  return createElement("p", { text: `Marks: ${marks} / ${formatNumber(answer.max_marks)}` });
}

function createMarksForm(answer) {
  const input = createElement("input", { className: "marks-input" });
  Object.assign(input, {
    type: "number", min: 0, max: answer.max_marks, step: "0.01", required: true,
    value: answer.awarded_marks === null ? "" : formatNumber(answer.awarded_marks),
  });
  const label = createElement("label", { text: `Marks out of ${formatNumber(answer.max_marks)}` }, [input]);
  const button = createElement("button", { text: "Save marks", className: "button" });
  const form = createElement("form", {}, [label, button]);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    runWithDisabledSubmit(form, () => saveMarks(answer, input.value));
  });
  button.type = "submit";
  if (answer.suggested_marks !== null) form.prepend(createSuggestion(answer, input));
  return form;
}

/** The suggestion only fills the input. Marks count after the teacher saves them. */
function createSuggestion(answer, input) {
  const marks = formatNumber(answer.suggested_marks);
  const text = `Suggested marks: ${marks} / ${formatNumber(answer.max_marks)}. `
    + "Based on similar words and keywords, so please check the answer yourself.";
  return createElement("div", { className: "suggestion" }, [
    createElement("span", { text }),
    createButton("Use suggestion", () => { input.value = marks; }),
  ]);
}

/** Only the header is refreshed, so marks typed for other answers are kept. */
async function saveMarks(answer, marks) {
  try {
    showHeader(await api.put(`${reviewPath}/questions/${answer.question_id}`, { marks }));
    showMessage("Marks saved.");
  } catch (error) {
    showMessage(error.message, "error");
  }
}

function createAnswerCard(answer, index, isLocked) {
  const canMark = answer.type === "descriptive" && answer.student_answer !== null && !isLocked;
  const correctLabel = answer.type === "descriptive" ? "Model answer" : "Correct answer";
  return createElement("section", { className: "card" }, [
    createElement("h2", { text: `${index + 1}. ${formatQuestionType(answer.type)}` }),
    createElement("p", { text: answer.text, className: "answer-text" }),
    createElement("h3", { text: "Student's answer" }),
    createElement("p", { text: answer.student_answer ?? "Not answered", className: "answer-text" }),
    createElement("h3", { text: correctLabel }),
    createElement("p", { text: answer.correct_answer, className: "answer-text" }),
    canMark ? createMarksForm(answer) : createMarksText(answer),
  ]);
}

async function loadSheet() {
  try {
    const sheet = await api.get(reviewPath);
    showHeader(sheet);
    document.getElementById("answer-list").replaceChildren(
      ...sheet.answers.map((answer, index) => createAnswerCard(answer, index, sheet.is_locked)),
    );
    content.hidden = false;
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    document.getElementById("sheet-loading").hidden = true;
  }
}

loadSheet();
