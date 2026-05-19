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

dash_js = read_js('templates/dashboard.html')

DASH_HTML = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Dashboard - CareerPulse AI</title>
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
    h1, h2, h3, p {{ margin: 0; }}
    h1 {{ color: var(--text); font-size: 20px; font-weight: 800; letter-spacing: -0.02em; }}
    h2 {{ color: var(--text); font-size: 28px; font-weight: 800; letter-spacing: -0.02em; }}
    h3 {{ color: var(--text); font-size: 16px; font-weight: 700; }}
    a {{ text-decoration: none; }}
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
      background: #F1F5F9;
      color: var(--text);
      padding: 14px;
      font-weight: 600;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
    }}
    .sidebar-action:hover {{ background: #E2E8F0; color: var(--red); }}
    .workspace {{ margin-left: var(--sidebar); width: calc(100% - var(--sidebar)); min-height: 100vh; }}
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
    .content {{ max-width: 1200px; margin: 0 auto; padding: 40px; }}
    .grid {{ display: grid; grid-template-columns: repeat(12, 1fr); gap: 24px; }}
    .span-3 {{ grid-column: span 3; }}
    .span-4 {{ grid-column: span 4; }}
    .span-5 {{ grid-column: span 5; }}
    .span-6 {{ grid-column: span 6; }}
    .span-7 {{ grid-column: span 7; }}
    .span-8 {{ grid-column: span 8; }}
    .span-12 {{ grid-column: span 12; }}
    .page-head {{ display: flex; justify-content: space-between; align-items: flex-end; gap: 20px; margin-bottom: 32px; }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: 0 1px 3px rgba(0,0,0,0.05);
      overflow: hidden;
      transition: transform 0.2s, box-shadow 0.2s;
    }}
    .card:hover {{ box-shadow: 0 4px 20px rgba(0,0,0,0.08); }}
    .card-head {{ padding: 20px 24px; border-bottom: 1px solid var(--line); display: flex; align-items: center; justify-content: space-between; gap: 12px; background: #FAFAFA; }}
    .card-body {{ padding: 24px; }}
    .button {{
      border: 1px solid var(--line);
      border-radius: 8px;
      height: 40px;
      padding: 0 16px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      font-weight: 600;
      background: #fff;
      color: var(--text);
    }}
    .button:hover {{ background: #F8FAFC; }}
    .button-row {{ display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
    .chip, .status-pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      border-radius: 20px;
      padding: 6px 12px;
      font-size: 12px;
      font-weight: 600;
    }}
    .status-pill.done {{ color: #065F46; background: var(--green-soft); border: 1px solid #A7F3D0; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ padding: 16px 24px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: middle; }}
    th {{ color: var(--muted); background: #FAFAFA; font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; }}
    tr:hover td {{ background: #FAFAFA; }}
    .table-actions {{ display: flex; justify-content: flex-end; gap: 8px; }}
    .empty-state {{ color: var(--muted); text-align: center; padding: 32px; }}
    .score-value {{ color: var(--primary); font-size: 48px; font-weight: 800; line-height: 1; letter-spacing: -0.02em; }}
    .analysis-list {{ list-style: none; padding: 0; margin: 0; display: grid; gap: 16px; }}
    .analysis-list li {{
      display: flex; gap: 12px; color: var(--text); background: #FAFAFA; padding: 16px; border-radius: 8px;
      border-left: 4px solid var(--primary);
    }}
    .modal {{
      position: fixed;
      inset: 0;
      z-index: 50;
      display: none;
      align-items: center;
      justify-content: center;
      background: rgba(15, 23, 42, 0.6);
      backdrop-filter: blur(4px);
      padding: 24px;
      animation: fadeIn 0.2s ease;
    }}
    @keyframes fadeIn {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
    .modal.open {{ display: flex; }}
    .modal-panel {{
      width: min(960px, 100%);
      max-height: 90vh;
      overflow: auto;
      background: #fff;
      border-radius: 16px;
      border: 1px solid var(--line);
      box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
      animation: slideUp 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    }}
    @keyframes slideUp {{ from {{ transform: translateY(20px); opacity: 0; }} to {{ transform: translateY(0); opacity: 1; }} }}
    
    /* Score Ring Inside Modal */
    .score-container {{ position: relative; width: 120px; height: 120px; margin: 0 auto; }}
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
    .score-text strong {{ font-size: 32px; font-weight: 800; color: var(--text); line-height: 1; }}
    
    @media (max-width: 1024px) {{
      .span-3, .span-4, .span-5, .span-6, .span-7, .span-8 {{ grid-column: span 12; }}
    }}
    @media (max-width: 768px) {{
      .app-shell {{ flex-direction: column; }}
      .sidebar {{ position: static; width: 100%; border-right: none; border-bottom: 1px solid var(--line); padding: 20px; }}
      .workspace {{ margin-left: 0; width: 100%; }}
      .topbar {{ padding: 0 20px; }}
      .content {{ padding: 20px; }}
      th:nth-child(3), td:nth-child(3) {{ display: none; }}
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
        <a class="nav-button" href="/"><span class="material-symbols-outlined">cloud_upload</span>Analyzer</a>
        <a class="nav-button active" href="/dashboard"><span class="material-symbols-outlined">history</span>History</a>
      </nav>
      <a class="sidebar-action" href="/logout"><span class="material-symbols-outlined">logout</span>Logout</a>
    </aside>

    <div class="workspace">
      <header class="topbar">
        <h2>Resume History</h2>
        <div class="button-row">
          <span class="chip">{{ user.name }}</span>
          <button class="button" id="refresh-btn"><span class="material-symbols-outlined">refresh</span></button>
        </div>
      </header>

      <main class="content">
        <div class="page-head">
          <div>
            <p class="eyebrow">Dashboard</p>
            <h2>Resume History Dashboard</h2>
            <p class="subtle">Review saved analyses and track your score improvement.</p>
          </div>
        </div>

        <div class="grid">
          <section class="span-4 card"
            style="background: linear-gradient(135deg, var(--primary), #7C3AED); color: #fff; border: none;">
            <div class="card-head" style="background: transparent; border-bottom: 1px solid rgba(255,255,255,0.2);">
              <span class="eyebrow" style="color: #fff;">Progress Tracking</span>
            </div>
            <div class="card-body">
              <div class="score-value" id="latest-score" style="color: #fff;">0</div>
              <p style="color: rgba(255,255,255,0.8); margin-top: 8px;" id="progress-message">Loading progress...</p>
            </div>
          </section>

          <section class="span-8 card">
            <div class="card-head">
              <h3>Uploaded Resumes</h3>
              <span class="status-pill done" id="resume-count">0 saved</span>
            </div>
            <div style="overflow-x:auto">
              <table>
                <thead>
                  <tr>
                    <th>File Name</th>
                    <th>Score</th>
                    <th>Upload Date</th>
                    <th style="text-align:right">Actions</th>
                  </tr>
                </thead>
                <tbody id="resume-table">
                  <tr><td colspan="4" class="empty-state">Loading saved resumes.</td></tr>
                </tbody>
              </table>
            </div>
          </section>
        </div>
      </main>
    </div>
  </div>

  <div class="modal" id="analysis-modal" aria-hidden="true">
    <section class="modal-panel">
      <div class="card-head" style="position: sticky; top: 0; z-index: 10;">
        <div>
          <p class="eyebrow">Full Analysis</p>
          <h3 id="modal-title" style="font-size: 20px;">Resume analysis</h3>
        </div>
        <button class="button" id="close-modal"><span class="material-symbols-outlined">close</span></button>
      </div>
      <div class="card-body">
        <p class="subtle" id="modal-summary" style="font-size: 15px; margin-bottom: 24px;"></p>
        <div class="grid">
          <div class="span-4 card">
            <div class="card-head"><h3>Overall Score</h3></div>
            <div class="card-body" style="text-align: center;">
              <div class="score-container">
                <svg class="score-svg" viewBox="0 0 160 160">
                  <circle class="score-bg" cx="80" cy="80" r="70"></circle>
                  <circle class="score-bar" id="modal-score-ring" cx="80" cy="80" r="70" style="--score:0"></circle>
                </svg>
                <div class="score-text">
                  <strong id="modal-score">0</strong>
                </div>
              </div>
            </div>
          </div>
          <div class="span-8 card">
            <div class="card-head"><h3>Key Strengths</h3></div>
            <div class="card-body"><ul class="analysis-list" id="modal-strengths"></ul></div>
          </div>
          <div class="span-6 card">
            <div class="card-head"><h3>Areas for Improvement</h3></div>
            <div class="card-body"><ul class="analysis-list" id="modal-weaknesses" style="--dot:var(--red)"></ul></div>
          </div>
          <div class="span-6 card">
            <div class="card-head"><h3>Role Fit</h3></div>
            <div class="card-body">
              <p><strong id="modal-role" style="font-size:18px;">Role fit unavailable</strong></p>
              <p class="subtle" id="modal-ats" style="margin-top:8px">Not assessed</p>
              <p class="subtle" id="modal-sub-scores" style="margin-top:8px"></p>
            </div>
          </div>
          <div class="span-12 card">
            <div class="card-head"><h3>Actionable Suggestions</h3></div>
            <div class="card-body"><ul class="analysis-list" id="modal-suggestions" style="--dot:var(--amber)"></ul></div>
          </div>
          <div class="span-12 card">
            <div class="card-head"><h3>Keyword Suggestions</h3></div>
            <div class="card-body"><div class="button-row" id="modal-keywords"></div></div>
          </div>
        </div>
      </div>
    </section>
  </div>

  <!-- Original Script Injected Here -->
{dash_js}

  <!-- Add a tiny script to update the modal score ring -->
  <script>
    const originalOpenAnalysis = openAnalysis;
    openAnalysis = function(id) {{
      originalOpenAnalysis(id);
      const resume = resumesById.get(String(id));
      if (resume) {{
        document.getElementById('modal-score-ring').style.setProperty('--score', resume.resume_score || 0);
      }}
    }};
  </script>
</body>
</html>
'''

with open('templates/dashboard.html', 'w', encoding='utf-8') as f:
    f.write(DASH_HTML)

print("Done generating dashboard.html")
