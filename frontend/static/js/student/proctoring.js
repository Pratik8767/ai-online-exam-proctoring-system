/** Controls fullscreen and all monitors during an exam. */

import { ActivityMonitor } from "./activity-monitor.js";
import { FaceMonitor } from "./face-monitor.js";
import { ViolationReporter } from "./violation-reporter.js";

const gate = document.getElementById("exam-gate");
const gateButton = document.getElementById("gate-button");
const cameraStatus = document.getElementById("camera-status");

function showCameraStatus(text, isGood) {
  cameraStatus.textContent = text;
  cameraStatus.classList.toggle("is-warning", !isGood);
}

export class Proctoring {
  /**
   * @param {object} attempt The attempt received from the server.
   * @param {object} events
   * @param {(isVisible: boolean) => void} events.onExamVisible Show or hide the questions.
   * @param {(name: string) => void} events.onCounted A violation was counted.
   * @param {(error: Error) => void} events.onClosed The attempt is over or open elsewhere.
   */
  constructor(attempt, { onExamVisible, onCounted, onClosed }) {
    this.onExamVisible = onExamVisible;
    this.usesCamera = attempt.proctoring_enabled;
    this.isStarted = false;
    this.reporter = new ViolationReporter(attempt, { onCounted, onClosed });
    const onViolation = (type) => this.reporter.report(type);
    this.activityMonitor = new ActivityMonitor({
      onViolation, onFullscreenExit: () => this.showGate("Return to the exam"),
    });
    this.faceMonitor = new FaceMonitor(document.getElementById("camera-video"), {
      onViolation, onStatus: showCameraStatus,
    });
    gateButton.addEventListener("click", () => this.enterExam());
  }

  /** Hide the questions until the student clicks. Browsers allow fullscreen only after a click. */
  showGate(buttonText) {
    gateButton.textContent = buttonText;
    gateButton.disabled = false;
    gate.hidden = false;
    this.onExamVisible(false);
  }

  async enterExam() {
    gateButton.disabled = true;
    const isFullscreen = await requestFullscreen();
    if (!this.isStarted) await this.startMonitors(isFullscreen);
    gate.hidden = true;
    this.onExamVisible(true);
  }

  async startMonitors(isFullscreen) {
    this.isStarted = true;
    if (this.usesCamera) {
      document.getElementById("camera-box").hidden = false;
      await this.faceMonitor.start();
    }
    // Started last, because the camera question of the browser takes the focus away.
    this.activityMonitor.start();
    // The exam continues without fullscreen, but the teacher is informed.
    if (!isFullscreen) this.reporter.report("fullscreen_exit");
  }

  stop() {
    this.reporter.stop();
    this.activityMonitor.stop();
    this.faceMonitor.stop();
    gate.hidden = true;
    if (document.fullscreenElement) document.exitFullscreen();
  }
}

async function requestFullscreen() {
  try {
    await document.documentElement.requestFullscreen();
    return true;
  } catch {
    return false;
  }
}
