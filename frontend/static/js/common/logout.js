import { api } from "./api.js";
import { showMessage } from "./ui.js";

document.getElementById("logout-button").addEventListener("click", async () => {
  try {
    await api.post("/auth/logout");
    window.location.assign("/login");
  } catch (error) {
    showMessage(error.message, "error");
  }
});
