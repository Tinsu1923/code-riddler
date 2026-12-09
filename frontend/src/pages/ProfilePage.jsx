import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Button, ErrorNote, Heading, Loading, Notice, Stats } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { logOut } from "../firebase";
import { useAsyncAction } from "../hooks/useAsyncAction";
import { streakText } from "./HomePage";

export default function ProfilePage() {
  const { profile } = useAuth();
  if (!profile) return <Loading what="profile" />;
  return <Profile key={profile.id} profile={profile} />;
}

function Profile({ profile }) {
  const { setProfile } = useAuth();
  const [form, setForm] = useState({
    display_name: profile.display_name || "",
    bio: profile.bio || "",
    favorite_language: profile.favorite_language || "",
  });
  const [saved, setSaved] = useState(false);
  const { busy, error, run } = useAsyncAction();
  const set = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const save = (e) => {
    e.preventDefault();
    setSaved(false);
    run(async () => {
      setProfile(await api.updateProfile(form));
      setSaved(true);
    });
  };

  return (
    <>
      <Heading title="My Profile" subtitle="Your profile, progress, and coding milestones." />
      <Stats
        items={[
          ["Total points", profile.points.toLocaleString()],
          ["Riddles solved", profile.riddles_solved],
          ["Challenges created", profile.challenges_created],
          ["Current streak", streakText(profile.streak)],
        ]}
      />
      <h2>Achievements & Badges</h2>
      {profile.badges.length ? (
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
            <input required maxLength={60} value={form.display_name} onChange={set("display_name")} />
          </label>
          <label>
            Bio
            <textarea value={form.bio} onChange={set("bio")} />
          </label>
          <label>
            Favorite language
            <input value={form.favorite_language} onChange={set("favorite_language")} />
          </label>
          <ErrorNote error={error} />
          {saved && <Notice>Profile saved.</Notice>}
          <button disabled={busy}>{busy ? "Saving…" : "Save Profile"}</button>
        </section>
      </form>
      <div className="tags">
        <Link className="button" to="/leaderboard">
          View Leaderboard
        </Link>
        <Button secondary onClick={() => logOut()}>
          Sign Out
        </Button>
      </div>
    </>
  );
}
