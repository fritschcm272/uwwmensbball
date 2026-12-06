# DESIGN.md -- how the scouting brief looks, and why

The visual rules for every brief `87_build_html_scouting_brief_for_upcoming.py` writes (upcoming opponent, no-seniors
copy, team analysis). Read it before adding a section, a card or a style. All the CSS lives in `_SB_CSS` in 87.
Written 12/5/26 after a "distill + readability" pass. CLAUDE.md is for the code; this file is for the look.

## 1. Who reads it, and where

- Coaches, on a laptop the night before and on PAPER at practice and on the bench. **Print is the main format.** Every
  `<details>` opens itself on `beforeprint`, so a printed brief is always the whole brief.
- It's read in seconds, under pressure. A line earns its place by changing what a coach does. Context, method and
  sample sizes go behind an expander or into "How this brief was built", not onto the page.

## 2. The page in three layers

1. **Always on the page** -- banner, Keys to Victory (2x2 cards), the rosters' header bars and Key tendencies, recent
   results, the cards on top of each section. (`_SB_FIXED`, `BRIEF_FIXED_SECTIONS`)
2. **One click** -- each section's detail ("Show the detail"), a player's lower-scoring tendencies ("N more"),
   "Plays like", the bench, the full lineup tables, Team Comparison. (`_sb_collapse`, `details.rosdet`)
3. **Two clicks** -- where a number came from: score breakdowns, evidence, sources, app / Synergy links.
"Expand all" (top right) opens everything; printing does too.

## 3. Tokens (`:root` in `_SB_CSS`, taken from the app so the two match)

| token | value | use |
|---|---|---|
| `--warhawk-purple` | #4E2A84 | headings, headlines, labels, badges, expander arrows |
| `--warhawk-light` | #F0EDF5 | hover, tinted panels |
| `--banner` | #1a1a2e | the top banner |
| `--body` | #262730 | text |
| `--dim` | #666 | secondary text on white only |
| `--edge` | #e0e0e0 | every box border |
| `--win` / `--loss` | #2e7d32 / #c62828 | results, good / bad calls |
| card header bar | #f4f2f8 | player header bars |
| Key tendencies panel | #f6f1fb + 3px purple left rule | |
| flag yellow | #fff3b0 on #5c4a00 | clutch chips, "gives the reason" tags |

Font: Montserrat 400-800, base 15px. Numbers in stat rows use `font-variant-numeric: tabular-nums`.

## 4. Readability floor (the 12/5 audit)

- **Nothing a coach reads below ~10.5px (0.66rem).** Applied to the whole stylesheet on 12/5 (only `sup.fn`, a superscript,
  is smaller). At that size print is about 8pt. The old labels at 0.56-0.62rem
  (stat labels, Off/Def, the jersey badge, tendency labels and scores) were raised.
- **Contrast 4.5:1 or better** against the actual background, tinted panels included. `#888` grey fails on the
  purple-grey bars (3.2:1); use `#5f5f5f` there. `--dim` (#666) is fine on white only. The "Game Plan" source badge was
  #FF6B6B (2.6:1) and is now #c2410c.
- A check: open every `<details>`, then for each text element compare the font size and contrast against its nearest
  painted background (the script used on 12/5 is described in CLAUDE.md, 12/5). Re-run it after any style change.

## 5. Components

- **Section** `.sect` -- 1px `--edge` box, 8px radius, purple 1.05rem / 800 title. Its body sits behind
  `details.secdet` unless the section is in `_SB_FIXED` or emits a `_sb_sechead` headline / card row.
- **Card row** `.lcards` / `.lc` -- the brief's summary unit: label (`.lc-t`), headline (`.lc-n`), one or two lines
  (`.lc-s`). Equal widths, one row (`flex: 1 1 0`); the Keys to Victory are a 2-column grid. A card says one thing; if
  it needs a table it belongs behind the expander under the row.
- **Expander** `details.rosdet` -- a bordered bar with a CSS-drawn triangle and a short purple label. The `.rd-sub`
  subtitle is for a bar that would otherwise be ambiguous; don't repeat the same explanation on every player (say it once
  in the roster notes).
- **Player card** (`bench_table`, table layout) -- a header bar (photo with the `#` badge, name, bio, Off / Def roles,
  8 season stats, the late-foul call), then Key tendencies, then "Plays like" as a plain line. No box inside the card's box.
- **Key tendency line** -- `END  Headline -- what to do  score`. Only 75+ shown (`BRIEF_KT_SHOW_MIN`). A call the header
  already shows (the late foul) is not repeated as a line.
- **Badges** -- source badges (`.src`, colours in `_SB_SOURCE_COLORS`), score chips (`.kt-sc`), flags (`.pc-flag`,
  `.pc-chip`, `.pc-foul`). A badge is a word or a number, never a sentence.

## 6. Rules that have already cost a fix

- **Draw symbols, don't type them.** The expander arrow was a Unicode triangle that rendered as a box in Montserrat;
  arrows and markers are CSS borders.
- **Prose in a table cell needs `white-space: normal`.** `td` is `nowrap` for numbers; the All-keys table blew past the
  page width when it held sentences.
- **No nested boxes.** A bordered thing inside a bordered thing reads as a second section. Use a tint, a left rule or
  plain text inside a card.
- **No sample-size narration on the page.** "on 85 tagged" lives in tooltips, tables and the app, not in headlines.
- **Rate first, sample after:** "0.97 PPP (30 Poss)".
- **One spelling, American:** defense, offense.
- **A headline is one idea.** A Key tendency headline is the line's first sentence / first item before " · " or "; "
  (never shorter than 30 characters), "Weaker: X (category) -- 0.61 PPP" reads "Weakest spot: x (0.61 PPP)". The whole
  line is in the body when it is opened.
- **Don't print the same sentence twice in a row of cards.** A lineup card whose shooters / glass line matches an earlier
  card says "same as the 'Most minutes' card" instead (`_lu_dedupe`).
- **87b reads the brief's own HTML** (`87b_brief_check.py`). Change a class it scrapes (Keys to Victory cards, roster)
  and update 87b in the same edit, or the check goes blind without failing.

## 7. Before adding anything

1. Does it change what a coach does? If not, put it behind an expander or leave it out.
2. Is it already on the page somewhere (the header bar, a key, a card)? Then link to it, don't repeat it.
3. Does it pass the readability floor printed?
4. Does it hold up with no data (a new opponent, a preseason brief)? Then it prints nothing, not "nan" or an empty box.
