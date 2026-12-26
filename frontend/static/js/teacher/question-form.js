/** The dialog for adding and editing a question. */

import { api } from "../common/api.js";
import { formatNumber } from "../common/format.js";
import { createElement, hideMessage, runWithDisabledSubmit, showMessage } from "../common/ui.js";

const OPTION_COUNT = 6;
const FIELDS_BY_TYPE = {
  single_choice: "choice-fields",
  multiple_choice: "choice-fields",
  true_false: "true-false-fields",
  numerical: "numerical-fields",
  descriptive: "descriptive-fields",
};

const dialog = document.getElementById("question-dialog");
const form = document.getElementById("question-form");
const optionRows = document.getElementById("option-rows");
const fields = form.elements;

let editedQuestion = null;
let afterSave = () => {};

function createOptionRow(number) {
  const correct = createElement("input");
  correct.type = "radio";
  correct.name = "correct_option";
  correct.setAttribute("aria-label", `Option ${number} is correct`);
  const text = createElement("input");
  text.type = "text";
  text.maxLength = 1000;
  text.setAttribute("aria-label", `Option ${number}`);
  return createElement("div", { className: "option-row" }, [correct, text]);
}

/** Show only the answer fields of the selected type. */
function showAnswerFields() {
  const type = fields.type.value;
  for (const elementId of new Set(Object.values(FIELDS_BY_TYPE))) {
    document.getElementById(elementId).hidden = elementId !== FIELDS_BY_TYPE[type];
  }
  for (const input of optionRows.querySelectorAll("[name=correct_option]")) {
    input.type = type === "multiple_choice" ? "checkbox" : "radio";
  }
}

export function openQuestionDialog(question = null) {
  editedQuestion = question;
  form.reset();
  hideMessage("dialog-message");
  document.getElementById("dialog-title").textContent = question ? "Edit question" : "Add question";
  if (question) {
    for (const name of ["subject_id", "topic", "type", "difficulty", "text"]) {
      fields[name].value = question[name];
    }
  }
  showAnswerFields();
  if (question) {
    fillAnswer(question);
  }
  dialog.showModal();
}

function fillAnswer(question) {
  if (question.type === "true_false") {
    fields.true_false_answer.value = question.options.find((option) => option.is_correct).text;
  } else {
    question.options.forEach((option, index) => {
      const [correct, text] = optionRows.children[index].children;
      correct.checked = option.is_correct;
      text.value = option.text;
    });
  }
  if (question.type === "numerical") {
    fields.numeric_answer.value = formatNumber(question.numeric_answer);
    fields.numeric_tolerance.value = formatNumber(question.numeric_tolerance);
  }
  fields.model_answer.value = question.model_answer ?? "";
  fields.keywords.value = question.keywords ?? "";
}

function readOptions() {
  if (fields.type.value === "true_false") {
    return ["True", "False"].map((text) => ({
      text, is_correct: text === fields.true_false_answer.value,
    }));
  }
  return [...optionRows.children]
    .map((row) => ({ text: row.children[1].value.trim(), is_correct: row.children[0].checked }))
    .filter((option) => option.text);
}

function readQuestion() {
  return {
    subject_id: Number(fields.subject_id.value),
    topic: fields.topic.value,
    type: fields.type.value,
    difficulty: fields.difficulty.value,
    text: fields.text.value,
    options: readOptions(),
    numeric_answer: fields.numeric_answer.value || null,
    numeric_tolerance: fields.numeric_tolerance.value || null,
    model_answer: fields.model_answer.value || null,
    keywords: fields.keywords.value || null,
  };
}

async function saveQuestion() {
  try {
    if (editedQuestion) {
      await api.put(`/questions/${editedQuestion.id}`, readQuestion());
    } else {
      await api.post("/questions", readQuestion());
    }
    dialog.close();
    showMessage("Question saved.");
    await afterSave();
  } catch (error) {
    showMessage(error.message, "error", "dialog-message");
    dialog.scrollTop = 0;
  }
}

/** Prepare the dialog once. The callback runs after every successful save. */
export function setUpQuestionDialog(onSaved) {
  afterSave = onSaved;
  for (let number = 1; number <= OPTION_COUNT; number += 1) {
    optionRows.append(createOptionRow(number));
  }
  fields.type.addEventListener("change", showAnswerFields);
  document.getElementById("cancel-button").addEventListener("click", () => dialog.close());
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    runWithDisabledSubmit(form, saveQuestion);
  });
}
