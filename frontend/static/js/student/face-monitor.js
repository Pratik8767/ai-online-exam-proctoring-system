/** Watches the webcam and reports a missing face or several faces. */

import { closeCamera, isCameraWorking, openCamera } from "./camera.js";
import { createFaceCounter } from "./face-counter.js";

const CHECK_INTERVAL_MS = 500;
const REOPEN_INTERVAL_MS = 5000;

/** Reports one incident once, after it has lasted long enough. */
class Incident {
  constructor(type, limitMs, isHappening) {
    this.type = type;
    this.limitMs = limitMs;
    this.isHappening = isHappening;
    this.startedAt = null;
    this.isReported = false;
  }

  /** Return true at the moment when the incident must be reported. */
  update(faceCount, now) {
    if (!this.isHappening(faceCount)) {
      this.startedAt = null;
      this.isReported = false;
      return false;
    }
    this.startedAt ??= now;
    if (this.isReported || now - this.startedAt < this.limitMs) return false;
    this.isReported = true;
    return true;
  }
}

export class FaceMonitor {
  constructor(video, { onViolation, onStatus }) {
    this.video = video;
    this.onViolation = onViolation;
    this.onStatus = onStatus;
    this.countFaces = null;
    this.interval = null;
    this.lastOpenAt = 0;
    this.incidents = [
      new Incident("face_missing", 5000, (count) => count === 0),
      new Incident("multiple_faces", 2000, (count) => count > 1),
    ];
  }

  async start() {
    await this.reopenCamera();
    try {
      this.countFaces = await createFaceCounter();
    } catch (error) {
      console.error("Face detection could not start", error);
    }
    this.interval = setInterval(() => this.check(), CHECK_INTERVAL_MS);
  }

  async reopenCamera() {
    this.lastOpenAt = performance.now();
    try {
      await openCamera(this.video);
    } catch (error) {
      this.onStatus(error.message, false);
    }
  }

  check() {
    const now = performance.now();
    const isWorking = isCameraWorking(this.video);
    if (!isWorking && now - this.lastOpenAt > REOPEN_INTERVAL_MS) this.reopenCamera();

    // Without a working camera or model nobody can be seen, so the count is zero.
    const faceCount = isWorking && this.countFaces ? this.countFaces(this.video) : 0;
    if (isWorking) this.onStatus(describeFaces(faceCount), faceCount === 1);
    for (const incident of this.incidents) {
      if (incident.update(faceCount, now)) this.onViolation(incident.type);
    }
  }

  stop() {
    clearInterval(this.interval);
    closeCamera(this.video);
  }
}

export function describeFaces(count) {
  if (count === 0) return "No face visible";
  return count === 1 ? "Face visible" : `${count} faces visible`;
}
