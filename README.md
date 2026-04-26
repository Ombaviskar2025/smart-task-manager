# Smart Task Manager API  —  v2

A minimal FastAPI backend for managing tasks, with SQLite persistence and AI-powered priority suggestions.

---

## Setup

**Requirements:** Python 3.10+

```bash
# 1. Navigate to project folder
cd smart-task-manager

# 2. Create and activate virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the server
uvicorn main:app --reload
# OR:  python main.py
```

Server: `http://localhost:8000`  
Interactive docs (Swagger UI): `http://localhost:8000/docs`

SQLite database file `tasks.db` is created automatically on first run.

---

## API Endpoints

### `POST /tasks` — Create a task

```bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Fix production outage", "description": "Users cannot log in since 3am"}'
```

**Response `201`:**
```json
{
  "id": "a1b2c3d4-...",
  "title": "Fix production outage",
  "description": "Users cannot log in since 3am",
  "status": "pending",
  "priority": "high",
  "priority_reasoning": "Marked HIGH — high-urgency word(s) in title: production, outage."
}
```

---

### `GET /tasks` — List all tasks

```bash
curl http://localhost:8000/tasks

# Filter by status
curl "http://localhost:8000/tasks?status=pending"
curl "http://localhost:8000/tasks?status=completed"
```

---

### `PATCH /tasks/{id}` — Update task status

```bash
curl -X PATCH http://localhost:8000/tasks/<task-id> \
  -H "Content-Type: application/json" \
  -d '{"status": "completed"}'
```

---

### `DELETE /tasks/{id}` — Delete a task

```bash
curl -X DELETE http://localhost:8000/tasks/<task-id>
```

Returns `204 No Content` on success.

---

## Priority Logic (`ai_priority.py`)

No external ML model or API call — pure keyword heuristics that are fast, deterministic, and testable.

| Priority | How it's triggered |
|----------|--------------------|
| `high`   | High-urgency keywords: `urgent`, `critical`, `outage`, `crash`, `deadline`, `security`, `breach`, `blocker`, etc. |
| `medium` | Action/work keywords: `bug`, `fix`, `deploy`, `review`, `feature`, `test`, `migrate`, etc. |
| `low`    | No signals detected — routine task |

**Smarter than v1:**
- Title keywords score **2× higher** than the same word in a description
- **Negation detection**: "not urgent" or "no deadline" won't trigger high priority
- **Score accumulation**: multiple medium signals can tip a task to high
- **Deterministic**: ordered lists, not Python sets — same input always gives same output

---

## Project Structure

```
smart-task-manager/
├── main.py           # FastAPI app, routes, schemas, SQLite logic
├── ai_priority.py    # Priority suggestion engine
├── requirements.txt
├── README.md
└── DECISION_LOG.md
```

> `tasks.db` is auto-created at runtime — do not commit it to version control.
