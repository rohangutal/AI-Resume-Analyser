from dotenv import load_dotenv
load_dotenv()

from pathlib import Path
from datetime import datetime, timezone

from flask import Flask, request, render_template, jsonify, send_file, redirect, make_response, url_for, g
from werkzeug.utils import secure_filename
from sqlalchemy import inspect, text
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
import json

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


def _ensure_schema():
    db.create_all()
    inspector = inspect(db.engine)
    columns = {column["name"] for column in inspector.get_columns("resumes")}
    additions = []
    if "ats_match_result" not in columns:
        additions.append("ADD COLUMN ats_match_result JSON")
    if "ats_job_description" not in columns:
        additions.append("ADD COLUMN ats_job_description TEXT")
    if "ats_match_date" not in columns:
        additions.append("ADD COLUMN ats_match_date DATETIME")
    for addition in additions:
        db.session.execute(text(f"ALTER TABLE resumes {addition}"))
    if additions:
        db.session.commit()


with app.app_context():
    _ensure_schema()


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
        return resume
    except Exception as e:
        print(f"Database Error storing resume: {e}")
        db.session.rollback()
        return None


def _store_ats_match(file, result, job_description):
    user = getattr(g, "current_user", None) or get_current_user()
    if not user:
        return None

    filename = secure_filename(file.filename or "resume") or "resume"
    resume = (
        ResumeAnalysis.query.filter_by(user_id=user.id, file_name=filename)
        .order_by(ResumeAnalysis.upload_date.desc(), ResumeAnalysis.id.desc())
        .first()
    )
    if not resume:
        resume = (
            ResumeAnalysis.query.filter_by(user_id=user.id)
            .order_by(ResumeAnalysis.upload_date.desc(), ResumeAnalysis.id.desc())
            .first()
        )
    if not resume:
        return None

    try:
        resume.ats_match_result = result
        resume.ats_job_description = job_description
        resume.ats_match_date = datetime.now(timezone.utc)
        db.session.commit()
        return resume
    except Exception as e:
        print(f"Database Error storing ATS match: {e}")
        db.session.rollback()
        return None


def _payload_to_dict(raw):
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return {}


def _safe_pdf_text(value):
    return str(value or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _add_header_footer(canvas, doc):
    canvas.saveState()
    # Draw a thin top bar with brand color (Deep Indigo: #4F46E5)
    canvas.setFillColor(colors.HexColor("#4F46E5"))
    canvas.rect(0, doc.pagesize[1] - 6, doc.pagesize[0], 6, stroke=0, fill=1)
    
    # Draw top header text
    canvas.setFont("Helvetica-Bold", 7.5)
    canvas.setFillColor(colors.HexColor("#6B7280"))
    canvas.drawString(doc.leftMargin, doc.pagesize[1] - 22, "CAREERPULSE AI  |  RESUME INTELLIGENCE REPORT")
    
    # Header line
    canvas.setStrokeColor(colors.HexColor("#E5E7EB"))
    canvas.setLineWidth(0.5)
    canvas.line(doc.leftMargin, doc.pagesize[1] - 28, doc.pagesize[0] - doc.rightMargin, doc.pagesize[1] - 28)
    
    # Draw footer line
    canvas.line(doc.leftMargin, 40, doc.pagesize[0] - doc.rightMargin, 40)
    
    # Draw footer
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#9CA3AF"))
    canvas.drawString(doc.leftMargin, 26, "CONFIDENTIAL  •  Generated by CareerPulse AI Resume Analyser")
    canvas.drawRightString(doc.pagesize[0] - doc.rightMargin, 26, f"Page {doc.page}")
    canvas.restoreState()


def _make_progress_bar(value_pct, width=120, height=6, filled_color="#4F46E5", empty_color="#E5E7EB"):
    from reportlab.platypus import Table, TableStyle
    from reportlab.lib import colors
    try:
        val = max(0, min(100, int(value_pct)))
    except (TypeError, ValueError):
        val = 0
    filled_width = max(1, (val / 100.0) * width)
    empty_width = max(1, width - filled_width)
    
    pb_table = Table(
        [["", ""]],
        colWidths=[filled_width, empty_width],
        rowHeights=[height]
    )
    pb_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), colors.HexColor(filled_color)),
        ("BACKGROUND", (1, 0), (1, 0), colors.HexColor(empty_color)),
        ("PADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    return pb_table


def _make_card(elements, border_color="#E5E7EB", bg_color="#FFFFFF", left_border_color=None, left_border_width=4, padding=12, width_cm=17.6):
    from reportlab.platypus import Table, TableStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    t_style = [
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg_color)),
        ("PADDING", (0, 0), (-1, -1), padding),
        ("TOPPADDING", (0, 0), (-1, -1), padding),
        ("BOTTOMPADDING", (0, 0), (-1, -1), padding),
        ("LEFTPADDING", (0, 0), (-1, -1), padding),
        ("RIGHTPADDING", (0, 0), (-1, -1), padding),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]
    if left_border_color:
        t_style.append(("LINELEFT", (0, 0), (0, -1), left_border_width, colors.HexColor(left_border_color)))
        t_style.append(("LINERIGHT", (0, 0), (-1, -1), 0.5, colors.HexColor(border_color)))
        t_style.append(("LINETOP", (0, 0), (-1, -1), 0.5, colors.HexColor(border_color)))
        t_style.append(("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor(border_color)))
    else:
        t_style.append(("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor(border_color)))
        
    card_table = Table([[elements]], colWidths=[width_cm * cm])
    card_table.setStyle(TableStyle(t_style))
    return card_table


def _make_keyword_chips(keywords, font_style, bg_color="#EEF2FF", text_color="#4F46E5", total_width_cm=17.6, cols=4):
    from reportlab.platypus import Table, TableStyle, Paragraph
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    if not keywords:
        return Paragraph("<font color='#6B7280'>No keywords suggested</font>", font_style)
    
    rows = []
    col_width = (total_width_cm / cols) * cm
    for i in range(0, len(keywords), cols):
        chunk = keywords[i:i + cols]
        row_cells = []
        for kw in chunk:
            chip_p = Paragraph(f"<font color='{text_color}'><b>{_safe_pdf_text(kw)}</b></font>", font_style)
            chip_table = Table([[chip_p]], colWidths=[col_width - 6])
            chip_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg_color)),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor(bg_color)),
            ]))
            row_cells.append(chip_table)
        while len(row_cells) < cols:
            row_cells.append("")
        rows.append(row_cells)
        
    grid_table = Table(rows, colWidths=[col_width] * cols)
    grid_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("PADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    return grid_table


# Make brand colors globally available to header footer callback if needed
from reportlab.lib import colors

def _build_analysis_pdf(result, filename="Resume"):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.7 * cm,
        rightMargin=1.7 * cm,
        topMargin=1.7 * cm,
        bottomMargin=1.7 * cm,
    )
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle("ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=colors.HexColor("#111827"), alignment=TA_LEFT, spaceAfter=2)
    subtitle_style = ParagraphStyle("ReportSubtitle", parent=styles["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#4B5563"), spaceAfter=12)
    
    h1_style = ParagraphStyle("H1Style", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=colors.HexColor("#1E1B4B"), spaceBefore=10, spaceAfter=6)
    h2_style = ParagraphStyle("H2Style", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=colors.HexColor("#312E81"), spaceBefore=6, spaceAfter=4)
    
    body_style = ParagraphStyle("BodyStyle", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=12.5, textColor=colors.HexColor("#1F2937"))
    body_bold = ParagraphStyle("BodyBold", parent=body_style, fontName="Helvetica-Bold")
    body_muted = ParagraphStyle("BodyMuted", parent=body_style, fontSize=8, leading=11, textColor=colors.HexColor("#4B5563"))
    
    bullet_style = ParagraphStyle("BulletStyle", parent=body_style, leftIndent=12, firstLineIndent=-8, spaceAfter=3)
    chip_style = ParagraphStyle("ChipStyle", parent=styles["Normal"], fontName="Helvetica", fontSize=8, leading=10, alignment=TA_CENTER)

    # Date formatting
    date_str = datetime.now().strftime("%B %d, %Y")

    story = []
    
    # Title Section
    story.append(Paragraph("Resume Analysis Report", title_style))
    story.append(Paragraph(f"AI-powered intelligence report for <b>{_safe_pdf_text(filename)}</b> • Generated on {date_str}", subtitle_style))
    story.append(Spacer(1, 4))

    # Parse and clean values safely
    def clean_int(val):
        try:
            return int(val or 0)
        except (ValueError, TypeError):
            return 0

    score = clean_int(result.get("score"))
    readability_score = clean_int(result.get("readability_score"))
    impact_score = clean_int(result.get("impact_score"))
    recommended_role = result.get("recommended_role") or "Role fit unavailable"
    ats_scannability = result.get("ats_scannability") or "Not assessed"
    
    benchmarks = result.get("market_benchmarks") or {}
    experience_match = clean_int(benchmarks.get("experience_match"))
    skill_density = clean_int(benchmarks.get("skill_density"))
    education_relevance = clean_int(benchmarks.get("education_relevance"))
    
    summary = result.get("summary") or "No summary available."
    salary_insight = result.get("salary_insight") or "Not enough signal for a compensation insight."
    
    strengths = result.get("strengths") or []
    weaknesses = result.get("weaknesses") or []
    suggestions = result.get("suggestions") or []
    keyword_suggestions = result.get("keyword_suggestions") or []

    # Overall Score & Core Metrics Dashboard Grid
    score_grade = "GOOD"
    score_grade_color = "#FBBF24"
    if score >= 80:
        score_grade = "EXCELLENT"
        score_grade_color = "#10B981"
    elif score < 60:
        score_grade = "NEEDS WORK"
        score_grade_color = "#F43F5E"
        
    score_num_style = ParagraphStyle("ScoreNum", parent=body_style, fontName="Helvetica-Bold", fontSize=32, leading=36, textColor=colors.HexColor("#FFFFFF"))
    score_card_elements = [
        Paragraph("OVERALL SCORE", ParagraphStyle("ScoreLabel", parent=body_style, fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=colors.HexColor("#C7D2FE"))),
        Spacer(1, 4),
        Paragraph(f"{score}<font size='14' color='#C7D2FE'>/100</font>", score_num_style),
        Spacer(1, 6),
        Table([[Paragraph(f"<font color='{score_grade_color}'><b>{score_grade}</b></font>", ParagraphStyle("ScoreGradeText", parent=body_style, fontSize=8, leading=10, alignment=TA_CENTER))]],
              colWidths=[3.2 * cm],
              style=TableStyle([
                  ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#111827")),
                  ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                  ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                  ("PADDING", (0, 0), (-1, -1), 3),
                  ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#3730A3")),
              ]))
    ]
    card_score = _make_card(score_card_elements, border_color="#3730A3", bg_color="#1E1B4B", width_cm=5.0, padding=12)

    metric_elements = [
        Table([
            [Paragraph("<b>Readability Score</b>", body_style), Paragraph(f"<b>{readability_score}%</b>", ParagraphStyle("RVal", parent=body_style, alignment=TA_RIGHT))]
        ], colWidths=[6.8 * cm, 4.0 * cm], style=TableStyle([("PADDING", (0,0), (-1,-1), 0), ("VALIGN", (0,0), (-1,-1), "MIDDLE")])),
        Spacer(1, 3),
        _make_progress_bar(readability_score, width=306, filled_color="#4F46E5"),
        Spacer(1, 8),

        Table([
            [Paragraph("<b>Impact Score</b>", body_style), Paragraph(f"<b>{impact_score}%</b>", ParagraphStyle("IVal", parent=body_style, alignment=TA_RIGHT))]
        ], colWidths=[6.8 * cm, 4.0 * cm], style=TableStyle([("PADDING", (0,0), (-1,-1), 0), ("VALIGN", (0,0), (-1,-1), "MIDDLE")])),
        Spacer(1, 3),
        _make_progress_bar(impact_score, width=306, filled_color="#0EA5E9"),
        Spacer(1, 8),

        Paragraph(f"<b>Recommended Role:</b> {_safe_pdf_text(recommended_role)}", body_style),
        Spacer(1, 3),
        Paragraph(f"<b>ATS Scannability:</b> {_safe_pdf_text(ats_scannability)}", body_style),
    ]
    card_metrics = _make_card(metric_elements, border_color="#E5E7EB", bg_color="#FAFBFF", width_cm=12.0, padding=12)

    dashboard_table = Table([[card_score, Spacer(0.6 * cm, 0), card_metrics]], colWidths=[5.0 * cm, 0.6 * cm, 12.0 * cm])
    dashboard_table.setStyle(TableStyle([
        ("PADDING", (0, 0), (-1, -1), 0),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(dashboard_table)
    story.append(Spacer(1, 10))

    # Market Benchmarks Section
    story.append(Paragraph("Market Benchmarks", h1_style))
    
    def make_benchmark_card(label, value, fill_color):
        elements = [
            Paragraph(f"<b>{label}</b>", body_style),
            Spacer(1, 4),
            Paragraph(f"<font size='14'><b>{value}%</b></font>", body_bold),
            Spacer(1, 4),
            _make_progress_bar(value, width=130, filled_color=fill_color)
        ]
        return _make_card(elements, border_color="#E4E7FF", bg_color="#FAFBFF", width_cm=5.4, padding=8)

    card_exp = make_benchmark_card("Experience Match", experience_match, "#4F46E5")
    card_skill = make_benchmark_card("Skill Density", skill_density, "#7C3AED")
    card_edu = make_benchmark_card("Education Relevance", education_relevance, "#0EA5E9")

    benchmarks_table = Table([[card_exp, Spacer(0.7 * cm, 0), card_skill, Spacer(0.7 * cm, 0), card_edu]], colWidths=[5.4 * cm, 0.7 * cm, 5.4 * cm, 0.7 * cm, 5.4 * cm])
    benchmarks_table.setStyle(TableStyle([
        ("PADDING", (0, 0), (-1, -1), 0),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(benchmarks_table)
    story.append(Spacer(1, 12))

    # Executive Summary & Salary Insight Card
    summary_elements = [
        Paragraph("<b>Executive Summary</b>", h2_style),
        Spacer(1, 3),
        Paragraph(_safe_pdf_text(summary), body_style),
        Spacer(1, 8),
        Paragraph("<b>Compensation & Salary Insight</b>", h2_style),
        Spacer(1, 3),
        Paragraph(_safe_pdf_text(salary_insight), body_muted)
    ]
    card_summary = _make_card(summary_elements, border_color="#C7D2FE", bg_color="#F5F7FF", left_border_color="#4F46E5", padding=12)
    story.append(card_summary)
    
    story.append(PageBreak())

    # Detailed Findings Section
    story.append(Paragraph("Detailed Findings & AI Recommendations", h1_style))
    
    strength_elements = [
        Paragraph("<b>Strengths</b>", ParagraphStyle("StrTitle", parent=h2_style, textColor=colors.HexColor("#065F46"))),
        Spacer(1, 4),
    ]
    if strengths:
        for s in strengths:
            strength_elements.append(Paragraph(f"<font color='#10B981'>✔</font> {_safe_pdf_text(s)}", bullet_style))
    else:
        strength_elements.append(Paragraph("No major strengths identified.", body_muted))
    card_strengths = _make_card(strength_elements, border_color="#A7F3D0", bg_color="#ECFDF5", left_border_color="#10B981", padding=10)
    story.append(card_strengths)
    story.append(Spacer(1, 10))

    weakness_elements = [
        Paragraph("<b>Weaknesses</b>", ParagraphStyle("WeakTitle", parent=h2_style, textColor=colors.HexColor("#991B1B"))),
        Spacer(1, 4),
    ]
    if weaknesses:
        for w in weaknesses:
            weakness_elements.append(Paragraph(f"<font color='#F43F5E'>✘</font> {_safe_pdf_text(w)}", bullet_style))
    else:
        weakness_elements.append(Paragraph("No significant weaknesses identified.", body_muted))
    card_weaknesses = _make_card(weakness_elements, border_color="#FECACA", bg_color="#FFF1F2", left_border_color="#F43F5E", padding=10)
    story.append(card_weaknesses)
    story.append(Spacer(1, 10))

    sugg_elements = [
        Paragraph("<b>Actionable Suggestions</b>", ParagraphStyle("SuggTitle", parent=h2_style, textColor=colors.HexColor("#92400E"))),
        Spacer(1, 4),
    ]
    if suggestions:
        for sug in suggestions:
            sugg_elements.append(Paragraph(f"<font color='#F59E0B'>➤</font> {_safe_pdf_text(sug)}", bullet_style))
    else:
        sugg_elements.append(Paragraph("No actionable suggestions available.", body_muted))
    card_sugg = _make_card(sugg_elements, border_color="#FEF3C7", bg_color="#FFFBEB", left_border_color="#F59E0B", padding=10)
    story.append(card_sugg)
    story.append(Spacer(1, 10))

    kw_elements = [
        Paragraph("<b>Keyword & Skill Suggestions</b>", ParagraphStyle("KwTitle", parent=h2_style, textColor=colors.HexColor("#075985"))),
        Paragraph("<font color='#0369A1'>ATS-friendly keywords underrepresented in your resume. Integrate these skills naturally.</font>", body_muted),
        Spacer(1, 8),
        _make_keyword_chips(keyword_suggestions, chip_style, bg_color="#E0F2FE", text_color="#0369A1", total_width_cm=16.8, cols=4)
    ]
    card_kw = _make_card(kw_elements, border_color="#BAE6FD", bg_color="#F0F9FF", left_border_color="#0EA5E9", padding=10)
    story.append(card_kw)

    doc.build(story, onFirstPage=_add_header_footer, onLaterPages=_add_header_footer)
    buffer.seek(0)
    return buffer


def _build_ats_pdf(result, filename="Resume"):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.7 * cm,
        rightMargin=1.7 * cm,
        topMargin=1.7 * cm,
        bottomMargin=1.7 * cm,
    )
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle("ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=colors.HexColor("#111827"), alignment=TA_LEFT, spaceAfter=2)
    subtitle_style = ParagraphStyle("ReportSubtitle", parent=styles["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#4B5563"), spaceAfter=12)
    
    h1_style = ParagraphStyle("H1Style", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=colors.HexColor("#0F172A"), spaceBefore=10, spaceAfter=6)
    h2_style = ParagraphStyle("H2Style", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=colors.HexColor("#1E293B"), spaceBefore=6, spaceAfter=4)
    
    body_style = ParagraphStyle("BodyStyle", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=12.5, textColor=colors.HexColor("#1F2937"))
    body_bold = ParagraphStyle("BodyBold", parent=body_style, fontName="Helvetica-Bold")
    body_muted = ParagraphStyle("BodyMuted", parent=body_style, fontSize=8, leading=11, textColor=colors.HexColor("#4B5563"))
    
    bullet_style = ParagraphStyle("BulletStyle", parent=body_style, leftIndent=12, firstLineIndent=-8, spaceAfter=3)
    chip_style = ParagraphStyle("ChipStyle", parent=styles["Normal"], fontName="Helvetica", fontSize=8, leading=10, alignment=TA_CENTER)

    # Date formatting
    date_str = datetime.now().strftime("%B %d, %Y")

    story = []
    
    # Title Section
    story.append(Paragraph("ATS Match Report", title_style))
    story.append(Paragraph(f"Job Description compatibility report for <b>{_safe_pdf_text(filename)}</b> • Generated on {date_str}", subtitle_style))
    story.append(Spacer(1, 4))

    # Parse and clean values safely
    def clean_int(val):
        try:
            return int(val or 0)
        except (ValueError, TypeError):
            return 0

    match_score = clean_int(result.get("match_score"))
    role_fit_summary = result.get("role_fit_summary") or "No match summary available."
    
    matched_keywords = result.get("matched_keywords") or []
    missing_keywords = result.get("missing_keywords") or []
    match_strengths = result.get("match_strengths") or []
    skill_gaps = result.get("skill_gaps") or []
    suggestions = result.get("suggestions") or []

    # Score and Fit Summary Dashboard
    match_grade = "MEDIUM MATCH"
    match_grade_color = "#FBBF24"
    if match_score >= 80:
        match_grade = "HIGH MATCH"
        match_grade_color = "#10B981"
    elif match_score < 50:
        match_grade = "LOW MATCH"
        match_grade_color = "#F43F5E"

    score_num_style = ParagraphStyle("ScoreNum", parent=body_style, fontName="Helvetica-Bold", fontSize=32, leading=36, textColor=colors.HexColor("#FFFFFF"))
    score_card_elements = [
        Paragraph("ATS MATCH SCORE", ParagraphStyle("ScoreLabel", parent=body_style, fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=colors.HexColor("#E0F9FF"))),
        Spacer(1, 4),
        Paragraph(f"{match_score}%", score_num_style),
        Spacer(1, 6),
        Table([[Paragraph(f"<font color='{match_grade_color}'><b>{match_grade}</b></font>", ParagraphStyle("ScoreGradeText", parent=body_style, fontSize=8, leading=10, alignment=TA_CENTER))]],
              colWidths=[3.2 * cm],
              style=TableStyle([
                  ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
                  ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                  ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                  ("PADDING", (0, 0), (-1, -1), 3),
                  ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#0EA5E9")),
              ]))
    ]
    card_score = _make_card(score_card_elements, border_color="#0284C7", bg_color="#0EA5E9", width_cm=5.0, padding=12)

    summary_elements = [
        Paragraph("<b>Role Fit Summary</b>", h2_style),
        Spacer(1, 4),
        Paragraph(_safe_pdf_text(role_fit_summary), body_style),
        Spacer(1, 8),
        Paragraph("<b>Assessment Overview</b>", h2_style),
        Paragraph("This report compares resume keywords, parsed competencies, and match strength metrics against the provided job description requirements.", body_muted)
    ]
    card_fit = _make_card(summary_elements, border_color="#E5E7EB", bg_color="#FAFBFF", width_cm=12.0, padding=12)

    dashboard_table = Table([[card_score, Spacer(0.6 * cm, 0), card_fit]], colWidths=[5.0 * cm, 0.6 * cm, 12.0 * cm])
    dashboard_table.setStyle(TableStyle([
        ("PADDING", (0, 0), (-1, -1), 0),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(dashboard_table)
    story.append(Spacer(1, 10))

    # Keyword Comparison Grid (Matched vs Missing)
    story.append(Paragraph("Keyword Match Analysis", h1_style))

    matched_elements = [
        Paragraph(f"<b>Matched Keywords ({len(matched_keywords)})</b>", ParagraphStyle("MatTitle", parent=h2_style, textColor=colors.HexColor("#065F46"))),
        Spacer(1, 6),
        _make_keyword_chips(matched_keywords, chip_style, bg_color="#D1FAE5", text_color="#065F46", total_width_cm=8.1, cols=2)
    ]
    card_matched = _make_card(matched_elements, border_color="#A7F3D0", bg_color="#ECFDF5", left_border_color="#10B981", width_cm=8.5, padding=10)

    missing_elements = [
        Paragraph(f"<b>Missing Keywords ({len(missing_keywords)})</b>", ParagraphStyle("MisTitle", parent=h2_style, textColor=colors.HexColor("#991B1B"))),
        Spacer(1, 6),
        _make_keyword_chips(missing_keywords, chip_style, bg_color="#FEE2E2", text_color="#991B1B", total_width_cm=8.1, cols=2)
    ]
    card_missing = _make_card(missing_elements, border_color="#FECACA", bg_color="#FFF1F2", left_border_color="#F43F5E", width_cm=8.5, padding=10)

    keywords_table = Table([[card_matched, Spacer(0.6 * cm, 0), card_missing]], colWidths=[8.5 * cm, 0.6 * cm, 8.5 * cm])
    keywords_table.setStyle(TableStyle([
        ("PADDING", (0, 0), (-1, -1), 0),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(keywords_table)
    
    story.append(PageBreak())

    # Match Strengths
    story.append(Paragraph("Match Strengths", h1_style))
    strength_elements = []
    if match_strengths:
        for idx, ms in enumerate(match_strengths):
            if isinstance(ms, dict):
                title = ms.get("title") or "Strength"
                detail = ms.get("detail") or ""
                impact = clean_int(ms.get("impact"))
                strength_elements.append(Paragraph(f"<b>{idx+1}. {_safe_pdf_text(title)}</b> (Impact: <font color='#10B981'><b>+{impact}</b></font>)", body_bold))
                if detail:
                    strength_elements.append(Paragraph(_safe_pdf_text(detail), ParagraphStyle("SubText", parent=body_style, leftIndent=10, textColor=colors.HexColor("#4B5563"))))
                strength_elements.append(Spacer(1, 4))
    else:
        strength_elements.append(Paragraph("No concrete match strengths identified.", body_muted))
    card_strengths = _make_card(strength_elements, border_color="#A7F3D0", bg_color="#ECFDF5", left_border_color="#10B981", padding=10)
    story.append(card_strengths)
    story.append(Spacer(1, 10))

    # Skill Gap Analysis Table
    story.append(Paragraph("Detailed Requirement & Skill Gaps", h1_style))
    
    if skill_gaps:
        table_data = [[
            Paragraph("<b>Requirement</b>", ParagraphStyle("Th1", parent=body_style, fontName="Helvetica-Bold", fontSize=8)),
            Paragraph("<b>Status</b>", ParagraphStyle("Th2", parent=body_style, fontName="Helvetica-Bold", fontSize=8, alignment=TA_CENTER)),
            Paragraph("<b>Match</b>", ParagraphStyle("Th3", parent=body_style, fontName="Helvetica-Bold", fontSize=8, alignment=TA_CENTER)),
            Paragraph("<b>Detailed Analysis</b>", ParagraphStyle("Th4", parent=body_style, fontName="Helvetica-Bold", fontSize=8))
        ]]
        
        for gap in skill_gaps:
            if isinstance(gap, dict):
                kw = gap.get("keyword") or "Skill/Requirement"
                status = (gap.get("status") or "gap").lower()
                match = clean_int(gap.get("match"))
                detail = gap.get("detail") or "Requirement discrepancy noted."
                
                status_text = "Gap"
                status_color = "#B91C1C"
                status_bg = "#FEE2E2"
                if status == "verified":
                    status_text = "Verified"
                    status_color = "#047857"
                    status_bg = "#D1FAE5"
                elif status == "partial":
                    status_text = "Partial"
                    status_color = "#D97706"
                    status_bg = "#FEF3C7"
                    
                status_badge = Table([[Paragraph(f"<font color='{status_color}'><b>{status_text}</b></font>", ParagraphStyle("BadgeT", parent=body_style, fontSize=7.5, leading=9, alignment=TA_CENTER))]],
                                     colWidths=[2.0 * cm],
                                     style=TableStyle([
                                         ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(status_bg)),
                                         ("PADDING", (0,0), (-1,-1), 2),
                                         ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor(status_color)),
                                         ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                                         ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                     ]))
                
                match_col_elements = [
                    _make_progress_bar(match, width=60, filled_color="#0EA5E9"),
                    Spacer(1, 2),
                    Paragraph(f"{match}%", ParagraphStyle("MatchPctText", parent=body_style, fontSize=7.5, leading=9, alignment=TA_CENTER))
                ]
                
                table_data.append([
                    Paragraph(f"<b>{_safe_pdf_text(kw)}</b>", body_style),
                    status_badge,
                    match_col_elements,
                    Paragraph(_safe_pdf_text(detail), body_style)
                ])
                
        gap_table = Table(table_data, colWidths=[3.2 * cm, 2.4 * cm, 2.2 * cm, 9.8 * cm])
        gap_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
            ("TOPPADDING", (0, 0), (-1, 0), 6),
            ("LINEBELOW", (0, 0), (-1, 0), 1, colors.HexColor("#CBD5E1")),
            ("LINEBELOW", (0, 1), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("PADDING", (0, 1), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(gap_table)
    else:
        story.append(Paragraph("No gaps or qualifications analyzed.", body_muted))
        
    story.append(Spacer(1, 10))

    sugg_elements = [
        Paragraph("<b>ATS Alignment Suggestions</b>", ParagraphStyle("SuggTitle", parent=h2_style, textColor=colors.HexColor("#92400E"))),
        Spacer(1, 4),
    ]
    if suggestions:
        for sug in suggestions:
            sugg_elements.append(Paragraph(f"<font color='#F59E0B'>➤</font> {_safe_pdf_text(sug)}", bullet_style))
    else:
        sugg_elements.append(Paragraph("No improvement suggestions available.", body_muted))
    card_sugg = _make_card(sugg_elements, border_color="#FEF3C7", bg_color="#FFFBEB", left_border_color="#F59E0B", padding=10)
    story.append(card_sugg)

    doc.build(story, onFirstPage=_add_header_footer, onLaterPages=_add_header_footer)
    buffer.seek(0)
    return buffer


def _analysis_pdf_buffer(result, filename="Resume"):
    return _build_analysis_pdf(result, filename)


def _ats_pdf_buffer(result, filename="Resume"):
    return _build_ats_pdf(result, filename)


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
        resume = _store_resume_analysis(file, result)
        payload = dict(result)
        if resume:
            payload["resume_id"] = resume.id
        return jsonify(payload)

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
            resume = _store_resume_analysis(file, analysis)
            results.append({
                "filename": filename,
                "status": "completed",
                "analysis": analysis,
                "resume_id": resume.id if resume else None,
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
    resume = _store_ats_match(file, result, job_description)
    payload = dict(result)
    if resume:
        payload["resume_id"] = resume.id
    return jsonify(payload)


@app.route("/download-analysis-pdf", methods=["POST"])
@jwt_required
def download_analysis_pdf():
    data = request.get_json(silent=True) or request.form
    result = _payload_to_dict(data.get("analysis_result"))
    filename = data.get("filename") or "resume"
    if not result:
        return jsonify({"error": "No analysis result provided."}), 400
    try:
        buffer = _analysis_pdf_buffer(result, filename)
        return send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name="resume_analysis_report.pdf")
    except Exception as exc:
        return jsonify({"error": f"PDF generation failed: {str(exc)}"}), 500


@app.route("/resume/<int:resume_id>/analysis-pdf")
@jwt_required
def download_stored_analysis_pdf(resume_id):
    resume = ResumeAnalysis.query.filter_by(id=resume_id, user_id=g.current_user.id).first()
    if not resume:
        return jsonify({"error": "Resume not found or unauthorized."}), 404
    try:
        buffer = _analysis_pdf_buffer(resume.analysis_result or {}, resume.file_name)
        return send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name=f"{resume.file_name}_analysis.pdf")
    except Exception as exc:
        return jsonify({"error": f"PDF generation failed: {str(exc)}"}), 500


@app.route("/download-ats-pdf", methods=["POST"])
@jwt_required
def download_ats_pdf():
    data = request.get_json(silent=True) or request.form
    result = _payload_to_dict(data.get("ats_result"))
    filename = data.get("filename") or "resume"
    if not result:
        return jsonify({"error": "No ATS match result provided."}), 400
    try:
        buffer = _ats_pdf_buffer(result, filename)
        return send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name="ats_match_report.pdf")
    except Exception as exc:
        return jsonify({"error": f"PDF generation failed: {str(exc)}"}), 500


@app.route("/resume/<int:resume_id>/ats-pdf")
@jwt_required
def download_stored_ats_pdf(resume_id):
    resume = ResumeAnalysis.query.filter_by(id=resume_id, user_id=g.current_user.id).first()
    if not resume:
        return jsonify({"error": "Resume not found or unauthorized."}), 404
    if not resume.ats_match_result:
        return jsonify({"error": "No ATS match analysis found for this resume."}), 404
    try:
        buffer = _ats_pdf_buffer(resume.ats_match_result or {}, resume.file_name)
        return send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name=f"{resume.file_name}_ats_match.pdf")
    except Exception as exc:
        return jsonify({"error": f"PDF generation failed: {str(exc)}"}), 500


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
