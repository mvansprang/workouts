#!/usr/bin/env python3
"""Builds the website in docs/ from content/. Standard library only. Format: see README.md."""
import html
import pathlib
import re
import shutil
import zipfile

import drawings
import zwo

ROOT = pathlib.Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUT = ROOT / "docs"
SITE = "https://training.vsprang.nl"
ZIP = "files/bike-workouts-trainingpeaks.zip"
SPORTS = {"bike": "Bike", "run": "Run", "swim": "Swim", "strength": "Strength"}
# Order of the headings on each sport page. "A / B" puts B under the larger heading A.
GROUPS = {
    "bike": ["Triathlon / Threshold", "Triathlon / VO2max", "Triathlon / Sprint", "Triathlon / Endurance and technique",
             "Cycling / Threshold", "Cycling / VO2max", "Cycling / Sprint", "Cycling / Durability",
             "Cycling / Endurance and special sessions", "Road racing", "Gravel racing", "Beach racing"],
    "run": ["Threshold", "VO2max", "Speed", "Run off the bike"],
    "swim": ["Threshold (CSS)", "Fast (VO2max and sprint)", "Endurance and technique"],
    "strength": [f"{p} / {g}" for p in ("Triathlon", "Cycling") for g in (
        "Beginner (weeks 1–6)", "Intermediate (weeks 7–14)", "Advanced (week 15 onward)", "Race season (once a week)")]
        + ["Cycling / Short sessions at home or in the gym"],
}
# Pages that moved: old address -> new address. Links in TrainingPeaks keep working.
MOVED = {
    "c-t2.html": "bike/c-t2.html", "r-t1.html": "run/r-t1.html", "str-0a.html": "strength/str-1a.html",
    "swim-drills.html": "instructions/swim/swim-drills.html", "plyometrics.html": "instructions/strength/plyometrics.html",
    "instructions/strength/plyometrics-guide.html": "instructions/strength/plyometrics.html",
    # the four strength phases became three levels
    "strength/str-0a.html": "strength/str-1a.html", "strength/str-0b.html": "strength/str-1b.html",
    "strength/cyc-0a.html": "strength/cyc-1a.html", "strength/cyc-0b.html": "strength/cyc-1b.html",
}
ANCHORS = {
    "ftp": ("Your FTP in watts", "numeric", "e.g. 220", "FTP"),
    "pace": ("Your threshold pace per km", "text", "e.g. 5:30", "threshold pace"),
    "css": ("Your CSS per 100 m", "text", "e.g. 1:50", "CSS"),
}
esc = html.escape


# ------------------------------------------------------------------ reading ----
def read(path):
    """Text of a content file, with every '@name' line replaced by content/shared/name.md."""
    text = path.read_text(encoding="utf-8")
    return re.sub(r"^@([\w-]+)$", lambda m: (CONTENT / "shared" / f"{m[1]}.md").read_text(encoding="utf-8").strip(),
                  text, flags=re.M)


def load_cues():
    """exercise -> [cue, page in instructions/strength]"""
    rows = (CONTENT / "shared" / "cues.txt").read_text(encoding="utf-8").strip().splitlines()
    return {n: rest for n, *rest in ([c.strip() for c in r.split("|")] for r in rows)}


def secs(t):
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", t)
    if not t or not m:
        raise ValueError(f"bad duration: {t}")
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def parse_steps(lines, sport):
    """Tree of steps; a repeat is {'n': times, 'kids': [...]}, a heading {'head': text}."""
    root = []
    stack = [root]
    for raw in lines:
        body, _, note = (x.strip() for x in raw.partition("|"))
        skip = body.startswith("~")
        text = re.search(r'"([^"]+)"', body)
        tok = re.sub(r'"[^"]*"', "", body).lstrip("~").split()
        if tok[0] == "repeat":
            node = {"n": int(tok[1]), "kids": []}
            stack[-1].append(node)
            stack.append(node["kids"])
        elif tok[0] == "end":
            stack.pop()
        elif tok[0] == "head":
            stack[-1].append({"head": note})
        elif tok[0] in ("warmup", "cooldown", "steady", "easy", "work", "free", "rest", "max"):
            p = [int(x) for x in tok[2].rstrip("%").split("-")] if len(tok) > 2 else None
            step = {"kind": tok[0], "p": p, "note": note, "skip": skip, "text": text and text[1],
                    "ref": "ftp" if sport == "bike" or "ftp" in tok[3:] else "pace"}
            if m := re.fullmatch(r"(\d+)mtr", tok[1]):
                # distance: time is only an estimate for the chart, at a threshold pace of 5:00/km
                step |= {"dist": int(m[1]), "s": int(m[1]) * 0.3 / (sum(p) / len(p) / 100)}
            else:
                step["s"] = secs(tok[1])
            if not p and tok[0] not in ("free", "rest", "max"):
                raise ValueError(f"step without target: {raw}")
            stack[-1].append(step)
        else:
            raise ValueError(f"bad step: {raw}")
    if len(stack) != 1:
        raise ValueError("repeat without end")
    return root


def flatten(tree):
    out = []
    for x in tree:
        if "n" in x:
            for i in range(x["n"]):
                last = i == x["n"] - 1
                out += flatten([k for k in x["kids"] if not (last and k.get("skip"))])
        elif "head" not in x:
            out.append(x)
    return out


def load(path):
    first, _, rest = read(path).partition("\n\n")
    w = {k.strip(): v.strip() for k, v in (l.split(":", 1) for l in first.splitlines())}
    if w["sport"] not in SPORTS or path.parent.name != w["sport"]:
        raise ValueError(f"{path}: sport does not match the folder")
    w |= {"slug": path.stem, "levels": [], "exercises": None, "text": [], "body": rest}
    if w.get("kind") == "library":
        return w
    if w["group"] not in GROUPS[w["sport"]]:
        raise ValueError(f"{path}: unknown group {w['group']}")
    for s in re.split(r"^## ", rest, flags=re.M)[1:]:
        title, _, body = s.partition("\n")
        lines = [l.strip() for l in body.splitlines() if l.strip()]
        if m := re.fullmatch(r"L(\d)(?:-L(\d))? ([\w ]+): (.+)", title.strip()):
            keys = " ".join(f"l{i}" for i in range(int(m[1]), int(m[2] or m[1]) + 1))
            data = [[c.strip() for c in l.split("|")] for l in lines] if w["sport"] == "swim" else parse_steps(lines, w["sport"])
            w["levels"].append({"keys": keys, "name": m[3], "dose": m[4], "data": data})
        elif title.startswith("Exercises:"):
            w["exercises"] = (title.split(":", 1)[1].strip(), [[c.strip() for c in l.split("|")] for l in lines])
        else:
            w["text"].append((title.strip(), lines))
    if not w["levels"] and not w["exercises"]:
        raise ValueError(f"{path}: no levels or exercises")
    return w


# ------------------------------------------------------------------ writing ----
def dur(x):
    if "dist" in x:
        return f'{x["dist"]} m'
    s = x["s"]
    if s < 60 or s == 90:
        return f"{s} s"
    h, m, r = s // 3600, s % 3600 // 60, s % 60
    return " ".join(([f"{h} h"] if h else []) + ([f"{m} min"] if m else []) + ([f"{r} s"] if r else []))


def total(s):
    m = round(s / 60)
    return f"{m // 60} h {m % 60:02d}" if m >= 60 else f"{m} min"


def is_hard(x):
    if x["kind"] in ("max", "work"):
        return True
    return x["kind"] == "steady" and sum(x["p"]) / len(x["p"]) >= (76 if x["ref"] == "ftp" else 88)


def chart(segs, label=None):
    W, H, top = 1000, 260, 130
    tot, x, bars = sum(s["s"] for s in segs), 0, []

    def y(p):
        return H - min(p, top) / top * H

    for s in segs:
        w = s["s"] / tot * W
        p = s["p"] or {"max": [top], "rest": [12]}.get(s["kind"], [40])
        a, b = (p[0], p[-1]) if s["kind"] in ("warmup", "cooldown") else (sum(p) / len(p),) * 2
        cls = "hard" if is_hard(s) else "easy" if s["p"] else "free"
        g = min(1.5, w * .15)
        bars.append(f'<path class="{cls}" d="M{x + g:.1f} {H}V{y(a):.1f}L{x + w - g:.1f} {y(b):.1f}V{H}z"/>')
        x += w
    about = f'role="img" aria-label="{esc(label)}"' if label else 'aria-hidden="true"'
    return (f'<svg class="chart" viewBox="0 0 {W} {H}" preserveAspectRatio="none" {about}>'
            + "".join(bars) + f'<path class="line" d="M0 {y(100):.1f}H{W}"/></svg>')


def cell(text, ref="", key="", data=""):
    mine = f'<b class="mine" data-k="{key}" data-p="{data}"></b>' if data else ""
    return f'<span class="t">{mine}<span class="pct">{esc(text)}{f" <span class=ref>{ref}</span>" if ref else ""}</span></span>'


def target(x):
    if x["text"]:
        return cell(x["text"])
    if x["kind"] == "max":
        return cell("All-out")
    if x["p"] is None:
        return ""
    return cell("–".join(map(str, x["p"])) + " %", ANCHORS[x["ref"]][3], x["ref"], ",".join(map(str, x["p"])))


def steps_html(tree):
    out = []
    for x in tree:
        if "n" in x:
            out.append(f'<li class="rep"><p class="times">{x["n"]} times</p><ol>{steps_html(x["kids"])}</ol></li>')
        elif "head" in x:
            out.append(f'<li class="part">{esc(x["head"])}</li>')
        else:
            note = x["note"] + (" (not after the last one)" if x["skip"] else "")
            out.append(f'<li class="step{" hard" if is_hard(x) else ""}"><b class="d">{dur(x)}</b>'
                       f'<span class="n">{esc(note)}</span>{target(x)}</li>')
    return "".join(out)


def swim_target(t):
    m = re.fullmatch(r"CSS(?: ([+-]\d+)\.\.([+-]?\d+))?", t)
    if not m:
        return cell(t)
    if not m[1]:
        return cell("CSS pace", "", "css", "0")
    a, b = int(m[1]), int(m[2])
    sign = "+" if m[1][0] == "+" else "−"
    return cell(f"CSS {sign} {abs(a)}–{abs(b)} s", "", "css", f"{a},{b}")


def swim_html(rows):
    out = []
    for dose, note, tgt in rows:
        hard = tgt not in ("Easy", "Up to CSS") and "+8" not in tgt
        out.append(f'<li class="step{" hard" if hard else ""}"><b class="d">{esc(dose)}</b><span class="n">{esc(note)}</span>{swim_target(tgt)}</li>')
    return "".join(out)


def swim_metres(rows):
    n = 0
    for dose, *_ in rows:
        m = re.fullmatch(r"(?:(\d+) × )?(\d+) m", dose)
        n += int(m[1] or 1) * int(m[2])
    return n


def inline(text):
    """Escaped text; [name](address) becomes a link."""
    out, pos = [], 0
    for m in re.finditer(r"\[([^\]]+)\]\(((?:https://|\.\./)[^)\s]+)\)", text):
        out += [esc(text[pos:m.start()]), f'<a href="{esc(m[2])}">{esc(m[1])}</a>']
        pos = m.end()
    return "".join(out) + esc(text[pos:])


def shell(title, desc, cls, body, up, script=False):
    js = f'<script src="{up}assets/page.js"></script>' if script else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}"><meta name="robots" content="noindex">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="{up}assets/style.css"></head>
<body class="{cls}">{body}{js}</body></html>
"""


def top(up, right, sport=None):
    crumb = f'<a href="{up}index.html">All sports</a>' + (f'<a href="{up}{sport}/index.html">{SPORTS[sport]} workouts</a>' if sport else "")
    return f'<p class="top"><span class="crumb">{crumb}</span><span>{esc(right)}</span></p>'


def zwo_name(w, v):
    title = re.sub(r"[^a-z0-9]+", "-", w["title"].lower()).strip("-")
    level = v["name"].lower().replace(" and ", "-").replace(" ", "-")
    return f'{w["id"]}_{title}_{level}.zwo'


def zwo_targets(tree):
    """The main efforts in words: the file itself has one number per step and no text."""
    lines = []
    for x in flatten(tree):
        if x["kind"] in ("warmup", "cooldown") or x["note"].startswith(("Opener", "Easy", "Steady endurance")) and not x["text"]:
            continue
        aim = "all-out, harder than the target shown (ERG mode off)" if x["kind"] == "max" else x["text"] or f'{"–".join(map(str, x["p"]))} % FTP'
        line = f'{dur(x)}: {aim}' + (f'. {x["note"]}' if x["note"] and x["note"] != "All-out" else "")
        if line not in lines:
            lines.append(line)
    return "".join(f"{l}\n" for l in lines)


def zwo_files(works):
    """(folder, file name, text) for every bike workout and level."""
    for w in works:
        for v in w["levels"]:
            about = (f'{w["summary"]}\n{v["dose"]}. {w["effort"]}.\n{zwo_targets(v["data"])}'
                     f'Instructions: {SITE}/{w["sport"]}/{w["slug"]}.html#{v["keys"].split()[0]}')
            yield (w["group"].replace(" / ", " - "), zwo_name(w, v),
                   zwo.build(f'{w["id"]} {w["title"]} ({v["name"]})', about, [w["id"], v["name"]], v["data"]))


def workout_page(w, cues):
    sport, lv, up = w["sport"], w["levels"], "../"
    b = [f'<header class="band"><div class="in">{top(up, w["id"], sport)}<h1>{esc(w["title"])}</h1><p class="sum">{esc(w["summary"])}</p>']
    used = set()
    if lv:
        if len(lv) > 1:
            b.append('<div class="tabs" role="group" aria-label="Your level">' + "".join(
                f'<button type="button" data-l="{v["keys"]}" aria-pressed="{str(i == 0).lower()}">{esc(v["name"])}</button>'
                for i, v in enumerate(lv)) + "</div>")
        else:
            b.append(f'<p class="for">Level: {esc(lv[0]["name"].lower())}</p>')
        for i, v in enumerate(lv):
            b.append(f'<div class="lv" data-l="{v["keys"]}"{" hidden" if i else ""}><p class="dose">{esc(v["dose"])}</p>')
            if sport == "swim":
                used.add("css")
                b.append(f'<p class="facts">{swim_metres(v["data"])} m in total · {esc(w["effort"])}</p></div>')
                continue
            segs = flatten(v["data"])
            refs = {s["ref"] for s in segs if s["p"] and not s["text"]}
            used |= refs
            about = "About " if any("dist" in s for s in segs) else ""
            line = " and ".join(ANCHORS[r][3] for r in ("ftp", "pace") if r in refs) or ANCHORS["ftp" if sport == "bike" else "pace"][3]
            b.append(f'<p class="facts">{about}{total(sum(s["s"] for s in segs))} in total · {esc(w["effort"])}</p>'
                     f'{chart(segs, v["dose"] + ". Bars show how hard each part is.")}<p class="cap">The dashed line is your {line}.</p></div>')
    else:
        rule, ex = w["exercises"]
        b.append(f'<p class="dose">{len(ex)} exercises</p><p class="facts">About {esc(w["time"])} · {esc(w["effort"])}</p>')
    b.append('</div></header><main class="in">')
    if lv:
        if used:
            b.append('<section class="me">')
            for k in ANCHORS:
                if k in used:
                    label, mode, hint, _ = ANCHORS[k]
                    b.append(f'<label for="anchor-{k}">{label}</label><input id="anchor-{k}" data-k="{k}" inputmode="{mode}" autocomplete="off" placeholder="{hint}">')
            b.append('<p id="hint" aria-live="polite">Fill this in to see your own targets. It stays on this device.</p></section>')
        b.append("<h2>What to do</h2>")
        for i, v in enumerate(lv):
            inner = swim_html(v["data"]) if sport == "swim" else steps_html(v["data"])
            b.append(f'<ol class="lv steps" data-l="{v["keys"]}"{" hidden" if i else ""}>{inner}</ol>')
        if sport == "bike":
            for i, v in enumerate(lv):
                b.append(f'<div class="lv get" data-l="{v["keys"]}"{" hidden" if i else ""}><p class="go"><a href="../files/bike/{zwo_name(w, v)}" download>'
                         f'Download for TrainingPeaks</a></p><p>{esc(v["name"])}, .zwo file. In TrainingPeaks, open the Workout Library, '
                         f'click ⋮ next to a folder and choose Import Workout. The targets follow your FTP there.</p></div>')
    else:
        b.append(f'<h2>What to do</h2><p>{esc(rule)} Tap an exercise to see how it works.</p><ol class="ex">')
        for name, dose, *own in ex:
            cue, page = cues[name]
            b.append(f'<li><b class="n"><a href="../instructions/strength/{page}.html">{esc(name)}</a></b><b class="d">{esc(dose)}</b>'
                     f'<span>{esc(own[0] if own else cue)}</span></li>')
        b.append("</ol>")
    b.append('<div class="cols">')
    for t, lines in w["text"]:
        inner = ("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lines) + "</ul>") if lines[0].startswith("- ") else f"<p>{inline(' '.join(lines))}</p>"
        b.append(f"<section><h2>{esc(t)}</h2>{inner}</section>")
    rpe = "RPE is how hard it feels, from 0 (rest) to 10 (everything you have). " if "RPE" in w["effort"] else ""
    b.append(f'</div><p class="foot">{rpe}Follow your coach\'s plan if it differs from this page.</p></main>')
    return shell(f'{w["title"]} ({w["id"]})', w["summary"], sport, "".join(b), up, bool(lv))


def library_page(w):
    """'## ' starts a group, '### anchor | name | dose' an exercise, then text, '- ' points, 'Video: [name](url)'."""
    b, jump, in_ul = [], [], False
    for line in filter(None, map(str.strip, w["body"].splitlines())):
        if in_ul and not line.startswith("- "):
            b.append("</ul>")
            in_ul = False
        if line.startswith("- "):
            if not in_ul:
                b.append("<ul>")
                in_ul = True
            b.append(f"<li>{inline(line[2:])}</li>")
        elif line.startswith("### "):
            slug, name, *dose = (x.strip() for x in line[4:].split("|"))
            jump.append((slug, name))
            b.append(f'<h3 id="{esc(slug)}"><span>{esc(name)}</span>' + (f"<b>{esc(dose[0])}</b>" if dose else "") + "</h3>")
        elif line.startswith("## "):
            b.append(f"<h2>{esc(line[3:])}</h2>")
        elif m := re.match(r"(Video|More): (.+)", line):
            b.append(f'<p class="links"><span>{m[1]}</span>{inline(m[2])}</p>')
        else:
            b.append(f"<p>{inline(line)}</p>")
    if in_ul:
        b.append("</ul>")
    if len({s for s, _ in jump}) != len(jump):
        raise ValueError(f'{w["slug"]}: duplicate anchor')
    nav = "".join(f'<a href="#{esc(s)}">{esc(re.sub(r" [(].*[)]$", "", n))}</a>' for s, n in jump)
    noun = "drills" if w["sport"] == "swim" else "exercises"
    body = (f'<header class="band"><div class="in">{top("../../", w["id"])}'
            f'<h1>{esc(w["title"])}</h1><p class="sum">{esc(w["summary"])}</p><p class="dose">{len(jump)} {noun}</p>'
            f'<nav aria-label="Go to">{nav}</nav></div></header>'
            f'<main class="in lib">{"".join(b)}<p class="foot">Follow your coach\'s plan if it differs from this page.</p></main>')
    return shell(w["title"], w["summary"], w["sport"], body, "../../")


def split_library(w):
    """Groups of a library with 'pages: yes': (heading, points, items). Each item becomes its own page, with '#### ' sections."""
    groups, sections = [("", [], [])], None
    for line in filter(None, map(str.strip, w["body"].splitlines())):
        title, points, items = groups[-1]
        if line.startswith("#### "):
            sections.append((line[5:], []))
        elif line.startswith("### "):
            slug, name, *dose = (x.strip() for x in line[4:].split("|"))
            sections = []
            items.append({"slug": slug, "name": re.sub(r" [(].*[)]$", "", name), "extra": "".join(re.findall(r"[(](.*)[)]$", name)),
                          "dose": "".join(dose), "goal": "", "group": title, "sections": sections, "links": []})
        elif line.startswith("## "):
            groups.append((line[3:], [], []))
        elif m := re.match(r"(Video|More): (.+)", line):
            items[-1]["links"].append(m.groups())
        elif m := re.match(r"(-|\d+[.]) (.+)", line):
            if items and not sections:
                sections.append(("How to do it", []))
            (sections[-1][1] if items else points).append(m.groups())
        else:
            items[-1]["goal"] = line
    return [g for g in groups if g[1] or g[2]]


def points_html(points, cls=""):
    tag = "ul" if points[0][0] == "-" else "ol"
    return f'<{tag}{cls}>{"".join(f"<li>{inline(t)}</li>" for _, t in points)}</{tag}>'


def library_cards(w, groups):
    body = ""
    for title, points, items in groups:
        body += (f"<h2>{esc(title)}</h2>" if title else "") + (points_html(points, ' class="start"') if points else "")
        if items:
            body += '<ul class="cards draws">' + "".join(
                f'<li><a href="{i["slug"]}.html"><span class="pic">{drawings.drawing(i["slug"])}</span><span class="txt">'
                f'<b>{esc(i["name"])}</b><span class="s">{esc(i["goal"])}</span>'
                + (f'<span class="m">{esc(i["dose"])}</span>' if i["dose"] else "") + "</span></a></li>" for i in items) + "</ul>"
    # links from before each drill had its own page: swim-drills.html#fist-drill
    js = ('<script>{const h=location.hash.slice(1)+".html";'
          'if([...document.querySelectorAll(".cards a")].some(a=>a.getAttribute("href")===h))location.replace(h)}</script>')
    body = (f'<header class="band"><div class="in">{top("../../", w["id"], w["sport"])}<h1>{esc(w["title"])}</h1>'
            f'<p class="sum">{esc(w["summary"])}</p></div></header><main class="in idx">{body}</main>{js}')
    return shell(w["title"], w["summary"], w["sport"], body, "../../")


def item_page(w, items, n):
    i = items[n]
    crumb = (f'<p class="top"><span class="crumb"><a href="../../index.html">All sports</a><a href="{w["slug"]}.html">{esc(w["title"])}</a></span>'
             f'<span>{esc(i["group"].partition(":")[0])}</span></p>')
    videos = "".join(inline(t) for k, t in i["links"] if k == "Video")
    more = " ".join(inline(t) for k, t in i["links"] if k == "More")
    prev = f'<a href="{items[n - 1]["slug"]}.html">‹ {esc(items[n - 1]["name"])}</a>' if n else "<span></span>"
    nxt = f'<a href="{items[n + 1]["slug"]}.html">{esc(items[n + 1]["name"])} ›</a>' if n + 1 < len(items) else ""
    body = (f'<header class="band"><div class="in">{crumb}<h1>{esc(i["name"])}</h1>'
            + (f'<p class="for">{esc(i["extra"][0].upper() + i["extra"][1:])}</p>' if i["extra"] else "")
            + f'<p class="sum">{esc(i["goal"])}</p>' + (f'<p class="dose">{esc(i["dose"])}</p>' if i["dose"] else "")
            + f'<div class="hero">{drawings.drawing(i["slug"])}</div></div></header><main class="in drill">'
            + "".join(f"<h2>{esc(t)}</h2>{points_html(p)}" for t, p in i["sections"])
            + (f'<h2>Video</h2><div class="go">{videos}</div>' if videos else "") + (f'<p>Read more: {more}</p>' if more else "")
            + f'<div class="next">{prev}{nxt}</div><p class="foot">Follow your coach\'s plan if it differs from this page.</p></main>')
    return shell(i["name"], i["goal"], w["sport"], body, "../../")


def swim_segs(rows):
    """Swim rows as chart segments: width is distance, height a rough picture of the effort."""
    fixed = {"Easy": 55, "Up to CSS": 85, "All-out": 130}
    out = []
    for dose, _, tgt in rows:
        m = re.fullmatch(r"(?:(\d+) × )?(\d+) m", dose)
        off = [int(x) for x in re.findall(r"[+-]?\d+", tgt)] if tgt.startswith("CSS") else []
        p = fixed.get(tgt) or (100 - 3 * sum(off) / len(off) if off else 100 if tgt == "CSS" else 118)
        out += [{"kind": "easy" if tgt in fixed and tgt != "All-out" or "+8" in tgt else "work", "p": [p], "s": int(m[2]), "ref": "css"}] * int(m[1] or 1)
    return out


def card(w):
    """A clickable block for the overview: picture, name, length, effort and levels."""
    if w["levels"]:
        v = w["levels"][0]
        if w["sport"] == "swim":
            pic = chart(swim_segs(v["data"]))
            sizes = [swim_metres(x["data"]) for x in w["levels"]]
            size = f"{min(sizes)}–{max(sizes)} m" if len(set(sizes)) > 1 else f"{sizes[0]} m"
        else:
            pic = chart(flatten(v["data"]))
            sizes = [sum(s["s"] for s in flatten(x["data"])) for x in w["levels"]]
            size = total(min(sizes)) + (f" to {total(max(sizes))}" if total(min(sizes)) != total(max(sizes)) else "")
    else:
        pic = f'<span class="count"><b>{len(w["exercises"][1])}</b> exercises</span>'
        size = w["time"]
        w = w | {"summary": "With " + ", ".join(e[0].split(",")[0].lower() for e in w["exercises"][1][:4])
                 + (" and more." if len(w["exercises"][1]) > 4 else ".")}
        w["summary"] = re.sub(r"\b(romanian|bulgarian|copenhagen|pallof)", lambda m: m[1].capitalize(), w["summary"])
    keys = " ".join(v["keys"] for v in w["levels"]).split()
    levels = "".join(f"<i>{n}</i>" for k, n in (("l1", "Beginner"), ("l2", "Intermediate"), ("l3", "Advanced")) if k in keys)
    return (f'<li><a href="{w["slug"]}.html"><span class="pic">{pic}</span><span class="txt"><span class="id">{esc(w["id"])}</span>'
            f'<b>{esc(w["title"])}</b><span class="s">{esc(w["summary"])}</span><span class="m">{esc(size)} · {esc(w["effort"])}</span>'
            + (f'<span class="lvls">{levels}</span>' if levels else "") + "</span></a></li>")


def sport_page(sport, works, libs):
    b, big = [], None
    if sport == "bike":
        b.append(f'<div class="get"><p class="go"><a href="../{ZIP}" download>Download all for TrainingPeaks</a></p><p>A .zip with a .zwo file for every '
                 'workout and level, sorted in folders. Unzip it first. In the TrainingPeaks Workout Library, click ⋮ next to a folder, choose '
                 'Import Workout and select several files at once.</p></div>')
    for g in GROUPS[sport]:
        ws = [w for w in works if w["group"] == g]
        if not ws:
            continue
        head, _, sub = g.partition(" / ")
        if head != big:
            b.append(f"<h2>{esc(head)}</h2>")
            big = head
        if sub:
            b.append(f"<h3>{esc(sub)}</h3>")
        b.append(f'<ul class="cards">{"".join(map(card, ws))}</ul>')
    if libs:
        b.append('<h2>Instructions</h2><ul class="list">' + "".join(
            f'<li><a href="../instructions/{sport}/{w["slug"]}.html"><b>{esc(w["title"])}</b><em>{esc(w["summary"])}</em></a></li>'
            for w in libs) + "</ul>")
    body = (f'<header class="band"><div class="in">{top("../", f"{len(works)} workouts")}<h1>{SPORTS[sport]} workouts</h1></div></header>'
            f'<main class="in idx">{"".join(b)}</main>')
    return shell(f"{SPORTS[sport]} workouts", f"All {sport} workouts, by goal and level.", sport, body, "../")


def home_page(works, libs):
    def tile(sport, href, name, text):
        return f'<li><a class="{sport}" href="{href}"><b>{esc(name)}</b><em>{esc(text)}</em></a></li>'

    wt = "".join(tile(s, f"{s}/index.html", n, f'{sum(w["sport"] == s for w in works)} workouts') for s, n in SPORTS.items())
    it = "".join(tile(w["sport"], f'instructions/{w["sport"]}/{w["slug"]}.html', w["title"], w["summary"])
                 for s in SPORTS for w in libs if w["sport"] == s)
    return shell("Workout library", "Workouts and exercise instructions for athletes.", "home",
                 f'<main class="in"><h1>Workout library</h1><h2>Workouts</h2><ul class="list two">{wt}</ul>'
                 f'<h2>Instructions</h2><ul class="list">{it}</ul></main>', "")


def write(rel, text):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def main():
    works = [load(p) for p in sorted((CONTENT / "workouts").glob("*/*.md"))]
    libs = [load(p) for p in sorted((CONTENT / "instructions").glob("*/*.md"))]
    cues = load_cues()
    cname = OUT / "CNAME"  # the custom domain, written by GitHub Pages: keep it
    domain = cname.read_text() if cname.exists() else None
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / ".nojekyll").touch()
    if domain:
        cname.write_text(domain)
    for w in works:
        write(f'{w["sport"]}/{w["slug"]}.html', workout_page(w, cues))
    bundle = OUT / ZIP
    bundle.parent.mkdir()
    with zipfile.ZipFile(bundle, "w") as z:
        for folder, name, text in zwo_files([w for w in works if w["sport"] == "bike"]):
            write(f"files/bike/{name}", text)
            # a fixed date, so that the zip only changes when a workout does
            z.writestr(zipfile.ZipInfo(f"{folder}/{name}", (2026, 1, 1, 0, 0, 0)), text, zipfile.ZIP_DEFLATED)
    for w in libs:
        folder = f'instructions/{w["sport"]}'
        if w.get("pages") == "yes":
            groups = split_library(w)
            items = [i for g in groups for i in g[2]]
            write(f'{folder}/{w["slug"]}.html', library_cards(w, groups))
            for n, i in enumerate(items):
                write(f'{folder}/{i["slug"]}.html', item_page(w, items, n))
        else:
            write(f'{folder}/{w["slug"]}.html', library_page(w))
    for name, (_, page) in cues.items():
        if not (OUT / f"instructions/strength/{page}.html").exists():
            raise ValueError(f"cues.txt: no instruction page for {name}")
    for s in SPORTS:
        write(f"{s}/index.html", sport_page(s, [w for w in works if w["sport"] == s], [w for w in libs if w["sport"] == s]))
    write("index.html", home_page(works, libs))
    for old, new in MOVED.items():
        if not (OUT / new).exists():
            raise ValueError(f"redirect to a missing page: {new}")
        new = "../" * old.count("/") + new
        write(old, f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Page moved</title><meta name="robots" content="noindex">'
                   f'<script>location.replace("{new}" + location.hash)</script><meta http-equiv="refresh" content="1;url={new}"></head>'
                   f'<body><p>This page has moved: <a href="{new}">open the new page</a>.</p></body></html>\n')
    print(f"{len(works)} workouts and {len(libs)} instruction pages built")


if __name__ == "__main__":
    main()
