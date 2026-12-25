"""Drawings for the swim drills and plyometrics, as inline SVG. Everyone moves to the right; the point of the exercise is in the accent colour."""
from math import cos, radians, sin

SURFACE = 62
KICK = ([(88, 62), (56, 78), (40, 84)], [(90, 82), (58, 70), (42, 64)])  # near leg, far leg: knee, ankle, toe
SHOULDER, HIP, HEAD = (200, 72), (124, 74), (229, 73)
FORWARD = [(243, 78), (284, 76)]


def line(points, width, cls="body"):
    pts = " ".join(f"{x},{y}" for x, y in points)
    return (f'<polyline class="edge" points="{pts}" stroke-width="{width + 5}"/>'
            f'<polyline class="{cls}" points="{pts}" stroke-width="{width}"/>')


def arrow(path, tip, angle):
    return (f'<path class="move" d="{path}"/>'
            f'<path class="tip" transform="translate({tip[0]} {tip[1]}) rotate({angle})" d="M6 0L-6 -6V6z"/>')


def water():
    waves = "".join("q10 -5 20 0t20 0" for _ in range(9))
    return f'<path class="deep" d="M-10 {SURFACE}{waves}V170H-10z"/><path class="surf" d="M-10 {SURFACE}{waves}"/>'


def swimmer(near=None, far=None, near_on=False, far_on=False, legs_on=False, snorkel=False, fins=False, over=""):
    """near and far are arms as [elbow, hand]; *_on puts that part in the accent colour."""
    leg = "on" if legs_on else "body"
    b = [water(), f'<g opacity=".6">{line([HIP, *KICK[1]], 11, leg)}</g>']
    if far:
        b.append(f'<g{"" if far_on else " opacity=.6"}>{line([SHOULDER, *far], 10, "on" if far_on else "body")}</g>')
    b.append(line([HIP, *KICK[0]], 12, leg))
    if fins:
        for (ax, ay), (tx, ty) in ((KICK[0][1:]), (KICK[1][1:])):
            b.insert(1, line([(tx, ty), (tx - 14, ty + (ty - ay) * .8)], 7, "fin"))
    b.append(line([SHOULDER, HIP], 25))
    b.append(f'<circle class="edge2" cx="{HEAD[0]}" cy="{HEAD[1]}" r="15.5"/><circle class="fill" cx="{HEAD[0]}" cy="{HEAD[1]}" r="13"/>')
    if snorkel:
        b.append('<path class="tube" d="M233 87Q250 90 248 72L240 34"/>')
    if near:
        b.append(line([SHOULDER, *near], 10, "on" if near_on else "body"))
    b.append(over)
    return "".join(b)


def dot(x, y, r):
    return f'<circle class="onfill" cx="{x}" cy="{y}" r="{r}"/>'


DRILLS = {
    "kicking": swimmer(near=FORWARD, legs_on=True,
                       over=arrow("M74 128V108", (74, 102), -90) + arrow("M50 28V42", (50, 48), 90)),
    "sculling": swimmer(near=[(238, 84), (262, 112)], near_on=True, snorkel=True,
                        over='<path class="move" d="M262 128C240 112 226 144 246 144C264 144 266 116 284 116C304 116 292 146 262 128z"/>'),
    "one-arm": swimmer(near=[(166, 80), (130, 80)], far=FORWARD, far_on=True, snorkel=True, fins=True,
                       over=arrow("M284 90C276 132 220 146 176 122", (171, 118), 212)),
    "fist-drill": swimmer(near=[(236, 90), (222, 124)], far=[(246, 76), (288, 74)], near_on=True,
                          over=dot(221, 127, 10) + arrow("M198 134H168", (162, 134), 180)),
    "zipper-drill": swimmer(near=[(176, 26), (164, 62)], far=FORWARD, near_on=True,
                            over=arrow("M108 52H142", (148, 52), 0)),
    "fingertip-drag": swimmer(near=[(212, 18), (242, 54)], far=[(240, 88), (270, 92)], near_on=True,
                              over='<path class="move" d="M160 50H226"/>' + arrow("M256 46H284", (290, 46), 0)),
    "paddle-on-head": swimmer(near=[(196, 104), (160, 118)], far=[(262, 92), (292, 90)],
                              over='<path class="move" d="M112 74H300"/><rect class="onfill" x="243" y="50" width="9" height="46" rx="4"/>'),
    "kick-switch": swimmer(near=[(166, 78), (128, 78)], far=FORWARD, legs_on=True,
                           over=arrow("M142 36C156 18 184 18 196 34", (199, 39), 58)
                           + '<text x="58" y="136" text-anchor="middle">6 kicks</text>'),
    "bow-and-arrow": swimmer(near=[(182, 22), (222, 40)], far=FORWARD, near_on=True,
                             over='<path class="move" d="M232 46L262 62"/>'),
    "silent-swimming": swimmer(near=[(236, 32), (272, 54)], far=[(226, 104), (196, 122)],
                               over='<path class="wave" d="M284 48q8 8 0 18M294 41q14 16 0 32M304 34q20 23 0 46"/><path class="cut" d="M280 88L314 26"/>'),
    "catch-up": swimmer(near=[(236, 28), (274, 62)], far=FORWARD, near_on=True,
                        over='<circle class="move" cx="280" cy="70" r="19"/>'),
}


GROUND = 148


def person(x, near=(0, 0), far=(0, 0), lean=0, arms=((-20, 20), (20, 50)), lift=0, on="", old=False, front=False):
    """A standing figure. Legs are (thigh, shin) and arms (upper, lower) in degrees from straight down, forward is positive.
    on: 'legs', 'near' or 'arms' in the accent colour. old: an earlier moment, drawn faintly."""
    def limb(start, angles, lengths):
        pts = [start]
        for a, n in zip(angles, lengths):
            px, py = pts[-1]
            pts.append((round(px + n * sin(radians(a)), 1), round(py + n * cos(radians(a)), 1)))
        return pts

    def leg(hip, angles):
        pts = limb(hip, angles, (23, 23))
        return pts if front else pts + [(pts[-1][0] + 8 * cos(radians(min(angles[1], 0))), pts[-1][1] - 8 * sin(radians(min(angles[1], 0))) * .8)]

    reach = max(y for a in (near, far) for _, y in leg((0, 0), a))
    hip = (x, round(GROUND - 5 - lift - reach, 1))
    shoulder = limb(hip, (180 - lean,), (29,))[1]
    head = limb(shoulder, (180 - lean * .6,), (16,))[1]
    side = 5 if front else 0
    hips, shoulders = [(hip[0] + d, hip[1]) for d in (side, -side)], [(shoulder[0] + d, shoulder[1] + 2) for d in (side * 1.4, -side * 1.4)]
    lit = {"legs": ("near", "far"), "near": ("near",)}.get(on, ())
    soft = 1 if front else .6
    out = [f'<g opacity="{soft}">' + line(leg(hips[1], far), 8, "on" if "far" in lit else "body")
           + line(limb(shoulders[1], arms[1], (15, 14)), 6, "on" if on == "arms" else "body") + "</g>",
           line(leg(hips[0], near), 9, "on" if "near" in lit else "body"), line([shoulder, hip], 15),
           f'<circle class="edge2" cx="{head[0]}" cy="{head[1]}" r="10.5"/><circle class="fill" cx="{head[0]}" cy="{head[1]}" r="8.5"/>',
           line(limb(shoulders[0], arms[0], (15, 14)), 6, "on" if on == "arms" else "body")]
    return f'<g{" opacity=.45" if old else ""}>{"".join(out)}</g>'


def floor(*parts):
    return f'<path class="deep" d="M-10 {GROUND}H330V170H-10z"/><path class="surf" d="M-10 {GROUND}H330"/>' + "".join(parts)


def label(x, y, text):
    return f'<text x="{x}" y="{y}" text-anchor="middle">{text}</text>'


def hop(x1, x2, h, y=GROUND - 6):
    """A dashed arc from x1 to x2."""
    return arrow(f"M{x1} {y}Q{(x1 + x2) / 2} {y - 2 * h} {x2} {y - 5}", (x2 + 1, y - 2), 65 if x2 > x1 else 115)


UP, BACK, SWING = ((160, 172), (150, 165)), ((-50, -35), (-40, -25)), ((40, 85), (-40, -5))
STAND, QUARTER, HALF = (0, 0), (52, -28), (78, -34)

DRILLS |= {
    "landing-drill": floor(person(95, arms=UP, old=True), arrow("M152 60V96", (152, 102), 90),
                           person(205, QUARTER, QUARTER, 32, BACK, on="legs"), label(276, 96, "hold 2 s")),
    "pogo-hops": floor(person(85, (3, -3), (3, -3), old=True), person(160, lift=14, on="legs"), person(235, (3, -3), (3, -3), old=True),
                       arrow("M190 142V128", (190, 122), -90), arrow("M130 122V134", (130, 138), 90)),
    "jump-rope": floor('<path class="rope" d="M134 103C72 32 118 24 160 24S248 32 186 103"/>',
                       person(160, (3, 2), (-3, -2), arms=((25, 65), (-25, -65)), lift=9, front=True),
                       '<path class="rope" d="M134 103C98 156 130 145 160 145S222 156 186 103"/>'),
    "a-skip": floor(person(95, (-12, -30), (62, -15), 4, ((45, 100), (-45, 10)), old=True),
                    person(205, (88, -8), (-4, -6), 4, ((-45, 10), (45, 110)), lift=5, on="near"), arrow("M252 122V98", (252, 92), -90)),
    "squat-jump": floor(person(55, HALF, HALF, 38, BACK, old=True), arrow("M104 112V72", (104, 66), -90),
                        person(150, lift=24, arms=((10, 15), (-5, 0)), on="legs"),
                        person(232, QUARTER, QUARTER, 32, BACK, old=True), label(238, 44, "hold 2 s")),
    "countermovement-jump": floor(person(50, arms=UP, old=True), person(132, HALF, HALF, 38, ((-70, -55), (-60, -45)), old=True),
                                  '<path class="move" d="M82 62Q92 112 104 116"/>', arrow("M196 118Q208 104 210 74", (210, 68), -90),
                                  person(250, lift=20, arms=UP, on="legs")),
    "lateral-line-hops": floor('<path class="onfill" d="M154 143h12v10h-12z"/>', person(108, (4, 0), (-4, 0), arms=((25, 45), (-25, -45)), front=True, old=True),
                               person(212, (4, 0), (-4, 0), arms=((25, 45), (-25, -45)), front=True), hop(134, 184, 34, 128), hop(182, 136, 14, 132)),
    "lateral-bound": floor(person(75, (-60, -100), (-18, 14), 8, ((60, 80), (-50, -30)), front=True, old=True), hop(112, 208, 34, 130),
                           person(222, (20, -16), (-48, -70), -8, ((55, 40), (-65, -80)), on="near", front=True), label(262, 30, "hold 2 s")),
    "split-jump": floor(person(60, (68, -4), (-22, -72), 2, ((-35, 10), (35, 80)), old=True),
                        person(160, (18, 4), (-18, -34), 2, SWING, lift=26, on="legs"),
                        person(262, (-22, -72), (68, -4), 2, ((35, 80), (-35, 10)), old=True),
                        hop(92, 122, 14, 60), hop(196, 226, 14, 40)),
    "hurdle-hops": floor("".join(f'<path class="hurdle" d="M{x} 148V126h12v22"/>' for x in (62, 154, 246)),
                         person(112, (22, -14), (22, -14), 8, BACK, old=True), person(162, (62, -40), (62, -40), 14, ((50, 90), (40, 80)), lift=28, on="legs"),
                         person(212, (12, -8), (12, -8), 6, old=True), hop(30, 92, 34), hop(232, 292, 34)),
    "bounding": floor(person(165, (82, -6), (-42, -62), 8, ((-60, -10), (60, 115)), lift=26, on="legs"), hop(52, 276, 22, 150)),
    "single-leg-hops": floor(person(80, (10, -10), (14, -80), 4, SWING, old=True), person(165, (4, -4), (24, -72), 4, ((-40, 5), (45, 100)), lift=15, on="near"),
                             person(250, (10, -10), (14, -80), 4, SWING, old=True), hop(108, 140, 12), hop(194, 226, 12)),
    "drop-jump": floor('<path class="box" d="M20 148V116h62v32z"/>', person(58, (0, 0), (34, 8), 2, ((15, 25), (-15, 0)), lift=32, old=True),
                       hop(88, 122, 14, 134), person(150, (26, -16), (26, -16), 14, BACK, on="legs"), arrow("M198 122V66", (198, 60), -90),
                       person(240, lift=20, arms=UP, old=True)),
}


def drawing(name):
    return f'<svg class="draw" viewBox="0 0 320 160" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{DRILLS[name]}</svg>'
