/** Counts faces with MediaPipe. Everything runs inside the browser. */

import { FaceDetector, FilesetResolver } from "/static/vendor/mediapipe/vision_bundle.mjs";

const WASM_FOLDER = "/static/vendor/mediapipe/wasm";
const MODEL_FILE = "/static/models/blaze_face_short_range.tflite";
const MIN_CONFIDENCE = 0.5;

/** Load the model and return a function that counts the faces in a video element. */
export async function createFaceCounter() {
  const files = await FilesetResolver.forVisionTasks(WASM_FOLDER);
  const detector = await FaceDetector.createFromOptions(files, {
    baseOptions: { modelAssetPath: MODEL_FILE },
    runningMode: "VIDEO",
    minDetectionConfidence: MIN_CONFIDENCE,
  });
  return (video) => detector.detectForVideo(video, performance.now()).detections.length;
}
