import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api";
import ChallengeCard from "../components/ChallengeCard";
import { Button, ErrorNote, Heading, Loading, Tags } from "../components/ui";
import { difficulties, topics } from "../data";
import { useApiData } from "../hooks/useApiData";

// Filters live in the URL (?topic=loops&page=2) so they survive reloads and the back button.
export default function BrowsePage() {
  const [params, setParams] = useSearchParams();
  const topic = params.get("topic") || "";
  const difficulty = params.get("difficulty") || "";
  const page = Number(params.get("page")) || 1;
  const [search, setSearch] = useState("");
  const list = useApiData(() => api.challenges({ topic, difficulty, page }), [topic, difficulty, page]);

  const setFilter = (key, value) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    setParams(next);
  };

  const shown = (list.data?.results || []).filter((c) =>
    `${c.title} ${c.description}`.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <>
      <Heading title="Explore Coding Challenges" subtitle="Discover coding riddles and test your programming knowledge." />
      <input aria-label="Search challenges" placeholder="Search challenges by title" value={search} onChange={(e) => setSearch(e.target.value)} />
      <p>Topic</p>
      <Tags label="Topic" options={[["", "All"], ...topics]} value={topic} onChange={(v) => setFilter("topic", v)} />
      <p>Difficulty</p>
      <Tags label="Difficulty" options={[["", "All"], ...difficulties]} value={difficulty} onChange={(v) => setFilter("difficulty", v)} />
      <ErrorNote error={list.error} />
      {list.loading && <Loading what="challenges" />}
      <div className="grid">
        {shown.map((c) => (
          <ChallengeCard key={c.id} challenge={c} />
        ))}
      </div>
      {list.data && !shown.length && <p>No challenges match these filters.</p>}
      {list.data?.pages > 1 && (
        <div className="tags">
          <Button secondary disabled={page <= 1} onClick={() => setFilter("page", String(page - 1))}>
            Previous page
          </Button>
          <span>
            Page {list.data.page} of {list.data.pages}
          </span>
          <Button secondary disabled={page >= list.data.pages} onClick={() => setFilter("page", String(page + 1))}>
            Next page
          </Button>
        </div>
      )}
    </>
  );
}
