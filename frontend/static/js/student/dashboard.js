/** The student's list of assigned exams. */

import { api } from "../common/api.js";
import { createTimingBadge } from "../common/exam-badges.js";
import { formatDateTime, formatNumber } from "../common/format.js";
import { createElement, createRow, showMessage } from "../common/ui.js";

const rows = document.getElementById("exam-rows");
const tableStatus = document.getElementById("table-status");

function createLink(text, path, className = "button") {
  const link = createElement("a", { text, className });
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
      ? createLink("View result", `/student/results/${exam.attempt_id}`, "button button-secondary")
      : "Submitted";
  }
  if (exam.timing === "live" && !exam.results_published) {
    return createLink("Start", `/student/exams/${exam.id}/start`);
  }
  return exam.timing === "upcoming" ? "Not open yet" : "Not attempted";
}

/** Show the most important exam at the top: one in progress first, then an open one. */
function showBanner(exams) {
  const running = exams.find((exam) => exam.attempt_status === "in_progress");
  const open = exams.find((exam) => (
    exam.timing === "live" && !exam.attempt_status && !exam.results_published
  ));
  const exam = running ?? open;
  document.getElementById("banner-text").textContent = exam
    ? describeExam(exam, Boolean(running))
    : "No exam is open right now.";
  if (!exam) return;
  const link = document.getElementById("banner-link");
  link.textContent = running ? "Continue exam" : "Open exam";
  link.href = `/student/exams/${exam.id}/${running ? "take" : "start"}`;
  link.hidden = false;
}

function describeExam(exam, isRunning) {
  return isRunning
    ? `${exam.title} is running. The timer does not stop.`
    : `${exam.title} is open until ${formatDateTime(exam.ends_at)}.`;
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
    showBanner(exams);
    rows.replaceChildren(...exams.map(createExamRow));
    tableStatus.textContent = exams.length ? "" : "No exams are assigned to you yet.";
  } catch (error) {
    document.getElementById("banner-text").textContent = "";
    tableStatus.textContent = "Exams could not be loaded.";
    showMessage(error.message, "error");
  }
}

loadExams();
