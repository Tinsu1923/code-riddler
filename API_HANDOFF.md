# Code Riddler React API handoff

Use this document and the backend build together. The local backend listens at http://localhost:8000. Run it on the same computer as React for local development, or have the team provide the deployed backend. Another developer's localhost refers to their own computer.

## Sign in and make a request

Initialize Firebase Auth in React with the team's Firebase web config. Enable the assigned provider in the same project. Google, Facebook and Twitter use Firebase popup sign-in. Email/password uses Firebase account creation or sign-in. In the React app, use Firebase sign-out to clear the current account.

Pass a fresh Firebase ID token on every API request. Django validates it and finds or creates the profile by Firebase UID. Firebase Admin credentials belong in the backend runtime. The client can keep the Firebase web config in its frontend environment.

```javascript
export async function apiFetch(auth, path, {method = "GET", body} = {}) {
  const user = auth.currentUser;
  if (!user) throw new Error("Sign in first.");

  const headers = {
    Accept: "application/json",
    Authorization: `Bearer ${await user.getIdToken()}`,
  };
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (response.status === 204) return undefined;
  if (!response.headers.get("content-type")?.includes("application/json")) {
    throw new Error(`Expected JSON from Django (HTTP ${response.status}). Check the API proxy.`);
  }
  const data = await response.json();
  if (!response.ok) {
    throw Object.assign(new Error(data.detail || "Request failed."), {
      status: response.status,
      data,
    });
  }
  return data;
}

// Wait for Firebase's auth state to initialize before calling this.
const profile = await apiFetch(auth, "/profile/");
```

For Vite local development, merge this into the existing config and keep the React plugin configuration.

```javascript
server: {
  proxy: { "/api": "http://127.0.0.1:8000" }
}
```

Open React on the Firebase-authorized hostname `localhost`. On Firebase Hosting, its rewrite sends relative `/api/` calls to Django. If using separate public origins instead, set up an explicit CORS allowlist on the backend for the React origin. The API uses bearer tokens and requires no Django session cookie or CSRF token. Use HTTPS for hosted calls.

## Routes

Keep trailing slashes. Every row requires a Firebase bearer token.

| Method | Path | JSON input and output |
|---|---|---|
| GET | `/api/profile/` | Returns the signed-in user's profile and stats. |
| PATCH | `/api/profile/` | Any subset of `display_name`, `bio`, `favorite_language`. Returns the updated profile. |
| GET | `/api/challenges/` | Browse others' challenges. Accepts `topic`, `difficulty`, `page`, and `mine=1` for your own active challenges. Returns `results`, `count`, `page`, `pages`. |
| POST | `/api/challenges/preview/` | Validates a challenge payload and echoes the normalized draft. Creates nothing. |
| POST | `/api/challenges/` | Publishes a challenge payload. Returns challenge summary, HTTP 201. |
| GET | `/api/challenges/{id}/` | Challenge details and riddle count. The owner also receives riddles, answer keys, and creator stats. |
| PUT | `/api/challenges/{id}/` | Owner replaces the complete challenge and all riddles. Returns updated owner detail. |
| DELETE | `/api/challenges/{id}/` | Owner archives the challenge. Returns 204. Archiving a featured challenge closes it to play and retains recorded results. |
| POST | `/api/challenges/{id}/start/` | Returns a new or resumed practice attempt. No body. |
| GET | `/api/attempts/{id}/` | Reads the signed-in player's own attempt. |
| POST | `/api/attempts/{id}/action/` | Sends `riddle_id`, `action`, and for an answer, `answer`. Returns `outcome` and updated `attempt`. |
| GET | `/api/weekly/` | Returns `{"weekly":null}` or `weekly` with `id`, `challenge`, `starts_on`, `closes_on` (exclusive midnight UTC). |
| POST | `/api/weekly/{id}/start/` | Starts or resumes the weekly attempt. No body. |
| GET | `/api/leaderboard/` | Returns `results` ranked by all-time Solve Mode points. |
| GET | `/api/weekly/{id}/leaderboard/` | Returns `results` of completed entries in the specified week. |
| POST | `/api/challenges/{id}/report/` | Sends `reason` (`offensive` or `incorrect`) and optional `details`. Returns report ID. |
| GET | `/api/flags/` | Returns the user's own moderation flags and their status. |
| POST | `/api/flags/{id}/review/` | Requests review of the caller's flag. Returns ID and status. |

## JSON examples

Profile response:

```json
{"id":7,"display_name":"Ada","bio":"","favorite_language":"Python","points":175,"riddles_solved":2,"challenges_created":1,"badges":[],"streak":1}
```

Publish, preview, or replace a challenge:

```json
{
  "title": "Loop warm-up",
  "description": "One short Python loop",
  "topic": "loops",
  "difficulty": "easy",
  "riddles": [{
    "code": "for i in range(3):\n    print(i)",
    "question": "How many lines are printed?",
    "accepted_answers": ["3", "three"],
    "hint": "Start counting from zero.",
    "explanation": "The loop visits 0, 1, and 2."
  }]
}
```

Topics are `loops`, `conditionals`, `variables`, `functions`, and `lists`. Difficulty is `easy`, `medium`, or `hard`. Each challenge has 1–10 riddles. Each riddle has 1–20 accepted strings. Description, hint, and explanation are optional. Render the snippet as plain text in a `<pre><code>` element. Keep score and answer comparison on the backend.

Example challenge summary:

```json
{"id":12,"title":"Loop warm-up","description":"One short Python loop","topic":"loops","difficulty":"easy","is_owner":false}
```

To solve, use the attempt ID from Start and the current riddle ID from the returned attempt. Retain the attempt ID to resume. A start call returns an existing attempt for the same player and challenge if one exists.

```json
{"riddle_id":34,"action":"answer","answer":" THREE "}
```

```json
{
  "outcome":{"feedback":"Correct! The loop visits 0, 1, and 2.","status":"solved","explanation":"The loop visits 0, 1, and 2."},
  "attempt":{"id":56,"challenge_id":12,"weekly_id":null,"points":100,"completed":true,"closed":false,"current_riddle":null}
}
```

The other actions are `hint` and `reveal` with the same `riddle_id`. Show wrong answers as feedback on a successful HTTP response with `status: "pending"`. A hint adds `outcome.hint`. A reveal adds `outcome.accepted_answers` and advances automatically. An active attempt's `current_riddle` has `id`, `position`, `code`, `question`, `has_hint`, `hint` (null until used), and `wrong_answers`. Lock submission buttons while a request is pending.

Leaderboard result row:

```json
{"rank":1,"name":"Ada","points":175,"solved":2,"is_you":true}
```

## Handling errors

| HTTP status | React behavior |
|---|---|
| 400 | Show `detail` or field errors. Reload the attempt if the riddle is stale. |
| 401 | Ask the player to sign in again. |
| 403 | Show the action is unavailable to this player. |
| 404 | The resource is missing or belongs to someone else. |
| 409 | Show the conflict, such as an already completed submission. |
| 422 | Submission was held. Display `detail` and offer review using `flag_id`. Keep the original draft so the user can resubmit the exact text after approval. |
| 503 | Authentication or screening is unavailable. Let the player retry. |

For the first integration check, sign in with Firebase on React, call `GET /api/profile/`, then browse a challenge, start it, and answer a riddle. Use two accounts to check ownership and leaderboard behavior.
