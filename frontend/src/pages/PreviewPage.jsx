import { useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { api } from "../api";
import { Button, CodeBlock, ErrorNote, Heading } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useDraft } from "../context/DraftContext";
import { draftToPayload, label } from "../data";
import { useAsyncAction } from "../hooks/useAsyncAction";

export default function PreviewPage() {
  const { draft, resetDraft } = useDraft();
  const { reloadProfile } = useAuth();
  const [index, setIndex] = useState(0);
  const [published, setPublished] = useState(null);
  const { busy, error, setError, run } = useAsyncAction();

  if (!draft.title && !published) return <Navigate to="/create" replace />;

  const payload = draftToPayload(draft);
  const riddle = payload.riddles[index];
  const editing = Boolean(draft.id);

  const publish = () =>
    run(async () => {
      try {
        const saved = editing ? await api.replace(draft.id, payload) : await api.publish(payload);
        setPublished(saved);
        reloadProfile();
      } catch (e) {
        // 422 = held by content screening. Keep the draft so it can be resubmitted after review.
        if (e.status === 422) e.message += " Your draft is kept; an admin can review it.";
        throw e;
      }
    });

  if (published) {
    return (
      <>
        <Heading title={`Challenge ${editing ? "Updated" : "Published"} Successfully!`} subtitle={published.title} />
        <section className="notice">
          <p>Other players can now find it under Solve.</p>
          <Link className="button" to="/my-challenges" onClick={resetDraft}>
            Go to My Challenges
          </Link>
        </section>
      </>
    );
  }

  return (
    <>
      <Heading title="Preview Your Challenge" subtitle="Review your coding challenge before publishing." />
      <section>
        <h2>{payload.title}</h2>
        {payload.description && <p>{payload.description}</p>}
        {label(payload.topic)} · {label(payload.difficulty)} · {payload.riddles.length} riddle{payload.riddles.length === 1 ? "" : "s"}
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
        <CodeBlock code={riddle.code} />
        <h3>{riddle.question}</h3>
        <p>Accepted answers: {riddle.accepted_answers.join(", ")}</p>
        {riddle.hint && <p>Hint: {riddle.hint}</p>}
        {riddle.explanation && <p>Explanation: {riddle.explanation}</p>}
      </section>
      <ErrorNote error={error} />
      <div className="actions">
        <Link className="button secondary" to={editing ? `/challenges/${draft.id}/edit` : "/create"} onClick={() => setError("")}>
          Edit Challenge
        </Link>
        <Button disabled={busy} onClick={publish}>
          {busy ? "Publishing…" : editing ? "Save Changes" : "Publish Challenge"}
        </Button>
      </div>
    </>
  );
}
