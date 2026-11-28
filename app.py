import json
import logging
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

from services.ai_assistant import generate_teacher_review
from services.anomaly_detector import evaluate_batch, evaluate_submission

# Load optional environment variables from .env (such as OPENAI_API_KEY)
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "paceguard-dev-secret-key")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("paceguard")

DATA_FILE = Path(__file__).resolve().parent / "data" / "sample_submissions.json"


def load_sample_submissions() -> list[dict]:
    """Load the initial anonymized sample submissions from JSON."""
    if not DATA_FILE.exists():
        logger.warning("Sample data file not found at %s", DATA_FILE)
        return []
    with DATA_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


# In-memory store initialized with sample Metropolia course submissions
SUBMISSIONS: list[dict] = load_sample_submissions()


def validate_submission_data(raw: dict) -> tuple[dict | None, str | None]:
    """
    Validate and normalize form or JSON input for a single submission.
    Returns (clean_record, error_message).
    """
    student_id = str(raw.get("student_id", "")).strip()
    if not student_id:
        student_id = f"STU-{101 + len(SUBMISSIONS)}"

    course_name = str(raw.get("course_name", "")).strip()
    module_name = str(raw.get("module_name", "")).strip()

    if not course_name or not module_name:
        return None, "Course name and module name are required."

    try:
        expected_minutes = float(raw.get("expected_minutes", 0))
        actual_minutes = float(raw.get("actual_minutes", 0))
        score_percent = float(raw.get("score_percent", 0))
        rapid_burst_count = int(raw.get("rapid_burst_count", 0))
    except (TypeError, ValueError):
        return None, "Duration, score, and rapid submission count must be valid numbers."

    if expected_minutes <= 0 or actual_minutes <= 0:
        return None, "Expected and actual completion minutes must be greater than zero."

    if not (0 <= score_percent <= 100):
        return None, "Score percentage must be between 0 and 100."

    if rapid_burst_count < 0:
        return None, "Rapid consecutive submission count cannot be negative."

    record = {
        "student_id": student_id,
        "course_name": course_name,
        "module_name": module_name,
        "expected_minutes": expected_minutes,
        "actual_minutes": actual_minutes,
        "score_percent": score_percent,
        "rapid_burst_count": rapid_burst_count,
        "submitted_at": str(raw.get("submitted_at") or datetime.now().isoformat(timespec="seconds")),
    }
    return record, None


@app.route("/", methods=["GET"])
def index():
    """Main teacher dashboard showing evaluated submissions and optional AI review."""
    evaluated = evaluate_batch(SUBMISSIONS)

    stats = {
        "total": len(evaluated),
        "high": sum(1 for item in evaluated if item["risk_level"] == "High Anomaly"),
        "medium": sum(1 for item in evaluated if item["risk_level"] == "Needs Review"),
        "normal": sum(1 for item in evaluated if item["risk_level"] == "Normal"),
    }

    selected_id = request.args.get("review", "").strip()
    selected_record = None
    ai_review = None

    if selected_id:
        selected_record = next(
            (item for item in evaluated if item["student_id"] == selected_id),
            None,
        )
        if selected_record:
            logger.info("Generating AI review for %s", selected_id)
            ai_review = generate_teacher_review(selected_record)
        else:
            flash(f"No submission found for student ID '{selected_id}'.", "error")

    openai_configured = bool(os.getenv("OPENAI_API_KEY", "").strip())

    return render_template(
        "index.html",
        submissions=evaluated,
        stats=stats,
        selected_record=selected_record,
        ai_review=ai_review,
        openai_configured=openai_configured,
    )


@app.route("/submit", methods=["POST"])
def submit_record():
    """Handle manual teacher form submission, evaluate it, and open its AI review."""
    record, error = validate_submission_data(request.form)
    if error:
        flash(error, "error")
        return redirect(url_for("index"))

    # Replace if same anonymized ID exists; otherwise append
    existing_idx = next(
        (i for i, item in enumerate(SUBMISSIONS) if item["student_id"] == record["student_id"]),
        None,
    )
    if existing_idx is not None:
        SUBMISSIONS[existing_idx] = record
    else:
        SUBMISSIONS.append(record)

    logger.info("Recorded submission for %s in '%s'", record["student_id"], record["course_name"])
    flash(
        f"Analyzed submission {record['student_id']} ({record['course_name']}). See the review panel below.",
        "success",
    )
    return redirect(url_for("index", review=record["student_id"]))


@app.route("/reset", methods=["POST"])
def reset_data():
    """Reset the in-memory submissions back to the default sample dataset."""
    global SUBMISSIONS
    SUBMISSIONS = load_sample_submissions()
    logger.info("Reset submissions to default sample dataset.")
    flash("Sample course dataset has been restored.", "info")
    return redirect(url_for("index"))


@app.route("/api/submissions", methods=["GET"])
def api_get_submissions():
    """JSON endpoint returning all currently evaluated course submissions."""
    evaluated = evaluate_batch(SUBMISSIONS)
    return jsonify({"count": len(evaluated), "submissions": evaluated}), 200


@app.route("/api/analyze", methods=["POST"])
def api_analyze_submission():
    """
    JSON API endpoint for integrating PaceGuard with an LMS (e.g., Moodle/OMA).
    Accepts submission metrics and returns anomaly scores plus AI review prompts.
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be valid JSON."}), 400

    record, error = validate_submission_data(payload)
    if error:
        return jsonify({"error": error}), 400

    # Compare against peers in the same course if available
    cohort_times = [
        float(item["actual_minutes"])
        for item in SUBMISSIONS
        if item.get("course_name", "").lower() == record["course_name"].lower()
    ]
    evaluated = evaluate_submission(record, cohort_minutes=cohort_times or None)
    review = generate_teacher_review(evaluated)

    logger.info(
        "API analyzed %s -> score=%s (%s)",
        evaluated["student_id"],
        evaluated["anomaly_score"],
        evaluated["risk_level"],
    )
    return jsonify({"evaluation": evaluated, "ai_review": review}), 200


if __name__ == "__main__":
    app.run(debug=True)