/** The exam editor: connects settings, questions, students and publishing. */

import { api } from "../common/api.js";
import { createExamBadge } from "../common/exam-badges.js";
import { formatNumber } from "../common/format.js";
import { addSelectOptions, runWithDisabledSubmit, showMessage } from "../common/ui.js";
import { fillExamForm, readExamForm } from "./exam-form.js";
import { readExamQuestions, setUpQuestionSection, showExamQuestions } from "./exam-questions.js";
import { readExamStudents, setUpStudentSection, showExamStudents } from "./exam-students.js";

const editor = document.getElementById("exam-editor");
const examPath = `/exams/${editor.dataset.examId}`;
const settingsForm = document.getElementById("exam-form");
const publishButton = document.getElementById("publish-button");
const unpublishButton = document.getElementById("unpublish-button");
const deleteButton = document.getElementById("delete-button");

// Names of the sections with changes that are not saved yet.
const unsavedSections = new Set();

const sections = {
  settings: {
    form: settingsForm,
    show: (exam) => fillExamForm(settingsForm, exam),
    save: () => api.put(examPath, readExamForm(settingsForm)),
  },
  questions: {
    form: document.getElementById("selected-form"),
    show: showExamQuestions,
    save: () => api.put(`${examPath}/questions`, { questions: readExamQuestions() }),
  },
  students: {
    form: document.getElementById("student-form"),
    show: showExamStudents,
    save: () => api.put(`${examPath}/students`, { student_ids: readExamStudents() }),
  },
};

function showHeader(exam) {
  const isDraft = exam.status === "draft";
  document.getElementById("exam-title").textContent = exam.title;
  document.getElementById("exam-badges").replaceChildren(createExamBadge(exam));
  document.getElementById("exam-summary").textContent =
    `${exam.question_count} question(s), ${formatNumber(exam.total_marks)} marks, ${exam.student_count} student(s)`;
  document.getElementById("settings-fields").disabled = !isDraft;
  document.getElementById("locked-note").hidden = isDraft;
  publishButton.hidden = !isDraft;
  deleteButton.hidden = !isDraft;
  document.getElementById("results-link").hidden = isDraft;
  document.getElementById("monitor-link").hidden = exam.status !== "published";
  unpublishButton.hidden = exam.status !== "published";
}

/** Refresh the page from the server's reply, keeping unsaved work in other sections. */
function showExam(exam) {
  showHeader(exam);
  for (const [name, section] of Object.entries(sections)) {
    if (!unsavedSections.has(name)) section.show(exam);
  }
}

function saveSection(name) {
  const section = sections[name];
  return runWithDisabledSubmit(section.form, async () => {
    try {
      const exam = await section.save();
      unsavedSections.delete(name);
      showExam(exam);
      showMessage(`Saved: ${name}.`);
    } catch (error) {
      showMessage(error.message, "error");
    }
    window.scrollTo({ top: 0 });
  });
}

async function changeStatus(button, action, successMessage) {
  if (unsavedSections.size) {
    showMessage(`Save your changes first: ${[...unsavedSections].join(", ")}.`, "error");
    return;
  }
  button.disabled = true;
  try {
    showExam(await api.post(`${examPath}/${action}`));
    showMessage(successMessage);
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    button.disabled = false;
  }
}

async function deleteExam() {
  if (!window.confirm("Delete this exam? This cannot be undone.")) return;
  try {
    await api.delete(examPath);
    unsavedSections.clear();
    window.location.assign("/teacher/exams");
  } catch (error) {
    showMessage(error.message, "error");
  }
}

function connectEvents() {
  for (const [name, section] of Object.entries(sections)) {
    section.form.addEventListener("submit", (event) => {
      event.preventDefault();
      saveSection(name);
    });
  }
  settingsForm.addEventListener("input", () => unsavedSections.add("settings"));
  publishButton.addEventListener("click", () =>
    changeStatus(publishButton, "publish", "Exam published. Assigned students can see it now."));
  unpublishButton.addEventListener("click", () =>
    changeStatus(unpublishButton, "unpublish", "Exam moved back to draft."));
  deleteButton.addEventListener("click", deleteExam);
  window.addEventListener("beforeunload", (event) => {
    if (unsavedSections.size) event.preventDefault();
  });
}

async function start() {
  try {
    const [exam, subjects, students] = await Promise.all([
      api.get(examPath), api.get("/subjects"), api.get("/exams/student-choices"),
    ]);
    addSelectOptions(settingsForm.elements.subject_id, subjects, (subject) => subject.name);
    setUpQuestionSection(() => unsavedSections.add("questions"));
    setUpStudentSection(students, () => unsavedSections.add("students"));
    connectEvents();
    showExam(exam);
    editor.hidden = false;
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    document.getElementById("exam-loading").hidden = true;
  }
}

start();
