/** Opens the webcam. The picture stays in this page and is never recorded or sent. */

const ERROR_MESSAGES = {
  NotAllowedError: "Camera permission was refused. Allow the camera in the browser and try again.",
  NotFoundError: "No camera was found on this device.",
  NotReadableError: "Another application is using the camera. Close it and try again.",
};

/** Show the camera picture in the video element. */
export async function openCamera(video) {
  if (!navigator.mediaDevices) {
    throw new Error("The camera works only on localhost or over HTTPS.");
  }
  try {
    video.srcObject = await navigator.mediaDevices.getUserMedia({
      video: { width: 640, height: 480 }, audio: false,
    });
    await video.play();
  } catch (error) {
    throw new Error(ERROR_MESSAGES[error.name] ?? "The camera could not be opened.");
  }
}

export function closeCamera(video) {
  video.srcObject?.getTracks().forEach((track) => track.stop());
  video.srcObject = null;
}

/** Check that the camera is still connected and sends pictures. */
export function isCameraWorking(video) {
  const [track] = video.srcObject?.getVideoTracks() ?? [];
  return track?.readyState === "live" && !track.muted && video.readyState >= 2;
}
