/** The numbered buttons that show the state of every question. */

import { createElement } from "../common/ui.js";
import { isAnswered } from "./question-view.js";

const palette = document.getElementById("palette");

export function createPalette(questions, onSelect) {
  palette.replaceChildren(...questions.map((_question, index) => {
    const button = createElement("button", { text: index + 1 });
    button.type = "button";
    button.addEventListener("click", () => onSelect(index));
    return button;
  }));
}

export function updatePaletteButton(index, answer, isCurrent) {
  const button = palette.children[index];
  const answered = isAnswered(answer);
  button.classList.toggle("is-answered", answered);
  button.classList.toggle("is-marked", answer.is_marked_for_review);
  button.setAttribute("aria-current", String(isCurrent));
  const state = [answered ? "answered" : "not answered"];
  if (answer.is_marked_for_review) state.push("marked for review");
  button.setAttribute("aria-label", `Question ${index + 1}, ${state.join(", ")}`);
}
