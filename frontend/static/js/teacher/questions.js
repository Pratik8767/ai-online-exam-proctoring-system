/** The question bank page: list, filters and row actions. */

import { api } from "../common/api.js";
import { formatLabel, formatQuestionType } from "../common/format.js";
import {
  addSelectOptions, createButton, createElement, createRow, debounce, showMessage, updatePager,
} from "../common/ui.js";
import { openQuestionDialog, setUpQuestionDialog } from "./question-form.js";

const PAGE_SIZE = 20;

const rows = document.getElementById("question-rows");
const tableStatus = document.getElementById("table-status");
const pager = document.getElementById("pager");
const filterForm = document.getElementById("filter-form");
const questionForm = document.getElementById("question-form");

let currentUser = null;
let subjectCodes = new Map();
let currentPage = 1;
let latestLoad = 0;

function getFilters() {
  const filters = new URLSearchParams({ page: currentPage, page_size: PAGE_SIZE });
  for (const name of ["search", "subject_id", "type", "difficulty"]) {
    const value = filterForm.elements[name].value;
    if (value) filters.set(name, value);
  }
  if (filterForm.elements.only_mine.checked) filters.set("only_mine", "true");
  return filters;
}

async function loadQuestions(page = currentPage) {
  currentPage = page;
  const loadNumber = ++latestLoad;
  try {
    const { items, total } = await api.get(`/questions?${getFilters()}`);
    // Ignore a slow reply if a newer search has already started.
    if (loadNumber !== latestLoad) return;
    if (!items.length && page > 1) {
      // The last question of this page was deleted.
      await loadQuestions(page - 1);
      return;
    }
    rows.replaceChildren(...items.map(createQuestionRow));
    tableStatus.textContent = total ? `${total} question(s)` : "No questions found.";
    updatePager(pager, { page, pageSize: PAGE_SIZE, total }, loadQuestions);
  } catch (error) {
    tableStatus.textContent = "Questions could not be loaded.";
    showMessage(error.message, "error");
  }
}

function createQuestionRow(question) {
  const isOwner = question.created_by === currentUser.id;
  const actions = isOwner
    ? createElement("div", { className: "row-actions" }, [
      createButton("Edit", () => openQuestionDialog(question)),
      createButton("Delete", () => deleteQuestion(question)),
    ])
    : createElement("span", { text: "Another teacher's question", className: "muted" });
  return createRow([
    createElement("div", { text: question.text, className: "question-text" }),
    subjectCodes.get(question.subject_id) ?? "Inactive subject",
    question.topic,
    formatQuestionType(question.type),
    formatLabel(question.difficulty),
    actions,
  ]);
}

async function deleteQuestion(question) {
  if (!window.confirm("Delete this question? Exams that already use it will keep it.")) return;
  try {
    await api.delete(`/questions/${question.id}`);
    showMessage("Question deleted.");
    await loadQuestions();
  } catch (error) {
    showMessage(error.message, "error");
  }
}

async function start() {
  setUpQuestionDialog(loadQuestions);
  document.getElementById("add-button").addEventListener("click", () => openQuestionDialog());
  document.addEventListener("questions-imported", () => loadQuestions(1));
  filterForm.addEventListener("submit", (event) => event.preventDefault());
  filterForm.addEventListener("input", debounce(() => loadQuestions(1)));
  try {
    const [user, subjects] = await Promise.all([api.get("/auth/me"), api.get("/subjects")]);
    currentUser = user;
    subjectCodes = new Map(subjects.map((subject) => [subject.id, subject.code]));
    for (const form of [filterForm, questionForm]) {
      addSelectOptions(form.elements.subject_id, subjects, (subject) => subject.name);
    }
    await loadQuestions();
  } catch (error) {
    tableStatus.textContent = "Questions could not be loaded.";
    showMessage(error.message, "error");
  }
}

start();
