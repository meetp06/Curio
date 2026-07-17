# Curio — Project Handoff

> Read this first in a new chat. It captures the full state so you don't need the old conversation.
> Last updated: 2026-07-17. Branch: `stage-1`.

## What Curio is

An AI-native learning game. Type any exam/interview topic → get a **15-tier escalating
ladder** of multiple-choice questions that get harder each rung → climb until you miss →
your score is how deep you got → share a "brain card." Wedge: exam/interview cramming.
Runs **free on Groq** (`openai/gpt-oss-120b`); switch to Claude with one env var.

## Repo layout

```
Curio/
  backend/              FastAPI + Python. The generation engine + game logic. DONE (Stage 1).
    curio/              planner, materializer, library (Qdrant cache), run, buffer, runner,
                        card, api, providers (Groq/Anthropic), config, db (Postgres)
    tests/              71 tests, all green
    evals/              seed topics + generate + hand-grade harness (the quality gate)
    .venv/              python env
  mobile/               Expo / React Native app (SDK 57). The UI. Core loop wired to API.
    App.tsx             font loading -> Navigation
    src/Navigation.tsx  bottom tabs (Home/Create/Duels/Profile) + stack
    src/screens/        12 screens (3 real, 9 Stage-2 mock)
    src/theme.ts        bushido-paper design tokens
    src/api.ts          the 5 API calls
    src/ui.tsx          shared paper components
    src/mock.ts         placeholder data for Stage-2 screens
  stitch_curio_generative_learning_game/   original Stitch HTML mockups (reference)
  docs/superpowers/     spec + implementation plan
  .env                  GROQ_API_KEY etc (gitignored — see below)
  .env.example          template
  Makefile              make eval / make test / make run
  HANDOFF.md            this file
```

## Current status

- **Backend: complete and tested.** 71 tests pass. Generation verified live on Groq —
  cold start (plan + first rung) ~2.4s, well under the 30-second bar.
- **Mobile: full screen set built, typechecks clean, NOT yet run on a device.**
- **Eval gate: not yet honestly graded.** One real grading pass still needed (see below).

## The core mechanic (what the backend actually does)

- 15 tiers, ascending difficulty. Score = depth reached. Climb ends on first wrong answer.
- Every question: exactly 4 options, one correct.
- **Answer key is never sent before answering** — options arrive without `correct_index`;
  it only comes back in the answer response. (Anti-cheat, enforced.)
- **No fabricated percentile** — under 20 climbs on a topic the card says "First climber on
  this topic"; at 20+ it shows a real "Beat X% of climbers."
- Refused topic → honest 422 message, never a fake lesson.
- Identity is an anonymous cookie the server sets. No login.

## The API contract (5 endpoints, backend on :8000)

```
POST /runs                    {topic}                  -> {run_id, rung:{tier_index, stem, options[]}}   (sets player_id cookie; 422 if refused)
GET  /runs/{id}/rung/{n}      -                        -> {rung:{tier_index, stem, options[]}}
POST /runs/{id}/answer        {tier_index, chosen}     -> {correct, correct_index, explanation, next_rung|null, finished, depth}
GET  /runs/{id}              -                         -> {topic, depth, score, tier_count, standing:{kind, value}}
GET  /runs/{id}/card.png     -                         -> PNG 1080x1350 (the brain card)
```
`standing.kind` = "percentile" | "first_climber". Send cookies so identity round-trips
(RN fetch does this automatically via the native networking layer).

## Screens in the mobile app

**Real — wired to the API (works):**
- Prompt (Create tab) → Play (MCQ ladder: LEVEL, 4 options, tap→reveal green/red, explanation) → Result (brain card + native share)

**Stage-2 mock — faithful bushido-paper UI, placeholder data, NO backend yet:**
- Onboarding, Home/dashboard, Duels, Leaderboard, Community feed, Profile, Avatar Studio,
  Achievement Unlocked, Notification settings. Each carries a "Stage 2 preview" tag.

## HOW TO RUN ON ANDROID

You need the backend running AND reachable from the phone/emulator.

### 1. Start the backend (bind to 0.0.0.0 so the device can reach it)
```
cd /Users/meet/Downloads/Curio
docker compose up -d                         # Postgres + Qdrant (needs Docker Desktop running)
cd backend
set -a && . ../.env && set +a                # loads GROQ_API_KEY
export DATABASE_URL='postgresql://curio:curio@localhost:5432/curio'
export QDRANT_URL='http://localhost:6333'
.venv/bin/uvicorn curio.api:app --port 8000 --host 0.0.0.0
```

### 2. Start the app, pointing it at the backend
The API URL depends on HOW you run Android:

- **Physical Android phone (Expo Go, same Wi-Fi):** use your Mac's LAN IP.
  ```
  cd /Users/meet/Downloads/Curio/mobile
  EXPO_PUBLIC_API_URL='http://10.0.0.104:8000' npx expo start
  ```
  Install "Expo Go" from the Play Store, scan the QR. (Re-check the LAN IP with
  `ipconfig getifaddr en0` — it was 10.0.0.104 but can change.)

- **Android emulator (Android Studio):** the emulator reaches the host via `10.0.2.2`.
  ```
  cd /Users/meet/Downloads/Curio/mobile
  EXPO_PUBLIC_API_URL='http://10.0.2.2:8000' npx expo start
  ```
  Then press `a` in the Expo terminal to open on the emulator.

### 3. Play
Onboarding → Begin → Home. Tap the **Create** tab, type a topic (e.g. "DCF modeling"),
Climb. That path hits the real backend. The other tabs are mock previews.

## Config / providers / env

`.env` at repo root (gitignored). Copy from `.env.example`. Keys:
- `LLM_PROVIDER` = `groq` (default, free) or `anthropic` (paid, higher quality)
- `GROQ_API_KEY` = free key from console.groq.com  (REQUIRED for groq)
- `ANTHROPIC_API_KEY` = only if LLM_PROVIDER=anthropic
- `DATABASE_URL`, `QDRANT_URL` = only for the full app (not the eval)
- `GROQ_MAX_TOKENS` (default 6000), `GROQ_REASONING_EFFORT` (default "low") — free-tier tuning

Switch to Claude anytime: `LLM_PROVIDER=anthropic` + `ANTHROPIC_API_KEY`. No code change.

## The eval gate (still owed — the one real open task)

The quality question: does gpt-oss-120b build genuinely good, correctly-ordered ladders?
Run it (free on Groq):
```
cd /Users/meet/Downloads/Curio/backend
set -a && . ../.env && set +a
.venv/bin/python -m evals.run_eval      # generates ladders (EVAL_MAX_TOPICS=5 for a fast sample)
.venv/bin/python -m evals.grade         # YOU grade: correct? each tier harder than the last?
```
Gate: **monotonic >= 85% AND correct >= 95%.** Grade honestly (random clicking is worthless).
Prior sample looked strong by eye; WACC's parallel-listing weakness was fixed in the planner
prompt. If it fails, iterate `backend/curio/planner.py` (ordering) or `materializer.py`
(correctness) — not the app.

## Known gotchas (bit us before)

- **npm cache is broken on this machine** (`EACCES` in `~/.npm`). Any install must use a
  clean cache dir: `npm_config_cache=/private/tmp/curio-npm-cache npm install`. Plain
  `npm install` / `npx expo install` FAIL SILENTLY (exit 0, install nothing).
- **The brain card is still dark/amber**, not bushido-paper. On the light result screen it
  looks like a dark postcard. Re-theming `backend/curio/card.py` is a clean follow-up.
- **Mock screens are UI-only** — tapping a duel option / leaderboard row does nothing. They
  need the Stage-2 backend (accounts, XP, duels, social) which does not exist.
- **App verified by `npx tsc --noEmit`, not on a device.** First real run may surface a
  Metro or native error — normal, fix as they appear.
- **Write code against installed package APIs, not memory.** This project shipped 3 bugs
  from stale-API-from-memory (qdrant `.search()`, Next.js `params`, Stitch font URLs).
  Verify signatures against `node_modules` / installed version before writing.

## Verify commands

```
cd backend && .venv/bin/pytest -q          # 71 passed, 3 skipped
cd mobile && npx tsc --noEmit              # clean
```

## Natural next steps

1. Run on Android, play a real climb, fix whatever breaks.
2. Re-theme the brain card (`backend/curio/card.py`) to bushido paper.
3. Grade the eval honestly to confirm the free model clears the bar.
4. Design a Stage-2 backend for ONE feature — duels is highest-leverage (the PDF's growth loop).
