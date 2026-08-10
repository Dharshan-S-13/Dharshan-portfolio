import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "educode.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize the SQLite database schema."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Submissions Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT NOT NULL,
            language TEXT NOT NULL,
            error_type TEXT,
            error_message TEXT,
            line_number INTEGER,
            concept_tag TEXT,
            explanation TEXT,
            corrected_code TEXT,
            is_solved INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Chat History Table for follow-up questions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submission_id INTEGER NOT NULL,
            role TEXT NOT NULL, -- 'user' or 'assistant'
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (submission_id) REFERENCES submissions (id) ON DELETE CASCADE
        )
    """)
    
    conn.commit()
    conn.close()

def add_submission(code, language, error_type=None, error_message=None, line_number=None, concept_tag=None, explanation=None, corrected_code=None, is_solved=0):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO submissions (code, language, error_type, error_message, line_number, concept_tag, explanation, corrected_code, is_solved)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (code, language, error_type, error_message, line_number, concept_tag, explanation, corrected_code, is_solved))
    submission_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return submission_id

def get_submission(submission_id):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM submissions WHERE id = ?", (submission_id,)).fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def get_history():
    conn = get_db_connection()
    rows = conn.execute("SELECT id, language, error_type, concept_tag, created_at FROM submissions ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_dashboard_stats():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Total submissions
    total_submissions = cursor.execute("SELECT COUNT(*) FROM submissions").fetchone()[0]
    
    # Total errors (where error_type is not null/empty)
    total_errors = cursor.execute("SELECT COUNT(*) FROM submissions WHERE error_type IS NOT NULL AND error_type != ''").fetchone()[0]
    
    # Solved count
    solved_errors = cursor.execute("SELECT COUNT(*) FROM submissions WHERE is_solved = 1 OR error_type IS NULL OR error_type = ''").fetchone()[0]
    
    # Most common error type
    common_error_row = cursor.execute("""
        SELECT error_type, COUNT(error_type) as cnt 
        FROM submissions 
        WHERE error_type IS NOT NULL AND error_type != ''
        GROUP BY error_type 
        ORDER BY cnt DESC 
        LIMIT 1
    """).fetchone()
    common_error = common_error_row[0] if common_error_row else None
    
    # Weaknesses (Concept performance)
    weaknesses_rows = cursor.execute("""
        SELECT concept_tag, COUNT(*) as cnt
        FROM submissions
        WHERE error_type IS NOT NULL AND error_type != '' AND concept_tag IS NOT NULL AND concept_tag != ''
        GROUP BY concept_tag
        ORDER BY cnt DESC
    """).fetchall()
    
    weaknesses = [{"concept_tag": r[0], "error_count": r[1]} for r in weaknesses_rows]
    
    conn.close()
    
    return {
        "total_submissions": total_submissions,
        "total_errors": total_errors,
        "solved_errors": solved_errors,
        "common_error": common_error,
        "weaknesses": weaknesses
    }

def add_chat_message(submission_id, role, message):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO chat_history (submission_id, role, message)
        VALUES (?, ?, ?)
    """, (submission_id, role, message))
    conn.commit()
    conn.close()

def get_chat_history(submission_id):
    conn = get_db_connection()
    rows = conn.execute("SELECT role, message FROM chat_history WHERE submission_id = ? ORDER BY created_at ASC", (submission_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]
