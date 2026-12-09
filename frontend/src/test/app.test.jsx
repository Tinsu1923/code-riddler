import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { profile, renderApp, signedInUser } from "./renderApp";

// ---- mocks -----------------------------------------------------------------
let currentUser = null;
vi.mock("../firebase", () => ({
  watchUser: (callback) => {
    callback(currentUser);
    return () => {};
  },
  signInWithEmail: vi.fn(),
  signInWithProvider: vi.fn(),
  logOut: vi.fn(),
  authErrorMessage: (e) => e.message,
}));

vi.mock("../api", () => ({ api: {} }));
import { api } from "../api";
import { signInWithProvider } from "../firebase";

const challenge = { id: 12, title: "Loop warm-up", description: "", topic: "loops", difficulty: "easy", is_owner: false };
const riddle = { id: 34, position: 1, code: "for i in range(3):\n    print(i)", question: "How many lines?", has_hint: true, hint: null, wrong_answers: 0 };
const attempt = (overrides = {}) => ({
  id: 56, challenge_id: 12, weekly_id: null, points: 0, completed: false, closed: false, current_riddle: riddle, ...overrides,
});

beforeEach(() => {
  currentUser = signedInUser;
  vi.clearAllMocks();
  Object.assign(api, {
    profile: vi.fn().mockResolvedValue(profile),
    updateProfile: vi.fn(),
    weekly: vi.fn().mockResolvedValue({ weekly: null }),
    challenges: vi.fn().mockResolvedValue({ results: [challenge], count: 1, page: 1, pages: 1 }),
    challenge: vi.fn().mockResolvedValue({ ...challenge, riddle_count: 1 }),
    start: vi.fn().mockResolvedValue(attempt()),
    act: vi.fn(),
    attempt: vi.fn(),
    preview: vi.fn().mockResolvedValue({}),
    publish: vi.fn().mockResolvedValue({ ...challenge, id: 99, title: "My riddle", is_owner: true }),
    leaderboard: vi.fn().mockResolvedValue({ results: [{ rank: 1, name: "Ada Lovelace", points: 175, solved: 2, is_you: true }] }),
  });
});

// ---- tests -----------------------------------------------------------------
describe("routing and sign-in", () => {
  it("sends signed-out visitors to the login page", async () => {
    currentUser = null;
    renderApp("/leaderboard");
    expect(await screen.findByRole("heading", { name: "Welcome Back" })).toBeInTheDocument();
    expect(screen.queryByRole("navigation")).not.toBeInTheDocument();
  });

  it("offers every sign-in provider", async () => {
    currentUser = null;
    renderApp("/login");
    await userEvent.click(await screen.findByRole("button", { name: "Google" }));
    expect(signInWithProvider).toHaveBeenCalledWith("google");
    expect(screen.getByRole("button", { name: "Facebook" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "X (Twitter)" })).toBeInTheDocument();
  });

  it("shows the player's real stats from the API on the home page", async () => {
    renderApp("/");
    expect(await screen.findByRole("heading", { name: "Welcome back, Ada" })).toBeInTheDocument();
    expect(await screen.findByText("175")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Home" })).toHaveClass("active");
  });

  it("shows a not-found page for unknown addresses", async () => {
    renderApp("/nope");
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
  });
});

describe("solving a challenge", () => {
  it("filters challenges through the API using the URL", async () => {
    renderApp("/solve?topic=loops");
    expect(await screen.findByRole("heading", { name: "Loop warm-up" })).toBeInTheDocument();
    expect(api.challenges).toHaveBeenCalledWith({ topic: "loops", difficulty: "", page: 1 });
    await userEvent.click(within(screen.getByRole("group", { name: "Difficulty" })).getByRole("button", { name: "Hard" }));
    await waitFor(() => expect(api.challenges).toHaveBeenLastCalledWith({ topic: "loops", difficulty: "hard", page: 1 }));
  });

  it("uses a hint, gets feedback on a wrong answer, then solves", async () => {
    api.act
      .mockResolvedValueOnce({ outcome: { feedback: "Hint: Start counting from zero.", status: "pending", hint: "Start counting from zero." }, attempt: attempt() })
      .mockResolvedValueOnce({ outcome: { feedback: "Not quite. Try again.", status: "pending" }, attempt: attempt() })
      .mockResolvedValueOnce({ outcome: { feedback: "Correct! The loop visits 0, 1, and 2.", status: "solved" }, attempt: attempt({ points: 100, completed: true, current_riddle: null }) });
    renderApp("/solve/12");

    expect(await screen.findByRole("heading", { name: "Riddle 1 of 1" })).toBeInTheDocument();
    expect(api.start).toHaveBeenCalledWith("12");

    await userEvent.click(screen.getByRole("button", { name: "Get Hint" }));
    expect(await screen.findByText("Start counting from zero.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Get Hint" })).toBeDisabled();

    const input = screen.getByLabelText("Your answer");
    await userEvent.type(input, "4");
    await userEvent.click(screen.getByRole("button", { name: "Submit Answer" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Not quite. Try again.");
    expect(api.act).toHaveBeenLastCalledWith(56, 34, "answer", "4");

    await userEvent.clear(input);
    await userEvent.type(input, "3");
    await userEvent.click(screen.getByRole("button", { name: "Submit Answer" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Correct!");

    await userEvent.click(screen.getByRole("button", { name: "Finish challenge" }));
    expect(await screen.findByRole("heading", { name: "Challenge complete!" })).toBeInTheDocument();
    expect(screen.getByText("You earned 100 points on this challenge.")).toBeInTheDocument();
    expect(api.profile).toHaveBeenCalledTimes(2); // refreshed after the solve
  });
});

describe("creating a challenge", () => {
  it("validates on the server, previews, then publishes in the API's format", async () => {
    renderApp("/create");
    await userEvent.type(await screen.findByLabelText("Challenge title"), "My riddle");
    await userEvent.selectOptions(screen.getByLabelText("Topic"), "lists");
    await userEvent.type(screen.getByLabelText("Code snippet"), "print(len([[1, 2]))");
    await userEvent.type(screen.getByLabelText("Question"), "What is printed?");
    await userEvent.type(screen.getByLabelText("Accepted answers (one per line)"), "2{enter}two");
    await userEvent.click(screen.getByRole("button", { name: "Preview Challenge" }));

    expect(await screen.findByRole("heading", { name: "Preview Your Challenge" })).toBeInTheDocument();
    const payload = {
      title: "My riddle", description: "", topic: "lists", difficulty: "easy",
      riddles: [{ code: "print(len([1, 2]))", question: "What is printed?", accepted_answers: ["2", "two"], hint: "", explanation: "" }],
    };
    expect(api.preview).toHaveBeenCalledWith(payload);

    await userEvent.click(screen.getByRole("button", { name: "Publish Challenge" }));
    expect(await screen.findByRole("heading", { name: "Challenge Published Successfully!" })).toBeInTheDocument();
    expect(api.publish).toHaveBeenCalledWith(payload);
  });

  it("shows the server's validation message and stays on the form", async () => {
    api.preview.mockRejectedValue(new Error("riddles 1 code: Enter a code snippet."));
    renderApp("/create");
    await userEvent.type(await screen.findByLabelText("Challenge title"), "Broken");
    await userEvent.type(screen.getByLabelText("Code snippet"), " ");
    await userEvent.type(screen.getByLabelText("Question"), "Q");
    await userEvent.type(screen.getByLabelText("Accepted answers (one per line)"), "a");
    await userEvent.click(screen.getByRole("button", { name: "Preview Challenge" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Enter a code snippet.");
    expect(screen.getByRole("heading", { name: "Create a New Challenge" })).toBeInTheDocument();
  });
});

describe("leaderboard", () => {
  it("highlights the signed-in player's row", async () => {
    renderApp("/leaderboard");
    const row = (await screen.findAllByText("Ada Lovelace (you)")).find((el) => el.closest("tr"));
    expect(row.closest("tr")).toHaveClass("you");
  });
});
