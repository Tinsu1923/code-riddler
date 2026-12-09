import { useCallback, useState } from "react";

// Wraps a button's async work: tracks `busy`, catches errors into `error`.
// run() returns the result, or undefined if it failed.
export function useAsyncAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const run = useCallback(async (work) => {
    setBusy(true);
    setError("");
    try {
      return await work();
    } catch (e) {
      setError(e.message);
      return undefined;
    } finally {
      setBusy(false);
    }
  }, []);

  return { busy, error, setError, run };
}
