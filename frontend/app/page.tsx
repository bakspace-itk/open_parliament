async function fetchLaws() {
  const res = await fetch(`${process.env.OP_API_BASE}/laws`, { cache: "no-store" });
  if (!res.ok) return [];
  return res.json() as Promise<{ slug: string; title: string; version: string }[]>;
}

export default async function Home() {
  const laws = await fetchLaws().catch(() => []);
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Lovtekster i wikien</h1>
      {laws.length === 0 ? (
        <p className="text-stone-600">
          Ingen lovtekster indlæst endnu. Kør{" "}
          <code className="rounded bg-stone-200 px-1">python scripts/ingest_retsinformation.py</code>.
        </p>
      ) : (
        <ul className="divide-y divide-stone-200">
          {laws.map((law) => (
            <li key={law.slug} className="py-3">
              <a href={`/law/${law.slug}`} className="font-medium hover:underline">
                {law.title}
              </a>
              <span className="ml-2 text-sm text-stone-500">v{law.version}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
