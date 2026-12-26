/** Reads and fills the exam settings form, used for creating and editing. */

import { formatNumber, toLocalInputValue } from "../common/format.js";

export function readExamForm(form) {
  const fields = form.elements;
  return {
    title: fields.title.value,
    subject_id: Number(fields.subject_id.value),
    instructions: fields.instructions.value || null,
    // The input holds local time; the server needs a time with its timezone.
    starts_at: new Date(fields.starts_at.value).toISOString(),
    ends_at: new Date(fields.ends_at.value).toISOString(),
    duration_minutes: Number(fields.duration_minutes.value),
    pass_percentage: fields.pass_percentage.value,
    proctoring_enabled: fields.proctoring_enabled.checked,
  };
}

export function fillExamForm(form, exam) {
  const fields = form.elements;
  // The subject may have been deactivated after the exam was created.
  if (![...fields.subject_id.options].some((option) => Number(option.value) === exam.subject_id)) {
    fields.subject_id.append(new Option(exam.subject_name, exam.subject_id));
  }
  fields.title.value = exam.title;
  fields.subject_id.value = exam.subject_id;
  fields.instructions.value = exam.instructions ?? "";
  fields.starts_at.value = toLocalInputValue(exam.starts_at);
  fields.ends_at.value = toLocalInputValue(exam.ends_at);
  fields.duration_minutes.value = exam.duration_minutes;
  fields.pass_percentage.value = formatNumber(exam.pass_percentage);
  fields.proctoring_enabled.checked = exam.proctoring_enabled;
}
