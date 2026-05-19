from dotenv import load_dotenv
load_dotenv()

from pathlib import Path

from flask import Flask, request, render_template, jsonify, send_file, redirect, make_response, url_for, g
from werkzeug.utils import secure_filename
from resume_parser import extract_text
from ai_analyzer import analyze_resume, generate_improved_resume, ats_match_resume
from auth import (
    JWT_COOKIE_NAME,
    create_access_token,
    get_current_user,
    hash_password,
    jwt_required,
    verify_password,
)
from models import ResumeAnalysis, User, db
import io
import os
import re

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 24 * 1024 * 1024
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-development-secret-key-before-production")
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", app.config["SECRET_KEY"])
app.config["JWT_EXPIRATION_DAYS"] = int(os.getenv("JWT_EXPIRATION_DAYS", "7"))
app.config["JWT_COOKIE_SECURE"] = os.getenv("JWT_COOKIE_SECURE", "false").lower() == "true"
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{Path(__file__).with_name('resume_analyzer.db').as_posix()}",
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

ALLOWED_EXTENSIONS = {"pdf", "txt", "docx"}


with app.app_context():
    db.create_all()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _error_payload(message, status=400):
    return jsonify({
        "score": 0,
        "summary": message,
        "strengths": [],
        "weaknesses": [],
        "suggestions": [],
    }), status


def _extract_resume_text(file):
    if not file or file.filename == "":
        raise ValueError("No resume file received.")
    if not allowed_file(file.filename):
        raise ValueError("Unsupported file type. Upload PDF, DOCX, or TXT.")

    text = extract_text(file)
    if not text or len(text.strip()) < 50:
        raise ValueError("Could not extract enough text from the resume.")
    return text


def _request_data():
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form


def _issue_auth_response(user, redirect_to=None):
    token = create_access_token(user.id)
    if request.is_json:
        return jsonify({"token": token, "user": user.to_dict()}), 200

    response = make_response(redirect(redirect_to or url_for("upload_resume")))
    response.set_cookie(
        JWT_COOKIE_NAME,
        token,
        max_age=app.config["JWT_EXPIRATION_DAYS"] * 24 * 60 * 60,
        httponly=True,
        secure=app.config["JWT_COOKIE_SECURE"],
        samesite="Lax",
    )
    return response


def _store_resume_analysis(file, result):
    user = getattr(g, "current_user", None) or get_current_user()
    if not user:
        print("No current user found.")
        return

    try:
        score_val = result.get("score", 0)
        if score_val is None:
            score_val = 0
        if isinstance(score_val, str):
            import re
            match = re.search(r'\d+', score_val)
            score_val = int(match.group()) if match else 0
        score = max(0, min(100, int(score_val)))
        
        resume = ResumeAnalysis(
            user_id=user.id,
            file_name=secure_filename(file.filename or "resume") or "resume",
            resume_score=score,
            analysis_result=result,
        )
        db.session.add(resume)
        db.session.commit()
    except Exception as e:
        print(f"Database Error storing resume: {e}")
        db.session.rollback()


def _progress_message(resumes):
    if len(resumes) < 2:
        return "Analyze at least two resumes to see score progress."

    latest = resumes[0].resume_score
    previous = resumes[1].resume_score
    if latest > previous:
        return f"Your resume score improved from {previous} -> {latest}"
    if latest < previous:
        return f"Your resume score changed from {previous} -> {latest}"
    return f"Your resume score stayed steady at {latest}"


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "GET":
        return render_template("signup.html")

    data = _request_data()
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or not email or not password:
        message = "Name, email, and password are required."
        if request.is_json:
            return jsonify({"error": message}), 400
        return render_template("signup.html", error=message), 400
    if len(password) < 8:
        message = "Password must be at least 8 characters."
        if request.is_json:
            return jsonify({"error": message}), 400
        return render_template("signup.html", error=message), 400
    if User.query.filter_by(email=email).first():
        message = "An account with this email already exists."
        if request.is_json:
            return jsonify({"error": message}), 409
        return render_template("signup.html", error=message), 409

    user = User(name=name, email=email, password_hash=hash_password(password))
    db.session.add(user)
    db.session.commit()
    return _issue_auth_response(user, request.args.get("next"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    data = _request_data()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    user = User.query.filter_by(email=email).first()

    if not user or not verify_password(password, user.password_hash):
        message = "Invalid email or password."
        if request.is_json:
            return jsonify({"error": message}), 401
        return render_template("login.html", error=message), 401

    return _issue_auth_response(user, request.args.get("next"))


@app.route("/logout", methods=["GET", "POST"])
def logout():
    response = make_response(redirect(url_for("login")))
    response.delete_cookie(JWT_COOKIE_NAME)
    return response


@app.route("/dashboard")
@jwt_required
def dashboard():
    return render_template("dashboard.html", user=g.current_user)


@app.route("/user_resumes")
@jwt_required
def user_resumes():
    resumes = (
        ResumeAnalysis.query.filter_by(user_id=g.current_user.id)
        .order_by(ResumeAnalysis.upload_date.desc(), ResumeAnalysis.id.desc())
        .all()
    )
    return jsonify({
        "resumes": [resume.to_dict() for resume in resumes],
        "progress": _progress_message(resumes),
    })


@app.route("/resume/<int:resume_id>", methods=["DELETE"])
@jwt_required
def delete_resume(resume_id):
    resume = ResumeAnalysis.query.filter_by(id=resume_id, user_id=g.current_user.id).first()
    if not resume:
        return jsonify({"error": "Resume not found or unauthorized."}), 404
    try:
        db.session.delete(resume)
        db.session.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Failed to delete resume."}), 500


@app.route("/", methods=["GET", "POST"])
@jwt_required
def upload_resume():
    if request.method == "POST":
        file = request.files.get("resume")
        try:
            text = _extract_resume_text(file)
        except ValueError as exc:
            return _error_payload(str(exc), 400)

        result = analyze_resume(text)
        _store_resume_analysis(file, result)
        return jsonify(result)

    return render_template("index.html")


@app.route("/analyze-batch", methods=["POST"])
@jwt_required
def analyze_batch():
    files = request.files.getlist("resumes")
    if not files:
        single = request.files.get("resume")
        files = [single] if single else []
    if not files:
        return jsonify({"error": "No resume files received.", "results": []}), 400

    results = []
    for file in files:
        filename = secure_filename(file.filename or "resume")
        try:
            text = _extract_resume_text(file)
            analysis = analyze_resume(text)
            _store_resume_analysis(file, analysis)
            results.append({
                "filename": filename,
                "status": "completed",
                "analysis": analysis,
            })
        except ValueError as exc:
            results.append({
                "filename": filename,
                "status": "failed",
                "error": str(exc),
            })
        except Exception as exc:
            results.append({
                "filename": filename,
                "status": "failed",
                "error": f"Analysis failed: {str(exc)}",
            })

    ok_count = sum(1 for item in results if item["status"] == "completed")
    return jsonify({
        "results": results,
        "completed": ok_count,
        "failed": len(results) - ok_count,
    }), 200 if ok_count else 400


@app.route("/generate", methods=["POST"])
@jwt_required
def generate():
    file = request.files.get("resume")
    template_type = request.form.get("template_type", "modern")

    if template_type not in ("modern", "minimal", "ats"):
        return jsonify({"error": "Invalid template type."}), 400

    try:
        text = _extract_resume_text(file)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    result = generate_improved_resume(text, template_type)
    return jsonify(result)


@app.route("/ats-match", methods=["POST"])
@jwt_required
def ats_match():
    file = request.files.get("resume")
    job_description = request.form.get("job_description", "").strip()

    if not job_description or len(job_description) < 30:
        return jsonify({"error": "Please provide a job description of at least 30 characters."}), 400

    try:
        text = _extract_resume_text(file)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    result = ats_match_resume(text, job_description)
    return jsonify(result)


@app.route("/download-pdf", methods=["POST"])
@jwt_required
def download_pdf():
    resume_text = request.form.get("resume_text", "").strip()
    if not resume_text:
        return jsonify({"error": "No resume text provided."}), 400

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
        from reportlab.lib.enums import TA_LEFT

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
        )

        styles = getSampleStyleSheet()
        style_name = ParagraphStyle(
            "Name",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#0F4C81"),
            alignment=TA_LEFT,
            spaceAfter=4,
        )
        style_contact = ParagraphStyle(
            "Contact",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#42474F"),
            spaceAfter=10,
        )
        style_section = ParagraphStyle(
            "Section",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#2D4ADD"),
            spaceBefore=12,
            spaceAfter=4,
            letterSpacing=1.4,
        )
        style_body = ParagraphStyle(
            "Body",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            textColor=colors.HexColor("#1A1C1E"),
            spaceAfter=2,
        )
        style_bullet = ParagraphStyle(
            "Bullet",
            parent=style_body,
            leftIndent=14,
            firstLineIndent=-8,
            spaceAfter=3,
        )

        story = []
        section_re = re.compile(r"^[A-Z][A-Z\s&/]{3,}$")
        is_first = True

        for i, line in enumerate(resume_text.splitlines()):
            trimmed = line.strip()
            if not trimmed:
                story.append(Spacer(1, 4))
                continue

            safe_line = trimmed.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            if is_first:
                story.append(Paragraph(safe_line, style_name))
                is_first = False
            elif i <= 3 and not section_re.match(trimmed) and any(char in trimmed for char in ["@", "|", ","]):
                story.append(Paragraph(safe_line, style_contact))
            elif section_re.match(trimmed):
                story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#C2C7D1"), spaceAfter=4))
                story.append(Paragraph(safe_line, style_section))
            elif trimmed.startswith("- "):
                story.append(Paragraph("- " + safe_line[2:], style_bullet))
            else:
                story.append(Paragraph(safe_line, style_body))

        doc.build(story)
        buffer.seek(0)

        return send_file(
            buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="improved_resume.pdf",
        )
    except ImportError:
        return jsonify({"error": "reportlab is not installed. Run: pip install reportlab"}), 500
    except Exception as exc:
        return jsonify({"error": f"PDF generation failed: {str(exc)}"}), 500


if __name__ == "__main__":
    app.run(debug=True)
