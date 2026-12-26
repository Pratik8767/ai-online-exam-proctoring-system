/** The rank list of one exam, with the publish button. */

import { api } from "../common/api.js";
import { formatLabel, formatNumber } from "../common/format.js";
import { createElement, createRow, showMessage } from "../common/ui.js";
import { createTrustBadge } from "./trust-badge.js";

const content = document.getElementById("results-content");
const publishButton = document.getElementById("publish-button");
const resultsPath = `/results/exams/${content.dataset.examId}`;

function describeStatus(row, hasEnded) {
  if (row.status) return formatLabel(row.status);
  return hasEnded ? "Absent" : "Not started";
}

function createOutcome(row) {
  if (row.score === null) return "";
  if (row.pending_count) {
    return createElement("span", { text: `${row.pending_count} to mark`, className: "badge" });
  }
  if (row.needs_decision) {
    return createElement("span", { text: "Decision needed", className: "badge badge-danger" });
  }
  if (row.decision === "disqualified") {
    return createElement("span", { text: "Disqualified", className: "badge badge-danger" });
  }
  return createElement("span", {
    text: row.is_passed ? "Pass" : "Fail",
    className: `badge ${row.is_passed ? "badge-success" : "badge-danger"}`,
  });
}

function createStudentCell(row) {
  return createElement("div", { className: "two-lines" }, [
    createElement("strong", { text: row.student_name }),
    createElement("small", { text: row.email, className: "muted" }),
  ]);
}

function createScore(row, maxScore) {
  if (row.score === null) return "–";
  const text = `${formatNumber(row.score)} / ${formatNumber(maxScore)}`;
  return createElement("span", { text, className: "nowrap" });
}

function createAnswerLink(row) {
  if (row.score === null) return "";
  const link = createElement("a", { text: "View answers", className: "nowrap" });
  link.href = `/teacher/attempts/${row.attempt_id}`;
  return link;
}

function showResults(results) {
  document.getElementById("exam-title").textContent = `Results: ${results.exam_title}`;
  document.getElementById("publish-note").textContent =
    results.publish_blocker ?? "Ready to publish. Marks are locked after publishing.";
  publishButton.disabled = results.publish_blocker !== null;
  document.getElementById("result-rows").replaceChildren(...results.rows.map((row) => createRow([
    row.rank ?? "–",
    createStudentCell(row),
    describeStatus(row, results.has_ended),
    createScore(row, results.max_score),
    row.percentage === null ? "–" : `${formatNumber(row.percentage)}%`,
    row.trust_score === null ? "–" : createTrustBadge(row.trust_score),
    createOutcome(row),
    createAnswerLink(row),
  ])));
  content.hidden = false;
}

async function loadResults() {
  try {
    showResults(await api.get(resultsPath));
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    document.getElementById("results-loading").hidden = true;
  }
}

async function publishResults() {
  if (!window.confirm("Publish the results? Marks cannot be changed afterwards.")) return;
  publishButton.disabled = true;
  try {
    showResults(await api.post(`${resultsPath}/publish`));
    showMessage("Results published. Students can see them now.");
  } catch (error) {
    showMessage(error.message, "error");
    await loadResults();
  }
}

publishButton.addEventListener("click", publishResults);
document.getElementById("refresh-button").addEventListener("click", loadResults);
loadResults();
