/** The list of the teacher's exams, with the dialog for creating one. */

import { api } from "../common/api.js";
import { createExamBadge } from "../common/exam-badges.js";
import { formatDateTime } from "../common/format.js";
import {
  addSelectOptions, createElement, createRow, hideMessage, runWithDisabledSubmit, showMessage,
} from "../common/ui.js";
import { readExamForm } from "./exam-form.js";

const rows = document.getElementById("exam-rows");
const tableStatus = document.getElementById("table-status");
const dialog = document.getElementById("exam-dialog");
const form = document.getElementById("exam-form");

function createExamRow(exam) {
  const link = createElement("a", { text: exam.title });
  link.href = `/teacher/exams/${exam.id}`;
  return createRow([
    link,
    exam.subject_name,
    formatDateTime(exam.starts_at),
    formatDateTime(exam.ends_at),
    exam.question_count,
    exam.student_count,
    createExamBadge(exam),
  ]);
}

async function loadPage() {
  try {
    const [exams, subjects] = await Promise.all([api.get("/exams"), api.get("/subjects")]);
    addSelectOptions(form.elements.subject_id, subjects, (subject) => subject.name);
    rows.replaceChildren(...exams.map(createExamRow));
    tableStatus.textContent = exams.length ? `${exams.length} exam(s)` : "No exams yet.";
  } catch (error) {
    tableStatus.textContent = "Exams could not be loaded.";
    showMessage(error.message, "error");
  }
}

async function createExam() {
  try {
    const exam = await api.post("/exams", readExamForm(form));
    window.location.assign(`/teacher/exams/${exam.id}`);
  } catch (error) {
    showMessage(error.message, "error", "dialog-message");
    dialog.scrollTop = 0;
  }
}

document.getElementById("add-button").addEventListener("click", () => {
  form.reset();
  hideMessage("dialog-message");
  dialog.showModal();
});
document.getElementById("cancel-button").addEventListener("click", () => dialog.close());
form.addEventListener("submit", (event) => {
  event.preventDefault();
  runWithDisabledSubmit(form, createExam);
});

loadPage();
