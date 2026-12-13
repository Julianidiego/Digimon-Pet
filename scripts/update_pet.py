#!/usr/bin/env python3
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GITHUB_ACTOR", "tu-usuario")
LINE_ID = os.environ.get("DIGIMON_LINE", "agumon-dm1")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
REPO = os.environ.get("GITHUB_REPOSITORY", f"{USERNAME}/{USERNAME}")

with open("evolutions.json", "r", encoding="utf-8") as f:
    EVOLUTIONS = json.load(f)

if LINE_ID not in EVOLUTIONS:
    LINE_ID = "agumon-dm1"

line_data = EVOLUTIONS[LINE_ID]

def fetch_github_stats(username, token):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "Digimon-VPet-Readme"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    # 1. Total public commits via Search API
    total_commits = 0
    try:
        req = urllib.request.Request(
            f"https://api.github.com/search/commits?q=author:{username}",
            headers=headers
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            total_commits = data.get("total_count", 0)
    except Exception:
        total_commits = 0

    # 2. Recent push events to compute daily commits / happiness
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    today_commits = 0
    try:
        req_ev = urllib.request.Request(
            f"https://api.github.com/users/{username}/events/public?per_page=100",
            headers=headers
        )
        with urllib.request.urlopen(req_ev, timeout=15) as resp:
            events = json.loads(resp.read().decode("utf-8"))
            for ev in events:
                if ev.get("type") == "PushEvent":
                    created = ev.get("created_at", "")
                    commits_in_push = len(ev.get("payload", {}).get("commits", [])) or 1
                    if created.startswith(today_str):
                        today_commits += commits_in_push
    except Exception:
        pass

    return max(total_commits, today_commits), today_commits

total_commits, today_commits = fetch_github_stats(USERNAME, TOKEN)

# Determine current evolutionary stage
stages = line_data["stages"]
current_idx = 0
for idx, st in enumerate(stages):
    if total_commits >= st["min_commits"]:
        current_idx = idx

current_stage = stages[current_idx]
next_stage = stages[current_idx + 1] if current_idx + 1 < len(stages) else None

# Calculate EXP & level
level = 1 + (total_commits // 3)
if next_stage:
    span = max(1, next_stage["min_commits"] - current_stage["min_commits"])
    gained = total_commits - current_stage["min_commits"]
    progress_pct = min(100, int((gained / span) * 100))
    next_label = f"{next_stage['digimon']} ({total_commits}/{next_stage['min_commits']} commits)"
else:
    progress_pct = 100
    next_label = "¡Evolución Máxima Alcanzada!"

# Mood based on today's commits (feeding the Digimon!)
if today_commits >= 5:
    mood = "🔥🔥 Entrenando al máximo (+5 commits hoy)"
elif today_commits >= 1:
    mood = f"🍖 Bien alimentado ({today_commits} commits hoy)"
else:
    mood = "💤 Hambriento (¡Haz un commit hoy!)"

# Build animated V-Pet Card SVG (status_card.svg)
sprite_path = os.path.join("sprites_animated", current_stage["file"])
with open(sprite_path, "r", encoding="utf-8") as sf:
    raw_sprite = sf.read()

path_match = re.search(r'<path d="([^"]+)"', raw_sprite)
sprite_d = path_match.group(1) if path_match else ""
dur = "0.8s" if current_idx <= 1 else ("1.0s" if current_idx == 2 else ("1.2s" if current_idx == 3 else "1.4s"))
bar_width = int((progress_pct / 100) * 230)

card_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 175" width="460" height="175" shape-rendering="crispEdges">
  <defs>
    <linearGradient id="lcd-bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#c7d3b0"/>
      <stop offset="100%" stop-color="#b2c299"/>
    </linearGradient>
  </defs>
  <!-- Carcasa exterior V-Pet -->
  <rect x="2" y="2" width="456" height="171" rx="16" fill="#1e293b" stroke="#475569" stroke-width="3"/>
  <!-- Pantalla LCD retro -->
  <rect x="16" y="16" width="146" height="143" rx="10" fill="url(#lcd-bg)" stroke="#334155" stroke-width="3"/>
  <!-- Rejilla sutil LCD -->
  <text x="26" y="33" font-family="monospace" font-size="10" font-weight="bold" fill="#2d3a24">STAGE: {current_stage["stage"].upper()}</text>
  <!-- Sombra y Digimon animado -->
  <ellipse cx="89" cy="140" rx="26" ry="4" fill="#2d3a24" opacity="0.3">
    <animate attributeName="rx" values="26;20;26" keyTimes="0;0.5;1" calcMode="discrete" dur="{dur}" repeatCount="indefinite"/>
  </ellipse>
  <g transform="translate(47, 42) scale(1.6)">
    <g>
      <animateTransform attributeName="transform" type="translate" values="0 0; 0 -3; 0 0" keyTimes="0;0.5;1" calcMode="discrete" dur="{dur}" repeatCount="indefinite"/>
      <path d="{sprite_d}" fill="#1a2414"/>
    </g>
  </g>
  <!-- Panel de estadísticas -->
  <text x="178" y="38" font-family="monospace" font-size="18" font-weight="bold" fill="#f8fafc">{current_stage["digimon"]}</text>
  <text x="178" y="56" font-family="monospace" font-size="11" fill="#94a3b8">{line_data["device"]}</text>
  <text x="178" y="80" font-family="monospace" font-size="12" font-weight="bold" fill="#38bdf8">NV. {level}  |  EXP: {total_commits} COMMITS</text>
  <text x="178" y="100" font-family="monospace" font-size="11" fill="#e2e8f0">{mood}</text>
  <!-- Barra de progreso de Digievolución -->
  <text x="178" y="122" font-family="monospace" font-size="10" fill="#cbd5e1">SIGUIENTE: {next_label}</text>
  <rect x="178" y="130" width="230" height="14" rx="4" fill="#0f172a" stroke="#475569" stroke-width="1.5"/>
  <rect x="180" y="132" width="{max(4, bar_width)}" height="10" rx="2" fill="#22c55e"/>
  <text x="415" y="141" font-family="monospace" font-size="11" font-weight="bold" fill="#22c55e">{progress_pct}%</text>
</svg>'''

os.makedirs("dist", exist_ok=True)
with open("dist/digimon-pet.svg", "w", encoding="utf-8") as out_svg:
    out_svg.write(card_svg)

# Update README block between markers if present
readme_path = "README.md"
if os.path.exists(readme_path):
    with open(readme_path, "r", encoding="utf-8") as rf:
        content = rf.read()
    start_marker = "<!-- DIGIMON-PET:START -->"
    end_marker = "<!-- DIGIMON-PET:END -->"
    if start_marker in content and end_marker in content:
        pet_block = f'''{start_marker}
<p align="center">
  <img src="./dist/digimon-pet.svg" alt="Mi Digimon V-Pet" />
</p>
<p align="center">
  <b>{current_stage["digimon"]}</b> ({current_stage["stage"]}) • <b>{total_commits}</b> commits totales • <b>{today_commits}</b> commits hoy
</p>
{end_marker}'''
        new_content = re.sub(
            f"{re.escape(start_marker)}.*?{re.escape(end_marker)}",
            pet_block,
            content,
            flags=re.DOTALL
        )
        with open(readme_path, "w", encoding="utf-8") as wf:
            wf.write(new_content)
print(f"Updated Digimon V-Pet: {current_stage['digimon']} (Commits: {total_commits}, Today: {today_commits})")
