/** The proctoring report of one attempt, with the teacher's decision. */

import { api } from "../common/api.js";
import { formatDateTime, formatLabel } from "../common/format.js";
import { createRow, runWithDisabledSubmit, showMessage } from "../common/ui.js";
import { createTrustBadge } from "./trust-badge.js";

const attemptId = document.getElementById("sheet-content").dataset.attemptId;
const form = document.getElementById("decision-form");

function describeReport(report) {
  if (report.needs_decision) return "The trust score is low. Decide before publishing the results.";
  return report.violations.length
    ? "Alerts can be wrong. Use them only as a hint."
    : "No violations were recorded.";
}

function showReport(report) {
  document.getElementById("trust-score").replaceChildren(createTrustBadge(report.trust_score));
  document.getElementById("violation-note").textContent = describeReport(report);
  document.getElementById("violation-table").hidden = !report.violations.length;
  document.getElementById("violation-rows").replaceChildren(...report.violations.map(
    (violation) => createRow([
      formatDateTime(violation.occurred_at),
      formatLabel(violation.type),
      `-${violation.points_deducted}`,
    ]),
  ));
  form.elements.decision.value = report.decision;
  form.elements.note.value = report.note ?? "";
  document.getElementById("decision-fields").disabled = report.is_locked;
}

async function loadReport() {
  try {
    showReport(await api.get(`/reviews/attempts/${attemptId}/proctoring`));
  } catch (error) {
    showMessage(error.message, "error");
  }
}

async function saveDecision() {
  try {
    showReport(await api.put(`/reviews/attempts/${attemptId}/decision`, {
      decision: form.elements.decision.value, note: form.elements.note.value,
    }));
    showMessage("Decision saved.");
  } catch (error) {
    showMessage(error.message, "error");
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  runWithDisabledSubmit(form, saveDecision);
});
loadReport();
