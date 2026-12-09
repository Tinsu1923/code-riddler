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

## Files

| File | Purpose |
|---|---|
| `src/firebase.js` | Firebase config (the team's `code-riddler` web app) and sign-in helpers |
| `src/api.js` | `apiFetch` plus one function per API route; sends the Firebase ID token on every call |
| `src/data.js` | Topics and difficulties the backend accepts; converts the create form to the API's JSON |
| `src/App.jsx` | Screens: Login, Home, Solve, Create/Preview, My Challenges, Leaderboard, Profile |
| `src/style.css` | Styles from the UI/UX wireframes |

The Firebase web config is public by design. To point at a different Firebase project, set `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID` and `VITE_FIREBASE_APP_ID` in `frontend/.env`.

## Production build

`npm run build` writes `frontend/dist`, which `../firebase.json` serves on Firebase Hosting with `/api/**` rewritten to the Django service.

## Notes

- Answer checking, hints, reveals and scoring all happen on the server; the browser never receives accepted answers until a reveal.
- Facebook and X sign-in also need the provider apps configured on those sites, as described in `../DEPLOY.md`. Test each provider once before presenting.
