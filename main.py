"""
Smart Task Manager API  –  v2
FastAPI + SQLite + AI priority suggestion (keyword heuristics).

Enhancements over v1
--------------------
- SQLite persistence (tasks survive server restarts)
- GET /tasks?status=pending  — optional status filter
- DELETE /tasks/{id}         — remove a task
- Blank-title guard (422 with clear message)
- Deterministic keyword matching (ordered list, not set iteration)
- Negation detection ("not urgent" won't score high)
"""

import sqlite3
import uuid
from contextlib import contextmanager
from enum import Enum
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from ai_priority import suggest_priority

# ── App ────────────────────────────────────────────────────────────────────────

app = FastAPI(title="Smart Task Manager", version="2.0.0")

DB_PATH = "tasks.db"

# ── Database helpers ───────────────────────────────────────────────────────────

def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id                 TEXT PRIMARY KEY,
                title              TEXT NOT NULL,
                description        TEXT,
                status             TEXT NOT NULL DEFAULT 'pending',
                priority           TEXT NOT NULL DEFAULT 'low',
                priority_reasoning TEXT NOT NULL
            )
        """)
        conn.commit()


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


@app.on_event("startup")
def startup() -> None:
    init_db()


# ── Schemas ────────────────────────────────────────────────────────────────────

class Status(str, Enum):
    pending   = "pending"
    completed = "completed"


class Priority(str, Enum):
    low    = "low"
    medium = "medium"
    high   = "high"


class TaskCreate(BaseModel):
    title:       str
    description: Optional[str] = None


class TaskResponse(BaseModel):
    id:                 str
    title:              str
    description:        Optional[str]
    status:             Status
    priority:           Priority
    priority_reasoning: str


class TaskUpdate(BaseModel):
    status: Status


# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.post("/tasks", response_model=TaskResponse, status_code=201)
def create_task(payload: TaskCreate):
    """Create a task. Priority is auto-suggested based on title + description."""
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=422, detail="Title must not be blank.")

    priority, reasoning = suggest_priority(title, payload.description or "")
    task_id = str(uuid.uuid4())

    with get_db() as conn:
        conn.execute(
            """INSERT INTO tasks (id, title, description, status, priority, priority_reasoning)
               VALUES (?, ?, ?, 'pending', ?, ?)""",
            (task_id, title, payload.description, priority, reasoning),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()

    return dict(row)


@app.get("/tasks", response_model=list[TaskResponse])
def list_tasks(
    status: Optional[Status] = Query(default=None, description="Filter by status: pending | completed")
):
    """List all tasks. Optionally filter with ?status=pending or ?status=completed."""
    with get_db() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM tasks WHERE status = ?", (status.value,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM tasks").fetchall()
    return [dict(r) for r in rows]


@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: str, payload: TaskUpdate):
    """Mark a task as pending or completed."""
    with get_db() as conn:
        if not conn.execute("SELECT 1 FROM tasks WHERE id = ?", (task_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Task not found.")
        conn.execute(
            "UPDATE tasks SET status = ? WHERE id = ?", (payload.status.value, task_id)
        )
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    return dict(row)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: str):
    """Delete a task permanently."""
    with get_db() as conn:
        if not conn.execute("SELECT 1 FROM tasks WHERE id = ?", (task_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Task not found.")
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()


# ── Dev runner ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
