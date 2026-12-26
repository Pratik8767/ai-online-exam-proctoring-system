/** Live monitoring: alerts arrive over a WebSocket, the student table is refreshed regularly. */

import { api } from "../common/api.js";
import { formatLabel } from "../common/format.js";
import { createElement, createRow, showMessage } from "../common/ui.js";
import { LiveConnection } from "./live-connection.js";
import { createTrustBadge } from "./trust-badge.js";

const REFRESH_MS = 10000;

const content = document.getElementById("monitor-content");
const alertList = document.getElementById("alert-list");
const connectionState = document.getElementById("connection-state");
const examId = content.dataset.examId;

// Alerts that are already on the page, so a reload never shows one twice.
const shownAlertIds = new Set();

function createStatus(student) {
  if (!student.status) return "Not started";
  if (student.status !== "in_progress") return formatLabel(student.status);
  return createElement("span", {
    text: student.is_online ? "Online" : "Offline",
    className: `badge ${student.is_online ? "badge-success" : "badge-danger"}`,
  });
}

function showStudents(state) {
  document.getElementById("student-rows").replaceChildren(
    ...state.students.map((student) => createRow([
      student.student_name,
      createStatus(student),
      student.attempt_id ? `${student.answered_count} / ${state.question_count}` : "–",
      student.violation_count,
      student.attempt_id ? createTrustBadge(student.trust_score) : "–",
    ])),
  );
}

/** Add an alert at the top of the list. */
function addAlert(alert, isNew) {
  if (shownAlertIds.has(alert.violation_id)) return;
  shownAlertIds.add(alert.violation_id);
  const time = new Date(alert.occurred_at).toLocaleTimeString();
  alertList.prepend(createElement("li", { className: isNew ? "is-new" : "" }, [
    createElement("strong", { text: `${alert.student_name}: ${formatLabel(alert.type)}` }),
    createElement("span", { text: `${time}, -${alert.points_deducted} points`, className: "muted" }),
  ]));
  document.getElementById("no-alerts").hidden = true;
}

async function loadState() {
  try {
    const state = await api.get(`/monitoring/exams/${examId}`);
    document.getElementById("exam-title").textContent = `Live monitoring: ${state.exam_title}`;
    showStudents(state);
    // The server sends the newest first; adding the oldest first keeps the newest on top.
    state.alerts.reverse().forEach((alert) => addAlert(alert, false));
    content.hidden = false;
    return true;
  } catch (error) {
    showMessage(error.message, "error");
    return false;
  } finally {
    document.getElementById("monitor-loading").hidden = true;
  }
}

function showConnection(isConnected) {
  connectionState.textContent = isConnected ? "Live" : "Reconnecting…";
  connectionState.className = `badge ${isConnected ? "badge-success badge-live" : "badge-danger"}`;
}

async function start() {
  if (!await loadState()) return;
  new LiveConnection(`/ws/monitoring/${examId}`, {
    onOpen: () => {
      showConnection(true);
      loadState();
    },
    onMessage: (alert) => {
      addAlert(alert, true);
      loadState();
    },
    onLost: () => showConnection(false),
  });
  setInterval(loadState, REFRESH_MS);
}

start();
