import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Button, ErrorNote, Heading, Loading, Notice, Stats } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { label } from "../data";
import { useApiData } from "../hooks/useApiData";
import { useAsyncAction } from "../hooks/useAsyncAction";

export default function MyChallengesPage() {
  const { reloadProfile } = useAuth();
  const list = useApiData(() => api.challenges({ mine: "1" }), []);
  const [details, setDetails] = useState(null);
  const [deleting, setDeleting] = useState(null);
  const [notice, setNotice] = useState("");
  const { error, run } = useAsyncAction();
  const mine = list.data?.results || [];

  const showStats = (c) => run(async () => setDetails(await api.challenge(c.id)));
  const remove = () =>
    run(async () => {
      const target = deleting;
      setDeleting(null);
      await api.archive(target.id);
      setNotice(`“${target.title}” was removed.`);
      setDetails(null);
      list.reload();
      reloadProfile();
    });

  return (
    <>
      <Heading title="My Challenges" subtitle="Manage your coding challenges." />
      <Link className="button" to="/create">
        + Create New Challenge
      </Link>
      {notice && <Notice>{notice}</Notice>}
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
                    <Button secondary onClick={() => showStats(c)}>
                      Stats
                    </Button>
                    <Link className="button secondary" to={`/challenges/${c.id}/edit`}>
                      Edit
                    </Link>
                    <Link className="button secondary" to={`/solve/${c.id}`}>
                      Play
                    </Link>
                    <Button secondary onClick={() => setDeleting(c)}>
                      Delete
                    </Button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {list.loading && <Loading />}
        {list.data && !mine.length && <p>No challenges yet. Create your first riddle!</p>}
      </section>

      {details && <CreatorStats details={details} onClose={() => setDetails(null)} />}

      {deleting && (
        <div className="overlay">
          <section role="dialog" aria-modal="true" aria-labelledby="delete-title">
            <h2 id="delete-title">Delete “{deleting.title}”?</h2>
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

function CreatorStats({ details, onClose }) {
  return (
    <section>
      <div className="between">
        <h2>{details.title}: stats</h2>
        <Button secondary onClick={onClose}>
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
  );
}
