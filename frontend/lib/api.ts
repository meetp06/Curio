const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type PublicRung = {
  tier_index: number;
  stem: string;
  options: string[];
};

export type AnswerResult = {
  correct: boolean;
  correct_index: number;
  explanation: string;
  next_rung: PublicRung | null;
  finished: boolean;
  depth: number;
};

export async function startRun(topic: string) {
  const response = await fetch(`${BASE}/runs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ topic }),
  });
  if (response.status === 422) {
    const { detail } = await response.json();
    throw new Error(detail);
  }
  if (!response.ok) throw new Error("Something went wrong. Try again.");
  return response.json() as Promise<{ run_id: string; rung: PublicRung }>;
}

export async function fetchRung(runId: string, tierIndex: number) {
  const response = await fetch(`${BASE}/runs/${runId}/rung/${tierIndex}`, {
    credentials: "include",
  });
  if (!response.ok) throw new Error("Something went wrong. Try again.");
  return response.json() as Promise<{ rung: PublicRung }>;
}

export async function submitAnswer(runId: string, tierIndex: number, chosen: number) {
  const response = await fetch(`${BASE}/runs/${runId}/answer`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ tier_index: tierIndex, chosen }),
  });
  if (!response.ok) throw new Error("Something went wrong. Try again.");
  return response.json() as Promise<AnswerResult>;
}
