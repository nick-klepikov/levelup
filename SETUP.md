# LevelUp — Setup Guide

## Local (fastest, same machine)

```bash
# 1. Install deps
pip install flask flask-cors

# 2. Start backend
python server.py
# → running on http://localhost:5000

# 3. Open frontend
open index.html   # or just double-click it
```

In the app: Profile tab → paste `http://localhost:5000` → Connect.

---

## Deploy on a server (access from any device)

### Option A: fly.io (free tier, zero config)

```bash
# Install flyctl: https://fly.io/docs/hands-on/install-flyctl/
fly launch          # follow prompts, pick free plan
fly deploy
```

Your app gets a URL like `https://levelup-nikita.fly.dev`.
Use that URL in the app's backend field.

### Option B: Your own Linux server / VPS

```bash
# On the server:
pip install flask flask-cors gunicorn
gunicorn -w 2 -b 0.0.0.0:5000 server:app

# Keep it running with systemd or screen:
screen -S levelup
gunicorn -w 2 -b 0.0.0.0:5000 server:app
# Ctrl+A D to detach
```

### Option C: Raspberry Pi on your home network

Same as Option B. Use your Pi's local IP (e.g. `http://192.168.1.42:5000`).
Works on any device on your home WiFi.

---

## File structure

```
levelup/
  index.html      ← the full app (open this in browser)
  server.py       ← Flask backend
  requirements.txt
  levelup.db      ← created automatically on first run
```

## Data flow

- Without backend: everything saved in browser localStorage (per-device)
- With backend: Profile → Connect → Push/Pull to sync across devices
- Each session is also auto-pushed to the server as you log it

## API endpoints (if you want to extend it)

| Method | Path        | Description            |
|--------|-------------|------------------------|
| GET    | /ping       | Health check           |
| POST   | /sessions   | Log a single session   |
| GET    | /sessions   | Get all sessions       |
| GET    | /sync       | Pull full state        |
| POST   | /sync       | Push full state        |
| GET    | /stats      | Aggregate stats        |
