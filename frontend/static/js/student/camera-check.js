/** The camera test before the exam starts. */

import { openCamera } from "./camera.js";
import { createFaceCounter } from "./face-counter.js";
import { describeFaces } from "./face-monitor.js";

const CHECK_INTERVAL_MS = 500;

const video = document.getElementById("camera-video");
const status = document.getElementById("camera-status");

function showStatus(text, isGood) {
  status.textContent = text;
  status.classList.toggle("is-warning", !isGood);
}

/** Open the camera and show how many faces are visible. Returns true if the camera works. */
export async function checkCamera() {
  showStatus("Starting camera…", true);
  try {
    await openCamera(video);
    document.getElementById("camera-box").hidden = false;
    const countFaces = await createFaceCounter();
    setInterval(() => showFaceCount(countFaces(video)), CHECK_INTERVAL_MS);
    return true;
  } catch (error) {
    showStatus(`${error.message} If it still does not work, ask your teacher for help.`, false);
    return false;
  }
}

function showFaceCount(count) {
  const advice = count === 1 ? "You can start." : "Sit alone, in good light, facing the camera.";
  showStatus(`Camera works. ${describeFaces(count)}. ${advice}`, count === 1);
}
