# Athlete pages

Public workout instructions, one page per workout, linked from TrainingPeaks.
**Never put client names, test results or plans in this folder.**

- `content/*.md`: the text and structure of each workout. Edit here only.
- `python3 build.py`: writes the website to `docs/` (served by GitHub Pages).
- File names are the links athletes use. Do not rename them once shared.
- Add `#l1`, `#l2` or `#l3` to a link to open that level, e.g. `r-t1.html#l2`.
- Doses come from the catalogues in the triathlon and cycling frameworks. Change both together.

Step lines: `kind duration intensity | note`. `~` skips the step on the last repetition.
Bike intensity is % of FTP, run intensity is % of threshold pace (speed).

Exercise libraries (`kind: library`, e.g. swim drills) are one page with a fixed link per exercise:
`### anchor | name | dose`, then text, `- ` points and `Video: [name](https://...)`. Link: `swim-drills.html#fist-drill`.
`lang: nl` or `en` sets the language of a library page.
