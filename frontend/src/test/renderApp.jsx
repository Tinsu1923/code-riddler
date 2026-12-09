// Test helper: renders the whole app at a URL with Firebase and the API mocked.
import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import App from "../App";
import { AuthProvider } from "../context/AuthContext";

export const signedInUser = { uid: "u1", email: "ada@example.com" };

export const profile = {
  id: 1, display_name: "Ada Lovelace", bio: "", favorite_language: "Python",
  points: 175, riddles_solved: 2, challenges_created: 1, badges: [], streak: 1,
};

export function renderApp(path = "/") {
  return render(
    <MemoryRouter initialEntries={[path]} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );
}
