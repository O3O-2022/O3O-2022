"""
GitHub 프로필 README 생성기 (field 버전).

    python build_field.py

색은 프로필 사진에서 뽑았습니다: 초록 머리, 흰 후드, 가슴의 노란 연두 태그, 짙은 옷/배경.
데이터 가져오는 부분(API, 기여, 언어)은 build_calm.py 것을 그대로 씁니다.
"""
import datetime as dt
import math
import pathlib
import sys
from xml.sax.saxutils import escape

from build_calm import REPOS, USER, NAME, api, contributions, streaks, languages

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "field"
W = 840

# ── 색 ──
BG = "#121618"        # 짙은 옷 / 배경
CARD = "#181d20"
LINE = "#262e32"
CELL = "#1f2629"      # 기여 0칸
HOOD = "#eef1f0"      # 흰 후드 → 본문 글자
MUTED = "#8a979c"
DIM = "#5d6a6f"
GREEN = "#4caf3c"     # 머리
GREEN_DK = "#2c7429"
GREEN_LT = "#93d266"
LIME = "#d6e93a"      # 가슴 태그
SKIN = "#f0c9b4"

SANS = ("Inter,'Pretendard Variable',Pretendard,'Segoe UI','Apple SD Gothic Neo','Malgun Gothic',"
        "'Noto Sans KR',system-ui,sans-serif")
MONO = ("'JetBrains Mono','SF Mono','Cascadia Mono',Consolas,'D2Coding','Malgun Gothic',"
        "ui-monospace,monospace")

INTRO = ("블렌더로 모델링하고 애니메이션을 만들고, Unity와 Unreal에서 레벨을 짜고 기획합니다. "
         "만든 건 영상으로 편집해서 남겨요. 요즘은 C++로 작은 게임 엔진 "
         f"[Bidulgi-Engine](https://github.com/{USER}/Bidulgi-Engine)을 만들고 있습니다.")

SKILLS = [  # (분야, 한 줄 설명, 도구)
    ("3D 모델링 · 애니메이션", "캐릭터와 소품을 만들고 움직임까지 붙입니다", "Blender"),
    ("레벨 디자인", "그레이박스로 동선을 먼저 짜고 다듬어요", "Unity · Unreal"),
    ("게임 기획", "시스템과 규칙을 문서로 정리합니다", "Docs · Sheets"),
    ("게임 개발", "엔진 위에서, 또는 엔진부터 직접", "C++ · C# · Python"),
    ("영상 편집", "만든 걸 보여 주는 짧은 영상으로", "Premiere · DaVinci"),
]

LANG_COLORS = {"C++": GREEN, "C#": LIME, "Python": HOOD, "C": GREEN_LT, "HTML": SKIN,
               "JavaScript": SKIN, "TypeScript": SKIN, "Shell": MUTED}
EXTRA = [GREEN_DK, "#a7b4b8", SKIN, GREEN_LT, DIM]


def svg(h, body, label, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'role="img" aria-label="{escape(label)}">\n<title>{escape(label)}</title>\n'
            f'<defs>{defs}</defs>\n{body}\n</svg>\n')


def text(x, y, s, size=14, fill=HOOD, weight=400, font=SANS, anchor="start", ls=0, extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{ls}" {extra}>{escape(str(s))}</text>')


def tw(s, size):
    """대략적인 글자 폭 (한글은 1em, 나머지 0.56em)."""
    return sum(size if ord(c) > 0x1100 else size * 0.6 for c in s)


def wrap(s, size, width):
    lines, cur = [], ""
    for word in s.split(" "):
        t = (cur + " " + word).strip()
        if tw(t, size) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = word
    return lines + [cur] if cur else lines


def label(x, y, num, title):
    return (text(x, y, num, 12, LIME, 500, MONO, ls=1) +
            text(x + 28, y, title.upper(), 12, MUTED, 500, MONO, ls=2))


# ─────────────── 헤더 ───────────────
def build_header():
    h = 320
    tape = "BIDULGI-ENGINE  ◆  C++  ◆  PRE-ALPHA  ◆  NOW BUILDING  ◆  "
    seg = 520  # 테이프 문구 한 번의 길이 (textLength로 고정 → 이음매 없음)
    strands = [  # 머리카락 결처럼 비스듬히 지나가는 굵은 선 (x1, y1, x2, y2, 두께, 색)
        (520, 360, 760, -40, 64, GREEN_DK),
        (585, 380, 845, -30, 58, GREEN),
        (660, 390, 900, 10, 40, GREEN_LT),
        (735, 380, 930, 40, 22, GREEN),
        (470, 380, 640, 80, 12, GREEN_LT),
    ]
    s = "".join(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="{col}" stroke-width="{w}" '
                f'stroke-linecap="round"/>' for a, b, c, d, w, col in strands)
    # 앞머리 핀 (사진 속 흰 S자 핀)
    pin = (f'<path d="M 700 92 q 22 -16 38 0 q 14 14 -6 24 l -26 12 q -20 10 -6 24 q 16 16 38 0" '
           f'fill="none" stroke="{HOOD}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>')
    reps = "".join(text(i * seg, 0, tape, 13, BG, 700, MONO, extra=f'textLength="{seg}" lengthAdjust="spacing"')
                   for i in range(4))
    tape_g = (f'<g transform="translate(430 268) rotate(-9)">'
              f'<rect x="-40" y="-21" width="560" height="32" fill="{LIME}"/>'
              f'<g clip-path="url(#tapeclip)"><g class="run" transform="translate(0 0)">{reps}</g></g></g>')
    defs = (f'<clipPath id="card"><rect width="{W}" height="{h}" rx="16"/></clipPath>'
            f'<clipPath id="tapeclip"><rect x="-40" y="-21" width="560" height="32"/></clipPath>'
            '<style>.run{animation:run 24s linear infinite}'
            f'@keyframes run{{from{{transform:translateX(0)}}to{{transform:translateX(-{seg}px)}}}}'
            '@media (prefers-reduced-motion:reduce){.run{animation:none}}</style>')
    meta = [("NOW", "Bidulgi-Engine"), ("TOOLS", "Blender · Unity · Unreal"), ("LANG", "C++ · C# · Python")]
    m = ""
    for i, (k, v) in enumerate(meta):
        y = 240 + i * 24
        m += text(48, y, k, 11, DIM, 500, MONO, ls=2) + text(110, y, v, 13, HOOD, 400, MONO)
    body = (f'<g clip-path="url(#card)"><rect width="{W}" height="{h}" fill="{BG}"/>'
            f'<g opacity=".96">{s}</g>{pin}{tape_g}</g>'
            f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="16" fill="none" stroke="{LINE}"/>'
            + text(48, 62, f"{USER.upper()}  /  GAME DEV", 12, MUTED, 500, MONO, ls=2)
            + text(44, 140, NAME, 76, HOOD, 800, SANS, ls=-3)
            + f'<rect x="48" y="185" width="40" height="5" fill="{LIME}"/>'
            + text(100, 192, "게임 개발 · 3D 모델링 · 레벨 디자인", 17, MUTED, 500)
            + m)
    return svg(h, body, f"{NAME}, 게임 개발 · 3D 모델링 · 레벨 디자인", defs)


# ─────────────── 하는 일 ───────────────
def build_skills():
    row, top = 58, 56
    h = top + row * len(SKILLS) + 8
    b = label(0, 20, "01", "하는 일")
    for i, (title, desc, tools) in enumerate(SKILLS):
        y = top + i * row
        b += f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{LINE}"/>'
        b += text(0, y + 35, f"{i + 1:02d}", 12, DIM, 500, MONO)
        b += text(44, y + 36, title, 17, HOOD, 700)
        b += text(280, y + 36, desc, 14, MUTED)
        b += text(W, y + 35, tools, 12, GREEN_LT, 500, MONO, "end")
    b += f'<line x1="0" y1="{h - 8}" x2="{W}" y2="{h - 8}" stroke="{LINE}"/>'
    return svg(h, b, "하는 일: " + ", ".join(t for t, *_ in SKILLS))


# ─────────────── 저장소 카드 ───────────────
CW, CH = 412, 150


def build_card(i, name, desc, lang, stars, tag):
    col = LANG_COLORS.get(lang, MUTED)
    b = (f'<rect x=".5" y=".5" width="{CW - 1}" height="{CH - 1}" rx="12" fill="{CARD}" stroke="{LINE}"/>'
         + text(24, 36, f"{i:02d}", 11, DIM, 500, MONO, ls=1))
    if tag:
        tx = 52
        b += (f'<rect x="{tx}" y="23" width="{tw(tag, 10) + len(tag) + 16:.0f}" height="18" rx="3" fill="{LIME}"/>'
              + text(tx + 8, 36, tag, 10, BG, 700, MONO, ls=1))
    b += text(24, 72, name, 21, HOOD, 700, ls=-0.4)
    for j, line in enumerate(wrap(desc, 14, CW - 48)[:2]):
        b += text(24, 98 + j * 20, line, 14, MUTED)
    b += (f'<circle cx="{CW - 24 - tw(lang, 12) - 14:.0f}" cy="32" r="4.5" fill="{col}"/>'
          + text(CW - 24, 36, lang or "—", 12, MUTED, 500, MONO, "end"))
    if stars:
        b += text(CW - 24, CH - 20, f"★ {stars}", 12, LIME, 500, MONO, "end")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{CW}" height="{CH}" viewBox="0 0 {CW} {CH}" '
            f'role="img" aria-label="{escape(name)}"><title>{escape(name)}</title>{b}</svg>\n')


def build_title(num, title):
    return svg(36, label(0, 22, num, title), title)


# ─────────────── 활동 ───────────────
RAMP = [CELL, GREEN_DK, GREEN, GREEN_LT, LIME]


def build_activity(total, weeks):
    longest, now, best = streaks(weeks)
    h = 310
    b = label(0, 20, "03", "활동")
    stats = [(f"{total:,}", "지난 1년 기여"), (f"{now}일", "현재 연속"), (f"{longest}일", "최장 연속"),
             (f"{best[1]}", "하루 최다" + (f" · {best[0][5:].replace('-', '.')}" if best[0] else ""))]
    for i, (v, k) in enumerate(stats):
        x = i * 210
        b += text(x, 86, v, 38, HOOD if i else LIME, 800, SANS, ls=-1.5) + text(x, 112, k, 12, MUTED, 500)
    step = W / 53
    cell = round(step - 3, 1)
    gx, gy = 0, 150
    days = [c for w in weeks for c in w]
    mx = max([n for _, n in days] or [1]) or 1
    lastm = None
    for wi, w in enumerate(weeks[-53:]):
        for d, n in w:
            wd = (dt.date.fromisoformat(d).weekday() + 1) % 7  # 일요일=0
            lvl = 0 if n == 0 else 1 + min(3, int(3.999 * math.log1p(n) / math.log1p(mx)))
            b += (f'<rect x="{gx + wi * step:.1f}" y="{gy + wd * step:.1f}" width="{cell}" height="{cell}" '
                  f'rx="2.5" fill="{RAMP[lvl]}"/>')
        m = dt.date.fromisoformat(w[0][0]).month
        if m != lastm and wi < 51:
            b += text(round(gx + wi * step, 1), gy - 10, f"{m}월", 11, DIM, 500, MONO)
            lastm = m
    ly = round(gy + 7 * step + 20)
    b += text(0, ly + 9, "적음", 11, DIM, 500)
    for i, c in enumerate(RAMP):
        b += f'<rect x="{34 + i * 16}" y="{ly}" width="{cell}" height="{cell}" rx="2.5" fill="{c}"/>'
    b += text(34 + 5 * 16 + 4, ly + 9, "많음", 11, DIM, 500)
    return svg(h, b, f"최근 1년 기여 {total}회, 최장 연속 {longest}일")


def build_langs(langs):
    tot = sum(v for _, v in langs) or 1
    top = langs[:5]
    rest = tot - sum(v for _, v in top)
    if rest > 0:
        top.append(("기타", rest))
    h = 96
    b = label(0, 20, "04", "언어")
    x, ex = 0.0, iter(EXTRA)
    cols = [LANG_COLORS.get(n) or next(ex, DIM) for n, _ in top]
    for (n, v), c in zip(top, cols):
        wdt = (W - 2 * (len(top) - 1)) * v / tot
        b += f'<rect x="{x:.1f}" y="40" width="{max(wdt, 2):.1f}" height="10" fill="{c}"/>'
        x += wdt + 2
    lx = 0
    for (n, v), c in zip(top, cols):
        pct = f"{100 * v / tot:.1f}%"
        b += (f'<rect x="{lx}" y="72" width="8" height="8" fill="{c}"/>' + text(lx + 14, 80, n, 13, HOOD, 600)
              + text(lx + 22 + tw(n, 13) * 1.05, 80, pct, 12, MUTED, 400, MONO))
        lx += 22 + tw(n, 13) * 1.05 + tw(pct, 12) + 26
    return svg(h, b, "언어 비율: " + ", ".join(f"{n} {100 * v / tot:.0f}%" for n, v in top))


# ─────────────── README ───────────────
def build_readme(cards):
    pairs = [cards[i:i + 2] for i in range(0, len(cards), 2)]
    grid = "\n".join(
        "<p>" + "&nbsp;".join(f'<a href="https://github.com/{USER}/{n}"><img src="field/repo-{n}.svg" '
                               f'width="49%" alt="{escape(n)}: {escape(d)}"/></a>' for n, d in pair) + "</p>"
        for pair in pairs)
    return f"""<img src="field/header.svg" width="100%" alt="{NAME}, 게임 개발 · 3D 모델링 · 레벨 디자인"/>

{INTRO}

<br/>

<img src="field/skills.svg" width="100%" alt="하는 일: {', '.join(t for t, *_ in SKILLS)}"/>

<br/>

<img src="field/title-repos.svg" width="100%" alt="저장소"/>

{grid}

<br/>

<img src="field/activity.svg" width="100%" alt="최근 1년 기여 그래프"/>

<img src="field/langs.svg" width="100%" alt="언어 비율"/>

<sub>매일 자정에 다시 그려져요 · <code>build_field.py</code></sub>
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
    top_star = max(rows, key=lambda r: r[3])[0] if rows and max(r[3] for r in rows) > 0 else None
    OUT.mkdir(exist_ok=True)
    total, weeks = contributions()
    files = {"header.svg": build_header(), "skills.svg": build_skills(),
             "title-repos.svg": build_title("02", "저장소"),
             "activity.svg": build_activity(total, weeks), "langs.svg": build_langs(languages(names))}
    for i, (n, d, lang, st) in enumerate(rows, 1):
        tag = "NOW" if n == "Bidulgi-Engine" else ("POPULAR" if n == top_star else "")
        files[f"repo-{n}.svg"] = build_card(i, n, d, lang, st, tag)
    for old in OUT.glob("repo-*.svg"):
        if old.name not in files:
            old.unlink()
    for f, s in files.items():
        (OUT / f).write_text(s, encoding="utf-8")
    (ROOT / "README.md").write_text(build_readme([(n, d) for n, d, *_ in rows]), encoding="utf-8")
    print("생성 완료:", ", ".join(files), "+ README.md · 기여", total)


if __name__ == "__main__":
    main()
