# LevelUp — Gamified Focus Tracker

A single-file productivity app that turns focus sessions into an RPG. Log sessions, earn XP, level up, maintain streaks, and compete with friends — all with psychology-backed mechanics like combo bonuses, streak shields, and variable-ratio comeback rewards.

---

## Features

- **Focus timer** — 25/45/60/90 min sessions with wall-clock accuracy (stays correct when tab is in background)
- **XP & leveling** — time-based XP scaled by a focus score multiplier (score 1–10)
- **Streaks** — daily streak tracking with panic warnings as midnight approaches
- **Streak shields** — earned every 7-day milestone (max 2), each absorbs one missed day
- **Combo bonus** — start your next session within 90 min of the last for +30–50% XP
- **Comeback bonus** — variable-ratio (42% roll) XP boost after breaking a streak
- **Daily challenges** — 3 randomly seeded challenges per day, reset at midnight
- **Task pool** — add tasks with deadlines, statuses, and age-based color coding; roll a random one to fight next
- **Subtasks** — inline editable checklist during a session
- **Achievements** — 15 unlockable badges
- **Multi-user** — each user has an isolated workspace via API key auth
- **Cross-device sync** — push/pull state to backend; session survives page reload
- **Offline mode** — full functionality with localStorage when no backend is connected

---

## Stack

- **Frontend**: Vanilla JS + HTML/CSS — single `index.html`, no build step
- **Backend**: Python / Flask + SQLite
- **Auth**: Bearer token (random 32-byte key per user)
- **Hosting**: PythonAnywhere (or any server that runs Python)

---

## Quick Start (local)

```bash
pip install flask flask-cors
python server.py
# open index.html in browser, go to Profile → paste http://localhost:5000 → Connect
```

---

## Deploy (PythonAnywhere)

1. Upload `index.html` and `server.py` to your PA file area
2. Set env var `LEVELUP_KEY=your-owner-password` in the WSGI config
3. Reload the web app
4. Your app is live at `https://yourusername.pythonanywhere.com`

To create API keys for friends:

```bash
curl -X POST https://yourapp.pythonanywhere.com/admin/keys \
  -H "Authorization: Bearer your-owner-password" \
  -H "Content-Type: application/json" \
  -d '{"name":"Friend Name"}'
```

---

## API

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/login` | — | Validate a key, get user name |
| GET | `/sync` | key | Pull full state blob |
| POST | `/sync` | key | Push full state blob |
| GET | `/sessions` | key | Get session history |
| POST | `/sessions` | key | Log a single session |
| GET | `/stats` | key | Aggregate stats |
| GET | `/admin/keys` | owner | List all keys |
| POST | `/admin/keys` | owner | Create a new key |
| DELETE | `/admin/keys/:key` | owner | Delete a key |

---

## Files

```
index.html        ← entire frontend app (open directly or serve via Flask)
server.py         ← Flask backend with SQLite
requirements.txt  ← flask, flask-cors
SETUP.md          ← setup & deploy guide
```

---

## Psychology mechanics

- **Variable ratio combo** — combo window expires after 90 min, incentivizing consistent pacing
- **Streak shields** — loss aversion softener; you can miss one day without losing progress
- **Comeback roulette** — 42% chance per session (within 3-session window after streak break) for ×1.5–2× XP; unpredictable reward is more motivating than guaranteed one
- **Score multiplier formula** — `XP = (time_xp + subtask_bonus) × (0.19 + score × 0.131)` so low scores still give something, but high scores feel significantly rewarding
