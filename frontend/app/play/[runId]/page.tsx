"use client";

import { useRouter } from "next/navigation";
import { use, useEffect, useState } from "react";
import { fetchRung, submitAnswer, type PublicRung } from "@/lib/api";

export default function Play({ params }: { params: Promise<{ runId: string }> }) {
  const { runId } = use(params);
  const router = useRouter();
  const [rung, setRung] = useState<PublicRung | null>(null);
  const [revealed, setRevealed] = useState<number | null>(null);
  const [correctIndex, setCorrectIndex] = useState<number | null>(null);
  const [explanation, setExplanation] = useState<string | null>(null);

  useEffect(() => {
    fetchRung(runId, 1).then(({ rung }) => setRung(rung));
  }, [runId]);

  async function choose(index: number) {
    if (!rung || revealed !== null) return;
    setRevealed(index);
    const result = await submitAnswer(runId, rung.tier_index, index);
    setCorrectIndex(result.correct_index);
    setExplanation(result.explanation);

    setTimeout(() => {
      if (result.finished || !result.next_rung) {
        router.push(`/r/${runId}`);
        return;
      }
      setRung(result.next_rung);
      setRevealed(null);
      setCorrectIndex(null);
      setExplanation(null);
    }, 1600);
  }

  if (!rung) return null;

  return (
    <main className="flex min-h-screen flex-col px-6 py-10">
      <div className="text-amber-400">LEVEL {rung.tier_index}</div>
      <h2 className="mt-4 text-2xl">{rung.stem}</h2>
      <div className="mt-8 space-y-3">
        {rung.options.map((option, index) => {
          let tone = "bg-neutral-900";
          if (revealed !== null && index === correctIndex) tone = "bg-emerald-700";
          else if (revealed === index) tone = "bg-red-800";
          return (
            <button
              key={option}
              onClick={() => choose(index)}
              disabled={revealed !== null}
              className={`w-full rounded-lg px-4 py-4 text-left ${tone}`}
            >
              {option}
            </button>
          );
        })}
      </div>
      {explanation && <p className="mt-6 text-neutral-400">{explanation}</p>}
    </main>
  );
}
