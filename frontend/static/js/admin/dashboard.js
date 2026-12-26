import { api } from "../common/api.js";
import { showMessage } from "../common/ui.js";

function setCount(elementId, count) {
  document.getElementById(elementId).textContent = count;
}

async function loadCounts() {
  try {
    const [users, subjects] = await Promise.all([api.get("/users/summary"), api.get("/subjects")]);
    setCount("student-count", users.students);
    setCount("teacher-count", users.teachers);
    setCount("admin-count", users.admins);
    setCount("subject-count", subjects.filter((subject) => subject.is_active).length);
  } catch (error) {
    showMessage(error.message, "error");
  }
}

loadCounts();
