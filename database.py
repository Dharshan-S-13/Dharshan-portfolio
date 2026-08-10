"""
database.py — Supabase PostgreSQL backend for EduCode AI Tutor.

All credentials are read from environment variables (via config.py / .env).
NO credentials are hardcoded here.
"""

from supabase import create_client, Client
import config

# ----------------------------------------------------------------
# Supabase client singleton
# ----------------------------------------------------------------
_supabase_client: Client | None = None


def get_supabase_client() -> Client:
    """
    Returns a cached Supabase client instance.
    Credentials are sourced exclusively from environment variables.
    """
    global _supabase_client
    if _supabase_client is None:
        if not config.SUPABASE_URL or not config.SUPABASE_KEY:
            raise EnvironmentError(
                "Supabase credentials missing. "
                "Set SUPABASE_URL and SUPABASE_KEY in your .env file."
            )
        _supabase_client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
    return _supabase_client


# ----------------------------------------------------------------
# Submissions / Code Analysis History
# ----------------------------------------------------------------

def add_submission(
    code: str,
    language: str,
    error_type: str | None = None,
    error_message: str | None = None,
    line_number: int | None = None,
    concept_tag: str | None = None,
    explanation: str | None = None,
    corrected_code: str | None = None,
    is_solved: int = 0,
) -> str | None:
    """
    Inserts a new code submission into code_analysis_history.
    Returns the newly created row id, or None on failure.
    """
    client = get_supabase_client()
    payload = {
        "code": code,
        "language": language,
        "error_type": error_type,
        "error_message": error_message,
        "error_line": line_number,
        "explanation": explanation,
        "suggested_fix": corrected_code,
        "learning_topic": concept_tag,
        "solved": bool(is_solved),
        "attempts": 1,
    }
    response = client.table("code_analysis_history").insert(payload).execute()
    rows = response.data
    if rows:
        return rows[0]["id"]
    return None


def get_submission(submission_id) -> dict | None:
    """
    Fetches a single submission by id from code_analysis_history.
    Returns a dict or None if not found.
    """
    client = get_supabase_client()
    response = (
        client.table("code_analysis_history")
        .select("*")
        .eq("id", submission_id)
        .limit(1)
        .execute()
    )
    rows = response.data
    if rows:
        row = rows[0]
        # Normalise field names to match what app.py expects
        return {
            "id":            row["id"],
            "code":          row["code"],
            "language":      row.get("language", "python"),
            "error_type":    row.get("error_type"),
            "error_message": row.get("error_message"),
            "line_number":   row.get("error_line"),
            "concept_tag":   row.get("learning_topic"),
            "explanation":   row.get("explanation"),
            "corrected_code": row.get("suggested_fix"),
            "is_solved":     int(row.get("solved", False)),
            "created_at":    row.get("created_at"),
        }
    return None


def get_history() -> list[dict]:
    """
    Returns recent submissions ordered by newest first.
    Fields match the original API contract.
    """
    client = get_supabase_client()
    response = (
        client.table("code_analysis_history")
        .select("id, language, error_type, learning_topic, created_at")
        .order("created_at", desc=True)
        .limit(100)
        .execute()
    )
    rows = response.data or []
    # Normalise concept_tag field name
    return [
        {
            "id":          r["id"],
            "language":    r.get("language", "python"),
            "error_type":  r.get("error_type"),
            "concept_tag": r.get("learning_topic"),
            "created_at":  r.get("created_at"),
        }
        for r in rows
    ]


def get_dashboard_stats() -> dict:
    """
    Fetches REAL aggregated statistics from Supabase.
    Returns counts and error breakdowns for the dashboard.
    """
    client = get_supabase_client()

    # Fetch all rows needed for aggregation
    # (Supabase free tier doesn't support server-side COUNT via RPC without custom functions,
    #  so we pull lightweight columns and aggregate in Python)
    response = (
        client.table("code_analysis_history")
        .select("id, error_type, learning_topic, solved")
        .execute()
    )
    rows = response.data or []

    total_submissions = len(rows)

    error_rows = [r for r in rows if r.get("error_type")]
    total_errors = len(error_rows)

    solved_rows = [r for r in rows if r.get("solved") or not r.get("error_type")]
    solved_errors = len(solved_rows)

    # Most common error type
    error_type_counts: dict[str, int] = {}
    for r in error_rows:
        et = r["error_type"]
        error_type_counts[et] = error_type_counts.get(et, 0) + 1
    common_error = (
        max(error_type_counts, key=error_type_counts.get)
        if error_type_counts
        else None
    )

    # Weaknesses — concept tags with most errors
    topic_counts: dict[str, int] = {}
    for r in error_rows:
        topic = r.get("learning_topic")
        if topic:
            topic_counts[topic] = topic_counts.get(topic, 0) + 1

    weaknesses = [
        {"concept_tag": topic, "error_count": count}
        for topic, count in sorted(topic_counts.items(), key=lambda x: -x[1])
    ]

    return {
        "total_submissions": total_submissions,
        "total_errors":      total_errors,
        "solved_errors":     solved_errors,
        "common_error":      common_error,
        "weaknesses":        weaknesses,
    }


# ----------------------------------------------------------------
# Chat History
# ----------------------------------------------------------------

def add_chat_message(submission_id, role: str, message: str) -> None:
    """Inserts a chat message (user or assistant) linked to a submission."""
    client = get_supabase_client()
    client.table("chat_history").insert({
        "submission_id": submission_id,
        "role":          role,
        "message":       message,
    }).execute()


def get_chat_history(submission_id) -> list[dict]:
    """Returns all chat messages for a submission, ordered by time ascending."""
    client = get_supabase_client()
    response = (
        client.table("chat_history")
        .select("role, message")
        .eq("submission_id", submission_id)
        .order("created_at", desc=False)
        .execute()
    )
    return response.data or []


# ----------------------------------------------------------------
# Learning Progress (per-topic aggregated upsert)
# ----------------------------------------------------------------

def upsert_learning_progress(
    topic: str,
    error_delta: int = 0,
    solved_delta: int = 0,
    user_id: str | None = None,
) -> None:
    """
    Upserts a learning_progress record for the given topic.
    Since anonymous usage has no user_id, we use a sentinel UUID for 'guest'.
    """
    GUEST_USER_ID = "00000000-0000-0000-0000-000000000000"
    uid = user_id or GUEST_USER_ID

    client = get_supabase_client()

    # Fetch existing record
    existing = (
        client.table("learning_progress")
        .select("id, error_count, solved_count")
        .eq("user_id", uid)
        .eq("topic", topic)
        .limit(1)
        .execute()
    )
    rows = existing.data or []

    if rows:
        rec = rows[0]
        client.table("learning_progress").update({
            "error_count":  rec["error_count"] + error_delta,
            "solved_count": rec["solved_count"] + solved_delta,
            "last_attempt": "now()",
        }).eq("id", rec["id"]).execute()
    else:
        client.table("learning_progress").insert({
            "user_id":     uid,
            "topic":       topic,
            "error_count": max(error_delta, 0),
            "solved_count": max(solved_delta, 0),
        }).execute()
