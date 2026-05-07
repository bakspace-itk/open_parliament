"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { AnchorPicker, type AnchorSelection } from "@/components/AnchorPicker";
import { api } from "@/lib/api";
import { useIdentity } from "@/lib/identity";

type Message = { role: "user" | "assistant"; content: string };

type Draft = {
  rationale: string;
  proposed_text: string;
  affected_groups: string[];
  minority_warnings: string | null;
};

type TurnResponse =
  | { state: "asking"; message: string }
  | { state: "drafting"; message: string; draft: Draft }
  | { state: "blocked"; message: string };

export function CopilotChat({
  slug,
  anchor,
  paragraphText,
}: {
  slug: string;
  anchor: string;
  paragraphText: string;
}) {
  const router = useRouter();
  const { pseudonym } = useIdentity();
  const [history, setHistory] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [pending, setPending] = useState<TurnResponse | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [draftEdits, setDraftEdits] = useState<Draft | null>(null);
  const [title, setTitle] = useState("");
  const [intent, setIntent] = useState("");
  const [anchors, setAnchors] = useState<AnchorSelection[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function startOrContinue(extraMessage?: Message) {
    setBusy(true);
    setError(null);
    try {
      const next = extraMessage ? [...history, extraMessage] : history;
      const out = await api<TurnResponse>("/copilot/turn", {
        method: "POST",
        body: JSON.stringify({
          law_slug: slug,
          paragraph_anchor: anchor,
          history: next,
          user_pseudonym: pseudonym,
        }),
      });
      const updated: Message[] = [...next, { role: "assistant", content: out.message }];
      setHistory(updated);
      setPending(out);
      if (out.state === "drafting") {
        setDraft(out.draft);
        setDraftEdits(out.draft);
        // Initialize with primary anchor — proposed_text from draft applies here
        setAnchors([
          {
            paragraph_anchor: anchor,
            proposed_text: out.draft.proposed_text,
            role: "primary",
          },
        ]);
        if (!title) {
          // Take first 80 chars of intent (first user message) as default title
          const firstUser = next.find((m) => m.role === "user")?.content ?? "";
          setTitle(firstUser.slice(0, 80) + (firstUser.length > 80 ? "…" : ""));
          setIntent(firstUser);
        }
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "ukendt fejl");
    } finally {
      setBusy(false);
    }
  }

  async function send() {
    if (!input.trim()) return;
    const message: Message = { role: "user", content: input.trim() };
    setInput("");
    await startOrContinue(message);
  }

  async function submitProposal() {
    if (!draftEdits || !pseudonym) return;
    if (title.trim().length < 5 || intent.trim().length < 10) {
      setError("Titel skal være ≥5 tegn og intent ≥10 tegn.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const out = await api<{ id: number }>("/proposals", {
        method: "POST",
        body: JSON.stringify({
          law_slug: slug,
          title: title.trim(),
          intent: intent.trim(),
          rationale: draftEdits.rationale,
          author_pseudonym: pseudonym,
          anchors: anchors.map((a) => ({
            paragraph_anchor: a.paragraph_anchor,
            proposed_text: a.role === "primary" ? draftEdits.proposed_text : a.proposed_text,
            role: a.role,
          })),
          affected_groups: draftEdits.affected_groups,
        }),
      });
      router.push(`/proposal/${out.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "kunne ikke indsende");
      setBusy(false);
    }
  }

  if (!pseudonym) {
    return (
      <p className="rounded border border-amber-200 bg-amber-50 p-3 text-sm">
        Vælg et pseudonym i banneret øverst for at starte en dialog med Co-piloten.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      <div className="rounded border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
        Demo-tilstand: Co-pilotens spørgsmål er forudbestemte (LLM stub). Aktivér Azure
        eller selv-hostet endpoint for ægte mediation.
      </div>

      <div className="space-y-3">
        {history.length === 0 && !pending && (
          <button
            onClick={() => startOrContinue()}
            disabled={busy}
            className="rounded bg-stone-900 px-3 py-2 text-sm text-white disabled:opacity-40"
          >
            {busy ? "Henter…" : "Start dialog med Co-pilot"}
          </button>
        )}

        {history.map((m, i) => (
          <div
            key={i}
            className={
              m.role === "assistant"
                ? "rounded bg-stone-100 p-3 text-sm"
                : "ml-6 rounded bg-blue-50 p-3 text-sm"
            }
          >
            <div className="mb-1 text-xs font-semibold text-stone-500">
              {m.role === "assistant" ? "Co-pilot" : "Dig"}
            </div>
            <div className="whitespace-pre-wrap">{m.content}</div>
          </div>
        ))}
      </div>

      {pending?.state === "asking" && !draft && (
        <div className="flex gap-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            rows={3}
            placeholder="Skriv dit svar her…"
            className="flex-1 rounded border border-stone-300 px-2 py-1 text-sm"
          />
          <button
            onClick={send}
            disabled={busy || !input.trim()}
            className="self-end rounded bg-stone-900 px-3 py-2 text-sm text-white disabled:opacity-40"
          >
            {busy ? "Sender…" : "Send"}
          </button>
        </div>
      )}

      {pending?.state === "blocked" && (
        <div className="rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">
          <strong>Co-pilot kan ikke fortsætte:</strong> {pending.message}
        </div>
      )}

      {draft && draftEdits && (
        <div className="space-y-4 rounded border border-stone-300 bg-white p-4">
          <h2 className="text-base font-semibold">Udkast til ændringsforslag</h2>
          <p className="text-xs text-stone-500">
            AI-genereret. Du kan redigere alle felter — du beslutter selv hvad der indsendes.
          </p>

          <label className="block text-sm">
            <span className="text-stone-600">Titel (kort overskrift)</span>
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={200}
              className="mt-1 w-full rounded border border-stone-300 px-2 py-1"
            />
          </label>

          <label className="block text-sm">
            <span className="text-stone-600">Hovedintention (det tværgående ønske)</span>
            <textarea
              value={intent}
              onChange={(e) => setIntent(e.target.value)}
              rows={2}
              className="mt-1 w-full rounded border border-stone-300 px-2 py-1"
            />
          </label>

          <label className="block text-sm">
            <span className="text-stone-600">Begrundelse</span>
            <textarea
              value={draftEdits.rationale}
              onChange={(e) => setDraftEdits({ ...draftEdits, rationale: e.target.value })}
              rows={3}
              className="mt-1 w-full rounded border border-stone-300 px-2 py-1"
            />
          </label>

          <label className="block text-sm">
            <span className="text-stone-600">
              Foreslået ny tekst for {anchor} (primær paragraf)
            </span>
            <textarea
              value={draftEdits.proposed_text}
              onChange={(e) => setDraftEdits({ ...draftEdits, proposed_text: e.target.value })}
              rows={4}
              className="mt-1 w-full rounded border border-stone-300 px-2 py-1"
            />
          </label>

          <label className="block text-sm">
            <span className="text-stone-600">Berørte grupper (komma-separeret)</span>
            <input
              value={draftEdits.affected_groups.join(", ")}
              onChange={(e) =>
                setDraftEdits({
                  ...draftEdits,
                  affected_groups: e.target.value.split(",").map((s) => s.trim()).filter(Boolean),
                })
              }
              className="mt-1 w-full rounded border border-stone-300 px-2 py-1"
            />
          </label>

          {draft.minority_warnings && (
            <div className="rounded bg-amber-50 p-2 text-xs text-amber-900">
              <strong>Mindretals-advarsel fra Co-pilot:</strong> {draft.minority_warnings}
            </div>
          )}

          <AnchorPicker
            slug={slug}
            selected={anchors}
            onAdd={(a) => setAnchors((cur) => [...cur, a])}
            onRemove={(a) => setAnchors((cur) => cur.filter((x) => x.paragraph_anchor !== a))}
          />

          {anchors.filter((a) => a.role === "affected").map((a) => (
            <label key={a.paragraph_anchor} className="block text-sm">
              <span className="text-stone-600">
                Foreslået tekst for <code>{a.paragraph_anchor}</code> (følge-ændring)
              </span>
              <textarea
                value={a.proposed_text}
                onChange={(e) =>
                  setAnchors((cur) =>
                    cur.map((x) =>
                      x.paragraph_anchor === a.paragraph_anchor
                        ? { ...x, proposed_text: e.target.value }
                        : x,
                    ),
                  )
                }
                rows={2}
                placeholder="Skriv hvilken ændring der følger her…"
                className="mt-1 w-full rounded border border-stone-300 px-2 py-1"
              />
            </label>
          ))}

          <button
            onClick={submitProposal}
            disabled={
              busy ||
              !pseudonym ||
              anchors.some((a) => a.role === "affected" && a.proposed_text.trim().length === 0)
            }
            className="rounded bg-emerald-700 px-4 py-2 text-sm text-white disabled:opacity-40"
          >
            {busy ? "Indsender…" : `Indsend forslag (${anchors.length} paragraf(er))`}
          </button>
        </div>
      )}

      {error && <div className="text-sm text-red-700">Fejl: {error}</div>}

      <details className="rounded bg-stone-50 p-2 text-xs text-stone-600">
        <summary className="cursor-pointer">Paragraf-kontekst</summary>
        <p className="mt-2 whitespace-pre-wrap">{paragraphText}</p>
      </details>
    </div>
  );
}
