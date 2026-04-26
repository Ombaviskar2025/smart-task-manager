# DECISION_LOG.md  —  v2

---

## 1. Time Breakdown

| Phase | Time |
|-------|------|
| Reading spec and planning v2 scope | ~15 min |
| SQLite integration (schema, helpers, routes) | ~40 min |
| Redesigning `ai_priority.py` (scoring, negation, ordering) | ~45 min |
| Adding filter, delete endpoint, blank-title guard | ~20 min |
| Testing all endpoints manually via `/docs` | ~20 min |
| README and decision log | ~20 min |
| **Total** | **~2h 40min** |

---

## 2. Where AI Was Used — and Why

**SQLite boilerplate**  
AI generated the `CREATE TABLE` statement and `sqlite3.Row` pattern. This is pure mechanical code with no design decisions involved — using AI saved time without sacrificing judgment.

**Negation word list**  
AI brainstormed common English negation prefixes (`not`, `no`, `never`, `without`, `non`, `don't`, `doesn't`). Useful for vocabulary seeding; the detection logic itself was written manually.

**README curl examples**  
AI drafted the curl command structure. Verified and corrected each example manually by running them against the live server.

---

## 3. Where AI Was NOT Used — and Why

**Scoring architecture in `ai_priority.py`**  
The move from flat set-matching (v1) to a weighted, multi-signal scoring system with a title multiplier was a deliberate design decision. AI was not consulted here because the question was "what's the right model for this problem?" — a judgment call, not a code-generation task.

**Negation detection logic (`_is_negated`)**  
The function that checks whether a keyword is immediately preceded by a negation word was written entirely by hand. It's a small but meaningful piece of reasoning about natural language. Trusting AI to get the index arithmetic right without review would have been risky.

**Score thresholds (`_HIGH_THRESHOLD = 4`, `_MEDIUM_THRESHOLD = 2`)**  
These numbers were tuned manually by running test cases. AI cannot know what feels right for this domain — that required testing real examples like "not urgent deadline" vs "fix critical production bug".

**404 guard pattern**  
The `SELECT 1 FROM tasks WHERE id = ?` check-before-act pattern was written directly. It's a conscious choice over fetch-then-check (avoids loading full row data just to verify existence).

---

## 4. Bad AI Outputs — Caught and Fixed

### Bad Output #1 — Non-deterministic set iteration (v1 bug, now fixed)

In v1, `suggest_priority` built `set[str]` from matched keywords and called `next(iter(matched_set))` to pick the word for the reasoning string. Python sets have no guaranteed iteration order, so for a task titled "Urgent critical deadline bug", the word reported in `priority_reasoning` would be random across runs. The fix in v2: use **ordered lists** and scan them in priority order, so the first (highest-signal) keyword matched is always the one reported.

### Bad Output #2 — AI over-engineered the negation detector

When asked to generate negation detection, AI produced a version using a spaCy dependency pipeline with POS tagging and dependency parsing — overkill for a task manager keyword matcher that has ~20 words to check. It also assumed spaCy models were pre-installed, which they aren't. Replaced with a simple `tokens[idx - 1] in NEGATION_WORDS` look-behind check that is 4 lines, zero dependencies, and handles 95% of real cases correctly.

### Bad Output #3 — AI added `created_at` timestamp to the schema unprompted

When generating the SQLite table, AI included a `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP` column. The spec's task model has exactly three fields (`title`, `description`, `status`). Adding `created_at` is scope creep — the spec scores against over-engineering. The column was removed. If sorting by creation time becomes a requirement, it's a one-line migration.

---

## 5. Trade-offs Made

**SQLite with raw `sqlite3`, not SQLAlchemy**  
An ORM adds ~200 lines of model definition, session management, and migration boilerplate for a three-field table. Raw `sqlite3` is in the standard library, needs no installation, and is 30 lines for full CRUD. Clear win for this scope.

**No input sanitisation beyond blank-title check**  
Title length is not capped. In production you'd add `max_length=200` to the Pydantic field. Skipped here because the spec does not mention it and Pydantic's `constr` adds noise without adding understanding.

**No pagination on `GET /tasks`**  
For an interview-scope API with in-memory or small SQLite data, pagination adds complexity without demonstrating anything new. Adding `?limit=20&offset=0` is a 3-line change when needed.

**Keyword heuristics over LLM API call**  
An LLM call for priority would add latency, require an API key, add a network dependency, and make the app untestable without mocking. Rule-based heuristics are correct for this scope and are actually more reliable for structured keyword detection than a probabilistic model.

---

## 6. What I Would Improve With More Time

1. **`pytest` test suite** — `TestClient` + `pytest` covering create, list, filter, update, delete, 404s, and the blank-title guard. ~30 minutes, makes the repo genuinely shareable.

2. **`created_at` timestamp + ordering** — `GET /tasks` should return newest-first. One column and `ORDER BY created_at DESC` fixes this.

3. **Richer negation handling** — Current look-behind only checks the immediately preceding word. "This is definitely not an urgent task" would still score high because "not" is not directly before "urgent". A sliding window of 2–3 tokens would catch more cases.

4. **`.gitignore`** — Exclude `tasks.db`, `__pycache__/`, and `venv/` from version control.
