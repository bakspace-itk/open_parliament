"use client";

type Paragraph = {
  anchor: string;
  chapter: string | null;
};

type ChapterGroup = {
  chapter: string;
  anchors: { anchor: string }[];
};

function groupByChapter(paragraphs: Paragraph[]): ChapterGroup[] {
  const groups = new Map<string, { anchor: string }[]>();
  for (const p of paragraphs) {
    const key = p.chapter ?? "Uden kapitel";
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push({ anchor: p.anchor });
  }
  return Array.from(groups, ([chapter, anchors]) => ({ chapter, anchors }));
}

export function LawTOC({ paragraphs }: { paragraphs: Paragraph[] }) {
  const groups = groupByChapter(paragraphs);

  return (
    <nav className="sticky top-4 max-h-[calc(100vh-2rem)] overflow-y-auto rounded border border-stone-200 bg-white p-3 text-xs">
      <h3 className="mb-2 text-sm font-semibold">Indhold</h3>
      <ul className="space-y-3">
        {groups.map((g, idx) => (
          <li key={idx}>
            <details open={idx === 0}>
              <summary className="cursor-pointer font-semibold text-stone-700">
                {g.chapter}
              </summary>
              <ul className="ml-2 mt-1 space-y-1">
                {g.anchors.map((a) => (
                  <li key={a.anchor}>
                    <a
                      href={`#${a.anchor}`}
                      className="block rounded px-1 py-0.5 text-stone-600 hover:bg-stone-100 hover:text-stone-900"
                    >
                      <code>{a.anchor}</code>
                    </a>
                  </li>
                ))}
              </ul>
            </details>
          </li>
        ))}
      </ul>
    </nav>
  );
}
