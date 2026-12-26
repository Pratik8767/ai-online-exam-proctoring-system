/** The student section of the exam editor. */

import { createElement } from "../common/ui.js";

const list = document.getElementById("student-list");
const status = document.getElementById("student-status");
const search = document.getElementById("student-search");
const selectAll = document.getElementById("select-all");

let students = [];
let selectedIds = new Set();
let onEdited = () => {};

/** Prepare the section once. The callback runs after every unsaved change. */
export function setUpStudentSection(allStudents, onChange) {
  students = allStudents;
  onEdited = onChange;
  search.addEventListener("input", renderStudents);
  selectAll.addEventListener("change", () => {
    for (const student of getShownStudents()) {
      setSelected(student.id, selectAll.checked);
    }
    renderStudents();
    onEdited();
  });
}

/** Show which students are assigned to the exam. */
export function showExamStudents(exam) {
  selectedIds = new Set(exam.student_ids);
  document.getElementById("student-fields").disabled =
    exam.status === "results_published" || (exam.status !== "draft" && exam.timing === "ended");
  renderStudents();
}

export function readExamStudents() {
  return [...selectedIds];
}

function setSelected(studentId, isSelected) {
  if (isSelected) {
    selectedIds.add(studentId);
  } else {
    selectedIds.delete(studentId);
  }
}

function getShownStudents() {
  const term = search.value.trim().toLowerCase();
  return students.filter((student) =>
    `${student.full_name} ${student.email}`.toLowerCase().includes(term));
}

function renderStudents() {
  const shown = getShownStudents();
  list.replaceChildren(...shown.map(createStudentRow));
  updateStatus(shown);
}

function updateStatus(shown) {
  selectAll.checked = shown.length > 0 && shown.every((student) => selectedIds.has(student.id));
  status.textContent = students.length
    ? `${selectedIds.size} student(s) selected`
    : "There are no active students. Ask the administrator to add them.";
}

function createStudentRow(student) {
  const checkbox = createElement("input");
  checkbox.type = "checkbox";
  checkbox.checked = selectedIds.has(student.id);
  checkbox.addEventListener("change", () => {
    setSelected(student.id, checkbox.checked);
    updateStatus(getShownStudents());
    onEdited();
  });
  const name = createElement("span", { text: `${student.full_name} (${student.email})` });
  return createElement("label", { className: "check-label" }, [checkbox, name]);
}
