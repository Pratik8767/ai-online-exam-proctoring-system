/** Small helpers for building and updating pages. */

/** Create an element. Text is inserted safely, never as HTML. */
export function createElement(tag, { text = "", className = "" } = {}, children = []) {
  const element = document.createElement(tag);
  element.textContent = text;
  element.className = className;
  element.append(...children);
  return element;
}

export function createButton(label, onClick) {
  const button = createElement("button", { text: label, className: "button button-secondary" });
  button.type = "button";
  button.addEventListener("click", onClick);
  return button;
}

export function createStatusBadge(isActive) {
  return createElement("span", {
    text: isActive ? "Active" : "Inactive",
    className: `badge ${isActive ? "badge-success" : "badge-danger"}`,
  });
}

/** Create a table row. Each cell is either text or an element. */
export function createRow(cells) {
  return createElement("tr", {}, cells.map((cell) => createElement("td", {}, [cell])));
}

/** Show a message on the page or inside a dialog. */
export function showMessage(text, type = "success", elementId = "page-message") {
  const element = document.getElementById(elementId);
  element.textContent = text;
  element.className = `message message-${type}`;
  element.hidden = false;
}

export function hideMessage(elementId = "page-message") {
  document.getElementById(elementId).hidden = true;
}

/** Run a form action with its submit button disabled, so it cannot be sent twice. */
export async function runWithDisabledSubmit(form, action) {
  const button = form.querySelector("[type=submit]");
  button.disabled = true;
  try {
    await action();
  } finally {
    button.disabled = false;
  }
}

/** Fill a select box with options, keeping any placeholder it already has. */
export function addSelectOptions(select, items, getLabel) {
  select.append(...items.map((item) => new Option(getLabel(item), item.id)));
}

/** Show Previous and Next buttons when there is more than one page. */
export function updatePager(container, { page, pageSize, total }, onChange) {
  const pageCount = Math.max(1, Math.ceil(total / pageSize));
  container.hidden = pageCount === 1;
  const previous = createButton("Previous", () => onChange(page - 1));
  const next = createButton("Next", () => onChange(page + 1));
  previous.disabled = page <= 1;
  next.disabled = page >= pageCount;
  const label = createElement("span", { text: `Page ${page} of ${pageCount}` });
  container.replaceChildren(previous, label, next);
}

/** Wait until the user stops typing before running the action. */
export function debounce(action, delay = 300) {
  let timer = null;
  return () => {
    clearTimeout(timer);
    timer = setTimeout(action, delay);
  };
}
