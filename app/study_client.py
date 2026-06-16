import os
from datetime import date, datetime


EXAM_DATE_STR = os.getenv("EXAM_DATE", "2026-06-11")
EXAM_LABEL = os.getenv("EXAM_LABEL", "AWS SAA")
STUDY_START_STR = os.getenv("STUDY_START", "2026-04-24")
CERTDRILL_SUMMARY = "/certdrill-output/exam-summary.md"

try:
    STUDY_START = datetime.strptime(STUDY_START_STR, "%Y-%m-%d").date()
except ValueError:
    STUDY_START = date(2026, 4, 24)


def get_countdown() -> dict:
    """
    Compute SEC+ exam countdown from EXAM_DATE env var.

    Returns:
        {
            "days_remaining": int,
            "days_elapsed": int,
            "total_days": int,
            "progress_pct": float,
            "exam_passed": bool,
            "exam_date": str,      # formatted date
            "error": False,
        }
        On failure: {"error": True}
    """
    try:
        exam_date = datetime.strptime(EXAM_DATE_STR, "%Y-%m-%d").date()
        today = date.today()
        total_days = (exam_date - STUDY_START).days
        days_elapsed = (today - STUDY_START).days
        days_remaining = (exam_date - today).days
        exam_passed = today > exam_date

        if total_days > 0:
            progress_pct = round(min(days_elapsed / total_days, 1.0) * 100, 1)
        else:
            progress_pct = 100.0

        return {
            "days_remaining": max(days_remaining, 0),
            "days_elapsed": days_elapsed,
            "total_days": total_days,
            "progress_pct": progress_pct,
            "exam_passed": exam_passed,
            "exam_date": exam_date.strftime("%b %d, %Y"),
            "exam_label": EXAM_LABEL,
            "error": False,
        }
    except Exception:
        return {"error": True}


def get_weak_topics() -> dict:
    """
    Parse /certdrill-output/exam-summary.md for weak-topic table.

    Returns:
        {
            "topics": [
                {"name": str, "domain": str, "accuracy": int, "attempts": int}
            ],
            "last_updated": str or None,
            "sessions": [
                {"date": str, "score": str, "pct": str}
            ],
            "error": False,
        }
        On failure / file missing: {"error": True, "reason": str}
    """
    try:
        with open(CERTDRILL_SUMMARY, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except FileNotFoundError:
        return {"error": True, "reason": "no_file"}
    except Exception:
        return {"error": True, "reason": "read_error"}

    last_updated = None
    topics = []
    sessions = []

    # Parse last updated
    for line in lines:
        if "Last updated:" in line:
            last_updated = line.split("Last updated:")[-1].strip()
            break

    # Parse weak topics table
    in_weak_table = False
    header_seen = False
    for line in lines:
        stripped = line.strip()
        if "All-Time Weak Topics" in stripped:
            in_weak_table = True
            header_seen = False
            continue
        if in_weak_table:
            if stripped.startswith("|") and "---" in stripped:
                header_seen = True
                continue
            if stripped.startswith("| Topic"):
                continue
            if header_seen and stripped.startswith("|"):
                cols = [c.strip() for c in stripped.split("|")]
                # cols: ['', topic, cert, domain, all-time-avg, last-session, attempts, '']
                if len(cols) >= 7:
                    name = cols[1]
                    domain = cols[3]
                    avg_str = cols[4].replace("%", "").strip()
                    attempts_str = cols[6]
                    try:
                        accuracy = int(avg_str)
                    except ValueError:
                        accuracy = 0
                    try:
                        attempts = int(attempts_str)
                    except ValueError:
                        attempts = 0
                    topics.append({
                        "name": name,
                        "domain": domain,
                        "accuracy": accuracy,
                        "attempts": attempts,
                    })
            elif header_seen and not stripped.startswith("|"):
                in_weak_table = False

    # Parse last 5 sessions table
    in_sessions = False
    session_header_seen = False
    for line in lines:
        stripped = line.strip()
        if "Last 5 Sessions" in stripped:
            in_sessions = True
            session_header_seen = False
            continue
        if in_sessions:
            if stripped.startswith("|") and "---" in stripped:
                session_header_seen = True
                continue
            if stripped.startswith("| Date"):
                continue
            if session_header_seen and stripped.startswith("|"):
                cols = [c.strip() for c in stripped.split("|")]
                # cols: ['', date, cert, mode, score, %, weak-topics, '']
                if len(cols) >= 7:
                    sessions.append({
                        "date": cols[1],
                        "score": cols[4],
                        "pct": cols[5],
                    })
            elif session_header_seen and not stripped.startswith("|"):
                in_sessions = False

    if not topics and not sessions:
        return {"error": True, "reason": "no_data"}

    return {
        "topics": topics,
        "last_updated": last_updated,
        "sessions": sessions,
        "error": False,
    }
