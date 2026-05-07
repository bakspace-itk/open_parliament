"use client";

import { useState } from "react";

import { api } from "@/lib/api";

export type AnchorSelection = {
  paragraph_anchor: string;
  proposed_text: string;
  role: "primary" | "affected";
  reasoning?: string;  // populated when picked from Navigator results
};

type NavResult = {
  anchor: string;
  score: number;
  reasoning: string;
};

export function AnchorPicker({
  slug,
  selected,
  onAdd,
  onRemove,
}: {
  slug: string;
  selected: AnchorSelection[];
  onAdd: (a: AnchorSelection) => void;
  onRemove: (anchor: string) => void;
}) {
  const [intent, setIntent] = useState("");
  const [results, setResults] = useState<NavResult[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function search() {
    if (intent.trim().length < 5) return;
    setBusy(true);
    setError(null);
    try {
      const out = await api<{ results: NavResult[] }>("/navigator/search", {
        method: "POST",
        body: JSON.stringify({ law_slug: slug, intent: intent.trim() }),
      });
      setResults(out.results);
    } catch (e) {
      setError(e instanceof Error ? e.message : "kunne ikke søge");
    } finally {
      setBusy(false);
    }
  }

  const selectedAnchors = new Set(selected.map((s) => s.paragraph_anchor));

  return (
    <section className="space-y-3 rounded border border-stone-200 bg-white p-3">
      <h3 className="text-sm font-semibold">Tilføj flere paragraffer (tværgående)</h3>
      <p className="text-xs text-stone-500">
        Beskriv det tværgående tema. Navigator finder paragraffer der også berører dit ønske.
      </p>

      <div className="flex gap-2">
        <input
          value={intent}
          onChange={(e) => setIntent(e.target.value)}
          placeholder="fx 'fraværsregler for elever med psykiske udfordringer'"
          className="flex-1 rounded border border-stone-300 px-2 py-1 text-sm"
        />
        <button
          onClick={search}
          disabled={busy || intent.trim().length < 5}
          className="rounded bg-stone-900 px-3 py-1 text-sm text-white disabled:opacity-40"
        >
          {busy ? "Søger…" : "Søg"}
        </button>
      </div>

      {error && <p className="text-xs text-red-700">Fejl: {error}</p>}

      {results && results.length === 0 && (
        <p className="text-xs text-stone-500">Ingen relevante paragraffer fundet.</p>
      )}

      {results && results.length > 0 && (
        <ul className="space-y-2">
          {results.map((r) => {
            const already = selectedAnchors.has(r.anchor);
            return (
              <li key={r.anchor} className="rounded bg-stone-50 p-2 text-xs">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1">
                    <div>
                      <code className="font-semibold">{r.anchor}</code>{" "}
                      <span className="text-stone-500">({r.score.toFixed(2)})</span>
                    </div>
                    <p className="mt-1 text-stone-700">{r.reasoning}</p>
                  </div>
                  <button
                    onClick={() =>
                      onAdd({
                        paragraph_anchor: r.anchor,
                        proposed_text: "",
                        role: "affected",
                        reasoning: r.reasoning,
                      })
                    }
                    disabled={already}
                    className="shrink-0 rounded border border-emerald-700 px-2 py-1 text-emerald-700 hover:bg-emerald-50 disabled:opacity-30"
                  >
                    {already ? "Tilføjet" : "Tilføj"}
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      {selected.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-stone-600">
            Valgte paragraffer ({selected.length}):
          </p>
          <ul className="mt-1 flex flex-wrap gap-1 text-xs">
            {selected.map((s) => (
              <li
                key={s.paragraph_anchor}
                className="flex items-center gap-1 rounded bg-stone-200 px-2 py-1"
              >
                <code>{s.paragraph_anchor}</code>
                <span className="text-stone-500">{s.role}</span>
                {s.role !== "primary" && (
                  <button
                    onClick={() => onRemove(s.paragraph_anchor)}
                    className="text-stone-500 hover:text-red-700"
                    title="Fjern"
                  >
                    ✕
                  </button>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
