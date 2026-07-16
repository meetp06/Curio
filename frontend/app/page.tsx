"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { startRun } from "@/lib/api";

export default function Home() {
  const router = useRouter();
  const [topic, setTopic] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function go(event: React.FormEvent) {
    event.preventDefault();
    if (!topic.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const { run_id } = await startRun(topic);
      router.push(`/play/${run_id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Try again.");
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-screen flex-col justify-center px-6">
      <h1 className="text-4xl font-bold">How deep can you go?</h1>
      <p className="mt-2 text-neutral-400">
        Name anything you&apos;re cramming. Climb until you miss.
      </p>
      <form onSubmit={go} className="mt-8">
        <input
          autoFocus
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          placeholder="DCF modeling"
          className="w-full rounded-lg bg-neutral-900 px-4 py-4 text-lg"
        />
        <button
          type="submit"
          disabled={busy || !topic.trim()}
          className="mt-4 w-full rounded-lg bg-amber-400 px-4 py-4 font-semibold text-black disabled:opacity-40"
        >
          {busy ? "Building your ladder…" : "Climb"}
        </button>
      </form>
      {error && <p className="mt-4 text-red-400">{error}</p>}
    </main>
  );
}
