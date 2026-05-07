"use client";

import { useState } from "react";

import { api } from "@/lib/api";
import { useIdentity } from "@/lib/identity";

export type Tally = {
  voters: number;
  net_weight: number;
  support_weight: number;
  oppose_weight: number;
  total_credits_spent: number;
};

export function QuadraticVote({
  proposalId,
  initialTally,
}: {
  proposalId: number;
  initialTally: Tally;
}) {
  const { pseudonym } = useIdentity();
  const [weight, setWeight] = useState(0);
  const [tally, setTally] = useState<Tally>(initialTally);
  const [busy, setBusy] = useState(false);
  const [confirmation, setConfirmation] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const cost = weight * weight;

  async function vote() {
    if (!pseudonym || weight === 0) return;
    setBusy(true);
    setError(null);
    setConfirmation(null);
    try {
      const out = await api<{ weight: number; credits_spent: number; tally: Tally }>(
        `/proposals/${proposalId}/vote`,
        {
          method: "POST",
          body: JSON.stringify({ voter_pseudonym: pseudonym, weight }),
        },
      );
      setTally(out.tally);
      setConfirmation(`Stemme registreret: ${out.weight > 0 ? "+" : ""}${out.weight} (kostede ${out.credits_spent} credits)`);
      setWeight(0);
    } catch (e) {
      setError(e instanceof Error ? e.message : "kunne ikke stemme");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-3 rounded border border-stone-200 p-4">
      <h2 className="text-base font-semibold">Quadratic Voting</h2>
      <p className="text-xs text-stone-500">
        Stem fra -9 (stærkt imod) til +9 (stærkt for). Det koster <code>vægt²</code> credits
        — så det er dyrt at dominere flere emner. Princippet: <em>pluralisme</em>.
      </p>

      <dl className="grid grid-cols-3 gap-2 rounded bg-stone-50 p-3 text-sm">
        <div>
          <dt className="text-xs text-stone-500">Deltagere</dt>
          <dd className="font-semibold">{tally.voters}</dd>
        </div>
        <div>
          <dt className="text-xs text-stone-500">Netto-vægt</dt>
          <dd className="font-semibold">
            {tally.net_weight > 0 && "+"}
            {tally.net_weight}
          </dd>
        </div>
        <div>
          <dt className="text-xs text-stone-500">Credits brugt total</dt>
          <dd className="font-semibold">{tally.total_credits_spent}</dd>
        </div>
        <div>
          <dt className="text-xs text-stone-500">Støtter</dt>
          <dd>+{tally.support_weight}</dd>
        </div>
        <div>
          <dt className="text-xs text-stone-500">Imod</dt>
          <dd>-{tally.oppose_weight}</dd>
        </div>
      </dl>

      {!pseudonym ? (
        <p className="text-xs text-stone-500">Vælg et pseudonym i banneret øverst for at stemme.</p>
      ) : (
        <div className="space-y-2">
          <div className="flex items-center gap-3">
            <input
              type="range"
              min={-9}
              max={9}
              value={weight}
              onChange={(e) => setWeight(Number(e.target.value))}
              className="flex-1"
            />
            <output className="w-24 text-right text-sm font-semibold">
              {weight > 0 ? "+" : ""}
              {weight} ({cost} credits)
            </output>
          </div>

          <button
            onClick={vote}
            disabled={busy || weight === 0}
            className="rounded bg-stone-900 px-3 py-2 text-sm text-white disabled:opacity-40"
          >
            {busy ? "Sender…" : "Afgiv stemme"}
          </button>

          {confirmation && <p className="text-xs text-emerald-700">{confirmation}</p>}
          {error && <p className="text-xs text-red-700">Fejl: {error}</p>}
        </div>
      )}
    </section>
  );
}
