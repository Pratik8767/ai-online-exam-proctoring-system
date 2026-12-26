/** The student's score trend and weak topics. */

import { api } from "../common/api.js";
import { drawBarChart, drawLineChart } from "../common/charts.js";
import { createElement, createRow, showMessage } from "../common/ui.js";

const status = document.getElementById("page-status");

function showScores(scores) {
  drawLineChart(
    document.getElementById("score-chart"),
    scores.map((score) => score.exam_title),
    scores.map((score) => score.percentage),
  );
}

function showTopics(topics) {
  const weakTopics = topics.filter((topic) => topic.is_weak).map((topic) => topic.topic);
  document.getElementById("weak-topics").textContent = weakTopics.length
    ? `Practise these topics first: ${weakTopics.join(", ")}.`
    : "You have at least 50% in every topic.";
  drawBarChart(
    document.getElementById("topic-chart"),
    topics.map((topic) => topic.topic),
    topics.map((topic) => topic.percentage),
    { isRows: true },
  );
  document.getElementById("topic-rows").replaceChildren(...topics.map((topic) => createRow([
    topic.topic,
    topic.subject_name,
    topic.question_count,
    topic.percentage,
    topic.is_weak ? createElement("span", { text: "Weak", className: "badge badge-danger" }) : "",
  ])));
}

async function loadProgress() {
  try {
    const { scores, topics } = await api.get("/analytics/me");
    if (!scores.length) {
      status.textContent = "Your progress appears here after your first result is published.";
      return;
    }
    document.getElementById("progress-content").hidden = false;
    showScores(scores);
    showTopics(topics);
    status.hidden = true;
  } catch (error) {
    status.hidden = true;
    showMessage(error.message, "error");
  }
}

loadProgress();
