"use client";

import { use, useState } from "react";

import { api } from "@/lib/api";

type NavResult = {
  anchor: string;
  score: number;
  reasoning: string;
};

export default function NavigatePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = use(params);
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

  return (
    <div className="space-y-6">
      <a href={`/law/${slug}`} className="text-sm text-stone-500 hover:underline">
        ← Tilbage til loven
      </a>

      <header className="space-y-2">
        <h1 className="text-xl font-semibold">Naviger via tema</h1>
        <p className="text-sm text-stone-600">
          Beskriv det du gerne vil have ændret. Navigator AI'en finder de paragraffer der
          berører dit ønske, og forklarer hvorfor — så du kan vælge dem at forankre dit
          forslag på.
        </p>
      </header>

      <div className="space-y-2 rounded border border-stone-200 bg-white p-4">
        <label className="block text-sm">
          <span className="text-stone-600">Hvad vil du gerne have ændret?</span>
          <textarea
            value={intent}
            onChange={(e) => setIntent(e.target.value)}
            rows={3}
            placeholder="fx 'fraværsreglerne er for stramme for elever med psykiske udfordringer'"
            className="mt-1 w-full rounded border border-stone-300 px-2 py-1"
          />
        </label>
        <button
          onClick={search}
          disabled={busy || intent.trim().length < 5}
          className="rounded bg-stone-900 px-3 py-2 text-sm text-white disabled:opacity-40"
        >
          {busy ? "Søger…" : "Find relevante paragraffer"}
        </button>
        {error && <p className="text-xs text-red-700">Fejl: {error}</p>}
      </div>

      {results && results.length === 0 && (
        <p className="text-sm text-stone-500">
          Ingen relevante paragraffer fundet. Prøv at omformulere — Navigator (i stub-tilstand)
          matcher på nøgleord.
        </p>
      )}

      {results && results.length > 0 && (
        <ul className="space-y-3">
          {results.map((r) => (
            <li key={r.anchor} className="rounded border border-stone-200 bg-white p-4">
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1">
                  <div className="flex items-center gap-2 text-sm">
                    <code className="font-semibold">{r.anchor}</code>
                    <span className="text-xs text-stone-500">
                      relevans: {r.score.toFixed(2)}
                    </span>
                  </div>
                  <p className="mt-2 text-sm">{r.reasoning}</p>
                </div>
                <div className="flex shrink-0 gap-2">
                  <a
                    href={`/law/${slug}#${r.anchor}`}
                    className="rounded border border-stone-300 px-2 py-1 text-xs hover:bg-stone-100"
                  >
                    Læs
                  </a>
                  <a
                    href={`/propose/${slug}/${r.anchor}`}
                    className="rounded border border-emerald-700 px-2 py-1 text-xs text-emerald-700 hover:bg-emerald-50"
                  >
                    Foreslå ændring
                  </a>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
