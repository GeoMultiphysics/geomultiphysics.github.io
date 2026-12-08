"""Draw the two mechanism animations of the Simulations page.

    python tools/make_mechanism.py

writes assets/img/mech-pfas.svg and assets/img/mech-rad.svg. Needs only Python.

Both are schematic drawings, not simulation output. Each is one SVG file that
animates itself with CSS, so a page shows it with a plain <img>. Layout of both:
a square picture on the left; on the right the steps of the story, one sentence
for the current step, and three bars.

To change a drawing, edit the numbers or the words below and run the script again.
Times are per cent of one loop (PERIOD seconds). The words must stay short: a
line of the right-hand column holds about 22 characters.

Visitors who ask for reduced motion get one still frame (the "still" values).
"""
import math
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FONT = "Lato, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"

INK, MUTED, RULE, TRACK = "#17222b", "#4f5b64", "#d9d2c3", "#e4dfd4"
WATER, WATER_EDGE, AIR_EDGE, FLOW = "#cfe6f3", "#7fb2d1", "#5d7d92", "#1b5f8c"
GRAIN, GRAIN_EDGE = "#a08a69", "#7b6a4f"
CLAY, CLAY_DOT = "#eadfca", "#b39f7c"
SOLUTE, PARENT, DAUGHTER, HEAT, GAMMA = "#4b4fa3", "#8b3d73", "#17626b", "#a34a15", "#4a5560"

W, H = 460, 300          # drawing size (the page scales it)
BOX = (10, 10, 280)      # x, y and side of the picture
COL = 304                # left edge of the right-hand column


def n(v):
    s = ("%.1f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class Sheet:
    """Collects the CSS. anim() returns a class name for one animated element."""

    def __init__(self, period):
        self.period, self.css, self.count = period, [], 0

    def anim(self, frames, still, ease="linear"):
        """frames: [(per cent, declarations)]; still: declarations of the still frame."""
        self.count += 1
        name = "a%d" % self.count
        frames = sorted(frames, key=lambda f: f[0])
        if frames[0][0] > 0:
            frames.insert(0, (0, frames[0][1]))
        if frames[-1][0] < 100:
            frames.append((100, frames[-1][1]))
        body = "".join("%s%%{%s}" % (n(p), d) for p, d in frames)
        self.css.append(".%s{%s;animation:%s %ss %s infinite}" % (name, still, name, n(self.period), ease))
        self.css.append("@keyframes %s{%s}" % (name, body))
        return name

    def fade(self, values, still, ease="linear"):
        """values: [(per cent, opacity)]."""
        return self.anim([(p, "opacity:%s" % n2(v)) for p, v in values], "opacity:%s" % n2(still), ease)

    def text(self):
        return "\n".join(self.css)


def n2(v):
    s = ("%.2f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def window(on, off, fade=1.5):
    """Opacity 1 between on and off (per cent of the loop), 0 elsewhere."""
    out = [(0, 0), (fade, 1)] if on <= 0 else [(0, 0), (on, 0), (on + fade, 1)]
    out += [(100 - fade, 1), (100, 0)] if off >= 100 else [(off, 1), (off + fade, 0), (100, 0)]
    return out


def move(x, y, rot=None, scale=None):
    s = "transform:translate(%spx,%spx)" % (n(x), n(y))
    if rot is not None:
        s += " rotate(%sdeg)" % n(rot)
    if scale is not None:
        s += " scale(%s)" % n2(scale)
    return s


def smooth(points, sub=3):
    """points: [(per cent, x, y, rotation, opacity)]. Adds points on a smooth curve."""
    out, last = [], len(points) - 1
    for i in range(last):
        p0, p1, p2, p3 = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, last)]
        out.append(p1)
        if (p1[1], p1[2]) == (p2[1], p2[2]) or p2[0] - p1[0] < 1.0:
            continue
        for j in range(1, sub):
            t = j / sub

            def cr(a, b, c, d):
                return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            out.append((p1[0] + (p2[0] - p1[0]) * t, cr(p0[1], p1[1], p2[1], p3[1]), cr(p0[2], p1[2], p2[2], p3[2]),
                        p1[3] + (p2[3] - p1[3]) * t, p1[4] + (p2[4] - p1[4]) * t))
    out.append(points[-1])
    return out


def at(points, pct):
    """State of a path at one time, for the still frame."""
    for a, b in zip(points, points[1:]):
        if a[0] <= pct <= b[0]:
            t = 0 if b[0] == a[0] else (pct - a[0]) / (b[0] - a[0])
            return tuple(a[k] + (b[k] - a[k]) * t for k in range(5))
    return points[-1]


def path_class(sheet, points, still_at):
    pts = smooth(points)
    frames = [(p, "%s;opacity:%s" % (move(x, y, r), n2(o))) for p, x, y, r, o in pts]
    _, x, y, r, o = at(pts, still_at)
    return sheet.anim(frames, "%s;opacity:%s" % (move(x, y, r), n2(o)))


def polar(r, deg):
    return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))


def label(x, y, s, size=13, weight=400, fill=INK, anchor="start", extra=""):
    return '<text x="%s" y="%s" font-size="%s" font-weight="%d" fill="%s" text-anchor="%s"%s>%s</text>' % (
        n(x), n(y), n(size), weight, fill, anchor, extra, s)


def column(sheet, colour, steps, bars_title, bars, still_step):
    """Right-hand column. steps: [(name, on, off, [lines])]; bars: [(icon, name, colour, values, still)]."""
    out = []
    dy = 24 if len(steps) <= 3 else 21
    for i, (name, on, off, lines) in enumerate(steps):
        y = 30 + i * dy
        vis = window(on, off)
        c_on = sheet.fade(vis, 1 if i == still_step else 0)
        c_off = sheet.fade([(p, 1 - v) for p, v in vis], 0 if i == still_step else 1)
        out.append('<g class="%s"><circle cx="%s" cy="%s" r="8.5" fill="none" stroke="#b3ab9b"/>%s%s</g>' % (
            c_off, COL + 9, n(y - 4.5), label(COL + 9, y - 0.8, str(i + 1), 10.5, 700, MUTED, "middle"),
            label(COL + 25, y, name, 13, 400, MUTED)))
        out.append('<g class="%s"><circle cx="%s" cy="%s" r="8.5" fill="%s"/>%s%s</g>' % (
            c_on, COL + 9, n(y - 4.5), colour, label(COL + 9, y - 0.8, str(i + 1), 10.5, 700, "#fff", "middle"),
            label(COL + 25, y, name, 13, 700, INK)))
        out.append('<g class="%s">%s</g>' % (c_on, "".join(label(COL, 122 + j * 17, s) for j, s in enumerate(lines))))
    out.append('<path d="M%s 181H%s" stroke="%s"/>' % (COL, W - 10, RULE))
    out.append(label(COL, 199, bars_title.upper(), 10.5, 700, MUTED, extra=' letter-spacing="1"'))
    for i, (icon, name, fill, values, still) in enumerate(bars):
        y = 219 + i * 27
        c = sheet.anim([(p, "transform:scaleX(%s)" % n2(v)) for p, v in values], "transform:scaleX(%s)" % n2(still), "ease-in-out")
        out.append('<g transform="translate(%s %s)">%s</g>' % (COL, n(y - 9.5), icon))
        out.append(label(COL + 16, y, name, 12))
        out.append('<g transform="translate(%s %s)"><rect width="146" height="7" rx="3.5" fill="%s"/>'
                   '<rect class="%s" width="146" height="7" rx="3.5" fill="%s"/></g>' % (COL, n(y + 6), TRACK, c, fill))
    return "\n".join(out)


def document(name, title, desc, sheet, defs, picture, col):
    x, y, side = BOX
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-labelledby="%s-t %s-d" font-family="%s">
<title id="%s-t">%s</title>
<desc id="%s-d">%s</desc>
<defs>
<clipPath id="box"><rect x="%d" y="%d" width="%d" height="%d" rx="10"/></clipPath>
%s
<style>
%s
.stream{stroke-dasharray:7 6;animation:drift 1.5s linear infinite}
@keyframes drift{to{stroke-dashoffset:-26}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>
</defs>
<g clip-path="url(#box)">
%s
</g>
<rect x="%d" y="%d" width="%d" height="%d" rx="10" fill="none" stroke="#cfc8ba"/>
%s
</svg>
""" % (W, H, 2 * W, 2 * H, name, name, FONT, name, title, name, desc, x, y, side, side, defs, sheet.text(),
       picture, x, y, side, side, col)


# --------------------------------------------------------------------------- PFAS
def pfas():
    sheet = Sheet(14)                 # seconds per loop
    RAIN_ON, RAIN_OFF = 22, 62        # the three steps: dry 0-22, rain 22-62, drainage 62-100
    SHRINK, REGROW = (24, 40), (66, 88)
    R_DRY, R_WET = 64, 32             # radius of the air pocket
    STILL = 45
    cx = cy = 150                     # centre of the pore
    ring = 112                        # distance of the six grains from the centre
    gr = 41                           # grain radius

    # one PFAS molecule: head at the origin, tail along -x
    molecule = ('<circle r="3.8" fill="%s"/><path d="M-3.8 0l-2.6-2.2-2.6 4.4-2.6-4.4-2.2 2.2" fill="none" stroke="%s" '
                'stroke-width="1.2" stroke-linejoin="round" stroke-linecap="round"/>' % (SOLUTE, SOLUTE))

    p = ['<rect x="10" y="10" width="280" height="280" fill="%s"/>' % WATER]
    p.append('<g transform="translate(%d %d)">' % (cx, cy))

    # water moving down around the air pocket while it rains
    flow = sheet.fade(window(RAIN_ON + 2, RAIN_OFF), 1, "ease-in-out")
    right = "M6-142V-98C8-80 22-62 36-48S56-20 56 0S44 38 30 54S8 82 6 98V128"
    left = "M-6-142V-98C-8-80-22-62-36-48S-56-20-56 0S-44 38-30 54S-8 82-6 98V128"
    p.append('<g class="%s" fill="none" stroke="%s" stroke-width="1.6" stroke-linecap="round" marker-end="url(#ah)">'
             '<path class="stream" d="%s"/><path class="stream" d="%s"/></g>' % (flow, FLOW, right, left))

    # air pocket
    size = [(0, 1), (SHRINK[0], 1), (SHRINK[1], R_WET / R_DRY), (REGROW[0], R_WET / R_DRY), (REGROW[1], 1), (100, 1)]
    air = sheet.anim([(q, "transform:scale(%s)" % n2(v)) for q, v in size], "transform:scale(%s)" % n2(R_WET / R_DRY), "ease-in-out")
    p.append('<circle class="%s" r="%d" fill="#fff" stroke="%s" stroke-width="1.6" vector-effect="non-scaling-stroke"/>' % (air, R_DRY, AIR_EDGE))
    p.append(label(0, -4, "air", 13, 400, MUTED, "middle"))

    # grains: six around the pore, four more in the corners
    spots = [polar(ring, a) for a in range(0, 360, 60)] + [polar(ring * math.sqrt(3), a) for a in (30, 150, 210, 330)]
    p.append('<g fill="%s" stroke="%s" stroke-width="1.3">%s</g>' % (
        GRAIN, GRAIN_EDGE, "".join('<circle cx="%s" cy="%s" r="%d"/>' % (n(x), n(y), gr) for x, y in spots)))
    p.append(label(-112, 4.5, "grain", 12, 400, "#33291b", "middle"))
    p.append(label(-112, -55, "water", 12, 400, FLOW, "middle"))

    # PFAS sorbed on grains (head on the grain, tail in the water) and two dissolved molecules
    for grain_at, face in [(0, 250), (180, 70), (240, 170), (60, -10), (300, 10), (120, 190)]:
        gx, gy = polar(ring, grain_at)
        sx, sy = polar(gr, face)
        p.append('<g transform="translate(%s %s) rotate(%d)">%s</g>' % (n(gx + sx), n(gy + sy), face + 180, molecule))
    for x, y, r in [(112, -66, 200), (118, 55, 40)]:
        p.append('<g transform="translate(%d %d) rotate(%d)">%s</g>' % (x, y, r, molecule))

    # PFAS that stays on the interface: lower half of the pocket
    hold = [(0, R_DRY), (SHRINK[0], R_DRY), (SHRINK[1], R_WET), (REGROW[0], R_WET), (REGROW[1], R_DRY), (100, R_DRY)]
    stay = sheet.anim([(q, "transform:translateX(%spx)" % n(v)) for q, v in hold], "transform:translateX(%spx)" % n(R_WET), "ease-in-out")
    for a in (15, 45, 75, 105, 135, 165):
        p.append('<g transform="rotate(%d)"><g class="%s">%s</g></g>' % (a, stay, molecule))

    # PFAS that the rain releases: it leaves through the throat below, and
    # PFAS from the soil above arrives through the throat on top
    for k, (a, throat) in enumerate([(-15, 44), (-45, 50), (-75, 56)]):
        for side in (1, -1):
            t_out = throat + (0 if side == 1 else 3)
            x0, y0 = polar(R_DRY, a)
            pts = [(0, x0, y0, a, 1), (SHRINK[0], x0, y0, a, 1)]
            x1, y1 = polar(68, a)
            pts.append((31, x1, y1, a + 12, 1))
            way = [polar(62, b) for b in range(a + 30, 50, 30)] + [polar(62, 47), (12, 70)]
            dist = [math.hypot(way[i][0] - (way[i - 1][0] if i else x1), way[i][1] - (way[i - 1][1] if i else y1)) for i in range(len(way))]
            total, run, turn = sum(dist) + 28, 0, a + 12
            for (wx, wy), d in zip(way, dist):
                run += d
                turn += 22
                pts.append((31 + (t_out - 31) * run / total, wx, wy, turn, 1))
            pts += [(t_out, 6, 97, turn + 20, 1), (t_out + 2.5, 4, 124, turn + 30, 1), (t_out + 4.5, 4, 150, turn + 40, 0)]
            t_in = t_out + 5.5
            back = a - 150
            pts += [(t_in, 5, -150, back, 0), (t_in + 2.5, 5, -126, back + 15, 1), (t_in + 6, 6, -97, back + 35, 1),
                    (t_in + 9, 11, -72, back + 55, 1)]
            arc = [polar(62, b) for b in range(-60, a, 30)] + [polar(66, a)]
            t, turn = t_in + 9, back + 55
            for i, (wx, wy) in enumerate(arc):
                t += 4
                turn += (a - turn) * (i + 1) / len(arc) if i == len(arc) - 1 else 25
                pts.append((t, wx, wy, turn, 1))
            x2, y2 = polar(66, a)
            pts += [(REGROW[1], x2, y2, a, 1), (REGROW[1] + 3, x0, y0, a, 1), (100, x0, y0, a, 1)]
            if side == -1:
                pts = [(q, -x, y, 180 - r, o) for q, x, y, r, o in pts]
            p.append('<g class="%s">%s</g>' % (path_class(sheet, pts, STILL), molecule))
    p.append("</g>")

    def icon(top, bottom, edge):
        return ('<rect width="11" height="11" rx="2.5" fill="%s"/><path d="M0 5.5h11v3a2.5 2.5 0 0 1-2.5 2.5h-6a2.5 2.5 0 0 1-2.5-2.5z" fill="%s"/>'
                '<rect width="11" height="11" rx="2.5" fill="none" stroke="%s" stroke-width=".8"/><circle cx="5.5" cy="5.5" r="2.3" fill="%s"/>'
                % (top, bottom, edge, SOLUTE))
    steps = [("Dry spell", 0, RAIN_ON, ["PFAS gathers where", "air meets water."]),
             ("Rain", RAIN_ON, RAIN_OFF, ["Water fills the pore.", "The interface shrinks", "and releases PFAS."]),
             ("Drainage", RAIN_OFF, 100, ["Air returns. The new", "interface holds PFAS", "again."])]
    bars = [(icon("#fff", WATER, AIR_EDGE), "Air–water interface", AIR_EDGE,
             [(0, .8), (SHRINK[0], .8), (SHRINK[1], .35), (REGROW[0], .35), (REGROW[1], .8), (100, .8)], .35),
            (icon(WATER, WATER, WATER_EDGE), "Dissolved in water", "#3f86b3",
             [(0, .15), (SHRINK[0], .15), (SHRINK[1], .6), (RAIN_OFF, .35), (REGROW[1], .15), (100, .15)], .55),
            (icon(GRAIN, GRAIN, GRAIN_EDGE), "Sorbed on grains", GRAIN_EDGE,
             [(0, .4), (SHRINK[0], .4), (SHRINK[1], .46), (RAIN_OFF, .43), (REGROW[1], .4), (100, .4)], .46)]
    defs = '<marker id="ah" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" fill="%s"/></marker>' % FLOW
    return document(
        "mech-pfas", "How rain releases PFAS from an unsaturated soil",
        "One pore between soil grains, in three steps. Dry spell: an air pocket fills most of the pore and PFAS molecules "
        "line the air–water interface; a few are sorbed on the grains or dissolved. Rain: water flows down through the pore, "
        "the air pocket shrinks, and the PFAS on the lost interface goes into the water and leaves through the throat below. "
        "Drainage: the air pocket grows again and PFAS arriving from above attaches to the new interface. Three bars show "
        "the PFAS at the interface falling during rain, the dissolved PFAS rising, and the sorbed PFAS changing little.",
        sheet, defs, "\n".join(p), column(sheet, SOLUTE, steps, "Where the PFAS is", bars, 1))


# --------------------------------------------------------------------------- radionuclides
def rad():
    sheet = Sheet(18)
    S1, S2, S3, S4 = 24, 48, 70, 93          # ends of the four steps; everything fades out after S4
    STILL = 66
    cx = cy = 150
    # angle, distance after migration, sorbed?, desorbs when warm?, time of decay (None: stays a parent)
    dots = [(8, 86, 0, 0, 27), (36, 54, 1, 0, None), (61, 78, 0, 0, 33), (88, 92, 0, 0, None),
            (112, 50, 1, 1, 30), (139, 80, 0, 0, None), (166, 70, 0, 0, 39), (190, 56, 1, 0, 36),
            (215, 88, 0, 0, None), (243, 74, 0, 0, 45), (268, 52, 1, 1, None), (292, 84, 0, 0, None),
            (318, 58, 1, 0, 42), (341, 72, 0, 0, None)]

    p = ['<rect x="10" y="10" width="280" height="280" fill="%s"/><rect x="10" y="10" width="280" height="280" fill="url(#stipple)"/>' % CLAY]
    p.append('<g transform="translate(%d %d)">' % (cx, cy))

    # decay heat warms the clay; gamma radiation leaves the source
    warm = sheet.fade([(0, 0), (S2, 0), (S2 + 4, .55), (S2 + 14, 1), (S4, 1), (S4 + 3, 0), (100, 0)], 1, "ease-in-out")
    p.append('<circle class="%s" r="132" fill="url(#heat)"/>' % warm)
    for first in (S2 + 2, S2 + 12):
        fr = []
        for start in (first, first + 20):
            fr += [(start, "transform:scale(1);opacity:0"), (start + 1, "transform:scale(1.2);opacity:1"),
                   (start + 6, "transform:scale(2.3);opacity:.8"), (start + 10, "transform:scale(3.1);opacity:0")]
        fr = [(0, "transform:scale(1);opacity:0")] + fr + [(100, "transform:scale(1);opacity:0")]
        still = "transform:scale(%s);opacity:.7" % ("1.7" if first == S2 + 2 else "2.5")
        p.append('<circle class="%s" r="42" fill="none" stroke="%s" stroke-width="2" stroke-dasharray="6 5" vector-effect="non-scaling-stroke"/>'
                 % (sheet.anim(fr, still), GAMMA))

    # nuclides: they leave the package, some sorb, some decay, the dissolved ones move on when the clay is warm
    rings = []
    for k, (a, r1, sorbed, desorbs, decay) in enumerate(dots):
        start = 2 + (k * 5) % 9
        x1, y1 = polar(r1, a)
        r2 = r1 + (0 if sorbed and not desorbs else 20 if sorbed else 32)
        x2, y2 = polar(min(r2, 110), a)
        arrive = start + 12
        fr = [(0, "%s;opacity:0" % move(0, 0)), (start, "%s;opacity:0" % move(0, 0)), (start + 1.5, "%s;opacity:1" % move(*polar(r1 * .2, a)))]
        for j in range(2, 7):                       # slows down as it spreads
            t = j / 6
            fr.append((start + 12 * t, "%s;opacity:1" % move(*polar(r1 * (1 - (1 - t) ** 2), a))))
        fr += [(S3 + (5 if sorbed else 2), "%s;opacity:1" % move(x1, y1)), (S3 + 18, "%s;opacity:1" % move(x2, y2)),
               (S4, "%s;opacity:1" % move(x2, y2)), (S4 + 3, "%s;opacity:0" % move(x2, y2)), (S4 + 4, "%s;opacity:0" % move(0, 0))]
        inner = '<circle r="5" fill="%s"/>' % PARENT
        if decay:
            d = sheet.fade([(0, 0), (decay, 0), (decay + .8, 1), (S4 + 4, 1), (S4 + 5, 0), (100, 0)], 1)
            inner += '<circle class="%s" r="5" fill="%s"/>' % (d, DAUGHTER)
            pulse = sheet.anim([(0, "transform:scale(1);opacity:0"), (decay, "transform:scale(1);opacity:0"),
                                (decay + .6, "transform:scale(1.4);opacity:1"), (decay + 4.5, "transform:scale(3.6);opacity:0"),
                                (100, "transform:scale(1);opacity:0")], "transform:scale(1);opacity:0")
            rings.append('<g transform="translate(%s %s)"><circle class="%s" r="6" fill="none" stroke="%s" stroke-width="1.6" vector-effect="non-scaling-stroke"/></g>'
                         % (n(x1), n(y1), pulse, HEAT))
        if sorbed:
            off = [(S3 + 1, 1), (S3 + 5, 0)] if desorbs else [(S4 + 4, 1)]
            s = sheet.fade([(0, 0), (arrive, 0), (arrive + 2, 1)] + off + [(100, 0)], 1)
            inner += '<circle class="%s" r="8" fill="none" stroke="%s" stroke-width="1.3" stroke-dasharray="2.4 2.4"/>' % (s, INK)
        p.append('<g class="%s">%s</g>' % (sheet.anim(fr, "%s;opacity:1" % move(x1, y1)), inner))
    p += rings

    # the waste package, drawn last so that the nuclides come out from under it
    p.append('<rect x="-27" y="-27" width="54" height="54" rx="9" fill="%s"/><rect x="-21" y="-21" width="42" height="42" rx="6" fill="none" stroke="#66737d"/>' % INK)
    p.append(label(0, 4, "waste", 11.5, 700, "#fff", "middle"))
    p.append("</g>")

    on = sheet.fade(window(S2 + 3, S4), 1)
    p.append('<g class="%s">%s%s</g>' % (on, label(281, 31, "decay heat", 12.5, 700, HEAT, "end"),
                                         label(20, 31, "γ radiation", 12.5, 700, GAMMA)))
    p.append(label(280, 281, "clay", 12, 400, "#5a4a2f", "end"))
    p.append('<rect x="17" y="264" width="70" height="20" rx="10" fill="#fff" fill-opacity=".88"/>'
             '<circle cx="30" cy="274" r="4" fill="%s"/><circle cx="30" cy="274" r="6.6" fill="none" stroke="%s" stroke-width="1.2" stroke-dasharray="2.2 2.2"/>%s'
             % (PARENT, INK, label(42, 278, "sorbed", 12)))

    steps = [("Migration", 0, S1, ["Nuclides leave the", "package. Some sorb", "on the clay."]),
             ("Decay", S1, S2, ["Dissolved or sorbed,", "every atom decays.", "Daughters grow in."]),
             ("Heat and dose", S2, S3, ["Each decay releases", "heat; many also emit", "γ radiation."]),
             ("Feedback", S3, 100, ["Warm clay sorbs less", "and lets nuclides", "diffuse faster."])]
    bars = [('<circle cx="5.5" cy="5.5" r="4.6" fill="%s"/>' % PARENT, "Parent nuclide", PARENT,
             [(0, 1), (S1 + 2, 1), (S2 - 2, .5), (S4 + 2, .44), (S4 + 6, 1), (100, 1)], .47),
            ('<circle cx="5.5" cy="5.5" r="4.6" fill="%s"/>' % DAUGHTER, "Daughter nuclide", DAUGHTER,
             [(0, 0), (S1 + 2, 0), (S2 - 2, .5), (S4 + 2, .56), (S4 + 6, 0), (100, 0)], .53),
            ('<rect x="1" y="1" width="9" height="9" rx="2" fill="%s"/>' % HEAT, "Temperature", HEAT,
             [(0, .08), (S2 - 6, .08), (S3 - 6, .7), (S4 + 2, .82), (S4 + 6, .08), (100, .08)], .72)]
    defs = ('<pattern id="stipple" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".9" fill="%s"/>'
            '<circle cx="6.5" cy="6.5" r=".9" fill="%s"/></pattern>'
            '<radialGradient id="heat"><stop offset=".22" stop-color="#d9742b" stop-opacity=".62"/>'
            '<stop offset="1" stop-color="#d9742b" stop-opacity="0"/></radialGradient>' % (CLAY_DOT, CLAY_DOT))
    return document(
        "mech-rad", "How one inventory of radionuclides drives decay, heat and dose",
        "A waste package in clay, in four steps. Migration: nuclides leave the package and spread into the clay, and some "
        "of them sorb on it. Decay: dissolved and sorbed nuclides alike turn from parent into daughter. Heat and dose: "
        "the decays warm the clay around the package and send out gamma radiation. Feedback: in the warm clay two sorbed "
        "nuclides come free and the dissolved ones spread further. Three bars show the parent falling, the daughter "
        "rising and the temperature rising.",
        sheet, defs, "\n".join(p), column(sheet, PARENT, steps, "The inventory", bars, 2))


def main():
    for name, draw in (("mech-pfas", pfas), ("mech-rad", rad)):
        path = os.path.join(ROOT, "assets", "img", name + ".svg")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(draw())
        print("%s  %.1f kB" % (os.path.relpath(path, ROOT), os.path.getsize(path) / 1000))


if __name__ == "__main__":
    main()
