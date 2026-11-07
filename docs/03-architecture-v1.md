# Architecture v1 — proposal (PWA first)

Status: **proposal for discussion**, not a decision. Only one thing is decided: we ship a **PWA
(mobile-first web app) first**, and move to native Android/iOS later. Everything else below is a
recommendation with the reasoning, so you can overrule it. Nothing here has been built yet; the
current prototype (`engine/`, `app/`) is a learning vehicle, not this architecture.

## 1. Principles

1. **Personalisation is the moat.** The per-student event log and the reviewed question maps are the
   valuable assets. Protect their structure; everything else is replaceable.
2. **Deterministic core, AI at the edges.** The AI labels and words things; code scores and decides.
   Same labels in, same scores out. This keeps results debuggable and cost predictable.
3. **Cost per session is a first-class metric.** Every AI call is logged with tokens and latency
   from day one. Pricing the product depends on this number.
4. **Boring technology.** One backend, one database. No microservices, no vector database, no
   Kubernetes until real load demands them.
5. **Exam-agnostic engine, exam-specific content.** UPSC today, other subjective exams later: the
   engine takes a "question map" and a student history; it does not know what UPSC is.

## 2. Shape of the system

```
 Phone browser / installed PWA
        |  HTTPS (JSON)
        v
 API server (FastAPI)  ---- auth, sessions, practice loop, profile
        |        \
        |         \--> Engine (pure Python library: maps, scoring, hints, profile logic)
        |                      |
        |                      v
        |               LLM gateway --> model provider(s)   (calls logged: tokens, latency, cost)
        v
 Postgres: users, notes, sessions, attempts, evidence_events, llm_calls, maps (versioned)
        ^
        |
 Content tools: map authoring + review (admin only)
```

The `engine/` package already works this way: it knows nothing about HTTP. That is the part that
carries over almost unchanged.

## 3. Recommended stack, and why

| Layer | Recommendation | Why | Alternative |
|---|---|---|---|
| Backend | **Python + FastAPI** | Engine is already Python; strongest AI ecosystem; async; auto API docs | Node/TypeScript if you want one language end to end |
| Database | **Postgres** (managed) | Event log + relational data; JSON columns for analysis output; low lock-in | Keep SQLite only for local dev |
| Frontend | **React + TypeScript + Vite**, installable PWA | Huge ecosystem; one codebase; PWA plugin handles manifest and service worker | Svelte (smaller, less hiring pool) |
| Native later | **Capacitor** wrapping the same web app | Gives Play Store / App Store builds without a rewrite; native plugins for push and camera when needed | React Native / Flutter (better native feel, but a rewrite) |
| Auth | Start with **Google sign-in**; add **phone OTP** when needed | OTP is what many Indian users expect, but each SMS costs money | Email magic link |
| Hosting | One managed container host, **India region** | Latency and data residency; simple | Cloud VM |
| LLM access | Own **gateway module** with a provider interface | Swap or mix models per task to control cost; one place for logging, retries, caching | Call the SDK directly (faster now, harder to change) |

The Capacitor path is what makes "PWA now, store apps later" cheap: the PWA is not throwaway.

## 4. Decisions that are expensive to reverse (decide these early)

1. **Platform path:** PWA now, Capacitor-wrapped store apps later. *(Platform decided; wrapper is a recommendation.)*
2. **Identity model:** a student is one account across exams. Practice data hangs off the account, not off an exam.
3. **Event-log-first data model:** profile state is derived from an append-only event log, never stored as a mutable score. This already exists in the prototype and should be kept.
4. **Concept ids shared across questions:** the same concept in two maps uses the same id, so practice on either updates the same node. Needs naming discipline from the authors.
5. **Map versioning:** every attempt records which map version and prompt version it was scored with, so old attempts can be re-scored when a map is fixed.
6. **LLM gateway and golden set:** all model calls go through one module, and a labelled "golden" set runs on every prompt or model change to catch quality regressions and find the cheapest model that is accurate enough.

## 5. Content pipeline (your real bottleneck)

- Maps are authored in a structured format (YAML today), reviewed by a human, and each fact is marked
  `verified` or not. Unverified facts are shown as such to students.
- Needed soon: an **admin review screen** (approve, edit, flag), because content throughput limits growth more than code does.
- Copyright: no coaching material copied into maps; maps are written in our own words. Keep source PDFs out of the repo.

## 6. Student data and compliance

- Student writing, notes and history are personal data. Store in an India region, ask for consent in plain language, allow export and deletion.
- India's data-protection law (DPDP Act, 2023) applies to this. **Get a legal review before launch.** This note is not legal advice.
- Do not send student data to model providers beyond what a call needs, and check each provider's data-retention terms before launch.

## 7. Handwriting input (later, and risky)

Flow: photo -> OCR -> student confirms the text -> normal loop. Handwriting accuracy on real
aspirant notes is uncertain and must be tested with real samples before we promise it. The
"student confirms the text" step is mandatory so OCR errors never get scored as the student's thinking.

## 8. PWA specifics to plan for

- Installable (manifest, icons, HTTPS) and a service worker that caches the app shell.
- Timers must survive the screen locking: compute elapsed time from timestamps, never from counting ticks.
- **Draft autosave** locally while typing, so a dropped connection or a phone call doesn't lose a brainstorm.
- Web push for reminders: works on Android; on iPhone only after the app is added to the home screen. Treat reminders as a risk to test early.
- Design the screens for one hand on a phone first; desktop is secondary.

## 9. What carries over from the prototype

| Keep | Rewrite |
|---|---|
| `engine/` (maps, scoring, hints, profile logic) | `app/` server and UI |
| Prompts, golden set, tests | Storage layer (SQLite -> Postgres) |
| Event-log idea, LLM call logging | Auth (none today) |

## 10. Suggested phases

1. **Validate (now):** test the prototype in live mode yourself; check label quality and whether attempt 2 improves. Fix the engine.
2. **PWA v0:** FastAPI + Postgres + React PWA, Google login, one topic, 20-30 maps, 10-20 real testers.
3. **Content tooling + calibration:** admin review screen; recalibrate score thresholds on real attempts.
4. **Habit features:** reminders, spaced repetition, progress views.
5. **Store apps and handwriting:** Capacitor builds; OCR after testing on real handwriting.
6. **Second exam:** only after UPSC shows score improvement.

## 11. Open questions for you

1. Login: Google first, or do you want phone OTP from the start?
2. Is the UI Hindi-medium capable from v1, or English first? This affects fonts, layout and prompts early.
3. Who writes and reviews maps? You alone, hired reviewers, or a mix? It decides how much admin tooling we need.
4. Are you comfortable with Python + React + TypeScript as the long-term team stack?
