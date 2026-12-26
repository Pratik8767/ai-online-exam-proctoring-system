/** Sends every request to the backend API. */

const LOGIN_PAGE = "/login";

/** An error from the API. Status 0 means that the server was not reached. */
export class ApiError extends Error {
  constructor(message, status = 0, code = null) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

/** Send JSON or a form with files, and return the JSON reply. Throws an Error with a readable message. */
async function sendRequest(method, path, body, extraOptions = {}) {
  const options = { method, headers: {}, ...extraOptions };
  if (body instanceof FormData) {
    options.body = body;
  } else if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(`/api${path}`, options);
  } catch {
    throw new ApiError("Cannot reach the server. Check your connection.");
  }

  if (response.status === 401 && window.location.pathname !== LOGIN_PAGE) {
    window.location.assign(LOGIN_PAGE);
  }
  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(
      data?.detail ?? "Something went wrong. Please try again.", response.status, data?.code,
    );
  }
  return data;
}

export const api = {
  get: (path) => sendRequest("GET", path),
  post: (path, body) => sendRequest("POST", path, body),
  put: (path, body, options) => sendRequest("PUT", path, body, options),
  patch: (path, body) => sendRequest("PATCH", path, body),
  delete: (path) => sendRequest("DELETE", path),
};
