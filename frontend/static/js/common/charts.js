/** Simple charts in the colours of the application. Each chart shows one set of values. */

const styles = getComputedStyle(document.documentElement);
const readColor = (name) => styles.getPropertyValue(name).trim();

// Chart.js calls these functions on every update, so a theme change needs only an update.
const PRIMARY = () => readColor("--color-chart");
const SURFACE = () => readColor("--color-surface");
const GRID = () => readColor("--color-border");
const TEXT = () => readColor("--color-muted");

window.Chart.defaults.font.family = readColor("--font");

const ROW_HEIGHT = 40;
const MAX_LABEL_LENGTH = 24;

window.addEventListener("themechange", () => {
  Object.values(window.Chart.instances).forEach((chart) => chart.update());
});

function shorten(label) {
  return label.length > MAX_LABEL_LENGTH ? `${label.slice(0, MAX_LABEL_LENGTH)}…` : label;
}

/** Settings of the axis with the numbers. A percentage always runs from 0 to 100. */
function createValueAxis(isPercentage) {
  return {
    min: 0,
    max: isPercentage ? 100 : undefined,
    ticks: { color: TEXT, precision: 0 },
    grid: { color: GRID },
    border: { display: false },
  };
}

function createLabelAxis(labels) {
  return {
    ticks: { color: TEXT, callback: (_value, index) => shorten(labels[index]) },
    grid: { display: false },
  };
}

function createOptions(isPercentage) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      legend: { display: false },
      tooltip: {
        displayColors: false,
        callbacks: { label: (item) => (isPercentage ? `${item.raw}%` : String(item.raw)) },
      },
    },
  };
}

/** Draw upright bars, or rows if the labels are long. */
export function drawBarChart(canvas, labels, values, { isPercentage = true, isRows = false } = {}) {
  if (isRows) {
    canvas.parentElement.style.height = `${labels.length * ROW_HEIGHT + 40}px`;
  }
  const valueAxis = createValueAxis(isPercentage);
  const labelAxis = createLabelAxis(labels);
  return new window.Chart(canvas, {
    type: "bar",
    data: {
      labels,
      datasets: [{ data: values, backgroundColor: PRIMARY, borderRadius: 6, maxBarThickness: 28 }],
    },
    options: {
      ...createOptions(isPercentage),
      indexAxis: isRows ? "y" : "x",
      interaction: { mode: "index", axis: isRows ? "y" : "x", intersect: false },
      scales: isRows ? { x: valueAxis, y: labelAxis } : { x: labelAxis, y: valueAxis },
    },
  });
}

/** Draw how a percentage changes over time. */
export function drawLineChart(canvas, labels, values) {
  return new window.Chart(canvas, {
    type: "line",
    data: {
      labels,
      datasets: [{
        data: values,
        borderColor: PRIMARY,
        borderWidth: 2,
        pointRadius: 5,
        pointHoverRadius: 7,
        pointBackgroundColor: PRIMARY,
        pointBorderColor: SURFACE,
        pointBorderWidth: 2,
      }],
    },
    options: {
      ...createOptions(true),
      interaction: { mode: "index", intersect: false },
      scales: { x: createLabelAxis(labels), y: createValueAxis(true) },
    },
  });
}

/** Describe the values for people who cannot see the chart. */
export function describeChart(canvas, title, labels, values) {
  const parts = labels.map((label, index) => `${label}: ${values[index]}`);
  canvas.setAttribute("aria-label", `${title}. ${parts.join(", ")}`);
}
