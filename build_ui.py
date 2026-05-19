import os

def read_js(filename):
    with open(filename, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    js_lines = []
    in_js = False
    for line in lines:
        if '<script>' in line:
            in_js = True
        if in_js:
            js_lines.append(line)
        if '</script>' in line:
            pass
    return ''.join(js_lines)

index_js = read_js('templates/index.html')
dashboard_js = read_js('templates/dashboard.html')

INDEX_HTML = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>CareerPulse AI - Resume Intelligence</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet">
  <style>
    * {{ box-sizing: border-box; }}
    :root {{
      --primary: #4F46E5;
      --primary-dark: #4338CA;
      --secondary: #0EA5E9;
      --background: #F8FAFC;
      --surface: #FFFFFF;
      --text: #0F172A;
      --muted: #64748B;
      --faint: #94A3B8;
      --line: #E2E8F0;
      --green: #10B981;
      --green-soft: #D1FAE5;
      --red: #EF4444;
      --red-soft: #FEE2E2;
      --amber: #F59E0B;
      --amber-soft: #FEF3C7;
      --blue-soft: #E0E7FF;
      --sidebar: 280px;
      --radius: 12px;
    }}
    body {{
      margin: 0;
      min-height: 100vh;
      background: var(--background);
      color: var(--text);
      font-family: 'Inter', sans-serif;
      font-size: 14px;
      line-height: 1.5;
    }}
    button, input, textarea, select {{ font: inherit; }}
    button {{ cursor: pointer; transition: all 0.2s ease; }}
    button:disabled {{ cursor: not-allowed; opacity: 0.6; }}
    .material-symbols-outlined {{
      font-variation-settings: "FILL" 0, "wght" 450, "GRAD" 0, "opsz" 24;
      vertical-align: middle;
      font-size: 20px;
    }}
    .app-shell {{ min-height: 100vh; display: flex; }}
    .sidebar {{
      position: fixed;
      inset: 0 auto 0 0;
      width: var(--sidebar);
      background: rgba(255, 255, 255, 0.7);
      backdrop-filter: blur(20px);
      border-right: 1px solid var(--line);
      padding: 32px 20px;
      display: flex;
      flex-direction: column;
      z-index: 10;
    }}
    .brand {{ display: flex; align-items: center; gap: 14px; padding: 0 8px 40px; }}
    .brand-mark {{
      width: 42px;
      height: 42px;
      border-radius: 10px;
      background: linear-gradient(135deg, var(--primary), #7C3AED);
      color: #fff;
      display: grid;
      place-items: center;
      flex: none;
      box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3);
    }}
    h1, h2, h3, p {{ margin: 0; }}
    h1 {{ color: var(--text); font-size: 20px; font-weight: 800; letter-spacing: -0.02em; }}
    h2 {{ color: var(--text); font-size: 28px; font-weight: 800; letter-spacing: -0.02em; }}
    h3 {{ color: var(--text); font-size: 16px; font-weight: 700; }}
    .eyebrow {{ color: var(--primary); font-size: 12px; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; margin-bottom: 4px; }}
    .subtle {{ color: var(--muted); }}
    .nav {{ display: grid; gap: 6px; }}
    .nav-button {{
      width: 100%;
      border: 0;
      background: transparent;
      color: var(--muted);
      padding: 12px 16px;
      border-radius: 8px;
      text-align: left;
      display: flex;
      align-items: center;
      gap: 12px;
      font-weight: 600;
      transition: all 0.2s;
    }}
    .nav-button:hover {{ background: rgba(79, 70, 229, 0.05); color: var(--primary); }}
    .nav-button.active {{
      background: var(--blue-soft);
      color: var(--primary);
      font-weight: 700;
    }}
    .sidebar-action {{
      margin-top: auto;
      width: 100%;
      border: 0;
      border-radius: 8px;
      background: linear-gradient(135deg, var(--primary), #7C3AED);
      color: #fff;
      padding: 14px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      box-shadow: 0 4px 12px rgba(79, 70, 229, 0.2);
    }}
    .sidebar-action:hover {{ transform: translateY(-1px); box-shadow: 0 6px 16px rgba(79, 70, 229, 0.3); }}
    .workspace {{
      margin-left: var(--sidebar);
      width: calc(100% - var(--sidebar));
      min-height: 100vh;
    }}
    .topbar {{
      position: sticky;
      top: 0;
      z-index: 5;
      height: 72px;
      background: rgba(248, 250, 252, 0.8);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--line);
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 40px;
    }}
    #topbar-title {{ font-size: 18px; }}
    .content {{ max-width: 1200px; margin: 0 auto; padding: 40px; }}
    .view {{ display: none; animation: fadeIn 0.4s ease; }}
    .view.active {{ display: block; }}
    @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: translateY(0); }} }}
    .page-head {{ margin-bottom: 32px; }}
    .grid {{ display: grid; grid-template-columns: repeat(12, 1fr); gap: 24px; }}
    .span-3 {{ grid-column: span 3; }}
    .span-4 {{ grid-column: span 4; }}
    .span-5 {{ grid-column: span 5; }}
    .span-6 {{ grid-column: span 6; }}
    .span-7 {{ grid-column: span 7; }}
    .span-8 {{ grid-column: span 8; }}
    .span-9 {{ grid-column: span 9; }}
    .span-12 {{ grid-column: span 12; }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: 0 1px 3px rgba(0,0,0,0.05);
      overflow: hidden;
      transition: transform 0.2s, box-shadow 0.2s;
    }}
    .card:hover {{ box-shadow: 0 4px 20px rgba(0,0,0,0.08); }}
    .card-head {{
      padding: 20px 24px;
      border-bottom: 1px solid var(--line);
      display: flex;
      align-items: center;
      justify-content: space-between;
      background: #FAFAFA;
    }}
    .card-body {{ padding: 24px; }}
    .button {{
      border: 1px solid transparent;
      border-radius: 8px;
      height: 40px;
      padding: 0 16px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      font-weight: 600;
    }}
    .button.primary {{ background: var(--primary); color: #fff; box-shadow: 0 2px 4px rgba(79, 70, 229, 0.2); }}
    .button.primary:hover {{ background: var(--primary-dark); }}
    .button.secondary {{ background: var(--secondary); color: #fff; }}
    .button.ghost {{ background: #fff; color: var(--text); border-color: var(--line); }}
    .button.ghost:hover {{ background: #F8FAFC; }}
    .button.soft {{ background: var(--blue-soft); color: var(--primary); }}
    .button.full {{ width: 100%; }}
    .button-row {{ display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
    .input, .textarea, .select {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      color: var(--text);
      outline: none;
      padding: 12px 16px;
      transition: border-color 0.2s, box-shadow 0.2s;
    }}
    .input:focus, .textarea:focus, .select:focus {{
      border-color: var(--primary);
      box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
    }}
    .textarea {{ min-height: 200px; resize: vertical; }}
    .dropzone {{
      min-height: 280px;
      border: 2px dashed var(--line);
      background: #FAFAFA;
      border-radius: var(--radius);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      text-align: center;
      gap: 16px;
      position: relative;
      padding: 40px;
      transition: all 0.3s ease;
    }}
    .dropzone:hover, .dropzone.drag-over {{
      border-color: var(--primary);
      background: var(--blue-soft);
    }}
    .dropzone input[type="file"] {{ position: absolute; inset: 0; opacity: 0; cursor: pointer; }}
    .upload-icon {{
      width: 64px;
      height: 64px;
      border-radius: 16px;
      background: #fff;
      color: var(--primary);
      display: grid;
      place-items: center;
      box-shadow: 0 4px 12px rgba(0,0,0,0.05);
      transition: transform 0.3s;
    }}
    .dropzone:hover .upload-icon {{ transform: scale(1.05) translateY(-5px); }}
    .upload-icon .material-symbols-outlined {{ font-size: 32px; }}
    .selected-files {{ display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; }}
    .chip, .status-pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      border-radius: 20px;
      padding: 6px 12px;
      font-size: 12px;
      font-weight: 600;
    }}
    .chip {{ background: #F1F5F9; color: var(--muted); border: 1px solid var(--line); }}
    .chip.primary {{ background: var(--blue-soft); color: var(--primary); border: 1px solid #C7D2FE; }}
    .status-pill.done {{ color: #065F46; background: var(--green-soft); border: 1px solid #A7F3D0; }}
    .status-pill.fail {{ color: #991B1B; background: var(--red-soft); border: 1px solid #FECACA; }}
    .status-pill.work {{ color: #92400E; background: var(--amber-soft); border: 1px solid #FDE68A; }}
    .progress {{ height: 8px; border-radius: 4px; background: var(--line); overflow: hidden; }}
    .progress > span {{ display: block; height: 100%; width: var(--value, 0%); background: var(--bar, var(--primary)); transition: width 1s ease; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ padding: 16px 24px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: middle; }}
    th {{ color: var(--muted); background: #FAFAFA; font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; }}
    tr:hover td {{ background: #FAFAFA; }}
    .file-cell {{ display: flex; align-items: center; gap: 12px; color: var(--text); font-weight: 600; }}
    .file-cell .material-symbols-outlined {{ color: var(--primary); }}
    .table-actions {{ display: flex; justify-content: flex-end; gap: 8px; }}
    .queue-list {{ display: grid; gap: 16px; }}
    .queue-item {{ display: grid; gap: 8px; }}
    .queue-row {{ display: flex; align-items: center; justify-content: space-between; gap: 12px; }}
    .queue-name {{ color: var(--text); font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .empty-state {{ color: var(--muted); text-align: center; padding: 32px; }}
    .score-container {{ position: relative; width: 160px; height: 160px; margin: 0 auto; }}
    .score-svg {{ transform: rotate(-90deg); width: 100%; height: 100%; }}
    .score-bg {{ fill: none; stroke: var(--line); stroke-width: 8; }}
    .score-bar {{
      fill: none; stroke: var(--primary); stroke-width: 8; stroke-linecap: round;
      stroke-dasharray: 440; stroke-dashoffset: calc(440 - (440 * var(--score, 0)) / 100);
      transition: stroke-dashoffset 1s ease-out;
    }}
    .score-text {{
      position: absolute; inset: 0; display: flex; flex-direction: column;
      align-items: center; justify-content: center;
    }}
    .score-text strong {{ font-size: 48px; font-weight: 800; color: var(--text); line-height: 1; }}
    .metric-row {{ display: grid; gap: 8px; }}
    .metric-label {{ display: flex; justify-content: space-between; font-size: 13px; font-weight: 500; color: var(--muted); }}
    .metric-label strong {{ color: var(--text); }}
    .benchmarks {{ display: grid; gap: 20px; }}
    .analysis-list {{ list-style: none; padding: 0; margin: 0; display: grid; gap: 16px; }}
    .analysis-list li {{
      display: flex; gap: 12px; color: var(--text); background: #FAFAFA; padding: 16px; border-radius: 8px;
      border-left: 4px solid var(--dot, var(--primary));
    }}
    .insight-card {{
      background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 16px;
      border-top: 4px solid var(--primary);
      box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }}
    .insight-card strong {{ display: block; margin-bottom: 8px; color: var(--text); font-size: 15px; }}
    .keyword-cloud {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .keyword {{ padding: 6px 12px; border-radius: 20px; background: var(--blue-soft); color: var(--primary); font-size: 13px; font-weight: 600; }}
    .keyword.matched {{ background: var(--green-soft); color: #065F46; }}
    .keyword.missing {{ background: var(--red-soft); color: #991B1B; }}
    .resume-output {{
      border: 1px solid var(--line);
      border-radius: var(--radius);
      padding: 32px;
      min-height: 400px;
      white-space: pre-wrap;
      line-height: 1.8;
      background: #fff;
      color: var(--text);
      font-family: inherit;
    }}
    .resume-edit {{
      display: none;
      min-height: 400px;
      font-family: monospace;
      line-height: 1.6;
    }}
    .spinner {{
      width: 18px; height: 18px; border: 2px solid rgba(255,255,255,0.3);
      border-top-color: #fff; border-radius: 50%; animation: spin 0.8s linear infinite;
    }}
    .spinner.dark {{ border-color: var(--line); border-top-color: var(--primary); }}
    @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
    .toast {{
      position: fixed; right: 24px; bottom: 24px; z-index: 50; display: none;
      padding: 16px 20px; border-radius: 10px; background: #1E293B; color: #fff;
      box-shadow: 0 10px 25px rgba(0,0,0,0.2);
      font-weight: 500; align-items: center; gap: 12px;
      animation: slideUp 0.3s ease;
    }}
    .toast.visible {{ display: flex; }}
    @keyframes slideUp {{ from {{ transform: translateY(20px); opacity: 0; }} to {{ transform: translateY(0); opacity: 1; }} }}
    @media (max-width: 1024px) {{
      .span-3, .span-4, .span-5, .span-6, .span-7, .span-8, .span-9 {{ grid-column: span 12; }}
    }}
    @media (max-width: 768px) {{
      .app-shell {{ flex-direction: column; }}
      .sidebar {{ position: static; width: 100%; border-right: none; border-bottom: 1px solid var(--line); padding: 20px; }}
      .workspace {{ margin-left: 0; width: 100%; }}
      .topbar {{ padding: 0 20px; }}
      .content {{ padding: 20px; }}
      th:nth-child(2), td:nth-child(2) {{ display: none; }}
    }}
  </style>
</head>
<body>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark"><span class="material-symbols-outlined">psychology</span></div>
        <div>
          <h1>CareerPulse AI</h1>
        </div>
      </div>
      <nav class="nav">
        <button class="nav-button active" data-view-button="upload"><span class="material-symbols-outlined">cloud_upload</span>Upload Resume</button>
        <button class="nav-button" data-view-button="analysis"><span class="material-symbols-outlined">analytics</span>Analysis</button>
        <button class="nav-button" data-view-button="match"><span class="material-symbols-outlined">fact_check</span>ATS Match</button>
        <button class="nav-button" data-view-button="rewrite"><span class="material-symbols-outlined">edit_document</span>Rewrite</button>
        <a class="nav-button" href="/dashboard"><span class="material-symbols-outlined">history</span>History Dashboard</a>
      </nav>
      <button class="sidebar-action" id="new-analysis-btn"><span class="material-symbols-outlined">add_circle</span>New Analysis</button>
    </aside>

    <div class="workspace">
      <header class="topbar">
        <h2 id="topbar-title">Resume Upload Center</h2>
        <div class="button-row">
          <span class="chip primary" id="active-file-label">No resume selected</span>
          <button class="button ghost" id="refresh-table-btn"><span class="material-symbols-outlined">refresh</span></button>
        </div>
      </header>

      <main class="content">
        <section class="view active" id="view-upload">
          <div class="page-head">
            <p class="eyebrow">Step 1</p>
            <h2>Upload your resumes</h2>
            <p class="subtle">Upload PDF, DOCX, or TXT files to begin the AI analysis process.</p>
          </div>
          <div class="grid">
            <div class="span-8 card">
              <div class="card-body">
                <form id="resume-form" class="dropzone">
                  <input id="resume-input" name="resume" type="file" accept=".pdf,.docx,.txt" multiple>
                  <div class="upload-icon"><span class="material-symbols-outlined">cloud_upload</span></div>
                  <div>
                    <h3>Drag & drop resumes here</h3>
                    <p class="subtle">Or click to browse files (PDF, DOCX, TXT)</p>
                  </div>
                  <button class="button primary" type="button" id="browse-btn">Browse Files</button>
                  <div class="selected-files" id="selected-files"></div>
                </form>
              </div>
              <div class="card-head">
                <h3>Upload Queue</h3>
                <div class="button-row">
                  <button class="button ghost" id="clear-files-btn">Clear</button>
                  <button class="button primary" id="analyze-btn">Analyze Selected</button>
                </div>
              </div>
              <div style="overflow-x:auto">
                <table>
                  <thead>
                    <tr>
                      <th>File Name</th>
                      <th>Size</th>
                      <th>Status</th>
                      <th style="text-align:right">Actions</th>
                    </tr>
                  </thead>
                  <tbody id="upload-table">
                    <tr><td colspan="4" class="empty-state">No files selected.</td></tr>
                  </tbody>
                </table>
              </div>
            </div>

            <div class="span-4 card">
              <div class="card-head">
                <h3>Processing Status</h3>
                <span class="status-pill" id="queue-count">Idle</span>
              </div>
              <div class="card-body">
                <div class="queue-list" id="queue-list">
                  <p class="empty-state">Upload resumes to see progress.</p>
                </div>
              </div>
            </div>

            <div class="span-12 card" style="background: linear-gradient(135deg, var(--primary), #7C3AED); color: #fff;">
              <div class="card-body" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:20px;">
                <div>
                  <h3 style="color:#fff; font-size:20px;">Want to match against a specific job?</h3>
                  <p style="color:rgba(255,255,255,0.8); margin-top:4px;">Paste a job description and run an ATS alignment check.</p>
                </div>
                <button class="button" style="background:#fff; color:var(--primary);" id="jump-match-btn">Go to ATS Match</button>
              </div>
            </div>
          </div>
        </section>

        <section class="view" id="view-analysis">
          <div class="page-head">
            <p class="eyebrow">Analysis Dashboard</p>
            <h2 id="analysis-title">Resume Results</h2>
            <p class="subtle" id="analysis-summary">A complete breakdown of your resume's performance.</p>
          </div>
          <div class="grid">
            <div class="span-4 card">
              <div class="card-head"><h3>Overall Score</h3></div>
              <div class="card-body" style="text-align:center;">
                <div class="score-container">
                  <svg class="score-svg" viewBox="0 0 160 160">
                    <circle class="score-bg" cx="80" cy="80" r="70"></circle>
                    <circle class="score-bar" id="resume-score-ring" cx="80" cy="80" r="70" style="--score:0"></circle>
                  </svg>
                  <div class="score-text">
                    <strong id="resume-score">0</strong>
                    <span class="subtle" style="font-size:12px;">out of 100</span>
                  </div>
                </div>
                <h3 id="score-grade" style="margin-top:16px; color:var(--primary);">Pending</h3>
                
                <div class="benchmarks" style="margin-top:24px; text-align:left;">
                  <div class="metric-row">
                    <div class="metric-label"><span>Readability</span><strong id="readability-label">0%</strong></div>
                    <div class="progress"><span id="readability-bar" style="--value:0%"></span></div>
                  </div>
                  <div class="metric-row">
                    <div class="metric-label"><span>Impact Score</span><strong id="impact-label">0%</strong></div>
                    <div class="progress"><span id="impact-bar" style="--value:0%"></span></div>
                  </div>
                </div>
              </div>
            </div>

            <div class="span-8 grid">
              <div class="span-12 card">
                <div class="card-head"><h3>Key Strengths</h3><span class="status-pill done">Positive</span></div>
                <div class="card-body">
                  <div class="grid" id="strength-cards" style="grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap:16px;"></div>
                </div>
              </div>
              <div class="span-12 card">
                <div class="card-head"><h3>Areas for Improvement</h3><span class="status-pill fail">Needs Work</span></div>
                <div class="card-body">
                  <ul class="analysis-list" id="weakness-list" style="--dot:var(--red)"></ul>
                </div>
              </div>
            </div>

            <div class="span-8 card">
              <div class="card-head"><h3>Actionable Suggestions</h3><button class="button soft" data-view-button="rewrite">Auto-Rewrite</button></div>
              <div class="card-body">
                <ul class="analysis-list" id="suggestion-list" style="--dot:var(--amber)"></ul>
              </div>
            </div>

            <div class="span-4 grid">
              <div class="span-12 card">
                <div class="card-body">
                  <p class="eyebrow">Recommended Role</p>
                  <h3 id="recommended-role" style="font-size:18px;">Not assessed</h3>
                  <p class="subtle" id="ats-scannability" style="margin-top:8px;">ATS Scannability: N/A</p>
                </div>
              </div>
              <div class="span-12 card">
                <div class="card-head"><h3>Keyword Suggestions</h3></div>
                <div class="card-body">
                  <div class="keyword-cloud" id="keyword-suggestions"></div>
                </div>
              </div>
              <div class="span-12 card" style="background:#F8FAFC;">
                <div class="card-body">
                  <p class="eyebrow">Market Benchmarks</p>
                  <div class="benchmarks" style="margin-top:16px">
                    <div class="metric-row">
                      <div class="metric-label"><span>Experience Match</span><strong id="bench-exp">0%</strong></div>
                      <div class="progress"><span id="bench-exp-bar" style="--value:0%"></span></div>
                    </div>
                    <div class="metric-row">
                      <div class="metric-label"><span>Skill Density</span><strong id="bench-skill">0%</strong></div>
                      <div class="progress"><span id="bench-skill-bar" style="--value:0%"></span></div>
                    </div>
                    <div class="metric-row">
                      <div class="metric-label"><span>Education Relevance</span><strong id="bench-edu">0%</strong></div>
                      <div class="progress"><span id="bench-edu-bar" style="--value:0%"></span></div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section class="view" id="view-match">
          <div class="page-head">
            <p class="eyebrow">ATS Compatibility</p>
            <h2>Job Description Match</h2>
            <p class="subtle" id="match-file-label">Compare your resume against a specific job posting.</p>
          </div>
          <div class="grid">
            <div class="span-4 card">
              <div class="card-head"><h3>Target Job Description</h3><button class="button ghost" id="clear-jd-btn">Clear</button></div>
              <div class="card-body">
                <textarea class="textarea" id="job-description-match" placeholder="Paste the job requirements here..."></textarea>
                <button class="button primary full" id="ats-btn" style="margin-top:16px">Run Match Analysis</button>
              </div>
            </div>
            <div class="span-8 grid">
              <div class="span-5 card">
                <div class="card-head"><h3>Match Score</h3></div>
                <div class="card-body" style="text-align:center;">
                  <div class="score-container" style="width:120px; height:120px;">
                    <svg class="score-svg" viewBox="0 0 160 160">
                      <circle class="score-bg" cx="80" cy="80" r="70"></circle>
                      <circle class="score-bar" id="match-score-ring" cx="80" cy="80" r="70" style="--score:0; stroke:var(--secondary);"></circle>
                    </svg>
                    <div class="score-text">
                      <strong id="match-score" style="font-size:32px;">0%</strong>
                    </div>
                  </div>
                  <h3 id="match-grade" style="margin-top:16px;">Waiting</h3>
                  <p class="subtle" id="role-fit-summary" style="margin-top:8px;">Run analysis to see fit.</p>
                </div>
              </div>
              <div class="span-7 card">
                <div class="card-head"><h3>Match Strengths</h3></div>
                <div class="card-body">
                  <div class="queue-list" id="match-strengths"></div>
                </div>
              </div>
              <div class="span-12 card">
                <div class="card-head"><h3>Skill Gaps</h3></div>
                <div class="card-body">
                  <div class="benchmarks" id="skill-gaps"></div>
                </div>
              </div>
              <div class="span-6 card">
                <div class="card-head"><h3>Matched Keywords</h3></div>
                <div class="card-body"><div class="keyword-cloud" id="matched-keywords"></div></div>
              </div>
              <div class="span-6 card">
                <div class="card-head"><h3>Missing Keywords</h3></div>
                <div class="card-body"><div class="keyword-cloud" id="missing-keywords"></div></div>
              </div>
              <div class="span-12 card">
                <div class="card-head"><h3>Improvement Suggestions</h3></div>
                <div class="card-body"><ul class="analysis-list" id="match-suggestions"></ul></div>
              </div>
            </div>
          </div>
        </section>

        <section class="view" id="view-rewrite">
          <div class="page-head">
            <p class="eyebrow">AI Rewriter</p>
            <h2>Resume Builder</h2>
            <p class="subtle" id="rewrite-file-label">Generate an optimized version of your resume.</p>
          </div>
          <div class="grid">
            <div class="span-4 card">
              <div class="card-head"><h3>Settings</h3></div>
              <div class="card-body">
                <label class="subtle" style="display:block; margin-bottom:8px; font-weight:600;">Template Style</label>
                <select class="select" id="template-select">
                  <option value="modern">Modern</option>
                  <option value="minimal">Minimal</option>
                  <option value="ats">ATS-Optimized</option>
                </select>
                <button class="button primary full" id="generate-btn" style="margin-top:24px;">Generate Resume</button>
                
                <div style="margin-top:32px; padding-top:24px; border-top:1px solid var(--line);">
                  <label class="subtle" style="display:block; margin-bottom:8px; font-weight:600;">Selected Template</label>
                  <span class="chip primary" id="template-badge">Modern</span>
                </div>
              </div>
            </div>
            <div class="span-8 card">
              <div class="card-head">
                <h3>Generated Output</h3>
                <div class=\"button-row\">
                  <button class=\"button ghost\" id=\"edit-btn\">Edit</button>
                  <button class=\"button ghost\" id=\"copy-btn\">Copy</button>
                  <button class=\"button ghost\" id=\"download-txt-btn\">TXT</button>
                  <button class=\"button soft\" id=\"download-pdf-btn\">PDF</button>
                </div>
              </div>
              <div class="card-body">
                <div class="resume-output" id="resume-output">Your generated resume will appear here.</div>
                <textarea class="textarea resume-edit" id="resume-edit"></textarea>
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  </div>

  <div class="toast" id="toast"><span class="material-symbols-outlined">info</span><span id="toast-msg"></span></div>

  <!-- The original job description textarea for syncing -->
  <textarea id="job-description" style="display:none;"></textarea>

{index_js}
'''

with open('templates/index.html', 'w', encoding='utf-8') as f:
    f.write(INDEX_HTML)

print("Done generating index.html")
