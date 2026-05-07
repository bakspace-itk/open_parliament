import { CommentThread, type CommentRow } from "@/components/CommentThread";
import { QuadraticVote, type Tally } from "@/components/QuadraticVote";
import { API_BASE } from "@/lib/api";

type Anchor = {
  paragraph_anchor: string;
  paragraph_chapter: string | null;
  paragraph_heading: string | null;
  paragraph_text: string;
  proposed_text: string;
  role: "primary" | "affected";
};

type ProposalDetail = {
  id: number;
  title: string;
  intent: string;
  rationale: string;
  author: string;
  affected_groups: string[];
  status: string;
  created_at: string;
  anchors: Anchor[];
  tally: Tally;
  comments: CommentRow[];
};

async function fetchProposal(id: string): Promise<ProposalDetail | null> {
  const res = await fetch(`${API_BASE}/proposals/${id}`, { cache: "no-store" });
  if (!res.ok) return null;
  return res.json();
}

export default async function ProposalPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const p = await fetchProposal(id);
  if (!p) return <p>Forslag ikke fundet.</p>;

  return (
    <div className="space-y-6">
      <a href="/" className="text-sm text-stone-500 hover:underline">
        ← Tilbage til oversigten
      </a>

      <header className="space-y-1">
        <h1 className="text-xl font-semibold">{p.title}</h1>
        <p className="text-xs text-stone-500">
          Forslag #{p.id} · af <strong>{p.author}</strong> · status: {p.status}
        </p>
      </header>

      <article className="space-y-4 rounded border border-stone-200 bg-white p-4 text-sm">
        <div>
          <h3 className="text-xs font-semibold uppercase text-stone-500">Hovedintention</h3>
          <p className="whitespace-pre-wrap">{p.intent}</p>
        </div>
        <div>
          <h3 className="text-xs font-semibold uppercase text-stone-500">Begrundelse</h3>
          <p className="whitespace-pre-wrap">{p.rationale}</p>
        </div>
        {p.affected_groups.length > 0 && (
          <div>
            <h3 className="text-xs font-semibold uppercase text-stone-500">Berørte grupper</h3>
            <ul className="flex flex-wrap gap-2">
              {p.affected_groups.map((g) => (
                <li key={g} className="rounded bg-stone-100 px-2 py-1 text-xs">{g}</li>
              ))}
            </ul>
          </div>
        )}
      </article>

      <section className="space-y-3">
        <h2 className="text-base font-semibold">
          Berørte paragraffer ({p.anchors.length})
        </h2>
        <ul className="space-y-3">
          {p.anchors.map((a) => (
            <li key={a.paragraph_anchor} className="rounded border border-stone-200 bg-white p-4">
              <div className="mb-2 flex items-center gap-2 text-xs">
                <code className="font-semibold">{a.paragraph_anchor}</code>
                <span className={`rounded px-1.5 py-0.5 ${a.role === "primary" ? "bg-emerald-100 text-emerald-900" : "bg-stone-100 text-stone-700"}`}>
                  {a.role === "primary" ? "primær paragraf" : "følge-ændring"}
                </span>
                <span className="text-stone-500">
                  {a.paragraph_chapter} {a.paragraph_heading && `· ${a.paragraph_heading}`}
                </span>
              </div>

              <details className="rounded bg-stone-50 p-2 text-xs">
                <summary className="cursor-pointer text-stone-600">Nuværende tekst</summary>
                <p className="mt-2 whitespace-pre-wrap">{a.paragraph_text}</p>
              </details>

              <div className="mt-3">
                <h4 className="text-xs font-semibold uppercase text-stone-500">Foreslået tekst</h4>
                <p className="mt-1 whitespace-pre-wrap rounded bg-emerald-50 p-2 text-sm">
                  {a.proposed_text}
                </p>
              </div>
            </li>
          ))}
        </ul>
      </section>

      <QuadraticVote proposalId={p.id} initialTally={p.tally} />

      <CommentThread proposalId={p.id} initial={p.comments} />
    </div>
  );
}
