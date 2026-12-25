"""Drawings for the swim drills, as inline SVG. The swimmer moves to the right; the point of the drill is in the accent colour."""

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


def drawing(name):
    return f'<svg class="draw" viewBox="0 0 320 160" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{DRILLS[name]}</svg>'
