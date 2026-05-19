from google import genai
import os
import json
import re
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-2.5-flash"


def _parse_json(raw: str) -> dict:
    """Strip markdown fences and parse JSON, with fallback regex extraction."""
    raw = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    raw = re.sub(r"\s*```$", "", raw).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise


def _normalize_analysis(result: dict) -> dict:
    result.setdefault("score", 0)
    result.setdefault("summary", "No summary available.")
    result.setdefault("strengths", [])
    result.setdefault("weaknesses", [])
    result.setdefault("suggestions", [])
    result.setdefault("keyword_suggestions", [])
    result.setdefault("recommended_role", "Role fit unavailable")
    result.setdefault("readability_score", 0)
    result.setdefault("impact_score", 0)
    result.setdefault("ats_scannability", "Not assessed")
    result.setdefault(
        "market_benchmarks",
        {
            "experience_match": 0,
            "skill_density": 0,
            "education_relevance": 0,
        },
    )
    result.setdefault("salary_insight", "Not enough signal for a compensation insight.")
    return result


def _normalize_match(result: dict) -> dict:
    result.setdefault("match_score", 0)
    result.setdefault("matched_keywords", [])
    result.setdefault("missing_keywords", [])
    result.setdefault("suggestions", [])
    result.setdefault("match_strengths", [])
    result.setdefault("skill_gaps", [])
    result.setdefault("role_fit_summary", "No match summary available.")
    return result


def analyze_resume(text: str) -> dict:
    prompt = f"""
Analyze this resume and return ONLY valid JSON. No markdown, no code fences, no explanation.
Return exactly this structure:
{{
  "score": <integer 0-100>,
  "summary": "<one sentence summary>",
  "strengths": ["<point>", "<point>", "<point>"],
  "weaknesses": ["<point>", "<point>", "<point>"],
  "suggestions": ["<point>", "<point>", "<point>"],
  "keyword_suggestions": ["<skill or keyword>", ...],
  "recommended_role": "<best-fit role title>",
  "readability_score": <integer 0-100>,
  "impact_score": <integer 0-100>,
  "ats_scannability": "<short label such as High, Medium, or Low scannability>",
  "market_benchmarks": {{
    "experience_match": <integer 0-100>,
    "skill_density": <integer 0-100>,
    "education_relevance": <integer 0-100>
  }},
  "salary_insight": "<one concise market positioning sentence>"
}}

Rules:
- keyword_suggestions should be concise ATS keywords that appear useful but underrepresented.
- recommended_role should be inferred from the resume only.
- Do not invent companies, dates, degrees, certifications, or work history.
- Keep every list to 3-6 items.

Resume:
{text}
"""
    try:
        response = client.models.generate_content(model=MODEL, contents=prompt)
        return _normalize_analysis(_parse_json(response.text))
    except json.JSONDecodeError:
        return _normalize_analysis({
            "score": 0,
            "summary": "Could not parse AI response.",
            "strengths": [],
            "weaknesses": [],
            "suggestions": [],
        })
    except Exception as e:
        return _normalize_analysis({
            "score": 0,
            "summary": f"Error: {str(e)}",
            "strengths": [],
            "weaknesses": [],
            "suggestions": [],
        })


def ats_match_resume(resume_text: str, job_description: str) -> dict:
    prompt = f"""
You are an ATS (Applicant Tracking System) expert. Compare the resume against the job description and return ONLY valid JSON. No markdown, no code fences, no explanation.

Return exactly this structure:
{{
  "match_score": <integer 0-100>,
  "matched_keywords": ["<keyword>", ...],
  "missing_keywords": ["<keyword>", ...],
  "suggestions": ["<actionable suggestion>", ...],
  "match_strengths": [
    {{"title": "<strength title>", "detail": "<specific evidence>", "impact": <integer -20 to 20>}}
  ],
  "skill_gaps": [
    {{"keyword": "<missing or weak requirement>", "status": "<gap|partial|verified>", "match": <integer 0-100>, "detail": "<specific explanation>"}}
  ],
  "role_fit_summary": "<one sentence explaining the fit>"
}}

Rules:
- match_score reflects how well the resume aligns with the job description keywords and requirements.
- matched_keywords: important skills/tools/qualifications found in both resume and JD.
- missing_keywords: important skills/tools/qualifications in JD but not found in resume.
- suggestions: 3-5 specific, actionable ways to improve ATS alignment.
- Keep keyword lists concise, max 10 items each.
- match_strengths should include 2-4 concrete positive overlaps.
- skill_gaps should include 3-5 gaps or partial matches ordered by importance.
- Do not invent resume facts.

Job Description:
{job_description}

Resume:
{resume_text}
"""
    try:
        response = client.models.generate_content(model=MODEL, contents=prompt)
        return _normalize_match(_parse_json(response.text))
    except json.JSONDecodeError:
        return _normalize_match({
            "match_score": 0,
            "matched_keywords": [],
            "missing_keywords": [],
            "suggestions": ["Could not parse AI response. Please try again."],
        })
    except Exception as e:
        return _normalize_match({
            "match_score": 0,
            "matched_keywords": [],
            "missing_keywords": [],
            "suggestions": [f"Error: {str(e)}"],
        })


_TEMPLATE_INSTRUCTIONS = {
    "modern": """
Template style: MODERN
- Use a clean, contemporary layout with clear visual hierarchy.
- Start with a strong professional summary (2-3 sentences) highlighting key achievements.
- Use action verbs and quantifiable metrics wherever possible.
- Include sections: SUMMARY, EXPERIENCE, SKILLS, PROJECTS, EDUCATION.
- Bullet points should be achievement-focused, not duty-focused.
- Keep it 1-2 pages worth of content.
""",
    "minimal": """
Template style: MINIMAL
- Ultra-concise and clean - every word must earn its place.
- No professional summary section; let experience speak directly.
- Include sections: EXPERIENCE, SKILLS, EDUCATION, PROJECTS if relevant.
- Maximum 3 bullet points per role/project, only the most impactful.
- Strip filler language, weak verbs, and generic phrases.
- Aim for a tight, 1-page worth of content.
""",
    "ats": """
Template style: ATS-OPTIMIZED
- Designed to pass Applicant Tracking Systems with maximum keyword density.
- Use standard, ATS-friendly section names: WORK EXPERIENCE, TECHNICAL SKILLS, EDUCATION, CERTIFICATIONS, PROJECTS.
- Avoid tables, columns, special characters - plain linear text only.
- Spell out acronyms at least once, for example "Machine Learning (ML)".
- Include a TECHNICAL SKILLS section with comma-separated keywords grouped by category.
- Use standard date formats, for example "Jan 2023 - Dec 2024".
- Repeat important keywords from the job naturally throughout bullet points.
""",
}


def generate_improved_resume(text: str, template_type: str = "modern") -> dict:
    template_instructions = _TEMPLATE_INSTRUCTIONS.get(template_type, _TEMPLATE_INSTRUCTIONS["modern"])

    prompt = f"""
You are an expert resume writer. Rewrite the resume below into a significantly improved version.

{template_instructions}

Universal Rules, apply to all templates:
- Fix weaknesses and apply resume best practices.
- Add quantifiable metrics to project/experience descriptions where possible.
- Keep only relevant information and remove redundant or unprofessional content.
- Format clearly with ALL-CAPS section headers, for example EDUCATION, EXPERIENCE, SKILLS, PROJECTS.
- Start with the person's name on the first line, then contact info on the second line.
- Use "- " bullet points for all list items.
- Do NOT use markdown, asterisks, bold markers, or special formatting - plain text only.
- Preserve all real information. Do not invent new facts, companies, dates, or credentials.

Resume to rewrite:
{text}
"""
    try:
        response = client.models.generate_content(model=MODEL, contents=prompt)
        improved = response.text.strip()
        return {"improved_resume": improved, "template_type": template_type}
    except Exception as e:
        return {"error": f"Failed to generate resume: {str(e)}"}
