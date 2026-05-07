"use client";

import { createContext, useContext, useEffect, useState } from "react";

const KEY = "op.pseudonym";

type IdentityCtx = {
  pseudonym: string | null;
  setPseudonym: (p: string | null) => void;
  isReady: boolean;
};

const Ctx = createContext<IdentityCtx | null>(null);

export function IdentityProvider({ children }: { children: React.ReactNode }) {
  const [pseudonym, setPseudonymState] = useState<string | null>(null);
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    setPseudonymState(localStorage.getItem(KEY));
    setIsReady(true);
  }, []);

  function setPseudonym(p: string | null) {
    if (p) localStorage.setItem(KEY, p);
    else localStorage.removeItem(KEY);
    setPseudonymState(p);
  }

  return <Ctx.Provider value={{ pseudonym, setPseudonym, isReady }}>{children}</Ctx.Provider>;
}

export function useIdentity() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useIdentity must be inside IdentityProvider");
  return ctx;
}
