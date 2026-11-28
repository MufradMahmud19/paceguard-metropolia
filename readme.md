# PaceGuard: Metropolia UAS Course Pacing & Review Assistant

PaceGuard is a lightweight Flask web application built to address a practical challenge in modern higher education: students completing self paced online course modules significantly faster than expected, sometimes through heavy AI assistance.

Instead of acting as an automated accusation tool, PaceGuard serves as a **human in the loop assistant** for Metropolia UAS teachers. It combines deterministic timestamp anomaly detection with an AI teacher review assistant that offers fair, objective interpretations and tailored two minute comprehension check questions.

---

## Problem Statement

In large self paced programming and online courses, teachers cannot manually inspect every completion log. At the same time, automatically accusing fast students of misconduct is unfair and risky, because rapid completion can also reflect prior industry experience, strong familiarity with the topic, or working offline before uploading solutions.

PaceGuard solves this by:
1. Flagging unusual completion timestamps using transparent, explainable scoring.
2. Distinguishing between likely AI assisted speed (extreme speed with near perfect accuracy), rushing or guessing (extreme speed with low accuracy), and skilled fast completion.
3. Generating objective teacher guidance and three module specific oral or written verification questions so teachers can confirm genuine understanding in two minutes.
4. Protecting student privacy by using anonymized student IDs (`STU-101`, `STU-102`, etc.) rather than personal data.

---

## Key Features

* **Explainable Timestamp Anomaly Detector (`services/anomaly_detector.py`):** Evaluates actual vs. expected completion duration, speed multiplier, score interaction, rapid consecutive submission bursts, and course cohort Z-score comparison.
* **Hybrid AI Review Assistant (`services/ai_assistant.py`):** Integrates with the OpenAI API (`gpt-4o-mini` by default) with strict JSON output validation, and automatically falls back to a deterministic local generator when no API key is set so reviewers can run the entire app immediately offline.
* **Full Stack Flask Interface (`app.py`, `templates/`, `static/`):** Demonstrates core Flask patterns including routing, `GET` and `POST` handling, shared validation logic, Jinja2 template rendering, flash messages, structured logging, and vanilla JavaScript utilities (one click question copying and quick test presets).
* **LMS Integration Ready REST API:** Exposes `GET /api/submissions` and `POST /api/analyze` JSON endpoints for integration with learning management systems such as Moodle or Oma.

---

## Application Screenshots & Walkthrough

### 1. Main Teacher Dashboard & Course Completion Log
![Main Teacher Dashboard](screenshots/page%201.jpg)

The landing dashboard gives teachers an immediate overview of course pacing health through four summary cards (**Total Submissions**, **High Anomaly**, **Needs Review**, and **Normal Pace**). The **Course Completion Log** automatically sorts submissions from highest to lowest anomaly score so priority cases appear at the top, while the right sidebar provides a manual **Analyze New Submission** form with quick test presets. The top bar also displays the active AI engine mode and a direct link to the JSON API.

### 2. High Anomaly Review (`STU-102` — Extreme Speed + High Accuracy)
![High Anomaly Review](screenshots/page%202.jpg)

Clicking **Review** on `STU-102` opens the AI Teacher Review Assistant panel. This student completed a 180 minute Python module in 14 minutes (12.9x faster than expected) with a 98% score and 5 rapid consecutive bursts, triggering an anomaly score of **100/100 (High Anomaly)**. PaceGuard displays the detected pacing signals, cohort average comparison (84.7 min, Z-score: -0.93), a fair interpretation acknowledging benign possibilities such as prior experience or offline work, and three tailored Python verification questions with a **Copy Questions** button.

### 3. Needs Review Case (`STU-103` — Fast Skilled Completion)
![Needs Review Case](screenshots/page%203.jpg)

Selecting `STU-103` demonstrates how PaceGuard handles moderate pacing differences. Finishing in 75 minutes against 180 expected minutes (2.4x speed) with a 94% score and only 1 quick submission produces a **35/100 (Needs Review)** status classified as **Fast Skilled Completion**. Instead of escalating unnecessarily, the assistant recommends a low friction approach: simply monitor the next module submission or ask one brief clarifying question if needed.

### 4. Normal Pace Case (`STU-104` — Course Tailored Questions)
![Normal Pace Case](screenshots/page%204.jpg)

Reviewing `STU-104` in *Web Development with Flask* shows a healthy learning profile: 215 minutes against 240 expected minutes (1.1x speed) with an 82% score and 0 rapid bursts, resulting in **0/100 (Normal)** and a recommendation of **No teacher intervention required**. This screen also highlights how the verification questions adapt automatically to the course topic, focusing here on Flask `POST` request flow, route design, HTTP 400 JSON errors, and Jinja2 template debugging.

### 5. Manual Submission Form & Dynamic Score Recalculation
![Manual Submission Entry](screenshots/page%205.jpg)

Teachers can manually test or update any student record using the right side form. Here, `STU-102` is entered with updated metrics (Module: *Loops*, 20 actual minutes vs. 180 expected minutes, 98% score, and 1 rapid burst). PaceGuard recalculates the anomaly score from 100/100 down to **85/100**, updates the cohort average and Z-score (86.7 min, Z-score: -0.91), and dynamically reorders the Course Completion Log so `STU-105` (100/100) moves into the top slot.

### 6. Flash Message Confirmation & Updated Review State
![Flash Message Confirmation](screenshots/page%206.jpg)

After submitting the manual form via the Post/Redirect/Get pattern, Flask renders a green confirmation flash banner at the top of the page (*"Analyzed submission STU-102 (Python Programming Basics). See the review panel below."*), automatically opens the updated **85/100** review panel for `STU-102`, highlights the corresponding row in the table, and clears the input form for the next entry.

---

## Project Structure

```text
paceguard-metropolia/
├── app.py                        # Flask routes, validation, flash messages, and JSON API
├── requirements.txt              # Minimal Python dependencies
├── .env.example                  # Optional environment configuration template
├── .gitignore                    # Excludes venv, cache files, and local secrets
├── data/
│   └── sample_submissions.json   # Anonymized sample Metropolia course logs
├── services/
│   ├── __init__.py
│   ├── anomaly_detector.py       # Deterministic pacing score & cohort Z-score engine
│   └── ai_assistant.py           # OpenAI API integration with offline fallback generator
├── templates/
│   ├── base.html                 # Shared layout, header, flash messages, footer
│   └── index.html                # Teacher dashboard, AI review panel, submission form
├── static/
│   ├── style.css                 # Responsive Metropolia inspired styling
│   └── app.js                    # Clipboard helper and quick test form presets
├── screenshots/
│   ├── page 1.jpg
│   ├── page 2.jpg
│   ├── page 3.jpg
│   ├── page 4.jpg
│   ├── page 5.jpg
│   └── page 6.jpg
└── README.md
```

---

## Local Setup & Running the App

### 1. Clone the Repository

```bash
git clone https://github.com/MufradMahmud19/paceguard-metropolia.git
cd paceguard-metropolia
```

### 2. Create a Virtual Environment & Install Dependencies

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Run the Application (Works Immediately Without an API Key)

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

### 4. Optional: Enable Live OpenAI API Mode

By default, PaceGuard runs in **Local Fallback AI Mode** so anyone can test it without API credentials. To enable live LLM generation:

1. Copy `.env.example` to `.env`.
2. Add your API key:
   ```text
   FLASK_SECRET_KEY=your-secret-key
   OPENAI_API_KEY=your-openai-api-key
   OPENAI_MODEL=gpt-4o-mini
   ```
3. Restart `python app.py`. The top bar badge will automatically switch to **OpenAI API Active**.

---

## JSON API Endpoints

### List All Evaluated Submissions
```http
GET /api/submissions
```

### Analyze a Single Submission (LMS Webhook Example)
```http
POST /api/analyze
Content-Type: application/json
```

```json
{
  "student_id": "STU-109",
  "course_name": "Web Development with Flask",
  "module_name": "Routing, Templates, and REST APIs",
  "expected_minutes": 240,
  "actual_minutes": 18,
  "score_percent": 97,
  "rapid_burst_count": 5
}
```

---

## Key Architecture & Ethical Design Choices

* **Separation of Deterministic Math and Generative AI:** Anomaly scoring is handled strictly by transparent Python math rather than an LLM so scores remain reproducible, auditable, and fast. The LLM is scoped specifically to natural language explanation and generating relevant comprehension check questions.
* **Resilient Fallback & Output Validation:** External LLM responses are validated against an expected JSON schema; if the API key is missing, times out, or returns malformed output, the system degrades gracefully to the local generator instead of crashing.
* **Privacy & Fairness First:** All records use anonymized identifiers, and every AI prompt explicitly forbids accusing students of cheating, encouraging quick human verification instead.