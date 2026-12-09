import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { Button, CodeBlock, ErrorNote, Heading, Loading } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { label } from "../data";
import { useAsyncAction } from "../hooks/useAsyncAction";

// Loads the challenge and starts (or resumes) an attempt.
// /solve/:challengeId plays a practice attempt; /weekly/:weeklyId plays this week's event.
function useAttempt(challengeId, weeklyId) {
  const [state, setState] = useState({ challenge: null, attempt: null, count: null, error: "" });

  useEffect(() => {
    let current = true;
    (async () => {
      try {
        let challenge;
        let attempt;
        if (weeklyId) {
          const { weekly } = await api.weekly();
          if (!weekly || String(weekly.id) !== weeklyId) throw new Error("This weekly challenge is not running.");
          challenge = weekly.challenge;
          attempt = await api.startWeekly(weekly.id);
        } else {
          challenge = await api.challenge(challengeId);
          attempt = await api.start(challengeId);
        }
        const count = challenge.riddle_count ?? (await api.challenge(challenge.id)).riddle_count;
        if (current) setState({ challenge, attempt, count, error: "" });
      } catch (e) {
        if (current) setState((s) => ({ ...s, error: e.message }));
      }
    })();
    return () => {
      current = false;
    };
  }, [challengeId, weeklyId]);

  return state;
}

export default function PlayPage() {
  const { challengeId, weeklyId } = useParams();
  const loaded = useAttempt(challengeId, weeklyId);
  if (loaded.error) {
    return (
      <>
        <ErrorNote error={loaded.error} />
        <Link className="button secondary" to="/solve">
          ← Back to challenges
        </Link>
      </>
    );
  }
  if (!loaded.attempt) return <Loading what="challenge" />;
  return <Riddles key={loaded.attempt.id} {...loaded} weekly={Boolean(weeklyId)} />;
}

function Riddles({ challenge, attempt: firstAttempt, count, weekly }) {
  const { reloadProfile } = useAuth();
  const [attempt, setAttempt] = useState(firstAttempt);
  // The riddle on screen. After a solve or reveal it stays until "Next riddle".
  const [riddle, setRiddle] = useState(firstAttempt.current_riddle);
  const [hint, setHint] = useState(firstAttempt.current_riddle?.hint || "");
  const [answer, setAnswer] = useState("");
  const [outcome, setOutcome] = useState(null);
  const [reported, setReported] = useState(false);
  const { busy, error, run } = useAsyncAction();
  const finished = Boolean(riddle && outcome && outcome.status !== "pending");

  const act = (action) =>
    run(async () => {
      try {
        const result = await api.act(attempt.id, riddle.id, action, answer);
        setAttempt(result.attempt);
        if (action === "hint") setHint(result.outcome.hint || "No hint for this riddle.");
        else setOutcome(result.outcome);
        if (result.outcome.status !== "pending") reloadProfile();
      } catch (e) {
        if (e.status === 400 || e.status === 409) {
          // The riddle may be stale (e.g. answered in another tab): reload the attempt.
          const fresh = await api.attempt(attempt.id).catch(() => null);
          if (fresh) {
            setAttempt(fresh);
            setRiddle(fresh.current_riddle);
            setOutcome(null);
          }
        }
        throw e;
      }
    });

  const next = () => {
    setRiddle(attempt.current_riddle);
    setHint(attempt.current_riddle?.hint || "");
    setAnswer("");
    setOutcome(null);
  };

  const report = (reason) =>
    run(async () => {
      await api.report(challenge.id, reason);
      setReported(true);
    });

  return (
    <>
      <Link className="button secondary" to="/solve">
        ← Back to challenges
      </Link>
      <Heading
        title={challenge.title}
        subtitle={`${label(challenge.topic)} · ${label(challenge.difficulty)}${weekly ? " · Weekly challenge" : ""}`}
      />
      <ErrorNote error={error} />

      {!riddle && attempt.closed && <p className="notice">This challenge is closed to play.</p>}
      {!riddle && !attempt.closed && (
        <section className="notice">
          <h2>Challenge complete!</h2>
          <p>You earned {attempt.points} points on this challenge.</p>
          <Link className="button" to="/solve">
            Find another challenge
          </Link>
        </section>
      )}

      {riddle && (
        <section>
          <h2>
            Riddle {riddle.position}
            {count ? ` of ${count}` : ""}
          </h2>
          <CodeBlock code={riddle.code} />
          <h3>{riddle.question}</h3>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (answer.trim()) act("answer");
            }}
          >
            <label>
              Your answer
              <input value={answer} onChange={(e) => setAnswer(e.target.value)} disabled={busy || finished} />
            </label>
            <div className="tags">
              <button disabled={busy || finished || !answer.trim()}>Submit Answer</button>
              {riddle.has_hint && (
                <Button secondary disabled={busy || finished || Boolean(hint)} onClick={() => act("hint")}>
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
