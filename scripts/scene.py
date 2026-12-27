"""Assembles the control room as one self-contained SVG: rendered layers plus live screens.

Standard library only. The layers in assets/layers come from the Blender scripts in render/.
"""
import base64
import random
from html import escape
from pathlib import Path

from svg import el, path, rect, text

W, H = 1200, 800
LAYERS = Path(__file__).resolve().parent.parent / "assets" / "layers"
IDLE_DAYS = 3
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Inter,Helvetica,Arial,sans-serif"

# sky: top, middle, horizon
SKIES = {
    "night": ("#03060f", "#0a1430", "#1b2a58"),
    "dawn": ("#2b3767", "#94799f", "#f3b791"),
    "day": ("#2c69ad", "#6aa3d6", "#c3dbea"),
    "dusk": ("#181a42", "#6c3a72", "#e27f5c"),
}


def period(hour):
    return "dawn" if 6 <= hour < 8 else "day" if 8 <= hour < 17 else "dusk" if 17 <= hour < 20 else "night"


def grad(id_, stops, vertical=True):
    s = "".join(el("stop", offset=o, stop_color=c, stop_opacity=op) for o, c, op in stops)
    return el("linearGradient", s, id=id_, x1=0, y1=0, x2=0 if vertical else 1, y2=1 if vertical else 0)


def glow(id_, color, alpha):
    return el("radialGradient", el("stop", offset=0, stop_color=color, stop_opacity=alpha)
              + el("stop", offset=1, stop_color=color, stop_opacity=0), id=id_)


# ---------- outside ----------

def image(name, x, y, w, h, **a):
    """Embed a rendered layer. GitHub shows README images in isolation, so nothing can be linked."""
    data = base64.b64encode((LAYERS / f"{name}.webp").read_bytes()).decode()
    return el("image", x=x, y=y, width=w, height=h, preserveAspectRatio="none", href=f"data:image/webp;base64,{data}", **a)


def outside(when, snow):
    rnd = random.Random(7)
    o = [rect(0, 0, W, 330, "url(#sky)")]
    if when == "night":
        for i in range(90):
            x, y = rnd.randint(4, W - 4), int(rnd.random() ** 1.4 * 200) + 12
            if x < 340 and 36 < y < 116:  # keep the title clear
                continue
            o.append(el("circle", cx=x, cy=y, r=rnd.choice([.5, .6, .8, 1.1]), fill="#fff", opacity=round(rnd.uniform(.25, .9), 2),
                        class_="tw" if i % 6 == 0 else None, style=f"animation-delay:-{i % 9 * .6:.1f}s" if i % 6 == 0 else None))
        o += [el("circle", cx=1050, cy=84, r=120, fill="url(#moon)"), el("circle", cx=1050, cy=84, r=17, fill="url(#moonface)"),
              el("g", path("M0 0L-70 -20", stroke="url(#trail)", stroke_width=1.6, stroke_linecap="round"), class_="shoot"),
              el("g", el("circle", r=1.1, fill="#fff") + el("circle", cx=-5, cy=.6, r=1.1, fill="#ff5468", class_="beacon"), class_="plane")]
    else:
        sx, sy = {"day": (1060, 60), "dawn": (110, 236), "dusk": (1120, 232)}[when]
        o += [el("circle", cx=sx, cy=sy, r=300, fill="url(#sun)"), el("circle", cx=sx, cy=sy, r=20, fill="#fffbe8", filter="url(#soft)")]
    o.append(image(f"view_{when}", 0, 0, W, H))
    if when != "night":
        birds = "".join(el("g", path("M-9 0Q-5 -6 0 0Q5 -6 9 0", stroke="#1c2745", stroke_width=2, stroke_linecap="round", class_="flap", style=f"animation-delay:-{i * .17:.2f}s"), transform=f"translate({-i * 17} {(i * 13) % 27}) scale({.55 - i * .05:.2f})") for i in range(5))
        o.append(el("g", birds, class_="flock"))
    if snow:
        for speed, n, size in (("snow", 60, 1.7), ("snow slow", 110, .9)):
            d = "".join(f"M{x} {y}h0M{x} {y - 640}h0" for x, y in ((rnd.randint(0, W), rnd.randint(0, 639)) for _ in range(n)))
            o.append(path(d, stroke="#fff", stroke_width=size * 2, stroke_linecap="round", opacity=.6, class_=speed))
    return "".join(o)


# ---------- screens ----------

def monitor(x, y, w, h, body, accent):
    return rect(x - 3, y - 3, w + 6, h + 6, "url(#panel)") + rect(x, y, w, 2, accent, opacity=.8) + body + rect(x - 3, y - 3, w + 6, h + 6, "url(#glass)")


NODES = {"API": (386, 262, "gateway"), "Kafka": (537, 262, "events"), "Temporal": (688, 262, "workflows"),
         "Redis": (460, 344, "cache"), "PostgreSQL": (614, 344, "storage")}
NW, NH = 126, 48
LINKS = [("API", "Kafka"), ("Kafka", "Temporal"), ("API", "Redis"), ("Kafka", "PostgreSQL"), ("Temporal", "PostgreSQL")]


def architecture(broken):
    x, y, w, h = 362, 212, 476, 216
    o = [el("circle", cx=x + 20, cy=y + 23, r=4.5, fill="#ff5468" if broken else "#38d9a9", class_="pulse"),
         text(x + 34, y + 28, f"{broken} is down" if broken else "All systems nominal", 16, "#ffc4cb" if broken else "#dbe4fb", font_weight=600)]
    tag = "SEV-1 · paging Milad" if broken else "production"
    tw = 14 + len(tag) * 7.6
    o += [rect(x + w - tw - 14, y + 12, tw, 22, "#ff5468" if broken else "#22304f", 11, class_="pulse" if broken else None),
          text(x + w - tw / 2 - 14, y + 27.5, tag, 13, "#fff" if broken else "#a9bbe6", text_anchor="middle")]
    for a, b in LINKS:
        ax, ay, bx, by = NODES[a][0], NODES[a][1], NODES[b][0], NODES[b][1]
        if ay == by:
            d = f"M{ax + NW} {ay + NH / 2}H{bx}"
        else:
            sx, ex = ax + NW / 2, bx + NW / 2
            d = f"M{sx} {ay + NH}C{sx} {ay + NH + 22} {ex} {by - 22} {ex} {by}"
        dead = broken in (a, b)
        o.append(path(d, stroke="#ff5468" if dead else "#2d4470", stroke_width=2, stroke_dasharray="3 6" if dead else None))
        if not dead:
            o.append(path(d, stroke="#5ee7ff", stroke_width=4, stroke_linecap="round", stroke_dasharray="0 24", class_="flow"))
    for name, (nx, ny, kind) in NODES.items():
        dead = name == broken
        o.append(el("g", rect(nx, ny, NW, NH, "#3a1220" if dead else "#16213c", 8, stroke="#ff5468" if dead else "#34497a", stroke_width=1.4)
                    + el("circle", cx=nx + 15, cy=ny + 19, r=3.5, fill="#ff5468" if dead else "#38d9a9", class_="pulse", style=f"animation-delay:-{nx % 7 * .25}s")
                    + text(nx + 26, ny + 23, name, 15, "#ffe1e5" if dead else "#eaf0ff", font_weight=600)
                    + text(nx + 26, ny + 39, "unreachable" if dead else kind, 12.5, "#ff9aa6" if dead else "#8da0cf"), class_="pulse" if dead else None))
    return monitor(x, y, w, h, "".join(o), "#ff5468" if broken else "#5ee7ff")


def metrics(accent):
    x, y = 112, 246
    o = [text(x + 18, y + 27, "Shipped so far", 14, "#8da0cf")]
    for i, (v, k) in enumerate([("5M+", "impressions a day"), ("25+", "microservices"), ("45→4", "min per campaign")]):
        yy = y + 60 + i * 44
        o += [text(x + 18, yy, v, 23, "#ffffff", font_weight=700), text(x + 98, yy - 1, k, 13, "#b4c2e6")]
        if i < 2:
            o.append(rect(x + 18, yy + 14, 190, 1, "#26355a"))
    return monitor(x, y, 226, 178, "".join(o), accent)


def activity(counts, accent):
    x, y = 862, 246
    o = [text(x + 18, y + 27, "Pushes, last 14 days", 14, "#8da0cf")]
    if counts is None:
        o.append(text(x + 18, y + 92, "waiting for GitHub", 15, "#b4c2e6"))
    else:
        top = max(counts + [1])
        o.append(text(x + 18, y + 62, sum(counts), 26, "#ffffff", font_weight=700))
        for i, c in enumerate(counts):
            h = max(3, round(c / top * 74))
            o.append(rect(x + 18 + i * 13.8, y + 160 - h, 9.5, h, "url(#bar)" if c else "#26355a", 2.5, class_="bar" if c else None, style=f"animation-delay:{i * .09 - 1:.2f}s" if c else None))
    return monitor(x, y, 226, 178, "".join(o), accent)


# ---------- the room (rendered in Blender, see render/) ----------

FRAMES = 5
DOG_BOX = (860, 432, 340, 368)
MAN_BOX = {"awake": (536, 396, 128, 144), "panic": (420, 360, 360, 260), "asleep": (440, 432, 320, 248)}


def loop(name, box, cls):
    """All rendered frames, stacked. frame_css shows one at a time."""
    return "".join(image(f"{name}{f}", *box, class_=f"fr fr{f} {cls}{f}") for f in range(FRAMES))


def frame_css(cls, seconds):
    order = list(range(FRAMES)) + list(range(FRAMES - 2, 0, -1))
    n, css = len(order), ""
    for f in range(FRAMES):
        marks = []
        for i in range(n + 1):
            on = i < n and order[i] == f
            marks.append(f"{i / n * 100:.3f}%{{opacity:{1 if on else 0}}}" if i < n else "")
        css += f"@keyframes {cls}{f}{{{''.join(marks)}100%{{opacity:{1 if order[0] == f else 0}}}}}.{cls}{f}{{animation:{cls}{f} {seconds}s step-end infinite}}"
    return css


CSS = f"""text{{font-family:{SANS}}}
.flow{{animation:f 1.5s linear infinite}}@keyframes f{{from{{stroke-dashoffset:24}}}}
.tw{{animation:p 4s ease-in-out infinite}}.pulse{{animation:p 1.8s ease-in-out infinite}}@keyframes p{{50%{{opacity:.62}}}}
.alarm{{animation:p 1.8s ease-in-out infinite}}
.wash{{animation:w 2.4s ease-in-out infinite}}@keyframes w{{50%{{opacity:.16}}}}
.drift{{animation:d 60s ease-in-out infinite}}@keyframes d{{50%{{transform:translateX(46px)}}}}
.steam{{animation:st 3.2s ease-in-out infinite}}@keyframes st{{0%{{opacity:0;transform:translateY(5px)}}45%{{opacity:.6}}100%{{opacity:0;transform:translateY(-9px)}}}}
.zzz{{animation:st 3.4s ease-in-out infinite}}
.bar{{transform-box:fill-box;transform-origin:bottom;animation:ba 7s ease-in-out infinite}}@keyframes ba{{0%{{transform:scaleY(.05)}}14%,90%{{transform:none}}100%{{transform:scaleY(.05)}}}}
.shoot{{opacity:0;animation:sh 9s ease-in infinite 1s}}@keyframes sh{{0%{{opacity:0;transform:translate(430px,24px)}}1.5%{{opacity:1}}7%{{opacity:0;transform:translate(660px,90px)}}100%{{opacity:0;transform:translate(660px,90px)}}}}
.plane{{animation:pl 48s linear infinite -14s}}@keyframes pl{{from{{transform:translate(-20px,142px)}}to{{transform:translate(1230px,34px)}}}}
.beacon{{animation:p 1s steps(2) infinite}}
.flock{{animation:fl 34s linear infinite -13s}}@keyframes fl{{from{{transform:translate(-40px,150px)}}to{{transform:translate(1340px,46px)}}}}
.flap{{animation:fp .7s ease-in-out infinite}}@keyframes fp{{50%{{transform:scaleY(-.35)}}}}
.snow{{animation:sn 21s linear infinite}}.slow{{animation-duration:46s}}@keyframes sn{{to{{transform:translateY(640px)}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.fr{{opacity:0}}.fr2{{opacity:1}}}}"""


def scene(now, counts, broken=None):
    idle = counts is not None and sum(counts[-IDLE_DAYS:]) == 0
    mood = "panic" if broken else "asleep" if idle or 1 <= now.hour < 8 else "awake"
    when = period(now.hour)
    sky = SKIES[when]
    light = "night" if when == "night" else "day" if when == "day" or mood != "awake" else "warm"
    if when in ("dawn", "dusk") and mood != "awake":
        light = "night"
    room = f"{mood}_{light}"
    accent = "#ff5468" if broken else "#5ee7ff"
    label = "Milad Mahmoodi, software engineer. " + {
        "panic": f"Incident: {broken} is down.", "asleep": "Asleep at the desk, systems healthy.", "awake": "At the desk, systems healthy."}[mood]
    defs = "".join([
        grad("sky", [(0, sky[0], 1), (.55, sky[1], 1), (1, sky[2], 1)]),
        glow("moon", "#c8d6ff", .35), glow("sun", "#ffe9bd", .8),
        el("radialGradient", el("stop", offset=0, stop_color="#fffdf2") + el("stop", offset=.8, stop_color="#e4e2d6") + el("stop", offset=1, stop_color="#c9c9c4"), id="moonface", cx=.4, cy=.4),
        el("linearGradient", el("stop", offset=0, stop_color="#fff") + el("stop", offset=1, stop_color="#fff", stop_opacity=0), id="trail", gradientUnits="userSpaceOnUse", x1=0, y1=0, x2=-70, y2=-20),
        grad("panel", [(0, "#101a31", 1), (1, "#0a1122", 1)]), grad("bar", [(0, "#5ee7ff", 1), (1, "#2f7fd6", 1)]),
        el("linearGradient", el("stop", offset=0, stop_color="#fff", stop_opacity=.07) + el("stop", offset=.45, stop_color="#fff", stop_opacity=.015) + el("stop", offset=.46, stop_color="#fff", stop_opacity=0), id="glass", x1=0, y1=0, x2=1, y2=1),
        grad("top", [(0, "#03050c", .55), (1, "#03050c", 0)]),
        el("radialGradient", el("stop", offset=.55, stop_color="#000", stop_opacity=0) + el("stop", offset=1, stop_color="#000", stop_opacity=.5), id="vignette", cx=.5, cy=.48, r=.75),
        el("filter", el("feGaussianBlur", stdDeviation=2), id="soft", x="-50%", y="-50%", width="200%", height="200%"),
        el("filter", el("feGaussianBlur", stdDeviation=1.6), id="steamy", x="-150%", y="-30%", width="400%", height="160%"),
        el("clipPath", rect(0, 0, W, H, "#000", 18), id="frame")])
    speed = {"awake": (1.3, 3.4), "panic": (.5, .9), "asleep": (4.6, 5.2)}[mood]
    dog_frames, man_frames = loop(f"{room}_dog", DOG_BOX, "dg"), loop(f"{room}_man", MAN_BOX[mood], "mn")
    steam = "".join(path(f"M{x} 602c-7-10 7-15 0-27c-5-8 4-13 0-20", stroke="#e8eefc", stroke_width=5, stroke_linecap="round", class_="steam", style=f"animation-delay:-{d}s", filter="url(#steamy)") for x, d in ((780, 0), (788, 1.6)))
    o = [rect(0, 0, W, H, "#05070d"), outside(when, now.month in (12, 1, 2)), rect(0, 0, W, 170, "url(#top)"),
         metrics(accent), activity(counts, accent), architecture(broken),
         image(f"{room}_base", 0, 0, W, H), man_frames, dog_frames]
    if mood != "asleep":
        o.append(steam)
    else:
        o += [text(672 + i * 19, 590 - i * 23, "z", 17 + i * 6, "#dbe5ff", font_weight=600, class_="zzz", style=f"animation-delay:{i * .7:.1f}s") for i in range(3)]
    if broken:
        o.append(rect(0, 0, W, H, "#ff1f3d", opacity=.05, class_="wash"))
    o += [rect(0, 0, W, H, "url(#vignette)"),
          text(44, 74, "Milad Mahmoodi", 34, "#ffffff", font_weight=700, letter_spacing="-.5"), text(45, 102, "Software Engineer", 18, "#e3eaff"),
          text(44, 770, f"Yerevan, {now:%H}:00", 15, "#b9c4e4")]
    style = CSS + frame_css("dg", speed[0]) + frame_css("mn", speed[1])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(label)}">'
            f"<title>{escape(label)}</title><style>{style}</style><defs>{defs}</defs>" + el("g", "".join(o), clip_path="url(#frame)") + "</svg>\n")


ICONS = {
    "Kill Redis": "M13 3L5 14h6l-1 8 8-11h-6z",
    "Flood Kafka": "M3 8c3-3 5 3 9 0s6 3 9 0M3 14c3-3 5 3 9 0s6 3 9 0M3 20c3-3 5 3 9 0s6 3 9 0",
    "Delete a Pod": "M12 3l8 4.5v9L12 21l-8-4.5v-9zM9 9.5l6 5.5M15 9.5l-6 5.5",
}


def button(label):
    w = round(58 + len(label) * 8.6)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="44" viewBox="0 0 {w} 44" role="img" aria-label="{label}">'
            + el("defs", grad("b", [(0, "#2b1a2a", 1), (1, "#190f1b", 1)]))
            + rect(1, 1, w - 2, 42, "url(#b)", 10, stroke="#ff5468", stroke_opacity=.7, stroke_width=1.4)
            + el("g", path(ICONS[label], stroke="#ff7a8a", stroke_width=2, stroke_linejoin="round", stroke_linecap="round"), transform="translate(14 10)")
            + text(46, 27.5, label, 15.5, "#ffe9ec", font_weight=600, font_family=SANS) + "</svg>\n")
