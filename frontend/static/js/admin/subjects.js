import { api } from "../common/api.js";
import {
  createButton, createElement, createRow, createStatusBadge,
  hideMessage, runWithDisabledSubmit, showMessage,
} from "../common/ui.js";

const rows = document.getElementById("subject-rows");
const tableStatus = document.getElementById("table-status");
const dialog = document.getElementById("subject-dialog");
const form = document.getElementById("subject-form");

let editedSubject = null;

async function loadSubjects() {
  try {
    const subjects = await api.get("/subjects");
    rows.replaceChildren(...subjects.map(createSubjectRow));
    tableStatus.textContent = subjects.length ? `${subjects.length} subject(s)` : "No subjects yet.";
  } catch (error) {
    tableStatus.textContent = "Subjects could not be loaded.";
    showMessage(error.message, "error");
  }
}

function createSubjectRow(subject) {
  const actions = createElement("div", { className: "row-actions" }, [
    createButton("Edit", () => openDialog(subject)),
    createButton(subject.is_active ? "Deactivate" : "Activate", () => toggleActive(subject)),
  ]);
  return createRow([subject.code, subject.name, createStatusBadge(subject.is_active), actions]);
}

async function toggleActive(subject) {
  try {
    await api.patch(`/subjects/${subject.id}`, { is_active: !subject.is_active });
    showMessage(`${subject.name} is now ${subject.is_active ? "inactive" : "active"}.`);
    await loadSubjects();
  } catch (error) {
    showMessage(error.message, "error");
  }
}

function openDialog(subject = null) {
  editedSubject = subject;
  form.reset();
  hideMessage("dialog-message");
  document.getElementById("dialog-title").textContent = subject ? "Edit subject" : "Add subject";
  if (subject) {
    form.elements.name.value = subject.name;
    form.elements.code.value = subject.code;
  }
  dialog.showModal();
}

async function saveSubject() {
  const data = { name: form.elements.name.value, code: form.elements.code.value };
  try {
    if (editedSubject) {
      await api.patch(`/subjects/${editedSubject.id}`, data);
    } else {
      await api.post("/subjects", data);
    }
    dialog.close();
    showMessage("Subject saved.");
    await loadSubjects();
  } catch (error) {
    showMessage(error.message, "error", "dialog-message");
  }
}

document.getElementById("add-button").addEventListener("click", () => openDialog());
document.getElementById("cancel-button").addEventListener("click", () => dialog.close());
form.addEventListener("submit", (event) => {
  event.preventDefault();
  runWithDisabledSubmit(form, saveSubject);
});

loadSubjects();
