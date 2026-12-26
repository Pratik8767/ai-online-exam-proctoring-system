/** The page with instructions and consent before an exam. */

import { api } from "../common/api.js";
import { formatDateTime, formatNumber } from "../common/format.js";
import { createElement, runWithDisabledSubmit, showMessage } from "../common/ui.js";
import { checkCamera } from "./camera-check.js";

const intro = document.getElementById("exam-intro");
const form = document.getElementById("consent-form");
const examId = Number(intro.dataset.examId);
const examPage = `/student/exams/${examId}/take`;

function showExam(exam) {
  const details = {
    Subject: exam.subject_name,
    Questions: exam.question_count,
    "Total marks": formatNumber(exam.total_marks),
    Duration: `${exam.duration_minutes} minutes`,
    "Closes at": formatDateTime(exam.ends_at),
  };
  document.getElementById("exam-title").textContent = exam.title;
  document.getElementById("exam-details").replaceChildren(
    ...Object.entries(details).flatMap(([label, value]) => [
      createElement("dt", { text: label }), createElement("dd", { text: value }),
    ]),
  );
  document.getElementById("exam-instructions").textContent = exam.instructions ?? "";
  document.getElementById("instructions-block").hidden = !exam.instructions;
  form.hidden = exam.timing !== "live";
  if (form.hidden) showMessage("This exam is not open now.", "error");
  prepareCameraCheck(exam.proctoring_enabled && !form.hidden);
  intro.hidden = false;
}

/** The exam can start only after the camera works, if the teacher asked for it. */
function prepareCameraCheck(isNeeded) {
  const startButton = document.getElementById("start-button");
  const cameraButton = document.getElementById("camera-button");
  document.getElementById("camera-check").hidden = !isNeeded;
  startButton.disabled = isNeeded;
  cameraButton.addEventListener("click", async () => {
    cameraButton.disabled = true;
    const isWorking = await checkCamera();
    startButton.disabled = !isWorking;
    cameraButton.disabled = isWorking;
  });
}

async function loadExam() {
  try {
    const exams = await api.get("/exams/assigned");
    const exam = exams.find((item) => item.id === examId);
    if (!exam) {
      showMessage("Exam not found.", "error");
    } else if (exam.attempt_status) {
      window.location.replace(examPage);
    } else {
      showExam(exam);
    }
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    document.getElementById("exam-loading").hidden = true;
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  runWithDisabledSubmit(form, async () => {
    try {
      await api.post("/attempts", {
        exam_id: examId, has_consented: form.elements.consent.checked,
      });
      window.location.replace(examPage);
    } catch (error) {
      showMessage(error.message, "error");
    }
  });
});

loadExam();
