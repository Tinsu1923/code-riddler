import { Link } from "react-router-dom";
import { api } from "../api";
import { ErrorNote, Heading, Loading, Stats } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { label } from "../data";
import { useApiData } from "../hooks/useApiData";

export const streakText = (days = 0) => `${days} day${days === 1 ? "" : "s"}`;

export default function HomePage() {
  const { profile } = useAuth();
  const weekly = useApiData(() => api.weekly(), []);
  const recent = useApiData(() => api.challenges(), []);
  const week = weekly.data?.weekly;
  const firstName = (profile?.display_name || "coder").split(" ")[0];

  return (
    <>
      <Heading title={`Welcome back, ${firstName}`} subtitle="Ready for your next riddle? Keep learning, one challenge at a time." />
      <h2>Your progress</h2>
      <Stats
        items={[
          ["Total points", (profile?.points ?? 0).toLocaleString()],
          ["Riddles solved", profile?.riddles_solved ?? 0],
          ["Current streak", streakText(profile?.streak)],
        ]}
      />

      <h2>Weekly challenge</h2>
      <ErrorNote error={weekly.error} />
      {weekly.loading && <Loading />}
      {week && (
        <section>
          <h3>{week.challenge.title}</h3>
          <p>
            {label(week.challenge.topic)} · {label(week.challenge.difficulty)} · open until {week.closes_on} (UTC)
          </p>
          <div className="tags">
            <Link className="button" to={`/weekly/${week.id}`}>
              Play weekly challenge
            </Link>
            <Link className="button secondary" to="/leaderboard?scope=weekly">
              Weekly rankings
            </Link>
          </div>
        </section>
      )}
      {weekly.data && !week && <p>No weekly challenge is running this week.</p>}

      <h2>Recently published challenges</h2>
      <ErrorNote error={recent.error} />
      <section>
        {recent.loading && <Loading />}
        {recent.data?.results.slice(0, 3).map((c) => (
          <div className="line between" key={c.id}>
            <span>
              {c.title} · {label(c.topic)}
            </span>
            <Link className="button secondary" to={`/solve/${c.id}`}>
              Play
            </Link>
          </div>
        ))}
        {recent.data && !recent.data.results.length && <p>No challenges from other players yet.</p>}
        <Link className="button secondary" to="/solve">
          View all challenges
        </Link>
      </section>
    </>
  );
}
