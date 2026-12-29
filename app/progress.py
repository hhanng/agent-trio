"""Scan local git repos and render a Day / Month / Year progress chart (HTML)."""
import json
import subprocess
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def find_git_repos(base_dir=None, max_depth=2):
    base = Path(base_dir or Path.home() / "projects").expanduser()
    if not base.is_dir():
        return []
    repos = []
    for depth_glob in [base / ".git", *(base / ("*/" * d + ".git") for d in range(1, max_depth + 1))]:
        for git_dir in base.glob(str(depth_glob.relative_to(base))):
            if git_dir.is_dir():
                repos.append(git_dir.parent)
    return sorted(set(repos))


def collect_commits(repos, days=365):
    """Collect commit records (date, repo, hash, subject) across local git repos."""
    since = (date.today() - timedelta(days=days)).isoformat()
    records = []
    for repo in repos:
        out = subprocess.run(
            ["git", "-C", str(repo), "log", f"--since={since}", "--date=short", "--format=%ad|%h|%s"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if out.returncode != 0:
            continue
        for line in out.stdout.splitlines():
            parts = line.split("|", 2)
            if len(parts) == 3:
                records.append({
                    "date": parts[0],
                    "repo": repo.name,
                    "hash": parts[1],
                    "subject": parts[2],
                })
    records.sort(key=lambda r: r["date"], reverse=True)
    return records


def summarize_activity(records, today=None):
    today_str = (today or date.today()).isoformat()
    by_day = Counter(r["date"] for r in records)
    by_month = Counter(r["date"][:7] for r in records)
    by_repo = Counter(r["repo"] for r in records)
    today_items = [r for r in records if r["date"] == today_str]
    return {
        "today": today_str,
        "today_count": len(today_items),
        "today_items": today_items,
        "total_year": len(records),
        "active_days": len(by_day),
        "by_day": dict(by_day),
        "by_month": dict(sorted(by_month.items())),
        "by_repo": dict(by_repo.most_common(12)),
    }


def build_progress_html(summary):
    data_json = json.dumps(summary, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Agent Trio · Tiến độ công việc</title>
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root{{--pink:#ffb7c5;--pink-dark:#e08da0;--soft:#fff0f5;--cream:#fff9fa;--ink:#1f2a1b;--muted:#5f685c;--border:#f5d6df}}
*{{box-sizing:border-box;margin:0}}
body{{font-family:Poppins,system-ui,sans-serif;background:radial-gradient(circle at 70% 15%,#fff0f5,#fff5f8 60%,#fff);color:var(--ink);padding:24px}}
.wrap{{max-width:960px;margin:0 auto;background:var(--cream);border:1px solid var(--border);border-radius:24px;padding:28px 32px;box-shadow:0 8px 28px rgba(224,141,160,.12)}}
h1{{font-size:1.7rem;margin-bottom:4px}}
.sub{{color:var(--muted);font-size:.9rem;margin-bottom:20px}}
.stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:22px}}
.stat{{background:#fff;border:1px solid var(--border);border-radius:16px;padding:16px}}
.stat b{{display:block;font-size:1.8rem;color:var(--pink-dark)}}
.stat span{{font-size:.82rem;color:var(--muted)}}
.tabs{{display:flex;gap:8px;margin-bottom:16px}}
.tabs button{{border:1px solid var(--border);background:#fff;border-radius:999px;padding:7px 16px;font:600 .85rem Poppins,sans-serif;cursor:pointer;color:var(--muted)}}
.tabs button[aria-pressed="true"]{{background:var(--pink-dark);border-color:var(--pink-dark);color:#fff}}
.panel{{background:#fff;border:1px solid var(--border);border-radius:18px;padding:20px;margin-bottom:18px}}
.bars{{display:flex;align-items:flex-end;gap:6px;height:180px;padding-top:16px;overflow-x:auto}}
.bar-col{{flex:1;min-width:22px;display:flex;flex-direction:column;align-items:center;gap:4px;height:100%;justify-content:flex-end}}
.bar{{width:100%;max-width:28px;background:linear-gradient(180deg,var(--pink),var(--pink-dark));border-radius:8px 8px 4px 4px;min-height:4px}}
.bar-col span{{font-size:.68rem;color:var(--muted)}}
.bar-col b{{font-size:.7rem;color:var(--ink)}}
.heat{{display:grid;grid-template-columns:repeat(53,1fr);gap:3px;overflow-x:auto;padding:8px 0}}
.cell{{aspect-ratio:1;min-width:11px;border-radius:3px;background:#f7e8ed}}
.c1{{background:#ffd6e0}}.c2{{background:#ffb7c5}}.c3{{background:#e08da0}}.c4{{background:#b85b74}}
ul.list{{list-style:none;padding:0;display:flex;flex-direction:column;gap:8px;margin-top:10px}}
ul.list li{{background:var(--cream);border:1px solid var(--border);border-radius:12px;padding:10px 14px;font-size:.86rem}}
ul.list b{{color:var(--pink-dark)}}
@media(max-width:640px){{.stats{{grid-template-columns:1fr}}}}
</style>
</head>
<body>
<div class="wrap">
  <h1>Tiến độ công việc của Han Han</h1>
  <p class="sub">Tổng hợp tự động từ các git commit trên máy (gồm cả commit do AI hỗ trợ).</p>
  <div class="stats">
    <div class="stat"><b id="s-today">0</b><span>Commit hôm nay</span></div>
    <div class="stat"><b id="s-year">0</b><span>Commit trong 1 năm</span></div>
    <div class="stat"><b id="s-days">0</b><span>Ngày hoạt động</span></div>
  </div>
  <div class="tabs">
    <button data-view="day" aria-pressed="true">Hôm nay</button>
    <button data-view="month" aria-pressed="false">30 ngày gần nhất</button>
    <button data-view="year" aria-pressed="false">1 năm (Heatmap)</button>
  </div>
  <div class="panel" id="view"></div>
</div>
<script>
const D = {data_json};
document.getElementById("s-today").textContent = D.today_count;
document.getElementById("s-year").textContent = D.total_year;
document.getElementById("s-days").textContent = D.active_days;
const view = document.getElementById("view");

function renderDay() {{
  if (!D.today_items.length) {{
    view.innerHTML = "<p style='color:var(--muted)'>Hôm nay chưa có commit mới nào. Bắt đầu làm việc rồi mở lại nhé!</p>";
    return;
  }}
  const items = D.today_items.map(x => `<li><b>[${{x.repo}}]</b> ${{x.subject}} <span style="color:var(--muted)">(${{x.hash}})</span></li>`).join("");
  view.innerHTML = `<h3>Việc đã hoàn thành hôm nay (${{D.today}})</h3><ul class="list">${{items}}</ul>`;
}}
function renderMonth() {{
  const days = [];
  const base = new Date(D.today + "T00:00:00");
  for (let i = 29; i >= 0; i--) {{
    const d = new Date(base); d.setDate(d.getDate() - i);
    const iso = d.toISOString().slice(0, 10);
    days.push([iso.slice(5), D.by_day[iso] || 0]);
  }}
  const max = Math.max(1, ...days.map(x => x[1]));
  const cols = days.map(([label, n]) => `<div class="bar-col" title="${{label}}: ${{n}}"><b>${{n || ""}}</b><div class="bar" style="height:${{Math.round(n / max * 130)}}px"></div><span>${{label.slice(3)}}</span></div>`).join("");
  view.innerHTML = `<h3>30 ngày gần nhất</h3><div class="bars">${{cols}}</div>`;
}}
function renderYear() {{
  const cells = [];
  const base = new Date(D.today + "T00:00:00");
  for (let i = 364; i >= 0; i--) {{
    const d = new Date(base); d.setDate(d.getDate() - i);
    const iso = d.toISOString().slice(0, 10);
    const n = D.by_day[iso] || 0;
    const cls = n >= 8 ? "c4" : n >= 4 ? "c3" : n >= 2 ? "c2" : n >= 1 ? "c1" : "";
    cells.push(`<div class="cell ${{cls}}" title="${{iso}}: ${{n}} commit(s)"></div>`);
  }}
  const months = Object.entries(D.by_month);
  const max = Math.max(1, ...months.map(x => x[1]));
  const mcols = months.map(([m, n]) => `<div class="bar-col"><b>${{n}}</b><div class="bar" style="height:${{Math.round(n / max * 120)}}px"></div><span>${{m.slice(5)}}</span></div>`).join("");
  view.innerHTML = `<h3>Biểu đồ 1 năm qua</h3><div class="heat">${{cells.join("")}}</div><h3 style="margin-top:18px">Theo từng tháng</h3><div class="bars">${{mcols}}</div>`;
}}
const FN = {{ day: renderDay, month: renderMonth, year: renderYear }};
for (const b of document.querySelectorAll(".tabs button")) {{
  b.onclick = () => {{
    for (const x of document.querySelectorAll(".tabs button")) x.setAttribute("aria-pressed", x === b);
    FN[b.dataset.view]();
  }};
}}
renderDay();
</script>
</body>
</html>
"""


def generate_progress_report(base_dir=None, out_path=None):
    repos = find_git_repos(base_dir)
    records = collect_commits(repos, days=365)
    summary = summarize_activity(records)
    target = Path(out_path or ROOT / "reports/progress.html")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(build_progress_html(summary), encoding="utf-8")
    return summary, target
