/** Counts of the teacher's exams, and the exams that need attention. */

import { api } from "../common/api.js";
import { createExamBadge } from "../common/exam-badges.js";
import { formatDateTime } from "../common/format.js";
import { createElement, createRow, showMessage } from "../common/ui.js";

const COUNT_IDS = ["draft-count", "upcoming-count", "live-count", "published-count"];

const tableStatus = document.getElementById("table-status");

function createLinkButton(text, address) {
  const link = createElement("a", { text, className: "button button-secondary" });
  link.href = address;
  return link;
}

function createExamRow(exam) {
  const page = exam.timing === "live" ? "monitor" : "results";
  return createRow([
    exam.title,
    exam.subject_name,
    formatDateTime(exam.ends_at),
    createExamBadge(exam),
    createLinkButton(page === "monitor" ? "Monitor" : "Results", `/teacher/exams/${exam.id}/${page}`),
  ]);
}

function showExams(exams) {
  const published = exams.filter((exam) => exam.status === "published");
  const counts = [
    exams.filter((exam) => exam.status === "draft").length,
    published.filter((exam) => exam.timing === "upcoming").length,
    published.filter((exam) => exam.timing === "live").length,
    exams.filter((exam) => exam.status === "results_published").length,
  ];
  COUNT_IDS.forEach((id, index) => {
    document.getElementById(id).textContent = counts[index];
  });

  const active = published.filter((exam) => exam.timing !== "upcoming");
  document.getElementById("exam-rows").replaceChildren(...active.map(createExamRow));
  const waitingCount = active.filter((exam) => exam.timing === "ended").length;
  document.getElementById("banner-text").textContent = waitingCount
    ? `Waiting for your results: ${waitingCount} exam(s).`
    : "All results are published.";
  tableStatus.textContent = active.length ? "" : "No exam is open or waiting for results.";
}

async function loadPage() {
  try {
    showExams(await api.get("/exams"));
  } catch (error) {
    COUNT_IDS.forEach((id) => { document.getElementById(id).textContent = "–"; });
    document.getElementById("banner-text").textContent = "";
    tableStatus.textContent = "Exams could not be loaded.";
    showMessage(error.message, "error");
  }
}

loadPage();
