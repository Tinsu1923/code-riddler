import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { Button, ErrorNote } from "./ui";

const LINKS = [
  ["/", "Home"],
  ["/solve", "Solve"],
  ["/create", "Create"],
  ["/my-challenges", "My Challenges"],
  ["/leaderboard", "Leaderboard"],
  ["/profile", "Profile"],
];

// Header, sidebar navigation and the page area (<Outlet />).
export default function Layout() {
  const { user, profile, profileError, reloadProfile } = useAuth();
  return (
    <>
      <header>
        <b>〈/〉 Code Riddler</b>
        {user && <span>{profile ? `${profile.display_name} · ${profile.points.toLocaleString()} pts` : user.email}</span>}
      </header>
      <aside>
        {user && (
          <nav aria-label="Main">
            {LINKS.map(([to, text]) => (
              <NavLink key={to} to={to} end={to === "/"}>
                {text}
              </NavLink>
            ))}
          </nav>
        )}
        <small>Create. Solve. Learn.</small>
      </aside>
      <main>
        {profileError && (
          <>
            <ErrorNote error={profileError} />
            <Button secondary onClick={reloadProfile}>
              Retry
            </Button>
          </>
        )}
        <Outlet />
      </main>
    </>
  );
}
