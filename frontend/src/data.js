// Values the Django backend accepts (game/models.py TOPICS and DIFFICULTIES).
export const topics = [
  ["loops", "Loops"],
  ["conditionals", "Conditionals"],
  ["variables", "Variables"],
  ["functions", "Functions"],
  ["lists", "Lists"],
];

export const difficulties = [
  ["easy", "Easy"],
  ["medium", "Medium"],
  ["hard", "Hard"],
];

const labels = Object.fromEntries([...topics, ...difficulties]);
export const label = (value) => labels[value] || value;

export const MAX_RIDDLES = 10;

export const blankRiddle = () => ({ code: "", question: "", answers: "", hint: "", explanation: "" });

export const blankDraft = () => ({
  id: null,
  title: "",
  description: "",
  topic: "loops",
  difficulty: "easy",
  riddles: [blankRiddle()],
});

// The form keeps accepted answers as text, one per line; the API wants a list.
export function draftToPayload(draft) {
  return {
    title: draft.title.trim(),
    description: draft.description.trim(),
    topic: draft.topic,
    difficulty: draft.difficulty,
    riddles: draft.riddles.map((r) => ({
      code: r.code,
      question: r.question.trim(),
      accepted_answers: r.answers.split("\n").map((a) => a.trim()).filter(Boolean),
      hint: r.hint.trim(),
      explanation: r.explanation.trim(),
    })),
  };
}

// Owner detail from GET /api/challenges/{id}/ back into an editable draft.
export function detailToDraft(detail) {
  return {
    id: detail.id,
    title: detail.title,
    description: detail.description || "",
    topic: detail.topic,
    difficulty: detail.difficulty,
    riddles: (detail.riddles || []).map((r) => ({
      code: r.code,
      question: r.question,
      answers: (r.accepted_answers || []).join("\n"),
      hint: r.hint || "",
      explanation: r.explanation || "",
    })),
  };
}
