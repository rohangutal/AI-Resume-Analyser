# AI Resume Analyser

AI Resume Analyser is a Flask web application that helps users review, score, and improve resumes with AI-powered feedback. It supports resume uploads, ATS-style analysis, job-description matching, improved resume generation, authentication, and PDF export.

## Features

- User signup and login with hashed passwords and JWT cookies.
- Resume parsing for PDF, DOCX, and TXT files.
- AI resume scoring, strengths, weaknesses, and improvement suggestions.
- Job-description matching with keyword and skill-gap feedback.
- AI-generated improved resumes in multiple styles.
- PDF export for generated resumes.
- SQLite-backed analysis history for local development.

## Tech Stack

- Python
- Flask
- Flask-SQLAlchemy
- Google GenAI
- PyPDF2
- python-docx
- ReportLab
- bcrypt
- PyJWT

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a `.env` file with your local secrets:

```env
GOOGLE_API_KEY=your_google_api_key
SECRET_KEY=change-this-secret
JWT_SECRET_KEY=change-this-jwt-secret
```

Run the app:

```powershell
python app.py
```

The local SQLite database and uploaded resumes are intentionally ignored by Git.
