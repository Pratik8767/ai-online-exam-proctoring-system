import { api } from "../common/api.js";
import { createElement, showMessage } from "../common/ui.js";

const list = document.getElementById("subject-list");
const status = document.getElementById("subject-status");

async function loadSubjects() {
  try {
    const subjects = await api.get("/subjects");
    const items = subjects.map((subject) =>
      createElement("li", { text: `${subject.code}: ${subject.name}` }));
    list.replaceChildren(...items);
    status.textContent = subjects.length ? "" : "No subjects have been added yet.";
  } catch (error) {
    status.textContent = "Subjects could not be loaded.";
    showMessage(error.message, "error");
  }
}

loadSubjects();
