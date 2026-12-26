/** The question section of the exam editor. */

import { api } from "../common/api.js";
import { formatLabel, formatNumber, formatQuestionType } from "../common/format.js";
import {
  createButton, createElement, createRow, debounce, showMessage, updatePager,
} from "../common/ui.js";

const PAGE_SIZE = 10;
const DEFAULT_MARKS = "1";

const selectedRows = document.getElementById("selected-rows");
const selectedStatus = document.getElementById("selected-status");
const pickerRows = document.getElementById("picker-rows");
const pickerStatus = document.getElementById("picker-status");
const pickerPager = document.getElementById("picker-pager");
const pickerSearch = document.getElementById("picker-search");

let subjectId = null;
let selected = [];
let pickerItems = [];
let latestLoad = 0;
let onEdited = () => {};

/** Prepare the section once. The callback runs after every unsaved change. */
export function setUpQuestionSection(onChange) {
  onEdited = onChange;
  pickerSearch.addEventListener("input", debounce(() => loadPicker(1)));
}

/** Show the saved questions of the exam. */
export function showExamQuestions(exam) {
  subjectId = exam.subject_id;
  selected = exam.questions.map((question) => ({
    ...question,
    marks: formatNumber(question.marks),
    negative_marks: formatNumber(question.negative_marks),
  }));
  const isDraft = exam.status === "draft";
  document.getElementById("question-fields").disabled = !isDraft;
  document.getElementById("question-picker").hidden = !isDraft;
  renderSelected();
  if (isDraft) loadPicker(1);
}

export function readExamQuestions() {
  return selected.map(({ question_id, marks, negative_marks }) => ({
    question_id, marks, negative_marks: negative_marks || "0",
  }));
}

function renderSelected() {
  selectedRows.replaceChildren(...selected.map(createSelectedRow));
  updateTotal();
}

function updateTotal() {
  const total = selected.reduce((sum, question) => sum + Number(question.marks), 0);
  selectedStatus.textContent = selected.length
    ? `${selected.length} question(s), ${formatNumber(total.toFixed(2))} marks in total`
    : "No questions added yet.";
}

function createSelectedRow(question) {
  const negativeInput = createMarksInput(question, "negative_marks", "Negative marks", "0");
  negativeInput.disabled = question.type === "descriptive";
  return createRow([
    createElement("div", { text: question.text, className: "question-text" }),
    formatQuestionType(question.type),
    createMarksInput(question, "marks", "Marks", "0.01"),
    negativeInput,
    createButton("Remove", () => removeQuestion(question)),
  ]);
}

function createMarksInput(question, field, label, minimum) {
  const input = createElement("input", { className: "marks-input" });
  Object.assign(input, {
    type: "number", min: minimum, max: "1000", step: "0.01", required: true, value: question[field],
  });
  input.setAttribute("aria-label", label);
  input.addEventListener("input", () => {
    question[field] = input.value;
    updateTotal();
    onEdited();
  });
  return input;
}

function removeQuestion(question) {
  selected = selected.filter((item) => item !== question);
  renderSelected();
  renderPicker();
  onEdited();
}

function addQuestion(question) {
  selected.push({
    question_id: question.id,
    text: question.text,
    type: question.type,
    marks: DEFAULT_MARKS,
    negative_marks: "0",
  });
  renderSelected();
  renderPicker();
  onEdited();
}

async function loadPicker(page) {
  const loadNumber = ++latestLoad;
  const filters = new URLSearchParams({
    subject_id: subjectId, search: pickerSearch.value, page, page_size: PAGE_SIZE,
  });
  try {
    const { items, total } = await api.get(`/questions?${filters}`);
    if (loadNumber !== latestLoad) return;
    pickerItems = items;
    renderPicker();
    pickerStatus.textContent = total ? "" : "No questions found for this subject.";
    updatePager(pickerPager, { page, pageSize: PAGE_SIZE, total }, loadPicker);
  } catch (error) {
    showMessage(error.message, "error");
  }
}

function renderPicker() {
  const selectedIds = new Set(selected.map((question) => question.question_id));
  pickerRows.replaceChildren(...pickerItems.map((question) => {
    const isAdded = selectedIds.has(question.id);
    const button = createButton(isAdded ? "Added" : "Add", () => addQuestion(question));
    button.disabled = isAdded;
    return createRow([
      createElement("div", { text: question.text, className: "question-text" }),
      question.topic,
      formatQuestionType(question.type),
      formatLabel(question.difficulty),
      button,
    ]);
  }));
}
