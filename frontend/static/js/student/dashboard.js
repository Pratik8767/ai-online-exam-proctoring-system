/** The student's list of assigned exams. */

import { api } from "../common/api.js";
import { createTimingBadge } from "../common/exam-badges.js";
import { formatDateTime, formatNumber } from "../common/format.js";
import { createRow, showMessage } from "../common/ui.js";

const rows = document.getElementById("exam-rows");
const tableStatus = document.getElementById("table-status");

function createExamRow(exam) {
  return createRow([
    exam.title,
    exam.subject_name,
    formatDateTime(exam.starts_at),
    formatDateTime(exam.ends_at),
    `${exam.duration_minutes} min`,
    formatNumber(exam.total_marks),
    createTimingBadge(exam.timing),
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
