"""
GitHub 프로필 README 생성기 (차분한 버전).

    python build_calm.py

방향: 레벨 디자이너의 '그레이박스'(회색 상자로 먼저 짜보는 레벨 초안).
헤더 한 장만 그림으로 만들고, 나머지는 GitHub 기본 마크다운으로 둡니다.
저장소 목록·언어·스타는 GitHub API에서 가져옵니다.
"""
import datetime as dt
import json
import os
import subprocess
import math
import pathlib
import sys
import urllib.request
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "calm"
USER = "O3O-2022"
NAME = "Yogurt-Kr"

INTRO = ("블렌더로 모델링하고 애니메이션을 만들고, Unity와 Unreal에서 레벨을 짜고 기획합니다. "
         "만든 건 영상으로 편집해서 남겨요. 요즘은 C++로 작은 게임 엔진 "
         f"[Bidulgi-Engine](https://github.com/{USER}/Bidulgi-Engine)을 만들고 있습니다.")
TOOLS = "Blender · Unity · Unreal Engine · C / C++ · C# · Python"

# 저장소 순서와 한국어 설명. 여기 없는 저장소는 API 설명으로 뒤에 붙습니다.
REPOS = [
    ("Bidulgi-Engine", "텍스트 기반 범용 게임 엔진. 아직 프리알파"),
    ("MiSide-PeaceMode", "MiSide 비공식 평화 모드 (BepInEx 플러그인)"),
    ("AnimeFlow", "RIFE 프레임 보간으로 애니메이션을 부드럽게"),
    ("PeoplePlayground-Korean", "People Playground 비공식 한국어 패치"),
    ("Workspace-2.0", "Claude Code 서브세션을 알맞은 모델에 나눠 주는 스킬"),
    ("EtaCast", "빌드처럼 오래 걸리는 작업의 진행 상황과 남은 시간 보기"),
]

# ── 색: 프로필 사진에서 뽑음 ──
#   배경 콘크리트의 짙은 청록 → 바탕, 초록 머리 → 주 강조, 가슴 태그 → 노란 연두,
#   피부·볼 → 따뜻한 보조색, 후드 → 밝은 중립색
GROUND = "#263034"     # 짙은 청록 (사진 배경)
PANEL = "#2f3a3f"
FLOOR = "#3e4b52"
EDGE = "#1a2124"
HOOD = "#e6eaea"       # 후드 흰색
STEEL = "#8fa6b0"      # 청회색
GREEN = "#5aa844"      # 초록 머리
GREEN_DK = "#3d7a31"
LIME = "#c8d84c"       # 가슴 태그
SKIN = "#efc9b5"       # 피부
BLUSH = "#e39a8e"      # 볼
INK = "#f2f5f5"
SUB = "#bfccd1"
NOTE = "#97a9b0"
MOSS = GREEN
TAG = LIME
TOP, LEFT, RIGHT = HOOD, "#c3cacc", "#a3acaf"
FONT = "Pretendard,'Pretendard Variable','Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',system-ui,sans-serif"


def token():
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


def headers():
    h = {"User-Agent": "profile-readme-builder"}
    t = token()
    if t:
        h["Authorization"] = f"bearer {t}"
    return h


def graphql(query):
    try:
        req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": query}).encode(),
                                     headers={**headers(), "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r).get("data")
    except Exception:
        return None


def api(path):
    try:
        req = urllib.request.Request(f"https://api.github.com/{path}", headers=headers())
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.load(r)
    except Exception:
        return None


# ─────────────── 등각 투영 ───────────────
C30, S30 = math.cos(math.radians(30)), math.sin(math.radians(30))


def iso(x, y, z):
    return ((x - y) * C30, (x + y) * S30 - z)


# 레벨: (x, y, z, 가로, 세로, 높이)  — 단위는 그리드 칸
BOXES = [
    (0, 0, 0, 12, 7, 0.35, FLOOR),         # 바닥
    (0, 0, 0.35, 5, 0.5, 2.2, STEEL),      # 뒤쪽 벽
    (1, 1.5, 0.35, 3, 3, 0.9, GREEN),      # 스폰 단
    (4, 2.3, 0.35, 0.7, 1.6, 0.6, HOOD),   # 계단 1
    (4.7, 2.3, 0.35, 0.7, 1.6, 1.05, HOOD),  # 계단 2
    (5.4, 1.8, 0.35, 2.6, 2.6, 1.5, HOOD),   # 가운데 단
    (8.2, 0.3, 0.35, 0.9, 0.9, 3.0, BLUSH),  # 기둥 (시야 가림)
    (9.4, 1.6, 0.35, 2, 2.8, 2.2, LIME),   # 목표 단
    (0.4, 5.2, 0.35, 2, 1.2, 0.5, SKIN),   # 낮은 엄폐물
]
# 플레이어 동선 (박스 윗면 위)
ROUTE = [(2.5, 3.0, 1.25), (4.35, 3.1, 0.95), (5.05, 3.1, 1.4), (6.7, 3.1, 1.85),
         (8.0, 3.0, 1.85), (8.7, 3.0, 2.9), (9.4, 3.0, 2.55), (10.3, 3.0, 2.55)]


def build_header():
    W, H = 976, 280
    # 투영 후 범위를 오른쪽 영역에 맞춤
    pts = []
    for x, y, z, w, d, h, _ in BOXES:
        for cx in (x, x + w):
            for cy in (y, y + d):
                for cz in (z, z + h):
                    pts.append(iso(cx, cy, cz))
    minx, maxx = min(p[0] for p in pts), max(p[0] for p in pts)
    miny, maxy = min(p[1] for p in pts), max(p[1] for p in pts)
    area = (400, 40, W - 60, H - 28)
    s = min((area[2] - area[0]) / (maxx - minx), (area[3] - area[1]) / (maxy - miny))
    ox = area[0] - minx * s + ((area[2] - area[0]) - (maxx - minx) * s) / 2
    oy = area[1] - miny * s + ((area[3] - area[1]) - (maxy - miny) * s) / 2

    def P(x, y, z):
        a, b = iso(x, y, z)
        return ox + a * s, oy + b * s

    def poly(points, fill):
        d = " ".join(f"{px:.1f},{py:.1f}" for px, py in points)
        return f'<polygon points="{d}" fill="{fill}" stroke="{EDGE}" stroke-width="0.8" stroke-linejoin="round"/>'

    out = [f'<rect width="{W}" height="{H}" rx="6" fill="{GROUND}"/>']
    # 바닥 칸 선 (실제 그리드 단위)
    fx, fy, fz, fw, fd, fh, _ = BOXES[0]
    top = fz + fh
    for gx in range(1, fw):
        (a, b), (c, d) = P(gx, 0, top), P(gx, fd, top)
        out.append(f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{d:.1f}" stroke="{GROUND}" stroke-opacity="0.45"/>')
    for gy in range(1, fd):
        (a, b), (c, d) = P(0, gy, top), P(fw, gy, top)
        out.append(f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{d:.1f}" stroke="{GROUND}" stroke-opacity="0.45"/>')
    # 상자: 뒤에서 앞으로
    order = [BOXES[0]] + sorted(BOXES[1:], key=lambda b: (b[0] + b[2] / 2) + (b[1] + b[3] / 2))
    for i, (x, y, z, w, d, h, col) in enumerate(order):
        t_, l_, r_ = tone(col)
        g = []
        g.append(poly([P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)], l_))
        g.append(poly([P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)], r_))
        g.append(poly([P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)], t_))
        out.append("".join(g))
        if i == 0:
            # 바닥 위 칸 선을 바닥 윗면 위에 다시 그림
            out.extend(out[1:1 + (fw - 1) + (fd - 1)])
    # 동선
    rp = [P(*r) for r in ROUTE]
    path = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in rp)
    out.append(f'<path id="route" d="{path}" fill="none" stroke="{HOOD}" stroke-width="1.8" '
               f'stroke-dasharray="5 4" stroke-linecap="round" stroke-linejoin="round"/>')
    # 스폰 표시와 목표 깃발
    sx, sy = rp[0]
    out.append(f'<ellipse cx="{sx:.1f}" cy="{sy:.1f}" rx="{0.42*s*C30:.1f}" ry="{0.42*s*S30:.1f}" '
               f'fill="none" stroke="{HOOD}" stroke-width="1.6"/>')
    gx, gy = rp[-1]
    out.append(f'<line x1="{gx:.1f}" y1="{gy:.1f}" x2="{gx:.1f}" y2="{gy-30:.1f}" stroke="{HOOD}" stroke-width="1.6"/>'
               f'<path d="M{gx:.1f},{gy-30:.1f} l14,4.5 l-14,4.5 Z" fill="{BLUSH}"/>')
    # 플레이어 (캡슐) — 동선을 따라 천천히 이동, 동작 줄이기 설정이면 멈춤
    out.append(f'<style>.pl{{offset-path:path("{path}");offset-rotate:0deg;animation:walk 9s linear infinite}}'
               f'@keyframes walk{{0%,8%{{offset-distance:0%}}88%,100%{{offset-distance:100%}}}}'
               f'@media (prefers-reduced-motion:reduce){{.pl{{animation:none}}}}</style>'
               f'<g class="pl"><rect x="-5" y="-19" width="10" height="19" rx="5" fill="{LIME}" stroke="{EDGE}" stroke-width=".8"/></g>')
    # 주석 (선 + 짧은 글)
    def note(px, py, dx, dy, text, anchor="start"):
        tx, ty = px + dx, py + dy
        return (f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="{NOTE}" stroke-width="0.8"/>'
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="1.8" fill="{NOTE}"/>'
                f'<text x="{tx + (4 if anchor == "start" else -4):.1f}" y="{ty + 4:.1f}" text-anchor="{anchor}" '
                f'font-size="13" fill="{NOTE}">{escape(text)}</text>')
    jx, jy = P(8.35, 3.0, 2.5)
    px_, py_ = P(8.65, 0.75, 3.35)
    out.append(note(sx - 4, sy - 8, -22, -22, "스폰", "end"))
    out.append(note(gx + 9, gy - 24, 18, -8, "목표"))
    out.append(note(px_, py_, 20, -14, "시야 가림"))
    # 왼쪽 글
    out.append(f'<text x="44" y="126" font-size="40" font-weight="700" fill="{INK}" letter-spacing="-0.8">{NAME}</text>'
               f'<rect x="46" y="140" width="38" height="4" fill="{GREEN}"/><rect x="84" y="140" width="14" height="4" fill="{LIME}"/>'
               f'<rect x="98" y="140" width="8" height="4" fill="{BLUSH}"/>'
               f'<text x="46" y="174" font-size="17" fill="{SUB}">게임 개발 · 3D 모델링 · 레벨 디자인</text>'
               f'<text x="46" y="244" font-size="13" fill="{NOTE}">그레이박스 레벨 초안, 1칸 = 1m</text>')
    body = "\n".join(out)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="{NAME}, 게임 개발자. 회색 상자로 만든 레벨 초안 그림" font-family="{FONT}">\n'
            f'{body}\n</svg>\n')




def shade(c, f):
    """f>1 밝게, f<1 어둡게."""
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    if f >= 1:
        r, g, b = (int(v + (255 - v) * (f - 1)) for v in (r, g, b))
    else:
        r, g, b = (int(v * f) for v in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def tone(c):
    """색 하나로 윗면·앞면·옆면."""
    return shade(c, 1.12), c, shade(c, 0.78)


def svg_doc(w, h, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(label)}" font-family="{FONT}">\n{body}\n</svg>\n')


def box_faces(P, x, y, z, w, d, h, top=TOP, left=LEFT, right=RIGHT, sw=0.8):
    """P(x,y,z)->(sx,sy) 투영으로 상자 하나 (앞면 y+d, 오른면 x+w, 윗면)."""
    def poly(pts, fill):
        q = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        return f'<polygon points="{q}" fill="{fill}" stroke="{EDGE}" stroke-width="{sw}" stroke-linejoin="round"/>'
    return (poly([P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)], left)
            + poly([P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)], right)
            + poly([P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)], top))


# ─────────────── 기여 그래프 (그레이박스 지형) ───────────────
def contributions():
    q = ('{ user(login: "%s") { contributionsCollection { contributionCalendar { totalContributions '
         'weeks { contributionDays { date contributionCount } } } } } }' % USER)
    d = graphql(q)
    try:
        cal = d["user"]["contributionsCollection"]["contributionCalendar"]
        return cal["totalContributions"], [[(c["date"], c["contributionCount"]) for c in w["contributionDays"]]
                                           for w in cal["weeks"]]
    except Exception:
        return 0, []


def streaks(weeks):
    days = [c for w in weeks for c in w]
    longest = cur = 0
    for _, n in days:
        cur = cur + 1 if n else 0
        longest = max(longest, cur)
    now = 0
    tail = days[:]
    if tail and tail[-1][1] == 0:  # 오늘 아직 안 했으면 어제부터
        tail = tail[:-1]
    for _, n in reversed(tail):
        if not n:
            break
        now += 1
    best = max(days, key=lambda c: c[1]) if days else ("", 0)
    return longest, now, best


def build_graph(total, weeks):
    W, H = 976, 272
    out = [f'<rect width="{W}" height="{H}" rx="6" fill="{GROUND}"/>']
    if not weeks:
        out.append(f'<text x="44" y="150" font-size="14" fill="{NOTE}">기여 기록을 불러오지 못했어요.</text>')
        return svg_doc(W, H, "".join(out), "기여 그래프")
    longest, now, best = streaks(weeks)
    mx = max((n for w in weeks for _, n in w), default=1) or 1
    nw = len(weeks)
    # 주(week)는 오른쪽으로, 요일은 앞쪽으로 눕힌 투영
    ax, ay = 15.4, 1.1   # 주 1칸
    bx, by = -6.4, 6.2   # 요일 1칸
    ox, oy = 96, 138

    def P(x, y, z):
        return ox + x * ax + y * bx, oy + x * ay + y * by - z

    out.append(box_faces(P, -0.3, -0.3, -6, nw + 0.6, 7.6, 6, *tone(FLOOR)))  # 받침
    for di in range(7):
        for wi, w in enumerate(weeks):
            if di >= len(w):
                continue
            date, n = w[di]
            h = 2 if n == 0 else 6 + 44 * (n / mx) ** 0.7
            if n == 0:
                out.append(box_faces(P, wi + 0.12, di + 0.12, 0, 0.76, 0.76, h, top="#52626a", left="#45535a",
                                     right="#3a464c", sw=0.5))
            else:
                lv = min(3, int(4 * (n / mx) ** 0.5))
                out.append(box_faces(P, wi + 0.12, di + 0.12, 0, 0.76, 0.76, h, top=MOSS_RAMP[lv],
                                     left=SIDE_RAMP[lv][0], right=SIDE_RAMP[lv][1], sw=0.5))
    # 월 표시 (앞쪽 가장자리)
    seen = set()
    for wi, w in enumerate(weeks):
        m = dt.date.fromisoformat(w[0][0]).month
        if m not in seen and wi > 0:
            seen.add(m)
            a, b = P(wi, 7.6, -6)
            out.append(f'<text x="{a:.1f}" y="{b + 16:.1f}" font-size="12" fill="{NOTE}">{m}월</text>')
    bd = dt.date.fromisoformat(best[0]) if best[0] else None
    out.append(f'<text x="44" y="46" font-size="17" font-weight="700" fill="{INK}">최근 1년 기여 {total}회</text>'
               f'<text x="44" y="70" font-size="14" fill="{SUB}">가장 긴 연속 {longest}일 · 지금 연속 {now}일'
               + (f' · 가장 많이 한 날 {bd.month}월 {bd.day}일 ({best[1]}회)' if bd and best[1] else "")
               + '</text>')
    out.append(f'<text x="{W-36}" y="46" text-anchor="end" font-size="13" fill="{NOTE}">높을수록 그날 기여가 많아요</text>')
    return svg_doc(W, H, "\n".join(out), f"최근 1년 기여 {total}회. 가장 긴 연속 {longest}일")


MOSS_RAMP = ["#4f8f3e", "#5aa844", "#93c24a", LIME]
SIDE_RAMP = [(shade("#4f8f3e", .85), shade("#4f8f3e", .68)), (shade("#5aa844", .85), shade("#5aa844", .68)),
             (shade("#93c24a", .85), shade("#93c24a", .68)), (shade(LIME, .85), shade(LIME, .68))]


# ─────────────── 언어 비율 ───────────────
def languages(names):
    tot = {}
    for n in names:
        d = api(f"repos/{USER}/{n}/languages") or {}
        for k, v in d.items():
            tot[k] = tot.get(k, 0) + v
    return sorted(tot.items(), key=lambda kv: -kv[1])


def build_langs(langs):
    W, H = 976, 92
    out = [f'<rect width="{W}" height="{H}" rx="6" fill="{GROUND}"/>',
           f'<text x="44" y="32" font-size="15" font-weight="700" fill="{INK}">언어</text>'
           f'<text x="88" y="32" font-size="13" fill="{NOTE}">공개 저장소 코드 양 기준</text>']
    total = sum(v for _, v in langs) or 1
    top = langs[:5]
    rest = total - sum(v for _, v in top)
    parts = top + ([("기타", rest)] if rest > 0 else [])
    shades = [GREEN, LIME, STEEL, SKIN, BLUSH, "#6b7c84"]
    x0, bw = 44, W - 88
    x = x0
    for i, (k, v) in enumerate(parts):
        w = bw * v / total
        out.append(f'<rect x="{x:.1f}" y="44" width="{max(w - 2, 1):.1f}" height="12" rx="2" fill="{shades[i]}"/>')
        x += w
    lx = x0
    for i, (k, v) in enumerate(parts):
        pct = 100 * v / total
        label = f"{k} {pct:.0f}%" if pct >= 1 else f"{k} <1%"
        out.append(f'<rect x="{lx}" y="70" width="8" height="8" fill="{shades[i]}" stroke="{EDGE}" stroke-width=".5"/>'
                   f'<text x="{lx + 13}" y="78" font-size="13" fill="{SUB}">{escape(label)}</text>')
        lx += 28 + len(label) * 7.8
    return svg_doc(W, H, "\n".join(out), "언어 비율: " + ", ".join(f"{k} {100*v/total:.0f}%" for k, v in parts))


# ─────────────── 저장소 썸네일 (작은 그레이박스) ───────────────
THUMBS = {
    # 쌓인 모듈 (엔진 계층)
    "Bidulgi-Engine": [(0, 0, 0, 3.2, 3.2, 0.6), (0.4, 0.4, 0.6, 2.4, 2.4, 0.6), (0.8, 0.8, 1.2, 1.6, 1.6, 0.6),
                       (1.2, 1.2, 1.8, 0.8, 0.8, 0.8, "m")],
    # 방: 바닥, 벽 두 개, 침대, 쿠션
    "MiSide-PeaceMode": [(0, 0, 0, 3.4, 3, 0.25), (0, 0, 0.25, 3.4, 0.25, 1.8), (0, 0.25, 0.25, 0.25, 2.75, 1.8),
                         (1.6, 0.5, 0.25, 1.6, 1.2, 0.5), (2.5, 0.65, 0.75, 0.55, 0.9, 0.25, "m")],
    # 프레임 두 장 사이에 보간 프레임
    "AnimeFlow": [(0, 0, 0, 3.8, 2.4, 0.2), (0.3, 0.6, 0.2, 0.2, 1.4, 1.6), (1.8, 0.6, 0.2, 0.2, 1.4, 1.6, "m"),
                  (3.3, 0.6, 0.2, 0.2, 1.4, 1.6)],
    # 쓰러진 인형
    "PeoplePlayground-Korean": [(0, 0, 0, 3.6, 2.6, 0.2), (0.6, 0.9, 0.2, 1.4, 0.7, 0.45),
                                (2.0, 1.0, 0.2, 0.55, 0.5, 0.45, "m"), (0.0, 0.8, 0.2, 0.6, 0.35, 0.3),
                                (0.0, 1.25, 0.2, 0.6, 0.35, 0.3), (0.9, 1.6, 0.2, 0.3, 0.6, 0.3)],
    # 큰·중간·작은 상자 (모델 크기)
    "Workspace-2.0": [(0, 0, 0, 3.8, 2.4, 0.2), (0.3, 0.5, 0.2, 1.3, 1.3, 1.6), (1.9, 0.75, 0.2, 0.9, 0.9, 1.0),
                      (3.0, 0.95, 0.2, 0.55, 0.55, 0.55, "m")],
    # 진행 막대
    "EtaCast": [(0, 0, 0, 3.8, 2.2, 0.2), (0.3, 0.8, 0.2, 0.5, 0.6, 0.4), (1.0, 0.8, 0.2, 0.5, 0.6, 0.7),
                (1.7, 0.8, 0.2, 0.5, 0.6, 1.0), (2.4, 0.8, 0.2, 0.5, 0.6, 1.3), (3.1, 0.8, 0.2, 0.5, 0.6, 0.9, "m")],
}


def build_thumb(name):
    W, H = 160, 100
    boxes = THUMBS.get(name) or [(0, 0, 0, 3, 3, 0.3), (0.9, 0.9, 0.3, 1.2, 1.2, 1.2, "m")]
    pts = []
    for b in boxes:
        x, y, z, w, d, h = b[:6]
        for cx in (x, x + w):
            for cy in (y, y + d):
                for cz in (z, z + h):
                    pts.append(iso(cx, cy, cz))
    minx, maxx = min(p[0] for p in pts), max(p[0] for p in pts)
    miny, maxy = min(p[1] for p in pts), max(p[1] for p in pts)
    s = min((W - 28) / (maxx - minx), (H - 22) / (maxy - miny))
    ox = (W - (maxx - minx) * s) / 2 - minx * s
    oy = (H - (maxy - miny) * s) / 2 - miny * s

    def P(x, y, z):
        a, b = iso(x, y, z)
        return ox + a * s, oy + b * s

    out = [f'<rect width="{W}" height="{H}" rx="4" fill="{GROUND}"/>']
    main = THUMB_COLORS.get(name, (STEEL, GREEN))
    order = [boxes[0]] + sorted(boxes[1:], key=lambda b: (b[0] + b[3] / 2) + (b[1] + b[4] / 2) + b[2] * 0.01)
    for b in order:
        x, y, z, w, d, h = b[:6]
        if b is boxes[0]:
            col = FLOOR
        elif len(b) > 6:
            col = main[1]
        else:
            col = main[0]
        out.append(box_faces(P, x, y, z, w, d, h, *tone(col), sw=0.7))
    return svg_doc(W, H, "\n".join(out), name)


THUMB_COLORS = {  # (기본 물체, 강조 물체)
    "Bidulgi-Engine": (STEEL, GREEN),
    "MiSide-PeaceMode": (HOOD, BLUSH),
    "AnimeFlow": (STEEL, LIME),
    "PeoplePlayground-Korean": (SKIN, GREEN),
    "Workspace-2.0": (GREEN, LIME),
    "EtaCast": (GREEN, LIME),
}


SKILLS = [  # (분야, 설명 두 줄, 색)
    ("3D 모델링·애니메이션", "Blender로 캐릭터와 소품을", "만들고 움직임을 붙여요", GREEN),
    ("레벨 디자인", "그레이박스로 공간과 동선을", "먼저 짜보고 다듬어요", LIME),
    ("게임 기획", "시스템과 규칙을", "문서로 정리해요", SKIN),
    ("게임 개발", "Unity (C#) · Unreal (C++)", "직접 만드는 엔진 (C++)", STEEL),
    ("영상 편집", "만든 걸 트레일러나", "작업 기록 영상으로 남겨요", BLUSH),
]


def build_skills():
    W, H = 976, 176
    out = [f'<rect width="{W}" height="{H}" rx="6" fill="{GROUND}"/>']
    n = len(SKILLS)
    pad, gap = 20, 12
    cw = (W - pad * 2 - gap * (n - 1)) / n
    for i, (title, l1, l2, col) in enumerate(SKILLS):
        x0 = pad + i * (cw + gap)
        out.append(f'<rect x="{x0:.1f}" y="20" width="{cw:.1f}" height="{H-40}" rx="4" fill="{PANEL}"/>'
                   f'<rect x="{x0:.1f}" y="20" width="{cw:.1f}" height="4" rx="2" fill="{col}"/>')
        cx, cy, sc = x0 + 30, 62, 15

        def P(x, y, z, cx=cx, cy=cy, sc=sc):
            a, b = iso(x, y, z)
            return cx + a * sc, cy + b * sc
        out.append(box_faces(P, -0.6, -0.6, -0.6, 1.2, 1.2, 1.2, *tone(col), sw=0.8))
        out.append(f'<text x="{x0+16:.1f}" y="108" font-size="15" font-weight="700" fill="{INK}">{escape(title)}</text>'
                   f'<text x="{x0+16:.1f}" y="130" font-size="13" fill="{SUB}">{escape(l1)}</text>'
                   f'<text x="{x0+16:.1f}" y="148" font-size="13" fill="{SUB}">{escape(l2)}</text>')
    label = "하는 일: " + "; ".join(f"{t} - {a} {b}" for t, a, b, _ in SKILLS)
    return svg_doc(W, H, "\n".join(out), label)


def build_readme(rows):
    skills_alt = "하는 일: " + ", ".join(t for t, *_ in SKILLS)
    table = "\n".join(
        f'| <a href="https://github.com/{USER}/{n}"><img src="calm/thumb-{n}.svg" width="120" alt=""/></a> '
        f"| [{n}](https://github.com/{USER}/{n})<br/>{d} | {lang} | {stars} |" for n, d, lang, stars in rows)
    return f"""<img src="calm/header.svg" width="100%" alt="{NAME}, 게임 개발 · 3D 모델링 · 레벨 디자인"/>

{INTRO}

### 하는 일

<img src="calm/skills.svg" width="100%" alt="{skills_alt}"/>

### 저장소

| | 이름 · 설명 | 언어 | ★ |
|---|---|---|---:|
{table}

### 활동

<img src="calm/contrib.svg" width="100%" alt="최근 1년 기여 그래프"/>
<img src="calm/langs.svg" width="100%" alt="언어 비율"/>

<sub>그림은 매일 자동으로 다시 그려져요 · <code>build_calm.py</code></sub>
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    repos = api(f"users/{USER}/repos?per_page=100&sort=pushed") or []
    info = {r["name"]: r for r in repos if isinstance(r, dict) and not r.get("fork") and r["name"] != USER}
    names = [n for n, _ in REPOS if n in info] + [n for n in info if n not in dict(REPOS)]
    if not names:
        names = [n for n, _ in REPOS]
    descs = dict(REPOS)
    rows = [(n, descs.get(n) or (info.get(n, {}).get("description") or ""),
             info.get(n, {}).get("language") or "", info.get(n, {}).get("stargazers_count", 0)) for n in names]
    OUT.mkdir(exist_ok=True)
    total, weeks = contributions()
    files = {"header.svg": build_header(), "skills.svg": build_skills(), "contrib.svg": build_graph(total, weeks),
             "langs.svg": build_langs(languages(names))}
    for n in names:
        files[f"thumb-{n}.svg"] = build_thumb(n)
    for old in OUT.glob("thumb-*.svg"):
        if old.name not in files:
            old.unlink()
    for f, s in files.items():
        (OUT / f).write_text(s, encoding="utf-8")
    (ROOT / "README.md").write_text(build_readme(rows), encoding="utf-8")
    print("생성 완료:", ", ".join(files), "+ README.md · 기여", total)


if __name__ == "__main__":
    main()
