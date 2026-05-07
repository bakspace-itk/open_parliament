"use client";

import { useState } from "react";

import { useIdentity } from "@/lib/identity";

export function IdentityBanner() {
  const { pseudonym, setPseudonym, isReady } = useIdentity();
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");

  if (!isReady) return null;

  if (!pseudonym || editing) {
    return (
      <div className="border-b border-amber-200 bg-amber-50 px-6 py-2 text-sm">
        <div className="mx-auto flex max-w-4xl items-center gap-2">
          <span className="text-amber-900">
            {pseudonym ? "Skift pseudonym:" : "Vælg et pseudonym for at deltage:"}
          </span>
          <input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder={pseudonym ?? "fx elev_anna"}
            className="flex-1 rounded border border-amber-300 px-2 py-1"
            autoFocus
          />
          <button
            onClick={() => {
              const trimmed = draft.trim();
              if (trimmed) {
                setPseudonym(trimmed);
                setEditing(false);
                setDraft("");
              }
            }}
            disabled={!draft.trim()}
            className="rounded bg-amber-700 px-3 py-1 text-white disabled:opacity-40"
          >
            Gem
          </button>
          {pseudonym && (
            <button
              onClick={() => {
                setEditing(false);
                setDraft("");
              }}
              className="text-xs text-amber-900 hover:underline"
            >
              annullér
            </button>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="border-b border-stone-200 bg-stone-50 px-6 py-2 text-xs text-stone-600">
      <div className="mx-auto flex max-w-4xl items-center justify-end gap-2">
        Du deltager som <strong>{pseudonym}</strong>
        <button
          onClick={() => {
            setDraft(pseudonym);
            setEditing(true);
          }}
          className="hover:underline"
        >
          skift
        </button>
        <span className="text-stone-400">·</span>
        <button
          onClick={() => setPseudonym(null)}
          className="hover:underline"
        >
          log ud
        </button>
      </div>
    </div>
  );
}
