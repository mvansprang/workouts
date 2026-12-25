#!/usr/bin/env python3
"""Builds docs/ from content/*.md. Standard library only. Format: see README.md."""
import html, pathlib, re, shutil

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "docs"
SPORTS = {"bike": "Bike", "run": "Run", "swim": "Swim", "strength": "Strength"}
TEXT = {
    "en": {"all": "All workouts", "find": "Go to", "n": "exercises",
           "foot": "Follow your coach's plan if it differs from this page."},
    "nl": {"all": "Alle workouts", "find": "Ga naar", "n": "drills",
           "foot": "Volg het plan van je coach als dat afwijkt van deze pagina."},
}
esc = html.escape


def secs(t):
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", t)
    if not t or not m:
        raise ValueError(f"bad duration: {t}")
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def dur(s):
    if s < 60 or s == 90:
        return f"{s} s"
    return f"{s // 60} min" + (f" {s % 60} s" if s % 60 else "")


def total(s):
    m = round(s / 60)
    return f"{m // 60} h {m % 60:02d}" if m >= 60 else f"{m} min"


def parse_steps(lines):
    """Tree of steps; a repeat is {'n': times, 'kids': [...]}."""
    root = []
    stack = [root]
    for raw in lines:
        body, _, note = (x.strip() for x in raw.partition("|"))
        skip = body.startswith("~")
        tok = body.lstrip("~").split()
        if tok[0] == "repeat":
            node = {"n": int(tok[1]), "kids": []}
            stack[-1].append(node)
            stack.append(node["kids"])
        elif tok[0] == "end":
            stack.pop()
        elif tok[0] in ("warmup", "cooldown", "steady", "free"):
            p = [int(x) for x in tok[2].rstrip("%").split("-")] if len(tok) > 2 else None
            stack[-1].append({"kind": tok[0], "s": secs(tok[1]), "p": p, "note": note, "skip": skip})
        else:
            raise ValueError(f"bad step: {raw}")
    if len(stack) != 1:
        raise ValueError("repeat without end")
    return root


def flatten(tree):
    out = []
    for x in tree:
        if "n" not in x:
            out.append(x)
            continue
        for i in range(x["n"]):
            last = i == x["n"] - 1
            out += flatten([k for k in x["kids"] if not (last and k.get("skip"))])
    return out


def is_hard(x):
    return x["p"] is not None and x["kind"] == "steady" and min(x["p"]) >= 91


def chart(segs, label):
    W, H, top = 1000, 260, 130
    tot, x, bars = sum(s["s"] for s in segs), 0, []
    y = lambda p: H - p / top * H
    for s in segs:
        w = s["s"] / tot * W
        p = s["p"] or [40]
        a, b = (p[0], p[-1]) if s["kind"] in ("warmup", "cooldown") else (sum(p) / len(p),) * 2
        cls = "hard" if is_hard(s) else "free" if s["p"] is None else "easy"
        g = min(1.5, w * .15)
        bars.append(f'<path class="{cls}" d="M{x + g:.1f} {H}V{y(a):.1f}L{x + w - g:.1f} {y(b):.1f}V{H}z"/>')
        x += w
    return (f'<svg class="chart" viewBox="0 0 {W} {H}" preserveAspectRatio="none" role="img" aria-label="{esc(label)}">'
            + "".join(bars) + f'<path class="line" d="M0 {y(100):.1f}H{W}"/></svg>')


def target(p, sport):
    if p is None:
        return ""
    ref = "FTP" if sport == "bike" else "threshold pace"
    join = "–"
    txt = join.join(str(v) for v in p)
    return (f'<span class="t"><b class="mine" data-p="{",".join(map(str, p))}"></b>'
            f'<span class="pct">{txt} % <span class="ref">{ref}</span></span></span>')


def steps_html(tree, sport):
    out = []
    for x in tree:
        if "n" in x:
            out.append(f'<li class="rep"><p class="times">{x["n"]} times</p><ol>{steps_html(x["kids"], sport)}</ol></li>')
        else:
            note = x["note"] + (" (not after the last one)" if x["skip"] else "")
            out.append(f'<li class="step{" hard" if is_hard(x) else ""}"><b class="d">{dur(x["s"])}</b>'
                       f'<span class="n">{esc(note)}</span>{target(x["p"], sport)}</li>')
    return "".join(out)


def load(path):
    src = path.read_text(encoding="utf-8")
    first, _, rest = src.partition("\n\n")
    head, *secs_ = re.split(r"^## ", src, flags=re.M)
    if re.search(r"^kind: library$", first, re.M):
        head = first
    w = {k.strip(): v.strip() for k, v in (l.split(":", 1) for l in head.strip().splitlines())}
    if w["sport"] not in SPORTS:
        raise ValueError(f"{path.name}: unknown sport")
    w |= {"slug": path.stem, "lang": w.get("lang", "en")}
    if w.get("kind") == "library":
        w["body"] = rest
        return w
    w |= { "levels": [], "exercises": None, "text": []}
    for s in secs_:
        title, _, body = s.partition("\n")
        lines = [l for l in body.strip().splitlines() if l.strip()]
        if m := re.fullmatch(r"(L[123]) (\w+): (.+)", title.strip()):
            tree = parse_steps(lines)
            w["levels"].append((m[1].lower(), m[2], m[3], tree, flatten(tree)))
        elif title.startswith("Exercises:"):
            w["exercises"] = (title.split(":", 1)[1].strip(), [[c.strip() for c in l.split("|")] for l in lines])
        else:
            w["text"].append((title.strip(), lines))
    return w


def links(text):
    out = []
    for name, url in re.findall(r"\[([^\]]+)\]\((https://[^)\s]+)\)", text):
        out.append(f'<a href="{esc(url)}">{esc(name)}</a>')
    if not out:
        raise ValueError(f"no link in: {text}")
    return "".join(out)


def library_page(w):
    """'## ' starts a group, '### anchor | name | dose' an exercise, then text, '- ' points, 'Label: [name](url)'."""
    t, b, jump, in_ul = TEXT[w["lang"]], [], [], False

    def close():
        nonlocal in_ul
        if in_ul:
            b.append("</ul>")
        in_ul = False

    for line in filter(None, map(str.strip, w["body"].splitlines())):
        if line.startswith("- "):
            if not in_ul:
                b.append("<ul>")
                in_ul = True
            b.append(f"<li>{esc(line[2:])}</li>")
            continue
        close()
        if line.startswith("### "):
            slug, name, *dose = (x.strip() for x in line[4:].split("|"))
            jump.append((slug, name))
            b.append(f'<h3 id="{esc(slug)}"><span>{esc(name)}</span>' + (f"<b>{esc(dose[0])}</b>" if dose else "") + "</h3>")
        elif line.startswith("## "):
            b.append(f"<h2>{esc(line[3:])}</h2>")
        elif m := re.match(r"(Video|Uitleg|More): (.+)", line):
            b.append(f'<p class="links"><span>{m[1]}</span>{links(m[2])}</p>')
        else:
            b.append(f"<p>{esc(line)}</p>")
    close()
    if len({s for s, _ in jump}) != len(jump):
        raise ValueError(f'{w["slug"]}: duplicate anchor')
    nav = "".join(f'<a href="#{esc(s)}">{esc(re.sub(r" \(.*\)$", "", n))}</a>' for s, n in jump)
    body = (f'<header class="band"><div class="in"><p class="top"><a href="index.html">{t["all"]}</a><span>{esc(w["id"])}</span></p>'
            f'<h1>{esc(w["title"])}</h1><p class="sum">{esc(w["summary"])}</p><p class="dose">{len(jump)} {t["n"]}</p>'
            f'<nav aria-label="{t["find"]}">{nav}</nav></div></header>'
            f'<main class="in lib">{"".join(b)}<p class="foot">{esc(t["foot"])}</p></main>')
    return shell(w["title"], w["summary"], w["sport"], body, False, w["lang"])


def shell(title, desc, cls, body, script=True, lang="en"):
    js = '<script src="assets/page.js"></script>' if script else ""
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><title>{esc(title)}</title>
<meta name="claude:search" content="{esc(desc)}">
<meta name="description" content="{esc(desc)}"><meta name="robots" content="noindex">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="assets/style.css"></head>
<body class="{cls}">{body}{js}</body></html>
"""


def workout_page(w):
    sport, lv = w["sport"], w["levels"]
    b = [f'<header class="band"><div class="in"><p class="top"><a href="index.html">All workouts</a><span>{SPORTS[sport]} · {esc(w["id"])}</span></p>'
         f'<h1>{esc(w["title"])}</h1><p class="sum">{esc(w["summary"])}</p>']
    if lv:
        if len(lv) > 1:
            b.append('<div class="tabs" role="group" aria-label="Your level">' + "".join(
                f'<button type="button" id="tab-{k}" data-l="{k}" aria-pressed="{str(i == 0).lower()}">{n}</button>'
                for i, (k, n, *_) in enumerate(lv)) + "</div>")
        for i, (k, n, dose, tree, segs) in enumerate(lv):
            b.append(f'<div class="lv" data-l="{k}"{" hidden" if i else ""}><p class="dose">{esc(dose)}</p>'
                     f'<p class="facts">{total(sum(s["s"] for s in segs))} in total · {esc(w["effort"])}</p>'
                     f'{chart(segs, f"{n}: {dose}. Bars show how hard each part is; the line is your threshold.")}'
                     f'<p class="cap">The dashed line is your {"FTP" if sport == "bike" else "threshold pace"}.</p></div>')
    else:
        rule, ex = w["exercises"]
        b.append(f'<p class="dose">{len(ex)} exercises</p><p class="facts">About {esc(w["time"])} · {esc(w["effort"])}</p>')
    b.append('</div></header><main class="in">')
    if lv:
        if sport == "bike":
            f = '<label for="anchor">Your FTP in watts</label><input id="anchor" data-k="ftp" inputmode="numeric" autocomplete="off" placeholder="e.g. 220">'
        else:
            f = '<label for="anchor">Your threshold pace per km</label><input id="anchor" data-k="pace" inputmode="text" autocomplete="off" placeholder="e.g. 5:30">'
        b.append(f'<section class="me">{f}<p id="hint" aria-live="polite">Fill this in to see your own targets. It stays on this device.</p></section><h2>What to do</h2>')
        for i, (k, n, dose, tree, _) in enumerate(lv):
            b.append(f'<ol class="lv steps" data-l="{k}"{" hidden" if i else ""}>{steps_html(tree, sport)}</ol>')
    else:
        b.append(f'<h2>What to do</h2><p>{esc(rule)}</p><ol class="ex">' + "".join(
            f'<li><b class="n">{esc(n)}</b><b class="d">{esc(d)}</b><span>{esc(c)}</span></li>' for n, d, c in ex) + "</ol>")
    b.append('<div class="cols">')
    for t, lines in w["text"]:
        inner = ("<ul>" + "".join(f"<li>{esc(l[2:])}</li>" for l in lines) + "</ul>") if lines[0].startswith("- ") else f"<p>{esc(' '.join(lines))}</p>"
        b.append(f"<section><h2>{esc(t)}</h2>{inner}</section>")
    b.append('</div><p class="foot">RPE is how hard it feels, from 0 (rest) to 10 (everything you have). Follow your coach\'s plan if it differs from this page.</p></main>')
    return shell(f'{w["title"]} ({w["id"]})', w["summary"], sport, "".join(b), bool(lv))


def main():
    works = [load(p) for p in sorted((ROOT / "content").glob("*.md"))]
    OUT.mkdir(exist_ok=True)
    (OUT / ".nojekyll").touch()
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    for w in works:
        (OUT / f'{w["slug"]}.html').write_text((library_page if w.get("kind") == "library" else workout_page)(w), encoding="utf-8")
    def cards(ws):
        return '<ul class="list">' + "".join(
            f'<li lang="{w["lang"]}"><a class="{w["sport"]}" href="{w["slug"]}.html"><span>{SPORTS[w["sport"]]} · {esc(w["id"])}</span>'
            f'<b>{esc(w["title"])}</b><em>{esc(w["summary"])}</em></a></li>' for w in ws) + "</ul>"

    libs = [w for w in works if w.get("kind") == "library"]
    body = (f'<main class="in"><h1>Workout library</h1>{cards([w for w in works if w not in libs])}'
            f'<h2>Technique and exercises</h2>{cards(libs)}</main>')
    (OUT / "index.html").write_text(shell("Workout library", "Workout instructions for athletes, one page per workout.",
                                          "home", body, False), encoding="utf-8")
    print(f"{len(works)} pages built")


if __name__ == "__main__":
    main()
