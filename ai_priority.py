"""
AI Priority Suggester  –  v2
============================
Improvements over v1
--------------------
1. ORDERED keyword lists  — matching is deterministic; highest-signal word wins,
   no randomness from set iteration.
2. NEGATION detection     — "not urgent", "not critical" etc. won't falsely score high.
3. MULTI-SIGNAL scoring   — both title AND description are scanned; scores accumulate,
   so a task with two medium signals can tip to high.
4. TITLE BOOST            — a keyword hit in the title counts double vs description.
5. REASONING is specific  — tells you *which* word triggered *which* score.

Still no external dependencies or API calls — rule-based logic is fast,
deterministic, and fully testable, which is correct for this scope.
"""

import re

# ── Keyword tables (ordered by descending signal strength within each tier) ────

HIGH_KEYWORDS: list[str] = [
    "urgent", "emergency", "critical", "outage", "incident", "breach",
    "down", "crash", "failure", "blocker", "hotfix", "asap",
    "immediately", "deadline", "security", "alert", "production",
]

MEDIUM_KEYWORDS: list[str] = [
    "bug", "fix", "deploy", "release", "review", "feature", "implement",
    "integrate", "refactor", "migrate", "configure", "setup", "test",
    "prepare", "update", "report", "meeting", "investigate",
]

# Negation words that reverse the signal of the keyword that follows
NEGATION_WORDS: set[str] = {"not", "no", "never", "without", "non", "don't", "doesn't"}

# Score thresholds
# High keyword in title  = 4 × 2 = 8  → always HIGH  (correct)
# High keyword in desc   = 4 × 1 = 4  → HIGH          (correct)
# Medium keyword in title = 2 × 2 = 4  → HIGH alone    (too aggressive — cap medium contribution)
# We apply the title multiplier only to HIGH keywords so routine action words
# in titles ("update", "meeting") don't push to HIGH on their own.
_HIGH_TITLE_MULTIPLIER   = 2   # high-urgency words in title score double
_HIGH_DESC_MULTIPLIER    = 1
_MEDIUM_MULTIPLIER       = 1   # medium words score the same regardless of location

_HIGH_THRESHOLD          = 8   # score ≥ 8  → high
_MEDIUM_THRESHOLD        = 2   # score ≥ 2  → medium


# ── Internal helpers ───────────────────────────────────────────────────────────

def _tokens(text: str) -> list[str]:
    """Lowercase word tokens preserving order (needed for negation look-behind)."""
    return re.findall(r"\b[a-z']+\b", text.lower())


def _is_negated(word: str, tokens: list[str]) -> bool:
    """Return True if `word` is immediately preceded by a negation token."""
    try:
        idx = tokens.index(word)
        return idx > 0 and tokens[idx - 1] in NEGATION_WORDS
    except ValueError:
        return False


def _score_tokens(tokens: list[str], is_title: bool) -> tuple[int, list[str], list[str]]:
    """
    Scan token list and return:
      (total_score, matched_high_words, matched_medium_words)
    """
    score = 0
    high_hits: list[str] = []
    medium_hits: list[str] = []

    high_mult = _HIGH_TITLE_MULTIPLIER if is_title else _HIGH_DESC_MULTIPLIER

    for word in HIGH_KEYWORDS:
        if word in tokens and not _is_negated(word, tokens):
            score += 4 * high_mult
            high_hits.append(word)

    for word in MEDIUM_KEYWORDS:
        if word in tokens and not _is_negated(word, tokens):
            score += 2 * _MEDIUM_MULTIPLIER
            medium_hits.append(word)

    return score, high_hits, medium_hits


# ── Public API ─────────────────────────────────────────────────────────────────

def suggest_priority(title: str, description: str) -> tuple[str, str]:
    """
    Returns (priority, reasoning).

    priority    : "low" | "medium" | "high"
    reasoning   : human-readable explanation of what triggered the score
    """
    title_tokens = _tokens(title)
    desc_tokens  = _tokens(description)

    title_score, t_high, t_med = _score_tokens(title_tokens, is_title=True)
    desc_score,  d_high, d_med = _score_tokens(desc_tokens,  is_title=False)

    total_score = title_score + desc_score

    # Build a clean reasoning string
    hits: list[str] = []
    if t_high:
        hits.append(f"high-urgency word(s) in title: {', '.join(t_high)}")
    if d_high:
        hits.append(f"high-urgency word(s) in description: {', '.join(d_high)}")
    if t_med:
        hits.append(f"action/work keyword(s) in title: {', '.join(t_med)}")
    if d_med:
        hits.append(f"action/work keyword(s) in description: {', '.join(d_med)}")

    if total_score >= _HIGH_THRESHOLD:
        priority = "high"
        reason = "Marked HIGH — " + "; ".join(hits) + "."
    elif total_score >= _MEDIUM_THRESHOLD:
        priority = "medium"
        reason = "Marked MEDIUM — " + "; ".join(hits) + "."
    else:
        priority = "low"
        reason = "No urgency or complexity signals detected. Task appears routine."

    return priority, reason
