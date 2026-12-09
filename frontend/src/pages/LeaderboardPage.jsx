import { useSearchParams } from "react-router-dom";
import { api } from "../api";
import { ErrorNote, Heading, Loading, Tags } from "../components/ui";
import { useApiData } from "../hooks/useApiData";

export default function LeaderboardPage() {
  const [params, setParams] = useSearchParams();
  const scope = params.get("scope") === "weekly" ? "weekly" : "all";
  const weekly = useApiData(() => api.weekly(), []);
  const weekId = weekly.data?.weekly?.id;
  const board = useApiData(
    () => (scope === "weekly" && weekId ? api.weeklyLeaderboard(weekId) : api.leaderboard()),
    [scope, weekId],
  );
  const rows = board.data?.results || [];

  return (
    <>
      <Heading title="Leaderboard" subtitle="See how you rank among Code Riddler’s top problem solvers." />
      {weekId && (
        <Tags
          label="Leaderboard"
          options={[
            ["all", "All-time (practice)"],
            ["weekly", "This week's challenge"],
          ]}
          value={scope}
          onChange={(v) => setParams(v === "weekly" ? { scope: "weekly" } : {})}
        />
      )}
      <ErrorNote error={board.error} />
      {board.loading && <Loading />}
      {rows.length > 0 && (
        <div className="stats">
          {rows.slice(0, 4).map((row) => (
            <section key={`${row.rank}-${row.name}`}>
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
              <tr key={`${row.rank}-${row.name}`} className={row.is_you ? "you" : ""}>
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
