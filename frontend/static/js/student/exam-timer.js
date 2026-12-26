/** Shows the remaining time. The server decides when the exam really ends. */

const LOW_TIME_SECONDS = 300;

export class ExamTimer {
  constructor(element, onEnd) {
    this.element = element;
    this.onEnd = onEnd;
    this.interval = null;
    this.endsAt = 0;
  }

  /** Start, or correct the display with a newer value from the server. */
  setRemaining(seconds) {
    this.endsAt = Date.now() + seconds * 1000;
    this.interval ??= setInterval(() => this.update(), 250);
    this.update();
  }

  update() {
    const seconds = Math.max(0, Math.ceil((this.endsAt - Date.now()) / 1000));
    this.element.textContent = formatTime(seconds);
    this.element.parentElement.classList.toggle("is-low", seconds <= LOW_TIME_SECONDS);
    if (seconds === 0) {
      this.stop();
      this.onEnd();
    }
  }

  stop() {
    clearInterval(this.interval);
    this.interval = null;
  }
}

function formatTime(totalSeconds) {
  const hours = Math.floor(totalSeconds / 3600);
  const parts = [Math.floor(totalSeconds / 60) % 60, totalSeconds % 60];
  if (hours) parts.unshift(hours);
  return parts.map((part) => String(part).padStart(2, "0")).join(":");
}
