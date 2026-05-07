"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";

type Paragraph = {
  id: number;
  anchor: string;
  chapter: string | null;
  heading: string | null;
  text: string;
};

type Translation = {
  raw: string;
  everyday: string | null;
  for_me: string | null;
};

type Level = "raw" | "everyday" | "for_me";

const LEVEL_LABELS: Record<Level, string> = {
  raw: "Rå jura",
  everyday: "Hverdagssprog",
  for_me: "Hvad betyder det for mig",
};

export function ParagraphCard({ slug, paragraph }: { slug: string; paragraph: Paragraph }) {
  const [level, setLevel] = useState<Level>("raw");
  const [translation, setTranslation] = useState<Translation | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [proposalCount, setProposalCount] = useState<number | null>(null);

  useEffect(() => {
    api<{ id: number }[]>(`/proposals?law_slug=${slug}&anchor=${paragraph.anchor}`)
      .then((rows) => setProposalCount(rows.length))
      .catch(() => setProposalCount(null));
  }, [slug, paragraph.anchor]);

  async function ensureTranslation() {
    if (translation || loading) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(
        `${process.env.NEXT_PUBLIC_OP_API_BASE ?? "http://localhost:8000"}/laws/${slug}/${paragraph.anchor}/translate`,
        { method: "POST" },
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setTranslation(await res.json());
    } catch (e) {
      setError(e instanceof Error ? e.message : "ukendt fejl");
    } finally {
      setLoading(false);
    }
  }

  function selectLevel(next: Level) {
    setLevel(next);
    if (next !== "raw") ensureTranslation();
  }

  const body =
    level === "raw"
      ? paragraph.text
      : translation
      ? translation[level] ?? "(AI'en kunne ikke generere dette niveau med tilstrækkelig sikkerhed)"
      : loading
      ? "Henter…"
      : error
      ? `Fejl: ${error}`
      : "";

  return (
    <section
      id={paragraph.anchor}
      className="rounded border border-stone-200 bg-white p-4 shadow-sm"
    >
      <div className="mb-2 flex items-center justify-between text-xs text-stone-500">
        <span>
          {paragraph.chapter ? `${paragraph.chapter} · ` : ""}
          <code>{paragraph.anchor}</code>
          {paragraph.heading ? ` · ${paragraph.heading}` : ""}
        </span>
        <div className="flex gap-1">
          {(Object.keys(LEVEL_LABELS) as Level[]).map((l) => (
            <button
              key={l}
              onClick={() => selectLevel(l)}
              className={`rounded px-2 py-1 text-xs ${
                level === l ? "bg-stone-900 text-white" : "bg-stone-100 hover:bg-stone-200"
              }`}
            >
              {LEVEL_LABELS[l]}
            </button>
          ))}
        </div>
      </div>
      <p className="whitespace-pre-wrap text-sm leading-relaxed">{body}</p>
      {level !== "raw" && translation && (
        <p className="mt-2 text-xs text-stone-500">
          AI-genereret udkast. Den rå jura-fane er den autoritative kilde.
        </p>
      )}
      <div className="mt-3 flex items-center justify-between border-t border-stone-100 pt-2 text-xs">
        <a
          href={`/law/${slug}/proposals?anchor=${paragraph.anchor}`}
          className="text-stone-500 hover:underline"
        >
          {proposalCount === null
            ? "Se forslag"
            : proposalCount === 0
            ? "Ingen forslag endnu"
            : `${proposalCount} forslag berører denne`}
        </a>
        <a
          href={`/propose/${slug}/${paragraph.anchor}`}
          className="rounded border border-emerald-700 px-2 py-1 text-emerald-700 hover:bg-emerald-50"
        >
          Foreslå ændring
        </a>
      </div>
    </section>
  );
}
