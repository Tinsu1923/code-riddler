import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import RiddleFields from "../components/RiddleFields";
import { Button, ErrorNote, Heading, Loading } from "../components/ui";
import { useDraft } from "../context/DraftContext";
import { blankRiddle, detailToDraft, difficulties, draftToPayload, MAX_RIDDLES, topics } from "../data";
import { useAsyncAction } from "../hooks/useAsyncAction";

// /create starts a new challenge; /challenges/:id/edit loads one you own.
// The draft lives in DraftContext so the Preview page can show it.
export default function CreatePage() {
  const { id } = useParams();
  const { draft, setDraft, resetDraft } = useDraft();
  const navigate = useNavigate();
  const { busy, error, run } = useAsyncAction();
  const editingOther = id && String(draft.id) !== id;
  const [loading, setLoading] = useState(editingOther);

  useEffect(() => {
    if (id && String(draft.id) !== id) {
      setLoading(true);
      run(async () => setDraft(detailToDraft(await api.challenge(id)))).finally(() => setLoading(false));
    } else if (!id && draft.id) {
      resetDraft(); // left an edit for a brand-new challenge
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  if (loading) return <Loading what="challenge" />;

  const set = (field, value) => setDraft({ ...draft, [field]: value });
  const setRiddle = (i, key, value) => set("riddles", draft.riddles.map((r, j) => (i === j ? { ...r, [key]: value } : r)));

  const preview = (e) => {
    e.preventDefault();
    run(async () => {
      await api.preview(draftToPayload(draft)); // the server validates it; nothing is saved yet
      navigate("/create/preview");
    });
  };

  return (
    <>
      <Heading title={draft.id ? "Edit Challenge" : "Create a New Challenge"} subtitle="Create coding riddles for the community." />
      <form onSubmit={preview}>
        <section>
          <h2>Challenge details</h2>
          <div className="grid">
            <label>
              Challenge title
              <input required maxLength={100} value={draft.title} onChange={(e) => set("title", e.target.value)} />
            </label>
            <label>
              Topic
              <select value={draft.topic} onChange={(e) => set("topic", e.target.value)}>
                {topics.map(([value, text]) => (
                  <option key={value} value={value}>
                    {text}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Difficulty
              <select value={draft.difficulty} onChange={(e) => set("difficulty", e.target.value)}>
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
            <input maxLength={500} value={draft.description} onChange={(e) => set("description", e.target.value)} />
          </label>
        </section>

        {draft.riddles.map((riddle, i) => (
          <RiddleFields
            key={i}
            number={i + 1}
            riddle={riddle}
            onChange={(key, value) => setRiddle(i, key, value)}
            onRemove={draft.riddles.length > 1 ? () => set("riddles", draft.riddles.filter((_, j) => j !== i)) : null}
          />
        ))}
        {draft.riddles.length < MAX_RIDDLES && (
          <Button secondary onClick={() => set("riddles", [...draft.riddles, blankRiddle()])}>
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
