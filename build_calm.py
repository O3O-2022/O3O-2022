"""
GitHub 프로필 README 생성기 (차분한 버전).

    python build_calm.py

방향: 레벨 디자이너의 '그레이박스'(회색 상자로 먼저 짜보는 레벨 초안).
헤더 한 장만 그림으로 만들고, 나머지는 GitHub 기본 마크다운으로 둡니다.
저장소 목록·언어·스타는 GitHub API에서 가져옵니다.
"""
import json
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

# ── 색: 그레이박스 회색 + 이끼색 하나 (플레이어와 동선에만) ──
GROUND = "#e7e6e2"
TOP = "#f6f5f2"
LEFT = "#d3d1cb"
RIGHT = "#bab8b1"
EDGE = "#8f8d86"
INK = "#2a2a28"
SUB = "#5f5e59"
NOTE = "#77756f"
MOSS = "#5c7a3a"
FONT = "Pretendard,'Pretendard Variable','Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',system-ui,sans-serif"


def api(path):
    try:
        req = urllib.request.Request(f"https://api.github.com/{path}",
                                     headers={"User-Agent": "profile-readme-builder"})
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
    (0, 0, 0, 12, 7, 0.35),        # 바닥
    (0, 0, 0.35, 5, 0.5, 2.2),     # 뒤쪽 벽
    (1, 1.5, 0.35, 3, 3, 0.9),     # 스폰 단
    (4, 2.3, 0.35, 0.7, 1.6, 0.6), # 계단 1
    (4.7, 2.3, 0.35, 0.7, 1.6, 1.05),  # 계단 2
    (5.4, 1.8, 0.35, 2.6, 2.6, 1.5),   # 가운데 단
    (8.2, 0.3, 0.35, 0.9, 0.9, 3.0),   # 기둥 (시야 가림)
    (9.4, 1.6, 0.35, 2, 2.8, 2.2), # 목표 단
    (0.4, 5.2, 0.35, 2, 1.2, 0.5), # 낮은 엄폐물
]
# 플레이어 동선 (박스 윗면 위)
ROUTE = [(2.5, 3.0, 1.25), (4.35, 3.1, 0.95), (5.05, 3.1, 1.4), (6.7, 3.1, 1.85),
         (8.0, 3.0, 1.85), (8.7, 3.0, 2.9), (9.4, 3.0, 2.55), (10.3, 3.0, 2.55)]


def build_header():
    W, H = 976, 280
    # 투영 후 범위를 오른쪽 영역에 맞춤
    pts = []
    for x, y, z, w, d, h in BOXES:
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
    fx, fy, fz, fw, fd, fh = BOXES[0]
    top = fz + fh
    for gx in range(1, fw):
        (a, b), (c, d) = P(gx, 0, top), P(gx, fd, top)
        out.append(f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{d:.1f}" stroke="{EDGE}" stroke-opacity="0.22"/>')
    for gy in range(1, fd):
        (a, b), (c, d) = P(0, gy, top), P(fw, gy, top)
        out.append(f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{d:.1f}" stroke="{EDGE}" stroke-opacity="0.22"/>')
    # 상자: 뒤에서 앞으로
    order = [BOXES[0]] + sorted(BOXES[1:], key=lambda b: (b[0] + b[2] / 2) + (b[1] + b[3] / 2))
    for i, (x, y, z, w, d, h) in enumerate(order):
        g = []
        g.append(poly([P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)], LEFT))
        g.append(poly([P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)], RIGHT))
        g.append(poly([P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)], TOP))
        out.append("".join(g))
        if i == 0:
            # 바닥 위 칸 선을 바닥 윗면 위에 다시 그림
            out.extend(out[1:1 + (fw - 1) + (fd - 1)])
    # 동선
    rp = [P(*r) for r in ROUTE]
    path = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in rp)
    out.append(f'<path id="route" d="{path}" fill="none" stroke="{MOSS}" stroke-width="1.6" '
               f'stroke-dasharray="5 4" stroke-linecap="round" stroke-linejoin="round"/>')
    # 스폰 표시와 목표 깃발
    sx, sy = rp[0]
    out.append(f'<ellipse cx="{sx:.1f}" cy="{sy:.1f}" rx="{0.42*s*C30:.1f}" ry="{0.42*s*S30:.1f}" '
               f'fill="none" stroke="{MOSS}" stroke-width="1.4"/>')
    gx, gy = rp[-1]
    out.append(f'<line x1="{gx:.1f}" y1="{gy:.1f}" x2="{gx:.1f}" y2="{gy-30:.1f}" stroke="{INK}" stroke-width="1.4"/>'
               f'<path d="M{gx:.1f},{gy-30:.1f} l14,4.5 l-14,4.5 Z" fill="{MOSS}"/>')
    # 플레이어 (캡슐) — 동선을 따라 천천히 이동, 동작 줄이기 설정이면 멈춤
    out.append(f'<style>.pl{{offset-path:path("{path}");offset-rotate:0deg;animation:walk 9s linear infinite}}'
               f'@keyframes walk{{0%,8%{{offset-distance:0%}}88%,100%{{offset-distance:100%}}}}'
               f'@media (prefers-reduced-motion:reduce){{.pl{{animation:none}}}}</style>'
               f'<g class="pl"><rect x="-4.5" y="-17" width="9" height="17" rx="4.5" fill="{MOSS}"/>'
               f'<rect x="-4.5" y="-17" width="9" height="17" rx="4.5" fill="none" stroke="{INK}" stroke-opacity=".35"/></g>')
    # 주석 (선 + 짧은 글)
    def note(px, py, dx, dy, text, anchor="start"):
        tx, ty = px + dx, py + dy
        return (f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="{NOTE}" stroke-width="0.8"/>'
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="1.8" fill="{NOTE}"/>'
                f'<text x="{tx + (4 if anchor == "start" else -4):.1f}" y="{ty + 4:.1f}" text-anchor="{anchor}" '
                f'font-size="12" fill="{NOTE}">{escape(text)}</text>')
    jx, jy = P(8.35, 3.0, 2.5)
    px_, py_ = P(8.65, 0.75, 3.35)
    out.append(note(sx - 4, sy - 8, -22, -22, "스폰", "end"))
    out.append(note(gx + 9, gy - 24, 18, -8, "목표"))
    out.append(note(px_, py_, 20, -14, "시야 가림"))
    # 왼쪽 글
    out.append(f'<text x="44" y="126" font-size="40" font-weight="700" fill="{INK}" letter-spacing="-0.8">{NAME}</text>'
               f'<text x="46" y="160" font-size="16" fill="{SUB}">게임 개발 · 3D 모델링 · 레벨 디자인</text>'
               f'<text x="46" y="244" font-size="12" fill="{NOTE}">그레이박스 레벨 초안, 1칸 = 1m</text>')
    body = "\n".join(out)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="{NAME}, 게임 개발자. 회색 상자로 만든 레벨 초안 그림" font-family="{FONT}">\n'
            f'{body}\n</svg>\n')


def build_readme(rows):
    table = "\n".join(
        f"| [{n}](https://github.com/{USER}/{n}) | {d} | {lang} | {stars} |" for n, d, lang, stars in rows)
    return f"""<img src="calm/header.svg" width="100%" alt="{NAME}, 게임 개발 · 3D 모델링 · 레벨 디자인"/>

{INTRO}

**쓰는 도구** &nbsp; {TOOLS}

### 저장소

| 이름 | 설명 | 언어 | ★ |
|---|---|---|---:|
{table}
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
    (OUT / "header.svg").write_text(build_header(), encoding="utf-8")
    (ROOT / "README.md").write_text(build_readme(rows), encoding="utf-8")
    print("생성 완료: calm/header.svg + README.md ·", [r[0] for r in rows])


if __name__ == "__main__":
    main()
