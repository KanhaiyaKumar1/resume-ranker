# 🎯 ResumeRank — AI Resume Ranking & Parsing System

An AI-powered system that automatically parses resumes and ranks candidates based on how well they match a given Job Description.

> **No external AI APIs used** — all logic runs locally using Python.

---

## Features

- Upload 50–100 resumes at once (PDF, DOCX, TXT)
- Extracts: Name, Email, Phone, Skills, Experience, Education, Location
- Ranks candidates using a weighted scoring algorithm
- Clean Streamlit dashboard with score breakdown
- CSV export of results
- FastAPI backend with auto-generated Swagger docs

---

## Tech Stack

| Layer    | Technology                         |
|----------|------------------------------------|
| Backend  | Python, FastAPI, Uvicorn           |
| Frontend | Streamlit                          |
| Parsing  | pdfplumber (PDF), python-docx (DOCX), regex |
| Ranking  | Custom TF-IDF + keyword matching   |

---

## Scoring Algorithm

| Factor       | Weight | How it's calculated                                      |
|--------------|--------|----------------------------------------------------------|
| Skills Match | 50%    | Keyword overlap (70%) + TF-IDF cosine similarity (30%)  |
| Experience   | 25%    | Candidate years vs JD required years                    |
| Education    | 10%    | Degree level vs JD requirement                          |
| Location     | 15%    | City match / remote preference                          |

```
Final Score = (skill_score × 0.50) + (exp_score × 0.25) +
              (edu_score × 0.10)  + (loc_score × 0.15)
```

---

## Project Structure

```
resume-ranker/
├── api.py              ← FastAPI backend (routes + file extraction)
├── parser.py           ← Resume parsing (name, email, skills, etc.)
├── ranker.py           ← Scoring & ranking engine
├── app.py              ← Streamlit UI (dashboard)
├── requirements.txt
├── README.md
└── sample_resumes/     ← 3 sample resumes for testing
    ├── rahul_sharma.txt
    ├── ankit_verma.txt
    └── priya_singh.txt
```

---

## Setup & Run

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd resume-ranker
```

### 2. Create virtual environment

```bash
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start FastAPI backend

```bash
uvicorn api:app --reload --port 8000
```

### 5. Start Streamlit UI (new terminal)

```bash
streamlit run app.py
```

### 6. Open in browser

```
Streamlit UI  →  http://localhost:8501
API Docs      →  http://localhost:8000/docs
```

---

## Testing with Sample Resumes

Use the resumes in `/sample_resumes/` and paste this JD:

```
We are looking for a Python Developer with 3+ years of experience.
Required skills: Python, Django, REST API, SQL, AWS, Docker, Git.
Location: Bangalore.
```

**Expected ranking:** Rahul Sharma > Ankit Verma > Priya Singh

---

## API Endpoints

| Method | Endpoint   | Description                    |
|--------|------------|--------------------------------|
| GET    | `/`        | API status                     |
| GET    | `/health`  | Health check                   |
| POST   | `/analyze` | Rank resumes against a JD      |
| GET    | `/docs`    | Swagger UI (auto-generated)    |

### POST `/analyze`

```bash
curl -X POST http://localhost:8000/analyze \
  -F "job_description=Python developer with Django and AWS" \
  -F "resumes=@rahul_sharma.txt" \
  -F "resumes=@ankit_verma.txt"
```

---

## Demo

> Screenshots showing the Streamlit dashboard and ranking results are in `/screenshots/`.



## Screenshots

### FastAPI Swagger UI
![FastAPI Docs](screenshots/01_API.png)

### Main Dashboard
![Dashboard](screenshots/02_dashboard.png)

### Ranked Candidates
![Ranked Cards](screenshots/03_ranked_cards.png)

### Summary Table
![Summary Table](screenshots/04_summary_table.png)

### Score Breakdown
![Score Breakdown](screenshots/05_score_breakdown.png)
