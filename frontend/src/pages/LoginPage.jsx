import { useState } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { Button, ErrorNote, Heading } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { authErrorMessage, signInWithEmail, signInWithProvider } from "../firebase";

const PROVIDERS = [
  ["google", "Google"],
  ["facebook", "Facebook"],
  ["twitter", "X (Twitter)"],
];

export default function LoginPage() {
  const { user } = useAuth();
  const location = useLocation();
  const [mode, setMode] = useState("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // Once signed in, go back to the page that sent us here.
  if (user) return <Navigate to={location.state?.from?.pathname || "/"} replace />;

  const run = async (signIn) => {
    setBusy(true);
    setError("");
    try {
      await signIn();
    } catch (e) {
      setError(authErrorMessage(e));
    } finally {
      setBusy(false);
    }
  };
  const isSignup = mode === "signup";

  return (
    <div className="login">
      <Heading title="Code Riddler" subtitle="Sign in to create and solve coding challenges" />
      <section>
        <h2>{isSignup ? "Create your account" : "Welcome Back"}</h2>
        <ErrorNote error={error} />
        <form
          onSubmit={(e) => {
            e.preventDefault();
            run(() => signInWithEmail(email, password, isSignup));
          }}
        >
          <label>
            Email Address
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={6}
              autoComplete={isSignup ? "new-password" : "current-password"}
            />
          </label>
          <button disabled={busy}>{isSignup ? "Create Account" : "Sign In"}</button>
        </form>
        <p>
          {isSignup ? "Already have an account? " : "New here? "}
          <Button secondary onClick={() => setMode(isSignup ? "signin" : "signup")}>
            {isSignup ? "Sign in" : "Create account"}
          </Button>
        </p>
        <p className="muted">or continue with</p>
        <div className="tags social">
          {PROVIDERS.map(([id, name]) => (
            <Button key={id} secondary disabled={busy} onClick={() => run(() => signInWithProvider(id))}>
              {name}
            </Button>
          ))}
        </div>
      </section>
    </div>
  );
}
