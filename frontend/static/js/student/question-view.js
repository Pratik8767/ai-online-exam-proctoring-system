/** Draws one question and reads the student's answer. */

import { formatNumber } from "../common/format.js";
import { createElement } from "../common/ui.js";

const answerFields = document.getElementById("answer-fields");

export function createEmptyAnswer() {
  return {
    selected_option_ids: [], numeric_value: null, text_answer: null, is_marked_for_review: false,
  };
}

export function isAnswered(answer) {
  return answer.selected_option_ids.length > 0
    || answer.numeric_value !== null
    || Boolean(answer.text_answer?.trim());
}

/** Show the question. The callback receives the changed answer values. */
export function showQuestion(question, answer, number, onAnswer) {
  document.getElementById("question-number").textContent = `Question ${number}`;
  document.getElementById("question-text").textContent = question.text;
  document.getElementById("question-marks").textContent = describeMarks(question);
  if (question.type === "numerical") {
    answerFields.replaceChildren(createNumberInput(answer, onAnswer));
  } else if (question.type === "descriptive") {
    answerFields.replaceChildren(createTextInput(answer, onAnswer));
  } else {
    answerFields.replaceChildren(...createOptions(question, answer, onAnswer));
  }
}

function describeMarks(question) {
  const marks = `Marks: ${formatNumber(question.marks)}`;
  const negativeMarks = Number(question.negative_marks);
  return negativeMarks ? `${marks}, wrong answer: -${formatNumber(negativeMarks)}` : marks;
}

function createOptions(question, answer, onAnswer) {
  const isMultiple = question.type === "multiple_choice";
  const hint = isMultiple ? "Select all correct options." : "Select one option.";
  const labels = question.options.map((option) => {
    const input = createElement("input");
    input.type = isMultiple ? "checkbox" : "radio";
    input.name = "option";
    input.value = option.id;
    input.checked = answer.selected_option_ids.includes(option.id);
    input.addEventListener("change", () => {
      const checked = answerFields.querySelectorAll("input:checked");
      onAnswer({ selected_option_ids: [...checked].map((item) => Number(item.value)) });
    });
    return createElement("label", { className: "answer-option" }, [
      input, createElement("span", { text: option.text }),
    ]);
  });
  return [createElement("p", { text: hint, className: "muted" }), ...labels];
}

function createNumberInput(answer, onAnswer) {
  const input = createElement("input");
  input.type = "number";
  input.step = "any";
  input.value = answer.numeric_value === null ? "" : formatNumber(answer.numeric_value);
  input.addEventListener("input", () => {
    onAnswer({ numeric_value: input.value === "" ? null : input.value }, true);
  });
  return createElement("label", { text: "Your answer (a number)" }, [input]);
}

function createTextInput(answer, onAnswer) {
  const input = createElement("textarea");
  input.rows = 10;
  input.maxLength = 20000;
  input.value = answer.text_answer ?? "";
  input.addEventListener("input", () => onAnswer({ text_answer: input.value || null }, true));
  return createElement("label", { text: "Your answer" }, [input]);
}
