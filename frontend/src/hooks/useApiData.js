import { useCallback, useEffect, useState } from "react";

// Loads data from the API whenever `deps` change. Returns {data, loading, error, reload}.
// Responses that arrive after the inputs changed are ignored.
export function useApiData(loader, deps) {
  const [state, setState] = useState({ data: null, loading: true, error: "" });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const load = useCallback(loader, deps);

  const reload = useCallback(() => {
    let current = true;
    setState((s) => ({ ...s, loading: true, error: "" }));
    load()
      .then((data) => current && setState({ data, loading: false, error: "" }))
      .catch((e) => current && setState({ data: null, loading: false, error: e.message }));
    return () => {
      current = false;
    };
  }, [load]);

  useEffect(() => reload(), [reload]);
  return { ...state, reload };
}
