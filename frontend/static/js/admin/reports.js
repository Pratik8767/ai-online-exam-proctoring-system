/** Totals and charts for the whole system. */

import { api } from "../common/api.js";
import { describeChart, drawBarChart } from "../common/charts.js";
import { formatLabel } from "../common/format.js";
import { showMessage } from "../common/ui.js";

const status = document.getElementById("page-status");

function setText(elementId, text) {
  document.getElementById(elementId).textContent = text;
}

function formatPercentage(value) {
  return value === null ? "–" : `${value}%`;
}

function showSubjects(subjects) {
  document.getElementById("no-subjects").hidden = subjects.length > 0;
  document.getElementById("subject-chart-box").hidden = !subjects.length;
  if (!subjects.length) return;
  const canvas = document.getElementById("subject-chart");
  const labels = subjects.map((subject) => subject.subject_name);
  const averages = subjects.map((subject) => subject.average_percentage);
  drawBarChart(canvas, labels, averages, { isRows: true });
  describeChart(canvas, "Average percentage by subject", labels, averages);
}

function showViolations(violations) {
  const canvas = document.getElementById("violation-chart");
  const labels = violations.map((violation) => formatLabel(violation.type));
  const counts = violations.map((violation) => violation.count);
  drawBarChart(canvas, labels, counts, { isPercentage: false, isRows: true });
  describeChart(canvas, "Number of alerts by type", labels, counts);
}

async function loadReport() {
  try {
    const overview = await api.get("/analytics/overview");
    setText("exam-count", overview.exam_count);
    setText("attempt-count", overview.attempt_count);
    setText("average-score", formatPercentage(overview.average_percentage));
    setText("pass-rate", formatPercentage(overview.pass_rate));
    document.getElementById("report-content").hidden = false;
    showSubjects(overview.subjects);
    showViolations(overview.violations);
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    status.hidden = true;
  }
}

loadReport();
