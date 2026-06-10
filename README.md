# 📚 StudyBuddy — AI Study Planner

A full-stack AI-powered study planner with real Claude AI chat, persistent login, and multi-page frontend.

---

## 📁 File Structure

```
study-planner/
│
├── backend/                   ← Python Flask API
│   ├── database.py            FILE 1  — SQLite setup & query helpers
│   ├── auth.py                FILE 2  — Register / Login / Re-login / Logout
│   ├── plans.py               FILE 3  — Study plans, tasks, sessions, stats
│   ├── ai_chat.py             FILE 4  — Real Claude AI chat via Anthropic SDK
│   ├── app.py                 FILE 5  — Flask entry point (run this!)
│   └── requirements.txt       FILE 6  — Python dependencies
│
└── frontend/                  ← Pure HTML/CSS/JS (no framework)
    ├── api.js                 FILE 7  — Shared API client + auth_id management
    ├── login.html             FILE 8  — Login & Register page
    ├── dashboard.html         FILE 9  — Dashboard with stats overview
    ├── plans.html             FILE 10 — Study Plans + Tasks manager
    ├── ai_chat.html           FILE 11 — Live AI tutor chat (Claude-powered)
    ├── sessions.html          FILE 12 — Log & view study sessions
    └── profile.html           FILE 13 — User profile and account info
```

---

## 🚀 Setup & Run

### 1. Backend (Python)

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Set your API key (get one at https://console.anthropic.com)
export ANTHROPIC_API_KEY="sk-ant-..."
export JWT_SECRET_KEY="any-long-random-string"

# Start the server
python app.py
# → Running on http://localhost:5000
```

### 2. Frontend (HTML)

Open `frontend/login.html` directly in your browser, OR serve with a simple server:

```bash
cd frontend
python -m http.server 8080
# → Open http://localhost:8080/login.html
```

---

## 🔐 How Persistent Login Works

1. **Register or Login** → server creates a random `auth_token` (UUID) stored in the DB
2. **Browser** saves this token in `localStorage` as `auth_id`
3. **On every page load**, `api.js` calls `POST /api/auth/validate` with the stored `auth_id`
4. If valid → fresh JWT issued → **user is silently logged in** — no password needed
5. **Logout** clears the auth_token in the DB, so validate fails next visit

---

## 🤖 AI Chat

The AI chat page uses the real **Claude API** (claude-sonnet-4-20250514):
- Full conversation history is saved in SQLite per user
- Each new message sends the full history to Claude for context
- Claude is prompted as "StudyBuddy" — a warm, practical study tutor
- Handles concepts, study plans, quizzes, motivation, and more

---

## 📡 API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Login with credentials |
| POST | `/api/auth/validate` | Silent re-login with auth_id |
| POST | `/api/auth/logout` | Clear auth token |
| GET  | `/api/auth/me` | Current user info |
| GET  | `/api/plans` | List study plans |
| POST | `/api/plans` | Create plan |
| GET  | `/api/plans/:id` | Get plan + tasks |
| PUT  | `/api/plans/:id` | Update plan |
| DELETE | `/api/plans/:id` | Delete plan |
| POST | `/api/plans/:id/tasks` | Add task |
| PUT  | `/api/tasks/:id` | Update task |
| DELETE | `/api/tasks/:id` | Delete task |
| GET  | `/api/sessions` | List sessions |
| POST | `/api/sessions` | Log session |
| GET  | `/api/stats` | Dashboard stats |
| GET  | `/api/ai/history` | AI chat history |
| POST | `/api/ai/chat` | Send AI message |
| POST | `/api/ai/clear` | Clear AI history |
