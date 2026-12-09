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


def label(x, y, num, title, delay=0.0, uid="lb", ncol=LIME):
    """섹션 이름표: 번호는 뒤집히며, 제목은 가림막 뒤에서 미끄러져 나옵니다."""
    return (f'<g class="fb"{st(a("flipY", .5, delay, SNAP2))}>{text(x, y, num, 12, ncol, 500, MONO, ls=1)}</g>'
            f'<clipPath id="{uid}"><rect x="{x + 24}" y="{y - 16}" width="600" height="22"/></clipPath>'
            f'<g clip-path="url(#{uid})"><g{st(a("slideL", .6, delay + .12, OUT_))}>'
            f'{text(x + 28, y, title, 13, MUTED, 600, SANS)}</g></g>')



# ─────────────── 팀 로고 (ZIP) ───────────────
# 색은 테마로 분리: 그림 코드는 하나, 색 조합만 바꿔 끼움 (CSS 클래스로 칠함)
ZIP_KEYS = ["paper", "hi", "line", "fold", "shade", "band", "bandhi", "banddk", "ink", "letter",
            "fabric", "twill", "channel", "stitch", "night", "spark1", "spark2"]
ZIP_THEMES = {
    # 원본: 팀 아이콘·인트로 영상에서 뽑은 색
    "original": ["#f3eddd", "#fdfbf3", "#e4dbc0", "#b2a786", "#c8bfa6", "#4a59da", "#7c89fd", "#2d359f", "#1d2270",
                 "#ffffff", "#4a59da", "#414ec7", "#2d359f", "#7c89fd", "#1b1832", "#ffffff", "#7c89fd"],
    # 초록: 이 프로필(아바타) 색 — 흰 후드 종이, 라임 띠, 초록 천
    "green": ["#eef1f0", "#ffffff", "#cdd6d4", "#8ea39f", "#b7c4c1", "#d6e93a", "#eaf57d", "#a3b623", "#a3b623",
              "#121618", "#4caf3c", "#43a035", "#2c7429", "#93d266", "#121618", "#d6e93a", "#eef1f0"],
    # 다크: 어두운 README용 무채색
    "dark": ["#e6edf3", "#ffffff", "#c3ccd5", "#7d8590", "#a5b0bb", "#2f81f7", "#79b8ff", "#1f5fbf", "#0b3a82",
             "#ffffff", "#30363d", "#2a3038", "#161b22", "#6e7681", "#0d1117", "#ffffff", "#79b8ff"],
    # 라이트: 밝은 README용 — 종이는 살짝 어둡게, 테두리 그림자 진하게
    "light": ["#eef1f4", "#ffffff", "#cdd5dd", "#6e7781", "#9aa4ae", "#0969da", "#54aeff", "#0550ae", "#033d8b",
              "#ffffff", "#d0d7de", "#c5cdd5", "#8c959f", "#ffffff", "#f6f8fa", "#0969da", "#8c959f"],
}


def zip_palette_css(uid, theme):
    def block(name):
        return "".join(f".{uid}-{k}{{fill:{v}}}" for k, v in zip(ZIP_KEYS, ZIP_THEMES[name]))
    if theme == "auto":  # 보는 사람의 라이트/다크 설정을 따라감
        return block("dark") + "@media (prefers-color-scheme:light){" + block("light") + "}"
    return block(theme)


ZIP_GLYPHS = {  # 4×5 / 3×5 도트 글자 (열, 행)
    "Z": [(0, 0), (1, 0), (2, 0), (3, 0), (2, 1), (1, 2), (0, 3), (0, 4), (1, 4), (2, 4), (3, 4)],
    "I": [(0, 0), (1, 0), (2, 0), (1, 1), (1, 2), (1, 3), (0, 4), (1, 4), (2, 4)],
    "P": [(0, 0), (1, 0), (2, 0), (0, 1), (3, 1), (0, 2), (1, 2), (2, 2), (0, 3), (0, 4)],
}


def build_logo(ox, oy, u, uid="z", theme="original", keep_disk=False):
    """팀 인트로 영상을 따라 만든 로고. 32×32 도트 격자, 한 칸 u px, (ox, oy)는 왼쪽 위.

    흐름: 남색 도트 원 안의 파란 천 → 지퍼 손잡이가 흔들리며 내려감 → V자로 벌어지고 천이 날아감
          → ZIP 파일이 기울어진 채 솟아오름 → 크림색 탭이 띠를 훑으며 ZIP을 써 넣고 튕겨 나감
          → 파일이 찌그러지며 반짝이가 터짐 → 이후 가끔 깡충 + 띠에 빛.
    모든 도형의 기본 상태는 '완성 화면'이라, 움직임을 끈 사람에게는 완성된 로고만 보입니다.
    """
    def X(c):
        return ox + c * u

    def Y(r):
        return oy + r * u

    def px(c, r, w=1, h=1, fill="paper", extra=""):
        return f'<rect x="{X(c):g}" y="{Y(r):g}" width="{w * u:g}" height="{h * u:g}" class="{uid}-{fill}"{extra}/>'

    cx, cy = X(16), Y(16)
    crisp = ' shape-rendering="crispEdges"'
    # 시간표 (초)
    T_TILE, T_PULL, T_OPEN, T_RISE, T_WRITE, T_HIT = .15, .45, 1.15, 1.55, 2.25, 3.15
    T_IDLE = 5.2
    T_OUT = 3.75

    # 도트 원 (원 모양 클립)
    rows = ""
    for r in range(32):
        hw = int(math.sqrt(max(0, 16 ** 2 - (r + .5 - 16) ** 2)) + .35)
        if hw:
            rows += px(16 - hw, r, 2 * hw, 1, "night")
    css = (
        f"@keyframes {uid}iris{{from{{transform:scale(0)}}}}"
        f"@keyframes {uid}out{{from{{transform:none}}to{{transform:scale(0)}}}}"
        # 손잡이: 위에서 끝까지 내려가며 흔들리고, 다 내려가면 사라짐
        f"@keyframes {uid}pull{{0%{{opacity:1;transform:translateY(0)}}88%{{opacity:1;transform:translateY({29 * u}px)}}"
        f"100%{{opacity:0;transform:translateY({31 * u}px)}}}}"
        f"@keyframes {uid}swing{{0%{{transform:rotate(0)}}20%{{transform:rotate(16deg)}}40%{{transform:rotate(-12deg)}}"
        "60%{transform:rotate(9deg)}80%{transform:rotate(-5deg)}100%{transform:rotate(0)}}"
        # 천 두 쪽: 위가 V자로 벌어지다가 양옆 아래로 날아감
        f"@keyframes {uid}L{{0%{{transform:none}}45%{{transform:rotate(-13deg)}}"
        f"100%{{transform:translate({-18 * u}px,{12 * u}px) rotate(-48deg)}}}}"
        f"@keyframes {uid}R{{0%{{transform:none}}45%{{transform:rotate(13deg)}}"
        f"100%{{transform:translate({18 * u}px,{12 * u}px) rotate(48deg)}}}}"
        # 파일: 틈에서 기울어진 채 솟아오름
        f"@keyframes {uid}rise{{0%{{opacity:0;transform:translateY({20 * u}px) rotate(-14deg) scale(.8)}}"
        f"20%{{opacity:1}}65%{{transform:translateY({-1.5 * u}px) rotate(4deg) scale(1.03)}}"
        "85%{transform:translateY(0) rotate(-1.5deg)}100%{transform:none}}"
        # 탭: 띠 왼쪽에서 오른쪽 끝까지 훑고 튕겨 나감
        f"@keyframes {uid}tab{{0%{{opacity:0;transform:translateX(0) rotate(-6deg)}}1%{{opacity:1}}"
        f"10%{{transform:translateX({1 * u}px) rotate(0)}}"
        f"70%{{opacity:1;transform:translateX({23 * u}px) rotate(4deg)}}"
        f"82%{{opacity:1;transform:translate({24 * u}px,{-1 * u}px) rotate(24deg)}}"
        f"100%{{opacity:0;transform:translate({27 * u}px,{-5 * u}px) rotate(70deg)}}}}"
        f"@keyframes {uid}write{{0%{{transform:scaleX(0)}}10%{{transform:scaleX(.04)}}70%,100%{{transform:none}}}}"
        # 찌그러짐 (반짝이와 같은 순간)
        f"@keyframes {uid}hit{{0%{{transform:none}}25%{{transform:scale(1.16,.84) rotate(-5deg)}}"
        "50%{transform:scale(.93,1.08) rotate(3deg)}75%{transform:scale(1.03,.97) rotate(-1deg)}100%{transform:none}}"
        f"@keyframes {uid}hop{{0%,78%,100%{{transform:none}}82%{{transform:scale(1.07,.9)}}"
        f"88%{{transform:translateY({-2 * u}px) scale(.95,1.06)}}94%{{transform:translateY(0) scale(1.04,.94)}}"
        "97%{transform:scale(.99,1.02)}}"
        f"@keyframes {uid}shine{{0%{{transform:translateX(0) skewX(-20deg)}}18%,100%{{transform:translateX({30 * u}px) skewX(-20deg)}}}}"
        f"@keyframes {uid}tw{{0%,70%,100%{{opacity:0;transform:scale(.2)}}78%{{opacity:1;transform:scale(1.2) rotate(45deg)}}"
        "88%{opacity:0;transform:scale(.4) rotate(90deg)}}"
    )

    # 천 한쪽 (side=-1 왼쪽, +1 오른쪽). 대각선 체크 무늬 + 가운데 짙은 홈 + 점선 바느질 + 지퍼 이빨
    def half(side):
        c0 = 0 if side < 0 else 16
        g = px(c0, -2, 16, 36, "fabric")
        for r in range(-2, 34):          # 대각선 체크 무늬 (원본 천 질감)
            for c in range(c0, c0 + 16):
                if (c + r) % 4 == 0 and (c - r) % 2 == 0:
                    g += px(c, r, 1, 1, "twill")
        g += px(14.2 if side < 0 else 16, -2, 1.8, 36, "channel")        # 가운데 홈
        sx = 12.6 if side < 0 else 18.9
        for r in range(-2, 34, 2):                                          # 바느질 점선
            g += px(sx, r + .2, .5, 1.1, "stitch")
        for k in range(-3, 43):                                             # 지퍼 이빨
            r = k * .8
            if (k % 2 == 0) == (side < 0):
                tx = 15.1 if side < 0 else 15.6
                g += px(tx, r, 1.3, .45, "hi") + px(tx, r + .4, 1.3, .4, "shade")
        return g

    pivot = f"transform-origin:{cx:g}px {Y(36):g}px"
    halves = (f'<g opacity="0"{st(a(f"{uid}L", .8, T_OPEN, "cubic-bezier(.5,0,.75,0)"), extra=pivot)}>{half(-1)}</g>'
              f'<g opacity="0"{st(a(f"{uid}R", .8, T_OPEN, "cubic-bezier(.5,0,.75,0)"), extra=pivot)}>{half(1)}</g>')
    # 천은 '날아간 뒤'가 기본 상태(투명). 시작 전까지는 0% 프레임이 보이도록 opacity 키프레임을 따로 둠
    css += f"@keyframes {uid}show{{0%,99%{{opacity:1}}100%{{opacity:0}}}}"
    halves = (f'<g opacity="0"{st(a(f"{uid}show", T_OPEN + .8, 0, "linear"))}>'
              + halves.replace('<g opacity="0"', "<g") + "</g>")
    # 손잡이: 몸통 + 흔들리는 고리
    pull = (f'<g opacity="0"{st(a(f"{uid}pull", T_OPEN - T_PULL + .15, T_PULL, "cubic-bezier(.55,0,.35,1)"))}>'
            f'{px(14.8, -.6, 2.4, 2.4, "fold")}{px(15.2, -.4, 1.6, 1.8, "paper")}'
            f'<g class="fb" style="transform-origin:{X(16):g}px {Y(1.7):g}px;animation:{uid}swing .7s ease-in-out {T_PULL:.2f}s 1 both">'
            f'{px(15.3, 1.7, 1.4, 3.4, "fold")}{px(15.55, 1.9, .9, 2.3, "hi")}{px(15.7, 4.1, .6, .6, "channel")}</g></g>')
    # 아이리스 인: 도트 원이 계단처럼 열리며 등장 (영상 끝의 아이리스 아웃을 거꾸로)
    iris = (f'<clipPath id="{uid}iris"><circle cx="{cx:g}" cy="{cy:g}" r="{17 * u:g}" class="fb"'
            f'{st(a(f"{uid}iris", .45, T_TILE, "steps(7,end)"))}/></clipPath>')
    disk = rows if keep_disk else (
        f'<g class="fb" transform="translate({cx:g} {cy:g}) scale(0)"'
        f'{st(a(f"{uid}out", .5, T_OUT, "steps(6,end)"))}>{rows}</g>')
    tile = (f'{iris}<g clip-path="url(#{uid}iris)">'
            f'<clipPath id="{uid}circ">{rows}</clipPath>{disk}'
            f'<g clip-path="url(#{uid}circ)">{halves}{pull}</g></g>')

    # ── ZIP 파일 (원본 아이콘) ──
    paper = (px(8, 4, 12, 24) + px(8, 8, 15, 20) + px(20, 5, 1, 3) + px(21, 6, 1, 2) + px(22, 7, 1, 1)
             + px(8, 4, 1, 24, "hi")
             + px(20, 4, 1, 1, "fold") + px(20, 5, 2, 1, "fold") + px(20, 6, 3, 1, "fold") + px(20, 7, 3, 1, "fold")
             + px(23, 8, 1, 19, "shade") + px(9, 27, 15, 1, "shade")
             + px(10, 8, 7, 1, "line") + px(10, 10, 4, 1, "line") + px(10, 23, 6, 1, "line") + px(10, 25, 10, 1, "line"))
    band = px(5, 12, 22, 1, "bandhi") + px(4, 13, 24, 7, "band") + px(5, 20, 22, 1, "banddk")
    letters = ""
    for ch, c0 in [("Z", 9), ("I", 14), ("P", 18)]:
        cells = ZIP_GLYPHS[ch]
        letters += "".join(px(c0 + c, 15 + r + 1, 1, 1, "ink") for c, r in cells)
        letters += "".join(px(c0 + c, 15 + r, 1, 1, "letter") for c, r in cells)
    write_clip = (f'<clipPath id="{uid}wr"><rect x="{X(4):g}" y="{Y(12):g}" width="{24 * u:g}" height="{10 * u:g}" class="fl"'
                  f'{st(a(f"{uid}write", .85, T_WRITE, "linear"))}/></clipPath>')
    shine = (f'<clipPath id="{uid}bc">{px(4, 13, 24, 7)}</clipPath>'
             f'<g clip-path="url(#{uid}bc)"><rect x="{X(1):g}" y="{Y(12):g}" width="{2 * u:g}" height="{9 * u:g}" '
             f'fill="#ffffff" opacity=".35"{st(a(f"{uid}shine", 6, T_IDLE - .6, "ease-in-out", True))}/></g>')
    tab = (f'<g class="fb" opacity="0"{st(a(f"{uid}tab", .85, T_WRITE, "cubic-bezier(.4,0,.6,1)"))}>'
           f'{px(2.4, 11, 1, 10, "hi")}{px(3.4, 11, 1, 10, "shade")}{px(2.4, 21, 2, 3, "fold")}</g>')
    file_g = (f'<g class="fbm"{st(a(f"{uid}hop", 6, T_IDLE, "ease-in-out", True))}>'
              f'<g class="fb"{st(a(f"{uid}hit", .5, T_HIT, "ease-out"))}>'
              f'<g class="fb"{st(a(f"{uid}rise", .7, T_RISE, "ease-out"))}>'
              f'{write_clip}{paper}{band}<g clip-path="url(#{uid}wr)">{letters}</g>{shine}{tab}</g></g></g>')

    # ── 반짝이: + 와 × 도트, 가운데서 사방으로 ──
    def spark(kind, col, s):
        if kind == "+":
            cells = [(0, -1), (0, 0), (0, 1), (-1, 0), (1, 0)]
        else:
            cells = [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)]
        return "".join(f'<rect x="{cx + (c - .5) * s:g}" y="{cy + (r - .5) * s:g}" width="{s:g}" height="{s:g}" class="{uid}-{col}"/>'
                       for c, r in cells)
    sparks = ""
    n = 12
    for i in range(n):
        ang = 2 * math.pi * i / n + .2
        dist = (13 + 3 * (i % 3)) * u
        dx, dy = math.cos(ang) * dist, math.sin(ang) * dist
        css += (f"@keyframes {uid}sp{i}{{0%{{opacity:0;transform:translate({dx * .55:.1f}px,{dy * .55:.1f}px) scale(.4)}}"
                f"1%{{opacity:1}}"
                f"35%{{opacity:1;transform:translate({dx * .8:.1f}px,{dy * .8:.1f}px) scale(1.1)}}"
                f"100%{{opacity:0;transform:translate({dx:.1f}px,{dy:.1f}px) scale(.3)}}}}")
        col = "spark1" if i % 2 else "spark2"
        sparks += (f'<g opacity="0" class="fb"{st(a(f"{uid}sp{i}", .9, T_HIT + .02 * (i % 3), "cubic-bezier(.1,.8,.3,1)"))}>'
                   f'{spark("+" if i % 3 else "x", col, u * .55)}</g>')
    # 쉬는 동안 가끔 반짝 (원 둘레 세 군데)
    twinkles = ""
    for i, (c, r) in enumerate([(27, 6), (4.5, 22), (25, 27)]):
        twinkles += (f'<g transform="translate({(c - 16) * u:g} {(r - 16) * u:g})"><g class="fb" opacity="0"'
                     f'{st(a(f"{uid}tw", 6, T_IDLE + .9 + i * .35, "ease-in-out", True))}>'
                     f'{spark("+", "spark1" if i % 2 else "spark2", u * .45)}</g></g>')
    body = f'<g{crisp}>{tile}{file_g}{sparks}{twinkles}</g>'
    return body, css + zip_palette_css(uid, theme)


def build_zip_logo(theme="original"):
    """팀 로고만 따로: 192×192. 등장 연출이 끝나면 원판이 닫혀 로고만 남음(배경 투명)."""
    body, css = build_logo(0, 0, 6, theme=theme)
    return svg(192, body, "ZIP 팀 로고", css, w=192)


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
    # 팀 로고 (ZIP 파일): 떨어지고 → 지퍼가 열리고 → ZIP 띠가 튀어나옴
    logo, lcss = build_logo(620, 20, 5, uid="h", theme="green", keep_disk=True)
    css += lcss
    # 테이프: 오른쪽에서 튕기듯 들어와 흐름
    tape = "BIDULGI-ENGINE  ◆  C++  ◆  PRE-ALPHA  ◆  NOW BUILDING  ◆  "
    seg = 520
    css += (".run{animation:run 24s linear infinite}"
            f"@keyframes run{{to{{transform:translateX(-{seg}px)}}}}"
            "@keyframes tapeIn{0%{transform:translateX(660px)}62%{transform:translateX(-18px)}"
            "80%{transform:translateX(6px)}100%{transform:none}}")
    reps = "".join(text(i * seg, 0, tape, 13, BG, 700, MONO, extra=f'textLength="{seg}" lengthAdjust="spacing"')
                   for i in range(4))
    tape_g = (f'<g transform="translate(430 268) rotate(-9)"><g{st(a("tapeIn", .85, 1.0, "cubic-bezier(.2,.8,.2,1)"))}>'
              f'<rect x="-40" y="-21" width="560" height="32" fill="{LIME}"/>'
              f'<g clip-path="url(#tapeclip)"><g class="run">{reps}</g></g></g></g>')
    # 이름: 라임 바가 쓸고 지나가면 가림막 뒤에서 솟아오름 + 주기적으로 반짝
    nw = tw(NAME, 76) * .95
    css += ("@keyframes wipe{0%{opacity:1;transform:scaleX(0);transform-origin:left center}"
            "45%{opacity:1;transform:scaleX(1);transform-origin:left center}"
            "55%{opacity:1;transform:scaleX(1);transform-origin:right center}"
            "100%{opacity:1;transform:scaleX(0);transform-origin:right center}}"
            "@keyframes riseN{0%{transform:translateY(110px)}70%{transform:translateY(-6px)}100%{transform:none}}"
            "@keyframes type{from{transform:scaleX(0)}}")
    name_t = text(44, 140, NAME, 76, HOOD, 800, SANS, ls=-3)
    name = (f'<g clip-path="url(#nameband)"><g{st(a("riseN", .8, .5, OUT_))}>{name_t}</g></g>'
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
    h = 270
    P = 7.5  # 한 바퀴 시간
    cw, gap, y0, chh = 232, 40, 76, 132
    xs = [(W - 3 * cw - 2 * gap) / 2 + i * (cw + gap) for i in range(3)]
    cs = [x + cw / 2 for x in xs]
    step = cw + gap
    win = [(6, 29), (33, 60), (64, 90)]  # 각 카드가 켜지는 구간(%)
    css = (f"@keyframes tok{{0%{{opacity:0;transform:translateX(0)}}5%{{opacity:1}}26%{{transform:translateX(0)}}"
           f"31%{{transform:translateX({step + 14}px)}}34%{{transform:translateX({step}px)}}57%{{transform:translateX({step}px)}}"
           f"62%{{transform:translateX({2 * step + 14}px)}}65%{{transform:translateX({2 * step}px)}}86%{{opacity:1;"
           f"transform:translateX({2 * step}px)}}93%,100%{{opacity:0;transform:translateX({2 * step}px)}}}}"
           "@keyframes ret{0%,86%{opacity:.25}90%{opacity:1}100%{opacity:.25}}")
    for i, (s0, s1) in enumerate(win):
        css += (f"@keyframes on{i}{{0%,{s0 - 1}%{{opacity:0}}{s0}%{{opacity:1}}{s1}%{{opacity:1}}{s1 + 2}%,100%{{opacity:0}}}}"
                f"@keyframes bump{i}{{0%,{s0 - 1}%{{transform:none}}{s0 + 2}%{{transform:translateY(-6px)}}"
                f"{s0 + 5}%{{transform:translateY(1px)}}{s0 + 7}%,100%{{transform:none}}}}")
    b = label(0, 20, "01", "AI 이후, 한 사람이 세 자리를 오갑니다")
    # 위쪽 레일 + 토큰
    b += (f'<line x1="{cs[0]}" y1="54" x2="{cs[2]}" y2="54" stroke="{LINE}" stroke-width="2" class="fl"'
          f'{st(a("growX", .9, .3, OUT_))}/>')
    for c in cs:
        b += f'<circle cx="{c}" cy="54" r="3" fill="{DIM}"/>'
    b += (f'<g{st(a("fadeIn", .3, 1.6, "ease-out"))}><circle cx="{cs[0]}" cy="54" r="7" fill="{LIME}"'
          f'{st(a("tok", P, 1.6, "cubic-bezier(.5,0,.2,1)", True))}/></g>')
    # 카드
    for i, ((name, en, desc), x) in enumerate(zip(ROLES, xs)):
        d = .35 + i * .14
        inner = (f'<rect x="{x + .5}" y="{y0 + .5}" width="{cw - 1}" height="{chh - 1}" rx="12" fill="{CARD}" stroke="{LINE}"/>'
                 f'<rect x="{x + .5}" y="{y0 + .5}" width="{cw - 1}" height="{chh - 1}" rx="12" fill="none" '
                 f'stroke="{LIME}" stroke-width="1.5" opacity="0"{st(a(f"on{i}", P, 1.6, "linear", True))}/>'
                 + text(x + 22, y0 + 34, f"{i + 1:02d}", 11, DIM, 500, MONO, ls=1)
                 + text(x + cw - 22, y0 + 34, en, 11, GREEN_LT, 600, MONO, "end", ls=2)
                 + text(x + 22, y0 + 68, name, 24, HOOD, 800, SANS, ls=-.5))
        for j, ln in enumerate(wrap(desc, 13, cw - 44)[:3]):
            inner += text(x + 22, y0 + 94 + j * 19, ln, 13, MUTED)
        b += (f'<g class="fb"{st(a("cardIn", .7, d, SNAP))}><g{st(a(f"bump{i}", P, 1.6, "ease-out", True))}>'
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
    b += (f'<g{st(a("ret", P, 1.6, "linear", True))}>'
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
    # 게임 메뉴 커서: 줄을 하나씩 톡톡 내려감
    P = 1.4 * n
    kf = []
    for i in range(n):
        p0 = 100 * i / n
        y = i * row
        kf.append(f"{p0:.1f}%{{transform:translateY({y}px)}}")
        if i + 1 < n:
            kf.append(f"{p0 + 100 / n - 4:.1f}%{{transform:translateY({y}px)}}")
            kf.append(f"{p0 + 100 / n - 1.5:.1f}%{{transform:translateY({y + row + 5}px)}}")
    kf.append(f"{100 - 5:.1f}%{{transform:translateY({(n - 1) * row}px)}}")
    kf.append(f"100%{{transform:translateY(0)}}")
    css = "@keyframes cur{" + "".join(kf) + "}"
    for i, (title, desc, tools) in enumerate(SKILLS):
        y = top + i * row
        d = .2 + i * .09
        b += f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{LINE}" class="fl"{st(a("growX", .8, d, OUT_))}/>'
        b += f'<g{st(a("fadeIn", .4, d + .1, "ease-out"))}>{text(0, y + 35, f"{i + 1:02d}", 12, DIM, 500, MONO)}</g>'
        b += (f'<clipPath id="r{i}"><rect x="40" y="{y + 8}" width="236" height="40"/></clipPath>'
              f'<g clip-path="url(#r{i})"><g{st(a("rise", .6, d + .12, SNAP))}>'
              f'{text(44, y + 36, title, 17, HOOD, 700)}</g></g>')
        b += f'<g{st(a("fadeUp", .6, d + .2, OUT_))}>{text(280, y + 36, desc, 14, MUTED)}</g>'
        b += f'<g{st(a("slideR", .6, d + .25, SNAP))}>{text(W, y + 35, tools, 12, GREEN_LT, 500, MONO, "end")}</g>'
    b += f'<line x1="0" y1="{h - 8}" x2="{W}" y2="{h - 8}" stroke="{LINE}" class="fl"{st(a("growX", .8, .2 + n * .09, OUT_))}/>'
    b += (f'<g{st(a("fadeIn", .3, 1.0, "ease-out"))}><g{st(a("cur", P, 1.0, "cubic-bezier(.3,1.6,.5,1)", True))}>'
          f'<path d="M 24 {top + 23} l 8 5 l -8 5 z" fill="{LIME}"/></g></g>')
    return svg(h, b, "하는 일: " + ", ".join(t for t, *_ in SKILLS), css, panel=True)


# ─────────────── 저장소 카드 ───────────────
CW, CH = 412, 150


def build_card(i, name, desc, lang, stars, tag, cw=CW):
    col = LANG_COLORS.get(lang, MUTED)
    d = .1 + (i - 1) * .12
    b = (f'<rect x=".5" y=".5" width="{cw - 1}" height="{CH - 1}" rx="12" fill="{CARD}" stroke="{LINE}"/>'
         + f'<g{st(a("fadeIn", .4, d + .2, "ease-out"))}>{text(24, 36, f"{i:02d}", 11, DIM, 500, MONO, ls=1)}</g>')
    if tag:
        tx = 52
        b += (f'<g class="fb"{st(a("stamp", .55, d + .55, "cubic-bezier(.3,1.3,.5,1)"))}>'
              f'<rect x="{tx}" y="23" width="{tw(tag, 10) + len(tag) + 16:.0f}" height="18" rx="3" fill="{LIME}"/>'
              + text(tx + 8, 36, tag, 10, BG, 700, MONO, ls=1) + "</g>")
    b += (f'<clipPath id="n"><rect x="20" y="48" width="{cw - 40}" height="32"/></clipPath>'
          f'<g clip-path="url(#n)"><g{st(a("rise", .65, d + .25, SNAP))}>{text(24, 72, name, 21, HOOD, 700, ls=-0.4)}</g></g>')
    for j, line in enumerate(wrap(desc, 14, cw - 48 if cw == CW else cw * .62)[:2]):
        b += f'<g{st(a("fadeUp", .6, d + .35 + j * .06, OUT_))}>{text(24, 98 + j * 20, line, 14, MUTED)}</g>'
    dx = cw - 24 - tw(lang, 12) - 14
    if tag == "NOW":  # 지금 작업 중: 점에서 파동
        b += (f'<circle cx="{dx:.0f}" cy="32" r="4.5" fill="none" stroke="{col}" stroke-width="1.5" class="fb"'
              f'{st(a("ring", 1.8, d + 1, "ease-out", True))}/>')
    b += (f'<g class="fb"{st(a("pop", .5, d + .3, SNAP2))}><circle cx="{dx:.0f}" cy="32" r="4.5" fill="{col}"/></g>'
          + f'<g{st(a("fadeIn", .4, d + .35, "ease-out"))}>{text(cw - 24, 36, lang or "—", 12, MUTED, 500, MONO, "end")}</g>')
    if stars:
        b += (f'<g{st(a("fadeIn", .4, d + .5, "ease-out"))}>{text(cw - 38, CH - 20, str(stars), 12, LIME, 500, MONO, "end")}</g>'
              f'<g class="fb"{st(a("drop", .6, d + .5, "ease-out"), a("twinkle", 5, d + 2 + i * .4, "ease-in-out", True))}>'
              f'{text(cw - 24, CH - 20, "★", 13, LIME, 500, SANS, "end")}</g>')
    b += (f'<clipPath id="c"><rect width="{cw}" height="{CH}" rx="12"/></clipPath>'
          f'<g clip-path="url(#c)"><rect x="-140" y="-20" width="70" height="{CH + 40}" fill="{HOOD}" opacity=".06"'
          f'{st(a("shine", 9, 3 + i * .7, "ease-in-out", True))}/></g>')
    body = f'<g class="fb"{st(a("cardIn", .7, d, SNAP))}>{b}</g>'
    return svg(CH, body, name, w=cw)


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


def build_activity(total, weeks):
    longest, now, best = streaks(weeks)
    h = 296
    css = ""
    b = label(0, 20, "04", "활동", uid="lb4")
    stats = [(f"{total:,}", "지난 1년 기여"), (f"{now}일", "현재 연속"), (f"{longest}일", "최장 연속"),
             (f"{best[1]}", "하루 최다" + (f" · {best[0][5:].replace('-', '.')}" if best[0] else ""))]
    for i, (v, k) in enumerate(stats):
        x = i * W / 4
        o, c = odometer(x, 86, v, 38, LIME if i == 0 else HOOD, .25 + i * .12, f"od{i}")
        b += o + f'<g{st(a("fadeUp", .5, .5 + i * .12, OUT_))}>{text(x, 112, k, 12, MUTED, 500)}</g>'
        css += c
    step = W / max(len(weeks[-53:]), 1)
    cell = round(step - 3, 1)
    gy = 150
    days = [c for w in weeks for c in w]
    mx = max([n for _, n in days] or [1]) or 1
    lastm, best_xy = None, None
    for wi, w in enumerate(weeks[-53:]):
        for d, n in w:
            wd = (dt.date.fromisoformat(d).weekday() + 1) % 7
            lvl = 0 if n == 0 else 1 + min(3, int(3.999 * math.log1p(n) / math.log1p(mx)))
            x, y = wi * step, gy + wd * step
            if d == best[0]:
                best_xy = (x, y)
            dl = .5 + wi * .016 + wd * .025  # 대각선으로 퍼지는 물결
            b += (f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="{RAMP[lvl]}" class="fb"'
                  f'{st(a("pop", .45, dl, SNAP2))}/>')
        m = dt.date.fromisoformat(w[0][0]).month
        if m != lastm and wi < 51:
            b += f'<g{st(a("fadeIn", .4, .5 + wi * .016, "ease-out"))}>{text(round(wi * step, 1), gy - 10, f"{m}월", 11, DIM, 500, MONO)}</g>'
            lastm = m
    if best_xy:  # 가장 많이 한 날: 계속 파동
        b += (f'<rect x="{best_xy[0]:.1f}" y="{best_xy[1]:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="none" '
              f'stroke="{LIME}" stroke-width="1.5" class="fb"{st(a("ring", 2.2, 2.4, "ease-out", True))}/>')
    # 훑고 지나가는 스캔 라인
    css += ("@keyframes scan{0%{opacity:0;transform:translateX(0)}3%{opacity:.55}30%{opacity:.55;"
            f"transform:translateX({W}px)}}33%,100%{{opacity:0;transform:translateX({W}px)}}}}")
    b += (f'<rect x="-3" y="{gy - 4}" width="3" height="{7 * step + 6:.0f}" rx="1.5" fill="{LIME}" opacity="0"'
          f'{st(a("scan", 8, 3.2, "cubic-bezier(.45,0,.55,1)", True))}/>')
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
    b = label(0, 20, "05", "언어", uid="lb5")
    x, ex = 0.0, iter(EXTRA)
    cols = [LANG_COLORS.get(n) or next(ex, DIM) for n, _ in top]
    for k, ((n, v), c) in enumerate(zip(top, cols)):
        wdt = (W - 2 * (len(top) - 1)) * v / tot
        b += (f'<rect x="{x:.1f}" y="40" width="{max(wdt, 2):.1f}" height="10" fill="{c}" class="fl"'
              f'{st(a("growX", .7, .3 + k * .13, SNAP))}/>')
        x += wdt + 2
    lx = 0
    for k, ((n, v), c) in enumerate(zip(top, cols)):
        pct = f"{100 * v / tot:.1f}%"
        b += (f'<g{st(a("fadeUp", .5, .5 + k * .08, SNAP))}>'
              f'<rect x="{lx:.0f}" y="72" width="8" height="8" fill="{c}"/>' + text(f"{lx + 14:.0f}", 80, n, 13, HOOD, 600)
              + text(f"{lx + 22 + tw(n, 13) * 1.05:.0f}", 80, pct, 12, MUTED, 400, MONO) + "</g>")
        lx += 22 + tw(n, 13) * 1.05 + tw(pct, 12) + 26
    return svg(h, b, "언어 비율: " + ", ".join(f"{n} {100 * v / tot:.0f}%" for n, v in top), panel=True)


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

<br/>

<img src="field/roles.svg" width="100%" alt="{roles_alt}"/>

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
    info = {r["name"]: r for r in repos if isinstance(r, dict) and not r.get("fork") and r["name"] != USER
            and r["name"] not in HIDE}
    known = [n for n, *_ in SHOW]
    names = known + [n for n in info if n not in known]
    meta = {n: (d, lang) for n, d, lang in SHOW}
    rows = [(n, meta.get(n, (info.get(n, {}).get("description") or "", ""))[0],
             info.get(n, {}).get("language") or meta.get(n, ("", ""))[1], info.get(n, {}).get("stargazers_count", 0),
             n in info) for n in names]
    top_star = max(rows, key=lambda r: r[3])[0] if rows and max(r[3] for r in rows) > 0 else None
    OUT.mkdir(exist_ok=True)
    total, weeks = contributions_public() or contributions()
    files = {"header.svg": build_header(), "roles.svg": build_roles(), "skills.svg": build_skills(),
             "title-repos.svg": build_title("03", "저장소"),
             "zip-logo.svg": build_zip_logo("original"),  # 단독 배포용 (다른 README에서 링크로 바로 씀)
             **{f"zip-logo-{t}.svg": build_zip_logo(t) for t in ("green", "dark", "light", "auto")},
             "activity.svg": build_activity(total, weeks), "langs.svg": build_langs(languages([n for n in names if n in info]))}
    for i, (n, d, lang, st_, public) in enumerate(rows, 1):
        tag = "SOON" if not public else "NOW" if n == "Bidulgi-Engine" else ("POPULAR" if n == top_star else "")
        wide = len(rows) % 2 == 1 and i == len(rows)
        files[f"repo-{n}.svg"] = build_card(i, n, d, lang, st_, tag, HW if wide else CW)
    for old in OUT.glob("repo-*.svg"):
        if old.name not in files:
            old.unlink()
    for f, s in files.items():
        (OUT / f).write_text(s, encoding="utf-8")
    (ROOT / "README.md").write_text(build_readme([(n, d) for n, d, *_ in rows]), encoding="utf-8")
    print("생성 완료:", ", ".join(files), "+ README.md · 기여", total)


if __name__ == "__main__":
    main()
