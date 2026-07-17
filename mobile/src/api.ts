// Curio API client for the mobile app. Talks to the FastAPI backend built in
// this repo (backend/curio/api.py). Five endpoints, no auth screen — identity
// is an anonymous player_id cookie the server sets on the first POST /runs.
//
// React Native's fetch persists cookies via the native networking layer
// (NSURLSession on iOS, OkHttp on Android), so the cookie round-trips without
// the browser's `credentials: "include"`. No cookie code needed here.

// Dev: the backend runs on your machine at :8000. A simulator can reach it via
// localhost; a physical device must use your machine's LAN IP. Override with
// EXPO_PUBLIC_API_URL in an .env or app config.
export const API_BASE =
  process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';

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

export type Standing = {
  kind: 'percentile' | 'first_climber';
  value: number | null;
};

export type RunResult = {
  topic: string;
  depth: number;
  score: number;
  tier_count: number;
  standing: Standing;
};

async function jsonOrThrow(res: Response) {
  if (res.status === 422) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? 'Try rephrasing the topic.');
  }
  if (!res.ok) throw new Error('Something went wrong. Try again.');
  return res.json();
}

export async function startRun(
  topic: string,
): Promise<{ run_id: string; rung: PublicRung }> {
  const res = await fetch(`${API_BASE}/runs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ topic }),
  });
  return jsonOrThrow(res);
}

export async function fetchRung(
  runId: string,
  tierIndex: number,
): Promise<{ rung: PublicRung }> {
  const res = await fetch(`${API_BASE}/runs/${runId}/rung/${tierIndex}`);
  return jsonOrThrow(res);
}

export async function submitAnswer(
  runId: string,
  tierIndex: number,
  chosen: number,
): Promise<AnswerResult> {
  const res = await fetch(`${API_BASE}/runs/${runId}/answer`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ tier_index: tierIndex, chosen }),
  });
  return jsonOrThrow(res);
}

export async function fetchResult(runId: string): Promise<RunResult> {
  const res = await fetch(`${API_BASE}/runs/${runId}`);
  return jsonOrThrow(res);
}

export function cardUrl(runId: string): string {
  return `${API_BASE}/runs/${runId}/card.png`;
}
