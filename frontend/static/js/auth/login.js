import { api } from "../common/api.js";
import { hideMessage, runWithDisabledSubmit, showMessage } from "../common/ui.js";

const form = document.getElementById("login-form");

form.addEventListener("submit", (event) => {
  event.preventDefault();
  hideMessage();
  runWithDisabledSubmit(form, async () => {
    try {
      await api.post("/auth/login", {
        email: form.elements.email.value,
        password: form.elements.password.value,
      });
      window.location.assign("/");
    } catch (error) {
      showMessage(error.message, "error");
    }
  });
});
