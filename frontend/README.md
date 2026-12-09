# Code Riddler frontend

React + Vite app for Code Riddler. It signs players in with Firebase Auth (email/password, Google, Facebook, X) and gets all game data from the Django API described in `../API_HANDOFF.md`. Points, challenges and rankings are stored by Django, not in the browser.

Requires Node.js 20.19+ or 22.12+.

## Run it (with the backend)

1. Start Django first (see "Run the full app" in `../README.md`). It must listen on port 8000.
2. In a second terminal, from this `frontend` folder:

   ```powershell
   npm install
   npm run dev
   ```

3. Open **http://localhost:5173**. Use `localhost`, not `127.0.0.1`: Firebase only allows sign-in pop-ups from authorised domains, and `localhost` is one of them.

During development Vite forwards every `/api/...` request to Django at `http://127.0.0.1:8000` (see `vite.config.js`), so no CORS setup is needed.

## How it's built

| Folder / file | What it holds |
|---|---|
| `src/main.jsx` | Entry point: `StrictMode` → `ErrorBoundary` → `BrowserRouter` → `AuthProvider` → `App` |
| `src/App.jsx` | All routes (React Router). Every page except `/login` sits behind `ProtectedRoute` |
| `src/pages/` | One component per screen: `LoginPage`, `HomePage`, `BrowsePage`, `PlayPage`, `CreatePage`, `PreviewPage`, `MyChallengesPage`, `LeaderboardPage`, `ProfilePage`, `NotFoundPage` |
| `src/components/` | Reusable pieces: `Layout` (header + `NavLink` sidebar + `Outlet`), `ProtectedRoute`, `ErrorBoundary`, `ChallengeCard`, `RiddleFields`, and small UI parts in `ui.jsx` |
| `src/context/` | `AuthContext` (`useAuth()`: Firebase user + Django profile, shared app-wide) and `DraftContext` (`useDraft()`: the challenge being written, shared by Create/Edit/Preview) |
| `src/hooks/` | Custom hooks: `useApiData` (load data, track loading/error, ignore stale responses) and `useAsyncAction` (busy/error state for buttons) |
| `src/api.js` | `apiFetch` plus one function per API route; sends the Firebase ID token on every call |
| `src/firebase.js` | Firebase config (the team's `code-riddler` web app) and sign-in helpers |
| `src/data.js` | Topics and difficulties the backend accepts; converts the form to the API's JSON |

### Routes

| URL | Page |
|---|---|
| `/login` | Sign in or create an account (email, Google, Facebook, X) |
| `/` | Home: stats, weekly challenge, recent challenges |
| `/solve?topic=&difficulty=&page=` | Browse; filters live in the URL so reload and Back keep them |
| `/solve/:challengeId` | Play a challenge (starts or resumes an attempt) |
| `/weekly/:weeklyId` | Play this week's featured challenge |
| `/create`, `/create/preview` | Write a challenge, check it on the server, publish |
| `/challenges/:id/edit` | Edit a challenge you own |
| `/my-challenges` | Your challenges, creator stats, delete |
| `/leaderboard?scope=weekly` | All-time or weekly rankings |
| `/profile` | Stats, badges, edit profile, sign out |

## Tests

```powershell
npm test
```

Vitest + React Testing Library render the real components with Firebase and the API mocked: protected routing, sign-in buttons, URL-driven filters, the full solve flow (hint, wrong answer, correct answer, completion), create → server preview → publish with the exact API payload, server validation errors, and the leaderboard. GitHub Actions runs them on every push.

The Firebase web config is public by design. To point at a different Firebase project, set `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID` and `VITE_FIREBASE_APP_ID` in `frontend/.env`.

## Production build

`npm run build` writes `frontend/dist`, which `../firebase.json` serves on Firebase Hosting with `/api/**` rewritten to the Django service.

## Notes

- Answer checking, hints, reveals and scoring all happen on the server; the browser never receives accepted answers until a reveal.
- Facebook and X sign-in also need the provider apps configured on those sites, as described in `../DEPLOY.md`. Test each provider once before presenting.
