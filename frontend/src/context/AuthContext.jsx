import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api } from "../api";
import { watchUser } from "../firebase";

const AuthContext = createContext(null);

// Holds the Firebase user and the player's Django profile for the whole app.
export function AuthProvider({ children }) {
  const [user, setUser] = useState(undefined); // undefined while Firebase restores the session
  const [profile, setProfile] = useState(null);
  const [profileError, setProfileError] = useState("");

  const reloadProfile = useCallback(async () => {
    setProfileError("");
    try {
      setProfile(await api.profile());
    } catch (e) {
      setProfileError(e.message);
    }
  }, []);

  useEffect(
    () =>
      watchUser((u) => {
        setUser(u);
        setProfile(null);
        if (u) reloadProfile();
      }),
    [reloadProfile],
  );

  const value = useMemo(
    () => ({ user, ready: user !== undefined, profile, setProfile, profileError, reloadProfile }),
    [user, profile, profileError, reloadProfile],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>.");
  return context;
}
