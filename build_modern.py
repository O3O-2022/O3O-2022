"""
모던 스타일 GitHub 프로필 README 생성기.

    python build_modern.py

modern/ 폴더에 SVG를, 루트에 README.md를 만듭니다.
스킬 목록은 build.py의 CONFIG를 쓰고, 레포 목록·스타·언어·날짜는 GitHub API에서 가져옵니다.
포인트 색은 프로필 사진의 라임 초록입니다.
"""
import base64
import datetime as dt
import sys

from build import CONFIG, ROOT, api, icon, x

OUT = ROOT / "modern"

BG = "#0b0d10"
CARD = "#12151a"
LINE = "#232830"
TEXT = "#e6e8eb"
MUTED = "#8b929c"
DIM = "#5c636d"
ACCENT = "#a3e635"
ACCENT2 = "#4ade80"
FONT = "'Inter','Pretendard','Segoe UI','Malgun Gothic','Apple SD Gothic Neo','Noto Sans KR',sans-serif"
MONO = "'JetBrains Mono','Cascadia Code',Consolas,monospace"
LANG_COLORS = {"C#": "#178600", "C++": "#f34b7d", "C": "#555555", "Python": "#3572A5",
               "JavaScript": "#f1e05a", "TypeScript": "#3178c6"}

ROLES = ["Game Developer", "3D Artist · Blender", "Level Designer", "Game Planner", "Video Editor"]

# 레포 순서와 한국어 설명 (없으면 API 설명 사용). 여기 없는 레포는 뒤에 붙습니다.
REPOS = [
    ("Bidulgi-Engine", "AI 친화적인 텍스트 기반 범용 게임 엔진 (프리알파)"),
    ("MiSide-PeaceMode", "MiSide 비공식 평화 모드 · BepInEx 플러그인"),
    ("AnimeFlow", "RIFE 프레임 보간으로 애니를 더 부드럽게"),
    ("PeoplePlayground-Korean", "People Playground 비공식 한국어 패치"),
    ("Workspace-2.0", "Claude Code 스킬 · 서브세션을 알맞은 모델에 배정"),
    ("EtaCast", "빌드·긴 작업 진행 보드 · 남은 시간 예측"),
]

STACK = [  # (이름, 설명, 아이콘)
    ("Blender", "모델링 · 애니메이션", "cube"),
    ("Unity", "게임 엔진 · C#", "pad"),
    ("Unreal Engine", "게임 엔진 · 레벨", "ue"),
    ("C / C++", "엔진 · 시스템", "code"),
    ("레벨 디자인", "공간 · 동선 설계", "map"),
    ("게임 기획", "시스템 · 문서", "doc"),
    ("영상 편집", "트레일러 · 기록", "film"),
    ("Python", "도구 · 자동화", "py"),
]


def svg(w, h, body, label=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{x(label)}" font-family="{FONT}">\n{body}\n</svg>\n')


def grid_bg(w, h, rid):
    return (f'<defs><pattern id="{rid}" width="32" height="32" patternUnits="userSpaceOnUse">'
            f'<path d="M32,0 H0 V32" fill="none" stroke="#ffffff" stroke-opacity="0.035"/></pattern></defs>'
            f'<rect width="{w}" height="{h}" fill="url(#{rid})"/>')


def card(w, h, rid="c"):
    return (f'<defs><linearGradient id="{rid}b" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="#ffffff" stop-opacity="0.10"/>'
            f'<stop offset="1" stop-color="#ffffff" stop-opacity="0.03"/></linearGradient></defs>'
            f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="16" fill="{CARD}" stroke="url(#{rid}b)"/>')


def cycle(items, x0, y0, attrs, each=2.6):
    n = len(items)
    out = []
    for i, t in enumerate(items):
        a, b = i / n, (i + 1) / n
        if i == 0:
            kt, vals = f"0;{b-0.03:.4f};{b:.4f};{1-0.03:.4f};1", "1;1;0;0;1"
        else:
            kt, vals = f"0;{a:.4f};{a+0.03:.4f};{b-0.03:.4f};{b:.4f};1", "0;0;1;1;0;0"
        out.append(f'<text x="{x0}" y="{y0}" {attrs} opacity="{1 if i == 0 else 0}">{x(t)}'
                   f'<animate attributeName="opacity" values="{vals}" keyTimes="{kt}" dur="{n*each}s" '
                   f'repeatCount="indefinite"/></text>')
    return "".join(out)


# ─────────────── 히어로 (976 x 300) ───────────────
def build_hero(c, stats, b64):
    W, H = 976, 300
    b = [card(W, H, "h"),
         f'<defs><clipPath id="hc"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
         f'<radialGradient id="glow"><stop offset="0" stop-color="{ACCENT}" stop-opacity="0.28"/>'
         f'<stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></radialGradient>'
         f'<radialGradient id="glow2"><stop offset="0" stop-color="#38bdf8" stop-opacity="0.10"/>'
         f'<stop offset="1" stop-color="#38bdf8" stop-opacity="0"/></radialGradient>'
         f'<clipPath id="av"><circle cx="150" cy="150" r="78"/></clipPath>'
         f'<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{ACCENT}"/>'
         f'<stop offset="1" stop-color="{ACCENT2}" stop-opacity="0.2"/></linearGradient></defs>',
         f'<g clip-path="url(#hc)">{grid_bg(W, H, "hg")}'
         f'<circle cx="150" cy="150" r="230" fill="url(#glow)">'
         f'<animate attributeName="r" values="210;240;210" dur="6s" repeatCount="indefinite"/></circle>'
         f'<circle cx="900" cy="40" r="260" fill="url(#glow2)"/></g>',
         # 아바타
         f'<circle cx="150" cy="150" r="88" fill="none" stroke="url(#ring)" stroke-width="2">'
         f'<animateTransform attributeName="transform" type="rotate" from="0 150 150" to="360 150 150" '
         f'dur="14s" repeatCount="indefinite"/></circle>'
         f'<image href="data:image/jpeg;base64,{b64}" x="72" y="72" width="156" height="156" clip-path="url(#av)" '
         f'preserveAspectRatio="xMidYMid slice"/>'
         f'<circle cx="150" cy="150" r="78" fill="none" stroke="#ffffff" stroke-opacity="0.12"/>']
    tx = 280
    # 상태 알약
    b.append(f'<rect x="{tx}" y="56" width="240" height="28" rx="14" fill="{ACCENT}" fill-opacity="0.08" '
             f'stroke="{ACCENT}" stroke-opacity="0.35"/>'
             f'<circle cx="{tx+16}" cy="70" r="4" fill="{ACCENT}"/>'
             f'<circle cx="{tx+16}" cy="70" r="4" fill="none" stroke="{ACCENT}">'
             f'<animate attributeName="r" values="4;10" dur="1.8s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="0.8;0" dur="1.8s" repeatCount="indefinite"/></circle>'
             f'<text x="{tx+30}" y="75" font-size="13" font-weight="500" fill="{ACCENT}">지금 만드는 중 · Bidulgi-Engine</text>')
    b.append(f'<text x="{tx-3}" y="138" font-size="52" font-weight="800" fill="{TEXT}" letter-spacing="-1.5">'
             f'{x(c["display_name"])}</text>'
             f'<text x="{tx}" y="168" font-size="15" fill="{MUTED}" font-family="{MONO}">@{x(c["user"])}</text>')
    # 역할 순환
    b.append(f'<text x="{tx}" y="208" font-size="20" font-weight="600" fill="{DIM}">&gt;</text>'
             + cycle(ROLES, tx + 20, 208, f'font-size="20" font-weight="600" fill="{TEXT}"')
)
    b.append(f'<text x="{tx}" y="246" font-size="15" fill="{MUTED}">{x(c["summary"][0])} '
             f'{x(c["summary"][1])}</text>')
    # 오른쪽 숫자
    nums = [(str(stats["repos"]), "저장소"), (str(stats["stars"]), "받은 스타"), (str(stats["years"]) + "년", "GitHub")]
    for i, (v, k) in enumerate(nums):
        ny = 92 + i * 70
        b.append(f'<text x="{W-48}" y="{ny}" text-anchor="end" font-size="32" font-weight="700" fill="{TEXT}">{x(v)}</text>'
                 f'<text x="{W-48}" y="{ny+20}" text-anchor="end" font-size="12" fill="{MUTED}" letter-spacing="1">{x(k)}</text>')
    b.append(f'<rect x="{W-200}" y="60" width="1" height="180" fill="{LINE}"/>')
    return svg(W, H, "\n".join(b), f'{c["display_name"]} 소개')


# ─────────────── 섹션 제목 ───────────────
def build_title(name, sub, label):
    W, H = 976, 64
    b = (f'<text x="4" y="40" font-size="13" font-weight="600" fill="{ACCENT}" font-family="{MONO}">{x(label)}</text>'
         f'<text x="{4+len(label)*8.6+12}" y="40" font-size="22" font-weight="700" fill="{TEXT}">{x(name)}</text>'
         f'<text x="{W-4}" y="40" text-anchor="end" font-size="13" fill="{MUTED}">{x(sub)}</text>'
         f'<rect x="4" y="56" width="{W-8}" height="1" fill="{LINE}"/>'
         f'<rect x="4" y="56" width="56" height="1" fill="{ACCENT}"/>')
    return svg(W, H, b, name)


# ─────────────── 기술 스택 (976 x 216) ───────────────
def build_stack():
    W, H = 976, 216
    cols, gap = 4, 16
    cw = (W - gap * (cols - 1)) / cols
    ch = 100
    b = []
    for i, (name, sub, kind) in enumerate(STACK):
        cx = (i % cols) * (cw + gap)
        cy = (i // cols) * (ch + gap)
        delay = i * 0.12
        b.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{delay:.2f}s" dur="0.5s" fill="freeze"/>'
                 f'<g transform="translate({cx:.1f},{cy})">{card(cw, ch, f"s{i}")}'
                 f'<rect x="20" y="26" width="48" height="48" rx="12" fill="{ACCENT}" fill-opacity="0.08"/>'
                 + (f'<text x="44" y="56" text-anchor="middle" font-size="17" font-weight="700" fill="{ACCENT}">Py</text>'
                    if kind == "py" else f'<g transform="translate(44,50)">{icon(kind, ACCENT, 0.58)}</g>')
                 + f'<text x="84" y="46" font-size="16" font-weight="600" fill="{TEXT}">{x(name)}</text>'
                 f'<text x="84" y="68" font-size="13" fill="{MUTED}">{x(sub)}</text></g></g>')
    return svg(W, H, "\n".join(b), "기술 스택")


# ─────────────── 프로젝트 카드 (480 x 156) ───────────────
def build_repo(name, desc, info):
    W, H = 480, 156
    lang = info.get("language") or ""
    stars = info.get("stargazers_count", 0)
    pushed = info.get("pushed_at", "")
    upd = ""
    if pushed:
        d = dt.date.fromisoformat(pushed[:10])
        upd = f"{d.year}.{d.month:02d}.{d.day:02d}"
    lc = LANG_COLORS.get(lang, MUTED)
    rid = "r" + "".join(ch for ch in name if ch.isalnum())
    # 설명이 길면 두 줄
    lines, cur = [], ""
    for word in desc.split(" "):
        if len(cur + " " + word) * 7.6 > W - 64 and cur:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    lines.append(cur)
    b = [card(W, H, rid),
         f'<defs><linearGradient id="{rid}t" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{lc}"/>'
         f'<stop offset="1" stop-color="{lc}" stop-opacity="0"/></linearGradient></defs>',
         f'<rect x="24" y="0.5" width="120" height="2" fill="url(#{rid}t)"/>',
         # 레포 아이콘
         f'<path d="M26,30 h11 a3,3 0 0 1 3,3 v12 h-11 a3,3 0 0 0 -3,3 Z M26,48 v-15" fill="none" stroke="{MUTED}" '
         f'stroke-width="1.5" stroke-linejoin="round"/>',
         f'<text x="50" y="44" font-size="17" font-weight="700" fill="{TEXT}">{x(name)}</text>',
         f'<path d="M{W-40},42 l10,-10 M{W-37},32 h7 v7" stroke="{DIM}" stroke-width="1.6" fill="none" '
         f'stroke-linecap="round"/>']
    for i, t in enumerate(lines[:2]):
        b.append(f'<text x="26" y="{78+i*21}" font-size="14" fill="{MUTED}">{x(t)}</text>')
    fy = H - 24
    meta = ""
    mx = 26
    if lang:
        meta += (f'<circle cx="{mx+5}" cy="{fy-4}" r="5" fill="{lc}"/>'
                 f'<text x="{mx+16}" y="{fy}" font-size="12.5" fill="{MUTED}">{x(lang)}</text>')
        mx += 30 + len(lang) * 7.5
    meta += (f'<path d="M{mx+6},{fy-11} l1.9,3.9 4.3,.6 -3.1,3 .7,4.3 -3.8,-2 -3.8,2 .7,-4.3 -3.1,-3 4.3,-.6 Z" '
             f'fill="none" stroke="{MUTED}" stroke-width="1.2" stroke-linejoin="round"/>'
             f'<text x="{mx+18}" y="{fy}" font-size="12.5" fill="{MUTED}">{stars}</text>')
    if upd:
        meta += f'<text x="{W-26}" y="{fy}" text-anchor="end" font-size="12" fill="{DIM}" font-family="{MONO}">{upd}</text>'
    b.append(meta)
    return svg(W, H, "\n".join(b), name)


def build_readme(c, repo_names):
    u = c["user"]
    rows = []
    for i in range(0, len(repo_names), 2):
        pair = repo_names[i:i + 2]
        rows.append("\n".join(
            f'<a href="https://github.com/{u}/{n}"><img src="modern/repo-{n}.svg" width="49%" alt="{n}"/></a>'
            for n in pair))
    projects = "\n<br/>\n".join(rows)
    streak = (f"https://streak-stats.demolab.com/?user={u}&background=12151A&border=232830&ring=A3E635&fire=A3E635"
              f"&currStreakNum=E6E8EB&sideNums=E6E8EB&currStreakLabel=A3E635&sideLabels=8B929C&dates=5C636D"
              f"&stroke=232830&locale=ko&hide_border=false&border_radius=16")
    raw = f"https://raw.githubusercontent.com/{u}/{u}"
    return f"""<img src="modern/hero.svg" width="100%" alt="{c['display_name']}"/>

<img src="modern/title-stack.svg" width="100%" alt="기술 스택"/>
<img src="modern/stack.svg" width="100%" alt="Blender, Unity, Unreal Engine, C/C++, 레벨 디자인, 게임 기획, 영상 편집, Python"/>

<img src="modern/title-projects.svg" width="100%" alt="프로젝트"/>

<p align="center">
{projects}
</p>

<img src="modern/title-activity.svg" width="100%" alt="활동"/>

<img src="{streak}" width="100%" alt="연속 기여"/>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{raw}/output/snake-dark.svg"/>
  <source media="(prefers-color-scheme: light)" srcset="{raw}/output/snake.svg"/>
  <img alt="기여 스네이크" src="{raw}/output/snake.svg" width="100%"/>
</picture>

<details>
<summary><b>통계 더 보기</b></summary>
<br/>

<img src="{raw}/main/profile-3d-contrib/profile-night-view.svg" width="100%" alt="3D 기여 그래프"/>

<img src="{raw}/main/profile-summary-card-output/github_dark/1-repos-per-language.svg" width="49%" alt="언어별 저장소"/>
<img src="{raw}/main/profile-summary-card-output/github_dark/2-most-commit-language.svg" width="49%" alt="커밋 많은 언어"/>

</details>
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    c = CONFIG
    u = c["user"]
    repos = api(f"users/{u}/repos?per_page=100&sort=pushed") or []
    info = {r["name"]: r for r in repos if isinstance(r, dict) and not r.get("fork") and r.get("name") != u}
    order = [n for n, _ in REPOS if n in info] + [n for n in info if n not in dict(REPOS)]
    if not order:  # 오프라인이면 설정 목록 그대로
        order = [n for n, _ in REPOS]
    since = dt.date.fromisoformat(c["since"])
    stats = {
        "repos": len(info) or len(order),
        "stars": sum(r.get("stargazers_count", 0) for r in info.values()),
        "years": max(1, (dt.date.today() - since).days // 365),
    }
    b64 = base64.b64encode((ROOT / c["avatar"]).read_bytes()).decode()
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    files = {
        "hero.svg": build_hero(c, stats, b64),
        "title-stack.svg": build_title("기술 스택", "만들 때 쓰는 것들", "01"),
        "stack.svg": build_stack(),
        "title-projects.svg": build_title("프로젝트", "눌러서 저장소 열기", "02"),
        "title-activity.svg": build_title("활동", "매일 자동 업데이트", "03"),
    }
    descs = dict(REPOS)
    for n in order:
        files[f"repo-{n}.svg"] = build_repo(n, descs.get(n) or info.get(n, {}).get("description") or "", info.get(n, {}))
    for f, s in files.items():
        (OUT / f).write_text(s, encoding="utf-8")
    (ROOT / "README.md").write_text(build_readme(c, order), encoding="utf-8")
    print("생성 완료:", len(files), "개 SVG + README.md ·", stats, "·", order)


if __name__ == "__main__":
    main()
