# PaceGuard: Metropolia UAS Course Pacing & Review Assistant

PaceGuard is a lightweight Flask web application built to address a practical challenge in modern higher education: students completing self paced online course modules significantly faster than expected, sometimes through heavy AI assistance.

Instead of acting as an automated accusation tool, PaceGuard serves as a **human in the loop assistant** for Metropolia UAS teachers. It combines deterministic timestamp anomaly detection with an AI teacher review assistant that provides fair, objective interpretations and tailored two minute comprehension check questions.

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
* **Full Stack Flask Interface (`app.py`, `templates/`, `static/`):** Demonstrates core Flask patterns including routing, `GET` and `POST` handling, shared validation logic, Jinja2 template rendering, flash messages, structured logging, and vanilla JavaScript utilities.
* **LMS Integration Ready REST API:** Exposes `GET /api/submissions` and `POST /api/analyze` JSON endpoints for integration with learning management systems such as Moodle or Oma.

---

## Application Screenshots

### 1. Main Dashboard
![Main Dashboard](<screenshots/page 1.png>)

Shows the landing page with four summary cards (Total Submissions, High Anomaly, Needs Review, Normal Pace), the Course Completion Log sorted from highest to lowest anomaly score, and the manual submission form on the right.

### 2. High Anomaly Review (`STU-102`)
![High Anomaly Review](<screenshots/page 2.png>)

Clicking Review on `STU-102` opens the AI Teacher Review panel for a High Anomaly case (100/100). It displays the detected pacing signals (14 min vs. 180 min expected, 98% score, 5 rapid bursts), a fair non accusatory explanation, and three Python comprehension check questions.

### 3. Needs Review Case (`STU-103`)
![Needs Review Case](<screenshots/page 3.png>)

Selecting `STU-103` displays a moderate pacing anomaly (35/100, Fast Skilled Completion) for a student who finished in 75 minutes with a 94% score. The assistant recommends light monitoring instead of unnecessary escalation.

### 4. Normal Pace Case (`STU-104`)
![Normal Pace Case](<screenshots/page 4.png>)

Reviewing `STU-104` in Web Development with Flask shows normal pacing (0/100, 215 min vs. 240 min expected) with no teacher intervention required, while adapting the follow up verification questions specifically to Flask topics.

### 5. Manual Submission Update & Score Recalculation
![Manual Submission Update](<screenshots/page 5.png>)

Demonstrates entering updated metrics for `STU-102` in the right side form (20 actual minutes, 98% score, 1 burst). PaceGuard recalculates the anomaly score to 85/100, updates the cohort Z-score, and automatically moves `STU-105` (100/100) to the top of the table.

### 6. Flash Confirmation & Updated Review State
![Flash Confirmation](<screenshots/page 6.png>)

After form submission via the Post/Redirect/Get pattern, Flask displays a green confirmation flash banner at the top, opens the updated 85/100 review panel for `STU-102`, highlights the active row in the table, and resets the form for the next entry.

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
│   ├── page 1.png
│   ├── page 2.png
│   ├── page 3.png
│   ├── page 4.png
│   ├── page 5.png
│   └── page 6.png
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