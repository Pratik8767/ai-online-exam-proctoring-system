/** Coloured labels for the state of an exam. */

import { formatLabel } from "./format.js";
import { createElement } from "./ui.js";

/** Show whether the exam window is upcoming, live or ended. */
export function createTimingBadge(timing) {
  const className = timing === "live" ? "badge badge-success badge-live" : "badge";
  return createElement("span", { text: formatLabel(timing), className });
}

/** Show "Draft" for a draft; otherwise the timing or the final status. */
export function createExamBadge(exam) {
  if (exam.status === "published") return createTimingBadge(exam.timing);
  return createElement("span", { text: formatLabel(exam.status), className: "badge" });
}
