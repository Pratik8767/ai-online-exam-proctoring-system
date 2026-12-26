/** Watches for tab switches, leaving fullscreen, and copy and paste. */

// A page that is being refreshed is gone before this delay ends, so a refresh is not reported.
const REPORT_DELAY_MS = 500;
const LEAVING_RESET_MS = 3000;

export class ActivityMonitor {
  constructor({ onViolation, onFullscreenExit }) {
    this.onViolation = onViolation;
    this.onFullscreenExit = onFullscreenExit;
    this.isAway = false;
    this.isLeavingPage = false;
    this.events = new AbortController();
  }

  start() {
    const listen = (target, type, handler) =>
      target.addEventListener(type, handler, { signal: this.events.signal });

    listen(window, "blur", () => this.checkAwaySoon());
    listen(document, "visibilitychange", () => this.checkAwaySoon());
    listen(window, "focus", () => { this.isAway = false; });
    listen(document, "fullscreenchange", () => this.checkFullscreen());
    listen(window, "beforeunload", () => this.noteLeaving());
    for (const type of ["copy", "cut", "paste"]) {
      listen(document, type, (event) => {
        event.preventDefault();
        this.onViolation("copy_paste");
      });
    }
    for (const type of ["contextmenu", "dragstart", "drop"]) {
      listen(document, type, (event) => event.preventDefault());
    }
  }

  stop() {
    this.events.abort();
  }

  noteLeaving() {
    this.isLeavingPage = true;
    setTimeout(() => { this.isLeavingPage = false; }, LEAVING_RESET_MS);
  }

  canReport() {
    return !this.isLeavingPage && !this.events.signal.aborted;
  }

  /** One visit to another tab or window is reported once. */
  checkAwaySoon() {
    setTimeout(() => {
      const isAwayNow = document.hidden || !document.hasFocus();
      if (isAwayNow && !this.isAway && this.canReport()) this.onViolation("tab_switch");
      this.isAway = isAwayNow;
    }, REPORT_DELAY_MS);
  }

  checkFullscreen() {
    if (document.fullscreenElement) return;
    this.onFullscreenExit();
    setTimeout(() => {
      if (this.canReport()) this.onViolation("fullscreen_exit");
    }, REPORT_DELAY_MS);
  }
}
