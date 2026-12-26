"""Bike workouts as .zwo files, the only format the TrainingPeaks workout library imports. Power is a fraction of FTP."""
import re
import xml.etree.ElementTree as ET

# All-out efforts need a number: 150 % FTP, as in the coaching framework. The description tells the athlete to go harder.
MAX_POWER = 1.5
MIN_EASY = 300  # an easy part after a set keeps at least 5 min


def num(x):
    return f"{x:.3f}".rstrip("0").rstrip(".")


def power(step):
    return sum(step["p"]) / len(step["p"]) / 100 if step["p"] else MAX_POWER


def cadence(step):
    m = re.search(r"(\d+)–(\d+) rpm", step["note"])
    return str(round((int(m[1]) + int(m[2])) / 2)) if m else None


def element(parent, tag, **attrs):
    # no <textevent>: TrainingPeaks shows it as code ("!TextEvents:{...}") in the workout
    ET.SubElement(parent, tag, {k: v for k, v in attrs.items() if v is not None})


def add_step(out, s, edge, less=0):
    """edge: the first or last step of the workout. Elsewhere a warm-up or cool-down has to be a plain ramp."""
    seconds = str(s["s"] - less)
    if s["kind"] in ("warmup", "cooldown") and len(s["p"]) == 2:
        tag = {"warmup": "Warmup", "cooldown": "Cooldown"}[s["kind"]] if edge else "Ramp"
        element(out, tag, Duration=seconds, PowerLow=num(s["p"][0] / 100), PowerHigh=num(s["p"][1] / 100))
    else:
        element(out, "SteadyState", Duration=seconds, Power=num(power(s)), Cadence=cadence(s))


def is_pair(x):
    return "n" in x and x["n"] > 1 and len(x["kids"]) == 2 and not any("n" in k or "head" in k for k in x["kids"]) and not x["kids"][0]["skip"]


def add_tree(out, tree, top=True):
    tree = [x for x in tree if "head" not in x]
    spare = 0  # recovery after the last effort, which the page leaves out but an interval block always has
    for i, x in enumerate(tree):
        if is_pair(x):
            on, off = x["kids"]
            after = tree[i + 1] if i + 1 < len(tree) else {}
            room = after["s"] - MIN_EASY if after.get("kind") in ("easy", "cooldown") else 0
            alone = off["skip"] and off["s"] - room > 180  # too long to absorb: the last effort becomes a step of its own
            full = x["n"] - alone
            if full == 1:
                add_step(out, on, False)
                add_step(out, off, False)
            else:
                element(out, "IntervalsT", Repeat=str(full), OnDuration=str(on["s"]), OffDuration=str(off["s"]),
                        OnPower=num(power(on)), OffPower=num(power(off)), Cadence=cadence(on), CadenceResting=cadence(off))
            if alone:
                add_step(out, on, False)
            spare = off["s"] if off["skip"] and not alone else 0
        elif "n" in x:
            for r in range(x["n"]):
                add_tree(out, [k for k in x["kids"] if not (r == x["n"] - 1 and k.get("skip"))], top=False)
            spare = 0
        else:
            easy = x["kind"] in ("easy", "cooldown")
            add_step(out, x, top and i in (0, len(tree) - 1), min(spare, max(0, x["s"] - MIN_EASY)) if easy else 0)
            spare = 0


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
