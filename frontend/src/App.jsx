import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { blankDraft, blankRiddle, detailToDraft, difficulties, draftToPayload, label, MAX_RIDDLES, topics } from "./data";
import { authErrorMessage, logOut, signInWithEmail, signInWithProvider, watchUser } from "./firebase";

const PAGES = ["Home", "Solve", "Create", "My Challenges", "Leaderboard", "Profile"];

// ---------- small shared pieces ----------

function Button({ children, onClick, secondary, disabled, type = "button" }) {
  return (
    <button type={type} className={secondary ? "secondary" : ""} onClick={onClick} disabled={disabled}>
      {children}
    </button>
  );
}

function Heading({ title, subtitle }) {
  return (
    <>
      <h1>{title}</h1>
      {subtitle && <p className="muted">{subtitle}</p>}
    </>
  );
}

function Stats({ items }) {
  return (
    <div className="stats">
      {items.map(([name, value]) => (
        <section key={name}>
          <small>{name}</small>
          <strong>{value}</strong>
        </section>
      ))}
    </div>
  );
}

function Tags({ options, value, onChange }) {
  return (
    <div className="tags">
      {options.map(([key, text]) => (
        <button key={key} type="button" className={value === key ? "" : "secondary"} onClick={() => onChange(key)}>
          {text}
        </button>
      ))}
    </div>
  );
}

function ErrorNote({ error }) {
  if (!error) return null;
  return (
    <p role="alert" className="notice error">
      {error}
    </p>
  );
}

// Runs an async loader, tracking loading/error state. reload() re-runs it.
function useLoad(loader, deps) {
  const [state, setState] = useState({ data: null, loading: true, error: "" });
  const load = useCallback(() => {
    setState((s) => ({ ...s, loading: true, error: "" }));
    return loader()
      .then((data) => setState({ data, loading: false, error: "" }))
      .catch((e) => setState({ data: null, loading: false, error: e.message }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(() => {
    load();
  }, [load]);
  return { ...state, reload: load };
}

function ChallengeCard({ challenge, onStart }) {
  return (
    <section>
      <h3>{challenge.title}</h3>
      {challenge.description && <small>{challenge.description}</small>}
      <p>
        {label(challenge.topic)} · {label(challenge.difficulty)}
      </p>
      <div className="between">
        <span />
        <Button onClick={() => onStart(challenge)}>Start Challenge</Button>
      </div>
    </section>
  );
}

// ---------- Login ----------

function Login() {
  const [mode, setMode] = useState("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const run = async (fn) => {
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(authErrorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="login">
      <Heading title="Code Riddler" subtitle="Sign in to create and solve coding challenges" />
      <section>
        <h2>{mode === "signin" ? "Welcome Back" : "Create your account"}</h2>
        <ErrorNote error={error} />
        <form
          onSubmit={(e) => {
            e.preventDefault();
            run(() => signInWithEmail(email, password, mode === "signup"));
          }}
        >
          <label>
            Email Address
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={6}
              autoComplete={mode === "signin" ? "current-password" : "new-password"}
            />
          </label>
          <button disabled={busy}>{mode === "signin" ? "Sign In" : "Create Account"}</button>
        </form>
        <p>
          {mode === "signin" ? "New here? " : "Already have an account? "}
          <Button secondary onClick={() => setMode(mode === "signin" ? "signup" : "signin")}>
            {mode === "signin" ? "Create account" : "Sign in"}
          </Button>
        </p>
        <p className="muted">or continue with</p>
        <div className="tags social">
          <Button secondary disabled={busy} onClick={() => run(() => signInWithProvider("google"))}>
            Google
          </Button>
          <Button secondary disabled={busy} onClick={() => run(() => signInWithProvider("facebook"))}>
            Facebook
          </Button>
          <Button secondary disabled={busy} onClick={() => run(() => signInWithProvider("twitter"))}>
            X (Twitter)
          </Button>
        </div>
      </section>
    </div>
  );
}

// ---------- Home ----------

function Home({ profile, onStart, onStartWeekly, go }) {
  const weekly = useLoad(() => api.weekly(), []);
  const recent = useLoad(() => api.challenges(), []);
  const first = (profile?.display_name || "coder").split(" ")[0];
  const week = weekly.data?.weekly;

  return (
    <>
      <Heading
        title={`Welcome back, ${first}`}
        subtitle="Ready for your next riddle? Keep learning, one challenge at a time."
      />
      <h2>Your progress</h2>
      <Stats
        items={[
          ["Total points", (profile?.points ?? 0).toLocaleString()],
          ["Riddles solved", profile?.riddles_solved ?? 0],
          ["Current streak", `${profile?.streak ?? 0} day${profile?.streak === 1 ? "" : "s"}`],
        ]}
      />
      <h2>Weekly challenge</h2>
      <ErrorNote error={weekly.error} />
      {week ? (
        <section>
          <h3>{week.challenge.title}</h3>
          <p>
            {label(week.challenge.topic)} · {label(week.challenge.difficulty)} · open until {week.closes_on} (UTC)
          </p>
          <div className="tags">
            <Button onClick={() => onStartWeekly(week)}>Play weekly challenge</Button>
            <Button secondary onClick={() => go("Leaderboard")}>
              Weekly rankings
            </Button>
          </div>
        </section>
      ) : (
        !weekly.loading && <p>No weekly challenge is running this week.</p>
      )}
      <h2>Recently published challenges</h2>
      <ErrorNote error={recent.error} />
      <section>
        {recent.loading && <p>Loading…</p>}
        {recent.data?.results.slice(0, 3).map((c) => (
          <div className="line between" key={c.id}>
            <span>
              {c.title} · {label(c.topic)}
            </span>
            <Button secondary onClick={() => onStart(c)}>
              Play
            </Button>
          </div>
        ))}
        {recent.data && !recent.data.results.length && <p>No challenges from other players yet.</p>}
        <Button secondary onClick={() => go("Solve")}>
          View all challenges
        </Button>
      </section>
    </>
  );
}

// ---------- Solve: browse ----------

function Browse({ onStart }) {
  const [topic, setTopic] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const list = useLoad(() => api.challenges({ topic, difficulty, page }), [topic, difficulty, page]);
  const shown = (list.data?.results || []).filter((c) =>
    `${c.title} ${c.description}`.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <>
      <Heading title="Explore Coding Challenges" subtitle="Discover coding riddles and test your programming knowledge." />
      <input
        aria-label="Search challenges"
        placeholder="Search challenges by title"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />
      <p>Topic</p>
      <Tags options={[["", "All"], ...topics]} value={topic} onChange={(v) => (setTopic(v), setPage(1))} />
      <p>Difficulty</p>
      <Tags options={[["", "All"], ...difficulties]} value={difficulty} onChange={(v) => (setDifficulty(v), setPage(1))} />
      <ErrorNote error={list.error} />
      {list.loading && <p>Loading challenges…</p>}
      <div className="grid">
        {shown.map((c) => (
          <ChallengeCard key={c.id} challenge={c} onStart={onStart} />
        ))}
      </div>
      {list.data && !shown.length && <p>No challenges match these filters.</p>}
      {list.data?.pages > 1 && (
        <div className="tags">
          <Button secondary disabled={page <= 1} onClick={() => setPage(page - 1)}>
            Previous page
          </Button>
          <span>
            Page {list.data.page} of {list.data.pages}
          </span>
          <Button secondary disabled={page >= list.data.pages} onClick={() => setPage(page + 1)}>
            Next page
          </Button>
        </div>
      )}
    </>
  );
}

// ---------- Solve: play an attempt ----------

function Play({ session, onExit, onProgress }) {
  const { challenge } = session;
  const [attempt, setAttempt] = useState(session.attempt);
  // The riddle on screen. After a solve/reveal it stays visible until "Next riddle".
  const [riddle, setRiddle] = useState(session.attempt.current_riddle);
  const [answer, setAnswer] = useState("");
  const [outcome, setOutcome] = useState(null);
  const [hint, setHint] = useState(session.attempt.current_riddle?.hint || "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [count, setCount] = useState(null);
  const [reported, setReported] = useState(false);

  useEffect(() => {
    api.challenge(challenge.id).then((d) => setCount(d.riddle_count)).catch(() => {});
  }, [challenge.id]);

  const finished = riddle && outcome && outcome.status !== "pending";

  const act = async (action) => {
    if (busy || !riddle) return;
    if (action === "answer" && !answer.trim()) return;
    setBusy(true);
    setError("");
    try {
      const result = await api.act(attempt.id, riddle.id, action, answer);
      setAttempt(result.attempt);
      if (action === "hint") {
        // The hint is shown in its own line; the feedback box would repeat it.
        setHint(result.outcome.hint || "No hint for this riddle.");
      } else {
        setOutcome(result.outcome);
      }
      if (result.outcome.status !== "pending") onProgress();
    } catch (e) {
      setError(e.message);
      if (e.status === 400 || e.status === 409) {
        // The riddle may be stale: reload the attempt from the server.
        const fresh = await api.attempt(attempt.id).catch(() => null);
        if (fresh) {
          setAttempt(fresh);
          setRiddle(fresh.current_riddle);
          setOutcome(null);
        }
      }
    } finally {
      setBusy(false);
    }
  };

  const next = () => {
    setRiddle(attempt.current_riddle);
    setHint(attempt.current_riddle?.hint || "");
    setAnswer("");
    setOutcome(null);
  };

  const report = async (reason) => {
    try {
      await api.report(challenge.id, reason);
      setReported(true);
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <>
      <Button secondary onClick={onExit}>
        ← Back to challenges
      </Button>
      <Heading
        title={challenge.title}
        subtitle={`${label(challenge.topic)} · ${label(challenge.difficulty)}${session.weekly ? " · Weekly challenge" : ""}`}
      />
      <ErrorNote error={error} />
      {attempt.closed && !riddle && <p className="notice">This challenge is closed to play.</p>}
      {!riddle && !attempt.closed && (
        <section className="notice">
          <h2>Challenge complete!</h2>
          <p>You earned {attempt.points} points on this challenge.</p>
          <Button onClick={onExit}>Find another challenge</Button>
        </section>
      )}
      {riddle && (
        <section>
          <h2>
            Riddle {riddle.position}
            {count ? ` of ${count}` : ""}
          </h2>
          <pre>
            <code>{riddle.code}</code>
          </pre>
          <h3>{riddle.question}</h3>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              act("answer");
            }}
          >
            <label>
              Your answer
              <input value={answer} onChange={(e) => setAnswer(e.target.value)} disabled={busy || finished} />
            </label>
            <div className="tags">
              <button disabled={busy || finished || !answer.trim()}>Submit Answer</button>
              {riddle.has_hint && (
                <Button secondary disabled={busy || finished || !!hint} onClick={() => act("hint")}>
                  Get Hint
                </Button>
              )}
              <Button secondary disabled={busy || finished} onClick={() => act("reveal")}>
                Reveal Answer
              </Button>
            </div>
          </form>
          {hint && (
            <p>
              <b>Hint:</b> {hint}
            </p>
          )}
          <div className="notice" role="status">
            {outcome ? outcome.feedback : "Submit your answer to receive feedback."}
          </div>
          {finished && <Button onClick={next}>{attempt.current_riddle ? "Next riddle" : "Finish challenge"}</Button>}
          <p className="muted">Points on this challenge so far: {attempt.points}</p>
        </section>
      )}
      <p className="muted">
        {reported ? (
          "Thanks, your report was sent to the moderators."
        ) : (
          <>
            Something wrong with this challenge?{" "}
            <Button secondary onClick={() => report("incorrect")}>
              Report incorrect
            </Button>{" "}
            <Button secondary onClick={() => report("offensive")}>
              Report offensive
            </Button>
          </>
        )}
      </p>
    </>
  );
}

// ---------- Create / edit ----------

function Create({ draft, setDraft, onPreview }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const update = (i, key, value) =>
    setDraft({ ...draft, riddles: draft.riddles.map((r, j) => (i === j ? { ...r, [key]: value } : r)) });

  const preview = async () => {
    setBusy(true);
    setError("");
    try {
      await api.preview(draftToPayload(draft)); // validates on the server, creates nothing
      onPreview();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Heading
        title={draft.id ? "Edit Challenge" : "Create a New Challenge"}
        subtitle="Create coding riddles for the community."
      />
      <form
        onSubmit={(e) => {
          e.preventDefault();
          preview();
        }}
      >
        <section>
          <h2>Challenge details</h2>
          <div className="grid">
            <label>
              Challenge title
              <input required maxLength={100} value={draft.title} onChange={(e) => setDraft({ ...draft, title: e.target.value })} />
            </label>
            <label>
              Topic
              <select value={draft.topic} onChange={(e) => setDraft({ ...draft, topic: e.target.value })}>
                {topics.map(([value, text]) => (
                  <option key={value} value={value}>
                    {text}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Difficulty
              <select value={draft.difficulty} onChange={(e) => setDraft({ ...draft, difficulty: e.target.value })}>
                {difficulties.map(([value, text]) => (
                  <option key={value} value={value}>
                    {text}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <label>
            Description (optional)
            <input maxLength={500} value={draft.description} onChange={(e) => setDraft({ ...draft, description: e.target.value })} />
          </label>
        </section>
        {draft.riddles.map((r, i) => (
          <section key={i}>
            <div className="between">
              <h2>Riddle {i + 1}</h2>
              {draft.riddles.length > 1 && (
                <Button secondary onClick={() => setDraft({ ...draft, riddles: draft.riddles.filter((_, j) => j !== i) })}>
                  Remove riddle
                </Button>
              )}
            </div>
            <div className="two">
              <label>
                Code snippet
                <textarea required className="code" value={r.code} onChange={(e) => update(i, "code", e.target.value)} />
              </label>
              <label>
                Question
                <textarea required maxLength={500} value={r.question} onChange={(e) => update(i, "question", e.target.value)} />
              </label>
              <label>
                Accepted answers (one per line)
                <textarea required value={r.answers} onChange={(e) => update(i, "answers", e.target.value)} />
              </label>
              <label>
                Hint (optional)
                <textarea maxLength={500} value={r.hint} onChange={(e) => update(i, "hint", e.target.value)} />
              </label>
              <label>
                Explanation (optional)
                <textarea maxLength={1000} value={r.explanation} onChange={(e) => update(i, "explanation", e.target.value)} />
              </label>
            </div>
          </section>
        ))}
        {draft.riddles.length < MAX_RIDDLES && (
          <Button secondary onClick={() => setDraft({ ...draft, riddles: [...draft.riddles, blankRiddle()] })}>
            + Add Another Riddle
          </Button>
        )}
        <ErrorNote error={error} />
        <div className="actions">
          <button disabled={busy}>{busy ? "Checking…" : "Preview Challenge"}</button>
        </div>
      </form>
    </>
  );
}

function Preview({ draft, onEdit, onPublished, onDone }) {
  const [index, setIndex] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [published, setPublished] = useState(null);
  const payload = draftToPayload(draft);
  const r = payload.riddles[index];

  const publish = async () => {
    setBusy(true);
    setError("");
    try {
      const saved = draft.id ? await api.replace(draft.id, payload) : await api.publish(payload);
      setPublished(saved);
      onPublished(saved);
    } catch (e) {
      // 422 = held by content screening; the draft stays so it can be resubmitted after review.
      setError(e.status === 422 ? `${e.message} Your draft is kept; an admin can review it.` : e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Heading title="Preview Your Challenge" subtitle="Review your coding challenge before publishing." />
      <section>
        <h2>{payload.title}</h2>
        {payload.description && <p>{payload.description}</p>}
        {label(payload.topic)} · {label(payload.difficulty)} · {payload.riddles.length} riddle
        {payload.riddles.length === 1 ? "" : "s"}
      </section>
      <section>
        <div className="between">
          <h2>
            Riddle {index + 1} of {payload.riddles.length}
          </h2>
          <div className="tags">
            <Button secondary disabled={index === 0} onClick={() => setIndex(index - 1)}>
              Previous
            </Button>
            <Button secondary disabled={index >= payload.riddles.length - 1} onClick={() => setIndex(index + 1)}>
              Next riddle
            </Button>
          </div>
        </div>
        <pre>
          <code>{r.code}</code>
        </pre>
        <h3>{r.question}</h3>
        <p>Accepted answers: {r.accepted_answers.join(", ")}</p>
        {r.hint && <p>Hint: {r.hint}</p>}
        {r.explanation && <p>Explanation: {r.explanation}</p>}
      </section>
      <ErrorNote error={error} />
      {published ? (
        <section className="notice">
          <h2>Challenge {draft.id ? "Updated" : "Published"} Successfully!</h2>
          <Button onClick={onDone}>Go to My Challenges</Button>
        </section>
      ) : (
        <div className="actions">
          <Button secondary onClick={onEdit}>
            Edit Challenge
          </Button>
          <Button disabled={busy} onClick={publish}>
            {busy ? "Publishing…" : draft.id ? "Save Changes" : "Publish Challenge"}
          </Button>
        </div>
      )}
    </>
  );
}

// ---------- My Challenges ----------

function MyChallenges({ onCreate, onEdit, onStart }) {
  const list = useLoad(() => api.challenges({ mine: "1" }), []);
  const [deleting, setDeleting] = useState(null);
  const [details, setDetails] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const open = async (c) => {
    setError("");
    try {
      setDetails(await api.challenge(c.id));
    } catch (e) {
      setError(e.message);
    }
  };

  const edit = async (c) => {
    try {
      onEdit(detailToDraft(await api.challenge(c.id)));
    } catch (e) {
      setError(e.message);
    }
  };

  const remove = async () => {
    try {
      await api.archive(deleting.id);
      setNotice(`“${deleting.title}” was removed.`);
      setDeleting(null);
      setDetails(null);
      list.reload();
    } catch (e) {
      setError(e.message);
      setDeleting(null);
    }
  };

  const mine = list.data?.results || [];
  return (
    <>
      <Heading title="My Challenges" subtitle="Manage your coding challenges." />
      <Button onClick={onCreate}>+ Create New Challenge</Button>
      {notice && (
        <p role="status" className="notice">
          {notice}
        </p>
      )}
      <ErrorNote error={error || list.error} />
      <Stats items={[["Published challenges", list.data?.count ?? 0]]} />
      <section className="tablewrap">
        <table>
          <thead>
            <tr>
              {["Challenge Title", "Topic", "Difficulty", "Actions"].map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {mine.map((c) => (
              <tr key={c.id}>
                <td>{c.title}</td>
                <td>{label(c.topic)}</td>
                <td>{label(c.difficulty)}</td>
                <td>
                  <div className="tags">
                    <Button secondary onClick={() => open(c)}>
                      Stats
                    </Button>
                    <Button secondary onClick={() => edit(c)}>
                      Edit
                    </Button>
                    <Button secondary onClick={() => onStart(c)}>
                      Play
                    </Button>
                    <Button secondary onClick={() => setDeleting(c)}>
                      Delete
                    </Button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {list.loading && <p>Loading…</p>}
        {list.data && !mine.length && <p>No challenges yet. Create your first riddle!</p>}
      </section>
      {details && (
        <section>
          <div className="between">
            <h2>{details.title}: stats</h2>
            <Button secondary onClick={() => setDetails(null)}>
              Close
            </Button>
          </div>
          <Stats
            items={[
              ["Attempts", details.creator_stats?.attempts ?? 0],
              ["Solve rate", `${details.creator_stats?.solve_rate ?? 0}%`],
              ["Riddles", details.riddle_count],
            ]}
          />
          <table>
            <thead>
              <tr>
                <th>Riddle</th>
                <th>Solves</th>
                <th>Wrong answers</th>
              </tr>
            </thead>
            <tbody>
              {(details.riddles || []).map((r) => (
                <tr key={r.id}>
                  <td>
                    {r.position}. {r.question}
                  </td>
                  <td>{r.solves}</td>
                  <td>{r.wrong_submissions}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
      {deleting && (
        <div className="overlay">
          <section role="dialog" aria-modal="true">
            <h2>Delete “{deleting.title}”?</h2>
            <p>It will be removed from Solve Mode. Scores already earned are kept.</p>
            <Button secondary onClick={() => setDeleting(null)}>
              Cancel
            </Button>{" "}
            <Button onClick={remove}>Delete</Button>
          </section>
        </div>
      )}
    </>
  );
}

// ---------- Leaderboard ----------

function Leaderboard() {
  const weekly = useLoad(() => api.weekly(), []);
  const [scope, setScope] = useState("all");
  const weekId = weekly.data?.weekly?.id;
  const board = useLoad(
    () => (scope === "weekly" && weekId ? api.weeklyLeaderboard(weekId) : api.leaderboard()),
    [scope, weekId],
  );
  const rows = board.data?.results || [];

  return (
    <>
      <Heading title="Leaderboard" subtitle="See how you rank among Code Riddler’s top problem solvers." />
      {weekId && (
        <Tags
          options={[
            ["all", "All-time (practice)"],
            ["weekly", "This week's challenge"],
          ]}
          value={scope}
          onChange={setScope}
        />
      )}
      <ErrorNote error={board.error} />
      {board.loading && <p>Loading…</p>}
      {!!rows.length && (
        <div className="stats">
          {rows.slice(0, 4).map((row) => (
            <section key={row.rank + row.name}>
              <strong>#{row.rank}</strong>
              <h3>
                {row.name}
                {row.is_you ? " (you)" : ""}
              </h3>
              {row.points.toLocaleString()} pts
            </section>
          ))}
        </div>
      )}
      <h2>Rankings</h2>
      <section className="tablewrap">
        <table>
          <thead>
            <tr>
              <th>Rank</th>
              <th>Player</th>
              <th>Points</th>
              <th>Riddles solved</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.rank + row.name} className={row.is_you ? "you" : ""}>
                <td>#{row.rank}</td>
                <td>
                  {row.name}
                  {row.is_you ? " (you)" : ""}
                </td>
                <td>{row.points.toLocaleString()}</td>
                <td>{row.solved}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {board.data && !rows.length && <p>No scores yet. Solve a riddle to get on the board!</p>}
      </section>
    </>
  );
}

// ---------- Profile ----------

function Profile({ profile, setProfile, go }) {
  const [form, setForm] = useState({
    display_name: profile?.display_name || "",
    bio: profile?.bio || "",
    favorite_language: profile?.favorite_language || "",
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    setSaved(false);
    try {
      setProfile(await api.updateProfile(form));
      setSaved(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Heading title="My Profile" subtitle="Your profile, progress, and coding milestones." />
      <Stats
        items={[
          ["Total points", (profile?.points ?? 0).toLocaleString()],
          ["Riddles solved", profile?.riddles_solved ?? 0],
          ["Challenges created", profile?.challenges_created ?? 0],
          ["Current streak", `${profile?.streak ?? 0} day${profile?.streak === 1 ? "" : "s"}`],
        ]}
      />
      <h2>Achievements & Badges</h2>
      {profile?.badges?.length ? (
        <div className="grid">
          {profile.badges.map((b) => (
            <section key={b}>
              <h3>★ {b}</h3>
            </section>
          ))}
        </div>
      ) : (
        <p className="muted">No badges yet. Solve 10 loop riddles to earn Loop Solver.</p>
      )}
      <form onSubmit={save}>
        <section>
          <h2>Edit profile</h2>
          <label>
            Display name
            <input required maxLength={60} value={form.display_name} onChange={(e) => setForm({ ...form, display_name: e.target.value })} />
          </label>
          <label>
            Bio
            <textarea value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
          </label>
          <label>
            Favorite language
            <input value={form.favorite_language} onChange={(e) => setForm({ ...form, favorite_language: e.target.value })} />
          </label>
          <ErrorNote error={error} />
          {saved && (
            <p role="status" className="notice">
              Profile saved.
            </p>
          )}
          <button disabled={busy}>{busy ? "Saving…" : "Save Profile"}</button>
        </section>
      </form>
      <div className="tags">
        <Button onClick={() => go("Leaderboard")}>View Leaderboard</Button>
        <Button secondary onClick={() => logOut()}>
          Sign Out
        </Button>
      </div>
    </>
  );
}

// ---------- App shell ----------

export default function App() {
  const [user, setUser] = useState(undefined); // undefined = Firebase still checking
  const [profile, setProfile] = useState(null);
  const [profileError, setProfileError] = useState("");
  const [page, setPage] = useState("Home");
  const [session, setSession] = useState(null); // {challenge, attempt, weekly}
  const [draft, setDraft] = useState(blankDraft());
  const [error, setError] = useState("");

  const loadProfile = useCallback(() => {
    setProfileError("");
    return api
      .profile()
      .then(setProfile)
      .catch((e) => setProfileError(e.message));
  }, []);

  useEffect(
    () =>
      watchUser((u) => {
        setUser(u);
        setProfile(null);
        setPage("Home");
        setSession(null);
        if (u) loadProfile();
      }),
    [loadProfile],
  );

  const go = (p) => {
    setError("");
    setSession(null);
    if (p === "Create") setDraft(blankDraft());
    setPage(p);
  };

  const start = async (challenge, weekly = null) => {
    setError("");
    try {
      const attempt = weekly ? await api.startWeekly(weekly.id) : await api.start(challenge.id);
      setSession({ challenge, attempt, weekly });
      setPage("Solve");
    } catch (e) {
      setError(e.message);
    }
  };

  if (user === undefined) {
    return <p className="loading">Loading Code Riddler…</p>;
  }

  const active = (p) => page === p || (p === "Create" && page === "Preview");

  return (
    <>
      <header>
        <b>〈/〉 Code Riddler</b>
        {user && <span>{profile ? `${profile.display_name} · ${profile.points.toLocaleString()} pts` : user.email}</span>}
      </header>
      <aside>
        {user &&
          PAGES.map((p) => (
            <button key={p} className={active(p) ? "active" : ""} onClick={() => go(p)}>
              {p}
            </button>
          ))}
        <small>Create. Solve. Learn.</small>
      </aside>
      <main>
        {!user && <Login />}
        {user && (
          <>
            <ErrorNote error={error || profileError} />
            {profileError && (
              <Button secondary onClick={loadProfile}>
                Retry
              </Button>
            )}
            {page === "Home" && (
              <Home profile={profile} go={go} onStart={(c) => start(c)} onStartWeekly={(w) => start(w.challenge, w)} />
            )}
            {page === "Solve" && !session && <Browse onStart={(c) => start(c)} />}
            {page === "Solve" && session && (
              <Play key={session.attempt.id} session={session} onExit={() => go("Solve")} onProgress={loadProfile} />
            )}
            {page === "Create" && <Create draft={draft} setDraft={setDraft} onPreview={() => setPage("Preview")} />}
            {page === "Preview" && (
              <Preview draft={draft} onEdit={() => setPage("Create")} onPublished={loadProfile} onDone={() => go("My Challenges")} />
            )}
            {page === "My Challenges" && (
              <MyChallenges
                onCreate={() => go("Create")}
                onEdit={(d) => {
                  setDraft(d);
                  setPage("Create");
                }}
                onStart={(c) => start(c)}
              />
            )}
            {page === "Leaderboard" && <Leaderboard />}
            {page === "Profile" && profile && <Profile key={profile.id} profile={profile} setProfile={setProfile} go={go} />}
          </>
        )}
      </main>
    </>
  );
}
