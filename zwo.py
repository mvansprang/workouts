"""Bike workouts as .zwo files, the only format the TrainingPeaks workout library imports. Power is a fraction of FTP."""
import re
import xml.etree.ElementTree as ET

# All-out efforts need a number: 150 % FTP, as in the coaching framework. The message tells the athlete to go harder.
MAX_POWER = 1.5


def num(x):
    return f"{x:.3f}".rstrip("0").rstrip(".")


def power(step):
    return sum(step["p"]) / len(step["p"]) / 100 if step["p"] else MAX_POWER


def cadence(step):
    m = re.search(r"(\d+)–(\d+) rpm", step["note"])
    return str(round((int(m[1]) + int(m[2])) / 2)) if m else None


def message(step):
    lead = ""
    if step["kind"] == "max":
        lead = "ALL-OUT, ERG mode off"
    elif step["text"]:
        lead = step["text"]
    elif len(step["p"]) > 1 and step["kind"] not in ("warmup", "cooldown"):
        lead = f'Target {step["p"][0]}-{step["p"][1]} % FTP'
    parts = [p for p in (lead, step["note"]) if p and p != "All-out"]
    return ". ".join(parts).replace("–", "-")


def element(parent, tag, events, **attrs):
    el = ET.SubElement(parent, tag, {k: v for k, v in attrs.items() if v is not None})
    for at, text in events:
        ET.SubElement(el, "textevent", timeoffset=str(at), message=text)


def add_step(out, s, edge):
    """edge: the first or last step of the workout. Elsewhere a warm-up or cool-down has to be a plain ramp."""
    if s["kind"] in ("warmup", "cooldown") and len(s["p"]) == 2:
        tag = {"warmup": "Warmup", "cooldown": "Cooldown"}[s["kind"]] if edge else "Ramp"
        element(out, tag, [(0, message(s))], Duration=str(s["s"]), PowerLow=num(s["p"][0] / 100), PowerHigh=num(s["p"][1] / 100))
    else:
        element(out, "SteadyState", [(0, message(s))], Duration=str(s["s"]), Power=num(power(s)), Cadence=cadence(s))


def add_intervals(out, n, on, off):
    cycle = on["s"] + off["s"]
    shown = range(n) if cycle >= 180 else range(1)  # don't flood the screen in short intervals
    events = [e for i in shown for e in ((i * cycle, message(on)), (i * cycle + on["s"], message(off)))]
    element(out, "IntervalsT", events, Repeat=str(n), OnDuration=str(on["s"]), OffDuration=str(off["s"]),
            OnPower=num(power(on)), OffPower=num(power(off)), Cadence=cadence(on), CadenceResting=cadence(off))


def add_tree(out, tree, top=True):
    for i, x in enumerate(tree):
        if "head" in x:
            continue
        if "n" not in x:
            add_step(out, x, top and i in (0, len(tree) - 1))
            continue
        kids, n = x["kids"], x["n"]
        if len(kids) == 2 and not any("n" in k for k in kids) and not kids[0]["skip"]:
            full = n - 1 if kids[1]["skip"] else n  # the last recovery is left out: the last effort follows on its own
            if full > 1:
                add_intervals(out, full, *kids)
                if full < n:
                    add_step(out, kids[0], False)
                continue
        for r in range(n):
            add_tree(out, [k for k in kids if not (r == n - 1 and k.get("skip"))], top=False)


def build(name, description, tags, tree):
    root = ET.Element("workout_file")
    ET.SubElement(root, "author").text = "Coach"
    ET.SubElement(root, "name").text = name
    ET.SubElement(root, "description").text = description
    ET.SubElement(root, "sportType").text = "bike"
    tag_list = ET.SubElement(root, "tags")
    for t in tags:
        ET.SubElement(tag_list, "tag", name=t)
    add_tree(ET.SubElement(root, "workout"), tree)
    ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"
