/** Sends violations to the server and tries again if the network is down. */

import { api } from "../common/api.js";
import { formatLabel } from "../common/format.js";

const RETRY_DELAY_MS = 5000;

export class ViolationReporter {
  constructor(attempt, { onCounted, onClosed }) {
    this.path = `/attempts/${attempt.id}/violations`;
    this.sessionToken = attempt.session_token;
    this.onCounted = onCounted;
    this.onClosed = onClosed;
    this.isStopped = false;
  }

  async report(type) {
    if (this.isStopped) return;
    try {
      const reply = await api.post(this.path, { type, session_token: this.sessionToken });
      if (reply.is_counted) this.onCounted(formatLabel(type));
    } catch (error) {
      if (error.code) {
        this.onClosed(error);
      } else if (error.status === 0 || error.status >= 500) {
        setTimeout(() => this.report(type), RETRY_DELAY_MS);
      }
    }
  }

  stop() {
    this.isStopped = true;
  }
}
