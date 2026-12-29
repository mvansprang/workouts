"""Drawings for the swim drills, plyometrics and strength exercises, as inline SVG. Everyone moves to the right; the point of the exercise is in the accent colour."""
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


def pose(trunk, near, far, arms, foot=None, hip=None, on=(), old=False):
    """A figure for the strength exercises, in any position. Angles are in degrees from straight down, forward is positive (180 is up).
    near and far are (thigh, shin) or (thigh, shin, foot), arms are (upper, lower) for the near and the far arm.
    Place it with the near ankle (foot) or with the hip. on: 'near', 'far', 'arms', 'trunk'. Returns the drawing and both hands."""
    def walk(start, *parts):
        pts = [start]
        for a, n in parts:
            pts.append((round(pts[-1][0] + n * sin(radians(a)), 1), round(pts[-1][1] + n * cos(radians(a)), 1)))
        return pts

    def leg(at, a):
        return walk(at, (a[0], 23), (a[1], 23), (a[2] if len(a) > 2 else 90, 8))

    if foot:
        ankle = leg((0, 0), near)[2]
        hip = (round(foot[0] - ankle[0], 1), round(foot[1] - ankle[1], 1))
    shoulder = walk(hip, (trunk, 29))[1]
    head = walk(shoulder, (trunk, 16))[1]
    limbs = [walk(shoulder, (a[0], 15), (a[1], 14)) for a in arms]
    cls = lambda part: "on" if part in on else "body"
    out = (f'<g opacity=".6">{line(leg(hip, far), 8, cls("far"))}{line(limbs[1], 6, cls("arms"))}</g>'
           + line(leg(hip, near), 9, cls("near")) + line([shoulder, hip], 15, cls("trunk"))
           + f'<circle class="edge2" cx="{head[0]}" cy="{head[1]}" r="10.5"/><circle class="fill" cx="{head[0]}" cy="{head[1]}" r="8.5"/>'
           + line(limbs[0], 6, cls("arms")))
    return f'<g{" opacity=.45" if old else ""}>{out}</g>', limbs[0][-1], limbs[1][-1]


def plate(x, y, r=15):
    return f'<circle class="plate" cx="{x}" cy="{y}" r="{r}"/><circle class="hub" cx="{x}" cy="{y}" r="3"/>'


def bell(x, y):
    return f'<path class="bell" d="M{x - 8} {y}h16M{x - 8} {y - 5}v10M{x + 8} {y - 5}v10"/>'


def block(x, y, w, h):
    return f'<path class="box" d="M{x} {y}h{w}v{h}h-{w}z"/>'


def cord(*points):
    return '<polyline class="cord" points="' + " ".join(f"{x},{y}" for x, y in points) + '"/>'


def held(weight, *args, both=False, **kw):
    """A pose with a weight in the near hand, or in both hands."""
    svg, a, b = pose(*args, **kw)
    return (f'<g opacity=".6">{weight(*b)}</g>' if both else "") + svg + (f'<g opacity=".45">{weight(*a)}</g>' if kw.get("old") else weight(*a))


FLAT = GROUND - 5
DOWN, RACK, GOBLET = ((4, 4), (-4, -4)), ((-30, 160), (-20, 165)), ((15, 140), (20, 145))
TALL = (0, 0)


def barbell(x, trunk, near, far, old=False, on=("near", "far")):
    svg, *_ = pose(trunk, near, far, RACK, foot=(x, FLAT), on=on, old=old)
    ankle = 23 * (cos(radians(near[0])) + cos(radians(near[1])))
    hipx = x - 23 * (sin(radians(near[0])) + sin(radians(near[1])))
    bx, by = hipx + 27 * sin(radians(trunk)) - 6, FLAT - ankle + 27 * cos(radians(trunk)) - 3
    p = plate(round(bx, 1), round(by, 1))
    return svg + (f'<g opacity=".45">{p}</g>' if old else p)


def lying(hip, trunk, near, far, arms, **kw):
    return pose(trunk, near, far, arms, hip=hip, **kw)[0]


DRILLS |= {
    "goblet-squat": floor(held(bell, 180, TALL, TALL, GOBLET, foot=(85, FLAT), old=True), arrow("M142 74V108", (142, 114), 90),
                          held(bell, 160, (92, -28), (92, -28), GOBLET, foot=(215, FLAT), on=("near", "far"))),
    "back-squat": floor(barbell(85, 180, TALL, TALL, old=True, on=()), arrow("M142 74V108", (142, 114), 90), barbell(215, 148, (88, -30), (88, -30))),
    "half-squat": floor(barbell(85, 180, TALL, TALL, old=True, on=()), arrow("M142 74V98", (142, 104), 90), barbell(215, 156, (56, -26), (56, -26)),
                        label(272, 100, "half way")),
    "leg-press": floor(block(64, 126, 60, 22), '<path class="seat" d="M66 122L38 74"/>',
                       lying((92, 116), 215, (112, 112, 200), (112, 20, 90), ((40, 60), (40, 60)), on=("near",)),
                       '<path class="seat" d="M142 76L128 114"/>' + '<path class="seat" d="M136 96L214 74"/>', plate(214, 74, 17),
                       arrow("M158 122L196 111", (202, 109), -16)),
    "romanian-deadlift": floor(held(bell, 180, TALL, TALL, DOWN, foot=(85, FLAT), old=True, both=True), arrow("M122 88Q142 92 148 108", (150, 114), 75),
                               held(bell, 102, (22, -6), (22, -6), DOWN, foot=(210, FLAT), on=("near", "far"), both=True)),
    "trap-bar-deadlift": floor(held(plate, 135, (66, -20), (66, -20), DOWN, foot=(95, FLAT), old=True), arrow("M158 118V76", (158, 70), -90),
                               held(plate, 180, TALL, TALL, DOWN, foot=(220, FLAT), on=("near", "far"))),
    "single-leg-rdl": floor(held(bell, 180, TALL, (4, -20), DOWN, foot=(80, FLAT), old=True), arrow("M112 78Q134 78 142 96", (144, 102), 75),
                            held(bell, 98, (12, -6), (-84, -84, -10), DOWN, foot=(218, FLAT), on=("near",))),
    "hip-thrust": floor(block(48, 116, 44, 32), lying((116, 134), 222, (128, 0), (128, 0), ((-70, -80), (-70, -80)), old=True),
                        lying((122, 106), 262, (84, 0), (84, 0), ((-60, -95), (-60, -95)), on=("near", "far")), plate(124, 92, 13),
                        arrow("M186 132V108", (186, 102), -90)),
    "step-up": floor(block(180, 122, 80, 26), pose(172, (76, -4), (0, -10), ((-30, 5), (30, 70)), foot=(190, 117), old=True)[0],
                     pose(180, TALL, (30, -30), DOWN, foot=(218, 117), on=("near",))[0], arrow("M138 122V82", (138, 76), -90)),
    "split-squat": floor(pose(180, (28, 6), (-28, -34), DOWN, foot=(105, FLAT), old=True)[0], arrow("M148 74V108", (148, 114), 90),
                         held(bell, 180, (84, 0), (-8, -96, 10), DOWN, foot=(240, FLAT), on=("near",))),
    "bulgarian-split-squat": floor(block(108, 116, 46, 32), held(bell, 172, (80, -4), (-24, -98, -110), DOWN, foot=(214, FLAT), on=("near",)),
                                   arrow("M252 74V108", (252, 114), 90)),
    "hip-flexion": floor('<path class="post" d="M62 148V96"/>', cord((62, 138), (181, 119)),
                         pose(180, (92, 0), TALL, ((-20, 20), (25, 60)), hip=(160, 97), on=("near",))[0], arrow("M222 122V98", (222, 92), -90)),
    "calf-raise": floor(block(76, 126, 44, 22), block(196, 126, 44, 22), pose(180, TALL, (10, -70), DOWN, foot=(80, 125), old=True)[0],
                        pose(180, (0, 0, 40), (10, -70), DOWN, foot=(200, 114), on=("near",))[0], arrow("M160 122V94", (160, 88), -90)),
    "bent-knee-calf-raise": floor(block(98, 112, 46, 36), lying((126, 102), 180, (82, 0, 42), (82, 0, 42), ((40, 85), (40, 85)), on=("near",)),
                                  bell(148, 92), arrow("M182 132V108", (182, 102), -90)),
    "row": floor(block(160, 121, 84, 27), held(bell, 105, (14, -4), (26, -14), ((-60, 0), (12, 6)), foot=(130, FLAT), on=("arms",)),
                 arrow("M192 98V72", (192, 66), -90)),
    "pull-up": floor('<path class="post" d="M66 18H254"/>', pose(180, (6, -30), (0, -40), ((176, 178), (184, 182)), hip=(110, 93), old=True)[0],
                     arrow("M160 92V58", (160, 52), -90), pose(180, (6, -30), (0, -40), ((112, 188), (108, 186)), hip=(212, 70), on=("arms",))[0]),
    "straight-arm-pulldown": floor('<path class="post" d="M262 148V18"/>', cord((262, 22), (168, 93)),
                                   f'<g opacity=".5">{line([(158, 72), (186, 61)], 6)}</g>',
                                   pose(162, (12, -6), (12, -6), ((40, 42), (40, 42)), foot=(140, FLAT), on=("arms",))[0], arrow("M206 66Q210 84 202 98", (199, 103), 115)),
    "push-up": floor(lying((150, 121), 108, (-72, -72, 10), (-72, -72, 10), ((2, 2), (2, 2)), on=("arms",)), arrow("M226 134V102", (226, 96), -90)),
    "half-kneeling-press": floor(held(bell, 180, (0, -90, -90), (88, 0), ((172, 180), (20, 60)), hip=(150, 118), on=("arms",)), arrow("M196 78V44", (196, 38), -90)),
    "dead-bug": floor(lying((160, 138), 270, (100, 100, 180), (180, 90, 180), ((180, 180), (-100, -100)), on=("near",)),
                      arrow("M226 122Q240 126 244 134", (246, 139), 70)),
    "side-plank": floor(lying((150, 134), 110, (-78, -78, 100), (-78, -78, 100), ((0, 90), (-40, -100)), on=("trunk",)), '<path class="move" d="M94 118L210 82"/>'),
    "pallof-press": floor('<path class="post" d="M58 148V30"/>', cord((58, 84), (161, 84)),
                          person(160, (6, 2), (-6, -2), arms=((40, -70), (-40, 70)), on="arms", front=True), label(248, 84, "don't turn")),
    "farmers-carry": floor(held(bell, 180, (24, 2), (-20, -44, 60), DOWN, foot=(170, FLAT), both=True, on=("arms",)), arrow("M214 100H254", (260, 100), 0)),
}

DRILLS |= {
    "box-jump": floor(block(196, 118, 84, 30), person(62, HALF, HALF, 38, ((-70, -55), (-60, -45)), old=True), hop(104, 186, 38, 116),
                      person(232, QUARTER, QUARTER, 32, ((50, 80), (40, 70)), lift=30, on="legs")),
    "skip-for-height": floor(person(80, (-12, -30), (62, -15), 4, ((45, 100), (-45, 10)), old=True), arrow("M136 118V74", (136, 68), -90),
                             person(200, (90, -4), (-8, -12), 3, ((-45, 10), (120, 165)), lift=24, on="legs")),
    "double-leg-bounds": floor(person(48, HALF, HALF, 38, ((-70, -55), (-60, -45)), old=True), hop(80, 140, 24, 140),
                               person(160, (40, -30), (34, -36), 22, ((110, 130), (100, 120)), lift=24, on="legs"), hop(190, 238, 24, 140),
                               person(268, QUARTER, QUARTER, 30, ((40, 70), (30, 60)), old=True)),
    "alternating-pogo-hops": floor(person(100, (3, -3), (16, -34), 0, SWING, old=True), hop(132, 184, 14, 132), hop(184, 132, 14, 146),
                                   person(222, (3, -3), (16, -34), 0, ((-40, 5), (45, 100)), lift=8, on="near")),
    "single-leg-forward-hop": floor(person(80, (30, -24), (14, -80), 14, BACK, old=True), hop(112, 186, 26, 138),
                                    person(212, (48, -26), (22, -66), 26, ((50, 75), (-40, -20)), on="near"), label(276, 60, "hold 2 s")),
}


def drawing(name):
    return f'<svg class="draw" viewBox="0 0 320 160" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{DRILLS[name]}</svg>'
