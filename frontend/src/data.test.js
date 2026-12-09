import { describe, expect, it } from "vitest";
import { detailToDraft, draftToPayload } from "./data";

describe("draft conversion", () => {
  it("turns one-answer-per-line text into the API's list and back", () => {
    const draft = {
      id: 5, title: " Title ", description: "", topic: "loops", difficulty: "hard",
      riddles: [{ code: "x = 1", question: " Q? ", answers: "1\n\n one \n", hint: "", explanation: "" }],
    };
    const payload = draftToPayload(draft);
    expect(payload.title).toBe("Title");
    expect(payload.riddles[0].accepted_answers).toEqual(["1", "one"]);
    expect(detailToDraft({ ...payload, id: 5, riddles: payload.riddles }).riddles[0].answers).toBe("1\none");
  });
});
