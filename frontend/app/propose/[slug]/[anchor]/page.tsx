import { CopilotChat } from "@/components/CopilotChat";
import { API_BASE } from "@/lib/api";

type Paragraph = {
  id: number;
  anchor: string;
  chapter: string | null;
  heading: string | null;
  text: string;
};

async function fetchParagraph(slug: string, anchor: string): Promise<Paragraph | null> {
  const res = await fetch(`${API_BASE}/laws/${slug}/${anchor}`, { cache: "no-store" });
  if (!res.ok) return null;
  return res.json();
}

export default async function ProposePage({
  params,
}: {
  params: Promise<{ slug: string; anchor: string }>;
}) {
  const { slug, anchor } = await params;
  const para = await fetchParagraph(slug, anchor);
  if (!para) return <p>Paragraf ikke fundet.</p>;

  return (
    <div className="space-y-6">
      <a href={`/law/${slug}#${anchor}`} className="text-sm text-stone-500 hover:underline">
        ← Tilbage til loven
      </a>
      <header>
        <p className="text-xs text-stone-500">
          {para.chapter} {para.heading && `· ${para.heading}`}
        </p>
        <h1 className="text-xl font-semibold">Foreslå ændring til {para.anchor}</h1>
      </header>
      <article className="rounded border border-stone-200 bg-white p-3 text-sm whitespace-pre-wrap">
        {para.text}
      </article>
      <CopilotChat slug={slug} anchor={anchor} paragraphText={para.text} />
    </div>
  );
}
