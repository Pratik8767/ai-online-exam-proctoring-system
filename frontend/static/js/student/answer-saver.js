/**
 * Sends answers to the server and keeps trying while the network is down.
 *
 * Answers that are not sent yet are also kept in the browser's storage, so they
 * survive a refresh or a power cut.
 */

import { api } from "../common/api.js";

const RETRY_DELAY_MS = 3000;
const REQUEST_TIMEOUT_MS = 10000;

export class AnswerSaver {
  /**
   * @param {object} attempt The attempt received from the server.
   * @param {object} events
   * @param {(state: "saving"|"saved"|"offline") => void} events.onStateChange
   * @param {(error: Error) => void} events.onClosed The attempt is over or open elsewhere.
   * @param {(error: Error) => void} events.onRejected The server refused one answer.
   */
  constructor(attempt, events) {
    this.path = `/attempts/${attempt.id}`;
    this.sessionToken = attempt.session_token;
    this.events = events;
    this.storageKey = `unsent-answers-${attempt.id}`;
    this.unsent = this.readStorage();
    this.timer = null;
    this.currentSend = null;
  }

  /** Remember the latest answer and send it after the delay. */
  add(questionId, answer, delay = 0) {
    // Removing first moves the answer to the end of the queue.
    this.unsent.delete(questionId);
    this.unsent.set(questionId, answer);
    this.writeStorage();
    this.events.onStateChange("saving");
    this.sendLater(delay);
  }

  sendLater(delay) {
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.sendAll(), delay);
  }

  /** Send everything now. Returns true if nothing is left to send. */
  sendAll() {
    clearTimeout(this.timer);
    this.currentSend ??= this.sendQueue().finally(() => { this.currentSend = null; });
    return this.currentSend;
  }

  async sendQueue() {
    while (this.unsent.size) {
      const [questionId, answer] = this.unsent.entries().next().value;
      try {
        await this.sendOne(questionId, answer);
      } catch (error) {
        if (error.code) {
          this.events.onClosed(error);
          return false;
        }
        if (error.status === 0 || error.status >= 500) {
          this.events.onStateChange("offline");
          this.sendLater(RETRY_DELAY_MS);
          return false;
        }
        this.events.onRejected(error);
      }
      // Keep the entry if the student changed the answer while it was being sent.
      if (this.unsent.get(questionId) === answer) this.unsent.delete(questionId);
      this.writeStorage();
    }
    this.events.onStateChange("saved");
    return true;
  }

  sendOne(questionId, answer) {
    const body = { ...answer, session_token: this.sessionToken };
    const options = { signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS) };
    return api.put(`${this.path}/answers/${questionId}`, body, options);
  }

  /** Stop sending. Used when the exam is over or open in another tab. */
  stop() {
    clearTimeout(this.timer);
  }

  clearStorage() {
    this.unsent.clear();
    this.writeStorage();
  }

  readStorage() {
    try {
      return new Map(JSON.parse(localStorage.getItem(this.storageKey)) ?? []);
    } catch {
      return new Map();
    }
  }

  writeStorage() {
    try {
      if (this.unsent.size) {
        localStorage.setItem(this.storageKey, JSON.stringify([...this.unsent]));
      } else {
        localStorage.removeItem(this.storageKey);
      }
    } catch {
      // Storage can be blocked. Answers are still sent to the server.
    }
  }
}
