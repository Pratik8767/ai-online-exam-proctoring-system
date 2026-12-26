/** The student's list of assigned exams. */

import { api } from "../common/api.js";
import { createTimingBadge } from "../common/exam-badges.js";
import { formatDateTime, formatNumber } from "../common/format.js";
import { createElement, createRow, showMessage } from "../common/ui.js";

const rows = document.getElementById("exam-rows");
const tableStatus = document.getElementById("table-status");

function createLink(text, path) {
  const link = createElement("a", { text, className: "button" });
  link.href = path;
  return link;
}

/** Return the next step for the student: a link or a short text. */
function createAction(exam) {
  if (exam.attempt_status === "in_progress") {
    return createLink("Resume", `/student/exams/${exam.id}/take`);
  }
  if (exam.attempt_status) {
    return exam.results_published
      ? createLink("View result", `/student/results/${exam.attempt_id}`)
      : "Submitted";
  }
  if (exam.timing === "live" && !exam.results_published) {
    return createLink("Start", `/student/exams/${exam.id}/start`);
  }
  return exam.timing === "upcoming" ? "Not open yet" : "Not attempted";
}

function createExamRow(exam) {
  return createRow([
    exam.title,
    exam.subject_name,
    formatDateTime(exam.starts_at),
    formatDateTime(exam.ends_at),
    `${exam.duration_minutes} min`,
    formatNumber(exam.total_marks),
    createTimingBadge(exam.timing),
    createAction(exam),
  ]);
}

async function loadExams() {
  try {
    const exams = await api.get("/exams/assigned");
    rows.replaceChildren(...exams.map(createExamRow));
    tableStatus.textContent = exams.length ? "" : "No exams are assigned to you yet.";
  } catch (error) {
    tableStatus.textContent = "Exams could not be loaded.";
    showMessage(error.message, "error");
  }
}

loadExams();
