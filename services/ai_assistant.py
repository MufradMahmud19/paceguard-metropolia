import json
import logging
import os
from openai import OpenAI

logger = logging.getLogger(__name__)


def _build_local_fallback(record: dict) -> dict:
    """
    Deterministic fallback review generator so the app works reliably offline
    without requiring an external API key.
    """
    course = record.get("course_name", "this course")
    module = record.get("module_name", "this module")
    risk = record.get("risk_level", "Needs Review")
    pattern = record.get("pattern_type", "Unusual pacing")
    actual = record.get("actual_minutes", 0)
    expected = record.get("expected_minutes", 0)
    score = record.get("score_percent", 0)

    # Fair, non-accusatory summary acknowledging benign explanations
    if risk == "High Anomaly":
        summary = (
            f"This submission finished in {actual} minutes against an expected {expected} minutes "
            f"with a {score}% score ({pattern}). While this timestamp pattern can happen when "
            f"solutions are generated quickly with AI tools, it can also occur if the student "
            f"already has industry experience or completed the work offline before uploading. "
            f"A brief 2-minute concept check is recommended rather than assuming misconduct."
        )
        recommended_action = (
            "Schedule a 2-minute verbal check-in or ask one follow-up question in the LMS "
            "using the verification prompts below."
        )
    elif risk == "Needs Review":
        summary = (
            f"Completion time ({actual} min vs {expected} min expected) and score ({score}%) "
            f"show a mild pacing anomaly ({pattern}). This often reflects either rushing "
            f"through exercises or prior familiarity with {module}."
        )
        recommended_action = (
            "Monitor the next module submission or send one quick clarifying question if needed."
        )
    else:
        summary = (
            f"Completion time ({actual} min vs {expected} min expected) and score ({score}%) "
            f"fit comfortably within expected learning behavior for {course}."
        )
        recommended_action = "No teacher intervention required."

    # Tailor 3 short verification questions to the course/module keywords
    combined_topic = f"{course} {module}".lower()
    if "flask" in combined_topic or "web" in combined_topic or "api" in combined_topic:
        questions = [
            "Walk me through what happens in your Flask app from the moment a browser sends a POST request until a response is returned.",
            "Why did you choose your current route structure, and how would you return a JSON error with HTTP status 400 if an input field is missing?",
            "If you needed to change one Jinja2 template variable or debug a 500 error in this module, where would you check first?"
        ]
    elif "python" in combined_topic or "loop" in combined_topic or "function" in combined_topic:
        questions = [
            "Pick one function you submitted in this module: what would happen if an empty list or unexpected input type were passed to it?",
            "Why did you choose a `for` loop versus a `while` loop (or list comprehension) in your solution, and how would you rewrite it another way?",
            "If the input file were missing or had malformed rows, how would you update your file handling code to fail safely?"
        ]
    else:
        questions = [
            f"In your own words, what was the trickiest design or logic step in {module}, and how did you solve it?",
            f"If one key requirement in {module} were changed slightly, which part of your submission would you modify first and why?",
            f"Can you briefly explain how you tested your solution to make sure it handled edge cases?"
        ]

    return {
        "mode": "local_fallback",
        "summary": summary,
        "recommended_action": recommended_action,
        "verification_questions": questions,
    }


def generate_teacher_review(record: dict) -> dict:
    """
    Generate a fair teacher review and 3 tailored comprehension verification questions.
    Uses OpenAI API when OPENAI_API_KEY is set; otherwise falls back cleanly.
    """
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    if not api_key:
        logger.info("OPENAI_API_KEY not set; using local fallback review generator.")
        return _build_local_fallback(record)

    prompt = (
        "You are an academic integrity and pedagogy assistant for teachers at Metropolia UAS.\n"
        "A student's course submission has been evaluated by a timestamp anomaly detector.\n"
        "IMPORTANT: Never accuse the student of cheating. Always remain fair, objective, and "
        "acknowledge benign possibilities (such as prior work experience or offline drafting).\n\n"
        f"Submission metrics:\n"
        f"- Course: {record.get('course_name')}\n"
        f"- Module: {record.get('module_name')}\n"
        f"- Expected duration: {record.get('expected_minutes')} minutes\n"
        f"- Actual duration: {record.get('actual_minutes')} minutes\n"
        f"- Score: {record.get('score_percent')}%\n"
        f"- Rapid consecutive submissions: {record.get('rapid_burst_count')}\n"
        f"- Anomaly score: {record.get('anomaly_score')}/100 ({record.get('risk_level')})\n"
        f"- Pattern: {record.get('pattern_type')}\n\n"
        "Return STRICT JSON with exactly these three keys:\n"
        '1. "summary": A concise 2-3 sentence objective interpretation of the pacing pattern.\n'
        '2. "recommended_action": One practical, low-friction next step for the teacher.\n'
        '3. "verification_questions": A JSON list of exactly 3 short, specific oral/written '
        "questions the teacher can ask in 2 minutes to verify genuine understanding of this module."
    )

    try:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=model,
            response_format={"type": "json_object"},
            temperature=0.3,
            messages=[
                {"role": "system", "content": "Return valid JSON only."},
                {"role": "user", "content": prompt},
            ],
        )
        content = response.choices[0].message.content
        parsed = json.loads(content)

        # Validate required keys before returning
        if (
            isinstance(parsed.get("summary"), str)
            and isinstance(parsed.get("recommended_action"), str)
            and isinstance(parsed.get("verification_questions"), list)
            and len(parsed["verification_questions"]) > 0
        ):
            parsed["mode"] = f"openai ({model})"
            return parsed

        logger.warning("LLM output missing expected keys; falling back to local generator.")
        return _build_local_fallback(record)

    except Exception as exc:
        logger.warning("OpenAI request failed (%s); falling back to local generator.", exc)
        return _build_local_fallback(record)