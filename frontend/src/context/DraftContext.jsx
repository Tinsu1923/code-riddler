import { createContext, useContext, useState } from "react";
import { blankDraft } from "../data";

const DraftContext = createContext(null);

// Shares the challenge being written between the Create, Edit and Preview pages.
export function DraftProvider({ children }) {
  const [draft, setDraft] = useState(blankDraft);
  const resetDraft = () => setDraft(blankDraft());
  return <DraftContext.Provider value={{ draft, setDraft, resetDraft }}>{children}</DraftContext.Provider>;
}

export function useDraft() {
  const context = useContext(DraftContext);
  if (!context) throw new Error("useDraft must be used inside <DraftProvider>.");
  return context;
}
