# AI Resume Analyser - Project Explanation

This document provides a comprehensive overview **AI Resume Analyser** project. It explains my work, features implemented, and tools used in this project.

## 1. Project Overview
The **AI Resume Analyser** is a full-stack web application designed to help job seekers optimize their resumes for both human recruiters and Applicant Tracking Systems (ATS). The system allows users to upload their resumes, leverages advanced generative AI to analyze the content, and provides actionable feedback, scores, and rewritten, improved versions of the resume.

## 2. Key Features Implemented

Here are the main functionalities you built into the system:

*   **User Authentication & Authorization:** Secure signup and login system using hashed passwords and JSON Web Tokens (JWT). Each user has a personalized, protected dashboard.
*   **Resume Parsing & Text Extraction:** The system supports multiple file formats (`.pdf`, `.docx`, `.txt`). It extracts raw text, using OCR (Optical Character Recognition) as a fallback if a PDF is image-based.
*   **AI-Powered Resume Analysis:** Using the Gemini API, the system evaluates resumes to provide:
    *   A score out of 100.
    *   Identified strengths and weaknesses.
    *   Actionable suggestions for improvement.
    *   ATS scannability ratings and market benchmarks.
*   **Batch Analysis:** Users can upload multiple resumes at once to analyze them in a single batch, streamlining the process.
*   **ATS Job Matcher:** Users can paste a job description, and the AI will compare the resume against it, highlighting matched keywords, missing skills, and detailed skill gaps.
*   **AI Resume Rewriting / Generation:** The system can automatically rewrite the user's resume into three different template styles:
    *   *Modern:* Clean, contemporary layout with professional summaries.
    *   *Minimal:* Ultra-concise, focusing heavily on experience.
    *   *ATS-Optimized:* Maximizes keyword density for ATS passing.
*   **PDF Download Generator:** Users can download their newly AI-improved resume as a neatly formatted, professionally styled PDF file directly from the app.
*   **Dashboard & Progress Tracking:** The database saves past analyses so users can track how their resume score improves over time.

## 3. Technology Stack & Tools Used

I built this application using a modern, robust technology stack:

### Backend
*   **Python:** The core programming language used for all backend logic.
*   **Flask:** A lightweight and flexible Python web framework used to build the web server and handle API routing.
*   **Google GenAI (Gemini 2.5 Flash):** The Large Language Model (LLM) used to process, analyze, and generate text for the resume feedback and rewriting features.

### Database & Data Management
*   **SQLite:** A lightweight, serverless relational database used for local development and storing user data.
*   **Flask-SQLAlchemy:** An Object Relational Mapper (ORM) that allowed you to interact with the database using Python objects instead of raw SQL queries (defining `User` and `ResumeAnalysis` models).

### Security & Authentication
*   **Bcrypt:** Used to securely hash and salt user passwords before storing them in the database.
*   **PyJWT:** Used to generate and decode JSON Web Tokens, storing them in secure HTTP-only cookies to keep users logged in across page reloads.

### Document Processing
*   **PyPDF2 & python-docx:** Used to programmatically extract text from uploaded PDF and DOCX files.
*   **pdf2image & pytesseract (OCR):** Advanced fallback mechanisms to read text from scanned PDFs or images.
*   **ReportLab:** A powerful library used to programmatically draw and generate the downloaded PDF files with proper fonts, styling, and layouts.

### Frontend
*   **HTML / CSS / JavaScript:** Used to build the user interface, utilizing modern design trends like glassmorphism and the Inter font for a professional SaaS look.
*   **Jinja2 Templating:** Used within Flask to render dynamic HTML pages based on backend data.

## 4. System Architecture & Workflow

If asked how the system works step-by-step, explain this workflow:

1.  **Upload:** The user logs in and uploads a document.
2.  **Parsing (`resume_parser.py`):** The backend intercepts the file. Depending on the extension, it uses `PyPDF2` or `python-docx` to extract the raw text. 
3.  **Prompt Engineering (`ai_analyzer.py`):** The extracted text is injected into a highly specific "prompt." This prompt instructs the Gemini AI to act as a resume expert, evaluates the text, and demands the response in strict JSON format.
4.  **AI Processing:** The Gemini API processes the request and returns the JSON payload containing the scores, strengths, and missing keywords.
5.  **Storage (`app.py` & `models.py`):** The Flask server parses the JSON response, links it to the logged-in user, and saves it in the SQLite database.
6.  **Display:** The frontend fetches this data and dynamically renders the charts, metrics, and suggestions for the user to see.

## 5. Potential Talking Points 
*   **Structured AI Outputs:** Mention how you handled AI unreliability by writing regex/JSON-parsing fallback logic (`_parse_json`) to ensure the AI's output never broke the application.
*   **Security Best Practices:** Emphasize that you didn't store raw passwords, but rather used `bcrypt` to hash them, and used secure, HTTP-only cookies for JWT auth.
*   **OCR Fallback:** Highlight the fact that your text extraction doesn't just fail on image-based PDFs; it smartly falls back to Tesseract OCR to read the images.
