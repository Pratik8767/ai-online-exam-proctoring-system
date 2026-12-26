/** The dialog for importing questions from a file. */

import { api } from "../common/api.js";
import { createElement, hideMessage, runWithDisabledSubmit, showMessage } from "../common/ui.js";

const dialog = document.getElementById("import-dialog");
const form = document.getElementById("import-form");
const errorList = document.getElementById("import-errors");

function clearResult() {
  hideMessage("import-message");
  errorList.hidden = true;
}

function showRowErrors(errors) {
  showMessage(`Nothing was imported. Fix ${errors.length} row(s) and upload again.`, "error", "import-message");
  errorList.replaceChildren(
    ...errors.map((error) => createElement("li", { text: `Row ${error.row}: ${error.message}` })),
  );
  errorList.hidden = false;
}

async function importFile() {
  clearResult();
  try {
    const report = await api.post("/questions/import", new FormData(form));
    if (report.errors.length) {
      showRowErrors(report.errors);
      return;
    }
    dialog.close();
    showMessage(`${report.imported_count} question(s) imported.`);
    document.dispatchEvent(new Event("questions-imported"));
  } catch (error) {
    showMessage(error.message, "error", "import-message");
  } finally {
    // The browser refuses to send a file that was edited after it was selected.
    form.reset();
  }
}

document.getElementById("import-button").addEventListener("click", () => {
  form.reset();
  clearResult();
  dialog.showModal();
});
document.getElementById("import-cancel-button").addEventListener("click", () => dialog.close());
form.addEventListener("submit", (event) => {
  event.preventDefault();
  runWithDisabledSubmit(form, importFile);
});
