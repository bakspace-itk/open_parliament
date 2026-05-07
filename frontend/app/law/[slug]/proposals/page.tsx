import { API_BASE } from "@/lib/api";

type ProposalSummary = {
  id: number;
  title: string;
  intent: string;
  author: string;
  status: string;
  created_at: string;
  anchors: { paragraph_anchor: string; role: string }[];
  anchor_count: number;
  comments_count: number;
  tally: { voters: number; net_weight: number; total_credits_spent: number };
  match_role: string | null;
};

async function fetchProposals(slug: string, anchor?: string): Promise<ProposalSummary[]> {
  const url = new URL(`${API_BASE}/proposals`);
  url.searchParams.set("law_slug", slug);
  if (anchor) url.searchParams.set("anchor", anchor);
  const res = await fetch(url.toString(), { cache: "no-store" });
  if (!res.ok) return [];
  return res.json();
}

export default async function LawProposalsPage({
  params,
  searchParams,
}: {
  params: Promise<{ slug: string }>;
  searchParams: Promise<{ anchor?: string }>;
}) {
  const { slug } = await params;
  const { anchor } = await searchParams;
  const proposals = await fetchProposals(slug, anchor);

  return (
    <div className="space-y-6">
      <a href={`/law/${slug}`} className="text-sm text-stone-500 hover:underline">
        ← Tilbage til loven
      </a>

      <header className="space-y-1">
        <h1 className="text-xl font-semibold">
          {anchor ? `Forslag der berører ${anchor}` : "Alle forslag"}
        </h1>
        <p className="text-sm text-stone-500">
          {proposals.length} forslag · sorteret efter nyeste
        </p>
      </header>

      {proposals.length === 0 ? (
        <p className="text-sm text-stone-500">
          Ingen forslag endnu. Klik <a href={`/law/${slug}/navigate`} className="underline">Naviger via tema</a>{" "}
          eller find en paragraf og foreslå en ændring.
        </p>
      ) : (
        <ul className="space-y-3">
          {proposals.map((p) => (
            <li key={p.id} className="rounded border border-stone-200 bg-white p-4">
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1">
                  <a href={`/proposal/${p.id}`} className="text-base font-semibold hover:underline">
                    {p.title}
                  </a>
                  <p className="mt-1 text-sm text-stone-600 line-clamp-2">{p.intent}</p>
                  <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-stone-500">
                    <span>af <strong>{p.author}</strong></span>
                    <span>·</span>
                    <span>{p.anchor_count} paragraf{p.anchor_count === 1 ? "" : "fer"}</span>
                    <span>·</span>
                    <span>{p.comments_count} kommentar{p.comments_count === 1 ? "" : "er"}</span>
                    <span>·</span>
                    <span>
                      {p.tally.voters} stemme{p.tally.voters === 1 ? "" : "r"}
                      {p.tally.voters > 0 && ` (netto ${p.tally.net_weight > 0 ? "+" : ""}${p.tally.net_weight})`}
                    </span>
                    {p.match_role && (
                      <>
                        <span>·</span>
                        <span className="rounded bg-stone-200 px-1">{p.match_role}-anker for {anchor}</span>
                      </>
                    )}
                  </div>
                  <ul className="mt-2 flex flex-wrap gap-1 text-xs">
                    {p.anchors.map((a) => (
                      <li
                        key={a.paragraph_anchor}
                        className={`rounded px-1.5 py-0.5 ${a.role === "primary" ? "bg-emerald-100 text-emerald-900" : "bg-stone-100 text-stone-700"}`}
                      >
                        <code>{a.paragraph_anchor}</code>
                      </li>
                    ))}
                  </ul>
                </div>
                <span className="shrink-0 rounded bg-stone-100 px-2 py-1 text-xs">{p.status}</span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
