# Dense edition: sections, sources and QA

This adds a denser four-page layout on top of the grokbot-style template. It keeps the
nameplate, 6-column grid, fonts, black-and-white newsprint and folios, and fits more
items by mixing vertical rails with horizontal bands and by using three- and
four-column brief rows with smaller brief type.

Files:

- `layout/dense.css`: load after `edition.css`.
- `layout/dense-template.html`: visual reference for the four sheets (bracketed text is not copy).
- `render.py`: holes `d1-lead`, `d2-rail`, `d3-lead`, `d3-rail`, `d4-rail`, plus the `QA RULES` check.

## Pages

| Page | Content |
| --- | --- |
| A1 | Lead story with figure; Your Day (calendar shape, inbox summary, skipped sources); Today & Tomorrow; rail with Weather, Needs a Look, Coming Up; bottom band with Canada, Jobs, Free This Week |
| A2 | Robotics & embodied AI: feature with rail photo and Industry Wire; second feature with Numbers of the Day; three-column briefs and a reading list |
| A3 | Papers: RoboDaily picks with teaser figures; AlphaXiv findings in a four-column row |
| A4 | Policy & Politics (neutral, sourced); a local connection; Deadlines, Competitions & Free Stuff; English Corner |

Puzzles, comics and classifieds are dropped. A small jumble may fill leftover space.

## Sources

1. **Mail**: important unread from the last 12 hours, promotions skipped; 3–5 one-line summaries. Newsletter digests (Medium, Google News, Reddit, Google for Developers) feed tech and robotics items. Never print links, codes or passwords from mail.
2. **Calendar**: today and tomorrow.
3. **News**: embodied AI, robotics and AI from the last 24–48 hours, 2–3 items, each with why it is worth reading; 1–2 job items.
4. **Reddit** (r/robotics, r/MachineLearning, r/artificial, r/LocalLLaMA) and **LinkedIn** public results: use if readable; if the agent's browser cannot open them, skip and log it.
5. **AlphaXiv**: 1–2 papers with arXiv links.
6. **RoboDaily** (daily.leanrobo.com), latest issue Top 10: pick 2–3 with score, contribution, arXiv link and issue. Do not repeat picks already printed from the same issue, and dedupe against AlphaXiv.
7. **Policy & Politics**: 1–2 items, neutral, with source, date and why it matters.
8. **Canada and local**: Canadian news, plus Waterloo or global events, competitions and free opportunities that fit the reader. Check Luma and the dates pages of top AI and robotics conferences.
9. **English Corner**: everyday American expressions the reader may not know, plus a Canadian one.

X is not used.

## Rules

- Never invent news, mail, events, numbers or weather. If a source can't be read, skip it and log the reason. Don't hold the edition up.
- Each page needs an image that matches the story next to it: source originals or paper teaser figures. No generic stock images, watermarks, other outlets' logos or outdated hardware.
- Every image the HTML references must have a file in `img-raw/`.
- Dedupe against the last few editions.

## QA

```bash
python render.py editions/YYYY-MM-DD --previews \
  --motto "We checked your phone, so you don't have to." \
  --output editions/YYYY-MM-DD/The-Shockley-Times-YYYY-MM-DD.pdf
pdftotext -layout editions/YYYY-MM-DD/The-Shockley-Times-YYYY-MM-DD.pdf -
```

A deliverable run prints both lines:

```
QA PAGE COUNT: PASS
QA RULES: PASS
```

`QA RULES` checks: four sheets, the motto (exact text with `--motto`), folios A1–A4, at least one image per sheet, every `img/<hole>.png` is a declared hole with an `img-raw` file, and no leftover text such as lorem, TODO or None. Then read the `pdftotext` output and check every item against its source before sending.

## Run log

Write a short log next to each PDF covering sources read, sources skipped and why, any QA recuts, and the compile time. Keep real reader data (mail summaries, rendered editions) out of a public tree.
