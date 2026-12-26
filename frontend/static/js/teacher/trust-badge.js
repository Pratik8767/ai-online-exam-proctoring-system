/** A coloured label for a trust score. */

import { createElement } from "../common/ui.js";

// Below this score the server asks the teacher for a decision.
const LOW_TRUST_SCORE = 60;

export function createTrustBadge(score) {
  const className = score < LOW_TRUST_SCORE ? "badge-danger" : "badge-success";
  return createElement("span", { text: `${score} / 100`, className: `badge ${className}` });
}
