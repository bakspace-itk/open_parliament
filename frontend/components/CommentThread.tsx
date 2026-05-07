"use client";

import { useState } from "react";

import { api } from "@/lib/api";
import { useIdentity } from "@/lib/identity";

type Stance = "support" | "object" | "modify";

export type CommentRow = {
  id: number;
  author: string;
  body: string;
  stance: Stance;
  created_at: string;
};

const STANCE_LABEL: Record<Stance, string> = {
  support: "Støtter",
  object: "Indvender",
  modify: "Foreslår justering",
};

const STANCE_TONE: Record<Stance, string> = {
  support: "bg-emerald-50 text-emerald-900 border-emerald-200",
  object: "bg-rose-50 text-rose-900 border-rose-200",
  modify: "bg-sky-50 text-sky-900 border-sky-200",
};

export function CommentThread({
  proposalId,
  initial,
}: {
  proposalId: number;
  initial: CommentRow[];
}) {
  const { pseudonym } = useIdentity();
  const [comments, setComments] = useState(initial);
  const [body, setBody] = useState("");
  const [stance, setStance] = useState<Stance>("support");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    if (!pseudonym || body.trim().length < 3) return;
    setBusy(true);
    setError(null);
    try {
      const created = await api<CommentRow>(`/proposals/${proposalId}/comments`, {
        method: "POST",
        body: JSON.stringify({ author_pseudonym: pseudonym, body: body.trim(), stance }),
      });
      setComments((c) => [...c, created]);
      setBody("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "kunne ikke indsende");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-3">
      <h2 className="text-base font-semibold">Diskussion ({comments.length})</h2>

      {comments.length === 0 ? (
        <p className="text-sm text-stone-500">Ingen kommentarer endnu.</p>
      ) : (
        <ul className="space-y-2">
          {comments.map((c) => (
            <li key={c.id} className={`rounded border p-3 text-sm ${STANCE_TONE[c.stance]}`}>
              <div className="mb-1 flex items-center justify-between text-xs">
                <span className="font-semibold">{c.author}</span>
                <span>{STANCE_LABEL[c.stance]}</span>
              </div>
              <div className="whitespace-pre-wrap">{c.body}</div>
            </li>
          ))}
        </ul>
      )}

      {!pseudonym ? (
        <p className="text-xs text-stone-500">Vælg et pseudonym i banneret øverst for at deltage i diskussionen.</p>
      ) : (
        <div className="space-y-2 rounded border border-stone-200 p-3">
          <select
            value={stance}
            onChange={(e) => setStance(e.target.value as Stance)}
            className="rounded border border-stone-300 px-2 py-1 text-sm"
          >
            <option value="support">Støtter</option>
            <option value="object">Indvender</option>
            <option value="modify">Foreslår justering</option>
          </select>
          <textarea
            value={body}
            onChange={(e) => setBody(e.target.value)}
            rows={3}
            placeholder="Skriv din kommentar…"
            className="w-full rounded border border-stone-300 px-2 py-1 text-sm"
          />
          <button
            onClick={submit}
            disabled={busy || body.trim().length < 3}
            className="rounded bg-stone-900 px-3 py-2 text-sm text-white disabled:opacity-40"
          >
            {busy ? "Sender…" : "Tilføj kommentar"}
          </button>
          {error && <p className="text-xs text-red-700">Fejl: {error}</p>}
        </div>
      )}
    </section>
  );
}
