import { api } from "../common/api.js";
import {
  createButton, createElement, createRow, createStatusBadge,
  hideMessage, runWithDisabledSubmit, showMessage,
} from "../common/ui.js";

const SEARCH_DELAY_MS = 300;

const rows = document.getElementById("user-rows");
const tableStatus = document.getElementById("table-status");
const filterForm = document.getElementById("filter-form");
const dialog = document.getElementById("user-dialog");
const form = document.getElementById("user-form");

let editedUser = null;
let latestLoad = 0;
let searchTimer = null;

async function loadUsers() {
  const loadNumber = ++latestLoad;
  const filters = new URLSearchParams({ search: filterForm.elements.search.value });
  if (filterForm.elements.role.value) {
    filters.set("role", filterForm.elements.role.value);
  }
  try {
    const users = await api.get(`/users?${filters}`);
    // Ignore a slow reply if a newer search has already started.
    if (loadNumber !== latestLoad) return;
    rows.replaceChildren(...users.map(createUserRow));
    tableStatus.textContent = users.length ? `${users.length} user(s)` : "No users found.";
  } catch (error) {
    tableStatus.textContent = "Users could not be loaded.";
    showMessage(error.message, "error");
  }
}

function createUserRow(user) {
  const actions = createElement("div", { className: "row-actions" }, [
    createButton("Edit", () => openDialog(user)),
    createButton(user.is_active ? "Deactivate" : "Activate", () => toggleActive(user)),
  ]);
  const role = createElement("span", { text: user.role, className: "badge" });
  return createRow([user.full_name, user.email, role, createStatusBadge(user.is_active), actions]);
}

async function toggleActive(user) {
  if (user.is_active && !window.confirm(`Deactivate ${user.full_name}? They will be logged out.`)) {
    return;
  }
  try {
    await api.patch(`/users/${user.id}`, { is_active: !user.is_active });
    showMessage(`${user.full_name} is now ${user.is_active ? "inactive" : "active"}.`);
    await loadUsers();
  } catch (error) {
    showMessage(error.message, "error");
  }
}

function openDialog(user = null) {
  editedUser = user;
  form.reset();
  hideMessage("dialog-message");
  document.getElementById("dialog-title").textContent = user ? "Edit user" : "Add user";
  document.getElementById("role-field").hidden = Boolean(user);
  document.getElementById("password-hint").textContent = user
    ? "Leave empty to keep the current password."
    : "At least 8 characters.";
  form.elements.password.required = !user;
  if (user) {
    form.elements.full_name.value = user.full_name;
    form.elements.email.value = user.email;
  }
  dialog.showModal();
}

async function saveUser() {
  const data = {
    full_name: form.elements.full_name.value,
    email: form.elements.email.value,
  };
  if (form.elements.password.value) {
    data.password = form.elements.password.value;
  }
  try {
    if (editedUser) {
      await api.patch(`/users/${editedUser.id}`, data);
    } else {
      await api.post("/users", { ...data, role: form.elements.role.value });
    }
    dialog.close();
    showMessage("User saved.");
    await loadUsers();
  } catch (error) {
    showMessage(error.message, "error", "dialog-message");
  }
}

document.getElementById("add-button").addEventListener("click", () => openDialog());
document.getElementById("cancel-button").addEventListener("click", () => dialog.close());
form.addEventListener("submit", (event) => {
  event.preventDefault();
  runWithDisabledSubmit(form, saveUser);
});
filterForm.addEventListener("submit", (event) => event.preventDefault());
filterForm.addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(loadUsers, SEARCH_DELAY_MS);
});

loadUsers();
