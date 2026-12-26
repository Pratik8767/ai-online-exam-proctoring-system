/** Sends every request to the backend API. */

const LOGIN_PAGE = "/login";

/** Send JSON or a form with files, and return the JSON reply. Throws an Error with a readable message. */
async function sendRequest(method, path, body) {
  const options = { method, headers: {} };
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
    throw new Error("Cannot reach the server. Check your connection.");
  }

  if (response.status === 401 && window.location.pathname !== LOGIN_PAGE) {
    window.location.assign(LOGIN_PAGE);
  }
  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(data?.detail ?? "Something went wrong. Please try again.");
  }
  return data;
}

export const api = {
  get: (path) => sendRequest("GET", path),
  post: (path, body) => sendRequest("POST", path, body),
  put: (path, body) => sendRequest("PUT", path, body),
  patch: (path, body) => sendRequest("PATCH", path, body),
  delete: (path) => sendRequest("DELETE", path),
};
