import functools
import math
from pathlib import Path

import uharfbuzz as hb

OUT = Path(__file__).parent / "assets"
FONTS = Path("/usr/share/fonts/opentype/inter")
INK = "#111113"
PAPER = "#ffffff"
TURQUOISE = "#2fd3c1"
PANEL = "#1b1c20"


@functools.lru_cache
def font(weight):
    return hb.Font(hb.Face(hb.Blob.from_file_path(str(FONTS / f"InterDisplay-{weight}.otf"))))


def shape(text, weight):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font(weight), buf)
    if any(i.codepoint == 0 for i in buf.glyph_infos):
        raise ValueError(f"missing glyph in {text!r}")
    return buf


def width(text, size, weight="Medium"):
    buf = shape(text, weight)
    return sum(p.x_advance for p in buf.glyph_positions) * size / font(weight).face.upem


def t(x, y, text, size, fill=INK, weight="Medium", anchor="start", extra=""):
    buf = shape(text, weight)
    k = size / font(weight).face.upem
    w = width(text, size, weight)
    pen = x - {"start": 0, "middle": w / 2, "end": w}[anchor]
    d = []
    f = lambda v: f"{v:.1f}"
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        ox, oy = pen + pos.x_offset * k, y - pos.y_offset * k
        segs = []
        p = lambda a, b: f"{f(ox + a * k)} {f(oy - b * k)}"
        funcs = hb.DrawFuncs()
        funcs.set_move_to_func(lambda a, b, _: segs.append("M" + p(a, b)))
        funcs.set_line_to_func(lambda a, b, _: segs.append("L" + p(a, b)))
        funcs.set_cubic_to_func(lambda a, b, c, e, g, h, _: segs.append(f"C{p(a, b)} {p(c, e)} {p(g, h)}"))
        funcs.set_quadratic_to_func(lambda a, b, c, e, _: segs.append(f"Q{p(a, b)} {p(c, e)}"))
        funcs.set_close_path_func(lambda _: segs.append("Z"))
        font(weight).draw_glyph(info.codepoint, funcs)
        d.append("".join(segs))
        pen += pos.x_advance * k
    return f'<path d="{"".join(d)}" fill="{fill}" {extra}/>'


def r(x, y, w, h, rx, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>'


def c(x, y, rad, fill, extra=""):
    return f'<circle cx="{x}" cy="{y}" r="{rad}" fill="{fill}" {extra}/>'


def g(body, extra=""):
    return f"<g {extra}>{body}</g>"


def line(d, stroke, w=2, extra=""):
    return f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'


def check(x, y, color, extra=""):
    return line(f"M{x - 4} {y}l3 3.5 6-7", color, 2.2, extra)


def svg(name, w, h, label, css, body):
    base = "*:not([transform]){transform-box:fill-box}@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
        f"<title>{label}</title><style>{css}{base}</style>"
        f'<clipPath id="card"><rect width="{w}" height="{h}" rx="14"/></clipPath><g clip-path="url(#card)">{body}</g></svg>'
    )


def card(name, title, lines, action, bg, scene, css, w=408, sh=212):
    fh = 46 + 19 * len(lines) + 12
    h = sh + fh
    body = r(0, 0, w, sh, 0, bg) + scene + r(0, sh, w, fh, 0, PANEL)
    body += t(18, sh + 31, title, 18, PAPER, "SemiBold")
    body += t(w - 34, sh + 30, action, 13, TURQUOISE, "Medium", "end")
    body += line(f"M{w - 27} {sh + 30}l7-7m-6 0h6v6", TURQUOISE, 1.6)
    for i, s in enumerate(lines):
        if width(s, 14, "Regular") > w - 36:
            raise ValueError(f"caption too wide: {s}")
        body += t(18, sh + 54 + i * 19, s, 14, "#b4b6bd", "Regular")
    svg(name, w, h, f"{title}. {' '.join(lines)}", css, body)


def header():
    cx, cy, R = 690, 130, 158
    art = ""
    for i, rad in enumerate((R, R - 14)):
        art += c(cx, cy, rad, "none", f'stroke="{TURQUOISE}" stroke-width="{3 - i}" pathLength="1" class="d" style="animation-delay:{i * .2}s"')
    for axis in (0, 90):
        for off in (-36, 0, 36):
            s = math.sqrt((R - 14) ** 2 - off ** 2)
            bend = off * 1.55
            art += line(f"M{cx - s:.1f} {cy + off}Q{cx} {cy + bend:.1f} {cx + s:.1f} {cy + off}", TURQUOISE, 3,
                        f'pathLength="1" class="d" transform="rotate({axis} {cx} {cy})" style="animation-delay:{.5 + abs(off) / 100 + axis / 300:.2f}s"')
    rays = ""
    for i in range(36):
        a = math.tau * i / 36
        x1, y1 = cx + math.cos(a) * (R + 12), cy + math.sin(a) * (R + 12)
        x2, y2 = cx + math.cos(a) * (R + 44), cy + math.sin(a) * (R + 44)
        rays += line(f"M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}", TURQUOISE, 3, f'class="ray" style="animation-delay:{i * .11:.2f}s"')
    css = (".d{stroke-dasharray:1;animation:d 2s cubic-bezier(.6,0,.2,1) backwards}@keyframes d{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
           ".ray{opacity:.3;animation:ray 4s linear infinite}@keyframes ray{0%{opacity:1}45%,100%{opacity:.18}}"
           ".u{animation:u .8s cubic-bezier(.2,.7,.2,1) backwards}@keyframes u{from{transform:translateY(14px);opacity:0}to{transform:none;opacity:1}}")
    body = r(0, 0, 832, 260, 0, PANEL) + art + rays
    body += g(t(40, 112, "Abzal Serikbay", 54, PAPER, "SemiBold"), 'class="u"')
    body += g(t(40, 154, "Mobile engineer at Bank CenterCredit, Almaty", 20, "#d5d6da", "Regular"), 'class="u" style="animation-delay:.15s"')
    body += g(t(40, 184, "Flutter, Kotlin, Swift and Go", 20, TURQUOISE, "Regular"), 'class="u" style="animation-delay:.3s"')
    svg("header", 832, 260, "Abzal Serikbay, mobile engineer at Bank CenterCredit, Almaty. Flutter, Kotlin, Swift and Go", css, body)


def link(name, label):
    body = r(0, 0, 200, 48, 0, PANEL) + t(18, 30, label, 16, PAPER, "Medium") + line("M170 29l9-9m-8 0h8v8", TURQUOISE, 2)
    svg(f"link-{name}", 200, 48, label, "", body)


def usta():
    s = t(36, 96, "You give the tasks.", 38, INK, "SemiBold") + t(36, 142, "Agents do them.", 38, INK, "SemiBold")
    s += t(36, 184, "Usta calls you when it needs you.", 18, INK, "Medium")
    x = 440
    win = r(x, 36, 420, 300, 14, INK) + "".join(c(x + 20 + i * 14, 56, 4, "#3a3a40") for i in range(3))
    for i, (task, doing) in enumerate([("Fix the crash on login", "Checked on a live phone"),
                                      ("Write tests for payments", "Running them now"),
                                      ("Prepare the release notes", "Reading the commits")]):
        y = 78 + i * 62
        win += r(x + 16, y, 360, 52, 9, "#1e1e22")
        win += c(x + 38, y + 26, 9, "none", 'stroke="#55565e" stroke-width="2"')
        win += g(c(x + 38, y + 26, 10, TURQUOISE) + check(x + 37.5, y + 26.5, INK), f'class="ok o{i}"')
        win += t(x + 60, y + 23, task, 15, PAPER, "Medium") + t(x + 60, y + 41, doing, 12.5, "#a3a5ad", "Regular")
        win += r(x + 292, y + 24, 64, 4, 2, "#3a3a40") + r(x + 292, y + 24, 64, 4, 2, TURQUOISE, f'class="bar b{i}"')
    call = r(196, 218, 250, 48, 24, PAPER) + c(222, 242, 6, "#ff6b4a", 'class="dot"') + t(240, 247.5, "Ready to merge. Take a look?", 14.5, INK, "Medium")
    s += win + g(call, 'class="call"')
    css = ".bar{transform-origin:left;animation:9s linear infinite}.ok{transform-origin:center;animation:9s cubic-bezier(.2,.8,.2,1) infinite}"
    for i, (a, b) in enumerate([(3, 22), (14, 40), (26, 58)]):
        css += (f".b{i}{{animation-name:b{i}}}@keyframes b{i}{{0%,{a}%{{transform:scaleX(0)}}{b}%,95%{{transform:scaleX(1)}}100%{{transform:scaleX(0)}}}}"
                f".o{i}{{animation-name:o{i}}}@keyframes o{i}{{0%,{b}%{{transform:scale(0)}}{b + 4}%,95%{{transform:scale(1)}}100%{{transform:scale(0)}}}}")
    css += (".call{animation:call 9s cubic-bezier(.2,.8,.2,1) infinite}@keyframes call{0%,64%{transform:translateY(20px);opacity:0}69%,95%{transform:none;opacity:1}100%{transform:none;opacity:0}}"
            ".dot{animation:dot 1.5s ease-in-out infinite}@keyframes dot{50%{opacity:.3}}")
    card("usta", "Usta", ["A Mac app around your own Claude Code: every agent and project in one window, in plain words. Built in Rust."],
         "View on GitHub", TURQUOISE, s, css, 832, 292)


def irbisa():
    s = t(24, 44, "3,500+ interview questions", 22, "#16263d", "SemiBold")
    data = [("Flutter", 986), ("Android", 835), ("iOS", 685), ("Go", 551), ("React", 486)]
    for i, (n, v) in enumerate(data):
        y, w = 64 + i * 27, v / 986 * 236
        s += t(24, y + 14.5, n, 14, "#16263d", "Medium")
        s += r(90, y, round(w, 1), 20, 5, "#1f5eff" if i == 0 else "#16263d", f'class="b" style="animation-delay:{i * .12:.2f}s"')
        s += g(t(round(98 + w, 1), y + 14.5, str(v), 14, "#16263d", "SemiBold"), f'class="n" style="animation-delay:{i * .12:.2f}s"')
    css = (".b{transform-origin:left;animation:b 8s cubic-bezier(.2,.7,.1,1) infinite both}@keyframes b{0%{transform:scaleX(0)}16%,92%{transform:scaleX(1)}100%{transform:scaleX(0)}}"
           ".n{animation:n 8s linear infinite both}@keyframes n{0%,12%{opacity:0}17%,91%{opacity:1}95%,100%{opacity:0}}")
    card("irbisa", "Irbisa", ["Interview prep for mobile, Go and React", "developers, from junior to senior"], "irbisa.com", "#d3e2f7", s, css)


def steerpost():
    s, css = "", ""
    names = ["LinkedIn", "Telegram", "Discord", "Mastodon", "Bluesky"]
    for i, n in enumerate(names):
        y = 32 + i * 37
        s += line(f"M206 106C250 106 246 {y} 286 {y}", "#7d2410", 2, 'opacity=".35"')
        s += line(f"M206 106C250 106 246 {y} 286 {y}", PAPER, 2.5, f'pathLength="1" class="w" style="animation-delay:{i * .1:.1f}s"')
        s += r(286, y - 14, 98, 28, 14, "#7d2410", 'opacity=".28"')
        s += g(r(286, y - 14, 98, 28, 14, PAPER), f'class="p" style="animation-delay:{i * .1:.1f}s"')
        s += t(335, y + 5, n, 14, INK, "Medium", "middle")
    s += r(24, 34, 182, 144, 12, PAPER) + t(40, 62, "Draft by an agent", 14, INK, "SemiBold")
    for i, w in enumerate((150, 138, 96)):
        s += r(40, 78 + i * 14, w, 6, 3, "#e3ddd9")
    s += g(r(40, 130, 150, 34, 8, INK) + t(115, 152, "Approve", 14, PAPER, "SemiBold", "middle"), 'class="btn"')
    s += g(r(40, 130, 150, 34, 8, "#137a4b") + t(122, 152, "Approved", 14, PAPER, "SemiBold", "middle") + check(78, 147, PAPER), 'class="done"')
    css = (".btn{transform-origin:center;animation:btn 7s ease-in-out infinite}@keyframes btn{0%,24%,32%,100%{transform:scale(1)}28%{transform:scale(.94)}}"
           ".done{animation:done 7s linear infinite}@keyframes done{0%,29%{opacity:0}31%,94%{opacity:1}98%,100%{opacity:0}}"
           ".w{stroke-dasharray:1;animation:w 7s ease-out infinite both}@keyframes w{0%,32%{stroke-dashoffset:1;opacity:1}44%,86%{stroke-dashoffset:0;opacity:1}92%,100%{stroke-dashoffset:0;opacity:0}}"
           ".p{animation:p 7s linear infinite both}@keyframes p{0%,42%{opacity:0}46%,86%{opacity:1}92%,100%{opacity:0}}")
    card("steerpost", "Steerpost", ["The human steers, the agent posts. Self-hosted", "publishing with an MCP server, in Go"], "View on GitHub", "#ff7a59", s, css)


def vanguard():
    circ = 2 * math.pi * 52
    s = c(96, 106, 52, "none", 'stroke="#7c66ff" stroke-width="12"')
    s += f'<circle cx="96" cy="106" r="52" fill="none" stroke="#d9ff5a" stroke-width="12" stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ * .36:.1f}" transform="rotate(-90 96 106)" class="ring"/>'
    s += t(96, 111, "Context", 16, PAPER, "SemiBold", "middle")
    for i, n in enumerate(["Explore", "Build", "Review", "Test"]):
        y = 22 + i * 43
        s += r(184, y, 200, 36, 9, "#3b22b8") + c(202, y + 18, 5, "#d9ff5a", f'class="dot" style="animation-delay:{-i * .5}s"')
        s += t(217, y + 23, n, 14, PAPER, "Medium")
        for j in range(14):
            hgt = 6 + 16 * abs(math.sin(i * 1.7 + j * .9))
            s += r(284 + j * 6.4, round(y + 18 - hgt / 2, 1), 3, round(hgt, 1), 1.5, "#d9ff5a", f'class="v" style="animation-delay:{-(j * .13 + i * .4):.2f}s"')
    css = (f".ring{{animation:ring 9s ease-in-out infinite}}@keyframes ring{{0%{{stroke-dashoffset:{circ * .94:.1f}}}80%,92%{{stroke-dashoffset:{circ * .22:.1f}}}100%{{stroke-dashoffset:{circ * .94:.1f}}}}}"
           ".v{transform-origin:center;animation:v 1.3s ease-in-out infinite alternate}@keyframes v{from{transform:scaleY(.25)}to{transform:scaleY(1)}}"
           ".dot{animation:dot 2s ease-in-out infinite}@keyframes dot{50%{opacity:.25}}")
    card("vanguard", "Vanguard", ["Command center for Claude Code: your subagent", "squad, limits and context in a live pane"], "View on GitHub", "#5638f0", s, css)


def president():
    cx, cy, R = 300, 106, 84
    s = c(cx, cy, R, "#123f8f") + c(cx, cy, R, "none", 'stroke="#ffd166" stroke-width="2"')
    for lat in (-50, -25, 0, 25, 50):
        y, h = cy + R * math.sin(math.radians(lat)), R * math.cos(math.radians(lat))
        s += line(f"M{cx - h:.1f} {y:.1f}H{cx + h:.1f}", "#ffd166", 1.2, 'opacity=".55"')
    for i in range(6):
        k = math.sin(math.radians(-75 + i * 30))
        s += g(f'<path d="M0 {-R}A{R} {R} 0 0 1 0 {R}" fill="none" stroke="#ffd166" stroke-width="1.6" vector-effect="non-scaling-stroke" transform="scale({k:.3f} 1)" class="m" style="animation-delay:{-(i + .5) * 2}s"/>', f'transform="translate({cx} {cy})"')
    s += t(24, 62, "48 months", 30, PAPER, "SemiBold") + t(24, 88, "until the election", 17, "#cfdcf5", "Medium")
    for i in range(48):
        x, y = 24 + (i % 12) * 14, 112 + (i // 12) * 18
        s += r(x, y, 10, 13, 2.5, "#2a5bb5") + r(x, y, 10, 13, 2.5, "#ffd166", f'class="q" style="animation-delay:{i * .2:.1f}s"')
    css = (".m{transform-box:view-box!important;transform-origin:0 0;animation:m 12s cubic-bezier(.37,0,.63,1) infinite}@keyframes m{from{transform:scaleX(-1)}to{transform:scaleX(1)}}"
           ".q{animation:q 13s linear infinite both}@keyframes q{0%{opacity:0}2%,22%{opacity:1}24%,100%{opacity:1}}")
    css = css.replace("2%,22%{opacity:1}24%,100%{opacity:1}", "1.5%,24%{opacity:1}26%,100%{opacity:0}")
    card("president", "President Simulator", ["Turn-based strategy on a live 3D globe: budget,", "diplomacy, laws and army. Unity, 580+ tests"], "View on GitHub", "#0b2a66", s, css)


def ondevice():
    s = r(28, 18, 138, 230, 20, INK) + r(36, 26, 122, 220, 13, "#26262b")
    rows = [("Coffee", "1,840", "Food", "1k to 5k"), ("Taxi", "2,350", "Transport", "1k to 5k"), ("Pharmacy", "7,120", "Health", "5k to 10k")]
    s += t(48, 54, "On the phone", 13, PAPER, "SemiBold")
    s += r(238, 26, 146, 160, 14, PAPER) + t(254, 54, "In the cloud", 13, INK, "SemiBold")
    for i, (a, b, d, e) in enumerate(rows):
        y = 68 + i * 40
        s += t(48, y + 13, a, 12.5, "#c5c7ce", "Regular") + t(48, y + 29, b, 14, "#c7f464", "SemiBold")
        s += line(f"M174 {y + 18}H228", INK, 2, 'stroke-dasharray="1 7"') + c(178, y + 18, 5, INK, f'class="k" style="animation-delay:{i * .5}s"')
        s += g(t(254, y + 13, d, 12.5, "#55565e", "Regular") + t(254, y + 29, e, 14, INK, "SemiBold"), f'class="z" style="animation-delay:{i * .5}s"')
    css = (".k{animation:k 7s ease-in-out infinite both}@keyframes k{0%,8%{transform:none;opacity:0}11%{opacity:1}22%{transform:translateX(46px);opacity:1}25%,100%{transform:translateX(46px);opacity:0}}"
           ".z{animation:z 7s ease-out infinite both}@keyframes z{0%,22%{opacity:0;transform:translateX(-8px)}28%,80%{opacity:1;transform:none}86%,100%{opacity:0;transform:none}}")
    card("ondevice", "Keep Inference on Device", ["Research: does hiding transaction details", "before the cloud protect bank customers?"], "View on GitHub", "#c7f464", s, css)


def tripsplit():
    pts = [(222, 52), (352, 52), (222, 160), (352, 160)]
    s = ""
    for i in range(4):
        for j in range(i + 1, 4):
            (a, b), (e, f) = pts[i], pts[j]
            s += line(f"M{a} {b}L{e} {f}", "#8a6200", 2, 'class="old" opacity="0"')
    for n, (i, j) in enumerate([(1, 0), (2, 0), (3, 2)]):
        (a, b), (e, f) = pts[i], pts[j]
        s += line(f"M{a} {b}L{e} {f}", INK, 4, f'pathLength="1" class="new" style="animation-delay:{n * .15}s"')
    for (x, y), n, col in zip(pts, "AMDS", ["#1f5eff", "#e5484d", "#137a4b", "#5638f0"]):
        s += c(x, y, 25, PAPER) + c(x, y, 21, col) + t(x, y + 6.5, n, 18, PAPER, "SemiBold", "middle")
    s += g(t(24, 104, "6 debts", 32, INK, "SemiBold") + t(24, 130, "after the trip", 17, INK, "Medium"), 'class="old" opacity="0"')
    s += g(t(24, 104, "3 transfers", 28, INK, "SemiBold") + t(24, 130, "to settle up", 17, INK, "Medium"), 'class="fin"')
    css = (".old{animation:old 7s ease-in-out infinite}@keyframes old{0%,34%{opacity:1}42%,94%{opacity:0}100%{opacity:1}}"
           ".fin{animation:fin 7s ease-in-out infinite}@keyframes fin{0%,40%{opacity:0}48%,88%{opacity:1}94%,100%{opacity:0}}"
           ".new{stroke-dasharray:1;animation:new 7s ease-out infinite both}@keyframes new{0%,38%{stroke-dashoffset:1;opacity:0}39%{stroke-dashoffset:1;opacity:1}52%,86%{stroke-dashoffset:0;opacity:1}91%,100%{stroke-dashoffset:0;opacity:0}}")
    card("tripsplit", "TripSplit", ["Android app that settles trip expenses with the", "fewest payments. Kotlin, Jetpack Compose"], "View on GitHub", "#ffc53d", s, css)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    header()
    for n, l in [("irbisa", "irbisa.com"), ("linkedin", "LinkedIn"), ("medium", "Medium"), ("email", "Email")]:
        link(n, l)
    for f in (usta, irbisa, steerpost, vanguard, president, ondevice, tripsplit):
        f()
