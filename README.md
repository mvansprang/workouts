# Workout library

Public workouts and exercise instructions for athletes, linked from TrainingPeaks.
**Never put client names, test results or plans in this repository. Everyone can read it.**

| Folder | What is in it |
|---|---|
| `content/workouts/{bike,run,swim,strength}/` | One file per workout. Edit here. |
| `content/instructions/{swim,strength}/` | Technique and exercise pages, with a link per exercise. |
| `content/shared/` | Warm-ups, cool-downs, standard advice and exercise cues used by many workouts. |
| `docs/` | The website. Made by `python3 build.py`; never edit it by hand. |

**Links.** File names are the addresses athletes use, so don't rename them. If a page has to move, add it to `MOVED` in `build.py`.
Add `#l1`, `#l2` or `#l3` to open a level: `run/r-t1.html#l2`. For one drill: `instructions/swim/fist-drill.html`.

**Doses** come from the catalogues in the private triathlon and cycling frameworks. Change both together.

## Writing a workout

- First lines: `id`, `title`, `sport`, `group` (a heading listed in `build.py`), `summary`, `effort`.
- `## L2 Intermediate: 3 × 8 min` starts a level (`L2-L3` for a shared one).
- `@name` inserts `content/shared/name.md`.
- Bike and run steps: `kind duration target | note`. Kinds: `warmup`, `cooldown`, `steady`, `easy`, `work` (always shown as hard), `free`, `rest`, `max`. `head | Name` is a heading. `repeat 3` ... `end` repeats; `~` skips a step on the last round.
- Bike targets are % of FTP, run targets % of threshold pace. Add `ftp` for bike steps in a brick, or a "text" to replace the target.
- Distances: `400mtr`.
- Swim rows: `6 × 100 m | note | target`, with target `CSS`, `CSS +3..5`, `CSS -3..-6` or words.
- Strength rows: `exercise | sets`. The cue and the link to the instruction page come from `content/shared/cues.txt` (`exercise | cue | page`).
- Strength levels: 1 beginner, 2 intermediate, 3 advanced. For triathlon, A is heavy strength and B is plyometrics; for cycling, A and B are both strength. `cyc-p1` to `cyc-p3` are short jump sessions for cyclists and `cyc-t` is trunk and upper body.
- Instruction pages have `kind: library` and `### anchor | name | dose`, then text, `- ` points and `Video: [name](https://...)`.
- With `pages: yes` every `###` item gets its own page and a card with a drawing from `drawings.py`.
  An item can have `#### ` sections with `- ` points or `1. ` steps.

## TrainingPeaks files

`build.py` also writes a `.zwo` file for every bike workout and level to `docs/files/bike/`, plus one zip (`zwo.py`). They come from the same steps as the page. A range such as 91-100% becomes its midpoint and an all-out effort becomes 150 % FTP; the description gives the range and the cues. The files have no `<textevent>`, because TrainingPeaks shows it as code. Repeats become interval blocks, which also have a recovery after the last effort: the easy part after it is made shorter. TrainingPeaks keeps its own copy after import: import a file again when the workout changes.
