export default async function Result({ params }: { params: Promise<{ runId: string }> }) {
  const { runId } = await params;
  const base = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
  const result = await fetch(`${base}/runs/${runId}`).then((r) => r.json());

  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-6">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={`${base}/runs/${runId}/card.png`}
        alt={`Level ${result.depth} on ${result.topic}`}
        className="w-full max-w-sm rounded-xl"
      />
      <a
        href="/"
        className="mt-8 rounded-lg bg-amber-400 px-8 py-4 font-semibold text-black"
      >
        Climb your own topic
      </a>
    </main>
  );
}
