import { LawTOC } from "@/components/LawTOC";
import { ParagraphCard } from "@/components/ParagraphCard";
import { API_BASE } from "@/lib/api";

type Paragraph = {
  id: number;
  anchor: string;
  chapter: string | null;
  heading: string | null;
  text: string;
};

type Law = {
  id: number;
  slug: string;
  title: string;
  source_url: string;
  source_version: string;
  paragraphs: Paragraph[];
};

async function fetchLaw(slug: string): Promise<Law | null> {
  const res = await fetch(`${API_BASE}/laws/${slug}`, { cache: "no-store" });
  if (!res.ok) return null;
  return res.json();
}

export default async function LawPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const law = await fetchLaw(slug);
  if (!law) return <p>Lov ikke fundet.</p>;

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-[14rem_1fr]">
      <aside className="hidden lg:block">
        <LawTOC paragraphs={law.paragraphs} />
      </aside>

      <article className="space-y-6">
        <header className="space-y-2">
          <h1 className="text-2xl font-semibold">{law.title}</h1>
          <p className="text-sm text-stone-500">
            Kilde:{" "}
            <a className="underline" href={law.source_url} target="_blank" rel="noreferrer">
              Retsinformation
            </a>{" "}
            · version {law.source_version}
          </p>
          <div className="flex flex-wrap gap-2 pt-2 text-sm">
            <a
              href={`/law/${slug}/navigate`}
              className="rounded border border-stone-900 px-3 py-1 hover:bg-stone-100"
            >
              Naviger via tema
            </a>
            <a
              href={`/law/${slug}/proposals`}
              className="rounded border border-stone-300 px-3 py-1 hover:bg-stone-100"
            >
              Se alle forslag
            </a>
          </div>
        </header>

        <div className="space-y-3">
          {law.paragraphs.map((p) => (
            <ParagraphCard key={p.id} slug={law.slug} paragraph={p} />
          ))}
        </div>
      </article>
    </div>
  );
}
