"""
GitHub 프로필 README 생성기 (field 버전, 애니메이션).

    python build_field.py

색은 프로필 사진에서 뽑았습니다: 초록 머리, 흰 후드, 가슴의 노란 연두 태그, 짙은 옷/배경.
움직임은 SVG 안의 CSS 애니메이션이라 README 이미지로도 재생됩니다 (JS 없음).
'동작 줄이기' 설정을 켠 사람에게는 멈춘 완성 화면이 보입니다.
데이터 가져오는 부분(API, 언어)은 build_calm.py 것을 그대로 씁니다.
"""
import datetime as dt
import math
import pathlib
import re
import sys
import urllib.request
from xml.sax.saxutils import escape

from build_calm import REPOS, USER, NAME, api, contributions, streaks, languages

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "field"
HW = 840                 # 헤더·패널 바깥 폭 (README에서 모두 같은 비율로 보이게)
PAD = 32
W = HW - 2 * PAD          # 패널 안쪽 폭
HIDE = {"EtaCast"}  # 목록에서 뺄 저장소

# 카드 순서와 설명. (이름, 설명, 언어) — 언어는 비공개라 API로 못 읽을 때 씀.
# 비공개 저장소도 여기 있으면 'SOON'(공개 예정) 태그로 미리 보여 주고, 공개되면 자동으로 태그가 바뀝니다.
SHOW = [
    ("Bidulgi-Engine", "텍스트 기반 범용 게임 엔진. 아직 프리알파", "C++"),
    ("Anvil", "텍스트와 명령으로 Unreal 게임을 짓는 UE 5.5 에디터 플러그인", "C++"),
    ("FilmCraft-GPU", "FilmCraft 내보내기를 GPU 렌더러 + NVENC로 빠르고 안정적으로. 검증과 벤치마크까지", "Python"),
    ("MiSide-PeaceMode", "MiSide 비공식 평화 모드 (BepInEx 플러그인)", "C#"),
    ("AnimeFlow", "RIFE 프레임 보간으로 애니메이션을 부드럽게", "Python"),
    ("PeoplePlayground-Korean", "People Playground 비공식 한국어 패치", "C#"),
    ("Workspace-2.0", "Claude Code 서브세션을 알맞은 모델에 나눠 주는 스킬", "Python"),
    ("FLowstate", "Claude와 대화하면서 FL Studio로 음악을 만드는 MCP 서버", "Python"),
]

# ── 색 ──
BG = "#121618"
CARD = "#181d20"
LINE = "#262e32"
CELL = "#1f2629"
HOOD = "#eef1f0"
MUTED = "#8a979c"
DIM = "#5d6a6f"
GREEN = "#4caf3c"
GREEN_DK = "#2c7429"
GREEN_LT = "#93d266"
LIME = "#d6e93a"
SKIN = "#f0c9b4"

SANS = ("Inter,'Pretendard Variable',Pretendard,'Segoe UI','Apple SD Gothic Neo','Malgun Gothic',"
        "'Noto Sans KR',system-ui,sans-serif")
MONO = ("'JetBrains Mono','SF Mono','Cascadia Mono',Consolas,'D2Coding','Malgun Gothic',"
        "ui-monospace,monospace")

# ── 움직임 ──
SNAP = "cubic-bezier(.34,1.56,.64,1)"     # 살짝 넘쳤다 돌아오는 (쫀득)
SNAP2 = "cubic-bezier(.2,1.9,.4,1)"       # 더 세게 튕기는
OUT_ = "cubic-bezier(.16,1,.3,1)"         # 빠르게 들어와 부드럽게 멈춤
INOUT = "cubic-bezier(.65,0,.35,1)"

BASE_CSS = (
    ".fb{transform-box:fill-box;transform-origin:center}"
    ".fl{transform-box:fill-box;transform-origin:left center}"
    ".fbm{transform-box:fill-box;transform-origin:center bottom}"
    "@keyframes fadeIn{from{opacity:0}}"
    "@keyframes fadeUp{from{opacity:0;transform:translateY(14px)}}"
    "@keyframes slideL{from{opacity:0;transform:translateX(-26px)}}"
    "@keyframes slideR{from{opacity:0;transform:translateX(26px)}}"
    "@keyframes rise{from{transform:translateY(1.25em)}}"
    "@keyframes growX{from{transform:scaleX(0)}}"
    "@keyframes flipY{from{opacity:0;transform:scaleY(0)}}"
    "@keyframes pop{0%{opacity:0;transform:scale(.55)}55%{opacity:1;transform:scale(1.12)}"
    "75%{transform:scale(.96)}100%{transform:none}}"
    "@keyframes cardIn{0%{opacity:0;transform:translateY(18px) scale(.96)}60%{opacity:1;"
    "transform:translateY(-3px) scale(1.01)}100%{transform:none}}"
    "@keyframes stamp{0%{opacity:0;transform:scale(2.2) rotate(-14deg)}55%{opacity:1;"
    "transform:scale(.86) rotate(4deg)}75%{transform:scale(1.06) rotate(-1deg)}100%{transform:none}}"
    "@keyframes drop{0%{opacity:0;transform:translateY(-22px) scaleY(1.25) scaleX(.85)}"
    "55%{opacity:1;transform:translateY(0) scaleY(.78) scaleX(1.15)}75%{transform:scaleY(1.06) scaleX(.97)}"
    "100%{transform:none}}"
    "@keyframes draw{from{stroke-dashoffset:1}}"
    "@keyframes blink{50%{opacity:0}}"
    "@keyframes march{to{stroke-dashoffset:-20}}"
    "@keyframes twinkle{0%,82%,100%{transform:none}88%{transform:scale(1.45) rotate(72deg)}"
    "94%{transform:scale(.9) rotate(72deg)}}"
    "@keyframes ring{0%{opacity:.8;transform:scale(1)}100%{opacity:0;transform:scale(2.6)}}"
    "@keyframes shine{0%{transform:translateX(0) skewX(-20deg)}14%,100%{transform:translateX(1000px) skewX(-20deg)}}"
)
REDUCE = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def a(name, dur, delay=0.0, ease=SNAP, loop=False):
    return f"{name} {dur}s {ease} {delay:.2f}s {'infinite' if loop else '1'} both"


def st(*anims, extra=""):
    return f' style="animation:{", ".join(anims)}{";" + extra if extra else ""}"'


INTRO = ("7년 차 게임 개발자입니다. AI가 나온 뒤로 하는 일이 셋으로 늘었어요. "
         "무엇을 왜 만들지 정하는 **기획자**, 직접 짜는 **개발자**, AI가 만든 결과물을 읽고 고르는 **검토자**. "
         "블렌더로 모델링하고, Unity와 Unreal에서 레벨을 짜고, 만든 건 영상으로 남겨요. "
         f"요즘은 C++로 작은 게임 엔진 [Bidulgi-Engine](https://github.com/{USER}/Bidulgi-Engine)을 만들고 있습니다.")

ROLES = [  # (이름, 영문, 설명)
    ("기획자", "PLAN", "무엇을 왜 만들지 정하고 AI가 읽을 설계를 씁니다"),
    ("개발자", "BUILD", "7년 동안 직접 짜 온 손으로 이제 AI와 같이 짭니다"),
    ("검토자", "REVIEW", "AI가 만든 코드와 결과물을 읽고 고르고 고칩니다"),
]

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



def svg(h, body, label_, css="", defs="", w=W, panel=False):
    """panel=True: 짙은 판 위에 올려서 라이트 테마에서도 보이게."""
    if panel:
        body = (f'<rect x=".5" y=".5" width="{w + 2 * PAD - 1}" height="{h + 2 * PAD - 1}" rx="16" fill="{BG}" '
                f'stroke="{LINE}"{st(a("fadeIn", .4, 0, "ease-out"))}/><g transform="translate({PAD} {PAD})">{body}</g>')
        w, h = w + 2 * PAD, h + 2 * PAD
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(label_)}">\n<title>{escape(label_)}</title>\n'
            f'<defs><style>{BASE_CSS}{css}{REDUCE}</style>{defs}</defs>\n{body}\n</svg>\n')


def text(x, y, s, size=14, fill=HOOD, weight=400, font=SANS, anchor="start", ls=0, extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{ls}" {extra}>{escape(str(s))}</text>')


def tw(s, size):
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


# ── 젤리 움직임: 로고에서 시작해 모든 구역이 같이 씀 ──
CROUCH, AIR = .22, .44   # 웅크리는 시간, 떠 있는 시간


def bake(name, dur, fn, fps=30, period=None):
    """fn(초) → CSS 선언. 물리식으로 계산한 움직임을 촘촘한 키프레임으로 구움 (linear로 재생).

    period를 주면 그 주기의 앞 dur초만 움직이고 나머지는 쉼."""
    n = max(2, round(dur * fps))
    total = period or dur
    fr = [(100 * dur * i / n / total, fn(dur * i / n)) for i in range(n + 1)]
    if period and period > dur:
        fr.append((100, fn(0)))
    # 앞뒤와 똑같은 프레임은 빼서 파일을 줄임
    keep = [f for i, f in enumerate(fr) if i in (0, len(fr) - 1) or not fr[i - 1][1] == f[1] == fr[i + 1][1]]
    return f"@keyframes {name}{{" + "".join(f"{q:.4g}%{{{d}}}" for q, d in keep) + "}"


def play(name, dur, delay, loop=False, at=None):
    """구운 움직임 재생. at=(x, y)는 눌리고 도는 기준점(px)."""
    return st(a(name, dur, delay, "linear", loop), extra=f"transform-origin:{at[0]:g}px {at[1]:g}px" if at else "")


def smooth(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def jelly(t, first, kick, hz=2.5, damp=5.0):
    """젤리처럼 출렁이다 잦아드는 값. first에서 출발해 kick 쪽으로 먼저 눌림."""
    w = 2 * math.pi * hz * t
    return math.exp(-damp * t) * (first * math.cos(w) + kick * math.sin(w))


def squash(sy):
    """부피가 유지되게: 눌린 만큼 옆으로 퍼짐."""
    return f"scale({sy ** -.8:.3f},{sy:.3f})"


def jump_y(t, height):
    p = (t - CROUCH) / AIR
    return -height * 4 * p * (1 - p) if 0 < p < 1 else 0


def jump(height, power):
    """점프: 웅크림 → 늘어나며 도약 → 착지해서 출렁. height는 px."""
    def fn(t):
        if t < CROUCH:
            sy, rot = 1 - .24 * power * smooth(t / (CROUCH * .8)), 3 * power * smooth(t / CROUCH)
        elif t < CROUCH + AIR:
            p = (t - CROUCH) / AIR
            up = smooth(p / .22)
            sy = (1 - .24 * power) * (1 - up) + (1 + .2 * power * (2 * p - 1) ** 2) * up
            rot = 3 * power * (1 - up) - 8 * power * math.sin(math.pi * p) * up
        else:
            q = t - CROUCH - AIR
            sy, rot = 1 + power * jelly(q, .2, -.34), power * jelly(q, 0, 5, 2.0, 4.2)
        return f"transform:translateY({jump_y(t, height):.1f}px) rotate({rot:.2f}deg) {squash(sy)}"
    return fn


def fly(dist, ang, dur, sink=0.0, spin=0):
    """파편: 확 튀어나가 공기에 밀려 느려지고, 살짝 가라앉으며 작아짐. 거리는 px."""
    def fn(t):
        p = t / dur
        go = dist * (1 - math.exp(-6 * p)) / (1 - math.exp(-6))
        scale = min(1, .3 + p * 6) * (1 - smooth((p - .55) / .45))
        return (f"opacity:{0 if p in (0, 1) else 1};transform:translate({math.cos(ang) * go:.1f}px,"
                f"{math.sin(ang) * go + sink * p * p:.1f}px) rotate({spin * p:.0f}deg) scale({scale:.2f})")
    return fn


def burst(uid, x, y, n, dist, size, cols, delay, period, spread=(0.0, 2 * math.pi), dur=.8):
    """주기마다 작은 네모 파편이 튐. (본문, css)"""
    body = css = ""
    for i in range(n):
        ang = spread[0] + (spread[1] - spread[0]) * (i + .5) / n
        css += bake(f"{uid}{i}", dur, fly(dist * (1 if i % 2 else .7), ang, dur, dist * .3, 180), fps=14 / dur, period=period)
        body += (f'<rect x="{x - size / 2:g}" y="{y - size / 2:g}" width="{size}" height="{size}" fill="{cols[i % len(cols)]}" '
                 f'opacity="0"{play(f"{uid}{i}", period, delay, True, (x, y))}/>')
    return body, css


def label(x, y, num, title, delay=0.0, uid="lb", ncol=LIME):
    """섹션 이름표: 번호는 뒤집히며, 제목은 가림막 뒤에서 미끄러져 나옵니다."""
    return (f'<g class="fb"{st(a("flipY", .5, delay, SNAP2))}>{text(x, y, num, 12, ncol, 500, MONO, ls=1)}</g>'
            f'<clipPath id="{uid}"><rect x="{x + 24}" y="{y - 16}" width="600" height="22"/></clipPath>'
            f'<g clip-path="url(#{uid})"><g{st(a("slideL", .6, delay + .12, OUT_))}>'
            f'{text(x + 28, y, title, 13, MUTED, 600, SANS)}</g></g>')



# ─────────────── 팀 로고 (ZIP) ───────────────
# 원본 도트 아이콘의 색 (CSS 클래스로 칠함)
ZIP_COLORS = {"paper": "#f3eddd", "hi": "#fdfbf3", "line": "#e4dbc0", "fold": "#b2a786", "shade": "#c8bfa6",
              "band": "#4a59da", "bandhi": "#7c89fd", "banddk": "#2d359f", "ink": "#1d2270", "letter": "#ffffff",
              "spark1": "#ffffff", "spark2": "#7c89fd",
              "outline": "#2a2348"}  # 테두리: 남보라 (원본 띠 그림자와 같은 계열)
ZIP_GLYPHS = {  # 4×5 / 3×5 도트 글자 (열, 행)
    "Z": [(0, 0), (1, 0), (2, 0), (3, 0), (2, 1), (1, 2), (0, 3), (0, 4), (1, 4), (2, 4), (3, 4)],
    "I": [(0, 0), (1, 0), (2, 0), (1, 1), (1, 2), (1, 3), (0, 4), (1, 4), (2, 4)],
    "P": [(0, 0), (1, 0), (2, 0), (0, 1), (3, 1), (0, 2), (1, 2), (2, 2), (0, 3), (0, 4)],
}


def build_logo(ox, oy, u, uid="z", reach=24):
    """팀 로고. 32×32 도트 격자, 한 칸 u px, (ox, oy)는 왼쪽 위. 배경이 없어 어느 테마에도 얹힘.

    reach: 이펙트가 가운데서 퍼지는 최대 거리(칸).
    흐름: 파일이 늘어나며 떨어져 출렁 → 띠가 고무줄처럼 감김 → 탭이 훑고 지나간 자리에서 Z, I, P가 통통 튀어나옴
          → 웅크렸다 뛰어오르며 반짝이가 멀리 터짐 → 이후 숨 쉬듯 움직이다 6초마다 한 번씩 점프.
    모든 도형의 기본 상태는 '완성 화면'이라, 움직임을 끈 사람에게는 완성된 로고만 보입니다.
    """
    def X(c):
        return ox + c * u

    def Y(r):
        return oy + r * u

    def px(c, r, w=1, h=1, fill="paper", extra=""):
        return f'<rect x="{X(c):g}" y="{Y(r):g}" width="{w * u:g}" height="{h * u:g}" class="{uid}-{fill}"{extra}/>'

    def cells_path(cells, fill, dc=0, dr=0):   # 여러 칸을 path 하나로: 움직일 때 칸 사이가 벌어져 보이지 않음
        d = "".join(f"M{X(c + dc):g} {Y(r + dr):g}h{u}v{u}h{-u}z" for c, r in cells)
        return f'<path d="{d}" class="{uid}-{fill}"/>'

    def anim(name, dur, delay, loop=False, at=None):
        origin = f"transform-origin:{X(at[0]):g}px {Y(at[1]):g}px" if at else ""
        return st(a(uid + name, dur, delay, "linear", loop), extra=origin)

    cx, cy = X(16), Y(16)
    foot, mid = (16, 28), (16, 16.5)
    # 시간표 (초)
    T_DROP, T_BAND, T_WRITE, T_JUMP, T_IDLE = .1, .62, 1.0, 1.85, 5.0
    FALL, SWEEP, PERIOD = .28, .6, 6

    # ── 파일 등장: 길게 늘어나며 떨어지고, 바닥에서 출렁출렁 ──
    def drop(t):
        if t < FALL:
            p = t / FALL
            y, sy, skew, op = -15 * (1 - p * p), 1.05 + .2 * p, 0, min(1, p * 2.5)
        else:
            q = t - FALL
            hop = (q - .16) / .3
            y = -3 * 4 * hop * (1 - hop) if 0 < hop < 1 else 0
            sy, skew, op = 1 + jelly(q, .25, -.42), jelly(q, 0, 8, 2.1, 3.8), 1
        return (f"opacity:{op:.2f};transform:translateY({y * u:.1f}px) skewX({skew:.2f}deg) "
                f"scale({sy ** -.8:.3f},{sy:.3f})")

    def lag(height):                           # 띠는 종이보다 한 박자 늦게 따라옴
        return lambda t: f"transform:translateY({.8 * u * (jump_y(t - .07, height) - jump_y(t, height)):.1f}px)"

    def band_in(t):                            # 고무줄처럼 늘어났다 감김
        sx = 1 - math.exp(-7.5 * t) * math.cos(2 * math.pi * 2.3 * t)
        return f"transform:scale({sx:.3f},{1 + .35 * (1 - sx):.3f})"

    def letter_in(t):
        s = 1 - math.exp(-7 * t) * math.cos(2 * math.pi * 2.6 * t)
        return (f"opacity:{min(1, t * 20):.2f};transform:translateY({-2.2 * u * jelly(t, 0, 1, 1.9, 6):.1f}px) "
                f"rotate({jelly(t, -22, 0, 2.2, 6):.1f}deg) scale({s:.3f})")

    def tab_x(t):
        return 23 * smooth(t / SWEEP)

    def tab_move(t):                           # 빠를수록 기울고, 끝에서 포물선을 그리며 날아감
        if t < SWEEP:
            tilt = 9 * math.sin(math.pi * t / SWEEP)
            return f"opacity:{min(1, t * 15):.2f};transform:translateX({tab_x(t) * u:.1f}px) rotate({tilt:.1f}deg)"
        q = t - SWEEP
        return (f"opacity:{1 - smooth((q - .3) / .3):.2f};transform:translate({(23 + 17 * q) * u:.1f}px,"
                f"{(-42 * q + 75 * q * q) * u:.1f}px) rotate({620 * q:.0f}deg)")

    css = (bake(uid + "drop", 1.5, drop) + bake(uid + "jump", 1.7, jump(6 * u, 1)) + bake(uid + "lag", .8, lag(6))
           + bake(uid + "hop", 1.6, jump(3.5 * u, .7), period=PERIOD) + bake(uid + "hoplag", .8, lag(3.5), period=PERIOD)
           + bake(uid + "band", .9, band_in) + bake(uid + "letter", .9, letter_in) + bake(uid + "tab", 1.2, tab_move)
           + f"@keyframes {uid}breathe{{0%,100%{{transform:none}}50%{{transform:scale(1.018,.975)}}}}"
           f"@keyframes {uid}shine{{0%{{transform:translateX(0) skewX(-20deg)}}18%,100%{{transform:translateX({34 * u}px) skewX(-20deg)}}}}")

    # ── ZIP 파일 (원본 아이콘) ──
    # 테두리: 실루엣을 한 칸씩 키워 뒤에 깔기 (흰 배경에서도 윤곽이 보이게)
    def outline(*rects):
        return "".join(px(c - 1, r - 1, w + 2, h + 2, "outline") for c, r, w, h in rects)
    paper_ol = outline((8, 4, 12, 24), (8, 8, 15, 20), (20, 5, 1, 3), (21, 6, 1, 2), (22, 7, 1, 1))
    band_ol = outline((5, 12, 22, 1), (4, 13, 24, 7), (5, 20, 22, 1))
    fold = [(20, 4), (20, 5), (21, 5)] + [(c, r) for r in (6, 7) for c in (20, 21, 22)]
    paper = (px(9, 8, 15, 20, "shade") + px(8, 4, 12.5, 24) + px(8, 7.5, 15, 19.5)
             + px(8, 4, 1, 24, "hi") + px(9, 27, 15, 1, "shade") + cells_path(fold, "fold")
             + px(10, 8, 7, 1, "line") + px(10, 10, 4, 1, "line") + px(10, 23, 6, 1, "line") + px(10, 25, 10, 1, "line"))
    band = px(5, 12, 22, 2, "bandhi") + px(5, 19, 22, 2, "banddk") + px(4, 13, 24, 7, "band")
    letters = ""
    for ch, c0, w in [("Z", 9, 4), ("I", 14, 3), ("P", 18, 4)]:
        center = c0 + w / 2
        # 탭이 글자를 지나는 순간을 찾아서 그때 튀어나오게
        hit = next(i / 100 for i in range(101) if 3.4 + tab_x(i / 100) >= center)
        letters += (f'<g{anim("letter", .9, T_WRITE + hit, at=(center, 18))}>'
                    f'{cells_path(ZIP_GLYPHS[ch], "ink", c0, 16)}{cells_path(ZIP_GLYPHS[ch], "letter", c0, 15)}</g>')
    shine = (f'<clipPath id="{uid}bc">{px(4, 13, 24, 7)}</clipPath>'
             f'<g clip-path="url(#{uid}bc)"><rect x="{X(-1):g}" y="{Y(12):g}" width="{2 * u:g}" height="{9 * u:g}" '
             f'fill="#ffffff" opacity=".35"{st(a(f"{uid}shine", PERIOD, T_IDLE + 2, "ease-in-out", True), extra=f"transform-origin:{X(0):g}px {Y(16.5):g}px")}/></g>')
    tab = (f'<g opacity="0"{anim("tab", 1.2, T_WRITE, at=(3.4, 17))}>'
           f'{px(1.9, 10.5, 3, 14, "outline")}{px(2.4, 11, 2, 10, "shade")}{px(2.4, 11, 1, 10, "hi")}{px(2.4, 21, 2, 3, "fold")}</g>')
    file_g = (f'<g{anim("breathe", 3, T_IDLE, True, foot).replace("linear", "ease-in-out")}>'
              f'<g{anim("hop", PERIOD, T_IDLE, True, foot)}><g{anim("jump", 1.7, T_JUMP, at=foot)}>'
              f'<g{anim("drop", 1.5, T_DROP, at=foot)}>{paper_ol}{paper}'
              f'<g{anim("hoplag", PERIOD, T_IDLE, True)}><g{anim("lag", .8, T_JUMP)}>'
              f'<g{anim("band", .9, T_BAND, at=mid)}>{band_ol}{band}</g>{letters}{shine}{tab}'
              f'</g></g></g></g></g></g>')

    # ── 이펙트: 확 튀어나가 공기에 밀려 느려지고, 살짝 가라앉으며 작아짐 ──
    shapes = {"+": [(0, -1), (0, 0), (0, 1), (-1, 0), (1, 0)], "x": [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
              ".": [(0, 0)]}
    fx, count = "", 0

    def particle(kind, col, size, ang, dist, start, dur, sink=2.0, spin=0, origin=(16, 16), period=None):
        nonlocal fx, css, count
        s = size * u
        x0, y0 = X(origin[0]), Y(origin[1])
        d = "".join(f"M{x0 + (c - .5) * s:.1f} {y0 + (r - .5) * s:.1f}h{s:.1f}v{s:.1f}h{-s:.1f}z" for c, r in shapes[kind])
        css += bake(f"{uid}p{count}", dur, fly(dist * u, ang, dur, sink * u, spin), fps=14 / dur, period=period)
        fx += (f'<g opacity="0"{anim(f"p{count}", period or dur, start, bool(period), origin)}>'
               f'<path d="{d}" class="{uid}-outline" stroke="{ZIP_COLORS["outline"]}" stroke-width="{.5 * u:g}"/>'
               f'<path d="{d}" class="{uid}-{col}"/></g>')
        count += 1

    # 착지 먼지: 바닥 양옆으로
    for i in range(6):
        side = 1 if i % 2 else -1
        particle(".", "paper", 1.3 - .2 * (i // 2), math.pi / 2 - side * (math.pi / 2 + .12 + .16 * (i // 2)),
                 reach * (.42 + .16 * (i // 2)), T_DROP + FALL, .65, sink=1, origin=(16, 27))
    # 점프 폭발: 크기와 거리를 섞어서 멀리
    n = 22
    for i in range(n):
        far = (1, .78, .92, .68)[i % 4]
        particle("+x.+"[i % 4], "spark1" if i % 3 else "spark2", (1, .8, 1.1, .65)[i % 4],
                 2 * math.pi * (i + .35 * (i % 2)) / n - .3, (reach - 3) * far, T_JUMP + CROUCH + .03 + .03 * (i % 3),
                 1.15 + .12 * (i % 4), spin=(-1) ** i * 180)
    # 쉬는 동안 점프할 때마다 작은 폭발
    for i in range(8):
        particle("+x"[i % 2], "spark2" if i % 2 else "spark1", .75, 2 * math.pi * i / 8 + .25,
                 (reach - 3) * (1 if i % 2 else .85), T_IDLE + CROUCH + .03, 1.1, spin=120, period=PERIOD)
    # 이펙트는 파일 뒤에서 나옴
    return (f"<g>{fx}{file_g}</g>",
            css + "".join(f".{uid}-{k}{{fill:{v}}}" for k, v in ZIP_COLORS.items()))


def build_zip_logo():
    """팀 로고만 따로: 312×312, 배경 투명. 이펙트가 잘리지 않게 로고 둘레에 여백을 둠."""
    u, margin = 6, 10
    size = (32 + 2 * margin) * u
    body, css = build_logo(margin * u, margin * u, u, reach=25)
    return svg(size, body, "ZIP 팀 로고", css, w=size)


# ─────────────── 헤더 ───────────────
def build_header():
    W = HW
    h = 320
    css = ""
    # 머리카락 결 (x1, y1, x2, y2, 두께, 색): 아래에서 휙 들어와서, 그다음엔 계속 살랑살랑
    strands = [
        (520, 360, 760, -40, 64, GREEN_DK),
        (585, 380, 845, -30, 58, GREEN),
        (660, 390, 900, 10, 40, GREEN_LT),
        (735, 380, 930, 40, 22, GREEN),
        (470, 380, 640, 80, 12, GREEN_LT),
    ]
    s = ""
    for i, (x1, y1, x2, y2, wd, col) in enumerate(strands):
        dx, dy = (x2 - x1) * .55, (y2 - y1) * .55
        css += (f"@keyframes sw{i}{{0%{{opacity:0;transform:translate({-dx:.0f}px,{-dy:.0f}px)}}"
                f"65%{{opacity:1;transform:translate({dx * .04:.1f}px,{dy * .04:.1f}px)}}100%{{transform:none}}}}"
                f"@keyframes sy{i}{{from{{transform:rotate(-1.3deg)}}to{{transform:rotate(1.3deg)}}}}")
        s += (f'<g{st(a(f"sw{i}", .9, .15 + i * .07, OUT_))}>'
              f'<g{st(a(f"sy{i}", 4.5 + i * .7, -i * 1.3, INOUT, True).replace(" both", " both alternate"), extra=f"transform-origin:{x1}px {y1}px")}>'
              f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{wd}" '
              f'stroke-linecap="round"/></g></g>')
    # 집중선: 시작할 때, 그리고 9초마다 휙 지나감
    zips = ""
    for i, (x, y, ln) in enumerate([(560, 250, 90), (640, 170, 130), (700, 280, 70), (780, 130, 110), (610, 90, 60)]):
        ux, uy = .515, -.857
        css += (f"@keyframes zp{i}{{0%{{opacity:0;transform:translate({-ux * 260:.0f}px,{-uy * 260:.0f}px)}}"
                f"2%{{opacity:.9}}6%,100%{{opacity:0;transform:translate({ux * 260:.0f}px,{uy * 260:.0f}px)}}}}")
        zips += (f'<line x1="{x}" y1="{y}" x2="{x + ux * ln:.0f}" y2="{y + uy * ln:.0f}" stroke="{HOOD if i % 2 else LIME}" '
                 f'stroke-width="{2 if i % 2 else 3}" stroke-linecap="round" opacity="0"'
                 f'{st(a(f"zp{i}", 9, .1 + i * .06, "linear", True))}/>')
    # 팀 로고 (ZIP 파일): 헤더는 넓으니 이펙트를 더 멀리
    logo, lcss = build_logo(620, 20, 5, uid="h", reach=40)
    css += lcss
    # 테이프: 오른쪽에서 튕기듯 들어와 흐름
    tape = "BIDULGI-ENGINE  ◆  C++  ◆  PRE-ALPHA  ◆  NOW BUILDING  ◆  "
    seg = 520
    css += (".run{animation:run 24s linear infinite}"
            f"@keyframes run{{to{{transform:translateX(-{seg}px)}}}}"
            + bake("tapeIn", 1.4, lambda t: f"transform:translateX({jelly(t, 660, 0, 1.2, 7):.1f}px) skewX({jelly(t, 0, 24, 1.6, 4):.1f}deg)")
            + bake("thud", 1.3, lambda t: f"transform:translateY({jelly(t, 0, 9, 2.4, 4):.1f}px) rotate({jelly(t, 0, 1.2, 1.9, 4):.2f}deg)")
            + bake("thudL", 1.3, lambda t: f"transform:translateY({jelly(t, 0, 6, 2.4, 4):.1f}px) rotate({jelly(t, 0, .8, 1.9, 4):.2f}deg)", period=6))
    reps = "".join(text(i * seg, 0, tape, 13, BG, 700, MONO, extra=f'textLength="{seg}" lengthAdjust="spacing"')
                   for i in range(4))
    tape_g = (f'<g transform="translate(430 268) rotate(-9)"><g{play("thudL", 6, 5.0 + CROUCH + AIR, True, (290, 0))}>'
              f'<g{play("thud", 1.3, 1.85 + CROUCH + AIR, at=(290, 0))}><g{play("tapeIn", 1.4, 1.0)}>'
              f'<rect x="-40" y="-21" width="560" height="32" fill="{LIME}"/>'
              f'<g clip-path="url(#tapeclip)"><g class="run">{reps}</g></g></g></g></g></g>')
    # 이름: 라임 바가 쓸고 지나가면 가림막 뒤에서 솟아오름 + 주기적으로 반짝
    nw = tw(NAME, 76) * .95
    css += ("@keyframes wipe{0%{opacity:1;transform:scaleX(0);transform-origin:left center}"
            "45%{opacity:1;transform:scaleX(1);transform-origin:left center}"
            "55%{opacity:1;transform:scaleX(1);transform-origin:right center}"
            "100%{opacity:1;transform:scaleX(0);transform-origin:right center}}"
            + bake("riseN", 1.4, lambda t: f"transform:translateY({jelly(t, 110, 0, 1.5, 7):.1f}px) {squash(1 + jelly(t, .12, .16, 2.2, 4.5))}")
            + "@keyframes type{from{transform:scaleX(0)}}")
    name_t = text(44, 140, NAME, 76, HOOD, 800, SANS, ls=-3)
    name = (f'<g clip-path="url(#nameband)"><g{play("riseN", 1.4, .5, at=(44, 140))}>{name_t}</g></g>'
            f'<rect x="44" y="76" width="{nw:.0f}" height="78" fill="{LIME}" opacity="0" class="fb"'
            f'{st(a("wipe", .75, .18, INOUT))}/>'
            f'<g clip-path="url(#nameclip)"><rect x="-120" y="60" width="60" height="110" fill="{HOOD}" opacity=".5"'
            f'{st(a("shine", 7, 2.2, "ease-in-out", True))}/></g>')
    top = f"{USER.upper()}  /  GAME DEV  ·  7 YRS"
    toplabel = (f'<g clip-path="url(#typeclip)">{text(48, 62, top, 12, MUTED, 500, MONO, ls=2)}</g>')
    meta = [("ROLE", "Plan · Build · Review"), ("NOW", "Bidulgi-Engine"), ("TOOLS", "Blender · Unity · Unreal")]
    m = ""
    for i, (k, v) in enumerate(meta):
        y = 240 + i * 24
        m += (f'<g{st(a("fadeUp", .6, 1.35 + i * .1, SNAP))}>'
              + text(48, y, k, 11, DIM, 500, MONO, ls=2) + text(110, y, v, 13, HOOD, 400, MONO) + "</g>")
    cx = 110 + tw(meta[-1][1], 13) + 6
    m += f'<rect x="{cx:.0f}" y="{240 + 2 * 24 - 11}" width="7" height="13" fill="{LIME}"{st(a("blink", 1, 1.9, "step-end", True))}/>'
    sub = (f'<rect x="48" y="185" width="40" height="5" fill="{LIME}" class="fl"{st(a("growX", .55, 1.0, SNAP2))}/>'
           f'<g{st(a("slideL", .7, 1.1, OUT_))}>{text(100, 192, "7년 차 게임 개발자 · 기획하고, 만들고, 검토합니다", 16, MUTED, 500)}</g>')
    defs = (f'<clipPath id="card"><rect width="{W}" height="{h}" rx="16"/></clipPath>'
            f'<clipPath id="tapeclip"><rect x="-40" y="-21" width="560" height="32"/></clipPath>'
            f'<clipPath id="nameband"><rect x="30" y="56" width="560" height="104"/></clipPath>'
            f'<clipPath id="nameclip">{name_t}</clipPath>'
            f'<clipPath id="typeclip"><rect x="48" y="48" width="{tw(top, 12) + 40:.0f}" height="20" class="fl"'
            f'{st(a("type", 1.0, .25, f"steps({len(top)},end)"))}/></clipPath>')
    body = (f'<g clip-path="url(#card)"><rect width="{W}" height="{h}" fill="{BG}"{st(a("fadeIn", .4, 0, "ease-out"))}/>'
            f'<g opacity=".96">{s}</g>{zips}{logo}{tape_g}</g>'
            f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="16" fill="none" stroke="{LINE}"/>'
            + toplabel + name + sub + m)
    return svg(h, body, f"{NAME}, 7년 차 게임 개발자 · 기획 · 개발 · 검토", css, defs, w=HW)


# ─────────────── 세 자리 (기획 → 개발 → 검토) ───────────────
def build_roles():
    h = 284
    P, T0 = 7.5, 1.6  # 한 바퀴 시간, 시작
    cw, gap, y0, chh, rail = 232, 40, 90, 132, 68
    xs = [(W - 3 * cw - 2 * gap) / 2 + i * (cw + gap) for i in range(3)]
    cs = [x + cw / 2 for x in xs]
    step = cw + gap
    land = [0, 2.4, 4.8, P]         # 각 자리에 착지하는 순간. 마지막은 다시 기획
    air = [.5, .5, .75]             # 뛰어가는 시간

    def ball(t):
        k = min(2, sum(t >= x for x in land[1:]))
        q, left = t - land[k], land[k + 1] - t
        x0, x1 = k * step, (k + 1) % 3 * step
        if left > air[k]:
            y, x = 0, x0
            sy = 1 + jelly(q, .25, -.6, 2.8, 5) - .38 * smooth((air[k] + .25 - left) / .2)
        else:
            f = 1 - left / air[k]
            up = smooth(f / .2)
            x, y = x0 + (x1 - x0) * f, -26 * 4 * f * (1 - f)
            sy = .62 * (1 - up) + (1 + .25 * (2 * f - 1) ** 2) * up
        return f"transform:translate({x:.1f}px,{y:.1f}px) {squash(sy)}"

    def ball_in(t):
        f = min(1, t / .3)
        return f"opacity:{min(1, f * 3):.2f};transform:translateY({-40 * (1 - f * f):.1f}px)"
    css = (bake("ball", P, ball) + bake("ballIn", .3, ball_in)
           + bake("press", 1.5, lambda t: f"transform:translateY({jelly(t, 0, 5, 2.3, 4):.1f}px) {squash(1 + jelly(t, 0, -.1, 2.3, 4))}", period=P)
           + "@keyframes ret{0%{opacity:1}6%,86%{opacity:.25}90%,100%{opacity:1}}")
    for i in range(3):
        s1 = 100 * (land[i + 1] - air[i] - land[i]) / P
        css += f"@keyframes on{i}{{0%{{opacity:0}}1%,{s1:.1f}%{{opacity:1}}{s1 + 3:.1f}%,100%{{opacity:0}}}}"
    b = label(0, 20, "01", "AI 이후, 한 사람이 세 자리를 오갑니다")
    # 위쪽 레일 + 토큰
    b += (f'<line x1="{cs[0]}" y1="{rail}" x2="{cs[2]}" y2="{rail}" stroke="{LINE}" stroke-width="2" class="fl"'
          f'{st(a("growX", .9, .3, OUT_))}/>')
    for c in cs:
        b += f'<circle cx="{c}" cy="{rail}" r="3" fill="{DIM}"/>'
    for i, c in enumerate(cs):      # 착지할 때 튀는 파편
        o, k = burst(f"bs{i}", c, rail - 3, 8, 46, 5, [LIME, GREEN_LT], T0 + land[i], P, (math.pi * 1.02, math.pi * 1.98))
        b += o
        css += k
    b += (f'<g{play("ballIn", .3, T0 - .3)}><circle cx="{cs[0]}" cy="{rail - 9}" r="8" fill="{LIME}"'
          f'{play("ball", P, T0, True, (cs[0], rail - 1))}/></g>')
    # 카드
    for i, ((name, en, desc), x) in enumerate(zip(ROLES, xs)):
        d = .35 + i * .14
        inner = (f'<rect x="{x + .5}" y="{y0 + .5}" width="{cw - 1}" height="{chh - 1}" rx="12" fill="{CARD}" stroke="{LINE}"/>'
                 f'<rect x="{x + .5}" y="{y0 + .5}" width="{cw - 1}" height="{chh - 1}" rx="12" fill="none" '
                 f'stroke="{LIME}" stroke-width="1.5" opacity="0"{st(a(f"on{i}", P, T0 + land[i], "linear", True))}/>'
                 + text(x + 22, y0 + 34, f"{i + 1:02d}", 11, DIM, 500, MONO, ls=1)
                 + text(x + cw - 22, y0 + 34, en, 11, GREEN_LT, 600, MONO, "end", ls=2)
                 + text(x + 22, y0 + 68, name, 24, HOOD, 800, SANS, ls=-.5))
        for j, ln in enumerate(wrap(desc, 13, cw - 44)[:3]):
            inner += text(x + 22, y0 + 94 + j * 19, ln, 13, MUTED)
        b += (f'<g class="fb"{st(a("cardIn", .7, d, SNAP))}><g{play("press", P, T0 + land[i], True, (x + cw / 2, y0 + chh))}>'
              f'{inner}</g></g>')
    # 사이 화살표
    for i in range(2):
        ax = xs[i] + cw + gap / 2
        b += (f'<g{st(a("fadeIn", .4, .9 + i * .1, "ease-out"))}>'
              f'<path d="M {ax - 6} {y0 + chh / 2 - 6} l 6 6 l -6 6" fill="none" stroke="{DIM}" stroke-width="2" '
              f'stroke-linecap="round" stroke-linejoin="round"/></g>')
    # 되돌아가는 화살표 (검토 → 다시 기획)
    yb = y0 + chh + 14
    path = f"M {cs[2]} {yb} C {cs[2]} {yb + 34}, {cs[0]} {yb + 34}, {cs[0]} {yb}"
    b += (f'<g{st(a("ret", P, T0, "linear", True))}>'
          f'<path d="{path}" fill="none" stroke="{GREEN}" stroke-width="2" stroke-dasharray="6 4"'
          f'{st(a("march", .8, 0, "linear", True))}/>'
          f'<path d="M {cs[0] - 6} {yb + 8} l 6 -8 l 6 8" fill="none" stroke="{GREEN}" stroke-width="2" '
          f'stroke-linecap="round" stroke-linejoin="round"/></g>')
    b += (f'<g{st(a("fadeIn", .5, 1.4, "ease-out"))}><rect x="{W / 2 - 64}" y="{yb + 15}" width="128" height="22" rx="11" fill="{BG}"/>'
          + text(W / 2, yb + 30, "다시 기획으로", 12, GREEN_LT, 600, SANS, "middle") + "</g>")
    return svg(h, b, "AI 이후의 세 자리: " + " → ".join(f"{n}({d})" for n, _, d in ROLES), css, panel=True)


# ─────────────── 하는 일 ───────────────
def build_skills():
    row, top = 58, 56
    n = len(SKILLS)
    h = top + row * n + 8
    b = label(0, 20, "02", "하는 일", uid="lb2")
    # 게임 메뉴 커서: 물방울처럼 늘어나며 다음 줄로, 도착하면 출렁
    D, MOVE, T0 = 1.4, .24, 1.0
    P = D * n

    def cursor(t):
        k = min(n - 1, int(t / D + 1e-9))
        q = t - k * D
        f = max(0, (q - D + MOVE) / MOVE)
        y = (k + ((k + 1) % n - k) * smooth(f)) * row
        sy = 1 + (jelly(q, 0, -.5, 2.8, 5) if not f else .9 * math.sin(math.pi * f))
        return f"transform:translate({jelly(q, 0, 7, 2.2, 4.5) if not f else 0:.1f}px,{y:.1f}px) {squash(sy)}"

    def nudge(sign):                # 커서가 있는 동안 밀려나 있다가, 떠나면 튕겨 돌아옴
        def fn(t):
            x = 1 - jelly(t, 1, 0, 2.2, 5) if t < D - MOVE else jelly(t - D + MOVE, 1, 0, 2.2, 5)
            return f"transform:translateX({sign * 9 * x:.1f}px)"
        return fn
    css = bake("cur", P, cursor) + bake("nudgeR", 2.4, nudge(1), period=P) + bake("nudgeL", 2.4, nudge(-1), period=P)
    for i, (title, desc, tools) in enumerate(SKILLS):
        y = top + i * row
        d = .2 + i * .09
        b += f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{LINE}" class="fl"{st(a("growX", .8, d, OUT_))}/>'
        b += f'<g{st(a("fadeIn", .4, d + .1, "ease-out"))}>{text(0, y + 35, f"{i + 1:02d}", 12, DIM, 500, MONO)}</g>'
        b += (f'<clipPath id="r{i}"><rect x="40" y="{y + 8}" width="236" height="40"/></clipPath>'
              f'<g clip-path="url(#r{i})"><g{st(a("rise", .6, d + .12, SNAP))}>'
              f'<g{play("nudgeR", P, T0 + i * D, True)}>{text(44, y + 36, title, 17, HOOD, 700)}</g></g></g>')
        b += f'<g{st(a("fadeUp", .6, d + .2, OUT_))}>{text(280, y + 36, desc, 14, MUTED)}</g>'
        b += f'<g{st(a("slideR", .6, d + .25, SNAP))}><g{play("nudgeL", P, T0 + i * D, True)}>{text(W, y + 35, tools, 12, GREEN_LT, 500, MONO, "end")}</g></g>'
    b += f'<line x1="0" y1="{h - 8}" x2="{W}" y2="{h - 8}" stroke="{LINE}" class="fl"{st(a("growX", .8, .2 + n * .09, OUT_))}/>'
    b += (f'<g{st(a("fadeIn", .3, 1.0, "ease-out"))}><g{play("cur", P, T0, True, (28, top + 28))}>'
          f'<path d="M 24 {top + 23} l 8 5 l -8 5 z" fill="{LIME}"/></g></g>')
    return svg(h, b, "하는 일: " + ", ".join(t for t, *_ in SKILLS), css, panel=True)


# ─────────────── 저장소 카드 ───────────────
CW, CH = 412, 166
KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()


def kst_date(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(KST).date()


def ago(day):
    """날짜 → '오늘', '어제', '3일 전', '2개월 전'."""
    n = (TODAY - day).days
    if n <= 0:
        return "오늘"
    if n == 1:
        return "어제"
    if n < 30:
        return f"{n}일 전"
    if n < 365:
        return f"{n // 30}개월 전"
    return f"{n // 365}년 전"


def fork_icon(x, y, col):
    """포크 모양 (글꼴에 기대지 않게 직접 그림). (x, y)는 왼쪽 위, 10×12."""
    return (f'<g fill="none" stroke="{col}" stroke-width="1.6" stroke-linecap="round">'
            f'<circle cx="{x + 2}" cy="{y + 2}" r="1.7"/><circle cx="{x + 8}" cy="{y + 2}" r="1.7"/>'
            f'<circle cx="{x + 5}" cy="{y + 10.5}" r="1.7"/>'
            f'<path d="M{x + 2} {y + 3.8}v1.2q0 2 3 2q3 0 3 -2v-1.2M{x + 5} {y + 7}v1.8"/></g>')


def build_card(i, name, desc, lang, stars, tag, cw=CW, forks=0, pushed=None):
    col = LANG_COLORS.get(lang, MUTED)
    d = .1 + (i - 1) * .12
    PC, beat = 6, d + 2.2 + (i % 4) * .5      # 쉬는 주기, 첫 점프 (카드마다 엇갈리게)

    def card_in(t):                           # 그림 밖으로 잘리지 않게 1배를 넘지 않는 출렁임
        k = math.exp(-4 * t)
        w = 2 * math.pi * 2.2 * t
        return (f"opacity:{min(1, t * 6):.2f};transform:scale({1 - .07 * k * (1 - math.cos(w)) / 2:.4f},"
                f"{1 - .22 * k * (1 + math.cos(w)) / 2:.4f})")
    css = bake("cardJ", 1.4, card_in) + bake("hopS", 1.6, jump(6, .9), period=PC)
    b = (f'<rect x=".5" y=".5" width="{cw - 1}" height="{CH - 1}" rx="12" fill="{CARD}" stroke="{LINE}"/>'
         + f'<g{st(a("fadeIn", .4, d + .2, "ease-out"))}>{text(24, 36, f"{i:02d}", 11, DIM, 500, MONO, ls=1)}</g>')
    if tag:
        tx = 52
        wt = tw(tag, 10) + len(tag) + 16
        b += (f'<g class="fb"{st(a("stamp", .55, d + .55, "cubic-bezier(.3,1.3,.5,1)"))}>'
              f'<g{play("hopS", PC, beat, True, (tx + wt / 2, 41))}>'
              f'<rect x="{tx}" y="23" width="{wt:.0f}" height="18" rx="3" fill="{LIME}"/>'
              + text(tx + 8, 36, tag, 10, BG, 700, MONO, ls=1) + "</g></g>")
    b += (f'<clipPath id="n"><rect x="20" y="48" width="{cw - 40}" height="32"/></clipPath>'
          f'<g clip-path="url(#n)"><g{st(a("rise", .65, d + .25, SNAP))}>{text(24, 72, name, 21, HOOD, 700, ls=-0.4)}</g></g>')
    for j, line in enumerate(wrap(desc, 14, cw - 48 if cw == CW else cw * .62)[:2]):
        b += f'<g{st(a("fadeUp", .6, d + .35 + j * .06, OUT_))}>{text(24, 98 + j * 20, line, 14, MUTED)}</g>'
    dx = cw - 24 - tw(lang, 12) - 14
    if tag == "NOW":  # 지금 작업 중: 점에서 파동
        b += (f'<circle cx="{dx:.0f}" cy="32" r="4.5" fill="none" stroke="{col}" stroke-width="1.5" class="fb"'
              f'{st(a("ring", 1.8, d + 1, "ease-out", True))}/>')
    b += (f'<g class="fb"{st(a("pop", .5, d + .3, SNAP2))}><circle cx="{dx:.0f}" cy="32" r="4.5" fill="{col}"{"" if tag == "NOW" else play("hopS", PC, beat + .25, True, (dx, 36.5))}/></g>'
          + f'<g{st(a("fadeIn", .4, d + .35, "ease-out"))}>{text(cw - 24, 36, lang or "—", 12, MUTED, 500, MONO, "end")}</g>')
    # 아래 줄: 왼쪽은 마지막 업데이트, 오른쪽은 별과 포크 (숫자는 매일 갱신)
    by = CH - 20
    css += bake("numIn", .9, lambda t: f"opacity:{min(1, t * 8):.2f};transform:translateY({-14 * jelly(t, 0, 1, 2.2, 6):.1f}px) "
                f"{squash(1 + jelly(t, .3, 0, 2.6, 6))}")
    if pushed:
        fresh = (TODAY - pushed).days <= 7
        ux = 24
        if fresh:   # 일주일 안에 손댄 저장소: 초록 점이 파동
            b += (f'<circle cx="28" cy="{by - 4}" r="3.5" fill="none" stroke="{GREEN_LT}" stroke-width="1.3" class="fb"'
                  f'{st(a("ring", 2.2, d + 1.2, "ease-out", True))}/>'
                  f'<g class="fb"{st(a("pop", .5, d + .55, SNAP2))}><circle cx="28" cy="{by - 4}" r="3.5" fill="{GREEN_LT}"/></g>')
            ux = 38
        b += (f'<g{st(a("fadeUp", .5, d + .5, OUT_))}>{text(ux, by, ago(pushed) + " 업데이트", 12, GREEN_LT if fresh else DIM, 500)}</g>')
    rx = cw - 24
    if stars:
        b += (f'<g{play("numIn", .9, d + .55, at=(rx - 14, by))}>{text(rx - 14, by, str(stars), 12, LIME, 500, MONO, "end")}</g>'
              f'<g class="fb"{st(a("drop", .6, d + .5, "ease-out"))}><g{play("hopL", PC, beat + .5, True, (rx - 6.5, by + 1))}>'
              f'{text(rx, by, "★", 13, LIME, 500, SANS, "end")}</g></g>')
        o, k = burst("sb", rx - 6.5, by - 6, 7, 30, 3.5, [LIME, HOOD], beat + .5 + CROUCH, PC)
        b += o
        css += bake("hopL", 1.6, jump(13, 1.2), period=PC) + k
        rx -= 14 + tw(str(stars), 12) + 16
    if forks:
        b += (f'<g{play("numIn", .9, d + .65, at=(rx - 16, by))}>{text(rx - 16, by, str(forks), 12, HOOD, 500, MONO, "end")}</g>'
              f'<g class="fb"{st(a("pop", .5, d + .6, SNAP2))}>{fork_icon(rx - 10, by - 11, MUTED)}</g>')
    b += (f'<clipPath id="c"><rect width="{cw}" height="{CH}" rx="12"/></clipPath>'
          f'<g clip-path="url(#c)"><rect x="-140" y="-20" width="70" height="{CH + 40}" fill="{HOOD}" opacity=".06"'
          f'{st(a("shine", 9, 3 + i * .7, "ease-in-out", True))}/></g>')
    body = f'<g{play("cardJ", 1.4, d, at=(cw / 2, CH))}>{b}</g>'
    return svg(CH, body, name, css, w=cw)


def build_title(num, title):
    return svg(36, label(PAD, 22, num, title, uid="lb3", ncol=GREEN), title, w=HW)


# ─────────────── 활동 ───────────────
def contributions_public():
    """프로필 방문자에게 보이는 것과 같은 숫자를 공개 달력 페이지에서 읽습니다."""
    try:
        req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                     headers={"User-Agent": "profile-readme-builder"})
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    except Exception:
        return None
    dates = {cid: d for d, cid in re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-[\d-]+)"', html)}
    counts = {}
    for cid, tip in re.findall(r'for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)', html):
        m = re.match(r"([\d,]+) contribution", tip)
        if cid in dates:
            counts[dates[cid]] = int(m.group(1).replace(",", "")) if m else 0
    if len(counts) < 300:
        return None
    days = sorted(counts.items())
    first = (dt.date.fromisoformat(days[0][0]).weekday() + 1) % 7
    weeks, cur = [], []
    for i, c in enumerate(days):
        cur.append(c)
        if (first + i) % 7 == 6:
            weeks.append(cur)
            cur = []
    return sum(n for _, n in days), weeks + ([cur] if cur else [])


def odometer(x, base, s, size, fill, delay, uid):
    """슬롯머신처럼 숫자가 굴러가 멈춤."""
    lh = size * 1.2
    slots, cx = [], x
    for ch in s:
        wdt = size * (.62 if ch.isdigit() else .32 if ch in ",." else .7)
        slots.append((ch, cx + wdt / 2))
        cx += wdt
    css, out = "", f'<clipPath id="{uid}"><rect x="{x - 4}" y="{base - size * .86:.0f}" width="{cx - x + 8:.0f}" height="{size * 1.12:.0f}"/></clipPath><g clip-path="url(#{uid})">'
    col = 0
    for k, (ch, c) in enumerate(slots):
        if ch.isdigit():
            t = 10 + int(ch)
            css += f"@keyframes {uid}{k}{{from{{transform:translateY(0)}}to{{transform:translateY(-{t * lh:.1f}px)}}}}"
            digits = "".join(text(f"{c:.1f}", f"{base + j * lh:.1f}", j % 10, size, fill, 800, SANS, "middle")
                             for j in range(t + 1))
            out += (f'<g transform="translate(0 -{t * lh:.1f})"'
                    f'{st(a(f"{uid}{k}", 1.1 + col * .15, delay + col * .07, "cubic-bezier(.2,1.25,.4,1)"))}>{digits}</g>')
            col += 1
        else:
            out += (f'<g{st(a("fadeUp", .5, delay + .6, SNAP))}>'
                    f'{text(f"{c:.1f}", base, ch, size * (.6 if ord(ch) > 0x1100 else 1), fill, 800, SANS, "middle")}</g>')
    return out + "</g>", css


RAMP = [CELL, GREEN_DK, GREEN, GREEN_LT, LIME]


RUNNER = [  # 털뭉치 도트: 보내 준 도트 그림을 폭 24칸으로 줄임 (오른쪽을 봄)
    "........edd...h.........",
    "........gcbacghh........",
    "...hkhkhdbaaaabgm.......",
    "..hhhhhhdbaaaaaac.......",
    ".mhgghhebaaaaaaade......",
    ".hgggggcbaacecaadje.....",
    ".hh..hdcbabgjgaaacbbe...",
    ".....ecbbbbggebaaaaab...",
    ".....dbbbbaaaaaaabbcce..",
    "....eccbaaaaaaabbccede..",
    "....edbaabbaabcccdejg...",
    "....dbccbcbbceedmmTTtTT.",
    "...dccdcecddgmgmTTTtttt.",
    "...eccbgjmmmTTTttttTtptT",
    "...edcbbemjmmTtttppptttT",
    "....ddcbbbcddeTTttpppttT",
    "....gedcbbbbbcdeTtttttt.",
    ".....jedccbcccddemtttT..",
    ".......eddcddddee..TT...",
    ".......gdeegegj.........",
    "........gmjj............",
]
RUNNER_COL = {"T": "#c43e68", "a": "#ecf6fc", "b": "#d6e9f8", "c": "#bad4ec", "d": "#96b4d4", "e": "#6e8caf", "g": "#848488", "h": "#805c3a", "j": "#1e2434", "k": "#aa8254", "m": "#461828", "p": "#f696b2", "t": "#e8688e"}


SNACK = [  # 하트 얹은 간식 쿠키 도트 (보내 준 그림을 13칸으로 다시 찍음): o 테두리, c/C 쿠키, w/v 아이싱, r/R/p 하트
    "...oooooo....",
    ".oowwwwwwwoo.",
    "owwwwwwwwwwvo",
    "owwwrpwrrwwvo",
    "owwwrrrrrwwvo",
    "ocwwvrrrRvwwo",
    "occwwvRRvwvco",
    "occwcwvwcwcCo",
    "occccwccwcCCo",
    ".occcCcCcCCo.",
    "..ooCCCo.oo..",
    "....ooo......",
]
SNACK_COL = {"o": "#4a2416", "c": "#d99a52", "C": "#a9662e", "w": "#fafaff", "v": "#cfd0ea",
             "r": "#e0202e", "R": "#93101e", "p": "#ff9aa6"}


def pixel_paths(grid, cols, left, top, u, outline=None, grow=.9):
    """도트 격자를 색마다 path 하나로. outline을 주면 한 칸 키운 테두리를 뒤에 깖."""
    def cells(keys, g=0.0):
        return "".join(f"M{left + c * u - g:.1f} {top + r * u - g:.1f}h{u + 2 * g:.1f}v{u + 2 * g:.1f}h{-u - 2 * g:.1f}z"
                       for r, row in enumerate(grid) for c, ch in enumerate(row) if ch in keys)
    out = f'<path d="{cells("".join(cols), grow)}" fill="{outline}"/>' if outline else ""
    return out + "".join(f'<path d="{cells(k)}" fill="{v}"/>' for k, v in cols.items())


def grass_runner(targets, cell, u=1.05, T0=2.4):
    """잔디 위에서 포로가 간식을 쫓아감. targets는 밟을 칸 가운데 (x, y, 빛남) 목록, 왼쪽부터.

    흐름: 간식이 둘째 칸에 먼저 톡 떨어지고, 포로가 첫 칸에 떨어짐
          → 간식은 늘 한 칸 앞에서, 포로가 뛰기 직전에 먼저 가볍게 튀어 달아남 → 포로는 묵직하게 따라 뜀 (밟은 칸은 번쩍)
          → 마지막 칸에서 따라잡아 덥석: 부스러기와 하트가 튐, 오물오물 씹음 → 신나서 뛰어올라 사라짐 → 쉬고 처음부터."""
    if len(targets) > 48:      # 너무 길면 고르게 솎음
        k = len(targets) / 48
        targets = [targets[round(i * k)] for i in range(48)] + [targets[-1]]
    lit = [t[2] for t in targets]
    targets = [(x, y) for x, y, _ in targets]
    n = len(targets)
    GROUND, IN, OUT, CHOMP, LEAD, EARLY = .13, .5, .6, 1.0, .12, .4
    hops = []                  # (출발 시각, 비행 시간, 높이)
    t = IN + GROUND
    for (x0, y0), (x1, y1) in zip(targets, targets[1:]):
        dist = math.hypot(x1 - x0, y1 - y0)
        dur = .24 + .0035 * min(dist, 120)
        hops.append((t, dur, 9 + min(dist, 120) * .12))
        t += dur + GROUND
    lands = [IN] + [s + d for s, d, _ in hops]     # 포로가 각 칸에 닿는 시각
    eat = lands[-1]
    t_out = eat + (CHOMP if n > 1 else GROUND)
    period = t_out + OUT + 1.6

    fx0, fy0 = targets[0]
    sw, sh = len(RUNNER[0]) * u, len(RUNNER) * u

    def at(k):
        return targets[k][0] - fx0, targets[k][1] - fy0

    def pose(t):
        if t < IN:                                  # 위에서 떨어짐
            p = t / IN
            f = min(1, p / .6)
            if p < .6:
                return f"opacity:{min(1, f * 3):.2f};transform:translate(0px,{-70 * (1 - f * f):.1f}px) {squash(1.15)}"
            return f"opacity:1;transform:translate(0px,0px) {squash(1 + jelly(t - .6 * IN, -.3, 0, 3, 7))}"
        if t >= t_out:                              # 신나서 뛰어올라 사라짐
            q = (t - t_out) / OUT
            x, y = at(n - 1)
            return (f"opacity:{1 - smooth((q - .55) / .45):.2f};transform:translate({x + 24 * q:.1f}px,"
                    f"{y - 110 * q + 30 * q * q:.1f}px) rotate({-14 * q:.0f}deg) {squash(1.18)}")
        for k, (s, d, hgt) in enumerate(hops):
            if t < s:                               # 칸 위에 서 있음: 착지 출렁 + 다음 도약 준비
                x, y = at(k)
                q = t - lands[k]
                sy = 1 + jelly(q, -.28, 0, 3.2, 9) - .18 * smooth((t - (s - .07)) / .07)
                return f"opacity:1;transform:translate({x:.1f}px,{y:.1f}px) {squash(sy)}"
            if t < s + d:                           # 날아가는 중
                f = (t - s) / d
                (x0, y0), (x1, y1) = targets[k], targets[k + 1]
                x = x0 + (x1 - x0) * f - fx0
                y = y0 + (y1 - y0) * f - fy0 - hgt * 4 * f * (1 - f)
                sy = 1 + .18 * (1 - abs(2 * f - 1)) - .05
                tilt = 10 * (1 - 2 * f) if x1 >= x0 else -10 * (1 - 2 * f)
                return f"opacity:1;transform:translate({x:.1f}px,{y:.1f}px) rotate({tilt:.1f}deg) {squash(sy)}"
        x, y = at(n - 1)                            # 덥석 물고 오물오물
        q = t - eat
        chew = .1 * math.sin(2 * math.pi * 6 * q) * math.exp(-2.5 * q) if q > .18 else 0
        sy = 1 + jelly(q, -.4, 0, 3.2, 8) + chew - .25 * smooth((t - (t_out - .1)) / .1)
        return f"opacity:1;transform:translate({x:.1f}px,{y:.1f}px) {squash(sy)}"

    css = bake("run", period, pose, fps=24, period=None)
    css += bake("stomp", .7, lambda t: f"opacity:{.95 * math.exp(-5 * t):.2f};"
                f"transform:translateY({-6 * jelly(t, 0, 1, 2.6, 6):.1f}px) scale({1 + .45 * math.exp(-7 * t):.3f})", period=period)
    # 밟은 칸: 라임색 칸이 번쩍하며 톡 튐
    out = ""
    for (x, y), land, on in zip(targets, lands, lit):
        if not on:
            continue
        out += (f'<rect x="{x - cell / 2:.1f}" y="{y - cell / 2:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="{LIME}" '
                f'opacity="0"{play("stomp", period, T0 + land, True, (x, y))}/>')

    # ── 간식: 늘 한 칸 앞에서, 포로보다 먼저 가볍게 튐 ──
    if n > 1:
        s_hops = []            # (출발, 비행 시간, 높이, 출발 칸)
        for k, (s, d, hgt) in enumerate(hops):
            if k + 2 < n:
                s_hops.append((s - LEAD, max(.2, d * .72), 5 + hgt * .5, k + 1))
        sx0, sy0 = targets[1]

        def spos(k):
            return targets[k][0] - sx0, targets[k][1] - sy0

        def snack_pose(tt):
            t = tt - EARLY                          # 포로보다 EARLY초 먼저 시작
            if t >= eat - .03:                      # 먹힘
                return "opacity:0;transform:translate(0px,0px)"
            if t < -EARLY + .32:                    # 위에서 톡 떨어짐
                f = min(1, tt / .32)
                return f"opacity:{min(1, f * 3):.2f};transform:translate(0px,{-50 * (1 - f * f):.1f}px) {squash(1.1)}"
            here, landed = 1, -EARLY + .32
            for s, d, hgt, k in s_hops:
                if t < s:
                    break
                if t < s + d:                       # 가볍게 날아감 (살짝 돌면서)
                    f = (t - s) / d
                    (x0, y0), (x1, y1) = spos(k), spos(k + 1)
                    x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f - hgt * 4 * f * (1 - f)
                    return f"opacity:1;transform:translate({x:.1f}px,{y:.1f}px) rotate({25 * math.sin(math.pi * f):.0f}deg)"
                here, landed = k + 1, s + d
            x, y = spos(here)                       # 기다림: 착지 출렁 + 놀리듯 살랑
            q = t - landed
            sway = 7 * math.sin(2 * math.pi * 1.6 * q) * (1 - math.exp(-3 * q))
            return f"opacity:1;transform:translate({x:.1f}px,{y:.1f}px) rotate({sway:.1f}deg) {squash(1 + jelly(q, -.3, 0, 3.4, 8))}"

        css += bake("snack", period, snack_pose, fps=24)
        su = 1.0
        snw, snh = len(SNACK[0]) * su, len(SNACK) * su
        out += (f'<g opacity="0"{play("snack", period, T0 - EARLY, True, (sx0, sy0 + 2))}>'
                f'{pixel_paths(SNACK, SNACK_COL, sx0 - snw / 2, sy0 - snh + 2, su, BG)}</g>')
        # 먹는 순간: 부스러기 + 하트가 떠오름
        ex, ey = targets[-1]
        o, c = burst("eatC", ex + 6, ey - 8, 9, 34, 2.6, [SNACK_COL["c"], SNACK_COL["w"], SNACK_COL["C"]], T0 + eat, period, dur=.7)
        out += o
        css += c
        css += bake("heartUp", 1.3, lambda t: f"opacity:{min(1, t * 10) * (1 - smooth((t - .8) / .5)):.2f};"
                    f"transform:translate({4 * math.sin(2 * math.pi * 1.5 * t):.1f}px,{-30 * (1 - math.exp(-3 * t)):.1f}px) "
                    f"scale({1 + .6 * jelly(t, 0, 1, 2.5, 6):.3f})", period=period)
        heart = [".rr.rr.", "rprrrrr", "rrrrrrr", ".rrrrr.", "..rrr..", "...r..."]
        out += (f'<g opacity="0"{play("heartUp", period, T0 + eat + .15, True, (ex, ey - 22))}>'
                f'{pixel_paths(heart, {"r": SNACK_COL["r"], "p": SNACK_COL["p"]}, ex - 4.2, ey - 26, 1.2, BG, .8)}</g>')
    # 사라질 때 반짝이
    o, c = burst("rS", targets[-1][0], targets[-1][1] - 10, 10, 60, 4, [LIME, HOOD, GREEN_LT], T0 + t_out + .05, period)
    out += o
    css += c
    # 포로: 발끝이 칸 가운데에 오게
    out += (f'<g opacity="0"{play("run", period, T0, True, (fx0, fy0 + 2))}>'
            f'{pixel_paths(RUNNER, RUNNER_COL, fx0 - sw / 2, fy0 - sh + 2, u, BG)}</g>')
    return out, css


def build_activity(total, weeks):
    longest, now, best = streaks(weeks)
    h = 296
    css = ""
    b = label(0, 20, "05", "활동", uid="lb4")
    stats = [(f"{total:,}", "지난 1년 기여"), (f"{now}일", "현재 연속"), (f"{longest}일", "최장 연속"),
             (f"{best[1]}", "하루 최다" + (f" · {best[0][5:].replace('-', '.')}" if best[0] else ""))]
    for i, (v, k) in enumerate(stats):
        x = i * W / 4
        o, c = odometer(x, 86, v, 38, LIME if i == 0 else HOOD, .25 + i * .12, f"od{i}")
        b += (f'<g{play("hopN", 8, 6.4 + i * .16, True, (x + tw(v, 38) / 2, 86))}>{o}</g>'
              f'<g{st(a("fadeUp", .5, .5 + i * .12, OUT_))}>{text(x, 112, k, 12, MUTED, 500)}</g>')
        css += c
    step = W / max(len(weeks[-53:]), 1)
    cell = round(step - 3, 1)
    gy = 150
    days = [c for w in weeks for c in w]
    mx = max([n for _, n in days] or [1]) or 1
    lastm = None
    PA = 8
    css += bake("hopN", 1.6, jump(7, .5), period=PA)
    targets = []                    # 캐릭터가 밟을 칸: 주마다 가장 많이 한 날
    for wi, w in enumerate(weeks[-53:]):
        b += "<g>"
        top_day = max(w, key=lambda c: c[1])
        if top_day[1] > 0:
            wd = (dt.date.fromisoformat(top_day[0]).weekday() + 1) % 7
            targets.append((wi * step + cell / 2, gy + wd * step + cell / 2, True))
        elif wi % 3 == 0:   # 빈 구간은 몇 주씩 건너뛰며 지나감 (밟아도 안 빛남)
            row = 3 if not targets else round((targets[-1][1] - gy - cell / 2) / step)
            targets.append((wi * step + cell / 2, gy + row * step + cell / 2, False))
        ring = ""
        for d, n in w:
            wd = (dt.date.fromisoformat(d).weekday() + 1) % 7
            lvl = 0 if n == 0 else 1 + min(3, int(3.999 * math.log1p(n) / math.log1p(mx)))
            x, y = wi * step, gy + wd * step
            if d == best[0]:
                # 가장 많이 한 날: 계속 파동
                ring = (f'<g{st(a("fadeIn", .2, 2.4, "ease-out"))}><rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="none" '
                        f'stroke="{LIME}" stroke-width="1.5" class="fb"{st(a("ring", 2.2, 2.4, "ease-out", True))}/></g>')
            dl = .5 + wi * .016 + wd * .025  # 대각선으로 퍼지는 물결
            b += (f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="{RAMP[lvl]}" class="fb"'
                  f'{st(a("pop", .45, dl, SNAP2))}/>')
        b += ring + "</g>"
        m = dt.date.fromisoformat(w[0][0]).month
        if m != lastm and wi < 51:
            b += f'<g{st(a("fadeIn", .4, .5 + wi * .016, "ease-out"))}>{text(round(wi * step, 1), gy - 10, f"{m}월", 11, DIM, 500, MONO)}</g>'
            lastm = m
    if targets:
        o, c = grass_runner(targets, cell)
        b += o
        css += c
    ly = round(gy + 7 * step + 20)
    lg = text(0, ly + 9, "적음", 11, DIM, 500)
    for i, c in enumerate(RAMP):
        lg += f'<rect x="{34 + i * 16}" y="{ly}" width="{cell}" height="{cell}" rx="2.5" fill="{c}"/>'
    lg += text(34 + 5 * 16 + 4, ly + 9, "많음", 11, DIM, 500)
    b += f'<g{st(a("fadeIn", .5, 1.6, "ease-out"))}>{lg}</g>'
    return svg(h, b, f"최근 1년 기여 {total}회, 최장 연속 {longest}일", css, panel=True)


def build_langs(langs):
    tot = sum(v for _, v in langs) or 1
    top = langs[:5]
    rest = tot - sum(v for _, v in top)
    if rest > 0:
        top.append(("기타", rest))
    h = 84
    b = label(0, 20, "06", "언어", uid="lb5")
    PL, TL = 6, 2.4
    css = (bake("stretch", 1.2, lambda t: f"transform:scale({1 - jelly(t, 1, 0, 1.8, 6):.3f},{1 + jelly(t, 0, .7, 1.8, 5):.3f})")
           + bake("bulge", 1.5, lambda t: f"transform:scaleY({1 + jelly(t, 0, 1.3, 1.8, 4):.3f})", period=PL)
           + bake("hopD", 1.6, jump(9, 1.1), period=PL))
    x, ex = 0.0, iter(EXTRA)
    cols = [LANG_COLORS.get(n) or next(ex, DIM) for n, _ in top]
    for k, ((n, v), c) in enumerate(zip(top, cols)):
        wdt = (W - 2 * (len(top) - 1)) * v / tot
        b += (f'<g{play("bulge", PL, TL + k * .14, True, (x, 45))}>'
              f'<rect x="{x:.1f}" y="40" width="{max(wdt, 2):.1f}" height="10" fill="{c}" class="fl"'
              f'{st(a("stretch", 1.2, .3 + k * .13, "linear"))}/></g>')
        x += wdt + 2
    lx = 0
    for k, ((n, v), c) in enumerate(zip(top, cols)):
        pct = f"{100 * v / tot:.1f}%"
        b += (f'<g{st(a("fadeUp", .5, .5 + k * .08, SNAP))}>'
              f'<rect x="{lx:.0f}" y="72" width="8" height="8" fill="{c}"{play("hopD", PL, TL + .1 + k * .14, True, (lx + 4, 80))}/>' + text(f"{lx + 14:.0f}", 80, n, 13, HOOD, 600)
              + text(f"{lx + 22 + tw(n, 13) * 1.05:.0f}", 80, pct, 12, MUTED, 400, MONO) + "</g>")
        lx += 22 + tw(n, 13) * 1.05 + tw(pct, 12) + 26
    return svg(h, b, "언어 비율: " + ", ".join(f"{n} {100 * v / tot:.0f}%" for n, v in top), css, panel=True)


# ─────────────── 최근 활동 ───────────────
def recent_items(names):
    """공개 저장소의 최근 커밋(저장소마다 가장 최근 1개), 릴리스, 공개 전환을 모아 최신순으로.

    이벤트 API는 커밋 메시지를 주지 않아서 커밋은 저장소마다 따로 읽음. 실패하면 None."""
    items = []
    ok = False
    for n in names:
        cs = api(f"repos/{USER}/{n}/commits?per_page=10")
        if not isinstance(cs, list):
            continue
        ok = True
        for c in cs:
            who = c.get("author") or {}
            cm = c.get("commit") or {}
            if who.get("type") == "Bot" or "[bot]" in (cm.get("author") or {}).get("name", ""):
                continue
            msg = (cm.get("message") or "").split("\n")[0].strip()
            if not msg or msg.startswith("Merge "):
                continue
            items.append(("commit", n, msg, (cm.get("committer") or {}).get("date", "")))
            break
    events = api(f"users/{USER}/events/public?per_page=100")
    seen = set()
    for e in events if isinstance(events, list) else []:
        n = e.get("repo", {}).get("name", "").split("/")[-1]
        kind = {"ReleaseEvent": "release", "PublicEvent": "public"}.get(e.get("type"))
        if not kind or n not in names or (kind, n) in seen:
            continue
        p = e.get("payload") or {}
        if kind == "release":
            if p.get("action") != "published":
                continue
            r = p.get("release") or {}
            msg = f"릴리스 {r.get('name') or r.get('tag_name') or '새 버전'}"
        else:
            msg = "저장소를 공개했어요"
        seen.add((kind, n))
        items.append((kind, n, msg, e.get("created_at", "")))
    if not ok:
        return None
    items = [it for it in items if it[3]]
    items.sort(key=lambda it: it[3], reverse=True)
    out, used = [], set()
    for it in items:            # 저장소마다 한 줄 (가장 최근 것)
        if it[1] not in used:
            used.add(it[1])
            out.append(it)
    return out[:5]


def clip(s, size, width):
    if tw(s, size) <= width:
        return s
    while s and tw(s + "…", size) > width:
        s = s[:-1]
    return s.rstrip() + "…"


def build_recent(items):
    """최근 활동 5줄. 줄마다 오른쪽에서 튕기며 들어오고, 8초마다 위에서 아래로 한 번씩 톡톡 밀림."""
    row, top = 44, 52
    h = top + row * len(items) + 4
    PR, T0 = 8, 2.2
    b = label(0, 20, "04", "최근 활동", uid="lb6")
    css = (bake("rowIn", 1.2, lambda t: f"opacity:{min(1, t * 7):.2f};transform:translateX({jelly(t, 120, 0, 1.6, 6.5):.1f}px)")
           + bake("rowNudge", 1.2, lambda t: f"transform:translateX({7 * jelly(t, 0, 1, 2.2, 5):.1f}px)", period=PR)
           + bake("icoHop", 1.6, jump(8, .9), period=PR))
    col1, col2 = 40, 236
    # 왼쪽 세로줄: 위에서 아래로 그려짐
    b += (f'<line x1="11" y1="{top + 8}" x2="11" y2="{top + row * (len(items) - 1) + 14}" stroke="{LINE}" stroke-width="2" '
          f'pathLength="1" stroke-dasharray="1"{st(a("draw", .9, .3, OUT_))}/>')
    for k, (kind, n, msg, when) in enumerate(items):
        y = top + k * row
        cy = y + 14
        d = .35 + k * .11
        if kind == "release":      # 태그 모양
            ico = (f'<path d="M3 {cy - 6}h9l6 6l-6 6h-9z" fill="{LIME}"/><circle cx="7" cy="{cy}" r="1.8" fill="{BG}"/>')
            mcol = HOOD
        elif kind == "public":     # 열린 자물쇠
            ico = (f'<rect x="4" y="{cy - 2}" width="14" height="10" rx="2" fill="{HOOD}"/>'
                   f'<path d="M7 {cy - 2}v-3a4 4 0 0 1 8 -1" fill="none" stroke="{HOOD}" stroke-width="2" stroke-linecap="round"/>')
            mcol = HOOD
        else:                      # 커밋 점
            ico = f'<circle cx="11" cy="{cy}" r="7" fill="{BG}" stroke="{GREEN}" stroke-width="2.5"/><circle cx="11" cy="{cy}" r="2.5" fill="{GREEN_LT}"/>'
            mcol = MUTED
        if k == 0:                 # 가장 최근 줄: 파동
            b += (f'<circle cx="11" cy="{cy}" r="8" fill="none" stroke="{LIME}" stroke-width="1.5" class="fb"'
                  f'{st(a("ring", 2.2, d + 1, "ease-out", True))}/>')
        b += (f'<g class="fb"{st(a("pop", .5, d, SNAP2))}><g{play("icoHop", PR, T0 + k * .12, True, (11, cy + 8))}>{ico}</g></g>')
        when_s = ago(kst_date(when))
        line = (text(col1, cy + 5, clip(n, 12, col2 - col1 - 12), 12, GREEN_LT, 600, MONO)
                + text(col2, cy + 5, clip(msg, 14, W - col2 - 90), 14, mcol, 500 if kind != "commit" else 400)
                + text(W, cy + 5, when_s, 12, DIM, 500, SANS, "end"))
        b += f'<g{play("rowIn", 1.2, d + .05)}><g{play("rowNudge", PR, T0 + k * .12)}>{line}</g></g>'
        if k < len(items) - 1:
            b += (f'<line x1="{col1}" y1="{y + row - 8}" x2="{W}" y2="{y + row - 8}" stroke="{LINE}" class="fl"'
                  f'{st(a("growX", .7, d + .15, OUT_))}/>')
    alt = "최근 활동: " + " · ".join(f"{n} {m}" for _, n, m, _ in items)
    return svg(h, b, alt, css, panel=True)


# ─────────────── 디스코드 버튼 ───────────────
DISCORD = "https://discord.gg/fQasmAYw9D"   # 초대 링크가 바뀌면 여기만 고치면 됨
DISCORD_FACE = [  # o는 눈
    "......###......###......",
    "....################....",
    "...##################...",
    "...##################...",
    "..####################..",
    "..####################..",
    ".######################.",
    ".######oo######oo######.",
    ".#####oooo####oooo#####.",
    "######oooo####oooo######",
    "######oooo####oooo######",
    "#######oo######oo#######",
    "########################",
    "########################",
    "####..############..####",
    ".######..........######.",
    "..#####..........#####..",
    "....##............##....",
]


def build_discord():
    """README에서 통째로 링크가 되는 버튼. 로고와 같은 도트 얼굴이 5초마다 뛰고, 착지하면 글자와 버튼이 같이 출렁."""
    H, P, u = 136, 5, 4
    z = ZIP_COLORS
    fx, fy = 38, 36                            # 얼굴 왼쪽 위
    mx, foot = fx + 12 * u, fy + 18 * u
    beat = 2.0
    land = beat + CROUCH + AIR
    bw, bh = 148, 48
    bx, by = HW - 36 - bw, (H - bh) / 2
    bcx, bcy = bx + bw / 2, by + bh / 2

    def cells(on, grow=0, rows=range(18)):
        return "".join(f"M{fx + c * u - grow} {fy + r * u - grow}h{u + 2 * grow}v{u + 2 * grow}h{-u - 2 * grow}z"
                       for r, row in enumerate(DISCORD_FACE) for c, ch in enumerate(row) if ch in on and r in rows)

    def face_in(t):                            # 위에서 늘어나며 떨어져 출렁
        if t < .28:
            p = t / .28
            return f"opacity:{min(1, p * 2.5):.2f};transform:translateY({-60 * (1 - p * p):.1f}px) {squash(1.05 + .2 * p)}"
        return f"opacity:1;transform:translateY(0px) {squash(1 + jelly(t - .28, .25, -.4))}"

    def spring_in(t):
        return f"opacity:{min(1, t * 12):.2f};transform:scale({1 - math.exp(-7 * t) * math.cos(2 * math.pi * 2.3 * t):.3f})"

    def thud(px):                              # 착지 충격: 톡 떠올랐다 돌아옴
        return lambda t: f"transform:translateY({-px * jelly(t, 0, 1, 2.3, 5):.1f}px)"

    def press(t):                              # 꾹 눌렸다 튕겨 나옴
        sy = 1 - .16 * smooth(t / .14) if t < .14 else 1 + jelly(t - .14, -.16, .12, 2.6, 4.5)
        return f"transform:{squash(sy)}"

    def arrow(t):
        return f"transform:translateX({12 * jelly(t, 0, 1, 2.0, 3.5):.1f}px)"

    css = (bake("dIn", 1.4, face_in) + bake("dHop", 1.6, jump(24, 1), period=P) + bake("dBtn", 1, spring_in)
           + bake("dT1", 1.1, thud(9), period=P) + bake("dT2", 1.1, thud(6), period=P)
           + bake("dPress", 1.3, press, period=P) + bake("dArr", 1.4, arrow, period=P)
           + "@keyframes dBlink{0%,42%,46%,50%,100%{transform:none}44%,48%{transform:scaleY(.12)}}"
           f"@keyframes dShine{{0%{{transform:translateX(0) skewX(-20deg)}}22%,100%{{transform:translateX({bw + 70}px) skewX(-20deg)}}}}")
    sparks, k = burst("dS", mx, fy + 30, 12, 84, 6, [z["bandhi"], HOOD, LIME], beat + CROUCH + .03, P, dur=1.0)
    css += k
    dust, k = burst("dD", mx, foot - 2, 6, 66, 5, [z["band"], z["bandhi"]], land, P, (math.pi * .96, math.pi * 2.04), .6)
    css += k

    face = (f'<g{play("dHop", P, beat, True, (mx, foot))}><g{play("dIn", 1.4, .15, at=(mx, foot))}>'
            f'<path d="{cells("#o", 4)}" fill="{z["outline"]}"/><path d="{cells("#o")}" fill="{z["band"]}"/>'
            # 로고 띠처럼 위는 밝게, 아래는 어둡게
            f'<path d="{cells("#", rows=(0, 1))}" fill="{z["bandhi"]}"/><path d="{cells("#", rows=(16, 17))}" fill="{z["banddk"]}"/>'
            f'<g{st(a("dBlink", P, beat + 1, "linear", True), extra=f"transform-origin:{mx}px {fy + 9.5 * u}px")}>'
            f'<path d="{cells("o")}" fill="{z["letter"]}"/></g></g></g>')
    tx = fx + 24 * u + 32
    words = (f'<g{play("dT1", P, land + .04, True)}><clipPath id="dt"><rect x="{tx - 4}" y="30" width="430" height="42"/></clipPath>'
             f'<g clip-path="url(#dt)"><g{st(a("rise", .65, .4, SNAP), extra="font-size:28px")}>'
             f'{text(tx, 62, "ZIP 디스코드", 28, HOOD, 800, ls=-.6)}</g></g></g>'
             f'<g{play("dT2", P, land + .1, True)}><g{st(a("fadeUp", .6, .55, OUT_))}>'
             f'{text(tx, 92, "버그 제보, 개발 일지, 테스트 빌드, 그냥 수다", 15, MUTED)}</g></g>')
    ax, ay = bx + bw - 34, bcy
    button = (f'<g{play("dPress", P, land + .16, True, (bcx, by + bh))}><g{play("dBtn", 1, .7, at=(bcx, bcy))}>'
              f'<rect x="{bx}" y="{by + 4}" width="{bw}" height="{bh}" rx="10" fill="{z["banddk"]}"/>'
              f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="{z["band"]}"/>'
              f'<clipPath id="db"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10"/></clipPath>'
              f'<g clip-path="url(#db)"><rect x="{bx - 40}" y="{by - 4}" width="16" height="{bh + 8}" fill="#fff" opacity=".3"'
              f'{st(a("dShine", P, beat + 2.6, "ease-in-out", True), extra=f"transform-origin:{bx - 32}px {bcy}px")}/></g>'
              f'{text(bx + 24, bcy + 6, "들어오기", 17, "#ffffff", 700)}'
              f'<g{play("dArr", P, land + .3, True)}><path d="M{ax - 6} {ay}h14m-6 -6l6 6l-6 6" fill="none" stroke="#fff" '
              f'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g></g></g>')
    body = (f'<rect x=".5" y=".5" width="{HW - 1}" height="{H - 1}" rx="16" fill="{BG}" stroke="{LINE}"/>'
            f'{sparks}{dust}{face}{words}{button}')
    return svg(H, body, "ZIP 디스코드 들어오기", css, w=HW)


# ─────────────── README ───────────────
def build_readme(cards):
    pairs = [cards[i:i + 2] for i in range(0, len(cards), 2)]
    rows_html = []
    for pair in pairs:
        wdt = "49%" if len(pair) == 2 else "100%"
        rows_html.append("<p>" + "&nbsp;".join(
            f'<a href="https://github.com/{USER}/{n}"><img src="field/repo-{n}.svg" width="{wdt}" '
            f'alt="{escape(n)}: {escape(d)}"/></a>' for n, d in pair) + "</p>")
    grid = "\n".join(rows_html)
    roles_alt = "AI 이후의 세 자리: " + ", ".join(n for n, *_ in ROLES)
    return f"""<img src="field/header.svg" width="100%" alt="{NAME}, 7년 차 게임 개발자 · 기획 · 개발 · 검토"/>

{INTRO}

<a href="{DISCORD}"><img src="field/discord.svg" width="100%" alt="ZIP 디스코드 들어오기"/></a>

<br/>

<img src="field/roles.svg" width="100%" alt="{roles_alt}"/>

<br/>

<img src="field/skills.svg" width="100%" alt="하는 일: {', '.join(t for t, *_ in SKILLS)}"/>

<br/>

<img src="field/title-repos.svg" width="100%" alt="저장소"/>

{grid}

<br/>

<img src="field/recent.svg" width="100%" alt="최근 활동"/>

<img src="field/activity.svg" width="100%" alt="최근 1년 기여 그래프"/>

<img src="field/langs.svg" width="100%" alt="언어 비율"/>

<sub>매일 자정에 다시 그려져요 · <code>build_field.py</code></sub>
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    repos = api(f"users/{USER}/repos?per_page=100&sort=pushed")
    if not isinstance(repos, list) or not repos:
        print("GitHub API를 못 읽어서 이번엔 그리지 않음 (어제 그림 유지)")
        return
    info = {r["name"]: r for r in repos if isinstance(r, dict) and not r.get("fork") and r["name"] != USER
            and r["name"] not in HIDE}
    known = [n for n, *_ in SHOW]
    names = known + [n for n in info if n not in known]
    meta = {n: (d, lang) for n, d, lang in SHOW}
    rows = [(n, meta.get(n, (info.get(n, {}).get("description") or "", ""))[0],
             info.get(n, {}).get("language") or meta.get(n, ("", ""))[1], info.get(n, {}).get("stargazers_count", 0),
             n in info, info.get(n, {}).get("forks_count", 0),
             kst_date(info[n]["pushed_at"]) if n in info and info[n].get("pushed_at") else None) for n in names]
    top_star = max(rows, key=lambda r: r[3])[0] if rows and max(r[3] for r in rows) > 0 else None
    OUT.mkdir(exist_ok=True)
    total, weeks = contributions_public() or contributions()
    files = {"header.svg": build_header(), "roles.svg": build_roles(), "skills.svg": build_skills(),
             "discord.svg": build_discord(), "title-repos.svg": build_title("03", "저장소"),
             "zip-logo.svg": build_zip_logo(),  # 단독 배포용 (다른 README에서 링크로 바로 씀)
             "activity.svg": build_activity(total, weeks), "langs.svg": build_langs(languages([n for n in names if n in info]))}
    recent = recent_items([n for n in names if n in info])
    if recent:   # 못 읽으면 어제 그림을 그대로 둠
        files["recent.svg"] = build_recent(recent)
    for i, (n, d, lang, st_, public, forks, pushed) in enumerate(rows, 1):
        tag = "SOON" if not public else "NOW" if n == "Bidulgi-Engine" else ("POPULAR" if n == top_star else "")
        wide = len(rows) % 2 == 1 and i == len(rows)
        files[f"repo-{n}.svg"] = build_card(i, n, d, lang, st_, tag, HW if wide else CW, forks, pushed)
    for old in OUT.glob("repo-*.svg"):
        if old.name not in files:
            old.unlink()
    for f, s in files.items():
        (OUT / f).write_text(s, encoding="utf-8")
    (ROOT / "README.md").write_text(build_readme([(n, d) for n, d, *_ in rows]), encoding="utf-8")
    print("생성 완료:", ", ".join(files), "+ README.md · 기여", total)


if __name__ == "__main__":
    main()
