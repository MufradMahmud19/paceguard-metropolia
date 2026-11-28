import math
from statistics import mean, stdev


def evaluate_submission(record: dict, cohort_minutes: list[float] | None = None) -> dict:
    """
    Evaluate a single student submission for unusual completion pacing.
    Returns a copy of the record enriched with anomaly metrics and clear signals.
    """
    expected = max(float(record.get("expected_minutes", 60)), 1.0)
    actual = max(float(record.get("actual_minutes", 1)), 0.5)
    score_pct = float(record.get("score_percent", 0))
    rapid_bursts = int(record.get("rapid_burst_count", 0))

    time_ratio = actual / expected
    speed_multiplier = round(expected / actual, 1)

    anomaly_score = 0
    signals = []

    # 1. Pace relative to expected course duration (up to 55 points)
    if time_ratio <= 0.15:
        anomaly_score += 55
        signals.append(
            f"Completed in {actual:.0f} min vs {expected:.0f} min expected ({speed_multiplier}x faster)."
        )
    elif time_ratio <= 0.30:
        anomaly_score += 40
        signals.append(
            f"Finished well under expected duration ({actual:.0f} min vs {expected:.0f} min)."
        )
    elif time_ratio <= 0.55:
        anomaly_score += 20
        signals.append(
            f"Faster than typical pace ({actual:.0f} min vs {expected:.0f} min expected)."
        )
    else:
        signals.append(
            f"Completion duration ({actual:.0f} min) is within normal expectations."
        )

    # 2. Interaction between extreme speed and score (up to 25 points)
    if time_ratio <= 0.30 and score_pct >= 85:
        anomaly_score += 25
        pattern_type = "Extreme Speed + High Accuracy"
        signals.append(
            f"Very high score ({score_pct:.0f}%) despite minimal time spent (possible AI assistance or strong prior experience)."
        )
    elif time_ratio <= 0.30 and score_pct < 55:
        anomaly_score += 10
        pattern_type = "Rapid Rushing / Guessing"
        signals.append(
            f"Low score ({score_pct:.0f}%) paired with rapid completion suggests rushing or guessing rather than AI use."
        )
    elif time_ratio <= 0.55 and score_pct >= 85:
        anomaly_score += 10
        pattern_type = "Fast Skilled Completion"
        signals.append(
            f"Strong score ({score_pct:.0f}%) with brisk pacing; may reflect prior familiarity with the topic."
        )
    else:
        pattern_type = "Normal Learning Pace"

    # 3. Rapid consecutive submission bursts (up to 20 points)
    if rapid_bursts >= 4:
        anomaly_score += 20
        signals.append(
            f"{rapid_bursts} back-to-back rapid task submissions detected within minutes."
        )
    elif rapid_bursts >= 2:
        anomaly_score += 12
        signals.append(
            f"{rapid_bursts} rapid consecutive submissions detected."
        )
    elif rapid_bursts == 1:
        anomaly_score += 5
        signals.append("1 quick consecutive submission detected.")

    anomaly_score = min(anomaly_score, 100)

    # Optional cohort Z-score comparison
    cohort_avg = None
    z_score = None
    if cohort_minutes and len(cohort_minutes) >= 2:
        cohort_avg = round(mean(cohort_minutes), 1)
        cohort_sd = stdev(cohort_minutes)
        if cohort_sd > 0:
            z_score = round((actual - cohort_avg) / cohort_sd, 2)
            if z_score <= -1.2:
                signals.append(
                    f"Significantly faster than course cohort average ({cohort_avg} min, Z = {z_score})."
                )

    # Final human-in-the-loop review category
    if anomaly_score >= 65:
        risk_level = "High Anomaly"
        badge_class = "badge-high"
    elif anomaly_score >= 35:
        risk_level = "Needs Review"
        badge_class = "badge-medium"
    else:
        risk_level = "Normal"
        badge_class = "badge-normal"

    enriched = dict(record)
    enriched.update(
        {
            "time_ratio_percent": round(time_ratio * 100, 1),
            "speed_multiplier": speed_multiplier,
            "anomaly_score": anomaly_score,
            "risk_level": risk_level,
            "badge_class": badge_class,
            "pattern_type": pattern_type,
            "signals": signals,
            "cohort_avg_minutes": cohort_avg,
            "z_score": z_score,
        }
    )
    return enriched


def evaluate_batch(submissions: list[dict]) -> list[dict]:
    """
    Evaluate a list of submissions, grouping durations by course so each record
    is compared against peers in the same course.
    """
    course_times: dict[str, list[float]] = {}
    for sub in submissions:
        course = sub.get("course_name", "General")
        course_times.setdefault(course, []).append(float(sub.get("actual_minutes", 1)))

    results = []
    for sub in submissions:
        course = sub.get("course_name", "General")
        evaluated = evaluate_submission(sub, cohort_minutes=course_times.get(course))
        results.append(evaluated)

    # Sort highest anomaly score first so teachers see top priorities immediately
    results.sort(key=lambda item: item["anomaly_score"], reverse=True)
    return results