/** Turns stored values into readable text. */

const TYPE_LABELS = {
  single_choice: "Single correct",
  multiple_choice: "Multiple correct",
  true_false: "True / False",
  numerical: "Numerical",
  descriptive: "Descriptive",
};

export function formatQuestionType(type) {
  return TYPE_LABELS[type];
}

/** Change "results_published" to "Results published". */
export function formatLabel(value) {
  const text = value.replaceAll("_", " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** Show a UTC time from the server in the user's own timezone. */
export function formatDateTime(value) {
  return new Date(value).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
}

/** Remove extra zeros, for example "2.50" becomes "2.5". */
export function formatNumber(value) {
  return String(Number(value));
}

/** Convert a server time into the local format of a datetime-local input. */
export function toLocalInputValue(value) {
  const date = new Date(value);
  const localTime = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return localTime.toISOString().slice(0, 16);
}
