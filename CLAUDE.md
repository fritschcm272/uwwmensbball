# CLAUDE.md — handoff notes for a new chat

Read this first in any new chat about the UW-Whitewater (UWW) men's basketball scouting project.
Last updated: Dec 17, 2026 (newest entries are at the bottom; the 12/15-12/17 chat is summed up in its last section). Owner: Corey. (Sections 0, 4, 7, 9 and 10 are current; section 8 is the Nov 2 history.)

---

## BRIEF RULES -- READ BEFORE TOUCHING ANY KEY, BRIEF SECTION OR BRIEF WORDING
Corey's standing rules. They apply to every brief kind (upcoming, no-seniors, analysis) and to every NEW key or
section. Before writing or changing one, check it against this list; when Corey states a new rule, add it HERE (in
his words, with the date) in the same turn, not only in a dated entry further down. If a rule is broken by existing
code, fix the code and say so. The dated entries below are the history; this is the law.

### 0. Generalize -- never hard-code the example (12/2: "Please make sure that you are generalizing all of the things we are
talking about instead of hard coding them specifically to the examples I'm giving")
Corey's examples are Olivet's, but every rule must work for ANY opponent, any defense, any staff note, any player. Never key
code on a team, player, defense name or word from his example ("zone", "active", "Olivet", "TRANSITION"); write the general
rule, then test it on made-up cases for other opponents as well as on the real one.

### A. Keys to Victory
1. **A key must be game-plannable.** Say who does it, how it scores or fails (rim / three / mid, who feeds it), why
   it works or fails against THIS opponent (their base defense, ball-screen coverage), and what we do about it.
   A bare stat plus a generic defensive line is not a key. (11/30: "does not allow for coaches to game plan anything")
2. **Never write "small sample" in a key's reasoning bullets.** The evidence lines keep the counts. (12/1)
3. **No SLOB / BLOB / ELOB in play-call keys.** Match the offense section's Play Calls card. (11/30)
4. **Putbacks are never a weakness to attack.** How a team shoots on putbacks is a result of rebounding; the glass
   has its own key, "Crash the offensive glass" (not "send a fourth man from the perimeter"). (12/1)
5. **Do not name a player when the gap to the team rate is small** -- say the gap is small. A defender is named only
   when he is at least 115% of the team rate. (11/30)
6. **No duplicated lines** between a lead key and the lines merged into it; drop reworded repeats too. (11/30)
7. **Key wording is an instruction in plain words** ("Don't allow them to drive to the basket"), not a description
   ("What they go to most: ..."). (11/30)
8. **Offense keys must say what has worked against the defense they actually play** (zone or man). (12/1)

9. **No coaching advice from the parser** (12/1: "I need you to stop putting in things like this second bullet point. I don't
   want to make recommendations to the coaches unless we have put stuff into the BRIEF RULES. Instead, I want it to include
   more bullet points related to the data that we have available related to how we have done previously in this aspect").
   A key's HEADLINE may be an instruction (A7); its REASONING is data only: the opponent's numbers, then how WE have done
   in that aspect -- overall, by lineup, by play call, by shot type, by player. No "Plan:", "make someone else beat us",
   "get them on the floor", "hunt it", "sprint back..." unless that exact advice is written in section E below. Staff-
   written keys are the coaches' own words and are left as written.

10. **Every data key is measured against OUR OWN normal** (12/1: "Are we sure that them securing only 63% of defensive
   boards is a bad thing since we get 36% of our own misses?" ... "do something similar for all keys to victory that are
   created through data ... factored into the calculation for ranking"). Their number is compared with what we usually
   get / allow, the reasoning says both ("Teams get back 37% against Olivet; we get back 36% against everyone -- about
   the same"), and the key's IMPACT (its "edge size" in the priority score) comes from that gap. A gap under
   `_KTV_MATCHUP_GAP` (5 points) is "about the same" and ranks low. Any NEW data key must do the same.

11. **A big gap counts, even on a small sample** (12/1: "NO. 1.60 PPP on 10 possessions against their 0.80 average is a
   HUGE gap and needs to be HIGHER on the ranking"). Gaps are measured on the raw numbers -- do NOT pull small samples
   toward normal (`KTV_MU_SHRINK` = 0; the shrink code stays, off). A situation that only happens a few times a game
   (after timeouts, inbounds, transition as a situation) reaches full confidence at `_KTV_MU_SITUATION_FULL` = 10
   possessions, not 30. Headlines like "Be ready for...", "Late in games:", "End of halves:" count as instructions.

12. **Offensive keys name what works best inside them** (12/2: "All of these and other offensive keys to victory need to
   include if there are certain related play calls, actions or players that are statistically better than others"). For
   the slice of our offense a key is about, list the play calls, actions and finishers that beat that slice's own average
   (`_ktv_best_within` for clips, PPP, 3+ possessions and 0.15+ above; `_ktv_best_shots` for play-by-play shots, FG%, 3+
   attempts and 10+ points above). Inbounds calls stay out of non-inbounds keys; putbacks are not an action. Any NEW
   offensive key must add these lines.

13. **Context numbers only when they differ** (12/2: "(40% of their shots are threes) needs to be shown [only if] that is
   statistically different than what we do"). A side-by-side number that is there only for comparison (share of threes,
   pace, rates) is printed only when the two sides differ by `_KTV_MATCHUP_GAP` (5 points) or more.

14. **A sentence about known plays links to them** (12/2: "When a play call is listed in the keys to victory, you should
   be able to click on the bullet point and open the synergy edit that shows those plays"). Any sentence a key builds
   from a set of possessions (a play call, an action, a finisher, a situation slice) is wrapped in
   `_ktv_link(sentence, rows, title)` with the SAME rows its number came from. 83 writes them to
   `uww_ktv_clip_links.csv`; 87 `_ktv_bullet` turns a matching bullet (cards and the all-keys table) into a link to
   Synergy's video player on those plays (editor-web playlist of `iid eq N`), the tooltip saying how many plays have no
   Synergy video. A new generator that names a play call must register its sentence the same way.
   The link is ONLY a small purple play icon after the sentence; the sentence itself is plain text (12/2).
   Film matchup keys (`_ktv_mu_add`) link automatically: `_ppp` remembers the possessions behind each "X.XX PPP (N Poss)"
   and `_ktv_link_ppp` registers every sentence that quotes one (12/2: after-timeout, shot-clock, transition, press keys).
   Play-by-play rows (shots) link too: `_ktv_iids` maps them to their matched clips (`_ktv_shot_clips`: game date +
   pbp_event_order + the shooting team on offense) -- 12/2, "Attack their weakest look".

15. **Both sides must point the same way, or the key is not written** (12/2: "The top 2 bullet points are in conflict" --
   "Get a shot up before late in the shot clock": Olivet allows 0.43 PPP late vs 0.71 overall, but we score 0.85 late vs
   0.77 overall). `_ktv_mu_add` refuses a key when our gap is below 0 (our side below its own floor counts as 0 and does
   not block). Keys that list several items (efficient / funnel actions, turnover actions) drop any item whose "against
   us" number points the other way, and are not written if none is left. The log prints
   "(key not built -- the two sides disagree: ...)". Never write a bullet that argues against its own headline.
   **Exception -- their number alone is a big deal** (12/2: "the delta between 0.43 PPP Allowed in late shot clock
   situations and the .71 PPP Allowed Overall is still a very big deal. But it should be more related to how good they are
   at locking down the opponents when the opponent uses the full shot clock"). When their gap is `_KTV_MU_THEIR_STRONG`
   (10 points = 0.20 PPP) or more, the key is written about THEM from the generator's `alone=` reasoning: their number
   first ("Olivet holds teams to 0.43 PPP (28 Poss) when they use the full shot clock, against 0.71 overall"), then how
   often we end up in that spot ("We get to the late clock on 25% of our possessions"), then what scores best for us
   outside it. Our contrary number goes to the evidence only.
   The "how often" line is said in the direction the headline asks for and set beside the other side's opponents
   (12/2: "we are trying to stay out of the late clock ... talk about how often we stay out of the late clock and compare
   that to Olivet's previous opponents"): "We get a shot up before the late clock on 75% of our possessions, against 89%
   for Olivet's opponents." Scored on their gap alone. Every film matchup key
   (situations, shot clock, press) has an `alone=` version; a new one must too.

16. **A key says WHY the instruction helps, from the data** (12/2: "This first bullet point doesn't state why it would be
   beneficial to play at a lower possession game"). A bare difference ("they play at 76, we play at 70") is only the
   premise; the bullets after it must show the payoff. For pace: each team's record and margin in its faster half of
   games against its slower half (4+ games), and the faster team's transition PPP against its overall. Each reason is
   printed only when it points the same way as the headline (A15).

17. **Team Comparison stats back the keys** (12/2: "the 'Assists 9.8 -- 15.8 (5.9)' is a good indicator that they have
   'Opponent strength: Offensive Ball Movement (unselfish)'"). 83 computes the same per-game team stats as the Team
   Comparison strip (87 `_sb_team_line`) and adds one to every key on its topic (`_TS_SPEC`: assists -> ball movement,
   rebounds -> rebounding, 3P% -> perimeter, turnovers / steals -> pressure, blocks -> paint / zone) when the teams differ
   by 10%+ of the larger number (`KTV_TEAM_STAT_MIN_REL`) and it points the key's way (A15). On a staff Team Strength it is
   the first bullet and becomes the key's measured edge. "Olivet averages 5.9 more assists a game (15.8) than we do."

18. **Lineup keys say how to exploit them / why to use ours** (12/2: "These need additional information as bullet points as to
   how to best exploit their lineups and why we should use our lineups"). `_ktv_lineup_bullets(players, us, label)` adds, from
   tagged film with every one of those players on the floor: what the unit scores and allows against its team's average
   (only when it favours us by `KTV_LINEUP_MIN_GAP_PPP` 0.05+, rule A15), the actions that score best against THEIR unit, and
   the play calls / actions / players that score best with OUR unit. Used by "Attack <their> combo", "Counter with", "Feature
   the". The late-game foul list adds how often each named player is on the floor in the last 5 minutes of close games and
   who ends their possessions then -- only when their clutch film is tagged (`game_situation` "Clutch...").

### B. Layout and wording of the brief
1. The five-card rows (Keys to Victory, offense sections, lineups, Team Comparison) are always visible; everything
   else goes behind ONE "Show the detail" expander. A defense section is NEVER inside a section expander. (11/18, 11/30)
2. **Never write "N tagged possessions" in visible text.** A frequency is "83% of the time, Olivet plays 2-3 Zone"; a sample
   beside a number is "(12 Poss)". No possession counts or "on N tagged" otherwise, except the short counts beside a PPP, written
   "0.97 PPP (30 Poss)". (11/18)
3. American spelling (defense, not defence). Symbols are drawn with CSS, never typed glyphs.
4. Every headline or card is computed through the section's OWN selection (`_offense_rows`), never straight from a
   CSV: `side` names the FILE a clip came from, not whose possession it was. (11/18)
5. Offense tables carry the lineup that runs it most and the best scorers off it. Play calls stay exactly as the
   coaches tagged them (only spelling / ordering merges). (11/9, 11/18)
6. Brief changes must work for every brief kind and keep `87b_brief_check.py` in step: it scrapes the HTML.

7. **Team Comparison has four cards**: biggest of four factors, what we do better, what they do better, comparable opponents. Their
   previous games and the full comparable-opponent tables live in its "Show the detail" (not under the opponent's divider). (12/1)

8. **Layout: CLASSIC is the standard** (12/1: "I actually like the old layout much better, so I will be sticking with the
   classic layout"). The three-level layout below stays available as `BRIEF_LAYOUT = "levels"` but is NOT the default; do
   not move sections behind expanders or cut level-1 content on the strength of it. For reference --
   **Three levels of coaches** (12/1). Level 1 (head coach): only the most important thing in each section is visible
   -- one line or one card. Level 2 (assistants): the supporting detail sits under it, behind "Details" / "Show the
   detail". Level 3: how it was built -- a "How we got this" expander inside the details (evidence, source, method,
   app link). Our own sections sit behind one closed "UW-Whitewater" bar. Any new section or card must fit this:
   decide what is level 1 and push everything else down. `BRIEF_LAYOUT = "classic"` (parser_brief's first cell) brings back the pre-12/1 layout.

10. **No per-key app links** (12/2: "I don't need a link to open individual keys to victory in the app"). Keys in the cards
   and the all-keys table are plain text; only the section-level "All N keys" link stays.

9. **No app links in the body of the brief** (12/2: "Remove the 'Open this matchup...' link and all [the numbered i links]
   from the scouting report and move it to the How this brief was created section"). `footnote()` returns an invisible
   `<!--fn:N-->` marker; `_sb_fn_list` (87, final assembly) strips them and lists every note at `<!--FNLIST-->` in the
   footer's "How this brief was built", named after its section, with "Open this matchup in the app" above the list.
   Player-name links and play-diagram links are content and stay where they are. Never add a new ⓘ or app link to a
   section header -- give it a `footnote()` and it lands in the footer list.

### C. Data rules
1. Never use `is_sample` rows as evidence. Tables built from tagged clips use this season only.
   In 83, filter any `uww_play_calls` read with `_ktv_this_season` (12/2: the "Attack the 2-3 Zone with Flow" key rested
   on 3 possessions from 11/15/2025).
2. Never change a coach's saved answer or an existing Film Tagging batch.
3. A statement about a sample says what it rests on; thin film is said once in the evidence, not repeated.
4. **Exhibitions never count anywhere** -- no stat, record, box score, style match, key or brief. (12/1)
   Tagged film too (12/2: "drop exhibition games from everything built from tagged film"): 02 writes every exhibition it
   drops to `inputs/_exhibition_games.csv`; 47 flags their clips (`exhibition` column in uww_play_calls.csv, matched on
   date + the opponent's first distinctive word) and `season_play_calls` drops them from every play-call / offense table.
   83 (`_ktv_this_season`), 85, 87 (`_pcc_all`, footer), 55d and the app (`_no_exhibitions`: play-call sections, play
   diagrams) leave them out. Film Tagging keeps them. Any NEW reader of uww_play_calls must drop `exhibition` rows.

### D. Writing style (add to this as Corey states it)
1. Short, plain sentences a coach can read at a glance; the instruction first, the reason second.
2. Use surnames for players in running text; full names only where a player is introduced.
3. Say what to DO ("Crash the offensive glass"), not what the data shows.
4. **Say frequencies the way a coach says them:** "83% of the time, Olivet plays 2-3 Zone", not "Olivet mostly plays
   2-3 Zone, 83% of their tagged possessions". Percentage first, then who does what. (12/1)
5. **Comparisons say the gap first, then the number, then what it is compared with** (12/2): "McEwen shoots 16% better
   (65%) than our team average inside the arc", "Madson scores 0.36 PPP more (1.24) than our average early in the shot
   clock", "Castillo turns it over 6% less (9%) than our average" -- NOT "Our best inside the arc: McEwen 65% (13 of 20),
   against 49.4% for the team". One player / play call / action per sentence (each becomes its own bullet).
6. **The headline's premise is the FIRST bullet** (12/2): when a key's headline rests on a fact about the opponent, that
   fact leads, with the staff's own words when the scouting report names it -- "Olivet plays 2-3 Zone 92% of the time on
   defense and they are very active" -- then the numbers that support it. No "(scouting report: ...)" tag after it (12/2).
7. No filler hedges and no analyst jargon (no "regression", "sample", "efficiency"). PPP is fine; coaches know it.
8. **One fact per sentence; never join two statements with ";"** (12/2: "Flow has scored 1.67 PPP against zone; Zona,
   our best call overall, hasn't been run against it yet. These should be 2 different bullet points"). The brief makes a
   bullet of each sentence, so two subjects = two sentences.

### E. Coaching philosophy (Corey: fill in; nothing here yet beyond what he has already said)
- (none yet -- section E is empty until Corey writes a philosophy here; 12/1: the rebounding advice line was removed at his request)
- (Add: how we want to defend ball screens, pace, shot selection, pressing, how we use the bench, what we want
  every key to emphasize. Keys should lean toward these when the data allows.)

---

## 0. "Update all scouting briefs" -- what that means (READ THIS)

There are several kinds of scouting brief. When Corey asks to **update all scouting briefs** (or to change something "in the
briefs"), every one of them must be updated / re-run, and a change to the brief code (`87_build_html_scouting_brief_for_upcoming.py`)
must work for all of them:

| Brief | Built by | Output |
|---|---|---|
| **Upcoming opponent brief** -- our next game. Its *type* is picked automatically (`brief_type_for`, `BRIEF_TYPE = "auto"`): **preseason** (scrimmage / exhibition before the season, on last season's numbers), **first games** (either team has played < `BRIEF_FIRST_GAMES_MIN` = 3 games this season: small samples shown next to last season), **regular** | `parser_brief.ipynb` (`run_parser("brief")`; `REFERENCE_DATE` / `EXTRA_GAMES` in its first cell) | `data\scouting_briefs\scouting_brief_<team>.html` |
| **No-seniors copy** of a preseason / season-opener brief (last season's seniors removed instead of struck through, projected starters) | same run, automatically whenever a strike plan exists | `..._<team>_no_seniors.html` |
| **Team analysis** -- ANY team, this season, NO UW-Whitewater sections (no banner/matchup, keys to victory, head-to-head, team-stat comparison, what-to-play, two-for-one, needs-tagging, and nothing after the UW-WHITEWATER divider; the late-game foul list stays) | `parser_analysis.ipynb` (`run_parser("analysis")`; `TEAM`, `SEASON`, `REFERENCE_DATE`, `TEAM_URL`) -- one run per team | `F:\Backups\uwwmensbball_analysis\<Team>\scouting_briefs\scouting_brief_<team>.html` (fallback `data_analysis\<Team>\`; `ANALYSIS_DIR` overrides). Works on a copy of `data\` (table files + saves, logos, photos, brand), so the app's data is never touched |

So "update all briefs" = run `parser_brief` for the upcoming game AND re-run `parser_analysis` for every team that has a
folder under the analysis directory (list the folders; ask Corey if unsure which teams he still wants). Run
`parser_models` first if film/tags changed. Analysis mode is `ANALYSIS_MODE` in 87 (`_an` state in `add` / `section` /
`divider`) and `_pm_analysis_setup` in `00_parser_modes.py`; only the parser's CURRENT season works (past seasons stop
with a message -- their FastScout files are in `inputs_<season>`).

Brief data rule (11/9): once the season has switched, every table built from tagged clips (play calls, situations, the
offense breakdowns, screen coverage, ball-screen defense, coach notes, passing) uses **this season's clips only**
(`season_play_calls` in 47, `BRIEF_THIS_SEASON_ONLY = True`). `play_calls` itself keeps every season for Film Tagging,
tracking and the models.

---

## OPEN ITEMS -- the one list (checked against the code and data 12/24/2026)

Corey asked for this list 12/24. Keep it current: add here when something is put off, delete the line when it is done. Older "open" /
"next" notes further down are history; this list wins.

**Ball-screen coverage model**
1. **Close-up pictures of the screen -- built, ON HOLD** (Corey 12/24: "Let's hold off on the close-up run"). `COVERAGE_CLOSEUP_MINUTES = 0` in
   parser_models. To pick up: set 240 for one overnight run (4-5 h for all ~350 tagged coverages; clips are kept), read "learned from:" on
   the `[coverage model]` line, then retest with the saved crops (V-JEPA 2 or another motion model; a learned screen picker).
2. **Positions instead of pictures (step 3) -- tested twice 12/27 (73 marked, 65 with the men), WAITING ON MORE MARKS WITH THE THREE CLICKS.** Coaches mark in Tagging Ball
   Screens Model Feedback > "1. Mark when the screen happens": time, man with the ball, screener's man. ~300 needed. Each parser_models run measures
   new ones by itself (COVERAGE_MEN_MINUTES = 45, ~25 s a clip); leave COVERAGE_CLOSEUP_MINUTES = 0. See the 12/27 "player positions" entry.
   DECIDED, do not raise again unless Corey does: the ~400 ball screens saved in Film Tagging with no coverage are NOT reopened.

**Waiting on Corey**
3. Film Tagging dropdown Sheet: Play call, Play call subcategory and Ball screen coverage not marked Keep / Remove yet.
4. "Hawk" (10) and "Hawkeye" (12): the same set? If so, PLAY_CALL_RENAMES.
5. Man-to-Man on 100% of Coe's / St. Norbert's tagged defense: real, or the Film Tagging default?
6. Shooting-foul tendencies rank 75-79 on 7-11 fouls: offered a small-sample discount.
   Also: "Jam" is taught as Flat Hedge and "Ice" as Drop for the screener's man (COVERAGE_BIG in 53) -- my reading, not confirmed.
7. parser/inputs/uww_clip_frames.csv is still tracked (`git rm --cached` was undone) and over 100 MB: a commit that includes it cannot be pushed.

**Not looked into / not fixed**
8. UWW @ Carroll 11/7 is in the data under two codes: WWW@CAR (167 clips) and UWWhitewater@Carroll(WI) (24). Possible double counting.
9. 88 Coe clips have no Team value and are assumed to be offense.
10. A player FastScout leaves out of its subs is missing from the five-man units (his points are put back).
11. Player tracking names 26% of floor spots (the brief needs 50%), so per-player film reads stay off.
12. 47_play_calls takes ~9 of a brief run's minutes; per-game caching was the idea.
12b. DONE 12/26 (47): clips carry the real game clock (see the 12/26 "Correct everything" entry). First real run still to be checked.
13. Games not played yet log "no Synergy video link ... posted a day or two late": should say "not played yet".

**Housekeeping (needs Corey's yes)**
- requirements.txt does not pin Streamlit, and the app uses two things Streamlit says it will remove (`use_container_width`,
  `st.components.v1.html`). They still work in 1.65; a later release could break the app on a redeploy. Pin it, then replace them.
14. .git is 27 GB: every old clip video is in it, and the videos branch now keeps its history (VIDEOS_FLATTEN off).
15. 132 `.ipynb_checkpoints` / `.pyc` files are tracked in git.
16. 87 clean-up from the 11/14 audit: unused functions, `_sb_has_text` defined twice, two near-copies of the offense section, silent excepts.

**Built, not seen in a real run yet**: the 12/24 changes to 53 / 55c / 55g / 90; the 12/23 formation / play-call and by-hand drive lines on the
Coe and St. Norbert briefs (they are in the UW-Oshkosh one).

---

## 1. What the project is

- **Parser** (`parser/`): reads FastScout pages, play-by-play, Synergy exports and the coaches' tags, then writes CSVs and the HTML scouting brief into `data/`.
- **Streamlit app** (`streamlit_app.py`, repo root): the coaches' app, deployed on Streamlit Community Cloud straight from GitHub. It shows only what's in `data/`, so **nothing changes in the app until Corey commits and pushes**.
- **Coaches**: Corey, plus Coach Jake, who does most of the Film Tagging in the app.

### Repo layout (Windows, on the external F: drive -- moved off C:/OneDrive 11/17)
```
F:\uwwmensbball\                 (was C:\Users\frits\OneDrive\Documents\GitHub\uwwmensbball)
  streamlit_app.py            the app (~1.2 MB)
  data\                       everything the app reads (CSVs, play_tag\, play_review\, scouting_briefs\)
  data\play_review_saves\     coaches' saved answers (also on the git branch 'saves')
  parser\
    parser_nb.ipynb           ALL settings + one cell per section (Corey never opens it directly)
    parser_models.ipynb       job: run_parser("models")  -- tracking, court, jersey reader, tag model, checks
    parser_tagging.ipynb      job: run_parser("tagging") -- new Film Tagging batches, fast
    parser_brief.ipynb        job: run_parser("brief")   -- scouting brief + app data (game from parser_models' saved REFERENCE_DATE)
    parser_analysis.ipynb     job: run_parser("analysis") -- team analysis brief, no UWW sections (see section 0)
    parser_lib\NN_*.py        the code for each section (run_section("NN_name"))
    parser_lib\00_parser_modes.py   the job definitions (which sections each job runs, quiet mode)
    inputs\                   FastScout pages, rosters, logs (inputs\_logs\<job>_<time>.log)
F:\Backups\uwwmensbball_tracking\           Synergy Editor exports (one folder per game, 3-5 GB each)
F:\Backups\uwwmensbball_tracking\_tracking\ tracking files (TRACK_DIR) -- moved off C: on 11/2
```

### How Corey runs things
- He runs **only the three job notebooks** (models / tagging / brief). They execute `parser_nb.ipynb`'s cells from disk, so a setting change goes into `parser_nb.ipynb`. Don't tell him to open or reload it.
- All three jobs run in **quiet mode**: one "done" line per section, one live status line, and lines matching the job's `quiet_show` printed as they happen. Everything else goes to `parser\inputs\_logs\<job>_<YYYYMMDD_HHMMSS>.log`. **To analyze a run, stage the newest log and read it.**
- Sections 01-45 (the "core") are skipped on a re-run in the same kernel when nothing they read changed. The fingerprint includes the date and each section file's mtime.
- After a run: commit and push `data/` (plus `streamlit_app.py` when it changed) in GitHub Desktop.

---

## 2. How to work on his files (important)

- Corey's computer is reached through the `mcp__remote-devices__*` tools. **`device_bash` IS available now** (since 11/3):
  his repo is mounted at `$HOME/mnt/uwwmensbball`. Edit files IN PLACE there with a python read-modify-write
  (`assert s.count(old) == 1`), then check syntax with `python3 -c "import ast; ast.parse(open(f).read())"`
  (`py_compile` can fail with an I/O error writing `__pycache__` on the mount). Don't stage files just to edit them.
- `F:\Backups\uwwmensbball_tracking` is connected but often does NOT mount in `device_bash`; use `device_list_dir` /
  `device_stage_files` for it.
- Deleting needs Corey's approval (`device_request_delete_permission`); otherwise `mv -n` into a `_to_delete` / `_wrong_season_scrapes` folder.
- To analyze a run: newest `parser\inputs\_logs\<job>_<YYYYMMDD_HHMMSS>.log`, grep it (see section 6).
- Write `CONFIRMED CHANGE (requested: "...")` or `CONFIRMED BUG (fixed; ...)` comments at each change, quoting Corey. The whole code base does this; keep it up.
- Prefer verifying against real data (the log, the CSVs in `data\`, `inputs\`) over guessing.

### Standing rules from Corey
- **"I do not want anything you do to effect the games and clips that are currently in the film tagging section."** Never break or rebuild existing Film Tagging batches or saved answers. Saves on the `saves` branch must still count.
- Keep answers concise. Explain what changed and what he needs to run.
- Derived content is computed in the parser and exported as CSVs; the app only renders it.
- **Every brief problem found by reading becomes a brief-check rule** (12/17, Corey: "document that it should continue to add new
  things to flag in the future"). When a review finds something a rule could have caught, fix the cause AND add a rule to
  `_BC_RULES` in `parser_lib/87b_brief_check.py` (a function `(body, text, short, data_dir, B) -> [(severity, check, detail)]`,
  with the date and the example that prompted it). Each run's log then lists its own problems (`!! [consistency] ...`) --
  read those before reading the brief.
- (12/14) **"Remember that any place that you think we need to have a coach tag some possessions in synergy (if we don't
  have it in film tagging), then we should be helping inform our tagging coach on what to do."** Whenever the brief (or
  the app) can't say something until possessions are tagged, it must tell the tagging coach exactly what to tag: how many,
  in which games, ranked by what matters most, with the Synergy arrow for games that aren't in Film Tagging and the red
  Film Tagging arrow for the ones that are (the "Unknown until tagged" lines on the KTV cards are the model).

---

## 3. The 11/2 incident (know this so it never repeats)

- `parser_nb.ipynb` on his computer got replaced by a **weeks-old copy**, probably from an editor tab holding a stale buffer. That copy had no `TRACK_DIR` and the Wheaton scrimmage as the upcoming opponent.
- The tagging run then:
  - looked for tracking files on C:, didn't find the `_reset.json` marker, and **re-ran the one-time tracking reset**;
  - deleted the tag-model files in `inputs\_tag_model` and the jersey-reader `.pt` / `reads`;
  - moved the court calibrations to `_before_reset`;
  - wrote a new reset time, so all Film Tagging saves were "set aside";
  - emptied the Carroll@Elmhurst batch.
- Restored:
  - the notebook (good copy committed);
  - `inputs\_tracking\_reset.json` → `{"id": "2026-10 restart on 1920 Synergy exports", "at": "2026-10-14T02:47:38+00:00"}`;
  - 8 court calibrations moved back.
- Corey discarded the `data/` changes in GitHub Desktop.
- **The tag model and the jersey reader need to retrain** on the next `parser_models` run. It's slower once.
- If anything looks like a reset happened again, check the `Tracking reset (` line in the log and the `_reset.json` files on both C: and F:.

---

## 4. Current state (Nov 9, 2026 -- see section 10 for Nov 14: the upcoming opponent is now Elmhurst, REFERENCE_DATE 2026-11-15)

### Season / opponent
- **Season 2026-27** (`SEASON = "2026-27"` in parser_nb; the switch moved 2025-26 FastScout files to `parser\inputs_2025-26`
  and copied last season's tables to `data_2025-26`). `REFERENCE_DATE = "2026-11-8"` in parser_nb AND in parser_models' first
  cell -> upcoming game **Ripon Red Hawks, Home, Nov 14 2026**. `EXTRA_GAMES = []`.
- UWW's first game: **@ Carroll, Nov 7 2026** (Synergy game `6ac6ee2d34559f81e3ab11c7`). FastScout had not posted its score /
  play-by-play as of 11/9, so the brief has no UWW season stats yet (many sections were made to handle empty tables).
- Ripon's first game: vs Elmhurst Nov 7 (Synergy `6abc2667a50466db6de75137`) -- exported from Synergy 11/9 for Film Tagging.
- Ripon's scout report not posted on FastScout yet.
- `FRAMES_STOP_IGNORE_GAMES = ["2025-11-07 WWW@RIP"]` (last season's Ripon game: Synergy page has only 175 clips).

### parser_models first cell (options passed to run_parser)
`TRAIN_MODELS`, `DO_PLAYER_TRACKING`, **`PLAYER_TRACKING_TYPE`** ("Starters" = 3 frames of the first clip until all 10
starters are placed; "5 Clips" / "20 Clips" per run after that), **`PLAYER_TRACKING_GAMES`** (replaces parser_nb's list;
currently WashU 11/7/25, Beloit@Carroll 11/12/25, `"11_7_26 UW-Whitewater @ Carroll (WI) Pioneers"` -- add each new game
here), `DO_FILM_TAGGING`, `FILM_TAGGING_SUGGESTIONS`, `ADD_GAMES`, `REOPEN_PLAYS`, `BANK_GAMES` (Platteville vs Thiel
`6aee1d6c9e04633c52349e89`; La Crosse vs St. John's commented out).

---

## 5. Key settings (parser_nb.ipynb)

| Cell | Settings |
|---|---|
| 2 | `EXTRA_GAMES` (upcoming game), `SEASON` |
| 108 (46 frame capture) | `TRACKING_RESET_ID`, `SYNERGY_EXPORT_DIR = F:\Backups\uwwmensbball_tracking`, `TRACK_DIR = F:\...\_tracking`, `PLAYER_TRACKING_GAMES`, `VISION_TRACK_FPS_TRACKING = 8` |
| 120 (50 tracking) | `TRACK_*` settings, `TRACK_HOLD_AT_CLIP = 8`, `TRACK_DIR = globals().get("TRACK_DIR") or ...` |
| 125 | `COURT_*` |
| 133 (55c play review / tagging) | `PLAY_REVIEW_*`, `PLAY_TAG_*`, `PLAY_TAG_INCLUDE_TRACKING_GAMES = True` |
| 202 (87 brief) | `ROSTER_LAYOUT = "table"`; optional `BRIEF_FILM_ON_FILE`, `BRIEF_FULL_BENCH_OPENER`, `PROJ_STARTER_POS_PENALTY` |

---

## 6. Useful log lines to grep

- `Film Tagging:` and the indented `YYYY-MM-DD ... clip(s) tagged` lines: batches and progress.
- `[saves]`: which saved review files were read.
- `Film on <team>:` (55e): film quality.
- `Tracking reset (` — **should never appear again**.
- `Struck through N ... senior(s)` and `Wrote ...scouting_brief_...html` (87).
- `[roster] <team>: 2026-27 roster -- N returning player(s) updated, M new player(s) added` (21).
- `[synergy]` (lookup, lineups), `[bank]`, `[export]` (Synergy Editor), `[export lineups]` (FastScout fallback).
- `This season only (2026-27): N of M clip(s)` (47), `ANALYSIS:` (parser_analysis setup).
- `[tracking] player model bank:` / `player-model backfill:` / `TRACK_NEW_GAME_PACE =`.


---

## 7. What was built Nov 3-9, 2026

**Synergy (no FastScout needed)** -- `46_frame_capture.py`
- `_syn_lookup` / `_syn_fill_video_urls`: a played game with no video link on FastScout is found on **Synergy's Games page**
  (`apps.synergysports.com/basketball/games?leagueId=...&seasonId=...&competitionKeys=<league>:ALL&teamAId=<team>&view=1`):
  our team id from `/api/users/getme`, season id from the seasons list, opponent team ids from UWW's games. Cache:
  `inputs\_synergy_ids.json`. `SYNERGY_LOOKUP = False` turns it off. Nothing is hard-coded (Corey: don't hard-code games).
- Every looked-up / banked game saves **both fives on every possession** from Synergy's `api/games/<id>/events`
  (`offensiveLineup` / `defensiveLineup`) to `inputs\_bank\<id>_lineups.csv`; starters = first possession's fives.
  47 attaches them (`_syn_attach_lineups`, matched by Synergy description, else half + clock + team).
- **Coach-tagged Export.csv games with no video** (e.g. `F:\...\STOUT\Export.csv` = Calvin @ UW-Stout 11/7/26): merged into
  `uww_plays.csv`; `_syn_export_lineups` gets their fives from Synergy; FastScout play-by-play fallback in 47
  (`_export_pbp_lineups`). They count for an opponent's brief when that team is upcoming.
- Banked games (`BANK_GAMES`, ID only): date / label / "for" looked up; Synergy starters + lineups; FastScout pbp fallback.
- Synergy Editor export box close (`_sst_close_export_box`) and cache clear (`_sst_clear_cache`, `SYNERGY_CACHE_DIR`) were
  still NOT confirmed working on 11/9: the close now searches inside the Editor window and dumps
  `inputs\_synergy_export_done_window.txt` on failure; the cache step prints Synergy folder sizes. Check after the next export.

**Season switch to 2026-27** -- 02 now switches FastScout's season selector when a team page opens on the wrong season
(`season=26` asked, `25` served); `_extra_find_team_url` forces the current season on links from old schedule files.
Bad wrong-season files went to `inputs_2025-26\_wrong_season_scrapes`.

**Player Number Tracking**
- Starters check: `PLAY_REVIEW_STARTERS` now defaults True (it was off while tracking waited on it -> stuck at clip 2);
  `STARTERS_PICTURES` (3 frames); Synergy starters prefilled for banked games; named "no box" rows count.
- `_NameNums`: jersey lookup ignores punctuation ("Greg Smith, Jr." = "Greg Smith Jr." = #42).
- Roster lists ignore Synergy's "1 Pts" (and-one) as a fake player.
- Player / not-a-player model now trains on **every game's checks ever** (`_tracking\player_model_bank.csv`); old checked
  clips are backfilled ONLY when their detections are already saved (`TRACK_BANK_BACKFILL`, `_MAX` 150) -- the first version
  ran the CPU detector on 8,589 frames (~3 h); don't repeat that.
- Jersey reader: `JERSEY_READER_MIN_ANSWERS` 6 -> 20 (it named players wrongly on 9 answers), `JERSEY_TRAIN_MIN_NEW` 150 -> 40.
- Detection runs on CPU (~1.5 s/frame); Corey's PC has 8 GB RAM (kernel died at 96% memory; he raised the page file).

**Brief / app data**
- Empty-season fixes (no UWW pbp/stats yet): 36 typed empty pbp, 44 numeric clock, 70 expected box skipped (empty
  projected tables), 80 `reindex`, 86 empty player lines, 11 margin "n/a".
- Offense breakdown / coverage tables, passing card, reads-to-roster etc. from earlier in the week (see the code comments).
- (SUPERSEDED 11/14, see section 10: the save / read code was missing and parser_brief now has its own REFERENCE_DATE.) `REFERENCE_DATE` / `EXTRA_GAMES` are set ONLY in `parser_models`' first cell (11/12, Corey's request). parser_models saves them to `parser\inputs\_upcoming_game.json`; parser_brief / parser_tagging read that file (00 `run_parser`), applied at 00b, replacing parser_nb's. parser_analysis still sets its own team.
- Offense tables (11/9, Corey: "All of the offensive tables within briefs needs to also include the 5 person lineup that runs it most and any players that are best at scoring off of it"): `uww_offense_breakdown` has `top_lineup` / `top_scorers` on every situation / formation / play-call row (47 `_top_lineup`, `_top_scorers`); 87 `_offense_breakdown_card` shows them under each PLAY-CALL row ("Runs it:" / "Scores:") -- never on the "All" rows: Corey wants the All rows' Actions column empty. Applies to every brief kind (ours, theirs, analysis). Any NEW offensive table in a brief must carry the same two lines.
- Offense-table play-call flags (11/10, Corey: "Flag based on that row's own numbers"): 87 `_row_flag` rates each play-call row on its own possessions / PPP -- often = at least the median possessions of the table's play-call rows, efficient = >= the table's own team PPP (from its situation rows); 2+ possessions theirs, 3+ ours. The season-wide flags (`_SB_PC_FLAGS`) and the "Scored here" flag are no longer used in that table.
- Offense tables are collapsible (11/11): the full situation > formation > play-call table sits in `<details class="ob-det">` ("Show the full table"), closed by default; the summary bullets stay visible above it. A small script in the brief's <head> opens every <details> before printing.
- TEAM STATS (11/11): on preseason / first-games briefs, "UWW last season" and "<OPP> last season" rows (grey italics, from LAST_SEASON_DATA_DIR via `_sc_line`) under this season's two rows; the separate THIS SEASON vs LAST SEASON section is off (`BRIEF_SEASON_COMPARE_TABLE = True` brings it back). TEAM STATS now shows even when one team has no stats yet.
- TOP LINEUPS (11/11): five-man table = top 2 by each of MIN, +/-, per 40, PPP, 3P% (+ the five on the floor for the most tagged possessions, which replaced the "Be aware of" bullet), top-2 values bold (no "Why" column) (87 `lineups_table`, `_picks`); top scorers on tagged plays printed under it (`uww_offense_summary` kind "scorers"). 86 `_gp_pc` ("What they run") is this season only. `PLAY_CALL_RENAMES` also has "Ripon Motion #2".
- Offense summary bullets (11/10): above every offense table, a few bullets -- each of the 3 most-used half-court formations (top play call, main action, best play call), most successful play calls / actions (2+ poss, above team PPP), the five to be aware of + top scorers, the ball-screen defense their opponents played with PPP, and "do the same / do differently" (lowest / highest PPP coverage). Built in 47 `_summary` -> `uww_offense_summary.csv` (`OB_SUMMARY_MIN_POSS` = 2); 87 prints them (`ul.ob-sum`). Every brief kind gets them. 87 prints ONLY the formation and success bullets (Corey removed the "players", "defense" and "advice" lines, 11/11).
- Offense table coverage lines (11/10): no separate coverage rows -- every coverage folds into its play-call row as "Switch 2 (1.50) · Drop 1 (0.00) · No coverage tagged 6 (0.67)" in the ball-screen / off-ball columns (87 `_onecov`).
- **Play calls stay exactly what the coaches tagged** (11/10, Corey: "remove any of that code so that it stays what the coaches tagged it. I will find a different way to group them later"): 47 `_pl_motion_detail` no longer renames Motion calls ("RIPON MOTION #3" stays); it only fills `play_call_family` for the Motion breakdown table. 53 `label_play_call` = the coaches' play_set; 55c no longer turns predictions / the answer list into "Motion". Don't re-add grouping unless Corey asks.
- Play-call names that differ only by capitals / spacing ("BLOB #1" vs "Blob #1") are merged to the most-used spelling for every season (47 `_pl_merge_spellings`, before all summaries). Since 11/10 it also covers FORMATIONS and matches ignoring capitals, spaces and hyphens/punctuation ("I Form" = "I-Form" = "Iform"; "41" = "4 1" = "4-1" = "4- 1"); a formation of only dashes / "none" = No Formation. A note in brackets and the word "option"/"opt" are ignored too ("Ripon Motion #2" = "Ripon Motion Option #2" = "RIPON MOTION #2 (RICKY)"); ties go to the spelling without brackets. Corey's own renames go in `PLAY_CALL_RENAMES` (47; override in parser_nb): {"RIPON MOTION": "Ripon Motion #1", "Ripon Motion left": "Ripon Motion #1"} -- add new ones there when he asks. Corey wants such near-duplicates always combined in the briefs.

**App -- Film Tagging (11/9)**: blocks of `FT_SAVE_EVERY` = 10 clips drawn ONCE in one form (`st.container(key="ftclip_<n>")`); a script in the browser shows one clip at a time with a floating purple Previous / Next bar, Enter = next, space = play / pause -- NO server rerun between clips (Corey: Enter must not refresh). The 10th clip's Next clicks "Save clips a-b" (the only refresh) and opens the next 10. "Clips" list picks a group (\u2705 = saved).

**Corey's open items (11/9)**: Ripon brief needs UWW + Ripon this-season film tagged; Carroll player checks at "5 Clips";
delete the old `data_analysis\UW_Stout_Blue_Devils` folder in the repo (superseded by F:); first `parser_analysis` run for
UW-Stout not finished yet.

---

## 8. History: state on Nov 2, 2026 (superseded by sections 4 and 7)

### Season / opponent
- The parser is on the **2025-26** data (SEASON "auto"; UWW hasn't played 2026-27 yet). `EXTRA_GAMES` sets the upcoming game: **Carroll (WI) Pioneers, Away, real date Nov 7 2026** (UWW's 2026-27 opener). Run date is 2026-3-8.
- The brief type is **first_games → "SEASON OPENER BRIEF — FIRST GAMES"**, with last season's seniors struck through (`strike_seniors_plan`, `STRIKE_LAST_SEASON_SENIORS = "auto"`).
- Rosters: Carroll's 2026-27 roster page has been merged (`source = "... (new season)"`, `class_year_prev`). **UWW's 2026-27 roster is NOT merged yet**, so only graduated seniors can be dropped for UWW.

### Player Number Tracking — PAUSED
Corey said it's "good enough" for now; don't test more unless he asks.
- Game: `PLAYER_TRACKING_GAMES = ["11_7_25 Carroll (WI) Pioneers @ Washington-St. Louis Bears"]`. It gets 8 fps frames.
- Held at clip 8 (`TRACK_HOLD_AT_CLIP = 8`). Re-check pictures exist for clip 1.
- Last results:
  - jersey vote 10/11;
  - following 9/9;
  - all 1,072 frames on the court;
  - guess accuracy about 61%;
  - player model still needs 15 not-a-player labels (has 10).
- Main tracking code: `50_player_tracking.py` (~390 KB), `51_court_mapping.py`, `55c_play_review.py` (play review + Film Tagging), `48`/`49` (jersey reader), `46` (frames / exports).

### Beloit @ Carroll (11/12/25) — set up 11/3 for Film Tagging + Player Number Tracking
- `PLAYER_TRACKING_GAMES` now lists WashU AND `"11_12_25 Beloit Buccaneers @ Carroll (WI) Pioneers"`. Being listed is what gets it captured and exported, even outside the `VISION_RECENT_GAMES` window; `VISION_ONLY_GAME` stays None.
- New `ptg_setting()` in 46: `TRACK_HOLD_AT_CLIP` and `PLAY_REVIEW_RECHECK_CLIPS` can be dicts per game. They are now `{WashU: 8}` and `{WashU: [1]}`, so WashU stays paused and Beloit moves on.
- `PLAY_TAG_INCLUDE_TRACKING_GAMES = True`, so Beloit also gets a Film Tagging batch (Carroll's offense first).
- Next steps for Corey: run `parser_models` (Synergy export up to 90 min) → court calibration in the app if asked → starters check on clip 1 → player checks (one clip at a time, `TRACK_NEW_GAME_PACE`).

- 11/3 fixes:
  - A `_scout` file no longer counts as a played UWW game in `01._auto_reference_after_last_game` or `00b._ss_data_season`. The new 11_7_26 report had made the run date 11/8/26, shown "Season: 2026-27" and dropped EXTRA_GAMES. No files were moved; there is no `_season.json`.
  - 11: a report with "-" totals (written before any games) is skipped instead of crashing.
  - The Beloit export worked (178 clips, `Beloit@Carroll(WI) - Nov 12, 2025` on F:).

### Film Tagging
- Built by `parser_tagging` (55c `tag_queue`). Only "this run's" games get batches (`PLAY_TAG_RUN_ONLY`): the upcoming opponent's games plus our most recent game.
- Opponent games: the scouted team's offense first, then the rest once saved. UWW games: offense, then defense. The app shows 20 plays per page.
- `PLAY_TAG_INCLUDE_TRACKING_GAMES = True` (cell 133) now puts Carroll@WashU into Film Tagging too.
- Latest progress:
  - Carroll@WashU 0/221 (105 Carroll offensive plays in the batch);
  - Carroll@Elmhurst 82/160 (1 offensive play left, then 78 more);
  - UWW@WashU (3/7/26) 122/167.

### Scouting brief (`87_build_html_scouting_brief_for_upcoming.py`, ~335 KB) — what changed on 11/2
1. **"Film on file" line removed** from page 1. `BRIEF_FILM_ON_FILE = True` brings it back.
2. **"Who to attack"** (2-for-1 Attack/Avoid, `uww_two_for_one_attack`) moved from the Two-for-One section to the first read line of each opponent player in the roster. Struck seniors are skipped.
3. **Two copies for scrimmage / season-opener briefs** (whenever a strike plan exists):
   - `scouting_brief_<team>.html`: unchanged, seniors struck through.
   - `scouting_brief_<team>_no_seniors.html`: made by `_sb_drop_struck()`. It removes struck rows, items, keys (renumbered) and names with their "(n)", and changes the banner to "left out".
   - The app's Game Plan tab has two download buttons.
4. **Whole bench** in those briefs (`_sb_full_bench`, `BRIEF_FULL_BENCH_OPENER`). Adds "Bench — limited minutes", "Bench — no minutes" and "Bench — never played" (names from `uww_roster_no_minutes`).
5. **No-seniors copy always shows 5 starters** (`_no_senior_roster`):
   - Returning starters are untagged.
   - Each graduated starter's spot goes to the returning player of the **same kind** (guard / wing G/F / forward / big). Big = C, or a Post Scorer / Roll & Cut Big / Anchor Big role.
   - The best mpg wins, minus `PROJ_STARTER_POS_PENALTY = 6` minutes per step away from the right kind.
   - Tagged with a yellow **Projected starter** chip; first read "Projected starter — X minutes a game last season".
   - Players not on a new-season roster are treated as gone.
   - Drawn twice in the HTML between `<!--NS:strike-->` / `<!--NS:remove-->` markers; the run block keeps the right one in each file.
   - Carroll: McKenna, McNabb, Estepp + Tarjan (for Lamar Smith) + Greg Smith (for Naber). UWW: Madson, Marino + McEwen, Chestnut, Lukenbill.
6. **Roster table layout**: each player gets a purple **bio bar** row (#, pos, height, class, Off/Def roles; his name is hidden in it so strike / remove handle both rows), then his row with the **photo above the name**. No Bio column. **UWW has no Late game foul column** (10 columns vs the opponent's 11).
7. **Below-minimum lines** ("under the 6-attempt minimum for a shooting read") replaced by a red `*` after the name and one legend line at the bottom of the roster.
8. **Opponent bios / photos** fall back to the live roster (`_opp_ros_bio`) when a player isn't in `uww_opp_personnel` (fixed Nolan Groh and other freshmen with no photo).

### Other fixes on 11/2
- `21_roster_pages.py`: roster lines with a comma in the name ("GREG SMITH, JR.") were skipped entirely. Now commas are allowed and new/old seasons match ignoring Jr./Sr./II/III (`_ros_match_key`).
- `00_parser_modes.py`: `parser_tagging` now runs quiet like the other two jobs.
- `README.md` (repo root) now has step-by-step instructions for bringing a new game into Film Tagging and Player Number Tracking (worked example: Beloit @ Carroll, 11/12/25), including the player-check options.
- `41b_offensive_roles.py` (offensive roles):
  - A ball handler must also create for others: `ROLE_BALLHANDLER_MIN_AST` = 0.15 assists per possession. Non-creators go on through the scoring roles (Madson → Slasher, Bara → Off Screen Shooter; 11 players changed in total).
  - One team under two names ("UW-Whitewater" / "UW-Whitewater Warhawks") is merged when the names overlap and they share players (`_or_team_canon`). Possessions and assists in a game that's in both files are counted once.
  - Not seen in a real run yet.
- **Upcoming game's own scouting report** (Carroll 2026-27):
  - `BEFORE_SCOUT` setting (cell 2, now "no"; it was hard-coded "yes" in 01).
  - `02._extra_game_scout_report()` downloads the EXTRA_GAMES game's report from the opponent's NEXT-season documents page, matched on `real_date`, as `11_7_26 UW-Whitewater @ Carroll (WI) Pioneers_scout.html`. If none is posted yet it re-checks after `EXTRA_SCOUT_CHECK_HOURS` (6; cache `inputs\_extra_scout_check.json`).
  - 08 keeps two reports per opponent:
    - `scout_reports` = the past game's report, so 11 / 12 pair keys with that game via `all_game_plans_history`;
    - `scout_reports_upcoming` = the new one.
  - 10: `all_game_plans` (uww_opponent_game_plans) uses the new report and gains a `report_date` column.
  - 09: player notes and keys to defending come from the new report, matched by name; new players are added with no jersey.
  - 87: no "2025-26" tag on staff keys when `report_date` is this season.
  - Not seen in a real run yet.
- Known cosmetic issue: the quiet `!!` match also shows the coaches' "ATTACK THE PAINT!!!" key lines. Harmless; could use `^\s*!!`.

### Not verified yet / waiting on Corey
- Corey had not yet re-run `parser_brief` after the last three brief changes (asterisk legend, Groh photo, UWW foul column). Check the next brief log and HTML.
- UWW's own tracked game (3/7/26) shows "players named <NA>%" in the film quality line since the reset. It was noted to Corey but not fixed.

---

## Play diagrams (app upload → brief)
- App: Analytics > Play Diagrams lists this season's tagged play calls per team; coaches upload one image per play. Saved to the saves branch as `data/play_diagrams/<teamkey>__<playkey>__<YYYYmmdd_HHMMSS>.<ext>` (newest wins).
- Parser: the saves fetch in 47 copies new files into `<data>/play_diagrams`.
- Briefs (87, every kind incl. no-seniors and analyses): collapsed "Play diagrams (N)" `<details>` under each offense table, most-run play first, images embedded as JPEG base64.
- Key rule must match in both places: app `_pd_key` == brief `_sb_pd_key` (lowercase, drop bracket note and "option/opt", keep a-z0-9#, `#`→`n`).

## Synergy-tagged UWW titles (47 `_pt_normalize`)
- A title starting with a play-call word (motion/flow) then "-" pieces = no formation, that play call, every piece an action: "motion-ds-straight cut-ghost: m2m" → Motion(ds, straight cut, ghost). "Straight Cut" added to `_PT_EXTRA_ACTIONS`.
- Offense table: 47 writes level="action" rows after each play call (own poss, PPP, top_lineup, top_scorers, cov_ball, cov_offball). 87 shows the play-call row as "All" (poss, PPP, flag only) and lineup/scorers/coverages on the action rows.
- Same rule for a named set first ("snap 30-bs", "twins left-bs" -> Snap / Twins + Ball Screen, No Formation) when every piece is a known action. "Twins" is a set (play call), not a formation, in _PD_SETS.
- Above the full table: collapsed "Play call summary" (play call, poss, PPP over all situations/formations).
- UWW: "No Play Call" is reported as "Flow" (47 offense breakdown; only for Whitewater rows).

---

## 9. What was done Nov 13-14, 2026

### Season / opponent
- `REFERENCE_DATE = "2026-11-15"` in parser_models -> the upcoming opponent is **Elmhurst (Nov 18)**, on purpose. Corey: "we
  have done enough scouting for Ripon". So the Ripon game (Nov 14) counts as played; its Synergy export fails until it is.
- Film Tagging batches dropped because they weren't "this run's" games (UW-Oshkosh@UWW, Carroll@Elmhurst 2/24/26,
  UWW@WashU 3/7/26, UWW@Ripon 11/7/25): Corey said that's fine ("we have moved on"). Saved answers are kept. Don't restore them.

### ADD_GAMES takes a FastScout link (00_parser_modes.py, 46_frame_capture.py)
- `ADD_GAMES = ["https://fastscout.fastmodelsports.com/teams/<team>/games/<game>/boxscore?..."]` (or `"fastscout:<game>"`)
  becomes a BANK_GAMES entry `{"fastscout_url": ...}` (`_fs_game_key`). 46 `_bank_resolve_fastscout()` opens the page once a
  run, takes the Synergy ID from a Synergy video link, or -- FastScout box scores usually have NONE -- reads the two teams and
  date from the page and finds the game with `_syn_lookup`. Kept in `inputs\_bank_games.json` under `"_fastscout"`.
- Bugs fixed: the options run before EVERY section, so the link was appended 33 times (run looked stuck at 46) -> de-duplicated;
  `bank_game_for` only matched a banked game's "for" team, so a game between two teams we don't play (no "for") got no
  Film Tagging batch -> with no "for", either team in its label matches; `_bank_fill` overwrote the Synergy starters -> merges.
- Used for **Franklin @ Hope, Nov 7 2026** (Synergy `6ab818207c04d5284e260158`): exported, 212 clips, Film Tagging batch.
  It is "Other" (no brief) since neither team is on our schedule.

### Synergy export box (46 `_sst_close_export_box`)
- The box is its own window "Export: <game>" (class `ExportMediaDialog`) whose buttons are an unnamed X
  ("Avalonia.Controls.StackPanel") and "Cancel" -- no "Close" button, which is why it never closed. Now: once no
  "Processing: Clip a of b" with a != b is shown, the window is closed (WindowPattern.Close, else the X). NOT yet seen working:
  check the next export's log for `[export] closed Synergy Editor's export box`. Corey closes Synergy himself otherwise.

### App -- Film Tagging (streamlit_app.py)
- `FT_SAVE_EVERY = 20` (was 10): Enter / Next goes through 20 clips, the 20th saves them and opens the next 20.
- Hot keys (browser script in the Film Tagging block): Enter = next (save on the last); Space = play / pause (stops a rewind);
  **M = 2x speed toggle; N = rewind at 2x toggle** (N again or Space stops); speed resets on a new clip; keys ignored while
  typing in a box or with a dropdown open. The purple bar shows "2x >>" / "<< 2x". No key for Previous (Corey may want one, e.g. B).

### C: drive full -> clip videos moved off main, history cleaned
- C: filled during a run: the repo's `.git` (OneDrive, on C:) was ~10 GB because every batch's clip .mp4s were committed and
  kept in history (+ ~4.8 GB of leftover `.git\objects\pack\tmp_pack_*`). The parser's own folders are small
  (data\ ~0.65 GB, frames 0.1-0.3 GB a game).
- **`videos` branch** (Corey: "build option 1"): `data/play_tag/*/` and `data/play_review/*/` `*.mp4` + `*_poster.jpg` are in
  `.gitignore`. 55c `_push_clip_videos()` (end of 55c, every models / tagging run) force-pushes the current ones to branch
  `videos` as ONE parentless commit (no history), using a separate git folder `F:\Backups\uwwmensbball_tracking\_videos.git`
  (`VIDEOS_GIT_DIR`), prunes old objects there, and only after `ls-remote` confirms the push does `git rm --cached` them in
  main. `VIDEOS_BRANCH = ""` turns it off. First push 11/13: 936 files, 806 s; later runs upload only new clips.
- App: `_clip_here()` downloads a clip from the branch (secret `videos_branch`, default "videos"; [github] token) into the same
  data/ path the first time it's shown; `_clip_prefetch` loads a 20-clip block in parallel; `_has_vid` counts clips on the branch
  (`_vid_remote_list`, cached 5 min). Corey confirmed clips play.
- **History rewritten 11/13** with `C:\Users\frits\uww_git_cleanup.py` (git-filter-repo, branches main + saves only, the
  `videos` branch untouched; force-with-lease push; local repo reset --soft to the new main + gc). Packed .git 5.4 GB -> 1.9 GB.
  New main tip 8a2a57e ("clipvideosmoved"). **Any other clone of the repo must be re-cloned** -- pushing an old copy brings the
  videos back. If GitHub Desktop ever offers to pull / says diverged right after this, don't -- check first.
- Undo / leftovers on F:\Backups\uwwmensbball_tracking\: `_history_cleanup_backup_<time>` (keep the newest a couple of weeks),
  older backups, `_history_cleanup_old_*` and `_history_cleanup` can be deleted. Keep `_videos.git`.
- C: still showed ~5.8 GB free right after; OneDrive / Recycle Bin may hold the deleted packs. Other big things NOT yet measured:
  anaconda3, Windows / pagefile, `$WINDOWS.~BT`.

### Lessons for next time
- `device_bash` du on the OneDrive mount is very slow -- measure folder by folder with timeouts, or use `device_list_dir`.
- The device_bash VM can't reach GitHub; git pushes must run on Windows (a script Corey runs in Anaconda Prompt, or the parser).
- Don't use `gc --aggressive` on a repo copy with videos (ran for an hour); a `--mirror` clone needs
  `git config --unset remote.origin.mirror` before pushing named branches.

---

## 10. What was done Nov 14, 2026 (brief quality: contradictions, sample size, keys, brief check)

Corey asked what a stronger model could add to the briefs and approved four of the suggestions ("everything except #4" --
#4, a one-page "what matters" top, is NEXT; it needs his OK because he removed the players / defense / advice bullets on
11/11). All of it is in brief-only sections (83, 85, 87): parser_models / parser_tagging don't run them, Film Tagging is
untouched. **First real run: parser_brief 11/14 10:37 (Elmhurst), finished** -- log `brief_20261114_103722.log`: `Small sample:
Elmhurst Bluejays has played 2 game(s) ... last season's numbers added for 7 returning player(s)`; `Read check: 2
reworded` (Boone, Marshall "Driver"); `Brief check: 3 problem(s)` = false alarms on Bottom Line keys (fixed after).
The later changes (the new "Built from:", the brief-check fix, the set-key coverage sentence, the "Check:" flag line) have
NOT been seen in a real run -- check the next brief.

- **One sample rule: `READ_MIN_GAMES` = 3** (85; same number as `BRIEF_FIRST_GAMES_MIN`; set it in parser_nb to change).
  A player read needs 3 games AND the attempt floor. While the opponent has played < 3 games this season, returning
  players' numbers are this season + last season (`LAST_SEASON_DATA_DIR` box scores / pbp; `_pn_last_season_rows`) and
  their reads end in "-- incl. last season". A player still under 3 games: leader lines say "so far (..., 1 game)",
  percentage / rate reads move to `below_minimum` (the roster `*`), and no box-score key is written (the tagged-film
  "Know <set>" key stays). Log: `Small sample: <team> has played N game(s) ...`.
- **Ties are not leaders** (85 `_pn_sole_leader`): "Leading scorer" / "Primary creator" need ONE leader; a rebounding tie
  reads "Tied for their lead on the glass". (Ripon had two "Leads them on the glass" and a 4-way assist tie.)
- **Contradiction pass: `85b_read_reconcile.py`**, run from 85's last line (no notebook cell). Sources ranked film >
  coaches' report > box-score rules. `reword` a numbers line the film contradicts ("Driver" with < 15% drives on 8+ film
  finishes); `drop` a numbers key opposite to the coaches' key, or one of two numbers lines that disagree (FG% vs true
  shooting; "Top priority" + "Let him be the one who shoots it"); `flag` a line of the coaches' report the film / numbers
  contradict -- **the coaches' words are never changed**: the roster card gets a yellow "Check: ..." line (87
  `_read_flags`, in `lead`, max 2). Every change with the original line -> `uww_read_conflicts.csv`. Film needs
  `READ_FILM_MIN_POSS` = 8. Log: `Read check (<team>): N reworded, N dropped, N flagged`.
- **Keys to Victory (83, block after `ktv_select_for_brief`)**: (1) a computed key on < 3 games ends with "Small sample:
  N game(s)." and its confidence is scaled by games / 3; (2) the set keys ("Take away their go-to set" / "Know their best
  set" / "Call our best set") end with what coverage worked, from `uww_offense_breakdown` coverage rows
  (`_ktv_set_how`; a coverage needs `KTV_HOW_MIN_POSS` = 2 trips; all coverages go in the key's evidence) -- right now
  almost no coverage has 2 trips on one play call, so it mostly says nothing until more defense is tagged; (3) a staff
  key with no reason carries the computed key on the same topic ("From the numbers: ..."; evidence "Linked data key:
  ..."), shortened to "see key N: ..." when that key is also printed.
- **Brief check: `87b_brief_check.py`**, run from 87's last line. Reads the finished HTML: leftovers ("<NA>", "nan"),
  empty / missing sections, tables in the data folder that are for a different opponent (`scouted_opponent`), keys not
  in `uww_ktv_keys.csv`, a player drawn twice, more than one "Leading scorer", percentages outside 0-100, dead links.
  Problems print with `!!` (shown under "done 87_..."), everything -> `uww_brief_check.csv`. Changes nothing.
- 87: the `*` legend said "last season" in every brief -> "Too few attempts or games on file".

- **`_upcoming_game.json` save / read restored (00 `run_parser`)**: parser_brief on 11/14 ran on parser_nb's
  `REFERENCE_DATE = "2026-11-8"` (Ripon) and stopped in 47 (`FramesNotReady`: DePauw@Elmhurst "captured, none in
  uww_plays.csv") because the code section 7 describes -- models saves REFERENCE_DATE / EXTRA_GAMES to
  `inputs\_upcoming_game.json`, brief / tagging read it -- was NOT in `00_parser_modes.py` (not on disk, not in any
  commit; the json was last written 11/12). Now: models writes it, brief / tagging print `Upcoming game from
  parser_models: REFERENCE_DATE = ...` and use it. If a file ever "loses" documented code again, suspect a stale copy.

- **parser_brief has its own `REFERENCE_DATE`** (first cell, Corey's request; `None` = use parser_models' saved one). The
  run's first line warns when it differs from the date parser_models last ran on.
- **"Built from:" rewritten (87, Corey's review of the Elmhurst brief)**: tagged offense is split into "used in this brief
  (this season)" by game, "tagged last season, not used in the tables", and "still untagged this season"; Player Number
  Tracking / film tracking are listed only when 55e's `names_ok` / `court_ok` let film into the brief; the "Not available
  for this build: uww_..." table-name line is removed (still in the log). Brief check no longer flags Bottom Line
  ("Game Plan") keys. First real run 11/14 10:37 (Elmhurst) worked: blend for 7 players, 2 "Driver" lines reworded.

### 11/15 -- Film Tagging keeps every UWW game of this season
- `PLAY_TAG_ALL_UWW_THIS_SEASON = True` (parser_nb cell 133; 55c `_tag_run_reason`): every UW-Whitewater game of the
  CURRENT season keeps its batch, not just our most recent one. Why: after the 11/14 Ripon game the 11/7 Carroll batch
  was removed ("not part of this run") and the Ripon film could not be exported, so the app had NO UWW clips to tag.
  False = back to our most recent game only. Not seen in a real run yet.
- What a blank save counts as (checked in the code, 11/15): the app writes a row per (clip, field) only when the field has
  a verdict or an answer (`_pr_title_default` -> "--" means no row). With `FILM_TAGGING_SUGGESTIONS = False` every field
  starts blank, so clicking Next through a block and saving writes NOTHING: the clips stay `Untagged` and come back in the
  next batch. With suggestions ON, an untouched field starts on the automatic answer and IS saved
  (`prefilled`/`accepted_default` = True), so a click-through accepts the model's guesses as the tag. A clip saved with
  only, say, defense / situation (no formation / play call / primary action) becomes `decode_quality = "No call"`: it
  counts as tagged, is never offered again, and adds nothing to the play-call tables.

### 11/15 -- "Skip this clip" in Film Tagging, and banked games stay banked
- **Skip (requested: coaches don't want to tag certain parts of a game).** App: a "Skip this clip -- don't show it again"
  box on every clip of a Film Tagging block; save the group as usual. The save carries `skipped` / `unskipped` clip keys
  (`_pr_payload`), the box starts ticked for a clip already skipped (`_ft_skipped_clip_keys`), a skipped clip counts as
  saved (the green check), and its header shows "skipped". Parser: 47 `title_review_answers` merges skips in save order
  (latest wins) into `_title_review_skips`, `_pl_apply_app_tags` writes a **`skipped`** column on uww_play_calls.csv and
  prints "Skipped in the app: N clip(s)". A skipped clip is NOT tagged -- decode_quality stays `Untagged` and nothing
  about it reaches any table; it is only never offered again (55c `tag_queue` leaves it out of `todo` and says
  "(N skipped by a coach)"), and 46's "have the coaches finished this game" gate ignores it so it can't block the next
  game's capture. **To bring clips back: `PLAY_TAG_UNSKIP`** (parser_nb cell 133) = "all", a game ("Elmhurst") or one
  clip ("Elmhurst 44"). Tested against copies of the data; not seen in a real run.
- **A banked game stays banked (00 `bank_games`).** It listed only what parser_models' cell held, so emptying `ADD_GAMES`
  on 11/15 dropped Franklin @ Hope (a LATER opponent's game Corey added on purpose) and 55c deleted its 212-clip batch.
  Now every game remembered in `inputs\_bank_games.json` stays listed; `BANK_GAMES_DROP = ["<synergy id>"]` (or "all")
  forgets one, `BANK_GAMES_STICKY = False` goes back to the old behaviour. The next run rebuilds the Franklin @ Hope
  batch (212 clips, ~25 min of play videos). Its `"for"` is still blank in the json -- fill it in when Hope is scheduled.

### 11/15 -- the UWW @ Ripon (11/14) export: Synergy had the video but had NOT coded the game
- Symptom: `parser_models` stopped twice with `FramesNotReady` -- "2026-11-14 Ripon Red Hawks: 224 clip(s) captured, none
  in uww_plays.csv". Cause: the Synergy Editor export worked (224 clips), but EVERY row of its Export.csv has a blank
  `Title` and `Synergy String`, so the clip rows in `uww_clip_frames.csv` have no player and no description. 47's
  `_pl_untagged_from_frames` needs the description, so the game could not become play calls, and the gap check asked
  Corey to "export its tagged clips from Synergy" -- which no export could give.
- Fixes: 46 `_vx_ingest` now checks Export.csv first and leaves an UNCODED export alone (nothing registered, so the game
  is just "not captured yet" and the run goes on); `VISION_EXPORT_UNCODED_OK = True` captures it anyway, without
  descriptions. 47's gap check turns the "captured but not in uww_plays.csv" stop into a note when the game's clips have
  no description at all.
- Still to do for that game: Synergy has to finish coding 11/14, then the export must be redone -- the existing folder
  `F:\Backups\uwwmensbball_tracking\Ripon@UWWhitewater - Nov 14, 2026` has to be renamed or removed first (ask Corey),
  and its 224 rows in `inputs\uww_clip_frames.csv` go away by themselves on the next run (46 drops them). The ~1,100
  JPEGs in `inputs\_vision_frames\Nov_14_2026_Ripon@UWWhitewater` are then orphaned.
- Do NOT make blank-description clips taggable: the app's clip key is `date|clip number|synergy string`, so coach answers
  saved against a blank string would stop matching the moment a coded export replaced them.

### 11/15 -- the two export guards (both requested after the 11/14 Ripon mess)
Confirmed in the browser on 11/15: Synergy has the 11/14 game as **partially logged**. Its Game Breakdown shows only
"All Clips 224" plus the situational rows (out of bounds, after time outs, push ball, live free throws) and a single
ALL CLIPS link. A fully logged game (Elmhurst @ Ripon 11/7) shows "All Play Clips", "All Possessions",
"Possessions + Assists" and the SHOTS / SETS / TRANSITION / PRESS OFFENSE sections. UWW won 73-70.
- **`VISION_EXPORT_REQUIRE_LOGGED = True`** (parser_nb cell 108; 46 `_syn_game_logged`): before exporting a game the run
  opens its Game Breakdown page and looks for those markers. "Not logged yet" -> the export is skipped with a message and
  tried again on a later run. Anything unclear (page didn't load, no Synergy login, an error) answers None and the export
  goes ahead as before -- the check never blocks on doubt. A True is remembered in `inputs\_synergy_logged.json`; a
  False is re-checked every run. Set it False to export regardless.
- **`VISION_REEXPORT_GAMES = []`** (same cell; 46 `_vx_reexport_wanted` / `_vx_set_aside`): names games whose export
  should be thrown away and done again -- "Ripon 11/14", "Ripon@UWWhitewater", "2026-11-14", "Nov 14", or "all". The old
  export is MOVED (never deleted) to `<SYNERGY_EXPORT_DIR>\_uncoded\<name>` (two levels down, where `_vx_find_export`
  does not look), the registry forgets the game and its clips are dropped from uww_clip_frames.csv, so the next export
  starts clean. A date in an entry is compared as a date, so "Ripon 11/11" does not match the 11/14 game.
- **To get the 11/14 game in once Synergy finishes logging it:** put `VISION_REEXPORT_GAMES = ["Ripon 11/14"]` in
  parser_models' cell... no -- it lives in parser_nb cell 108; set it there, run parser_models, then empty it again.
  With both guards on, a run before Synergy is done just says so and changes nothing.
- Tested: the matcher on 12 entry forms (including the near-miss "Ripon 11/11"), the move / registry / clip-drop on a
  copy of the folder layout, and the logged-check rules against the real page text of both games. No real run yet.

### 11/16 -- VISION_REEXPORT_GAMES moved to where the games are CHOSEN (it could never have fired)
Corey: "Couldn't I just delete the export in F drive". Answer: no, and the setting as written on 11/15 had the same hole.
- A game whose clips are ALL captured with frames and no errors (the 11/14 Ripon game: 224 rows) is filtered out of
  `_vis_sources` before `_vision_from_exports` runs, and that function is where the setting was being read. So neither
  the setting nor deleting the export on F: would have put the game back: **the clip rows alone keep a game "captured"**.
- Fixed in 46: the VISION_REEXPORT_GAMES request is now handled where `_done` is computed (the selection step), so the
  game goes back in the queue. The rows are dropped from `clip_frames` itself, never from `_full` (which is only that
  block's view and leaves out test_run rows -- assigning it back would have deleted those rows).
- `_vx_set_aside` now copes with an export folder that is already gone (deleted by hand): it skips the move, still
  forgets the registry entry and still drops the clips, and says so.
- Tested on a copy of the folder layout: export present -> moved to `_uncoded\` + 224 rows dropped + other games' rows
  kept + the export is no longer found (so it is exported again); folder already deleted -> same minus the move; setting
  empty -> nothing touched.
- So to redo that game: set `VISION_REEXPORT_GAMES = ["Ripon 11/14"]` in parser_nb cell 108 and run parser_models.
  Deleting the folder on F: first is optional and changes nothing -- the setting is what drops the clip rows.

### 11/16 -- "Skip this whole game" in Film Tagging
Requested after the per-clip skip: coaches don't want to tag every game at all.
- **Saving a clip with nothing on it = "nothing to tag"** (11/16, Corey: "What if they click the Next button and then save
  the clips" -> option A). In a Film Tagging batch (`actions=True`), a clip that is saved with no answer and no action row
  is recorded in the save's `skipped` list: not tagged, nothing of it in any table, never offered again, and
  PLAY_TAG_UNSKIP brings it back. Before this such a clip wrote NOTHING -- it came back in the next batch, the group
  never showed as saved (the saved-clips set counts answers / actions / skips), and an empty file went to the saves
  branch. The save message now says how many clips were taken that way. Title checks (`actions=False`) are not affected,
  and with FILM_TAGGING_SUGGESTIONS on an untouched clip still saves the model's answers as accepted, as before.
  Tested on a stand-in of the app's state: all three clips skipped when nothing was filled in; only the two passed over
  when one was tagged; nothing skipped on a Title check or with suggestions on.
- **There is NO per-clip skip control in the app** (11/16, Corey: "remove the 'Skip this Clip' button because it does the
  same thing as just doing the 'Next Clip' button"). It was a checkbox, then briefly a third button beside "Clear
  suggestions" / "Fill forward"; both are gone. Next leaves a clip untagged and it comes back in the game's next batch;
  a coach who wants a game gone for good uses "Skip this whole game". The parser side of the per-clip skip is still
  there and still read from save files (47's `skipped` column, 55c, 46's gate), so older saves keep working and the
  control can come back as one button if it is ever wanted.
- **App**: under the Game picker in Analytics > Film Tagging, an expander "Skip this whole game" -- name + a confirm tick
  + a button. It saves one small file (`..._skipgame_<coach>_<time>.json`, `{"game": "<date>|<code>", "skipped_game":
  true}`) straight to the saves branch, and the game leaves the list right away (`_ft_skipped_games`, used to filter the
  picker; the skipped games are named in a caption). An `unskipped_game` save undoes it; the latest save for a game wins.
- **Parser**: 47 `title_review_answers` reads the game skips into `_title_review_game_skips`, and `_pl_apply_app_tags`
  marks EVERY clip of such a game `skipped` -- so everything built for the per-clip skip applies unchanged (no tags, out
  of every table, never offered again, and 46's "have the coaches finished this game" gate ignores it). 55c additionally
  removes the game's batch folder and says "a coach skipped the whole game in the app, so it has no batch".
- **To bring a game back**: `PLAY_TAG_UNSKIP = ["Thiel"]` (parser_nb cell 133) -- the game name is enough.
- Tested against a copy of the data: a game skip marks all 196 of its clips and removes its batch; a later
  `unskipped_game` save un-skips the game (Franklin@Hope stayed); single-clip skips and other games are untouched;
  PLAY_TAG_UNSKIP with the game name brings every clip back. Not seen in a real run yet.

### 11/16 -- Film Tagging opens fast (requested: "it is kind of slow when you first click on the Film Tagging tab")
- The Game list now starts on **"-- choose a game --"**: opening the tab draws no clips, fetches no clip videos from the
  videos branch and reads no saved answers. It lists the games with their clip counts and waits for the coach to pick
  one. A `ft_game` value that is no longer in the list (the game got tagged, or skipped whole) is dropped instead of
  raising -- which the new "skip this whole game" button made possible.
- The saved review files were being re-read once per batch: `_pr_save_docs()` reads all 109 files (3.1 MB) and was called
  about 9 times per page load. The tab now reads them ONCE and hands the list to `_ft_saved_clip_keys`,
  `_ft_skipped_games`, `_ft_skipped_clip_keys` and `_ft_seed_from_saves` (each takes an optional `docs`; passing nothing
  keeps the old behaviour for other callers). Measured on the OneDrive mount: one pass = 1.7 s, so ~15 s -> ~1.7 s there;
  Streamlit Cloud's own disk is faster but the 9x stands.
- Not seen in the app yet -- needs a commit and push.

### 87 audit findings (11/14) -- listed for Corey, NOTHING changed yet
Static scan of all of 87 + close reading of the roster, keys, matchup and team-stat code (not every line).
1. `_sb_has_text` is defined twice (lines ~759 and ~777); the second silently wins.
2. Six functions are never called: `name_link_lines`, `two_up`, `foul_cell`, `pc_table`, `foul_list_block`, `_reads_card`.
3. `offense_section_test2` (theirs) and `offense_section_test_uww` (ours) are two near-copies -- every offense-table
   change has to be made twice (the "any NEW offensive table must carry the same two lines" rule depends on it).
4. Twelve switches exist only in code, not in the notebook cell: `BRIEF_TYPE`, `BRIEF_HEAD_TO_HEAD`, `BRIEF_TWO_FOR_ONE`,
   `BRIEF_QUADRANT`, `BRIEF_ACTION_TABLES`, `BRIEF_CONFIRM_ON_FILM`, `BRIEF_COVERAGE_COUNTERS`, `BRIEF_SELF_SCOUT_FILM`,
   `BRIEF_SEASON_COMPARE_TABLE`, `BRIEF_FILM_ON_FILE`, `BRIEF_FULL_BENCH_OPENER`, `PROJ_STARTER_POS_PENALTY`.
5. Legends restate rules by hand (late foul "62% / 8+ / 75% / 85% on 4" = 86's `_GP_FOUL_*`; "averaging 8+ minutes";
   "3+ tagged uses"; "2+ uses"). In sync today; they drift the day a rule changes.
6. Today's real date is used instead of the run date: ~line 6140 labels a scouting report "the upcoming game's report"
   when it is within 30 days of NOW (wrong on a re-run of an old game / an analysis); ~line 299 falls back to now().
7. 32 `except` blocks: 9 are a bare `pass`, 18 fall back to a default without printing. A broken section just
   disappears (the brief check now catches the empty / missing section, not the cause).
8. ~line 3664: `int(them.get("games") or players["games"].max() or 1)` -- a silent default of 1 game.
9. `_SB_PC_FLAGS` / `_SB_TEAM_PPP` are still computed and passed through globals (set ~5494 / ~5883, read ~5080)
   although the 11/10 note says the season-wide flags are no longer used in that table.
10. 87 also writes data (`uww_film_ai_status.csv`, `uww_brief_notes.csv`) -- the brief builder is a producer too.
11. Old copies that could be opened by mistake (the 11/2 incident was a stale copy): `parser_lib\00_parser_modes-1.py`,
    `46_frame_capture-1.py`, `parser_lib\.ipynb_checkpoints\`, `parser\Untitled.ipynb`; `data\scouting_briefs` has 12
    dated / "before..." copies (8 MB, deployed with the app). Ask before deleting.

### Open from the 11/13 models log (told Corey 11/14)
- UWW@Carroll is in Film Tagging twice: `WWW@CAR` 167/167 tagged and `UWWhitewater@Carroll(WI)` 0/24 (a new 24-clip batch).
  Looks like one game under two codes. NOT investigated (it is an open batch: read only, ask first).
- Franklin@Hope still prints "couldn't tell which team we play: add 'for'" (it got its batch); 2 clips out of clock order.
- 83 Elmhurst clips with no Team value assumed offense; Elmhurst@Ripon Synergy lineups 0 of 86.
- Elmhurst brief built 11/14 10:42 (`data\\scouting_briefs\\scouting_brief_Elmhurst_Bluejays.html`); it needs one more
  parser_brief run to pick up the new "Built from:".
- Elmhurst's offense in the brief rests on 44 tagged possessions (DePauw@Elmhurst). Untagged Elmhurst offense on film:
  Elmhurst@Ripon 11/7 (89), DePauw@Elmhurst (52) -- tagging those is the fastest way to a better brief.

### How this chat went (11/14) and what is next
1. Start-of-chat summary + review of `models_20261113_183205.log`.
2. Corey asked what a stronger model could add to the briefs; six suggestions; he approved all but #4.
3. Built #1 contradiction pass, #2 sample rule, #3 keys, #6 brief check; #5 = the audit list below (nothing changed).
4. parser_brief stopped (`FramesNotReady`) -> wrong REFERENCE_DATE -> restored `_upcoming_game.json`, then (his request)
   REFERENCE_DATE in parser_brief's first cell.
5. He asked whether "Built from:" was correct and useful -> rewritten.
NEXT, in his order: **#4 the one-page "what matters" top** (he said "I want to come back to that next"). Waiting on his
answers: which audit items to fix (suggested: silent excepts, real-date uses); OK to look (read only) at the duplicate
UWW@Carroll Film Tagging batch. Files changed today, for his commit: `00_parser_modes.py`, `83_...`, `85_...`,
`85b_read_reconcile.py` (new), `87_...`, `87b_brief_check.py` (new), `parser_brief.ipynb`, `CLAUDE.md`. After the brief
runs, `data\\` gains `uww_read_conflicts.csv` and `uww_brief_check.csv`.


### Synergy export wrote Export.csv and no clip videos (11/16)
Elmhurst@Hope - Nov 14, 2026 failed the same way on two runs in a row: Synergy Editor jumped straight to
"Export is available.", wrote `Export.csv` (223 rows) into the export folder and NO `video\` folder at all, so the run
logged `0 of 223 clip videos written...` for 5 minutes, said so, closed the export box and carried on (0 clips captured,
178 rows with errors). This is the Beloit @ Ripon bug again: the game's video had not loaded in Synergy Editor when the
run pressed Ctrl+E. That bug's fix raised the wait to 60 s **in the code's default only** -- `parser_nb.ipynb` pinned
`SYNERGY_EDITOR_LOAD_WAIT = 20`, so the fix never applied. Checked and ruled out: the export window read
`MP4 + CSV: on; CSV only: off` on both failed runs and on all ten successful exports, and the failed `Export.csv` matches
a good one column for column (`In Point`/`Out Point` are `N/A` in every export, good and bad).

Changed: `SYNERGY_EDITOR_LOAD_WAIT = 150` in parser_nb cell 108; `_sst_export_edit` now CLICKS the MP4 + CSV radio and
reads it back (up to three tries, Select() as the fallback) instead of calling Select() once -- a UIA Select() can leave
Synergy's own setting on the old choice -- and still refuses to press OK unless it reads "on"; the no-clip-videos message
now names SYNERGY_EDITOR_LOAD_WAIT and its current value. A videoless export folder is NOT reused: keep
`VISION_REEXPORT_GAMES = ["Hope 11/14"]` for the next run so the folder is set aside and the game exported again.


### Film Tagging: the wait between each block of 20 clips (11/16)
Corey: "The saving between the 20 clips takes very long." The save itself (one PUT to GitHub) was never the problem.
Every save called `_pr_remote_save_docs.clear()` (twice -- in `_pr_github_save` and `_pr_commit`), and that cache held
EVERY save file on the `saves` branch, fetched ONE REQUEST PER FILE. So the next render after each save made 1 listing +
112 file downloads = 113 round trips (25-50 s), growing by one file per save. Worse, the deployed `data/play_review_saves`
folder already had all 112 of those files, so they were downloaded and then dropped as duplicates.
Changed in `streamlit_app.py`: `_pr_remote_save_list` (names + git shas, one request, ttl 120) and `_pr_remote_save_blob`
(one file by its sha, cached for good -- a save file never changes; a failed read RAISES so the failure is not cached)
replace the old single cached function; `_pr_remote_save_docs(token, repo, sb, folder, skip=())` builds the same
{name: document} from them and skips names handed to it; `_pr_save_docs` passes `skip=seen` (the deployed folder's names);
`_pr_remote_save_docs.clear = _pr_remote_save_list.clear` so the five `.clear()` calls in the app still work and now clear
only the cheap listing. A save is 2 requests instead of 113. Nothing else about saving, the answers or the batches changed.


### Film Tagging: the next block's clips download in the background (11/16)
Corey asked whether 30 clips a block instead of 20 would be slower. Saving no longer cares (2 requests either way), but a
block's clips are pulled from the `videos` branch when the block OPENS (`_clip_prefetch`, 6 at a time; ~2.9 MB a clip, so
~57 MB for 20 and ~85 MB for 30, and `st.video` holds each one in the app's memory -- Community Cloud gives about 1 GB).
So 30 would mean 6 longer waits instead of 9 shorter ones, with more memory per block. Built instead: `_ft_prefetch_next`
(beside `_clip_prefetch`) starts a daemon thread that downloads the NEXT block's clips while the coach tags this one, so
the block boundary stops being a wait at either size. It runs once per block per app process (`_FT_PREFETCHED`, a
module-level set shared by every session), skips clips already in the folder, makes no Streamlit calls in the thread
(`add_script_run_ctx` only keeps the "missing ScriptRunContext" warning out of the logs), and is started right after the
current block's own blocking prefetch, so the two never compete. FT_SAVE_EVERY is still 20 (line 8194): with this in
place 30 is a real option, at ~85 MB of video per block.


### The whole project moved to F: (11/17)
After the C: drive filled (see above), Corey moved the repo to **F:\uwwmensbball** -- an EXTERNAL drive, so nothing runs
while it is unplugged -- and out of OneDrive, which had been syncing a 9+ GB repo full of clip video. Done by him in
GitHub Desktop: tmp_pack files and leftover temp folders deleted first, "Always keep on this device" + pause sync, move
the folder, then Remove repository and File > Add local repository on the new path. History, branches and remote all came
with it; `.git` is 5.8 GB there with no tmp_pack files left. Nothing in the code needed repathing: INPUT_DIR/OUTPUT_DIR
are relative and SYNERGY_EXPORT_DIR / TRACK_DIR were already on F:. The only absolute C: paths left are in old logs and
`.ipynb_checkpoints`.
Still on C: and deliberately left there: anaconda3, the Playwright browsers and Synergy Editor's own cache.
Changed with the move:
- `_pm_scratch()` in `00_parser_modes.py`, called at the top of every `run_parser`: sets `tempfile.tempdir` and TMP/TEMP
  to `PARSER_TEMP_DIR` (default `uwwmensbball_temp` at the top of the data drive, so F:), clears the parser's own
  leftovers (`play_tag_*`, `play_review_*`, `lean_*`) older than `PARSER_TEMP_KEEP_HOURS` (6) in both the new scratch
  folder and the system temp folder, and prints free space for the data and scratch drives -- a `!!` line below
  `PARSER_MIN_FREE_GB` (10). This is what stops a repeat: the clip videos for the app were always written to the system
  temp folder on C: first, whatever drive the data was on.
- `55c_play_review.py`: the Film Tagging video loop checks free space every 20 clips and STOPS the batch with a `!!` line
  ("stopped at N of M") instead of writing hundreds of failed clips, as the 11/16 run did.
Not done, still open: the `videos` branch history only grows (5.75 GB of packs; every run re-makes the batch videos, so
each push adds blobs nothing will reach again). Resetting that branch to a single orphan commit was offered and NOT
approved -- do not touch git history without Corey asking.


### First run on F: -- what the move cost (11/17 05:10 models run)
The run finished (119 min) and made the Film Tagging batches for Thiel (196) and Franklin@Hope (212), but two things did
not come across with the folder:
1. **`parser\.env` is gone.** The log opens with "No FastScout credentials found" / "No Synergy credentials found" and
   "APP_BASE_URL is blank", so there was no live scraping at all this run -- rosters and schedules came from the local
   backup pages, one UWW game's play-by-play was skipped, and the brief's app links would render dead. A dot-file is easy
   to miss in a move and it is not in git. `parser\.env.example` now lists the keys the parser reads (UWW_APP_URL,
   FASTSCOUT_USERNAME/PASSWORD, SYNERGY_USERNAME/PASSWORD, and the optional AI_MODEL / OPENAI_BASE_URL /
   PLAYWRIGHT_BROWSERS_PATH); Corey has to fill in a real `.env` beside it.
2. **`inputs\_season.json` kept absolute C: paths** (`data_archive`, `inputs_archive`), so the run printed
   "last season 2025-26: None" and lost last season's tables. Both values were repointed at F:, and `00b_season_switch.py`
   now has `_ss_archive()`: when the stored path is gone it looks for the same folder name beside this season's, says so,
   and rewrites the marker -- so the next move heals itself.
Also: `_pm_scratch`'s `[disk]` lines run before the log file is opened, so they were only in the notebook. run_parser now
copies them into the log as soon as it names it (`_PM_SCRATCH_LINES`).

### Why nothing showed up in the app's Court Calibration (11/17)
Not a path problem and nothing to do with the move: `parser_nb` cell 125 has `RUN_COURT_MAPPING = False`, and the models
mode uses the notebook's own flags (`"flags": {}`), so the whole block at the end of `51_court_mapping.py` is skipped --
including the part that writes `data/court_calibration/<gym>/request.json` and its frame pictures, which is exactly what
Analytics > Court Calibration reads. The run says so twice: "[reuse] court mapping (switched off this run)" and "Court
insights: nothing on the court yet (court mapping needs a calibration)". `data/court_calibration` is empty. Set
`RUN_COURT_MAPPING = True` in cell 125 and run parser_models to get the packages (the block also needs `player_tracks`
non-empty; the 179 clips / 1,212 tracks carried over from earlier runs satisfy that even when nothing is tracked anew).


### The clip-video push goes one game at a time (11/17)
Two runs in a row ended with `[videos] push failed -- ... RPC failed; HTTP 500 ... the remote end hung up` on 1,952 clip
files (~5.5 GB in one transfer). The branch is a single orphan commit holding every open batch's clips, so it can be
built up a game at a time instead. `_push_clip_videos()` in `55c_play_review.py` now:
- fetches `origin/videos` and lists its paths, so it knows which GAMES have clips GitHub doesn't have yet;
- with more than one such game (`VIDEOS_PUSH_PER_GAME`, default True), adds the already-pushed clips to the index first
  (they upload nothing), then one game per step: add -> write-tree -> commit-tree -> `push --force`, each push about
  400 MB. The branch ends on the same full-tree commit as before, so everything after the push is unchanged.
- Every step is a superset of the one before, so no batch already on GitHub disappears mid-way, and a failure leaves the
  games already pushed ON GitHub: the run stops there, main is left alone, and the next run carries on with the rest
  instead of starting the 5 GB over.
- One new game, or `VIDEOS_PUSH_PER_GAME = False`, keeps the old single push.
Not fixed by this: the branch still grows every run (each run re-makes the batch videos as new blobs). Pruning it, or
moving clip hosting off git, is still open -- offered twice, not approved. Do not touch git history without Corey asking.


### Why the clip-video push kept failing: the commit had no parent (11/17)
Chunking alone did not fix it. One game per push still died ("2 of 2: Ripon_UWWhitewater, 270 new clip file(s), 389 MB"
-> HTTP 500), and by hand every push enumerated the WHOLE branch: "Enumerating objects: 1714 ... Writing objects: 100%
(1714/1714), 2.06 GiB" -> 500 again, three times. The cause is the parentless commit the branch is built from: git has no
shared history to diff against, so it offers every object in the tree however much GitHub already holds. GitHub takes the
whole 2 GB upload and then refuses the pack.
Proved by hand: with `commit-tree -p refs/remotes/origin/videos`, the same files went up as four fast-forward pushes of
"74 objects, 95 MB" each, in about a minute apiece. Ripon@UWWhitewater's 270 files landed at 0da82b4.
In `_push_clip_videos()` now:
- `_base` = what GitHub has (`refs/remotes/origin/videos`). If that ref exists but its tree is NOT in the videos git
  folder -- which is what the run's own `git prune --expire=now` causes -- the ref is deleted and re-fetched, so git can
  tell what is already up there. (A plain `git fetch` does NOT repair this: the ref looks current, so nothing downloads.)
- every push, chunked or not, is a child of what GitHub has, so only the new clips go up;
- when the pushes are done the branch is flattened back to ONE parentless commit with the same tree (that push carries a
  single commit object), so the branch still never builds up history and GitHub can still collect the old blobs. If the
  flattening push is refused the clips are all there anyway and the next run flattens it again.
Settings: VIDEOS_PUSH_PER_GAME (True), VIDEOS_PUSH_CHUNK_MB (120), VIDEOS_PUSH_FIRST ([] -- the game(s) the coaches are
waiting on go first).
NOTE for editing the job notebooks: JupyterLab holds its own copy of an open notebook. After any edit to
parser_tagging.ipynb / parser_models.ipynb on disk, use File > Reload Notebook from Disk before running it -- on 11/17
VIDEOS_PUSH_FIRST was set on disk, the browser ran the old cell, and the setting never reached the kernel.


### The parser publishes the app's data itself now (11/17)
Corey: "When running the parser_models, can't it push this stuff for me?" -> "Yes, both and the default." The
court-calibration stop made the case: the run writes data/court_calibration/<gym>/ and then CANNOT go on until that
folder is in the app, which until now meant remembering to open GitHub Desktop.
`_pm_push_data(mode)` in `00_parser_modes.py`, and `run_parser` is wrapped so it runs in a `finally` -- the data goes up
whether the run finished or stopped on the way (CourtCalibrationNeeded, an error). What it does:
- `git add -A -- data` and `git commit -- data`, both limited to that one path, so streamlit_app.py, the parser's own
  files and anything else in flight are never touched. The clip videos are .gitignore'd in data/ and still go to the
  videos branch on their own.
- pushes to APP_BRANCH ("main"). If the repo is on another branch it says so and stops. If the push is refused the
  commit is still made and the message says to push it in GitHub Desktop. Nothing is pulled, merged, forced or rewritten.
- `PUSH_DATA_TO_MAIN = False` goes back to pushing everything by hand.
This is the one place the parser writes to GitHub on its own besides the videos branch. The standing rule otherwise
stands: no pulls, no history, no pushes of anything but data/ -- and never on another branch.


### Naming players at UWW home games: the baseline to beat (11/17)
Corey, on the Starters check crops: "extremely zoomed out video and very blurry zoomed in photos of jerseys." He is
right, and it is the camera, not the pipeline. Measured from the detector's own boxes (median person height in a
native 1920x1080 frame): Thiel@UWPlatteville 151 px; UWW@Carroll 145; Elmhurst@Hope 137; UWW@Wash(StL) 128;
**Ripon@UWWhitewater 102** -- UWW's home camera is ~30% further out than any other venue, so a jersey number is ~15 px.
The source really is the best there is: the Synergy export is 1920x1080 30 fps 8 Mbps, every game captures at
track1920v2 (native width), and no better home angle exists. OCR needs ~20-25 px; it is not coming back.
Why nothing gets named today (from uww_player_tracks.csv, 1,609 tracks / 14 clips):
- `anchored` is 0 on EVERY track -- no clip's Synergy anchor is ever attached to a track;
- names come only from `coach checked` (50) and `followed player` (38); `evidence` and `elimination`: never;
- **46 player-side tracks per clip for 10 players** (4.6 fragments each, median 11 frames; worst clip 118 tracks);
- and it is configured that way: TRACK_USE_RIM_ANCHORS / TRACK_USE_POSE_ANCHORS were False, the ball anchor only fires
  on Turnover|Foul clips, and TRACK_ANCHOR_WEIGHT (0.3) sits BELOW TRACK_MIN_NAME_EVIDENCE (0.5), so an anchor alone
  can never name anyone. Both audits in the notebook explain why: Synergy anchors were right 0 of 10, the late ball
  holder 3 of 14. With fragments this short an anchor names a 2-second sliver, which is probably why.
Set up for the measurement run: TRACK_USE_RIM_ANCHORS = True (cell 120) and PLAYER_TRACKING_TYPE = "20 Clips"
(parser_models). Weights untouched ON PURPOSE -- the run NAMES NOBODY, it only reports how often the rim anchor agrees
with the coach-checked name ("agreement with Synergy anchors (anchor hidden)" + tracking_anchor_audit.csv).
The courts were calibrated 11/17 (UWWhitewater from Ripon 11/14, Hope from Elmhurst 11/14, 8 frames each, in
data/play_review_saves). That matters twice: the rim anchor needs the homography, AND `_trk_link` gates association by
REAL FEET (TRACK_MAX_SPEED_FTS) once a frame has court coordinates, instead of falling back to "less than 2 box widths"
in the picture. At 102 px and 4 fps a sprinting player moves about 1.5 box widths a frame, right at that gate -- so the
calibration may cut the fragmentation on its own. Compare the next run against: 46 player tracks a clip, median 11
frames, 0 anchored, 0 named by evidence or elimination.


### Offensive roles were being decided with NO film at all (11/17)
Corey, on Kelton McEwen's player card: "Do you believe that he is really a Primary Ball Handler?" His row in
uww_offensive_roles.csv: role_basis "play-by-play only", video_possessions 0, every play-type share 0%, onball 0.42,
ast_per_poss 0.30, 20 poss -- the role came from SIX ASSISTS. The Tendencies box right under it (spot-up 40%, off a
screen 30%, 67% of shots from three) said the opposite, because the two halves read different sources.
Root cause: `41b_offensive_roles` takes its play types from `pbp_events["video_description"]`, which cells 28 and 41
fill from saved "<game>_video.html" pages. Since the move to Synergy Editor exports those pages are not saved -- the run
says "Found 0 video-tagging file(s)" and "pbp_events rows with a matched video description: 0 of 946" -- so EVERY
player this season was typed from assists alone. Not McEwen's problem: everyone's.
Fixed, three ways:
1. `_or_clip_chains()` in 41b reads the same Synergy strings from the clip rows (`inputs/uww_plays.csv`, the Export.csv
   columns) and stands in wherever the play-by-play has none (`role_basis` then reads "Synergy clips"). A name that
   appears for two teams is skipped. Checked on McEwen: 24 chains -> spot-up 33%, off screen 21%, transition 21%,
   PnR 12% -> **Off Screen Shooter**, which is what the film and the 67% 3PA rate say.
2. ROLE_MIN_POSS 20 -> 40 (cell 97), so two games no longer earn an unqualified role; the brief already prints
   "(low sample)" from role_basis.
3. In `_or_decide`, PRIMARY Ball Handler now needs MEASURED on-ball play: with the play-by-play-only stand-in (onball
   invented from assists) the most a player can be is Secondary. The brief also prints "(box score only)" next to a
   role that had no film behind it (`_q` in 87).
Worth doing later, bigger: have cells 28/41 attach the export's Synergy strings onto pbp_events directly, which would
fix every other consumer of video_description (29, 31, the weakness diagnostics) the same way. They run before 47,
which is where clips are matched onto the play-by-play clock, so it is a real reordering job, not a one-liner.


## 2026-11-17 -- Offensive roles were computed with zero film all season (the "deeper fix")

**Symptom.** Kelton McEwen's brief card said **Primary Ball Handler** while the Tendencies box right underneath it --
built from the same games -- said spot-up 40%, off a screen 30%, 67% of his shots from three.

**Cause.** `41b_offensive_roles.py` reads play types from `pbp_events["video_description"]`, which cells **28** and **41**
fill by matching saved `<game>_video.html` pages. Since the move to Synergy Editor exports those pages are not saved any
more, so the logs read `Found 0 video-tagging file(s)` and `pbp_events rows with a matched video description: 0 of 946`.
With no play types, every player this season was typed from **assists alone** (McEwen: 6 assists in 20 possessions ->
on-ball 0.42 -> Primary). Nothing crashed, which is why it went unnoticed.

**Fix, in three layers.**

1. **Attach layer (the deeper fix).** New `clips_from_synergy_export(game_date, players=None)` in
   `27_shared_video_tagging_helper_functions.py` builds the `parse_video_mhtml` clip schema
   (`["No.","Result","Description","player","Team","Duration"]`) straight out of `inputs/uww_clip_frames.csv`
   (falling back to `inputs/uww_plays.csv`), so the exports feed `video_description` with no `_video.html` page at all.
   Wired into `41_attach_video_tagging_clip_descriptions_2.py` (UWW games -- synthesized `_vt_sources` entries for games
   with no `_video` file, gated by `VIDEO_EXPORT_MIN_CLIPS = 10`) and `28_attach_video_tagging_clip_descriptions.py`
   (opponents' prior games, labelled `video_file = "(Synergy export)"`).
   Measured end-to-end against the real `uww_pbp_events.csv`:
   `2026-11-07 vs Carroll 149 of 232 events matched (190 clips)`, `2026-11-14 vs Ripon 148 of 213 (175 clips)` --
   from 0 of 946. The unmatched third is events with no clip (extra free throws, fouls, team turnovers).
   This also repairs the other consumers of `video_description`: 29 (opponent tendencies) and 31 (weak-spot diagnosis).
2. **Role layer (fallback).** `_or_features` falls back to `_or_clip_chains()` when fewer than `ROLE_MIN_VIDEO_POSS`
   possessions carry a chain, and marks `f["source"] = "Synergy clips"`; `_or_decide` now only allows
   **Primary Ball Handler** when the on-ball share was actually measured (`source` not starting with `play-by-play`),
   and 87's `_q` appends " (box score only)" to `role_basis` when it wasn't.
3. **`_or_clip_chains` bugs found while testing it.**
   - *Date-only filtering.* My first version matched clips by date, so 2026-11-07 returned **581** clips from the three
     games exported that day and each game's clip numbers restart at 1 -- which breaks the order-preserving
     `global_align`. Fixed with the `players` filter: 190 and 175, correct.
   - *One source only.* It read `uww_plays.csv` alone, which only gets games whose Titles are coach tags (the 11/14
     games are not in it). It now reads **both** files and concatenates -- `uww_clip_frames.csv` adds the recent games,
     `uww_plays.csv` adds 77 players the frames file lacks. 162 -> **300** players with clip play types.
   - *Team-alias guard (this was the one that mattered).* The same-name-on-two-teams guard dropped any player whose name
     appeared under two team labels. The clip rows spell our own team both `Wisconsin-(Whitewater) Warhawks` and `WWW`,
     so **every UWW player was thrown away** -- McEwen had 0 chains. New `_or_team_akin(a, b)` treats two labels as one
     team when one normalised label is a prefix of the other (`_or_team_canon`'s rule) or when the short one is the
     initials of the long one (`WWW` = Wisconsin Whitewater Warhawks). McEwen: 0 -> **59 chains**.

**Verification.** McEwen's 59 chains: spot-up 29%, off screen 24%, transition 15%, P&R ball handler 10%, 58% of shots
from three -- i.e. the Tendencies box, not a ball handler. 67 players now clear 20 clip chains.

Files touched: `parser_lib/27_shared_video_tagging_helper_functions.py` (22,701 b),
`parser_lib/41_attach_video_tagging_clip_descriptions_2.py` (19,251 b),
`parser_lib/28_attach_video_tagging_clip_descriptions.py` (13,171 b),
`parser_lib/41b_offensive_roles.py` (26,280 b),
`parser_lib/87_build_html_scouting_brief_for_upcoming.py` (425,735 b).

**Still open:** the one-page "what matters" top of the brief (#4, deferred); the tracking measurement run
(rim anchors on, `PLAYER_TRACKING_TYPE = "20 Clips"`); `_trk_link` fragmentation (46 tracks/clip vs 10 players).


## 2026-11-17 -- WHAT MATTERS: the one-page digest under KEYS TO VICTORY

Requested: "Create the one-page 'what matters' right under the keys to victory. I may want to combine them after
seeing your first example." Built in `87_build_html_scouting_brief_for_upcoming.py` as `_wm_what_matters()`, called
immediately after the KTV card closes, so it is the next thing on the page.

**The split that makes it combinable.** KEYS TO VICTORY are the INSTRUCTIONS. This page is the EVIDENCE under them:
what each instruction is worth, who makes it happen, and which key covers it. It introduces no new analysis -- every
number comes from tables already printed further down the brief (`uww_pbp_box_score`,
`uww_opponent_prior_games_box_score`, `uww_offensive_roles`, `uww_player_tendencies`), so the two can never disagree
and merging them later is a layout change, not a data change.

**What's on it.**
1. One-sentence verdict: the biggest factor and the man to take away.
2. The four factors as **points per game**, biggest first, us vs them, with a plain-English "why" per row.
   A point of eFG% = 2 points on every FGA; a turnover = one possession at that team's own PPP; an offensive rebound
   = a fresh possession at 0.30 of a normal one (the standard second-chance discount, since it is a putback into a
   set defense); extra free-throw trips at that team's own FT%. The same stat is one team's offense and the other's
   defense, so the two rates are blended 50/50 rather than trusting either. NET is us minus them.
3. WHO DECIDES IT: their three leading scorers -- box-score line, the first clause of their film tendencies, and
   their offensive role (carrying the "(box score only)" tag when the role had no film).
4. THE KEY THAT COVERS IT: each top factor matched to a brief key by keyword, so the page points at the instruction
   instead of restating it.
5. A confidence line naming the sample ("Built on 2 UW-Whitewater games and 3 Elmhurst games").

New CSS lives in `_SB_CSS` under the `.wm-` prefix. `WHAT MATTERS` was added to `_AN_DROP` so `ANALYSIS_MODE`
(parser_analysis, no UWW information) leaves the page out -- it compares the two teams.

**Elmhurst, Nov 18 (real output, preview at `what_matters_preview.html` in the repo root).**
Shot quality +7.0 a game to us (52.8 vs 48.9) | Free-throw rate +2.3 (51.4 vs 30.4) | Offensive boards +1.4
(37.3 vs 33.3) | Turnovers -0.9 (18.6 vs 15.9). Trelenberg 16.0 a game on 7.7 threes at 43%.

**Two bugs found while building it.**
- `_KEYWORD` for the free-throw row was `line`, which matches "lineup" -- the row pointed at "Attack lineup of
  Boone, Ketchum, ...". Fixed with word boundaries.
- **CONFIRMED BUG (fixed): every three-pointer was filed as "Other 2" in `player_shot_zones()`
  (`85_scouting_notes_and_keys_to_defending.py`).** `shot_type` arrives NUMERIC from the play-by-play parser, so
  `s["shot_type"].astype(str) == "3"` compared against `"3.0"` and was never true. `uww_player_shot_profile.csv`
  had `three_att = 0` for all 19 players while the box scores showed Trelenberg at 23 attempts; the brief's WHERE
  THEY SHOOT table called him 81% mid-range twos, and the roster's Driver read keys off the same numbers. Fixed to
  compare numerically; Trelenberg now reads 23 threes at 43.5%, Boone 16 at 43.8% -- matching the box score exactly.
  (This is why the new page takes its three-point numbers from the box score, not from the shot profile.)

**DECIDED (11/17):** keep the two sections as they are -- KEYS TO VICTORY (instructions) then WHAT MATTERS
(evidence). Corey reviewed the Elmhurst example and said to keep it as is; do not merge them into one section.


## 2026-11-17 (later) -- WHAT MATTERS: the net ratings were wrong (fixed)

Corey, on the first Elmhurst page: "Do these net ratings look correct?" They did not. **Three faults, all in
`_wm_what_matters()`'s points conversion. If a brief was produced between the two entries above, its WHAT MATTERS
numbers are wrong -- re-run it.**

1. **Baseline (the one that mattered).** Each team was compared with the OTHER TEAM'S SCHEDULE -- our 52.8 eFG
   against "Elmhurst allow 43.0" -- and both halves were then ADDED. Elmhurst's 43.0 was earned against DePauw,
   Hope and Ripon; our 51.6 allowed came from Carroll and Ripon. The two halves are the same schedule comparison
   from opposite ends, so adding them counts it twice instead of cancelling it. Shot quality printed **+7.0 for
   us** when the matchup estimate is **-2.8 against us** -- a sign error in the headline verdict -- and the page
   totalled +9.8, a blowout nothing in the data supports.
2. **Free throws counted double.** `... * fga_g * 2 * ftpct`: a free throw is worth about 0.66 points, not 1.3.
3. **Offensive boards against the wrong denominator.** `poss_g * 0.30` stood in for rebound chances. The chances
   are the missed shots (33.4 a game here), and the board is a fresh possession at the going PPP.

**The fix.** What a team should do IN THIS GAME is the midpoint of its own rate and the other team's matching
defensive rate -- the usual matchup estimate with no league average to divide by. The two midpoints are compared,
which takes both schedules out of it. The US / THEM columns now show those expectations (header: "Us here" /
"Them here"), not season averages, and the verdict ends with what the four rows add up to.

**Cross-check** (this is the test to repeat if the conversion is ever touched again): expected points built
independently from the same rates give 72.3 us / 68.6 them, a +3.7 margin from shooting and free throws -- exactly
what the shot-quality and free-throw rows sum to. Season averages are 75.5 and 72.7, so the level is right too.

**Elmhurst, Nov 18, corrected:** free-throw rate **+6.5** (44.0 vs 27.0) | shot quality **-2.8** (47.9 vs 50.3) |
turnovers **-1.1** (18.1 vs 16.5) | offensive boards **-0.7** (30.3 vs 32.3). Total **+1.9**, a one-possession
game. The real edge is the line, not shooting -- and the three negative rows agree with the staff's own keys
("BE STRONG & PHYSICAL V. THEIR PRESSURE", "WIN THE GLASS & TURNOVER BATTLES!"), which the broken version
contradicted.

Preview regenerated at `what_matters_preview.html` (repo root, 42,190 b).


## 2026-11-17 -- the upcoming opponent's FastScout report must match the game date

Requested, with FastScout showing Elmhurst twice -- "Nov 18, 2026" (Andy Fitzgerald) and "Dec 02, 2025" (Luke
Freitag, last modified Nov 16, 2026, so it sorts near the top): "make sure that our scouting reports are pulling
only coaching scouting reports from FastScout that match the Game Date. I don't want it using the one from the
game from 2025-2026."

**Checked first: today's brief is already correct.** `uww_opponent_game_plans` has Carroll 2026-11-07, Ripon
2026-11-14 and Elmhurst **2026-11-18** -- each opponent's plan from the report written for that game. The
download end was already strict: `_find_matching_scout_document_row` (02) matches the documents page's Game Date
column including the year, which was fixed earlier when Ripon's brief picked up St. Thomas's 11/14/**25** report.

**What was NOT checked -- the other end.** When no report for the upcoming game is on disk, `_hist_paths` falls
back to the most recent OLDER report and every downstream cell treats its keys, strengths and schemes as the plan
for THIS game. Nothing fails; the only sign is a small "2025-26" tag beside the keys on the brief. That is exactly
the case Corey was worried about, and it would have happened the moment the 11/18 download failed.

**The guard** (`08_parse_each_opponent_fastscout_scoutbuilder.py`): the upcoming game's date and opponent come from
the schedule built in 02 (`Upcoming == "Yes"`, `_parsed_date`, else `parse_schedule_date`). The report chosen for the
upcoming opponent must carry that date. If it doesn't, it goes into `scout_report_stale[opp] = (filename, the date
it was written for, the date it had to match)`, is dropped from `scout_reports_upcoming`, and prints a `!!` line
naming both dates. `10_extract_uw_whitewater_offensive_and.py` then drops that opponent's rows from
`all_game_plans` -- what the app, the keys to victory and the brief read -- while `all_game_plans_history` keeps
them, since 11 / 12 need those keys paired with the game they were written for. The report also stays in
`scout_reports`: the roster and the season stats are its own game's and are still right.

`SCOUT_REPORT_MUST_MATCH_GAME` (default **True**) turns the enforcement off; the `!!` line prints either way.

**Known consequence -- preseason and season-opener briefs.** When the only report for the upcoming opponent is
last season's, that is now a stale report and its staff keys are dropped, so a preseason brief comes through with
data-driven keys only instead of last season's staff keys tagged "2025-26". If that is not wanted for a
scrimmage or an opener, set `SCOUT_REPORT_MUST_MATCH_GAME = False` for that run.

Tested offline against the real inputs folder, four cases: this game's report present (passes, named in the log);
only the Dec 02 2025 report (flagged, dropped); both present (the 11/18 one is used); a report for a LATER game
(11/21) with this game's missing (flagged, dropped).


## 2026-11-17 -- WHAT MATTERS: the man named in the verdict follows the factor

Corey, reading "This game turns on free-throw rate ... and Dominic Trelenberg is the one to take away (16.0 a
game)": "Why is the Dominic Trelenberg comment in there? Shouldn't it list out which player of theirs gets to the
free throw line the most?" Right -- the verdict named the LEADING SCORER whatever the factor was, so the sentence
read as a non sequitur unless shot quality happened to win.

`_wm_face(k, net)` now picks the opponent player the winning factor actually runs through, and the clause says
what he does about it:

| factor | net our way | net their way |
|---|---|---|
| Shot quality | the leading scorer, with his three-point percentage ("the one to take away") | same |
| Free-throw rate | **who fouls the most** -- we are the ones getting there, so the man is the one to go at | who draws the most attempts ("lives at the line") |
| Offensive boards | the offensive-rebound leader ("the one to box out") | same |
| Turnovers | their most turnover-prone ("gives it away most") | their steals leader ("takes it off us") |

**Ties.** `idxmax()` hands a tie to whoever sorts first -- the same fault as the 11/14 `_pn_sole_leader` bug (Jose
Gonzales called "primary creator" over three players with the same 2 assists). Two tied are both named, with the
verb and "each" adjusted; three or more and no one is named, the clause is simply left off. An 8-minutes-a-game
floor keeps a 4-minute player with 2 fouls from topping a per-game rate.

Elmhurst now reads: "... and **Aidyn Boone** and **Vinnie Adjahoungbeta** foul the most (3.3 a game each) -- go at
them." Both branches of all four factors were run against the real box score: Trelenberg (16.0, 43% from three) /
Boone + Adjahoungbeta (3.3 fouls) / Trelenberg (4.7 attempts) / Adjahoungbeta (3.7 offensive boards) / Cherry (2.0
turnovers) / steals correctly left unnamed -- Ketchum, Adjahoungbeta and Marshall are all on 1.7.


## 2026-11-17 (third pass) -- the net ratings, again: free throws are not free

Corey: "I also am not sure that the net ratings are correct yet." He was right again. The 11/17 fix corrected the
BASELINE (midpoints instead of each team against the other's schedule) but kept converting each factor to points
on its own, and the free-throw row was still badly wrong.

**The fault.** Extra trips to the line were counted as pure added points: 9.8 extra attempts x 66% = +6.5 a game.
But a trip to the line USES UP the possession it came from -- the possession identity says so outright
(`P = FGA - OREB + TO + 0.475*FTA`) -- so those trips replace field-goal attempts worth about a point each. The
free-throw edge is worth about **+0.9**, not +6.5, and the error was large enough to flip the page's verdict: it
called the game "+1.9 to us" when the model says we should expect to trail by about four.

**The fix: one scoring model instead of four conversions.** FGA is solved out of the possession identity, with
`TO = TOV*P`, `FTA = FTR*FGA`, `OREB = ORB*(1-FG%)*FGA`:

    FGA    = P * (1 - TOV) / (1 + 0.475*FTR - ORB*(1 - FG%))
    points = 2*eFG*FGA + FTR*FGA*FT%

Each factor is then worth what we lose by playing it at their rate with everything else held (swap one,
recompute, difference). The rows add up to the expected margin because they are differences of one model rather
than four separate conversions.

**VALIDATION -- repeat this if any of it is touched.** Fed a team's own rates and pace, the engine must return
that team's real scoring. UW-Whitewater: 75.5 points on 54.5 attempts vs 75.5 on 54.5 actual -- exact. Elmhurst:
74.7 on 63.1 vs 72.7 on 61.3, about two points high because ORB% has its own denominator (offensive over
offensive plus defensive rebounds, not over missed shots). The old per-factor conversions passed no such test.

**Elmhurst, Nov 18, third version:** shot quality **-2.6** | turnovers **-1.3** | free-throw rate **+0.9** |
offensive boards **-0.8**. Expected here: UW-Whitewater 70, Elmhurst 74. The page now leads with shot quality and
names Trelenberg, which is the right man for that factor.

**The three versions, for the record:** +7.0 / +2.3 / +1.4 / -0.9 (schedule double-counted), then
+6.5 / -2.8 / -1.1 / -0.7 (baseline fixed, free throws still free), now -2.6 / -1.3 / +0.9 / -0.8. Any brief
produced before this entry has the wrong numbers on that page.


## 2026-11-17 -- WHAT MATTERS: the countable version of each row, and where this sits next to Dean Oliver

Corey: "I don't understand how 44.0 is +.9 compared to 27." Fair -- the rate columns showed a 17-point gap beside
a net under a point. A new **IN THIS GAME** column now carries the countable thing behind each rate, us v them,
from the same model: points from the floor, giveaways, second shots, free throws. The footnote explains the one
thing a reader has to know: those counts carry every factor at once, while NET moves one factor and holds the
rest, so the two can differ without contradicting each other. Free throws spelled out: 25 trips against 17 is
worth about +5.4, the ~5 shots from the floor those possessions cost is about -4.5, net about +0.9 -- roughly a
third of a point a trip, not the whole trip.

**Against Oliver.** Same four factors, same definitions for eFG% and ORB%. Two deliberate departures, both
already in the code: free-throw rate is FTA/FGA (the Basketball-Reference convention) where Oliver's original is
FTM/FGA, and possessions use 0.475 (Ken Pomeroy's college coefficient, a change Corey requested) where Oliver
uses 0.44.

**The real difference is the weighting, and the two sections of the brief disagree because of it.** Oliver's
40 / 25 / 20 / 15 are fixed league-average importance weights, and `_SB_FF_WEIGHTS` (section 87, line ~881) uses
them for the app's Four Factors dialog. WHAT MATTERS does not weight at all -- it prices each factor through the
scoring model for THIS matchup, so a factor's value depends on how big that particular gap is and what the
possessions around it are worth.

For Elmhurst the two orderings disagree at the top. Oliver's weights on the unadjusted season rates:
FT Rate +3.15, eFG +1.56, ORB +0.80, TOV -0.68 -- free throws first. WHAT MATTERS: shot quality -2.6, turnovers
-1.3, free throws +0.9, boards -0.8 -- shooting first. Both are "the four factors"; they answer different
questions (fixed importance on raw season edges vs what each is worth in this matchup once free throws are
charged for the possessions they use). Worth knowing before a coach puts the two side by side.


**Labelled, both sides (11/17, "Leave them and label them").** The two rankings stay as they are, each saying
what it answers:
* `streamlit_app.py`, the Four Factors dialog (~line 14410): a second `st.caption` -- this ranks by Oliver's
  fixed weights on season rates, the brief's WHAT MATTERS prices each factor for this opponent with free throws
  charged for the possessions they use, so the two can lead with different factors and neither is wrong.
* `87`, WHAT MATTERS: a visible `mini` line under the table saying the same thing from the other side, with a
  link to the app's dialog -- on the page, not only in the footnote, since nobody opens a footnote mid-practice.
  The footnote also now states plainly that these ARE Oliver's four factors, names the two definition
  departures (FTA/FGA rather than FTM/FGA; 0.475 rather than 0.44) and says the ranking is the part that is not
  his.


## 2026-11-17 -- WHAT MATTERS: the duplicated blocks taken out

Corey, on the player cards and the key list: "I think we need to remove this part of that section because it's
duplicated throughout the scouting report." Removed from `_wm_what_matters()`:

* **WHO DECIDES IT** (three player cards) -- the same tendencies line and the same offensive role the personnel
  section prints further down, in its own cards. With it went `_wm_player_card()`, `_agg`, and the
  `uww_offensive_roles` / `uww_player_tendencies` reads that only fed it.
* **THE KEY THAT COVERS IT** -- it restated keys printed a few inches above it. With it went `_KEYWORD` and
  `_wm_key_for()`.
* Their CSS (`.wm-who`, `.wm-p*`, `.wm-swing*`).

What is left is only what appears nowhere else on the brief: the verdict, the four factors priced for this
matchup with the countable column, the Oliver label, and the expected score. The man named in the verdict stays
-- that is one name tied to the deciding factor, not a roster block, and `_wm_face` still needs `_all`.

87: 453,097 -> 448,323 b. The page is now about half a page, which is what a one-pager under the keys should be.


**Column renamed (11/17, requested): "Net" -> "PPG difference"**, in the table header and everywhere the
footnote referred to it. Both say the same thing -- the points a game that factor is worth to us -- and the new
label says it without a coach having to work out what "net" is the net OF.


## 2026-11-18 -- "FOUR FACTORS", and every section behind an expander

Two requests: rename the section, and "I'm looking for the scouting briefs to show the most important
information and then hide the rest of it behind an expander", with Streamlit's lazy-loading `st.expander`
example as the model.

**Renamed.** WHAT MATTERS -> **FOUR FACTORS** (the scales icon, matching the app's own Four Factors dialog).
`_AN_DROP` updated with it, or `parser_analysis` would stop leaving the section out.

**Expanders.** The brief is a file that gets emailed and printed, so the HTML equivalent of `st.expander` is
`<details>`, which the brief already uses for the play-call tables. `_sb_collapse()` runs over the output chunks
just before they are joined: every run from one section header to the next becomes
`<details class="secdet"><summary>` + that section's own header bar + `</summary>` + its content. The header bar
IS the summary, so the brief opens as a page of headings with a chevron on each.

* `BRIEF_OPEN_SECTIONS` (notebook cell) decides what starts open; default `("KEYS TO VICTORY", "FOUR FACTORS")`,
  matched case-insensitively against the title, so "KEYS" is enough.
* `BRIEF_COLLAPSE_SECTIONS = False` turns the whole thing off and prints the brief as one long page again.
* Banners, dividers and the footer are left alone -- they are not sections and are needed on sight. A section
  header with no body under it is left alone too.
* **Printing is already handled**: the `<head>` script opens every `<details>` on `beforeprint` and closes them
  again on `afterprint`. That was added for the collapsed play-call tables and covers this for free -- a printed
  or PDF'd brief is still the whole brief.

Checked against the brief Corey generated at 10:26 UTC: 12 sections, every one wrapped, KEYS TO VICTORY open.
FOUR FACTORS will join it once the brief is run again (that copy still has the old section title).


## 2026-11-18 -- the Four Factors header IS the verdict

Corey: "Instead of 'FOUR FACTORS', I want it to say 'This game turns on shot quality: ...' before it is
expanded. Expanding the section will give the full Four Factors table."

The section's header bar is now the verdict sentence itself, so closed it already answers the question and
opening it is for the table behind the answer. The verdict is therefore built BEFORE `section()` is called --
`_wm_face`, `_top` and the `_v` string all moved above it -- and the separate `<p class="wm-verdict">` is gone.
`.sect .t .wm-sumline` styles that one header as a sentence (weight 600, normal letter-spacing, body colour)
with the bolded parts in Warhawk purple.

**`<!-- FOUR FACTORS -->` inside the title is load-bearing**, and invisible to a reader. Two things match on
section titles: `_AN_DROP` (ANALYSIS_MODE decides what to leave out) and `BRIEF_OPEN_SECTIONS`. With the title
now a sentence about us and them, neither had anything to match, and `parser_analysis` would have started
printing a UW-Whitewater comparison into a no-UWW brief. `_sb_collapse` strips `<!--` / `-->` before matching so
the name still works for both.

`BRIEF_OPEN_SECTIONS` default is now `("KEYS TO VICTORY",)` alone -- Four Factors starts closed by design.

Demo rebuilt from Corey's 10:26 brief: 12 sections, KEYS TO VICTORY open, the Four Factors bar reading
"This game turns on shot quality: ..." and opening to the table.


## 2026-11-18 -- starters across the top of each roster, and the expander icon

**The five starters, in a row.** Requested: "Just put the 5 starters in a horizontal line with their photos,
offensive and defensive roles and main information (one to two sentences) about them. Then there should be a
collapsible section underneath that opens the current roster section." New `_starter_strip(side, names,
stats_df)` in 87 draws photo, name (linked into the app), bio, the per-game line, Off and Def roles and one or
two sentences per starter, five across. **It reads everything from `_roster_player()`** -- the same builder the
roster table underneath uses -- so the strip can never say something different from the card it sits above.
The sentences are his lead notes first (the 2-for-1 call, a transfer line, the coaches' own read), then whatever
the Offense and Defense columns lead with, de-duplicated, two at most.

Under the strip, everything that was the roster section -- every starter's card, every bench tier, the notes --
is inside `<details class="rosdet">` ("Full roster"). `BRIEF_OPEN_SECTIONS` default is now `("ROSTER",)`, so a roster
section opens to its strip with the rest one click down.

**KEYS TO VICTORY is not collapsible at all** (requested: "can be kept out of a collapsible section and should
always be visible") -- not an expander that starts open, no expander: `_SB_FIXED` / `BRIEF_FIXED_SECTIONS`
(default `("KEYS TO VICTORY",)`) makes `_sb_collapse` emit those sections exactly as they were built, so there is
no chevron to click and no way for anyone to collapse the one section that has to be read.

Tested in isolation against six fake players: 5 drawn and the 6th cut, balanced divs, a missing photo, NaN and
None stats, a dict instead of a Series, tuple and plain-string read items, a line repeated between lead and
offense (de-duplicated to one), and an empty starter list (nothing emitted at all).

**CONFIRMED BUG (fixed) -- the expander icon was a tofu box.** Corey: "I don't think the icon for the expander
is working." `content: "\25b8"` (and `\25be`): Montserrat has neither glyph, so the browser drew its .notdef
box with the codepoint inside, and the open-state `rotate(90deg)` turned that box on its side -- which is what
the screenshot showed. Both are now triangles **drawn with CSS borders** (`border-left` solid, top and bottom
transparent), rotated 90 degrees when open. A border triangle is a shape, not a character, so no font can fail
to render it. The rule holds for anything added to this brief later: it is printed and PDF'd on machines whose
font fallback is unknown, so symbols get drawn, not typed.


## 2026-11-18 -- Expand all

Requested: "Create an expand all button or option somewhere." One button, top right of the page, above the
banner. It opens EVERY `<details>` in the brief -- the section expanders, the full-roster blocks and the
play-call tables that were already collapsible (15 of them on the Elmhurst brief) -- and re-labels itself
"Collapse all" once everything is open.

* It stays in step with the chevrons: opening or closing any single section re-labels the button. `toggle` does
  not bubble, so the listener is registered on `document` with capture, which is how one listener hears all of
  them.
* Built in the final assembly rather than through `add()`. It belongs to the page, not to a section, and
  `add()` would have dropped it in ANALYSIS_MODE, where everything before the first section is skipped.
* `.xall` is `display: none` until the script sets `.js` on `<html>`, so nobody is shown a button that cannot
  work, and `@media print` hides it -- printing already opens everything by itself.
* Not emitted at all when `BRIEF_COLLAPSE_SECTIONS` is False: with nothing collapsed there is nothing to expand.


## 2026-11-18 -- the starters row is always on the page

Requested, looking at the rendered strip: "I want these removed from the roster collapsible section. So the five
starters row should always be visible." Both ROSTER sections join KEYS TO VICTORY in `_SB_FIXED` --
`BRIEF_FIXED_SECTIONS` now defaults to `("KEYS TO VICTORY", "ROSTER")`, so neither is wrapped in a section
expander at all and neither can be collapsed by anyone.

The rosters keep their own inner **Full roster** expander: the five-across strip is always on the page, and the
cards, the bench and the reads are behind that one click. `BRIEF_OPEN_SECTIONS` now defaults to empty -- with
Keys and the rosters always on, everything that is still an expander starts closed.

So the brief reads, top to bottom: banner -> Keys to Victory (fixed) -> the Four Factors verdict in one line,
openable -> the opponent's five starters (fixed) with the full roster one click down -> our five -> every other
section closed -> Expand all, top right, for the whole lot at once.


## 2026-11-18 -- recent results gets the same treatment

Requested: "I want to do something similar with the recent results section." It was five chips and nothing else,
so the shape is: the last five games always on the page, the rest of their season behind one expander.

* The section joins `_SB_FIXED`, under both of its titles -- "RECENT RESULTS" and, on a preseason brief,
  "HOW THEY FINISHED LAST SEASON" -- so it can never be collapsed.
* A record line above the chips: `5-3 so far - 3-1 at home - 2-2 away`, from `opp_before`'s own outcomes, with
  the home and away halves left out when there are none.
* Games older than the last five go into `<details class="rosdet">` ("Every other game -- N earlier games this
  season"), the same control the roster uses. `_rs_chip()` builds a chip for both lists, so the two can't drift.

Tested against 0, 1, 3, 5 and 8 games: nothing at all for 0; chips only up to 5; at 8, five chips and an
expander holding the other three; balanced markup and a correct record line in every case. Elmhurst has three
prior games, so right now it shows the record and three chips with no expander.

`BRIEF_FIXED_SECTIONS` default is now
`("KEYS TO VICTORY", "ROSTER", "RECENT RESULTS", "HOW THEY FINISHED LAST SEASON")`.


## 2026-11-18 -- every section: a real headline, the rest behind one expander

Requested: "Do the same with all other sections as well", and, asked whether to write a real headline per
section or just hide the body behind a generic bar, Corey chose the real headline.

**The mechanism.** `_sb_sechead(html)` emits a `<div class="sechead">` straight after a section header.
`_sb_collapse` recognises it: header and headline stay on the page, everything after them goes into one
`<details>` ("Show the detail -- tables, reads and notes"), and the section is never wrapped in a section
expander of its own. A section that emits no headline keeps the old behaviour and collapses whole. Each
headline is computed from the very data that section is about to render, so the two cannot disagree, and each
prints nothing when its data is missing.

| section | headline | source |
| --- | --- | --- |
| TEAM STATS | Biggest gap: FT Rate -- us 51.4, them 30.4 (ours) | `_ff_top`, already ranked for the Bottom Line |
| TOP LINEUPS (theirs) | Most minutes: Boone / Trelenberg / Cherry / Pearson / Adjahoungbeta -- 37 min, -3 net | `lineups` |
| OUR TOP LINEUPS | Most minutes: Madson / Robinson / McEwen / Rogers / Teague-Johnson -- 25 min, -5 net | `_uww_lu` |
| HOW THEY GUARD SCREENS | Against the ball screen they mostly flat hedge -- 1 of 3 tagged (+ "thin sample, confirm on film" under `_scv_thin_n`) | `_scv_t` |
| WHAT TO PLAY THEM IN | Play them in <defense> -- N.NN points a possession on N tagged | `_pf_opp`, 3+ clips |
| HOW THEY RUN OFFENSE | Most-used set: Motion -- 14 tagged possessions, 0.43 points each | `uww_play_call_summary` |
| HOW WE RUN OFFENSE | Most-used set: Motion -- 24 tagged possessions, 0.77 points each | same |

`_lu_short()` turns "Aidyn Boone, Dominic Trelenberg, ..." into "Boone / Trelenberg / ..." -- five full names do
not fit on one line and the surnames are what a coach says out loud.

Tested: the collapse pass against a section with a headline (header + headline out, rest behind the expander),
one without (collapses whole) and a fixed one; and every headline computation above run against the real CSVs,
which is where the table's example values come from.

**Still collapsing whole, having no headline yet:** THIS SEASON vs LAST SEASON, LATE-GAME FOUL LIST, WHEN WE'VE
PLAYED <OPP>, TWO-FOR-ONE, NEEDS TAGGING OR STAFF INPUT, SELF-SCOUT FROM THE FILM. They are situational or
list-shaped; say the word and they get headlines too.


## 2026-11-18 -- TEAM COMPARISON, and the headline that named our own set as theirs

**Combined (requested): "Combine these two sections into a 'Team Comparison' section."** FOUR FACTORS and TEAM
STATS are one section now, `📊 TEAM COMPARISON`: the section header, then the verdict sentence as its headline
line (`_sb_sechead`, the same treatment every other section got), then behind "Show the detail" the four-factors
table, the Oliver label, the expected score and -- under a "Season averages, per game" sub-heading -- the strip
that used to be TEAM STATS. The old TEAM STATS section is gone. `_AN_DROP` now matches TEAM COMPARISON, or
`parser_analysis` would start printing a UWW comparison into a no-UWW brief.

Its old headline went with it, and that is a relief: it read **"Biggest gap: FT Rate -- us 51.4, them 30.4"**
off `_ff_top`, which is Dean Oliver's FIXED weighting, while the table two inches above it had free throws
FOURTH at +0.9 and shot quality first. Two rankings of the same four factors contradicting each other on one
page -- the exact confusion the 11/17 labels were written to keep apart. Combining the sections removes it.

**CONFIRMED BUG (fixed) -- "HOW ELMHURST RUNS OFFENSE" was headlined with OUR set.** Corey: "something doesn't
seem correct with the headlines that were created." `_sb_pc_top()` read `uww_play_call_summary` directly, and
`side` there names the FILE a clip came from, not whose possession it was: the Opponent file carries our own
offensive possessions from that game as `possession_side = "Defense"`. The headline therefore read
**"Most-used set: Motion -- 14 tagged possessions, 0.43 points each"**, which is OUR Motion run against them
(hence the key "Feature our best look: Motion"). This is the same class of fault `_offense_rows()` was written
for -- its docstring records a SLOB finished by a Ripon player turning up under our own sets.

Fixed by going through `_offense_rows()`, the filter the section's own tables use, and dropping the
"unspecified" bucket as they do. Elmhurst now reads **"Most-used set: Flow -- 7 tagged possessions, 1.43 points
each"**, which agrees with the key "Take away their go-to set: Flow". Ours is unchanged at Motion, 24 at 0.77,
though its third row moves, so the filter mattered on both sides.

**Rule for any future headline: compute it through the section's own selection, never from the CSV directly.**


## 2026-11-18 -- lineup cards, and the two foul flags on the starter cards

**OUR TOP LINEUPS & 3-MAN COMBOS, in the roster's shape** (requested: "three cards always visible which show
the top lineups by MIN, +/-, and PPP. Then have the expandable full table below. Do this for 5 and 3 man
lineups"). `_lu_cards(side, five_df)` draws a row of cards for the five-man units and another for the trios,
then the existing `lineups_table` / `combos_table` sit behind one "Full tables" expander. The section joins
`_SB_FIXED` ("OUR TOP LINEUPS"), so the cards cannot be collapsed, and the one-line headline it had is gone --
the cards say it with the numbers attached.

* **One implementation, shared.** `_unit_clips()`, `_unit_on()` and `_unit_ppp()` were lifted out of
  `combos_table` into the enclosing scope and `combos_table` now calls them, so a card and the table row it
  stands for match possessions to units the same way -- that function's own note demanded no duplicate clip
  matching. Five-man PPP comes from `_five_ppp_map()`, the same "Personnel grouping" rows the table's PPP
  column ranks on; PPP needs 3+ tagged possessions, as there.
* **CONFIRMED CHANGE -- minutes floors on the cards.** Without them "Best +/-" and "Best points per
  possession" both landed on a five-man unit that had played FOUR minutes (+9, 1.71 PPP). They now rank only
  units clearing the same floor the tables use (`five_min_minutes` 8.0; our trios `uww_three_min_minutes` 40),
  and if nothing clears it the best of what exists shows with a `*` and a line saying so -- the convention the
  lineup tables already use.
* **Merged titles.** One unit often tops more than one column early in a season, and three identical cards
  read as a rendering fault. Titles merge onto a single card instead: our trios currently show one card,
  "Most minutes, best +/- and best points per possession -- Madson / McEwen / Rogers, 43 min".
* Current output: five-man "Most minutes: Madson / Robinson / McEwen / Rogers / Teague-Johnson, 25 min" and
  "Best +/- and best points per possession: Madson / Robinson / Lukenbill / McEwen / Teague-Johnson, +6 in 8
  min".

**The two late-foul flags on the starter cards** (requested: "Add the foul late and don't foul late flags to
the bottom of the starters cards. But only those 2 flags."). Same source, wording and styling as the player
card's own flag -- `_foul_by`, from the late-game foul list -- and **no neutral chip**: a card shows one of the
two calls or nothing at all. Opponent side only; those calls are about fouling THEM. Checked against the real
table: Cherry "Don't foul late" (87.5% FT), Ketchum "Foul him late" (25%), Boone neutral so nothing, a player
missing from the table nothing, and our own side nothing.


## 2026-11-18 -- lineup cards: three always, no headers, both teams

Requested: "Don't dynamically group the top lineups by MIN, +/-, and PPP even if they are the same lineups.
List all three of them separately. Remove the 'OUR TOP LINEUPS & 3-MAN COMBOS' header. And this also needs to
be done for their top lineups."

* **No grouping.** The merge-identical-titles behaviour from an hour ago is out: three cards, in that order,
  always. A unit that tops two or three columns simply appears on each of them.
* **No section header, either side.** Neither `section("TOP LINEUPS & 3-MAN COMBOS")` nor its OUR counterpart
  is emitted. The cards are the heading. The methodology footnote that hung off each title now rides on that
  side's "Full tables" bar (`_lu_note`), so the link to the notes page is not lost with the header. With no
  header of their own, both blocks ride inside the roster section above them, which is itself always visible,
  and "OUR TOP LINEUPS" came out of `_SB_FIXED` as a title that no longer exists.
* **Theirs now matches ours**: `_lu_cards("Opponent", lineups)` above a "Full tables" expander holding
  `lineups_table` and `combos_table`, and their old one-line headline is gone.
* **PPP says how many possessions it rests on.** Their most-used five showed "1.83 PPP" -- true, and on SIX
  tagged possessions. The card's sub-line now reads "37 min - -3 - 1.83 PPP on 6 tagged" so the number cannot
  look better founded than it is.

Both sides run against the real tables. Theirs: five-man most minutes Boone / Trelenberg / Cherry / Pearson /
Adjahoungbeta (37 min), best +/- Boone / Trelenberg / Marshall / Cherry / Adjahoungbeta (+5 in 9), best PPP the
most-used five (1.83 on 6); trios most minutes Boone / Trelenberg / Cherry (60 min), best +/- Colvin / Ketchum
/ Smith (+11 in 16), best PPP Boone / Pearson / Adjahoungbeta (1.83). Ours: 25-minute five, the 8-minute five
at +6 for both +/- and PPP, and one trio (Madson / McEwen / Rogers, 43 min) on all three cards.


## 2026-11-18 -- the 3-man table picked like the 5-man one, surnames in both

Requested: "The 3 man lineup table should be formatted similar to the 5 man lineup with the top 2 of each of
the 3 metrics. Remove first names to make it cleaner."

`combos_table` no longer ranks every trio by shrunk margin per 40 and prints the best three. It is picked the
way `lineups_table` picks fives: **the top 2 in MINUTES, in +/- and in PPP**, each trio listed once however
many columns it tops, with its top-2 values bold. PPP still needs 3+ tagged possessions to be ranked on, the
`*` still marks a trio under the minutes floor, and trios with identical numbers still collapse to one row
with "(+N identical)" -- that was `_rank_units(collapse_twins=True)` and is now inline, since the new
selection does not go through `_rank_units`.

Our side keeps the "Feature the ... combo" key's own bar (games played, on/off positive), but only when at
least one trio clears it -- with two games played nobody has 3 GP yet, and without that guard the table would
have come out empty.

**Surnames in both tables.** "Collin Madson, Kelton McEwen, Rashad Rogers" is now "Madson / McEwen / Rogers",
in the five-man table too, with the full names on the cell's tooltip so nothing is lost.

Checked against the real tables, both sides. Ours: 5 rows, 6 bolded cells -- Madson / McEwen / Rogers 42.8 min
and Madson / McEwen / Teague-Johnson 42.4 for minutes, Madson / Rogers / Castillo +13 and Madson / Lukenbill /
McEwen +12 for +/-, 1.47 and 1.33 for PPP. Theirs: 6 rows, 6 bolded -- Boone / Trelenberg / Cherry 60.3 and
Boone / Trelenberg / Adjahoungbeta 57.9, +12 and +11, and two trios tied at 1.83 PPP.


## 2026-11-18 -- validating the lineup minutes: the number was right, the heading was wrong

Corey: "Validate that this data is being calculated correctly. I don't think a 3 man lineup can be averaging
this many minutes per game." Right to ask, wrong culprit: **MIN in the lineup tables is a SEASON TOTAL**, not a
per-game average. Boone / Trelenberg / Cherry's 60.3 is 20.1 a game across three games, which is ordinary for
three starters.

**Validated four ways before changing anything** (repeat these if the lineup tables are ever reworked):
1. The five-man units sum to **118.6** minutes against **120** of game time (40 x 3 games) -- one unit is on
   the floor at a time, so the total has to land there.
2. The trios sum to **1186** against the **1200** expected: every five contains C(5,3) = 10 trios, so the trio
   total must be ten times game time.
3. No trio exceeds the season minutes of its own least-used player -- 60.3 against Cherry's 66.7, the tightest
   of them, and every one of the top trios passed.
4. Elmhurst's player-minutes sum to 592.8 against 600 (40 x 5 x 3), so the box score behind all of it is sound.

The gap between 118.6 and 120 (and 592.8 against 600) is stint rounding in the play-by-play, not a fault.

**Fixed: the heading.** `MIN` now reads `MIN (3 g)` -- `_min_head(side)` from `_side_games(side)`, counted off
the same box scores TEAM COMPARISON uses -- in the five-man and 3-man tables, both sides. The cards say it in
words: "60 min over 3 games". A per-game reading is no longer available to a tired reader at 6am.


**Minutes now read per game (requested, same morning).** `MIN` became `MIN/G` in both lineup tables, both
sides, and the cards say "21.4 Min/G" -- the column name itself rather than a sentence (requested). Only the DISPLAY divides by games on file (`_min_pg`); the stored
number stays the season total, because the ranking, the minutes floors and the **per 40** column are all
computed from it -- dividing before per 40 would have quietly broken that column. Each minutes cell carries
the total on its tooltip ("42.8 minutes in all"), and the below-floor note now reads in the same units:
"under 20.0 minutes a game together (40 in all)".

Elmhurst's trios now read 20.1 / 19.3 / 14.8 a game instead of 60.3 / 57.9 / 44.3 in all -- the number Corey
expected to see when he challenged it.


**"on N tagged" off the cards (requested: "No where in the scouting brief does it need to say '...on 85
tagged'").** The lineup cards read "0.88 PPP" now. The possession count is still kept in the data -- the
3-possession floor before a PPP can be ranked on still uses it -- and still sits on the table cell's tooltip,
so the sample is one hover away without spending card space on it.

Two other places still put a count in visible text, both older than these cards and both left alone for now:
the WHAT TO PLAY THEM IN headline ("N.NN points a possession on N tagged") and a game-plan sentence that reads
"(1.23 PPP on 7)".


**All of them, then (requested: "Remove those as well").** No possession counts anywhere in the brief's
visible text:
* WHAT TO PLAY THEM IN headline -> "Play them in <defense> -- N.NN points a possession". The 3-clip floor
  still decides whether the line prints at all; it just no longer says so out loud.
* the game-plan sentence under that table -> "They struggle most against X (0.83 PPP) and hurt you most
  against Y (1.42 PPP)".
* HOW THEY / WE RUN OFFENSE headline -> "Most-used set: Flow -- 1.43 points a possession".
* the player card's film line -> "Tagged film: featured in 5 Out Motion (14x), Flow (6x), Cheetah (4x) --
  1.06 PPP." The per-set (14x) counts stay: those are the content, not a sample-size disclaimer.

Every floor and minimum behind these lines is unchanged -- 3 tagged possessions before a PPP is ranked on,
3 clips before a defense family is named, 3 uses before a set is listed. What changed is that the brief no
longer narrates its own sample size; the counts remain in the tables, the tooltips and the app.


## 2026-11-18 -- the lineup cards say what the unit is

Corey picked option B from three mock-ups and asked to fold in two clauses from the others: "31% of their floor
time", who the shooters are, and "Five out, no true big. Adjahoungbeta is the only one on the glass."

A card now reads:

    Most minutes - 31% of their floor time
    Boone / Trelenberg / Cherry / Pearson / Adjahoungbeta
    12.4 Min/G
    12.4 Min/G - -3 - 1.83 PPP
    Four of five take threes: Trelenberg 7.7 3PA (43%), Boone 5.3 3PA (44%), Pearson 3.7 3PA (27%),
                              Cherry 2.7 3PA (50%)
    Five out, no true big. Adjahoungbeta leads the group on the glass (3.7 offensive boards a game).

`_lu_read(side, lineup, grouping)` builds the two lines, `_lu_box(side)` the per-player totals behind them,
`_lu_groupings(side)` the shape. Every clause is read off tables the brief already prints, and any clause
whose data is missing is simply left out -- a trio has no grouping row, so it gets no shape sentence.

Rules, each chosen so the line cannot overstate what is behind it:
* **Shooters**: 1.5+ three-point attempts a game, most first, **four names at most**. A fifth name is the man
  nobody is closing out on, and the line stops being a list of who to chase -- it was listing Adjahoungbeta at
  2.0 attempts and 17% alongside Trelenberg at 7.7 and 43%.
* **Shape**: "Five out, no true big" only when the lineup's own position grouping (3G-2B, 2G-3W ...) carries no
  B. It is the parser's own shape string, not a guess from heights.
* **Glass**: "is the only one on the glass" only when the next man has a third of his boards or fewer;
  otherwise "leads the group on the glass". Per game, like everything else on the card.
* The share is minutes over 40 x games -- the floor time there is to take.

Wording bugs caught in the same pass: "One of 3 take threes" (now "One of three takes threes"), the mixed
word-and-digit counts, and "leads them on the glass" printing on our own cards about our own players.


## 2026-11-18 -- what each lineup struggles with, per card, and the footer collapsed

**Offense and defense on the lineup cards** (requested: "include what each lineup has struggled with
defensively and offensively", then "Make that based on which card is shown"). Each card gets the end of the
floor its own metric is about:

| card | line |
| --- | --- |
| Most minutes | "With them out there: 0.78 (team 0.88) scored, 0.91 (team 0.89) allowed" |
| Best +/- | "That margin is the defense: ... scored, ... allowed" -- or "Neither end stands out" |
| Best PPP | "Offense with them out there: 0.88 (team 0.88) a possession" |

Both numbers are points per tagged possession with those players on the floor, against the same team's own
rate. The defensive half is new: `_unit_clips_def()` matches the DEFENDING five. Checked on the data before
relying on it -- on a defensive row `on_court_lineup` is the defending team's five (UWW defending Alma lists
our five, Elmhurst defending DePauw lists theirs), so the same matching works for points allowed.

**CONFIRMED BUG caught before shipping -- thin pools.** With a 5-possession floor this printed
**"0.14 allowed (team 0.61)"** for Elmhurst. Their whole tagged pool is 38 offensive and 38 defensive
possessions with a lineup attached: 0.61 allowed is not a defensive rate, it is a team whose film is barely
tagged, and a unit's slice of 38 is a handful of clips. Then at a 10-possession floor one of OUR
four-minute fives "allowed 0.31" -- four points across a dozen possessions, not a defensive identity.
Final gate: **100+ possessions in that side's pool on that end, 20+ for the unit itself.** Ours clears it
(706 offensive, 564 defensive; 85-115 per unit), so the line shows for us now; Elmhurst's cards carry no
two-way line at all until more of their film is tagged. A missing line is the honest output here.
Also: the +/- card only credits an end that beats the team rate by 0.05 or more, instead of crediting one
that wins only after rounding.

**The footer is collapsed** (requested: "This information should be in a collapsible section as well and be
collapsed by default"). "How this brief was built -- sources, the film tagged behind it, methodology" wraps
the generated-from paragraph, the Built from list and the methodology link. It still prints in full, since the
`beforeprint` handler opens every `<details>`.


**Card layout (requested 11/18):** the share of floor time came out of the card's title and sits with the
minutes it belongs to; the margin and PPP moved to a line of their own under it.

    MOST MINUTES
    Boone / Trelenberg / Cherry / Pearson / Adjahoungbeta
    12.4 Min/G
    12.4 Min/G - 31% of their floor time
    -3 +/- - 1.83 PPP
    Four of five take threes: ...
    Five out, no true big. ...


## 2026-11-18 -- TEAM COMPARISON opens with cards, not a sentence

Requested: replace the section's one-sentence verdict header with "3 to 5 card style pieces of important
information similar to the other sections we've edited recently". Four cards now, built from the same numbers
the sentence carried:

| card | Elmhurst, tonight |
| --- | --- |
| Expected here | UW-Whitewater 70 -- Elmhurst 74 &middot; **~4.2 to them** &middot; about two possessions &middot; built on 2 of our games and 3 of theirs |
| What decides it | Shot quality &middot; **-2.6 PPG** &middot; 53 v 63 points from the floor |
| Where we gain | Free-throw rate &middot; **+0.9 PPG** &middot; 25 v 17 free throws |
| The man | **Dominic Trelenberg** &middot; the one to take away (16.0 a game, 43% from three) |

The third card is "Where we gain" when any factor other than the deciding one is in our favour, and "And
after that" when none is -- it then shows the next biggest problem rather than inventing an edge. The fourth
only appears when `_wm_face` has a man for the deciding factor. `_wm_face` writes its clause to follow a name
("is the one to take away ..."), so on a card, where the name is the line above, the leading verb is dropped.

The cards go through `_sb_sechead`, so they are the always-visible part and the table, the Oliver label, the
expected score line and the season averages stay behind "Show the detail".


**Five cards now (requested): "The man" out, two season-average cards in.** TEAM COMPARISON opens with
Expected here / What decides it / Where we gain / **What we do better** / **What they do better**. The last
two name the biggest season-average edge each way, from the per-game strip that sits inside the same section.

* The rows are collected **as that strip is built** (`_TEAM_STAT_ROWS`), not re-derived, so a card and the row
  it came from cannot disagree -- including on which direction is better, which only that loop knows (points
  allowed and turnovers are won by the LOWER number).
* Ranked by gap **relative to the larger of the two numbers**. A raw gap would hand it to points every time,
  where three points apart is nothing, over steals, where two apart is enormous.
* A percentage row says "by 4.6 percentage points", everything else "by 4.3 a game".

The man card is gone, and with it the only card that depended on `_wm_face` -- that function is still used
for the trailing clause of nothing now, so it stays only as the source of the deciding-factor player if we
want it back.


## 2026-11-18 -- Film Tagging keeps the play videos it makes (clip cache)

**What happened.** The 11/18 `parser_models` spent 18.5 min "making the video of each of 138 play(s)" for
2026-11-14 Elmhurst@Hope and then 1085s pushing clips, on a game that was already in the app with 40 plays
tagged. Nothing was wrong with what it picked. The chain, from `models_20261118_090811.log`:

* line 2195 -- `2026-11-14|Elmhurst@Hope: 2 file(s) by JT (latest 2026-11-18 04:42 UTC) -- 40 play(s) with
  coach answers`. That save carries a `titles` part.
* `55c_play_review.py`, the open-batch check: `_tag_titles_saved(slug_game, old_run)` is tested FIRST, and
  when the coach has saved titles for the run the batch was built from, the batch is finished -- `shutil.rmtree(pkg)`,
  silently (no "rebuilt to the new order" line; that is why Elmhurst@Ripon, UWW@Carroll and DePauw@Elmhurst got
  `open batch -- offense / defense and lineups updated` on lines 2641-2643 and Elmhurst@Hope did not).
* line 2692 -- the new batch is `138 clip(s) to tag -- every untagged possession, both teams (of 138 untagged)`.
  178 clips in the game - 40 answered = 138. No tagged clip's video was re-made.

**The full game is going in, and should stay that way.** `PLAY_TAG_ALL_POSSESSIONS` (default True) and no cap --
`PLAY_TAG_UWW_MAX = None` in parser_nb cell 133, `PLAY_TAG_OTHER_MAX` never set (default None). Note
`PLAY_TAG_PER_GAME_OTHER = 40` in that cell is dead code under the current rule: it only applies on the
`PLAY_TAG_ALL_POSSESSIONS = False` branch. **Do not cap the batch to shorten the run** (I suggested it once;
it is wrong -- the coach is meant to get the whole game).

**CONFIRMED CHANGE (requested).** The cost is real, though: with `PLAY_TAG_REQUIRE_SAVED = True`, every partial
save means the next run rebuilds the batch and re-encodes every clip still untagged. So every play video is now
kept and reused -- `55c_play_review.py` (170,417 b):

* `_pr_clip_cache_dir()` -> `PLAY_TAG_CLIP_CACHE_DIR` or `INPUT_DIR/_clip_cache` (added to `.gitignore`, 693 b).
* `_pr_clip_cache_key(files, fps)` -> sha1 of: `PLAY_REVIEW_VIDEO`, `PLAY_REVIEW_EXPORT_WIDTH` / `_FPS` / `_CRF`,
  the frame rate, the clip's frame file names, and the size + mtime of the file the video is made from (the lean
  mode media, the export clip via `_fx_lookup`, else the first frame). A settings change or a re-exported game
  therefore re-encodes instead of serving a stale-looking video.
* `_pr_clip_cached(files, rows, numtxt, out_base, fps=None)` wraps `_pr_clip` with the same signature and return
  value: a hit is `shutil.copy2` of the video and its poster into the batch; a miss encodes, then copies into the
  cache as `.part` and `os.replace`s it, so a run stopped halfway never leaves a half-written video behind.
  `PLAY_TAG_CLIP_CACHE = False` turns it off; failures to cache print `[clip cache] ... not kept` and are not fatal.
* Both batch builders use it (the Film Tagging batch and `_tag_reopen`'s fix batch). The Play review build
  (line ~1497) still calls `_pr_clip` directly -- it draws number overlays per run and is one play, not 138.
* Each game now prints `[clip cache] <game>: N play video(s) copied from the cache, M newly made`, and the
  "making the video of each" line says the earlier ones are copied.
* The cache is additive -- the parser never deletes from it. A whole season of captured clips (2,271 on 11/18,
  ~2.8 MB each) is single-digit GB against 1.6 TB free on F:. Deleting the folder is safe: it is rebuilt from film.
* The `videos` branch push does not need a matching change: it is a git tree, so a byte-identical video under a
  different `fid` is the same blob and is not uploaded again. The cache makes "byte-identical" certain, where
  re-encoding only made it likely.

**Validation** (`~/wmtest/cache_t.py`, the three functions pulled out by AST with a stub `_pr_clip` that counts
calls): a first request encodes; the batch folder wiped and the same clip requested under a different `fid`
copies from the cache with the right bytes and poster and does not encode; changing `PLAY_REVIEW_EXPORT_CRF`
re-encodes; rewriting the source frame re-encodes; `PLAY_TAG_CLIP_CACHE = False` passes straight through; an
empty file list passes straight through; no `.part` files are left. All pass.


## 2026-11-18 -- CONFIRMED BUG: every "skip" a coach saved was being ignored (Thiel@UWPlatteville)

**What happened.** JT skipped the WHOLE 2026-11-06 Thiel@UWPlatteville game in the app at 11:11 (save
`play_review_tag_2026_11_06_Thiel_UWPlatteville_..._tag_skipgame_JT_20261118_171110.json`, `"skipped_game": true`).
The 11:39 `parser_models` then started building a 196-clip Film Tagging batch for it anyway
(`Thiel@UWPlatteville play videos made: 20 / 196`).

**Why.** The two halves of the skip feature were fine; the column carrying it was thrown away between them.

* `47_play_calls.py` `title_review_answers()` read the save into `_title_review_game_skips`, and
  `_pl_apply_app_tags()` set `skipped = True` on all 196 rows -- the log even says so:
  `Skipped in the app: 196 clip(s) ... (196 of them from 1 whole game(s) skipped)`.
* Then `_f.reindex(columns=PLAY_CALL_COLS)` (47:3755) built each side's frame for `play_calls`, and
  **`"skipped"` was not in `PLAY_CALL_COLS`** -- so the flag was dropped on the way into `play_calls`
  (that is also why `data/uww_play_calls.csv` had no `skipped` column).
* `55c_play_review.py` `tag_queue()` reads
  `skipped = g["skipped"]... if "skipped" in g.columns else pd.Series(False, index=g.index)`. With the column
  gone it took the all-False fallback, so `bool(skipped.all())` was False and the whole-game branch never fired,
  and `todo = g[untagged & ~skipped & ...]` kept every skipped clip.

So **no skip had any effect since the feature went in on 11/15** -- not the whole-game skip, and not the 14
single-clip skips (`Skipped in the app: 14 clip(s)` in the same run). They were saved, counted, printed, and
then re-offered on the next run. The symptom looked like wasted encoding time; the cause was a dropped column.

**Fix.** `"skipped"` added to `PLAY_CALL_COLS` (`47_play_calls.py`, 369,811 b), with the explanation above in
place. Nothing else changes: 47 already filled the column and 55c already read it.

**What the next run does.** The whole-game branch fires for Thiel@UWPlatteville: its batch is removed from the
app and it prints `a coach skipped the whole game in the app, so it has no batch (196 clip(s) left untagged on
purpose; PLAY_TAG_UNSKIP brings it back)`. The games holding the 14 single-clip skips lose those clips from
their batches, so those batches rebuild -- nothing saved is lost, and with the clip cache (same date, above)
the rebuild copies the videos instead of re-encoding them. `PLAY_TAG_UNSKIP` (clip keys) and a save with
`"unskipped_game": true` are still the ways back.

**Validation** (`~/wmtest/skip_t.py`, `PLAY_CALL_COLS` read out of the file by AST): the list has 70 columns, no
duplicates, `skipped` present; a flagged frame survives the reindex; `skipped.all()` is True and
`f"{gd}|{gc}".lower()` matches the saved `2026-11-06|thiel@uwplatteville`, so the whole-game branch fires; 0 of
3 clips are still offered; and a frame with one skipped clip keeps that one flag and offers the other two.


## 2026-11-18 -- CONFIRMED BUG: two of Elmhurst's games were routed as OURS in parser_brief

**What Corey saw.** "Whitewater should not have any offensive plays called 'Ripon Motion #2'" in the Play Call
Summary. He was right, and the leak was 356 clips wide.

**It is job-dependent** -- the same inputs, two different answers, from `Play clips by game type`:

| job | UWW | Opponent |
|---|---|---|
| `parser_models` 09:08 and 11:39 | 1,616 clip(s) / 13 game(s) | 711 / 4 |
| `parser_brief` 07:13 and 07:39 | 1,972 / **15** | 355 / **2** |

The 356-clip gap is exactly two games: **Elmhurst@Ripon (11/07, 178)** and **Elmhurst@Hope (11/14, 178)**. The
two that stayed right are DePauw@Elmhurst (195) + Carroll(WI)@Elmhurst (160) = 355. The brief builds the brief,
so the brief was the broken one. In `uww_play_call_summary.csv` that shows up as
`side=UWW, possession_side=Offense, level=Play call, name=Ripon Motion #2, uses=5, top_player=Jack Field,
game_codes=Elmhurst@Ripon` -- Ripon's set, Ripon's and Elmhurst's players, filed under our offense.

**Why those two and no others.** In `_pl_untagged_from_frames` (47), a captured page's side comes from `_urls`
(which schedule the clip page was found on). `parser_brief` runs frame capture with `RUN_FRAME_CAPTURE = False`,
so no page is registered, `hint` is None and `_sd0` is None, and the code fell to its last resort: the nearest
play-by-play within a day, then `hint = "UWW" if (e_["_src"] == "pbp_events").mean() >= 0.5`. Elmhurst played at
Ripon on 11/07, the day we played Carroll; Elmhurst played at Hope on 11/14, the day we played Ripon. Both
matched OUR play-by-play and were stamped UWW. Elmhurst's two home games fall on dates we did not play, so they
were unaffected. Same family as the MarianWI@MSOE bug already noted in that function.

**Fix (`47_play_calls.py`, 371,117 b).** The clip page's own Game cell decides, in two places:

* the no-schedule-date branch matches a page against ONE side's play-by-play when the Game cell names exactly
  one of the two teams (`_pg_uww != _pg_opp`) -- `pbp_events` for ours, `pbp_events_upcoming` for theirs, with no
  fallback: no match at all beats a match to the wrong game (it also stops the wrong game donating its half,
  clock and lineups);
* `hint = "UWW" if _pg_uww else "Opponent"` in that same case, before the `_src`-majority rule, so routing no
  longer depends on which play-by-play a job happens to have loaded.

A page naming BOTH teams (us against the upcoming opponent) is untouched and still sees both sides' events.

**The consumers were already right** and needed no change: 47 splits `play_call_summary` by `possession_side`
and stamps every row, and the brief's `_offense_rows(side)` drops `possession_side == "Defense"` (fixed earlier
on 11/18 for the headline bug). Routing was the last hole.

**Validation** (`~/wmtest/route_t.py`, both edited blocks lifted verbatim out of the file by string slice, then
exec'd): with our game and theirs on the SAME date, a page naming Elmhurst only routes `Opponent` and sees only
`pbp_events_upcoming`; a page naming Whitewater only routes `UWW` and sees only `pbp_events`; a page naming both
still sees both; with the opponent's play-by-play absent it routes `Opponent` and matches nothing rather than
matching ours; and a side already known from the schedule page still wins. All pass.

**Still open (small, 2 clips).** Ripon@UWWhitewater clips 88 and 95 are `Non Possession > Non Shooting Foul` by
Joey Daun and Michael Asman -- both Ripon players -- yet carry `offense_team = UW-Whitewater`, so they come out
`possession_side = Offense` and put "Ripon Motion #1" (2 uses) under our offense. The foul was drawn by their
player, so Ripon had the ball and these should be our Defense; `_pl_fill_blank_team` filled the Team cell with
ours instead. Not fixed -- `possession_side` also feeds Film Tagging's lineup options, so it needs Corey's go-ahead.


## 2026-11-18 -- Film Tagging no longer asks who is tagging

**CONFIRMED CHANGE (requested:** "I would like to remove the name requirement from saving within the
film_tagging. I don't need to know which coach made the saves.") `streamlit_app.py` (1,239,394 b):

* `FT_GUEST_COACH = "Guest"` beside `FT_SAVE_EVERY`. Every Film Tagging save is stamped with it.
* The "Your name (required to save)" box above the clips is gone (`_coach = FT_GUEST_COACH`), and so is the
  `st.error("Add your name at the top...")` gate -- Save now just saves.
* "Skip this whole game" lost its name box too; the "Yes -- skip this whole game" tick box is the whole
  confirmation, and `_ft_skip_game_save(d, FT_GUEST_COACH, on=True)`.
* Nothing else changed: the `coach` field is still written into the save file and into its name
  (`play_review_<slug>_<run>_titles_Guest_<utc>.json`), so `_pr_commit`, the save merge (latest save wins, by
  time -- never by who), `_ft_saved_clip_keys`, `_ft_skipped_clip_keys` and 47's `title_review_answers` all work
  unchanged. The accuracy report's "Games / reviewers" will simply read 1 reviewer from now on.
* The OTHER sections still ask for a name on purpose: Player Number Tracking checks (`pr_coach_players`),
  the starters check (`pr_coach_starters`), coverage plans (`cp_coach`), court calibration (`cc_coach`),
  play diagrams (`pd_coach`), KTV feedback.
* Saves already on the `saves` branch keep the names they were saved with (Corey, JT); this is not retroactive.

**Watch out.** 47's `_pl_title_save_ok` throws away any save whose coach name CONTAINS "test"
(`if "test" in str(d.get("coach")).lower()`), which is how CoreyTEST's saves are ignored. "Guest" does not
contain it -- but "Guest Tester", "Tester" or "Test User" would be silently dropped, so do not change
`FT_GUEST_COACH` to anything with "test" in it without first making that rule a whole-word match.

**Validation** (`~/wmtest/`-style check run inline): `FT_GUEST_COACH` read back out of the file is "Guest";
`"test" not in "guest"`; the Film Tagging name widgets and the name-gate message are absent from the file; the
five other sections' name keys are still present; the module parses and byte-compiles.


## 2026-11-18 -- clutch on every roster card, and the metric definitions in the footer

**CONFIRMED CHANGE (requested:** "I want the roster sections to have a subsection under Offense that says how
well they do during 'Clutch' moments based on our definition" ... "Also add information for each player that was
on the court on defense during clutch moments" ... "add a part in 'How this brief was built' that shows our
metric definitions.") `87_build_html_scouting_brief_for_upcoming.py` (510,328 b).

**Our definition, not a new one.** 47's `_gs_situation` already stamps every clip with `game_situation`, and
clutch is `_GS_CLUTCH_SECONDS = 300` / `_GS_CLUTCH_MARGIN = 8`: not the first half, 5:00 or less, margin 8 or
fewer. It runs over `pbp_events` AND `pbp_events_upcoming`, so a scouted opponent's clutch comes from THEIR
games. Nothing new was computed in the brief.

* `_clutch_tbl(side, poss="Offense")` -- clutch clips of one side, one possession side. `side` alone is never
  enough (it names the file a clip came from), hence the `possession_side` filter.
* `_clutch_of(name, side)` -> under **Offense**, "In the clutch (last 5 min, margin &le; 8)": the possessions
  where he was the man in the possession. The count leads; the rate appears only at 3+ (a game has a handful of
  clutch trips); the team's rate rides along once the pool is 8+. **Fouls drawn are named** because a trip that
  ends at the line scores nothing on the clip itself -- Cargill's 3 clutch trips are 0.00 a trip and 3 fouls
  drawn, which without the second line would read as three wasted possessions.
* `_clutch_def_of(name, side)` -> under **Defense**, same heading: defense has no man in the possession, so it
  goes by `defense_lineup` -- "On the floor for 17 of the team's 19 clutch defensive possessions -- 18 points
  allowed, 1.06 a trip (the team 1.11)", then "8 of 13 shooting against, 2 turnovers forced, 2 fouls given up".
  The team's number is left off when he was on the floor for all of them (`_team_n > n`).
* Both are omitted entirely for a player with no clutch possessions, and both carry on `_roster_player`'s dict
  (`clutch`, `clutch_def`), so the starters strip can use them later if asked.

**What the numbers mean** -- a 15-item list in "How this brief was built": Possession (and why 0.475, not
Oliver's 0.44), PPP, Clutch, clutch on offense, clutch on defense, Leading / Trailing by 10+, eFG%, TOV%, ORB%,
FT Rate (ours is FTA/FGA, Oliver's is FTM/FGA -- said so), the Four Factors ranking, PPG difference, Min/G,
the shot-clock buckets, and what "on film / tagged" means. The weights are interpolated from `_SB_FF_WEIGHTS`
at build time, so that line cannot drift from the table it describes, and it says plainly that TEAM COMPARISON
prices each factor for THIS matchup instead -- which is why the two sections can disagree.

**Validation** (`~/wmtest/clutch_t.py`, `clutchdef_t.py`, `defs_t.py` -- each pulls the functions and the
`_defs` list out of the file by AST and runs them against `data/uww_play_calls.csv`):
`_clutch_tbl` returns 20 offensive and 19 defensive clutch possessions for UWW, 16 and 6 for Elmhurst, all
`Clutch`, all the right possession side; an unknown name and an empty frame both return nothing; 2 possessions
show a count and no rate, 5 show count + rate + team rate; a defender on the floor for every one of them gets no
redundant team figure; across both sides every player's on-floor count is <= the team's total; and every
definition is asserted against the constant it describes (0.475, the eFG and FT Rate formulas, the four weights,
300 / 8 / 10, and 47's shot-clock bins).


## 2026-11-18 -- five cards above both offense sections (Motion / Plays / Actions / BLOB-SLOB / Tempo)

**CONFIRMED CHANGE (requested:** "format the 'HOW ELMHURST RUNS OFFENSE' and 'HOW WE RUN OFFENSE' sections the
same way with 5 of the most important pieces of information as cards above an expandable section ... Motion,
Plays, Actions, BLOB/SLOB and Tempo.") `87_build_html_scouting_brief_for_upcoming.py` (518,290 b).

`_off_cards(side)` is new, and the four `_sb_sechead(_sb_pc_top(...))` calls in `offense_section_test2`
(opponent) and `offense_section_test_uww` (ours) -- the main path and the `_extra_only` path of each -- now call
it instead. Riding in the `_sb_sechead` slot is what makes the layout work: `_sb_collapse` keeps that chunk
beside the header and puts everything after it behind one "Show the detail" expander, the same shape as TEAM
COMPARISON and the lineup sections. Same `lc` / `lcards wm-cards` markup as those, so no new CSS.

The five, all from `_offense_rows(side)` -- **the same rows the section's own tables use**, so a card can never
contradict the table under it (the 11/18 headline bug was exactly that):

| card | built from | reads |
|---|---|---|
| Motion | `Series` rows matching motion / flow / 5-out / four-out / open post, as one number | `Motion · 30 possessions, 0.97 a trip · our average 0.88 · "How we play without a call. 4 variations of it on film."` |
| Plays | `Play call` rows that are NOT motion and NOT an inbounds | `Zona · 6 possessions, 1.00 a trip · 21 named set(s) on film · "Best of them: Cheetah at 1.80."` |
| Actions | `Primary action` | `Ball Screen · 21 possessions, 0.76 a trip · "Then Down Screen (6), Offensive Rebound (6)."` |
| BLOB / SLOB | `Situation` rows that are exactly BLOB or SLOB | `BLOB 8 · SLOB 11 / BLOB 1.43 · SLOB 1.10 · "BLOB is the better of the two."` |
| Tempo | `Shot clock` buckets + the `Transition` situation | `Organized offense · 64 possessions spent there · 38 in transition · "Best clock: late clock at 1.00."` |

Rules it follows:

* rates are weighted by uses (`_rate`), and compared only to the side's OWN average (`team_ppp`) -- never a
  league number;
* no card quotes a tagged-possession denominator (requested earlier: nothing reads "... on 85 tagged");
* thin samples say so instead of hiding: "None run more than 2 time(s) yet", and BLOB/SLOB at 0.00 for both
  reads "No points off either on film yet" rather than "Both score about the same";
* a card with no data is dropped, and with fewer than two cards the section falls back to the old one-line
  `_sb_pc_top` headline, so a barely-tagged opponent still gets a headline rather than an empty card row.

**Validation** (`~/wmtest/offcards_t.py`, `_off_cards` pulled out by AST and run against
`data/uww_play_call_summary.csv` with a stub `_offense_rows`): both sides produce five parsed cards; no card
contains "unspecified", "nan" or the words "tagged possession"; an empty frame returns "" and a
single-level frame returns the headline fallback.

**Note on the numbers above:** they come from the summary CSV the 07:39 brief wrote, which still had the
Elmhurst@Ripon routing bug, so Elmhurst's figures will move (mostly grow) on the next `parser_brief`.


## 2026-11-18 -- the five offense cards say something, and the clutch cards say whose number it is

Two follow-ups to the same afternoon's work. `87_build_html_scouting_brief_for_upcoming.py` (523,404 b).

### 1. CONFIRMED CHANGE (requested): "make each of those 5 cards be actually informative for coaches and not
just how many possessions and PPP"

`_off_cards` was rewritten. Every card now answers who it runs through, what it turns into, what shape they are
in, what shots come out of it and what it costs -- all of it columns the summary already carries
(`top_player` / `top_player_uses`, `top_action`, `personnel_grouping_mode`, `fga` / `fg3a` / `fg_pct`,
`turnovers`, `fouls_drawn`), nothing recomputed here. Helpers: `_who` (surname + how many, the way it is said
out loud), `_into`, `_shape`, `_shots`, `_cost`, `_vs` (against that side's own average).

What it reads like now:

* **Motion** -- `Motion / 30 possessions - 0.97 a trip / Madson in 7 - into Ball Screen - 3G-2W / 7 of 14 shots
  from three, 43% overall - 5 turnovers, 5 fouls drawn - above our average (0.88).`
* **Plays** -- the most-used called set (motion and inbounds excluded), who runs it, how many named sets there
  are, and **which one actually scores**: `Cheetah scores best (1.80 on 5)`.
* **Actions** -- the top action plus **how it has gone against each coverage**, from `Ball screen coverage
  faced`: `Against over | high hedge 0.33 on 6, switch 0.00 on 1 - then down screen (6), offensive rebound (6)`.
  The coverage line only prints when the action is a ball screen / DHO.
* **BLOB / SLOB** -- `BLOB 8 - SLOB 11 / BLOB 1.43 - SLOB 1.10 / BLOB to Mcewen - 3, into Down Screen ... /
  BLOB is the one that hurts (1.43 against 1.10).`
* **Tempo** -- the whole clock distribution (`Early 56 - Organized 64 - Late 46`), where they are best, how much
  is transition and at what rate, and the worst bucket.

Rules kept from the first pass: no tagged-possession denominators, rates only against the side's own
`team_ppp`, empty cards dropped, fewer than two cards -> the old `_sb_pc_top` headline.

### 2. CONFIRMED CHANGE (requested): "Defensive clutch information needs to be clear what are things the player
did and things the team did"

The defensive card read like a personal stat line ("On the floor for 19 ... 21 points allowed ... 9 of 14
shooting against"), and none of it except the first clause is his. There is no individual defensive box score
in this data, so the card now labels the two parts outright:

* `HIM: on the floor for 19 of the team's 19 clutch defensive possessions -- every one of them.`
* `THE FIVE HE WAS IN (team numbers, not his): 21 points allowed on 19 possessions, 1.11 a trip: 9 of 14
  shooting against, 2 turnovers forced, 3 fouls given up.` (plus `-- the team allowed 1.11 across all 19` when
  he was not on for all of them)

The offensive card had the same ambiguity and got the same treatment: `HIM: the ball on 4 clutch possessions on
film -- they produced 5 points, 1.25 a trip` and `ON THOSE TRIPS: 1 of 3 from the floor, 1 foul drawn.` The
points are the POSSESSION'S points, not his own scoring -- a kick-out someone else finishes counts -- and the
footer definitions for both now say so in those words.

**Validation**: `~/wmtest/offcards_t.py` (five parsed cards a side, no "unspecified" / "nan" / "tagged
possession", empty frame -> "", single level -> headline fallback), `clutch_t.py` and `clutchdef_t.py` updated
to the new wording (HIM / THE FIVE HE WAS IN / ON THOSE TRIPS, "every one of them" only when he was on for all
of them, the team's rate only when he was not, every on-floor count <= the team's total). All pass.

**Note:** the 12:02 `parser_tagging` run rewrote `data/uww_play_calls.csv` with the `skipped` fix in place, so
Elmhurst's clutch defensive sample moved from 6 possessions to 4 between runs. The numbers above are from the
current file.


## 2026-11-18 -- clutch flags on the roster cards

**CONFIRMED CHANGE (requested:** "Put a flag on the players that are the best clutch offensive and defensive
players.") `87_build_html_scouting_brief_for_upcoming.py` (527,538 b). `_clutch_best(side)` (cached per side)
picks at most one of each, `_clutch_flags(name, side)` turns that into chips, and both roster layouts render
them: `pc-chip clutch` in the table layout's chip row, `ph-foul ph-clutch` in the stacked header beside the
late-foul call. Gold chips, with the detail in the tooltip.

* **Best with the ball** -- highest points a trip among players with 3+ clutch possessions of their own, and
  only when at least two players clear that bar.
* **Best five on defense** -- fewest points allowed a trip with him on the floor, among players on for at least
  3 AND 40% of the team's clutch defensive possessions. It is a FIVE-MAN number and the tooltip says so
  ("a five-man number, not his alone"), the same attribution rule as the cards.
* Neither flag is given when the pool is too thin or when every qualifier has the same rate -- which is why
  Elmhurst currently gets an offensive flag (Trelenberg, 1.25 on 4) and no defensive one: their four clutch
  defensive possessions were defended by the same five, so "best" would have been meaningless.
* A 16th definition in "What the numbers mean" spells both rules out.

**Known sharp edge:** the offensive flag is a rate with a 3-possession minimum, so it can favour a small
sample -- today Madson (1.67 on 3) over Lukenbill (1.17 on 6). Raise the minimum in `_clutch_best` if that
reads wrong once more film is tagged.

**Validation** (`~/wmtest/clutchflag_t.py`, functions lifted by AST, run against `data/uww_play_calls.csv`):
the offensive pick really is the max rate among those with 3+; the defensive pick clears the 3-and-40% floor;
at most one of each flag exists per side; an unknown name and an empty frame flag nobody.


## 2026-11-18 -- rate first, sample in brackets: "0.97 PPP (30 Poss)"

**CONFIRMED CHANGE (requested:** "Instead of '30 possessions - 0.97 a trip' it should be '0.97 PPP (30 Poss)'.")
`_poss(n, p)` in `_off_cards` now returns `f"{p:.2f} PPP ({int(n)} Poss)"` (and `"{n} Poss"` with no rate), and
every other rate inside those cards follows the same words: BLOB / SLOB values, the best clock bucket,
transition, "scores best (1.80 PPP on 5)" and the coverage line ("Against Jam 1.50 PPP on 2"). The clutch
cards and the clutch flag tooltips say PPP too, so one vocabulary runs through the brief.

**CONFIRMED BUG (fixed in the same pass).** The card notes were built with `str.capitalize()`, which uppercases
the first letter and LOWERCASES everything after it -- so the new wording came out as "1.80 ppp on 5",
"Against jam ... then dho (2), down screen (2)". Replaced with `_cap1` (first character only). Acronyms and set
names now survive: "Against Jam 1.50 PPP on 2, Drop 0.00 PPP on 1 - then DHO (2), Down Screen (2)."

**Validation**: `~/wmtest/offcards_t.py` re-run (five cards a side, both now reading "x.xx PPP (N Poss)"),
`clutch_t.py`, `clutchdef_t.py` and `clutchflag_t.py` all still pass.


## 2026-11-18 -- CONFIRMED BUG: the Plays and Actions cards disagreed with the bullets under them

**What Corey saw.** The PLAYS card said "Cheetah scores best (1.80 on 5)" while the bullet two inches below
said "Our most successful play calls: BLOB (2x, 2.50 PPP) · Cheetah (5x, 1.80 PPP) · Zoom (3x, 1.67 PPP)",
and the ACTIONS card led with Ball Screen (the most-used) while the bullet named "DHO / handoff (5x, 2.00 PPP)"
as the most successful. Two different tables, two different answers, stacked on each other.

**Why.** The cards ranked `uww_play_call_summary` rows; the bullets come from `uww_offense_summary`, which 47
builds from the clips with its OWN grouping -- `ACTION_GROUPS` folds "DHO / handoff" into one label,
`OB_SUMMARY_MIN_POSS` gates the sample, and BLOB counts as a play call there while the card excluded inbounds.
Neither was wrong; they answered different questions from different pools.

**Fix (requested: "We should probably list out what is used most often and what has been most successful").**
Both cards now carry both halves, labelled, and the most-successful half is **lifted from the bullet's own
text** -- `_best_from_bullets(kind)` parses `uww_offense_summary`'s `success` / `success_actions` row for this
side and opponent with `([^·:]+?)\s*\((\d+)x,\s*([\d.]+)\s*PPP\)`, so the card quotes the bullet's own
names and numbers. `_best_line` falls back to the summary table's best when that row doesn't exist yet.

* **Plays** -- `Zona / 1.00 PPP (6 Poss) / Most used · Madson in 3 · into Ball Screen · 21 named sets /
  Most successful: BLOB 2.50 PPP (2 Poss), Cheetah 1.80 PPP (5 Poss), Zoom 1.67 PPP (3 Poss).`
* **Actions** -- `Ball Screen / 0.76 PPP (21 Poss) / Most used · Madson runs it 9 · 3G-2W / Most successful:
  DHO / handoff 2.00 PPP (5 Poss) · Against Over | High Hedge 0.33 PPP on 6, Switch 0.00 PPP on 1 · then
  Down Screen (6 Poss), Offensive Rebound (6 Poss).`

**Worth knowing:** "most used" on the Plays card still excludes motion and inbounds (they have cards of their
own), while the bullet's "most successful" list does not -- which is why Elmhurst's card reads "DHO set, most
used" and then names Motion and Flow as their most successful. It is faithful to the bullet; say the word if
the two pools should be aligned instead.

**Validation** (`~/wmtest/offcards_t.py`, extended): a new `must_match_bullets` check re-parses
`uww_offense_summary` and asserts every name/count/PPP the card quotes as "Most successful" appears verbatim in
the bullet it came from, for both sides. Passes, alongside the existing five-card / no-"unspecified" /
empty-frame / headline-fallback checks.


## 2026-11-18 -- clutch flags on the starters strip, and American spelling

**CONFIRMED CHANGE (requested:** "Add the clutch flags also to the starters list. Make sure it is spelled
'defense' not 'defence'.") `87_build_html_scouting_brief_for_upcoming.py` (530,620 b).

* `_starter_strip` now renders the same chips, from the same `_clutch_flags(name, side)` -- one source, so the
  strip and the roster card can never disagree -- in a `sf-clutch` row above the late-foul flag, with CSS that
  lets them wrap on a narrow card (`white-space: normal`, 0.62rem). **Both sides get them**, unlike the foul
  flags, which are opponent-only: who to have on the floor late is a question about our five too.
* Every "defence" / "offence" in the brief is now "defense" / "offense" -- the clutch flag text, the two footer
  definitions, and the older prose in the possession-model and Team Comparison notes that already had the
  British spelling. Zero left in that file.
* Deliberately NOT changed: `47_play_calls.py` line 999 maps `"bad offence": "BO"` -- that is an INPUT
  spelling the decoder accepts from a coach's tag, not display text, and dropping it would stop reading tags
  that are already saved. `41b_offensive_roles.py` line 268 is a code comment.
* `_starter_strip` and `_clutch_flags` are both nested in `_sb_build_html` (lines 3630 and 3171), so the call
  resolves -- checked with an AST parent walk, since py_compile cannot catch a missing closure name.

**Validation**: `clutchflag_t.py`, `clutchdef_t.py`, `clutch_t.py`, `offcards_t.py` and `defs_t.py` all pass
(the first two updated for the new wording: "five on defense", and "PPP" where they still asserted "a trip").


## 2026-11-18 -- "(low sample)" and "(box score only)" dropped from the role lines

**CONFIRMED CHANGE (requested:** "For the scouting briefs, I don't think you need to mention '(low sample)' or
'(box score only)'.") `87_build_html_scouting_brief_for_upcoming.py` (530,802 b). `_q(bb)` in `_roster_player`
returned one of three parenthetical qualifiers after every Off / Def role; it now returns `" (position only)"`
and nothing else. That one stays because it says the label has NO data behind it, which is a different claim
from "a bit thin". The ROSTER footnote that explained the three was rewritten to match.

It fed every surface at once -- the role line on the roster card, the stacked card header and the `Off` / `Def`
lines on the starters strip (all read `role_off` / `role_def`), so dropping it at the source clears all three.
How thin the evidence is still lives where it belongs: the methodology footnote and "How this brief was built".


## 2026-11-18 -- "30 Snap" is "Snap 30", and the same rule for every re-ordered call

**CONFIRMED CHANGE (requested:** '"Snap 30" and "30 Snap" should always be made "Snap 30". Anything similar
should follow the same rules.') `47_play_calls.py` (373,016 b), in `_pl_merge_spellings`.

* The grouping key kept WORD ORDER (`"[^a-z0-9#]+" -> ""`), so the two were different calls. The key is now the
  call's words **sorted**, so any re-ordering of the same words is one call.
* `_canon_pick(vc)` chooses the spelling to keep. Most-used, exactly as before -- **except** where the only
  difference is a bare number that moved from the front to the back, and then the name leads and the number
  follows however the coaches typed it most often. The test is deliberately narrow: strip the bare numbers
  (`#?\d+`) and what is left must be identical AND in the same order in every spelling. So "Snap 30" wins over
  "30 Snap" even at 1-vs-3, while "5 Out Motion" vs "Motion 5 Out" (where "Out" moves too) is still settled by
  usage, and a formation number that leads a call and never moves is left alone.

**CONFIRMED BUG (fixed in the same pass).** `play_series` and `play_set` are written at decode time (~444 /
~938), BEFORE this function runs at 4462, so they kept the raw spelling -- which is why the brief's Series
tables listed "Flow" and "flow", "Stagger" and "stagger", "Ripon Motion" and "ripon motion" as separate rows
next to each other. Both columns are now in the default `cols`, which normalises 51 clips on the current file
on top of the one play-call change.

**Worth knowing:** the most-used rule decides capitalisation, so "RIPON MOTION" (5 uses) beats "Ripon Motion"
(3). Ugly but consistent, and it is the pre-existing rule -- say so if title case should win ties or outrank
usage.

**Validation** (`~/wmtest/spell_t.py`, `_pl_merge_spellings` lifted by AST): "Snap 30" / "30 Snap" collapse to
"Snap 30", and still do when "30 Snap" is three times as common; "Zoom #2" / "#2 Zoom" and "41 Flare" /
"Flare 41" follow the same rule; "5 Out Motion" keeps its name against "Motion 5 Out"; bracket notes, "option",
punctuation and case grouping all behave as before; "Snap", "Snap 30" and "30 Gold" stay three different calls;
and on the real file the only play-call change is "30 Snap" -> "Snap 30", with "Snap 10" untouched.


## 2026-11-18 -- the brief never read the trigger / screener split

**CONFIRMED BUG (requested:** "The scouting brief, and maybe the data in the application, are not splitting
actions into trigger and screen actions.") `87_build_html_scouting_brief_for_upcoming.py` (533,992 b).

**The split is in the data and always was.** Film Tagging's Actions table writes the two halves of every action
to their own columns on the clip: `trigger_actions` ("Ball Screen (#3): Use Ball Screen", 87 clips today) and
`screener_actions` ("Ball Screen (#35): Roll", 84 clips). Nothing in the brief read either one -- the Actions
card, the offense-breakdown table and the "most successful actions" bullet all counted the action TYPE (Ball
Screen, DHO) and stopped. `uww_action_reads` does carry the split per player, and both the brief's reads card
and the app's READS OFF ACTIONS render it, but it is gated at 2+ uses and 47 of its 58 rows sit at 1 use, so
almost none of it reached the page.

**Fix.** `_role_reads(side)` in `_off_cards` parses the two clip columns directly
(`^\s*(.*?)\s*(?:\(#(\d{1,2})\))?\s*:\s*(.+?)\s*$`, the same shape 47's `_pl_reads` uses for its fallback)
and the Actions card carries the result on a line of its own (`lc-split`, a dotted rule above it). `_card` took
a sixth argument rather than smuggling markup through `sub`, which `_sb_esc` would have escaped. Today it reads:

* ours -- `Ball handler: Use Ball Screen 35 (0.89 PPP) \u00b7 Reject Ball Screen 4 \u00b7 Cobra 2 \u2014 Screener:
  Roll 32 (0.88 PPP) \u00b7 Pop 16 \u00b7 Fox 2`
* theirs -- `Ball handler: Use Ball Screen 3 (0.00 PPP) \u00b7 Reject 1 \u00b7 USe DHO 1 \u2014 Screener: Roll 5
  (0.80 PPP) \u00b7 Pop 3 \u00b7 Ghost 1`

PPP rides on the top read only, and only at 3+. A bare "Trigger" read (the box ticked with nothing behind it)
is skipped. No minimum uses: reading the clip columns means the split shows from the first tagged possession
instead of waiting for a player to repeat a read twice.

**Also seen, not a new bug:** `data/uww_action_reads.csv` currently files #34 Jackson Flowers and #35 Michael
Asman under `side = UWW`. Neither is on our roster -- it is the Elmhurst@Ripon routing bug from this morning,
baked into a file written before the fix. It clears on the next full run.

**Validation**: `~/wmtest/offcards_t.py` extended with a real `_pcc_all`; the split line parses out of the card
as its own `lc-s lc-split` div for both sides, and the existing checks (five cards, bullet-matching,
no "unspecified" / "nan", empty-frame and headline fallbacks) still pass.


## 2026-11-18 (late afternoon) -- reads without a floor, their own section, a trailing action, KTV cards

Four requested changes, plus one correction to the entry above.

### 1. The reads' 2+ uses floor is a setting, default 1
`87` (540,012 b). `_READS_MIN = int(globals().get("BRIEF_READS_MIN_USES", 1))` replaces the hard-coded `>= 2`
in `_reads_of` (the roster card's Tendencies lines) and in `_reads_card`. 47 of `uww_action_reads`' 58 rows sit
at 1 use, so the old floor hid most of the trigger / screener split. **The app was never gating** --
`render_action_reads` has always shown every row -- so nothing changed there.

### 2. TRIGGER & SCREENER READS, its own section, player by player
`_trigger_screen_section()` runs after HOW WE RUN OFFENSE: one card per team, two role groups inside
("Trigger -- the man with the ball", "Screener"), each row player / action / what he did / uses (share) / PPP.
Offense only -- the defenders' reactions stay in the app, which shows them with no minimum. Players with no
jersey (`(no number)`) are left out. With `BRIEF_READS_MIN_USES = 5` the section disappears rather than
printing an empty shell.

### 3. CONFIRMED CHANGE: "Twins Right Twirl" = "Twins Right" + Twirl
`47` (375,633 b), in `_pl_merge_spellings` ahead of the renames. A call ending in a word from
`PLAY_CALL_TRAILING_ACTIONS` (default `["Twirl", "Swirl"]`) loses that word from `play_call`,
`play_call_detail`, `play_set`, `play_series` and `play_call_base`, and gains it in `play_actions` --
`primary_action` too, but only when the clip has none, so an action a coach actually tagged is never
overwritten. Only listed words move: "Motion" and "Zoom" are known actions AND calls in their own right, so a
blanket "last word is an action" rule would take apart "5 Out Motion" and "Zoom". On the current file it
changes three clips: Twins Right Twirl, Twins Left Swirl, and **"Over Twirl" -> "Over"** -- "Over" is a
ball-screen coverage, so that one may be a coverage typed into the play-call field. Flagged, not fixed.

### 4. CONFIRMED CHANGE: KEYS TO VICTORY as cards
The keys were numbered sentences; they are now the brief's own cards (`lcards ktv-cards`), three to a row,
each with "Key N" plus the priority score and source badge on the top strip, the instruction in bold, and the
reasoning under a rule. `BRIEF_KTV_CARDS = False` restores the sentence list. Which keys appear, their order,
their links and their scoring are untouched -- layout only. A staff key with no reasoning renders as a
headline-only card, which is correct.

### 5. CORRECTION to the "trigger / screener split" entry above
That entry says `uww_action_reads.csv` files Jackson Flowers and Michael Asman under `side = UWW` and calls it
routing contamination. **It is not.** `side` names the FILE a clip came from, so a Ripon possession inside our
own 11/14 game is legitimately `side = UWW`; `team` and `offense_team` both read "Ripon Red Hawks", and every
consumer (the new section included) filters on `offense_team`. Nothing to fix. The lesson is the one this file
keeps relearning: `side` is the file, not the team.

**Validation**: `~/wmtest/trail_t.py` (the Twins pair splits both ways, an existing `primary_action` survives,
5 Out Motion / Zoom / Snap 30 untouched, three real-file changes), `tsread_t.py` (the section emits once with
both role groups, single-use reads appear, no `(no number)` rows, a 5-use floor suppresses the section), and a
replay of the KTV card loop against `uww_ktv_keys.csv` (6 cards, every one with a title strip and a headline).

**Runs**: the 14:58 and 15:18 `parser_brief` runs both routed correctly (UWW 1,616 / 13 games, Opponent 711 /
4) and wrote the brief clean -- the 07:39 run was the only broken one. The brief on disk already carries the
clutch sections, the flags, the PPP format and the split line; the new section and the KTV cards land on the
next run.


## 2026-11-18 -- every key behind an expander under the KTV cards

**CONFIRMED CHANGE (requested:** "Make a table of keys to victory that can be expanded with all of them
available.") `87` (542,819 b). Under the six cards sits one `<details class="rosdet">` -- "All 19 keys / every
key the parser built for this game, best first" -- holding the whole `ktv` frame, not just the brief's
selection: Area (category), the key in bold with its reasoning (or its evidence line when it has no reasoning,
which is what the app shows when you click a key), the 0-100 priority score, and the source badge. Sorted by
score, and the six already on a card are marked "\u2605 on a card above" and tinted, so it is obvious what is
new below the fold. Being an ordinary `<details>`, "Expand all" opens it and the print handler unfolds it.

It only renders when there is more to show (`len(_ktv_all) > len(ktv_brief)`) -- with six keys and six cards
there would be nothing behind the expander.

**Two Python 3.10 traps hit on the way in**, both caught by `ast.parse` before anything was written, worth
remembering for the next patch to this file: a stray `")` closing an f-string that opened with `'`, and
`f'...{x or "\u2014"}...'` -- a backslash escape inside an f-string EXPRESSION is a SyntaxError before 3.12
(the same trap the `_foul` block already carries a comment about). Build the value into a variable first.

**Validation** (`~/wmtest/ktvtbl_t.py`, the block lifted verbatim out of the file and run against
`uww_ktv_keys.csv`): 19 rows for 19 keys, exactly one `<details>`, scores strictly descending, exactly six rows
flagged as on a card, and no "nan" anywhere in the markup.


## 2026-11-18 -- the KTV cards are one row

**CONFIRMED CHANGE (requested:** "I only want one row of cards.") `87` (543,539 b). The six keys wrapped onto a
second row at three a row; now `BRIEF_KTV_CARDS_MAX` (default **5**) caps the cards at one row and the CSS no
longer wraps on a wide screen -- `.lcards.ktv-cards .lc { flex: 1 1 0; min-width: 0 }`, the same shape as the
offense sections' five-card row. The base `.lcards` media query still wraps them on a narrow screen.

Two knock-ons handled rather than left to rot:

* the "\u2605 on a card above" marks in the All-keys table are now driven by `ktv_brief.head(_ktv_row)`, not by
  `ktv_brief` -- otherwise the 6th key, selected but no longer carded, would be flagged as already seen when it
  is the first genuinely new row in the table;
* the expander's "is there anything more to show" test compares against the number CARDED, not the number
  selected, so the table still appears when the brief selects exactly as many keys as the row holds.

Nothing is lost by the cap: every key, the carded five included, is in the expander directly below.

**Validation**: `~/wmtest/ktvtbl_t.py` updated -- 19 rows for 19 keys, exactly five flagged as on the row, the
6th key ("Counter with Madson, Chestnut, Lukenbill, McEwen, Rogers") correctly unflagged, scores descending.


**CONFIRMED BUG (fixed 11/18, same file, 543,860 b).** On the starters strip the role labels ran into the role:
"OFFStationary Shooter", "DEFHelper". The markup has no space between `<span class="sf-k">Off</span>` and the
role text by design -- the gap was supposed to come from the label's `min-width: 1.9em`, which is narrower than
"OFF" renders at 0.6rem. Now `min-width: 2.2em` plus `margin-right: 5px`, so the gap holds whatever the font
does. CSS only; no markup change.


## 2026-11-19 -- the Ripon brief stop, the Hope brief, and a check that didn't know about cards

**Corey:** "I tried to use an old reference date to get a scouting report for the Ripon game and it errored out."

### What happened, from the logs

* **20:59 run, `Reference date: 2026-11-13`** (so the next game is Ripon, 11/14). It did not crash -- it hit the
  frames-vs-plays guard in 47 and stopped on purpose:
  `STOPPED: the captured frames and uww_plays.csv don't line up yet` naming
  `2026-11-14 Elmhurst Bluejays vs Hope Flying Dutchmen: 178 clip(s) captured, none in uww_plays.csv` and
  `2026-11-14 Ripon Red Hawks: 175 clip(s)`. With the clock rolled back to 11/13 both 11/14 games are in the
  FUTURE, so they belong to no side of this run (`Play clips by game type: UWW 1441 / 12 games, Opponent 353 /
  2, Other 2610 / 14` against the usual 1616 / 13, 711 / 4, 2430 / 13) -- their captured frames look orphaned
  and the guard fires. `inputs/_upcoming_game.json` still says `"REFERENCE_DATE": "2026-11-15"`, so this is the
  same failure the 11/14 note in `00_parser_modes.py` describes: **the brief ran on an older date than the one
  parser_models prepared the film for.**
  Ways round it: run `parser_models` with the old date first (what the warning says), or for a one-off
  historical brief set `FRAMES_STOP_FOR_GAPS = False`, or name the two games in `FRAMES_STOP_IGNORE_GAMES`.
  **Fixed the same morning (requested): the guard now skips captured games dated after `REFERENCE_DATE`** --
  see the entry below -- so an old-date brief runs without any of those workarounds.
* **21:05 run, `Reference date: 2026-11-19`**: this one worked. It picked **Hope Flying Dutchmen** -- not a
  mistake, UWW play them **Tue, Nov 24** -- and wrote a 4.9 MB brief. No FastScout report exists for Hope yet
  (`No scout report on file for the next scheduled opponent`), so the scouting-report-sourced output is thin.

### CONFIRMED BUG (fixed): the brief check didn't know the keys had become cards
That run ended `!! [keys] no Keys to Victory are printed` on a brief that printed five. `87b_brief_check.py`
scrapes the printed keys out of `<div class="ktv-sentence">`, which the 11/18 card change replaced with
`lcards ktv-cards` / `lc-n`. So the check reported a false problem AND silently stopped doing its real job --
verifying every printed key exists in `uww_ktv_keys.csv`. It now reads the card markup when no sentences are
found (`87b_brief_check.py`, 12,812 b). The lesson for the next layout change in 87: **87b scrapes the brief's
own HTML, so changing markup there can blind a check without failing anything.**

**Validation** (`~/wmtest/briefchk_t.py`, the block lifted out of 87b and run against the real Hope brief):
five keys read from the cards, zero problems raised, the old sentence markup still read, and a brief with
neither shape still flagged "no Keys to Victory are printed".


## 2026-11-19 -- the frames guard respects the reference date

**CONFIRMED CHANGE (requested:** "make the guard skip captured games dated after the reference date.")
`47_play_calls.py` (377,337 b). In the frames-vs-plays check, a captured game whose own date is AFTER
`REFERENCE_DATE` can't belong to that run, so it is noted and skipped instead of stopping the run:

    (frame check: 2026-11-14 Ripon Red Hawks: played after this run's reference date (2026-11-13)
     -- not part of this run, so its 175 captured clip(s) are not a gap)

`_fr_game_date(lab, rows)` takes the date from the label, which always starts with one
("2026-11-14 Ripon Red Hawks"), and falls back to the rows' `clip_date`. Only the FIRST loop (captured games
with no play-call rows) is affected; tagged plays missing frames are checked as before, and a game ON the
reference date is still checked -- the guard is unchanged for any run whose date is today's.

**Validation** (`~/wmtest/frguard_t.py`, the helper lifted by AST, run against the real
`parser/inputs/uww_clip_frames.csv`): all 22 captured games yield a date; the no-date-in-label path falls back
to `clip_date`; at `REFERENCE_DATE = 2026-11-13` exactly the two games that stopped the 20:59 run are skipped
(2026-11-14 Ripon, 2026-11-14 Elmhurst vs Hope) and nothing else; at 2026-11-19 nothing is skipped at all.


## 2026-11-19 -- a date mismatch now runs parser_models, or stops the notebook

**CONFIRMED CHANGE (requested:** "have it stop the notebook and explain that I should run parser_models with
that reference date ... or better yet, have it automatically call out and run parser_models with that
reference date.") `00_parser_modes.py` (57,014 b), in the `brief` / `tagging` branch that reads
`inputs/_upcoming_game.json`.

A warning line was never enough: on 11/18 the brief ran on 2026-11-13 while the film and tagging had been
prepared for 2026-11-15, printed one `!!`, and stopped forty minutes later inside 47 with a message about
captured frames. The mismatch is known HERE, before a single section runs, so it is settled here:

* **`BRIEF_AUTORUN_MODELS = True` (the default)** -- a banner explains the mismatch, says the models job is
  long (~50 min) and pushes data when it finishes, then
  `run_parser("models", notebook=notebook, options={**own, "REFERENCE_DATE": <the notebook's date>})` runs and
  the job carries on: `=== back in BRIEF: parser_models has prepared 2026-11-13; carrying on ===`.
  The job's own `_PM_OPTIONS` are saved and restored around the nested run (in a `finally`), so the brief sees
  its own options afterwards.
* **`BRIEF_AUTORUN_MODELS = False`** -- raises before anything runs, with the reason and the exact line to run:
  `run_parser("models", options={"REFERENCE_DATE": "2026-11-13"})`, plus the two other ways out (turn the
  setting on, or clear the notebook's own REFERENCE_DATE to use the prepared one).

Nothing happens when the dates match, or when no `_upcoming_game.json` exists (nothing to compare).

**Worth knowing:** a brief run can now become a models run, which pushes `data/**` on the way out. The banner
says so before it starts; `BRIEF_AUTORUN_MODELS = False` is the switch for anyone who would rather be told.

**Validation** (`~/wmtest/autorun_t.py`, the block lifted out of the file and exec'd with a stub `run_parser`):
differing dates call `("models", "2026-11-13")` exactly once and restore `_PM_OPTIONS`; equal dates do nothing
and print no `!!`; with the setting off a RuntimeError carries the runnable line; a missing
`_upcoming_game.json` neither stops nor auto-runs.


## 2026-11-19 -- CONFIRMED BUG: Ripon players in UWW's roster (a whole game's teams reversed)

**Corey:** "something is wrong with the Hope scouting brief because now there are Ripon players in UWW's
roster." They were, and it was not the roster -- `data/uww_live_rosters.csv` is clean (18 UWW, 22 Ripon).
`data/uww_pbp_box_score.csv` had the 2026-11-14 game **completely inverted**: our nine (Madson 28 pts,
Chestnut, Robinson, Lukenbill, McEwen, Rogers, Vann, Teague-Johnson, Paddock) filed under `Ripon Red Hawks`,
and thirteen Ripon players (Flowers, Asman, Daun, Leoni, Gonzales, Bunders, Rahn ...) filed under
`UW-Whitewater`. The 11/07 Carroll game in the same file is correct, which is the tell.

**Why.** FastScout's play-by-play is `Time | LeftTeam | Score | RightTeam` and which side is UWW depends on
home/away. `36_parse_play_by_play_mhtml_files_into.py` already detects that: it pulls player names out of both
columns and compares them with `uww_roster_names`. But that set is built from `stats`, the UWW SEASON-STATS
scrape -- and on the 11/19 run that scrape timed out ("second stats table never loaded, proceeding with
schedule table only", three times in the log). Empty set -> `0 > 0` is False -> the file was taken as
un-swapped. 11/14 Ripon @ UW-Whitewater is the one game this season where UWW is HOME, so its columns really
were reversed, and every event, the box score, the roster the brief draws from, the lineups and the minutes
went to the wrong team. No warning was printed because the check "succeeded".

**Fix** (`36_...py`, 13,768 b), three ways to decide, in order:

1. **roster names, case-insensitively, from the live roster pages as well as season stats.** `live_rosters`
   (built in 21, two cells earlier) is ALL CAPS and the play-by-play is not, which is why it could not simply
   be added to the old exact-match set. Both sides are normalised (`[^a-z ]` stripped) before comparing.
2. **the table's own header**, when no name matched: `raw_df.attrs["column_teams"]` -- which `parse_pbp_html`
   has always set and section 25 already uses -- reads `{'uww_text': 'Ripon', 'opp_text': 'UW-Whitewater'}` for
   this file. Decisive on its own.
3. **the file name**, when the header is no help: it names the away team first, so
   "11_14_26 Ripon Red Hawks @ UW-Whitewater" means UWW were home and the right column is ours.

The warning now says which of the three caught it. If none can (no roster anywhere, no header), that is printed
as a warning rather than passing silently.

**Validation** (`~/wmtest/pbpswap_t.py`, `parse_pbp_mhtml` / `classify_event` lifted out of 16 and 17 and run
against the real input files): for 11/14 Ripon, column 2 holds 13 players and none of ours while column 4 holds
10 of which 9 are ours -- swap detected both with a roster and, by the header, with **no roster at all** (the
11/19 case); for 11/07 at Carroll, no swap either way.

**Still to do: the data on disk is wrong until the sections from 36 down are re-run.** Everything derived from
that game -- box score, minutes, lineups, clutch, the brief's roster -- carries the flip. The 11/19 models run
finished before this fix, so the Hope brief it produced should not be trusted on anything involving 11/14.


## 2026-11-19 -- a fourth lineup card: best in the clutch

**CONFIRMED CHANGE (requested:** "add a card for best clutch group for 5 and 3 man lineups.")
`87_build_html_scouting_brief_for_upcoming.py` (548,233 b). `_lu_cards` now builds a fourth card beside Most
minutes / Best +/- / Best PPP, for the five-man units and again for the 3-man combos.

* `_clutch_units(three)` walks this run's clutch clips (`game_situation` starts "Clutch" -- 47's shared rule:
  not the first half, 5:00 or less, margin 8 or fewer) and tallies, per group, offensive possessions and
  points FOR from `offense_lineup`, defensive possessions and points AGAINST from `defense_lineup`. For trios
  every three-player combination of each lineup on the floor is counted, so a trio collects far more
  possessions than its fives do.
* **Judged on both ends.** The ranking is points a possession scored MINUS points a possession allowed, since
  a clutch five that scores and gives it straight back is not the five to close with. Today:
  `Madson / Robinson / Lukenbill / McEwen / Teague-Johnson -- +0.60 PPP net (17 Poss) -- 1.22 scored, 0.62
  allowed -- 9 with the ball, 8 defending`, and the trio `Madson / Robinson / McEwen` at +0.67 on 21.
* **CONFIRMED BUG (caught before shipping):** with "at least one possession at each end" as the floor,
  Elmhurst's five read "+1.00 PPP net" off TWO offensive possessions -- 2.00 scored is a single three. Each
  end now needs **3** (the floor the lineup tables' own PPP column already ranks on) and 6 in total for a five,
  8 for a trio. Their five correctly drops off; their trio (4 with the ball, 12 defending) stays.
* A side with no clutch film gets no card, and an empty lineup table still prints the clutch card alone if
  there is one.

**Validation** (`~/wmtest/cluunit_t.py`, both functions lifted by AST and run against the live
`uww_play_calls.csv`): for each side and both sizes the card's possession counts add up (`with the ball` +
`defending` = the bracketed total), `scored - allowed` equals the stated net to two decimals, every group shown
has possessions at both ends, and an empty frame produces no card and no error.


**CONFIRMED CHANGE (requested 11/19, same file, 548,670 b):** "Move the link to the application into the
expandable section right after the table." The "All N keys with evidence and reasoning" link was sitting loose
under the closed expander bar, which read as a second, redundant way in. It is built once (`_ktv_link`) and
emitted inside the `<details>` straight after `</tbody></table>`. It still prints outside when there is no
expander to put it in (`_ktv_expander` false -- every key already on a card).

**Validation**: `~/wmtest/ktvtbl_t.py` extended -- the link is inside the `<details>`, after the `</table>`, and
nothing after `</details>` mentions it. (The test's opponent was also moved to Hope, since `uww_ktv_keys.csv`
is Hope-only now: 11 keys, 5 carded.)


## 2026-11-19 -- the KTV cards group the way the app does

**CONFIRMED CHANGE (requested:** "I want the Keys to Victory cards to better match the Keys to Victory section
in the application. So maybe three cards for Offense, Defense and Personnel, Rotation & Intangibles.")
`87_build_html_scouting_brief_for_upcoming.py` (552,213 b).

The row was five cards, one key each, ranked by score. It is now **three cards, one per group**, built on the
SAME `category` column the app groups on, so the brief and the app sort the keys the same way:

* **Offense** -- `category == "offense"`
* **Defense** -- `category == "defense"`
* **Personnel, rotation & intangibles** -- everything else, which picks up Personnel and the odd "General" key,
  the way the app's own catch-all bucket behaves.

Each card carries its group's key count on the top strip, leads with that group's best-scoring key (linked to
the app, with its score and source badge), lists the rest beneath it, and ends with "+N more in the table
below" when the group is longer than `BRIEF_KTV_KEYS_PER_CARD` (4). The cards are built from the WHOLE `ktv`
frame, not the brief's six-key selection, because a group can easily have no key in that selection -- the
expander below still holds every key, and the "\u2605 on a card above" marks now follow `_ktv_on_card`, the keys
actually shown.

Today: Offense 2 keys, Defense 5 (one spilling to "+1 more"), Personnel 4.

`BRIEF_KTV_CARDS = False` still gives the old numbered sentences, and if the keys file ever has no categories
at all the card path stands down and the sentences print instead.

**Validation** (`~/wmtest/ktvgrp_t.py`, the block lifted out of the file and run against `uww_ktv_keys.csv`):
three cards in the expected order, every key in the file lands in exactly one group (counts sum to 11), no card
shows more than four keys, and the group with more than four reports the remainder. `ktvtbl_t.py` and
`briefchk_t.py` still pass against the new markup.


**CONFIRMED CHANGE (requested 11/19, same file, 553,003 b):** under the lead key on each KTV card goes its
REASONING, not its score and source tag -- "Finish every defensive possession with a box-out / They get 46% of
their own misses back -- a stop isn't a stop until we secure the rebound; find Orion Yant on every shot",
where it used to read "90 Data-Driven". The number and the tag say where a key came from; the reasoning says
what to do about it, which is what a coach reads a card for. Both are still on every row of the table below.
Falls back to the key's `evidence` line when it has no reasoning, the same fallback the table uses. The
remaining keys on a card stay headline-only -- three cards of four full reasons would be a page, not a row.

**Validation**: `~/wmtest/ktvgrp_t.py` now asserts the lead key carries a reasoning line and that no score or
source badge survives above the first `ktv-more` line.


**CONFIRMED BUG (fixed 11/19, same file, 553,853 b): "All keys table is way too wide."** The page's own cell
rule is `td { ... white-space: nowrap }` -- right for a stat cell, wrong for a sentence. Each key's reasoning
sat on one unbroken line and dragged the table far past the 1000px page. `table.ktv-tbl` now sets
`table-layout: fixed`, `white-space: normal` with `overflow-wrap: anywhere`, and fixed column widths
(Area 11%, Key 64%, Score 7%, Source 18%) so the text column takes the room rather than the badges. The global
nowrap is left alone for every other table, which wants it.

Worth remembering: this file's tables inherit `white-space: nowrap`, so any NEW table that puts prose in a cell
needs its own `white-space: normal` or it will blow the page width the same way.


**CONFIRMED CHANGE (11/19, 87_..._brief_for_upcoming.py): "I don't need the '7 KEYS' or the '+3 More in the
Table' notes."** The KTV group cards dropped the `N keys` badge in `lc-t` and the `+N more in the table below`
line. Both described the card rather than the game, and the All-keys table directly below already lists every
key. The card is now: group name, lead key, its reasoning, the other keys. `~/wmtest/ktvgrp_t.py` had been
counting keys per group off that badge -- it now checks the grouping against `_KTV_GROUPS` on the data and
asserts the badge and overflow line are gone.

**CONFIRMED CHANGE (11/19, same file): more explanation on "Expected here".** Two scores with no account of
where they come from read as a prediction. The line now says it is a projection off season rates; that each
team gets the midpoint of its own rate and the other's matching defensive rate across the four factors at the
average of the two paces (`_pos_g`); that points come through the possession identity, so free throws are
charged for the possessions they use; and that measuring the two teams against each other rather than a league
average means it says nothing about schedule strength. When either side has fewer than 6 games the "Built on
N and M games" clause adds that one outlier still moves it several points and the gap should be read as a
range; at 6+ games each it ends plainly.


**CONFIRMED BUG (fixed 11/19, 18_turn_raw_4_column_play_by_play_table_into.py -- SIGN FLIP ON EVERY SCOUTED
OPPONENT'S PRIOR GAMES).** Found from the brief: Hope's last-five-minute possessions against Franklin were
labelled "Trailing by 10+" in a game Hope won 79-59.

The play-by-play table is `Time | <Team A> | Score | <Team B>` and the score cell is `<A>-<B>` -- it follows
COLUMN ORDER. `build_pbp_events` took `score_m.group(1)` as `uww_score` and `group(2)` as `opp_score`
positionally, no matter which column `self_column` pointed at. For UWW's own files that was right: 36_ detects
a swapped file, swaps the text columns AND reverses the score string, then calls with the default
`self_column="uww_text"`. But an opponent's own file puts their events in whichever column their FastScout
account captured, 26_ resolves that empirically and passes it -- and the score was never swapped to match.
Three of Hope's four prior games (Elmhurst, Anderson, Franklin) have them in the SECOND column, so on those
games everything reading `uww_score` as the self team's score was inverted:
 - `game_situation`: Leading/Trailing by 10+ backwards (the clutch test is `abs(margin)`, so clutch itself was
   never affected -- that is why this hid for so long).
 - **45_aggregate_upcoming_opponent_5_man_lineup.py**: `end_self_score=("uww_score","last")` -> the scouted
   opponent's whole lineup +/- was negated. `uww_opponent_prior_games_lineup_stints.csv` had Hope at -6 and
   -20 in games they won by 6 and 20. That number drives `uww_opp_lineup_season_box`, which feeds the keys
   ("their worst net-rating units"), the brief's lineup cards and the app -- so the units we were being told
   to ATTACK were in fact their best, and the ones to counter were their worst.
 - 70_'s expected box score and 75_'s back-fill read the same column.

Fix: `build_pbp_events` now swaps the two scores when `self_column != "uww_text"`, at the source, so every
caller is right at once. 36_ and 79_ pass no `self_column`, so the new branch cannot fire on UWW's own games.
Harness `~/wmtest/pbpscore_t.py` parses all four Hope files and checks the self team's margin against the
header plus the final score cell (+6, -5, +27, +20 -- the -5 at North Central is genuine, Hope are in the
first column of that file), and asserts 36_/79_ still call with the default column.

**THE DATA ON DISK IS STILL FLIPPED** until a full `parser_models` run regenerates it. Anything read off the
opponent lineup tables before that run is backwards.

**CONFIRMED CHANGE (11/19, 87_..._brief_for_upcoming.py): the clutch card prints even when nothing
qualifies.** "Leave the card empty and note that there isn't a 5 man lineup." Returning "" left a hole in the
row that looked identical to a rendering fault. The card now says `No five qualifies`, whether the cause is no
clutch film at all or no group with 3 possessions at each end, and names the closest group with its own counts
(Hope: Sanchez/Miller/Cargill/Yant/Wesolek, 2 with the ball and 5 defending, out of 19 clutch possessions of
which only 4 are offensive). Their 3-man card still qualifies, because a trio collects possessions from every
five it sits in -- that asymmetry is expected, not a bug. `.lc-empty` dims the headline. `cluunit_t.py` now
asserts the card always renders.


**OPEN (11/19): the 11/18 UWW @ Elmhurst game has no film, because Synergy will not let the parser log in.**
Everything from the play-by-play is in (schedule L 65-73, 474 pbp events, box score, 58 lineup stints, 23
clutch events). Nothing from Synergy is: no clips, no frames, no play calls, no tracking, no Film Tagging
batch. The run picks the game correctly -- "game pages still to capture -- 1 of UWW's" -- then:

    [export] 2026-11-18 Elmhurst Bluejays: no Synergy export yet -- exporting it with Synergy Editor ...
    [editor] signing in to Synergy...
    [synergy-login] username field matched: name='Username' id='Username' type='text'
    [synergy-login] password field matched: name='Password' id='Password'
    [export] 2026-11-18 Elmhurst Bluejays: export failed (RuntimeError: Synergy login did not leave the
             login page ... Timeout 60000ms exceeded)

Both fields are found and filled and the Login button clicks without error; the page simply never leaves
/Account/Login. Login timeouts appear in every log since 11/17, but cost nothing until 11/19, the first run
needing a NEW export (every other game already had its export folder). There is no
`UWWhitewater@Elmhurst - Nov 18, 2026` folder in F:\Backups\uwwmensbball_tracking to fall back on.

The login page carries a hidden `DeviceHash` (empty, filled by the page's own script) and a "Setup phone
number for MFA code via text (SMS)" link, so an unrecognised device raising an MFA challenge is as likely as
a wrong password -- and the logs could not tell them apart, because the saved diagnostic HTML is the PRISTINE
page, captured before anything is typed.

Fixed that blind spot in 27_shared_video_tagging_helper_functions.py (24,661 b): `_page_error_text()` now also
reads `.validation-summary-errors` / `.field-validation-error` / `.text-danger` (ASP.NET Identity's own
rejection markup, which none of the three original selectors matched), and the failure branch saves
`Synergy - Login Page (after submit).html` and appends to the error whether a one-time-code field has appeared
and whether DeviceHash is still empty. The next failed run should name the cause instead of only the symptom.

Workaround meanwhile: export the game by hand in Synergy Editor (Ctrl+E) into
F:\Backups\uwwmensbball_tracking as `UWWhitewater@Elmhurst - Nov 18, 2026`. With the folder present the
parser uses it and never logs in -- the same path the Thiel message recommends.


**RESOLVED (11/19): Synergy turned on two-factor by email, and the parser could not answer it.** Corey's
screenshot: "Two Factor Authentication -- We sent a security code by email to F***@gmail.com", with a Code
box and LOGIN / RESEND CODE / CANCEL. That form POSTS BACK TO THE SAME /Account/Login URL, which is why
`wait_for_url("/Account/Login" not in url)` could only sit there for 60s and report "did not leave the login
page". Correct credentials the whole time.

Two things were needed, because either alone is useless:

1. **A browser profile that survives between runs** (02_parse_every_team_schedule_scrape_live_from.py,
   118,962 b). `_bootstrap` used `chromium.launch(headless=True)` + `new_page()` -- a throwaway profile every
   run, so Synergy saw an unrecognised device every run and emailed a new code every run. It now opens
   `launch_persistent_context(FASTSCOUT_PROFILE_DIR or INPUT_DIR/_browser_profile)`. If the profile can't be
   opened (a second run holds the Chromium lock) it falls back to the old throwaway browser and SAYS so, so
   the run still happens. This is the session EVERY FastScout step shares -- schedules, rosters,
   play-by-play, the editor export -- so watch it after the first few runs.
2. **Answering the code once** (27_shared_video_tagging_helper_functions.py, 29,225 b). `login_to_synergy`
   now ticks **Remember My Login** before submitting (without it no device token is issued at all, so a kept
   profile would still be challenged forever), then waits for EITHER outcome -- leaving the login URL, or a
   code field appearing. On a code field it takes the digits from `SYNERGY_MFA_CODE` if the notebook set one,
   otherwise polls `inputs/_synergy_code.txt` for `SYNERGY_MFA_WAIT_S` seconds (default 300), submits, and
   renames the file to `.used` so a stale code is never replayed. A FILE and not `input()`: this runs on the
   Playwright worker thread, where the notebook's stdin is not reliable.

`~/wmtest/synmfa_t.py` drives the function against a stub page through all four endings: plain sign-in
(Remember ticked), two-factor answered from the file, two-factor answered from `SYNERGY_MFA_CODE`,
two-factor with no code (its own error), and refused credentials (the old error, with the DeviceHash/MFA
clues). .gitignore now excludes the profile folder and the code file.

Expectation worth recording: the first run after this still asks for a code. Later runs should not, until
Synergy expires the remembered device -- if the prompt comes back every single run, suspect the profile is
not persisting (look for the "[session] the saved browser profile ... could not be opened" line) rather than
the login code.


**CONFIRMED BUG (introduced and fixed 11/19, within the hour): the two-factor handling sent a flood of codes
and got the account locked out.** Corey: "It sent me a ton of codes and there is no file yet for me to put it
in." The 15:18 run tried ten sign-ins; `Synergy - Login Page (after submit).html` -- the diagnostic added
earlier the same day -- caught Synergy's own verdict: **"Error. Too many two-factor authentication attempts.
Please try again in 60 minutes."**

Two faults, the second being what turned one bad attempt into ten:
 1. The success test was still `"/Account/Login" not in page.url`. The two-factor form lives at its OWN
    /Account/ URL, so the moment the submit navigated there this function returned SUCCESS. The caller then
    found "0 game(s)" (never actually signed in) and tried again -- each attempt emailing a fresh code and
    walking away from it. The earlier symptom (a 60s timeout) only looked different because without
    "Remember My Login" ticked the page used to post back to the same URL.
 2. Nothing read the page's own error text during the wait, so the lockout was invisible and the retries
    kept feeding the counter that caused it.

Fixes in 27_shared_video_tagging_helper_functions.py (32,580 b):
 - The code field is looked for BEFORE any success test; a code page can never read as signed in.
 - Success means leaving the identity provider altogether (`auth.synergysportstech.com` and `/Account/` both
   gone), not leaving one page of it.
 - A lockout ("too many" / "locked" / "try again in") raises at once and is written to
   `inputs/_synergy_lockout.txt`; while that timestamp is in the future every later call -- in this process
   AND in the next run -- refuses before touching the form. Delete the file to override. The rule to keep in
   mind: an attempt made while locked out emails another code and RESTARTS their 60 minutes.
 - `inputs/_synergy_code.txt` is created empty when the wait begins, so there is something to paste into.

`~/wmtest/synmfa_t.py` now covers eight endings, including the two-factor page on its own URL (must not read
as success), the lockout (raised, persisted, and the next call submits NOTHING), and the code file being
created. A lockout file was written by hand at 15:25 local, expiring 16:22, to stop the clock being restarted
before Synergy's own window closes.


**CONFIRMED BUG (fixed 11/19, third pass -- the one that actually mattered): the code field was never found,
because the selector could not be parsed.** The 17:05 run reached the right page -- the error names it:
`https://auth.synergysportstech.com/Account/VerifyCode?userId=...&rememberLogin=True&sentTwoFactor=None` --
and the saved after-submit HTML shows the field sitting there as `<input id="Code" name="Code"
placeholder="Code" inputmode="numeric">`, with buttons Login / Resend code. The prompt to paste a code never
printed once.

Cause: the selector list was written with CSS Level 4's case-insensitivity flag, `input[name="Code" i]`.
Playwright's own selector parser rejects it, so the whole comma-joined locator raised on every call -- and
`_code_field()` swallowed that in a bare `except: return None`, reporting "no code field" sixty times while
the field was plainly on screen. The polling loop ran out, the 5s fallback raised, the caller retried, and
another code was emailed.

Fixed: no `i` flag anywhere, selectors tried ONE AT A TIME (`input#Code`, `input[name="Code"]`,
`input[autocomplete="one-time-code"]`, `input[inputmode="numeric"]`, and the TwoFactor/VerifyCode/Otp
variants), so a single bad selector cannot blind the rest, and the first failure of each prints
`the selector ... is unusable` instead of vanishing. 27_shared_video_tagging_helper_functions.py is 33,742 b.

Two rules worth keeping: **never put the `i` flag in a Playwright selector**, and **never swallow a selector
error** -- a silent `except` here cost three rounds of emailed codes and an account lockout. The
"Remember My Login" tick did work: the VerifyCode URL carries `rememberLogin=True`.

Also note for next time: a parser_lib section is exec'd when the run STARTS, so a fix landing mid-run does
not reach the run in progress. It has to be stopped and restarted.


**NEW (11/19): parser/synergy_login.ipynb -- the first-time Synergy sign-in, done by hand.** Requested after
three rounds of emailed codes: "can you just write a new notebook that does this login for the first time."
Four cells. It opens a VISIBLE Chromium on the same profile the parser uses
(`inputs/_browser_profile`, or FASTSCOUT_PROFILE_DIR), fills SYNERGY_USERNAME / SYNERGY_PASSWORD from .env
with "Remember My Login" ticked, then stops and waits up to 10 minutes while YOU type the emailed code in
the window. Cell 2 reopens the same profile HEADLESS, the way the parser does, and says whether it is still
signed in -- so the profile is proved before a parser run depends on it.

Notes worth keeping: the Playwright sync API will not run on a Jupyter kernel's main thread (it already has
an asyncio loop), so the notebook does its work on a worker thread with the Windows Proactor policy, the
same shape as run_in_fastscout_session. Closing the context is what flushes the profile to disk, so both
cells close in a `finally`. And Chromium LOCKS a profile folder: stop any parser run before using this, or
the parser falls back to a throwaway profile and the codes start again.


**RESOLVED (11/19): the Synergy sign-in works.** The 17:21 models run signed in, found the game, opened
Synergy Editor and pressed OK:

    [editor] game title on Synergy: UWWhitewater@Elmhurst - Nov 18, 2026
    [export] OK pressed -- Synergy Editor is exporting the clips to F:\Backups\uwwmensbball_tracking

**CONFIRMED BUG (fixed 11/19, 46_frame_capture.py, 200,818 b): the Export.csv wait started before Synergy
Editor was even opened.** Corey: "I don't think it waited long enough for them to be exported." In
`_vx_make_export`, `t0 = time.time()` sat ABOVE `_sst_editor_export(...)`, and the budget was a flat 180 s.
Opening the editor is the slow part -- 17 s for the window, a fixed 150 s to let the game load, then the
dialog -- so the budget was gone by the time OK was pressed: the wait looked once, printed "never wrote an
Export.csv", and returned None. Synergy wrote Export.csv about two minutes later and finished all 226 clips
(3.2 GB) ten minutes after that. A complete export the run had walked away from.

Fix: the clock starts when OK is pressed, the budget is `SYNERGY_EXPORT_CSV_WAIT_S` (default 900 s), the
wait prints "waiting for Synergy Editor to write Export.csv -- N of 15 min" as it goes, and the give-up
message now says the export may still be running and that the next run will find the folder.
`~/wmtest/vxwait_t.py` drives the function on a virtual clock: real-world timing (175 s to open, CSV 120 s
after OK) now succeeds where it used to fail at once; an 8-minute CSV is still caught; and a dead export
still gives up and registers nothing.

No re-export is needed for Elmhurst: `_vx_find_export` matches a folder by date plus team words, and
`UWWhitewater@Elmhurst - Nov 18, 2026` matches "2026-11-18 Elmhurst Bluejays" (elmh + whitewater in the
folder name, date in range), so the next run adopts the finished export.

Housekeeping noticed in passing: `parser_lib/46_frame_capture-1.py` (141 KB, 11/17) is a stray copy. Nothing
loads it -- run_section resolves "46_frame_capture" -- but it is confusing next to the real one.


**HOUSEKEEPING (11/19): the stray parser_lib copies are out.** Two of them, both dated 11/17 (the move to
F:), not one: `46_frame_capture-1.py` (141 KB against the real 200 KB) and `00_parser_modes-1.py`. Moved to
`parser/Claude outputs/_superseded_parser_lib/` rather than deleted -- git records it as a rename, so they
are recoverable.

They were inert, and it is worth knowing WHY, because the answer says what would have been dangerous:
sections are resolved by name. `run_parser` executes the notebook's cells, each naming its section through
`run_section("46_frame_capture")`, and `_pm_core_fingerprint` stats only the files those calls name. Nothing
globs `parser_lib/*.py`. A stray is therefore invisible to the run -- but a stray that someone edits by
mistake is invisible too, which is the real cost, and both these files were 1,000+ lines adrift.

Still tracked and probably shouldn't be (not touched -- say the word): `.ipynb_checkpoints/` throughout,
`__pycache__/*.pyc` (including parser_lib's, which any compile rewrites and dirties the working tree), and
the older `-1` copies already sitting in `parser/Claude outputs/`.


**NOT A BUG (11/19): Hope vs North Central (11/17) is queued, not lost.** It is the "1 of the upcoming
opponent's" page in `Frame capture: game pages still to capture`. Synergy does have the game --
`[synergy] 2026-11-17 Hope Flying Dutchmen vs North Central (IL) Cardinals: Synergy game
6ab8194c211bee6ed9ce80bc (not on FastScout yet)` -- which is why the earlier lines read
"(no video_url)" and "no _video file found": FastScout has nothing for it, but capture uses Synergy's page,
so that does not block it. `VISION_ONE_GAME_AT_A_TIME` is False, so the coaches-finish-first gate is not
holding it either. It waited purely on `VISION_MAX_GAMES_PER_RUN = 2`, and the 18:04 run spent both slots on
Thiel's missing frames and the Elmhurst export. Another run picks it up.

**Worth fixing, though: Thiel eats a slot on EVERY run.** `Thiel@UWPlatteville - Nov 6, 2026` has 235 rows
in Export.csv and 234 videos -- exactly one missing, `98.mp4` -- so the folder is permanently "some clips'
frames are missing or failed" and is re-queued for completion every single time ("nothing new for 18560 min"
and counting). One of the two slots per run is therefore spoken for before anything new is considered.
Re-export that game in Synergy Editor (Ctrl+E) into the same folder, or move the folder aside, and both
slots go to real work again.


**CONFIRMED CHANGE (11/19, 00_parser_modes.py, 60,088 b): removing a game from the cell now stops it.**
Corey: "I have removed the Thiel game from BANK_GAMES, so it should not be trying to do anything further
with it until that is put back in there. The same should be true with ADD_GAMES and EXTRA_GAMES."

Thiel WAS commented out of BANK_GAMES, and ADD_GAMES is empty; `BANK_GAMES_STICKY` (default True, added
11/15) kept it alive from `inputs/_bank_games.json` anyway, and every run spent one of its two frame-capture
slots "completing" it. But 11/15's stickiness was not pointless: it exists because emptying ADD_GAMES had
silently dropped Hope vs Franklin and taken its 212-clip Film Tagging batch out of the app.

So stickiness is now NARROW: a remembered game is kept only while it still has an OPEN BATCH --
`<data>/play_tag/tag_<date>_<teams>/review.json`, the file 55c writes with a batch and removes with it.
`_bank_batch_open()` matches on the game's date plus one team name (the loose match `_vx_find_export` uses,
since the folder spells teams its own way: "Wisconsin-(Platteville) Pioneers vs Thiel" ->
`tag_2026_11_06_Thiel_UWPlatteville`). A game with no date on file is kept rather than guessed away.

Saved answers deliberately do NOT keep a game banked. Thiel has 8 files in data/play_review_saves --
starters checks, a player review, and the `tag_skipgame` save itself -- and un-banking touches none of them;
they live on the 'saves' branch. A game whose batch a coach skipped is exactly the case this is meant to
drop.

`~/wmtest/bankstick_t.py` runs it against the real `_bank_games.json` and `data/`: Thiel -> dropped,
Hope vs Franklin -> kept, saves alone do not hold a game, a batch that reopens brings it back with no edit
to the cell, no date -> kept, missing play_tag folder -> dropped without crashing.

ADD_GAMES needs nothing of its own: entries become BANK_GAMES entries (00_parser_modes ~302-320), so the
same rule covers it. EXTRA_GAMES already behaves this way BY DESIGN -- parser_models passes its list
explicitly (so [] wins), and parser_brief's cell says `EXTRA_GAMES = None`, meaning "parser_models'
setting", which it reads from `inputs/_upcoming_game.json`; models rewrites that file every run. The only
stale path is a brief/tagging run with no models run since the change.


**CONFIRMED CHANGE (11/19): roster photos now fall back, and the fallback is labelled.** Hope found this:
all nine of their saved "headshots" were the SAME 5,637-byte grey silhouette. Their report carries no
photos, so 82_ saved the report's own no-photo avatar under every name -- a fake photo, which is worse than
no photo because it looks like the system worked. The size guard there is `len(img_bytes) > 500`, and an
avatar sails past it.

Three steps, appended to `82_extract_player_headshots_from_scouting.py` (34,114 b), in order:
 1. **Avatar sweep.** Group player_images by md5: the same bytes under two or more names is never two
    headshots. Those files move to `player_images/_placeholders/` (moved, not deleted) and the players count
    as having no photo.
 2. **Last season.** Any `data_<season>/player_images` beside `data/`, newest first.
 3. **The team's own site.** `inputs/opponent_sites.json` maps opponent -> roster URL (seeded with
    `"Hope Flying Dutchmen": "https://athletics.hope.edu/sports/mens-basketball/roster"`). The roster TABLE
    is read every run and written to `uww_opponent_web_rosters.csv` -- jersey, position, height, weight,
    class, hometown, high school, profile URL -- because none of that is in the scouting report and it is
    worth having on its own. A player still without a photo gets his profile page's `og:image`, which is
    where Sidearm sites keep the headshot (verified: Brady Miller's is
    athletics.hope.edu/images/2026/11/3/Miller_Brady.jpg). The page is cached on disk for
    OPPONENT_SITE_FRESH_HOURS (12) and saved as `<team> - Roster (web).html` so a parse failure can be
    looked at.

Provenance goes to `uww_player_image_sources.csv` (player, source, detail, opponent). The brief
(87_, 558,900 b) prints it under the face via `_photo_note()` plus a `.photo-note` style and an `img title`;
the app (1,241,270 b) shows it on the roster card and in the player dialog. "scouting report" prints
nothing -- only a photo that is NOT this season's is labelled.

Traps paid for while building it: `read_html` types a numeric column, so jersey 13 arrived as `13.0` and an
empty cell as `nan` -- hence `_pi2_txt()`; and the block was first written with a stale `_pi_pd.` prefix
(pandas is plain `pd` in these sections).

`~/wmtest/photofb_t.py` runs the whole chain against a sandbox with a Sidearm-shaped roster page over
file://: the avatar is swept, one player is restored from last season, three come from the site with the
right table fields (#13 F 6-6 210 Jr. | Zeeland, MI / Zeeland West), a genuine report photo is left alone,
and every source lands in the CSV.

Untested on the real site: this shell cannot reach athletics.hope.edu (proxy allowlist), so the first live
run is the real test. If the table does not parse, the saved HTML is in parser/inputs.


**CONFIRMED BUG (fixed 11/19, 47_play_calls.py, 380,187 b): "Ripon Motion #1 is still showing as one of UWW
plays in the Play Table."** NOT the routing this time -- the 11/18 Game-cell fix is holding. The data itself
says UWW ran it. Two clips of the 11/14 Ripon game:

    clip 88  Offense  offense_team=UW-Whitewater  player=Joey Daun     result=Non Shooting Foul
    clip 95  Offense  offense_team=UW-Whitewater  player=Michael Asman result=Non Shooting Foul
    both: offense_lineup = UWW's five, defense_lineup = Ripon's five, coach_play_call = "Ripon Motion #1"

So a coach typed Ripon's set name on two possessions the play-by-play says were ours, and the tagged player
on each is a Ripon man. Both are non-shooting fouls, which is the shape of clip where a possession boundary
is easiest to read the wrong way -- so either the call is wrong or the possession is, and from here the two
cannot be told apart.

The parser now refuses to guess: `_pl_foreign_call()` flags a row whose play call's first word names a team
that is NOT the team on offense, writes it to the new `call_names_other_team` column (added to
PLAY_CALL_COLS -- the Thiel "skipped" lesson: a column missing from that list is reindexed away), keeps it
out of `play_call_summary` for BOTH sides, and prints a "!!" line naming the game, the call and the clip
numbers so someone can re-check them in the app. The coach's answer on the clip is never rewritten.

`~/wmtest/foreign_t.py` on the real table: exactly 2 of 2,177 clips flagged (88 and 95), Ripon's own 25
"Ripon Motion" clips on Ripon possessions untouched, and our own vocabulary (Zoom, Cheetah, Pistol, Snap 30,
Motion -- 46 clips) untouched.


**CONFIRMED CHANGE (11/19, 87_..._brief_for_upcoming.py, 565,278 b): "Possibly mis-tagged" inside the
offense detail.** Requested: "create an expandable section that lists things that you believe are tagged
incorrectly like these. And if possible can you make a link to the plays in the application or in Synergy."
A `<details>` sits with the other collapsibles under HOW WE RUN OFFENSE / HOW <OPP> RUNS OFFENSE, built by
`_mistag_rows()` / `_mistag_details()` from `_pcc_all` -- so it works off the clips table as it stands and
does NOT wait for 47's new `call_names_other_team` column.

Two checks, and the table says which is which, because they are not equally sure:
 - **!!** the call's first word names a team that did not have the ball ("Ripon Motion #1" while
   UW-Whitewater had it). A contradiction.
 - **?** within ONE game, the other team ran that call 3+ times and this side has it once or twice. A
   question, not a verdict.

The second check was season-wide at first and flagged "Flow", "Set", "5 Out", "SLOB Motion" -- words every
team uses -- which is how a list stops being worth opening. Counting inside a single game cut the opponent
side from 9 to 3 and kept the real ones (Ripon ran Stagger 12 times in that game; we have it twice).

Each row links to the app (`page=analytics&game=<game_code>&clip=<n>`; the app has no per-clip route yet, so
it lands on Analytics and carries the params) and to Synergy's breakdown page for that game, from
`inputs/_synergy_ids.json` keyed on the game name, which matches game_code ("Ripon@UWWhitewater"). Nothing
is corrected: a coach's answer is only ever questioned out loud. Traps: this section has no `json` import of
its own (import it inside the function), and these helpers sit at 12-space indentation inside another
function. `~/wmtest/mistag_t.py` renders it from the real clips.


**RESOLVED (11/20): Hope vs North Central came through.** The 21:52 run exported it end to end -- Synergy
Editor came to the front, Ctrl+E landed, `Hope@NorthCentralIL - Nov 17, 2026`, 230 clips (185 after free
throws), the export box closed itself, 185 clips captured in 321 s -- and Film Tagging opened a 185-clip
batch. So the 20:55 failure ("couldn't bring Synergy Editor to the front -- Ctrl+E may go to another
window", "the export window never opened") was a one-off focus problem, not a defect: something else had
focus while the run was working. If it recurs, the parser's own advice is right -- click once inside Synergy
Editor's clip list and run again -- and the rule of thumb is to leave the machine alone while an export is
going.

uww_play_calls.csv now carries all three of Hope's scouted games (Franklin 212, Elmhurst 178, North Central
185 = 585 opponent clips, against 390 before), and the tagging queue stands at Franklin 0/212, North Central
0/185, UWW@Elmhurst 0/171, UWW@Carroll 0/24.

---

## Session roll-up -- 11/19 into 11/20

Everything above happened in one long session. What follows is the shape of it, for a future reader who does
not want to read twenty entries.

**The spine of the session.** The 11/18 UWW @ Elmhurst game would not come into Film Tagging. Chasing that
one symptom went: the game IS in (play-by-play, box score, lineups, schedule) but has no FILM -> the film
needs a Synergy export -> the export needs a login -> Synergy had turned on two-factor by email -> the
parser could not answer it -> a persistent browser profile plus a one-time code could -> my first attempt at
that flooded the account with codes and got it locked out for an hour -> a selector written with CSS's `i`
flag (which Playwright rejects) was swallowed by a bare `except` -> fixed, signed in, exported -> and then
the export's own wait was too short, because its clock started before Synergy Editor was even opened. Each
of those is a separate entry above. The lesson that ties them together: **a bare `except` that turns a real
error into "nothing here" cost three rounds of emailed codes and a lockout.**

**Files changed (sizes as of 11/20 07:21, all committed by Corey):**
 - `parser_lib/18_turn_raw_4_column_play_by_play_table_into.py` (4,387) -- the scouted-opponent score flip
 - `parser_lib/02_parse_every_team_schedule_scrape_live_from.py` (118,962) -- persistent browser profile
 - `parser_lib/27_shared_video_tagging_helper_functions.py` (33,742) -- two-factor, lockout breaker
 - `parser_lib/46_frame_capture.py` (200,818) -- Export.csv wait starts at the OK press
 - `parser_lib/00_parser_modes.py` (60,088) -- removing a game from the cell now stops it
 - `parser_lib/47_play_calls.py` (380,187) -- a call that names the other team stays out of the play tables
 - `parser_lib/82_extract_player_headshots_from_scouting.py` (34,114) -- photo fallbacks + the web roster
 - `parser_lib/87_build_html_scouting_brief_for_upcoming.py` (565,278) -- KTV cards, the All-keys table
   width, "Expected here", the empty clutch card, the photo note, "Possibly mis-tagged"
 - `streamlit_app.py` (1,241,270) -- the photo note on the roster card and in the player dialog
 - `parser/synergy_login.ipynb` (NEW) -- the first-time Synergy sign-in, by hand
 - `parser/inputs/opponent_sites.json` (NEW) -- opponent -> official roster URL
 - `.gitignore` (1,111), `CLAUDE.md`
 - moved out of parser_lib: `46_frame_capture-1.py`, `00_parser_modes-1.py`

**Offline harnesses added in ~/wmtest (each runs against the real data or a sandbox):** `pbpscore_t.py`
(the score flip, all four Hope files), `synmfa_t.py` (eight sign-in endings), `bankstick_t.py` (bank
stickiness), `vxwait_t.py` (the export wait, on a virtual clock), `photofb_t.py` (the whole photo fallback
chain), `foreign_t.py` (2 of 2,177 clips flagged), `mistag_t.py` (the new brief section), plus the earlier
`ktvgrp_t.py`, `ktvtbl_t.py`, `cluunit_t.py`, `synlogin_t.py`.

**Verified live:** the sign-in, the Elmhurst and North Central exports, the Film Tagging batches, the
play-call flag counts, the bank rule against the real `_bank_games.json`.

**NOT yet seen in a real run (the next `parser_brief` is their first test):** the photo fallbacks and the
athletics.hope.edu scrape, the "Possibly mis-tagged" section, the "Expected here" wording, the empty clutch
card, and the narrower All-keys table. The web scrape is the one most likely to need a second pass -- this
session's shell could not reach athletics.hope.edu (proxy allowlist), so the table parsing was only proved
against a Sidearm-shaped fixture. If it misses, the fetched page is saved in parser/inputs as
`<team> - Roster (web).html`.

**Open, by choice:**
 - Thiel's export is one clip short (234 of 235, `98.mp4` missing) so its folder always reads "incomplete".
   It no longer eats a capture slot, because Thiel is out of BANK_GAMES and the new rule drops a game with
   no open batch -- but a re-export in Synergy Editor would tidy it.
 - Ripon@UWWhitewater clips 88 and 95: a coach's "Ripon Motion #1" on two possessions the play-by-play says
   were ours, both non-shooting fouls, both with a Ripon player tagged. Either the call or the possession is
   wrong and the data cannot say which. They are flagged and kept out of the play tables; someone should
   open them in the app.
 - `.ipynb_checkpoints/` and `__pycache__/*.pyc` are tracked in git (including parser_lib's, which any
   compile dirties). Left alone.
 - The app has no per-clip deep link yet, so the brief's mis-tag rows land on Analytics carrying
   `game=` and `clip=` for a future jump.


## 2026-11-22 -- PLAY CALL SUMMARY: click a play call to see the plays behind it (options A + C)

**CONFIRMED CHANGE (requested:** "click on 'Zoom' and then either get information about those plays that make up the
data and see the video" -> "Yes, let's do A and C".) `87_build_html_scouting_brief_for_upcoming.py`, the Play call
summary under HOW WE RUN OFFENSE / HOW <OPP> RUNS OFFENSE (both sides, every kind of brief). The table became a list of
`<details class="pcs-r">` rows (Play call / Poss / PPP, same numbers as before). Opening a row lists its clips: game +
date, clip number, half and clock, player, result (+ points), the five on the floor (surnames), and a "Synergy ->" link
to that game's breakdown page (from `inputs/_synergy_ids.json`, the same source the "Possibly mis-tagged" table uses).
Below each list: "open the game in Synergy and go to that clip number". NOT built: video in the brief (a clip is ~3 MB
and the brief is one emailed file) and an app link (the app still has no per-clip route / viewer -- option B).

**The list has to add up to the Poss column, so `_pcs_clips()` copies the breakdown's own selection** (47
`_pl_offense_breakdown`): this season only (`season_play_calls`), possessions not on defense, `decode_quality` not
"Untagged", situation Half court / BLOB / SLOB / ATO only (transition, offensive rebounds and openers are in the app's
tables but not in this count), and for "No Play Call" (our side: "Flow") every clip with no call in those situations.
Checked against the real Hope brief: **opponent side 52 of 52 rows match exactly; our side 33 of 36** -- Flow lists 39
for 37, Gold 13 for 12, Over 2 for 1 (the breakdown drops a few clips with a rare / missing formation; not reproduced).
Do NOT add a "formation used 3+ times" filter: tried, it broke the opponent side.

**Two things the list showed about the numbers themselves (nothing changed -- Corey decides):**
1. The breakdown counts **"Non Possession" clips as possessions** (a foul with the ball kept, a violation). The list
   marks them "-- not a possession". Zoom shows it: 3 possessions / 1.67 PPP before UWW@Elmhurst clip 18 (Ketchum
   non-shooting foul) was tagged, 4 / 1.25 after.
2. **Skipped clips are still counted.** Elmhurst@Hope has clips with `skipped = True` AND decode_quality "App tag"; the
   breakdown counts them (Hope's "Motion" 6 includes five of them), against the 11/15 rule that a skipped clip is in no
   table. The list does not filter them either, so it matches the row. Worth checking why they carry both.

Harness: `~/wmtest/pcs_t.py` (block lifted out of 87, run against data/uww_play_calls.csv; compares every row with the
Hope brief on disk). Not yet seen in a real brief or in a browser -- the next parser_brief is the first test.


## 2026-11-22 (later) -- Play call summary: games list + "watch in Synergy" (builds on the entry above)

**CONFIRMED CHANGE (requested:** "when you expand the row for Zoom ... a list of different games that we ran the play, then
be able to click on that opponent name that takes you to this page. Then you auto-select the plays so they can be watched.")
Example page Corey sent: Synergy's play-by-play page for Ripon@UWWhitewater (6abc2667...). **How Synergy does it:** the page
has no "selected plays" URL -- selection is page state. But every play on it is a link to Synergy's video player,
`https://editor-web.synergysports.com/video?playlistUrl=<api>/possessionplaylists/statistics/37/clips?expression=<base64 of
"iid eq N">&sort=gameDate:desc&take=500&title=...` (the expression is double-encoded: base64 inside playlistUrl, both URL-
quoted). `iid` is Synergy's id for the play = the `iid` of `api/games/<id>/events`, which 46 already downloads for lineups.

**Built:**
- `46_frame_capture.py`: `_syn_save_lineups` now also writes an **`iid`** column to `inputs\_bank\<game id>_lineups.csv`;
  new `_syn_backfill_iids()` (called after `_syn_export_lineups`, inside the frame-capture block, so it runs in
  parser_models / parser_tagging, NOT parser_brief) loads the box score page of every game whose clips we hold and whose
  file has no `iid` yet. `SYNERGY_IID_LINKS = False` turns it off; `SYNERGY_IID_MAX_GAMES` (15) caps a run.
  Log: `[synergy] play ids ... still to fetch: N game(s)` / `play ids saved for N of M game(s)`.
- `47_play_calls.py`: `_syn_attach_iids()` (after `_syn_attach_lineups`) adds **`synergy_game_id`** and **`synergy_iid`** to every
  clip, matched by Synergy description (= `synergy_string`); identical descriptions in a game are separated by half + clock
  (<= 10 s), else by order; no iid is given twice. Both columns are in `PLAY_CALL_COLS`. Log: `[synergy] <date> <game>:
  Synergy play ids -- N of M clip(s) matched`.
- `87`: each Play call summary row now lists the GAMES it was run in. The opponent's name ("vs Ripon") is the link: with play ids
  it opens Synergy's video player on that play call's plays from that game; every play also has its own "Watch ->" link;
  without play ids the name links to the game's breakdown page (the earlier behaviour).

**Tested:** on the example page's 216 plays vs our 175 Ripon@UWWhitewater clips, all 175 matched, 175 distinct iids, and iid
order follows clip number exactly (24 clips share a description with another clip, so the order rule is doing real work);
Zoom = clips 80 / 84 / 156 -> iids 232986575 / 232986953 / 232992818. The block renders for both sides; links decode back to
"iid eq N".
**NOT tested:** (1) anything needing Synergy's login -- the built-in browser was signed out and Claude doesn't enter the
password; (2) that several plays can be joined as `iid eq A or iid eq B` in one playlist (the "watch N plays" link on the
game row). One play per link is the form Synergy itself emits. If the combined link opens empty, change `_pcs_watch` in 87
to link the game row to the first play only; (3) that the events API `iid` equals the page's iid (strongly implied by 46's
own use of `eventIid`, not seen).
**To get it live:** run parser_models (fetches the ids, up to 15 games), then parser_brief. Leftover:
`Claude outputs/syn_example_plays.json` (the example page's 216 iids + descriptions, used for the test).

**11/22 (afternoon, requested):** Play call summary -- the per-play "Video" column and "Watch ->" links are gone, and the opponent's
name is plain text. The link is now on the words **"watch N plays in Synergy"** in each game row (same combined playlist);
without play ids that spot links to the game's breakdown page ("open the game in Synergy"). Also fixed: a clip with no half
printed "nan" in the When column (now "--"). Corey's run on 11/22 already had play ids for North Central (10 plays) and the
combined link was used from the real brief.


## 2026-11-22 -- "watch all N plays (M games)" on each Play call summary row
Corey tested a 15-play link spanning Elmhurst@Hope, Franklin@Hope and Hope@NorthCentral in Synergy: cross-game `iid eq A or iid eq B` playlists WORK. 87 `_pcs_body` now starts each expanded row with an "All games" line holding one link to every play (shown only with plays from 2+ games). The per-game links are unchanged. Not seen in a real run yet.


## 2026-11-22 -- TEAM COMPARISON is three cards
Requested: no "Expected here" card, "What decides it" -> "Biggest of Four Factors", no "Where we gain" card, more information on each. Now: Biggest of Four Factors (adds the opponent player the factor runs through via `_wm_face`, and the other three factors' PPG), What we do better / What they do better (each adds the next two season-average edges). The expected score still prints in the detail. The table's own "What decides it" column header is unchanged. Not seen in a real run yet.


## 2026-11-22 -- the opponent's header, recent results and starters are one block
Requested: drop the "Scouting the opponent" line from the team divider (`divider` hides that sub-line; ANALYSIS_MODE still matches on it first); no "<OPP> RECENT RESULTS" header (`section(..., bare=True)` -- only when the brief is not on last season's numbers, where the header says the games are from last year); no "<OPP> - ROSTER" header: `_ros_sec` prints a "Starters" label in the lineup cards' own `lc-lab` style (it carries the roster footnote) straight above the five-starter strip. Opponent only -- our own roster keeps its header. With no header bars `_sb_collapse` has nothing to wrap, so all three read as one always-visible block. Not seen in a real run yet.
11/22 (later): the same treatment applies to OUR roster -- no "UW-WHITEWATER - ROSTER" header bar, a "Starters" label above the strip, and the divider's "Our own personnel, offense and week" sub-line is hidden. The page break before our divider stays.


## 2026-11-22 -- CONFIRMED BUG (fixed): the Hope headshots from athletics.hope.edu were never fetched
The 14:58 brief log: `[roster site] Hope Flying Dutchmen: 17 player(s) from athletics.hope.edu (saved page)` and no "N photo(s)", `uww_player_image_sources.csv` empty for Hope, "Opponent headshots: 1 found, 15 missing". The roster TABLE worked; the photos did not. 82 looked for each headshot in the player's PROFILE page og:image, but Sidearm's og:image is the site logo (the saved page has `<meta name="og:image">` with no content), and a bare `except: continue` hid it. The headshots are on the roster page itself: `<img data-src="/images/2026/11/3/Miller_Brady.jpg?width=80" alt="Brady Miller - View Profile">`. 82 now reads them from there (17 of 17 parse from the saved page), fetches them at `?width=400&quality=90` (then the page's own URL, then the bare path), and prints the first three fetch errors instead of swallowing them. The profile og:image step stays as a fallback. Not seen in a real run: this shell cannot reach hope.edu.


## 2026-11-22 -- "<OPP> OFFENSE" and a new "<OPP> DEFENSE" section (5 cards)
Requested: rename HOW <OPP> RUNS OFFENSE to "<OPP> OFFENSE"; create "<OPP> DEFENSE" with 5 cards, one of them the HOW <OPP> GUARDS SCREENS section. 87: the GUARDS SCREENS block is now the defense section (same position in the brief, before WHAT TO PLAY). Cards (`_def_cards`, no possession counts in the text): Base defense (`uww_opp_defense` + `uww_defense_by_situation`), Pressure, Screens (the old headline + their ball-screen coverage; the screen tables, defender tables and film cards are unchanged behind "Show the detail"), Points allowed (PPP, turnover and foul rate, best / worst situation from the opponent's own defensive clips -- possession_side Defense, side Opponent), Who closes it down (steals + blocks a game from `uww_defensive_roles`, 2+ games). Cards with no data drop out; fewer than 2 prints none. Tested against the real CSVs (all five render for Hope); full brief not rebuilt yet. Our own side has no defense section (not asked).
11/22 (later): the same for us -- "HOW WE RUN OFFENSE" is "UW-WHITEWATER OFFENSE" and `_our_def_section()` (87, right after it) adds "UW-WHITEWATER DEFENSE" with the same five cards, from OUR defensive clips (side UWW, possession_side Defense, this season): base defense by situation, pressure, screens (the "UWW defense" rows of uww_screen_coverage_summary -- only a handful tagged so far, flagged thin), points allowed, and who closes it down (current roster only, since uww_defensive_roles also holds last season's players). No screen tables behind it -- we have no "how we guard screens" section. ANALYSIS_MODE drops it (title matches WHITEWATER). Tested against the real CSVs; not seen in a brief yet.


## 2026-11-22 (evening) -- starters, five-man units and 3-man combos are ONE card, both teams
Requested: all three in the overall section (Starters, then Five-man units, then 3-man combos subsections), and no ⓘ after "Starters". 87: `_roster_card` opens the card with a "Starters" `lc-lab` inside it and ends with a marker chunk (`_RC_END`); the lineup blocks call `_open_or_join_card()`, which takes that marker back and carries on in the same card instead of opening a second one (the page_break() before each lineup block is gone, since it would have sat between them; our block also had a stray duplicate `<div class="card">`, now gone). The roster footnote moved from the "Starters" label to the "Full roster" bar (`_ros_fn`). A preseason / opener brief's two roster copies end in `<!--/NS-->`, so those keep the old separate lineup card. Not seen in a real brief yet -- check the HTML for balanced divs if the layout looks off.
11/22 (evening): spacing -- `details.rosdet` has its own margin, and the label / sub-heading spacing rules in the CSS (next to `.lc-lab`) also cover a label under cards, a note or a table, a `.pc-sub` under a table or bar, and a section's first card or bar under its headline. CSS only.


## 2026-11-22 -- Offense sections: two rows of cards, WHAT TO PLAY folded in

**CONFIRMED CHANGE (requested:** "Hope Offense ... 2 rows of cards. First row Motion, Plays, Actions. Second row
BLOB/SLOB, Tempo, What they're good at, What they struggle with. What to Play Hope In should not be its own
section.") `87` `_off_cards(side)` now returns two `lcards` rows (3 + 4). The two new cards use the old WHAT TO PLAY
data (`_pf_opp` / `_pf_uww`: PPP by defense family, pressure's effect on turnovers) plus best/worst set, action and
clock. The section itself is off unless `BRIEF_WHAT_TO_PLAY_SECTION = True`. Applies to both teams' offense sections.
Not seen in a real run yet; a failure in the new cards prints `[offense cards] ... skipped` and leaves the other five.

**11/22 (later) -- the bullets above the offense table are gone, and the defense table moved.** Requested: keep "How they
score against each defense" in the Hope offense details; the bullets "should be in the cards". `_off_cards` now folds
them in: the formation bullets become a "By formation -- 41: 41 Motion most (36%, 0.62 PPP) ..." line on the Plays card;
the BLOB / SLOB bullets ("BLOB most run: BLOB Motion (22%, 1.00 PPP)", "SLOB: no play call tagged yet") join that card's
note; the two "most successful" bullets were already the Plays / Actions cards' "Most successful" lines (same source
text). The list is no longer printed (`BRIEF_OFFENSE_BULLETS = True` brings it back). The WHAT TO PLAY block still builds
its table + notes into `_DFAM_CHUNKS`, printed at the top of the opponent offense's "Show the full table" details.
Not seen in a real run yet.

**11/22 -- TRIGGER & SCREENER READS section removed** (requested). Same data already sits on the Actions card (team
Ball handler / Screener line) and each player's roster card (`_reads_of`, top 3 reads per player).
`BRIEF_TRIGGER_SECTION = True` brings it back.

**11/22 -- All-keys table has a 'Why this score' column** (requested): rebuilds 83's priority parts (source points, edge size x40, data x15, instruction/description) per key and notes any other adjustment (e.g. the small-sample scaling) so the parts sum to the printed score.

**11/22 (later) -- All-keys table is expandable rows** (requested, replacing the extra column): pcs-r rows like the play-call summary -- key / score / area; open one for its reasoning, 'Why N' parts and source.

**11/22 -- GAMES replaces ADD_GAMES / BANK_GAMES / EXTRA_GAMES in parser_models' first cell** (requested). One list; `_pm_split_games` (00, called where run_parser stores its options) sorts each entry: FastScout link / "<m>_<d>_<yy> a @ b" name -> ADD_GAMES, 24-char Synergy ID or dict with synergy_id / fastscout_url -> BANK_GAMES, dict with "opponent" -> EXTRA_GAMES. Nothing downstream changed, and the three old option names still work (merged), so parser_brief's EXTRA_GAMES = None is untouched. Reload parser_models from disk in JupyterLab.

**11/23 -- Synergy two-factor prompt in a quiet run.** The 11/23 04:22 models run asked for an emailed code four times (game lookup, play ids, two frame-capture logins), each waiting 5 min, and the prompt was only in the log: `[synergy-login] Synergy emailed...` was not in quiet_show. Now it is (models + tagging), and after one sign-in ends with no code the rest of that run's sign-ins are skipped (`_SYNERGY_NO_CODE_THIS_RUN`, reset per run; `SYNERGY_MFA_RETRY_IN_RUN = True` undoes it). Open: Synergy still challenges every sign-in, so the remembered-device cookie isn't being kept (frame capture, 46 line ~705, launches its own throwaway browser, not the saved profile).

**11/23 -- court aliases.** A game's court is the text after "@" in its code, so Gustavus@Transylvania (played at Wash U's gym, same court as Gustavus@Wash U) asked for its own court calibration. `COURT_ARENA_ALIASES` (51, default {"GustavusAdolphus@TransylvaniaUni": "Wash(StLouis)"}; extend it in parser_nb) maps a game code or arena name to the court it was really played on; `_cm_arena` (used by 51 and 50) applies it, and `_cm_app_cleanup` removes the alias's old pending package once the real court is calibrated. The stale package `data/court_calibration/TransylvaniaUni` goes on the next run that has Wash(StLouis) calibrated.

**11/23 (later) -- Neutral Court games.** FastScout's schedule tables carry Location = Home / Away / Neutral Court (Gustavus's 11/6 vs Transylvania and 11/13 vs Howard Payne are both Neutral Court; the codes still end in "@<other team>"). 51 `_cm_neutral_note(date, code)` reads the saved `*Schedule_2026.html` files and, when a neutral game wants its own court calibration, prints a `!!` line saying the "@" team's gym isn't where it was played and how to set `COURT_ARENA_ALIASES`. FastScout never names the venue; NCAA.com's game page does (not machine-readable from here -- the page is script-rendered), so the alias is still typed by hand. Tested on the real schedule file: both Gustavus neutral games flagged, Gustavus@WashU and Ripon@UWW not.


## 2026-11-23 -- Gustavus @ Howard Payne court
NCAA.com game 6664638: Siebens Fieldhouse, Storm Lake, IA (Buena Vista gym). 51 `COURT_ARENA_ALIASES` now maps "GustavusAdolphus@HowardPayne" (prefix match on the game code) to arena "BuenaVista", so one Buena Vista calibration also serves the 11/24 Buena Vista home game. Not seen in a real run.


## 2026-11-23 -- play_call_remap.csv: the coaches' corrections to tagged calls
Requested: a way to change Situation / Formation / Play Call after the coaches saw the briefs. `parser/inputs/play_call_remap.csv` (Current Play Call, Situation, Formation, Play Call; optional Team) holds their 51-row table. 47 `_pl_apply_remap` runs right after `_pl_merge_spellings`, on the finished clip table only: saves, Film Tagging batches and the saves branch are untouched, and deleting a row/the file restores the tagged values on the next run. One pass on the tagged name (DD -> Dribble Drive is not then sent on to Motion). Originals kept in new column `play_call_as_tagged` (in PLAY_CALL_COLS). REMAP_PLAY_CALLS = False turns it off. Tested on the real table: 153 of 2,760 clips change (Hope 64, UWW 34, Elmhurst 23 ...); all others identical. Not seen in a real run. Note: play diagrams are keyed by play-call name, so diagrams uploaded under an old name (e.g. Ball Screen) will not follow it to Motion.


## 2026-11-23 -- CLUTCH card (beside Actions) and "Clutch situations" details section
87: `_clutch_poss(side)` / `_clutch_counts` (built on `_clutch_tbl`, this season, tagged, no foreign-team calls) feed (1) a Clutch card in row 1 of `_off_cards` (headline = most-run named play; Plays / Actions lists; PPP and possessions) and (2) a `Clutch situations (N)` `<details class="ob-det">` right after Play call summary, per game: clip, when, play call, actions, player, result, five, with a Synergy "watch all N plays" link (editor-web playlist via `_pcs_watch` on synergy_iid) and one per game. Both sides. Offline check on the real table: UWW 28 clutch possessions, opponent 7, all with synergy ids. The details section sits inside the `if len(_sg)` block (needs the play-call summary helpers). Not seen in a real run.


## 2026-11-24 -- KTV cards: top 3 with descriptions, no app links
Requested. 87: BRIEF_KTV_KEYS_PER_CARD default 3; every key on a card carries its own reasoning (evidence when none); card headlines are plain text (`_ktv_key_html(k, link=False)`). App links remain only in the all-keys details table and its footer link. Not seen in a real run.


## 2026-11-24 -- CONFIRMED BUG: the Synergy game lookup matched Oklahoma State @ Minnesota for Gustavus @ Minnesota Morris
Log models_20261124_115513 (brief autorun): "[editor] game title on Synergy: OklahomaState@Minnesota - Nov 20, 2026" for the 11/20 Gustavus vs Minnesota Morris game. 46 `_syn_lookup` took the first game on the date where ANY word of each team name appeared anywhere in the game: "Minnesota" and "Golden" (Gustavus Adolphus **Golden** Gusties) both sit in "Minnesota Golden Gophers". The right game (GustavusAdolphus@MNMorris) was already in `_synergy_ids.json`. Now `_syn_game_score` / `_syn_best_game`: each team on its own side with >= 40% of its words in that side's name, best score wins. Offline: Morris -> GustavusAdolphus@MNMorris; UWW/Elmhurst, UWW/Ripon, Hope/North Central resolve correctly; Buena Vista (not on Synergy yet) -> None; all 600 cached games resolve to a game on their own date. The export itself never ran (Synergy Editor had no window). Not seen in a real run.


## 2026-11-24 -- KTV cards in sentence case
Requested. 87 `_ktv_sentence`: a card headline / description that is mostly capitals ("WIN REBOUNDING & FREE THROWS") is lower-cased with the first letter raised (short acronyms like DHO, BLOB, PPP keep theirs); mixed-case lines untouched. The card group label ("OFFENSE") is no longer upper-cased by CSS. Cards only -- the all-keys table is unchanged. Not seen in a real run.


## 2026-11-24 -- Source column in the all-keys table
Requested. 87: the Keys to Victory all-keys table (`pcs-ktv`) has a fourth column, Source, in the row and header (the source badge, "--" when none); the duplicate Source line inside an opened row was removed. Not seen in a real run.


## 2026-11-24 -- related Keys to Victory merged in the brief
Requested after the Hope brief showed 23 keys with rebounding stated four times. 87 `_ktv_merge_related` (after the Game Plan keys are appended; BRIEF_KTV_MERGE = False turns it off): by headline topic -- rebounding, paint/drives, pressure, and the "Counter with ..." + "Feature the ... combo" pair sharing 2+ players -- keeps the staff-written key as lead (else best score), takes the group's best score, appends what the others add, and lists the folded headlines under "Also covers" in the opened table row. Brief only: the app and uww_ktv_keys.csv keep every key. Not seen in a real run.


## 2026-11-24 -- MORE FROM THE APP: app-only tables brought back as closed details

**CONFIRMED CHANGE (requested: "look into all of the information that we have in the application that we weren't currently using on the scouting reports and bring it all back in. But everything new needs to be put into details sections that need to be expanded.")** `87` `_more_from_app()`, just before the footer; section "MORE FROM THE APP" is in `_SB_FIXED` (no outer expander), every block is its own closed `<details class="ob-det">`. `BRIEF_MORE_FROM_APP = False` removes it. A block is left out when its data is empty.
Blocks: Rebounding tendencies (`uww_rebound_tendencies`, sample rows skipped) | Their lineups, best and worst (`uww_opponent_prior_games_lineup_stints`, fives with 3+ min, net per 10) | How many passes they make (`uww_pass_counts`, 4+ tracked possessions per play call) | Comparable players (`uww_player_comparisons`) | More keys from the play-by-play (`uww_pbp_derived_keys`, minus any already a key) | Their roster from their own site (`uww_opponent_web_rosters`, hometown / high school) | Our scoring runs (`uww_scoring_runs`; not in analysis briefs).
Hope today: rebounding, lineups, comparable players, roster, our runs show. Passes is omitted (only 12 tracked possessions in the whole file); play-by-play keys are omitted (all already keys).
NOT ported on purpose: practice plan (sample data), coach notes (empty), court heat (visual), tempo splits / opponent-adjusted efficiency / note sentiment / projected box score (computed inside the app, not in tables), raw play-by-play and tracking tables.
Tested offline against the real CSVs; not seen in a real parser_brief run yet.


## Session roll-up -- 11/23 into 11/24 (this chat)

**Done, in order (each has its own entry above):** Gustavus @ Howard Payne court alias (`COURT_ARENA_ALIASES`, 51; the game is NCAA 6664638, 11/13) | `inputs/play_call_remap.csv` (51 rows) applied by `_pl_apply_remap` in 47, original kept in `play_call_as_tagged` | Clutch card beside Actions + "Clutch situations" details with Synergy links | KTV cards: top 3 per group with descriptions, no app links (links only in the all-keys table), sentence case, Source column | Synergy lookup fix (46 `_syn_game_score`): a game must match BOTH teams, which stopped Oklahoma State @ Minnesota being exported for Gustavus @ Minnesota Morris | related KTV keys merged (`_ktv_merge_related`, `BRIEF_KTV_MERGE`; Hope 23 keys -> 17, "Also covers" line in the table) | MORE FROM THE APP (7 closed details; `BRIEF_MORE_FROM_APP`).

**Answered, no code change:** why `parser_brief` sometimes runs `parser_models` -- `BRIEF_AUTORUN_MODELS` (00_parser_modes): when the brief's REFERENCE_DATE differs from the date in `inputs/_upcoming_game.json` it first runs models for that date (~50 min, pushes data), because the film and tagging were prepared for the other game. Set it False to get a stop with the exact line to run instead.

**Files touched:** `parser_lib/87_build_html_scouting_brief_for_upcoming.py`, `47_play_calls.py`, `46_frame_capture.py`, `51_court_mapping.py`, `inputs/play_call_remap.csv` (new), `CLAUDE.md`.

**NOT seen in a real run yet:** all of the above. Reload `parser_brief.ipynb` (and models/tagging) from disk, then run `parser_brief`; check the log for `Keys to victory: N key(s) folded`, the Clutch card, and the MORE FROM THE APP blocks.

**Offered, NOT approved (do nothing unless Corey says so):** dropping strength notes, Game Plan keys 19-22, combining keys 12 and 14, raising the KTV cutoff to 60.

**Traps met this session:** my patch scripts write the file before `ast.parse`, so a failed parse leaves a broken file (patch it, don't re-apply); no backslash inside f-string expressions on Python 3.10; a recursive grep over `data/` on the mount times out (120 s); use `mcp__remote-devices__device_bash`, not `Bash`, for his files.


## 2026-11-25 -- "Foul first" on the late-game foul list

**CONFIRMED CHANGE (requested: "why aren't players shooting under 70% FT considered somebody to foul? I think you have to foul at least one of the starters" -> "I like the foul first option to be built").**
Why it was missing: `Foul` needs 8+ FTA and a rate shrunk toward 70% (6 pretend attempts) at or under 62%, so a 68% shooter (Hope's Yant, 17-for-25) was Neutral and Neutral prints no chip.
Now, in `86_game_plan.py` (after the foul loop): when NOBODY got `Foul`, the weakest shrunk-FT% player among the main rotation (20+ min/game, `_GP_FOUL_FIRST_MPG`; their 5 most-played when minutes are missing) with 8+ FTA, below their own team FT% and at or under `_GP_FOUL_FIRST_MAX_PCT` (74), gets call `Foul first` plus a note ("weakest free-throw shooter among the main rotation (71% as a team)"). It never replaces a real `Foul`. `_GP_FOUL_FIRST = False` turns it off.
87 shows it like Foul (check icon / green) with the words "Foul him first late" on roster cards, the stacked header and the starters strip, in the late-game table, and in the legend/footnote; the app's Late-game foul list colours it as Foul (`streamlit_app.py`).
Tested offline on Hope's real box scores: Yant -> Foul first (68.4 adj vs 71% team), the rest unchanged. Not seen in a real run: run `parser_brief` (the list is written in 86, part of the brief job); the app needs a commit and push.


## 2026-11-25 -- jersey numbers on the starters' photos
**CONFIRMED CHANGE (requested: "The starters numbers need to be listed by their photos.")** `_starter_strip` (87): a purple `#N` badge (`.sf-num`, inside `.sf-phw`) sits on the corner of each starter's photo, both teams; number from the bio's `jersey`, else the `#N` at the front of the bio line; no badge when there is none. The `#N` stays in the bio line too. Drawn with CSS (no symbols), prints fine. Not seen in a real run.


## 2026-11-25 -- recent results as five cards across
**CONFIRMED CHANGE (requested: "Make these look more like 5 cards across similar to other formatting.")** 87 `_rs_cards()`: each of the last five games is an `lc` card (date, "vs / @ opponent", W / L score in green / red), five across (`.lcards.rs-cards`, each card one fifth of the row so fewer than five stay the same size); the "Every other game" expander holds the older ones in further rows of five. The record line above is unchanged. `_rs_chip` is no longer used here. Not seen in a real run.


## 2026-11-25 -- Gustavus brief: three fixes after reading its Keys to Victory
**CONFIRMED BUG (fixed; requested "fix all of those things")**
1. **A team rebound was named as a player** ("find Gustavus Adolphus on every shot", "Gustavus Adolphus the most (11)"; also first in the Rebounding tendencies table). The play-by-play credits team boards to the SHORT name ("Gustavus Adolphus") while the team column is "Gustavus Adolphus Golden Gusties", so `rebound_pairs` (83) only nulled exact matches. It now also nulls a rebounder whose whole name (4+ letters) sits inside his own team's name or the scouted team's name. Fixes the key, the summary rows, the tendencies table and the brief's lede at once (all read `rebound_pairs`). The CSVs on disk keep the old name until the next `parser_models` / brief run.
2. **"Myles Barnette ... 0% from three"** (TEAM COMPARISON, `_wm_face`, 87): he was 0-for-2. A three-point rate now needs 5+ attempts; below that the clause gives free-throw attempts a game when that is 4+ (he takes 9 a game), else nothing.
**CONFIRMED CHANGE: three more merge groups in `_ktv_merge_related`** -- the two staff on-ball keys ("Guarding the ball 1 on 1", "Being strong with the ball and handling pressure") join the pressure group (regex also matches "guarding the ball", "1 on 1", "on-ball"); "drive to the rim" joins the paint group; and a Game Plan + Team Strengths pair quoting the SAME per-game scoring figure ("leads them at 24.4 a night" / "#13 ... (24.4ppg)") merge as one scorer, led by the Game Plan key that names him. Offline test on the Gustavus keys: 13 -> 7, Quam's key and the "Attack lineup" key correctly left alone. Not seen in a real run.


## 2026-11-25 (later) -- CONFIRMED BUG: merged keys must be about the same SIDE of the ball
Corey: "We need to be more careful with combining keys based on who's offensive and defensive data it is. You combined 'Attack their weakest look: Drive to the basket' with 'What Gustavus goes to most: Drive to the basket'." The first is THEIR DEFENSE (what we do with the ball, 57% shot against them), the second THEIR OFFENSE (what we defend). The topic regexes alone merged them, and the 11/25 additions (drive to the rim, on-ball) made it worse.
Fix (87 `_ktv_merge_related`, `_side(h)`): every key gets a side from its wording -- `off` = about their defense / what we do with the ball (attack their ..., weakest, handling pressure, defensive pressure, turn you over, our best set, call / feature our) -- `def` = about their offense / what we defend (goes to most, go-to, take away, funnel, spread you out, relentlessly, guarding, 1 on 1, box-out, crash, defensive possession). Inside a topic, keys of opposite sides are split into separate groups and never merged; a key with no cue (e.g. "Win the rebounding and free throw battles") joins only when the sided keys agree. Scorer and lineup groups unchanged.
Re-checked on the Gustavus keys: "Attack their weakest look" now stands alone; "What Gustavus goes to most" + "Spread you out and drive to the rim" merge (both their offense); "Being strong with the ball and handling pressure" + "Opponent strength: Apply constant defensive pressure" merge (both their defense); "Guarding the ball 1 on 1" stands alone (our defense of their offense), correcting my own 11/25 suggestion that it belonged with the pressure keys. RULE for any future key merge: decide whose possession the data is about before merging, not just the topic.


## 2026-11-25 (later) -- merged keys score higher
**CONFIRMED CHANGE (requested: "If there are things that get combined, I think the Score values should increase because we are saying that the keys are being noticed more often.")** 87 `_ktv_merge_related`: the lead key keeps the group's best score PLUS `KTV_MERGE_BONUS` (4) per key folded into it, capped at `KTV_MERGE_BONUS_MAX` (12) and never over 100 (override in parser_nb). Stored in a `merge_bonus` column; the all-keys table's "Why N" line now reads "noticed by 3 keys +8" instead of an unexplained adjustment. The merge runs before the brief's selection, so a merged key can rank into the cards it would have missed. Tested on a rebounding trio (80 -> 88) and a 98 key (capped at 100). Not seen in a real run.


## 2026-11-25 (later) -- KTV card reasoning as bullets
**CONFIRMED CHANGE (requested: "Make these bullet points.")** 87, KTV cards: a key's reasoning of two or more sentences (a merged key carries several) prints as a `<ul class="ktv-bul">`, one sentence a bullet, "From the numbers:" dropped; a one-sentence reasoning stays a plain line. Cards only -- the all-keys table's expanded row is unchanged. Not seen in a real run.


## 2026-11-25 (later) -- all-keys table: no "on a card above" text
**CONFIRMED CHANGE (requested: "Remove this and just leave them as a different color")** 87: the "★ on a card above" note is gone from the all-keys table rows; keys shown on a card keep only the row tint (`.pcs-r.ktv-on`, now #fff3c4, a little stronger than the old #fffbe9). Not seen in a real run.


## 2026-11-25 (later) -- one word, PLAY CALL, and one "best": the key, the offense card and the table agree
**CONFIRMED CHANGE (requested: "These 3 sections are very confusing for coaches because they are showing some different information ... you are calling it a 'set' in one location and 'plays' in another and 'play call' in another ... the card within the Offense section should match the one from the Keys to Victory because Cheetah being the most PPP should be the headline for Play Calls.")**
- **Wording:** "set" / "plays" / "named sets" are gone from these three. The KTV keys are now "Go to our best play call: X", "Know their best play call: X", "Take away their go-to play call: X" (83; reasoning text says play call too); the offense card is "PLAY CALLS" (was "Plays") with "N play calls on film"; the table was already "Play call summary". `_KTV_OURS` / `_KTV_SET_KEYS` (83), the Game Plan `_side` regex (87) and the app's topic regex (`go-to set|best set|go-to play call|best play call`) accept BOTH wordings, so older keys / saved files still match.
- **Headline:** the card's headline is now the play call the key names -- best PPP ranked exactly as 83 does it (PPP shrunk toward the side's own average by 8 possessions, 4+ uses, above that average; `_KTV_PLAY_MIN_USES`). Gustavus: Cheetah, 1.80 PPP (5 Poss), then "Best play call by points a possession · <finisher> in N · into <action>". The most-used play call (Gold, 0.70 PPP, 12 Poss) moved to the note ("Most used: Gold, ..."). The old "Most successful: BLOB 2.50 PPP (2 Poss), ..." list is dropped from this card (small samples that contradicted the headline). When no play call has 4+ uses above average, the card falls back to the most used, as before. Checked against `uww_play_call_summary.csv`: Cheetah (adj 1.22) > SLOB (1.05) > Motion - Zoom (0.98).
- Not changed: the table's order (most possessions first), the Actions card's "Most successful" line. Not seen in a real run.


## 2026-11-25 (later) -- MORE FROM THE APP is one collapsed section
**CONFIRMED CHANGE (requested: "All of these should be within the 'More from this App' section, which should be collapsed.")** 87: "MORE FROM THE APP" came out of `_SB_FIXED` (default of `BRIEF_FIXED_SECTIONS`), so `_sb_collapse` wraps the header and all its blocks in one closed `<details class="secdet">`; the blocks inside stay closed. Printing and "Expand all" open it like every other section. Not seen in a real run.


## 2026-11-25 (later) -- BLOB / SLOB summary, out of the Play call summary
**CONFIRMED CHANGE (requested: "Let's make a BLOB and SLOB summary here and removed those from the Play Call Summary")** 87, in the offense section's detail block (both sides, ours and theirs): the `uww_offense_breakdown` play-call rows whose situation is BLOB or SLOB (ATO suffix ignored) are split off (`_sp_oob`). The "Play call summary" now counts every other situation only (its clip lists use `sits=("Half court","ATO")`), and a new closed `<details class="ob-det">` "BLOB / SLOB summary (N)" follows it, same layout (Play call / Poss / PPP, every row opens to its plays with the Synergy "watch N plays" links): for each of BLOB and SLOB an "All BLOB" / "All SLOB" row (every play call out of it, `any_call=True`) and then each play call run out of it, indented. `_pcs_clips` / `_pcs_body` gained `sits`, `any_call` and `title` arguments. Gustavus (ours): BLOB 13 (Flow 8 at 1.17, Motion 3, BLOB 2 at 2.50), SLOB 14 (SLOB 7, SLOB Motion 6, Flow 1). The Play call summary's count in its title drops by the BLOB / SLOB rows. Data checked; the brief itself not run (syntax only) -- not seen in a real run.


## 2026-11-25 (later) -- no "N play calls on film" on the offense card
**CONFIRMED CHANGE (requested: "I don't think we should be saying anything about how many play calls on the film ... It should fully be about possessions.")** 87 `_off_cards`: the PLAY CALLS card no longer says "25 play calls on film" (either branch); the count of distinct play calls is not shown anywhere on the card -- only possessions and PPP. Not seen in a real run.


## 2026-11-25 (later) -- "Counter with <five>": one supporting sentence, and no trio merged into it
**CONFIRMED CHANGE (requested: "I'm not sure all of this information is necessary and correct to the headline")** The card showed four bullets under "Counter with Marino, Madson, Robinson, Lukenbill, McEwen": the comparable-units sentence, the target profile ("3 guard, 2 forward · avg 6'3" ..."), "Measured across 12 comparable opponent unit(s), 40 min" and "Our best trio ... +2.7 per 40" -- the last being the merged "Feature the Madson, Robinson, McEwen combo" key, a different claim about three of the players, not the five in the headline.
- 83 (key E): the reasoning is now one sentence about THE FIVE -- "This five is +X points per 40 minutes against opponent units like <opp>'s most-used lineup (<names>)." (from the key's own per-minute rate x 40). The target profile and "Measured across N units, M min" moved into the EVIDENCE (app, key opened).
- 87 `_ktv_merge_related`: the "Counter with" + "Feature the ... combo" merge is OFF (`BRIEF_KTV_MERGE_LINEUPS = True` restores it). The trio key stands on its own again.
Not seen in a real run (needs parser_models for 83, then parser_brief).


## 2026-11-25 -- a banked game is not registered again once it has its normal label

Requested: "Banked game that has already been captured under its normal label shouldn't be registered again."
The 11/25 `parser_models` run stopped (`FramesNotReady`): `2026-11-07 GustavusAdolphus@Wash(StLouis): 24 of 394 tagged
plays have no frames`. The game sat in `inputs/uww_clip_frames.csv` TWICE (197 rows under "banked game 6af13923... (banked)"
from 11/22 + 197 under the normal "2026-11-07 Gustavus Adolphus ... vs Washington-St. Louis" label from 11/25), which broke
the frame-to-play matching. Data fix: the 197 banked rows were removed (backup `uww_clip_frames.csv.bak_20261125_dupgustavus`).
Code fix (46, just before the VISION_ONLY_GAME block): a banked source is dropped from the run when the same Synergy game id
(`games/<id>` or the url-encoded `games%2f<id>`) is already another page of this run or was captured earlier under a
non-banked label; prints `[bank] <label>: already captured under its normal label -- not registered again`. Not seen in a
real run yet. Still open: 158 duplicate (clip number 0) rows in uww_plays.csv for that game (counted nowhere, harmless).

**11/26 follow-up:** the next run stopped on `2026-11-06 GustavusAdolphus@TransylvaniaUni: 29 of 394 tagged plays have no frames` --
same duplicate, but under ONE label with TWO urls (Synergy boxscore page captured 11/23, editor-web page 11/25, same game id).
Removed the older 197 rows (backup `uww_clip_frames.csv.bak_20261126_dupurl`); no other game had 2+ urls. 46's guard now also
skips a page whose game id is already captured under a different url, and keeps one page per game id per run (`[frames] ...
not captured again`). Not seen in a real run yet.

## 2026-11-26 -- parser_models shows what it is doing during the long quiet steps

Requested: "I need the print statements in the parser_models that help me when it feels like this is stuck" (55c_play_review
ran 27 min with one line at the end). `00_parser_modes.py` models mode: `quiet_status` now also follows `[videos]`, `[clip cache]`,
`[film tagging]`, `Film Tagging:`, `[play review]`, `[disk]` (the updating "... 55c_play_review (N min): ..." line), and
`quiet_show` prints the clip-push milestones (`[videos] N new ...`, `pushing`, `i of n`, `push failed`) and `[clip cache]` as they
happen. 55c's push now announces each silent step: asking GitHub what it has, how many are new, adding files to the videos git
folder, clearing old clips. Everything also goes to the log as before. Not seen in a real run yet.

## 2026-11-26 -- "Our fit" only names players on our current roster

Requested: "Luke Bara is not even on our team any longer." The "Struggles against ... Our fit:" lines (87 `_our_fits`) read
`uww_defensive_roles`, which keeps every player who ever played for us, so Bara (gone) was named. `_our_fits` now keeps only
players on this season's live UW-Whitewater roster (`uww_live_rosters`, matched with `_xkey`; skipped if that roster has fewer
than 8 names). Checked against the real files: Madson, Rogers, Vann, Marino, Teague-Johnson (+ position-only Keyes, Johnson,
Aluyi, which `role_basis` already filters out) remain; Bara is gone. Same stale-roster risk exists anywhere else that reads
uww_defensive_roles / uww_offensive_roles for "our" players -- not audited yet. Not seen in a real run yet (needs parser_brief).

## 2026-11-26 -- "How to stop him": a collapsed block under each opponent player's Struggles list

Requested: "Let's do all 5 and then we can decide later which to keep ... include the types of players that were on the court when
he struggled most (ex. 4 guards 1 big)". 87 `_stop_him(name, side)` (before `_roster_player`; dict key `stop`, rendered right after
"Struggles against" in the table layout; CSS `details.stop-det`) -- one `<details>` "How to stop him" per player with a 1-3 sentence
summary and five parts, each shown only when it clears its floor (`BRIEF_STOP_MIN_POSS` = 5 possessions, `BRIEF_STOP_GAP_PPP` = 0.15
below his own PPP; coverage groups need 3):
1. How teams have guarded him -- PPP by coach-tagged defense / ball-screen coverage on his possessions (thin until defense is tagged).
2. Our players on the floor against him -- only from his games against us, current roster only (usually absent).
3. Where he is weaker / stronger -- play type, guarded/open, shot zone, drive hand, shot clock, half, parsed from `synergy_string`.
4. Who was on the floor when he struggled -- his team's own shape (3G-2W ...) from `personnel_grouping_type`, and the DEFENDERS' shape
   (G/W/B from listed positions) only when positions are on file for most of them. **Today they are not**: positions exist for
   about 118 players (our roster, scouted opponents, a few more), none of the other teams' defenders -- Barnette 0 of 67. The block
   says so instead of guessing. To get it: pull the rosters of every team on the scouted opponent's schedule (FastScout roster pages /
   `opponent_sites.json`) into `uww_opponent_rosters`; `_stop_positions()` already reads that table.
5. Late game -- shooting fouls drawn %, FT% and the late-foul call (`_foul_by`), clutch PPP.
PPP = points on the clips where he is the credited player / those clips (Non Possession, non-shooting fouls, Run Offense dropped).
Tested offline on the real CSVs (`~/wmtest/stop_t.py`): Barnette (67 Poss) and Trelenberg render; nothing printed when < 5 possessions.
Not seen in a real parser_brief run yet.

## 2026-11-26 -- "How he defends" in the Defense column of the roster cards

Requested: "I also want more information put into the Defensive side of the upcoming opponent's roster." 87 `_def_more(name, side)`
(dict key `def_more`, rendered under the clutch-defense list; floor `BRIEF_DEF_MIN_POSS` = 15 possessions on and 15 off):
per-40 steals / blocks / defensive rebounds / fouls from the box score (+ "Foul-prone: attack him" at 4.0+ fouls per 40 and 10+ mpg, or
"Disruptive" at 2.5+ steals+blocks per 40); then, from his team's DEFENSIVE possessions (possession_side Defense, defense_team = his team)
split on whether he is in `defense_lineup`: points allowed with him on vs off, what opponents shot / turned it over / fouled with him on,
the play types that scored most against them with him in (5+ Poss, 0.15 PPP above their average), and the defense they played
(coach tags first; model read, labelled, when tags are missing). It is the FIVE's result with him on the floor, not his own stat, and
the lines say so. Tested offline on Barnette (213 Poss on, 40 off). `uww_screen_defenders.csv` is empty, so who-guards-the-screen is
not used yet. Not seen in a real parser_brief run yet.

## 2026-11-26 -- "How to attack him" under "How he defends" (Defense column)

Requested: 'Also add a "How to attack him"'. 87 `_attack_him(name, side)` (dict key `attack`) turns the defensive evidence into actions and
names OUR current-roster players whose offensive role fits (`_atk_fit`, `_ATK_FIT`; roles from position alone are ignored): foul-prone
(4.0+ per 40, 10+ mpg) -> slashers / post / ball handlers; team defense worse with him on (15+ Poss each, 0.1 PPP) -> keep him in the
action; "Run at him" = play types that scored 0.15+ PPP above their average with him on (5+ Poss; rebounds / putbacks excluded);
a team that gives up threes with him on (45%+ of shots, 40%+ made, 15+ shots) -> shooters; few turnovers forced (< 12%) -> attack with
the dribble; and one line from his defensive role when it has film behind it (Anchor Big -> pull him out with pick-and-pop,
Mobile Big -> slip / short-roll, Point of Attack -> screens, Wing Stopper / Chaser -> down screens, Helper -> pull him off with
shooters). Same evidence floors as `_def_more`; nothing prints without evidence. Tested offline on Barnette, Schmitt, Pryzbilla (the last
has no qualifying evidence and prints nothing). Not seen in a real parser_brief run yet.

## 2026-11-26 -- "Our fit" has to be the right size and kind of defender

Corey (screenshot of Barnette, 6-1 G): "our 6-7 Forward should guard one of their 6-1 guards." The "Struggles against ... Our fit" names
(87 `_our_fits`) matched the defensive ROLE only, so Teague-Johnson (F, 6-5, "Wing Stopper") was named for a guard. `_our_fits(roles, him)` now
also requires: within 3 inches of his height; a guard only for a guard (a wing only if no more than 2 inches taller); a big never for a
guard and a guard never for a big. Heights / positions from the live and opponent rosters (`_fit_size`); if either is unknown the role
decides as before. The same size check is NOT yet applied to the "How to attack him" offensive fits (`_atk_fit`), where size matters less.
Not seen in a real run yet.

**Same day, requested ("it is doubtful that they would use Barnette to guard Teague-Johnson"):** the size / kind rule now also applies to the
"How to attack him" fits (`_atk_fit(kind, him)`): within 3 inches, guard-vs-big excluded, a wing no more than 2 inches taller than a guard.
Not seen in a real run yet.

**Same day (requested: "Allow for 3-4 inches if they have the same guard, wing or big"):** the height tolerance in `_our_fits` and
`_atk_fit` is 3 inches, or 4 when both players are the same kind (guard / wing / big). Not seen in a real run yet.

## 2026-11-26 -- "How to stop him" opens by default; "Plays like ..." on the roster cards

Requested: "How to Stop Him should be expanded by default on the player rosters" -> `<details class="stop-det" open>` (87).
Requested: "who this player is most similar to ... that we've already played ... added to the player roster information as well".
87 `_similar_of(name, side)` (dict key `similar`, drawn under the lead notes of each OPPONENT card, `.rd-sim`): reads
`uww_player_comparisons` (same table the app's player dialog "Comparable Player" box uses; the parser builds it per scouted opponent,
matched against teams we have already scouted / played), and prints who he plays like, that player's position / role / team / our game
date, the shared scouting tags, "same size / within N in.", a "weak match" warning when evidence coverage < 0.7, the match method, and
what that player did AGAINST US from `uww_pbp_box_score` (points, FG, games). The app already shows the match inside each player's
details dialog; it is not on the app's roster CARD itself (not changed). Tested offline: Dimler -> Jackson Flowers (Ripon), Quam ->
Aidyn Boone (Elmhurst), Barnette -> EJ Marshall (Elmhurst, bench -- the algorithm's pick, a thin match). Not seen in a real run yet.

**Same day (requested: "how we did against that comparable player during our games against them"):** the "Plays like ..." line now says
"How we did: we allowed him x.xx PPP on N possessions, a-of-b shooting, N turnovers forced, N shooting fouls", from OUR defensive possessions
in those games (side UWW, possession_side Defense, he is the credited player; 3+ possessions). With fewer than 3 it falls back to his box-score
"Against us" line. Offline: Flowers 0.22 PPP / 9, Boone 0.00 / 8, E.J. Marshall 1.25 / 4. Not seen in a real run yet.


## 2026-11-26 -- lineups vs the comparable player, and earlier games vs the upcoming opponent

**CONFIRMED CHANGE (requested:** "we would know what type of our lineups worked well and poorly against that comparable player, as well as what lineups previously worked against the upcoming opponent in previous games.") `87`:
`_stints_for(opp_team, on_floor)` reads `uww_lineup_stints.csv` from `APP_DATA_DIR`, `LAST_SEASON_DATA_DIR` and every `data_*` beside it; `_stint_lines` gives our best / worst five (3+ min, only players on our live roster) and net points per 40 by TYPE of five (5+ min).
* On each opponent player's "Plays like" block: our lineups in our games against the comparable player's team WITH him on the floor.
* Once, above the opponent's "Full roster" expander: "Earlier games vs <opponent>" (all seasons on file). Prints nothing when we have never played them (e.g. Gustavus).
* Fixed before shipping: the helper used an undefined `DATA_DIR`. Not yet seen in a real run.


## 2026-11-26 -- comparable player needs real stat similarity

**CONFIRMED CHANGE (requested:** "the stat-similarity requirement needs to be added.") `parser/player_comparison.py`: a candidate whose MEASURED `stat_similarity` is below `stat_sim_min` (default 0.25, `STAT_SIM_MIN` overrides, 0 = off) can't be a target's best match. Pairs with no stats at all (None) stay eligible, labelled by `comparison_method`. A target with no eligible candidate keeps its best overall match and a log line names him. Motive: Barnette (24.4 PTS) -> EJ Marshall (4.0 PTS, stat_sim 0.0). Takes effect on the next `parser_models` run; not seen in a real run.


## 2026-11-26 -- Carroll had a report but no STATS: fall back to the game against us

**Why Carroll was blank.** `75_back_fill_past_scouted_opponents_player.py` fills a past opponent's stats from games strictly BEFORE the date we played them. Carroll was our opener (11/7), so no earlier game exists, the run logged "no games before ..." and its 8 scouted players kept NaN stats. The scouting report itself was loaded (`has_scouting_report` True); its stats are last season's and are blanked parser-wide. With no stats, `stat_similarity` is None for every Carroll pair, so they were size / position / notes guesses (Dennis Estepp -> Barnette, 5.82).
**CONFIRMED CHANGE (requested:** "otherwise could you use a fall back for stats of how they did in the game against us.") When an opponent has no earlier game, 75 uses the game they played against us (`_pp_vs_us`); it prints "stats are from the one game they played against us ... 1 game" and the summary table gets a `basis` column. Only the OPENER opponent can hit this (Carroll); Ripon, Elmhurst and Hope already have earlier games. Known gap: names are matched exactly (case-folded), so "Greg Smith, Jr." (profile) vs "Greg Smith" (box score) stays blank. Not seen in a real run.


## 2026-11-26 (later) -- name match, "no comparable", and the last-season fallback

**CONFIRMED CHANGE (requested:** "Fix the name mismatch. Yes show no comparable unless you are able to do a 2nd fallback to players we played last year. Then re-run the comparison.")
* `75_back_fill...`: names match ignoring punctuation and Jr / Sr / II / III / IV ("Greg Smith, Jr." = "Greg Smith"); the "no PBP match" list uses the same key.
* `player_comparison.py`: a best match needs MEASURED stat similarity >= `stat_sim_min` (0.25). Order: this season's opponents, then last season's players (`last_season_dir` = LAST_SEASON_DATA_DIR/uww_player_profiles.csv; new `compared_season` column, `compared_opponent` stays the plain team name; tags only last season has get the rarest-tag weight without moving this season's weights); otherwise NO comparable is exported and the log lists the player. A target with no measurable pair anywhere (no stats at all) keeps the old best-overall guess, labelled by `comparison_method`. `32_` and `76_` pass the last-season folder.
* Offline re-run (current profiles + Carroll filled from the 11/7 game): 20 of 20 Gustavus players matched, none needed the last-season fallback, none came out "no comparable". Barnette -> Brendan Cargill (Hope, 17.2 PTS, stat similarity 0.303). Not seen in a real run. Watch: the app / brief read `compared_opponent` to find "how we did" against the comparable, which only knows this season, so a last-season comparable would show no results line.


## 2026-11-29 -- no links on the expander bars

**CONFIRMED CHANGE (requested:** "remove any of the clickable links within the expandable bars and only include them within the details section.") `87`: the footnote link (the "i-in-a-circle N") that rode on the "Full roster" bar and on both "Full tables" bars now sits as the first line INSIDE the expander (`.fn-in`). `_sb_collapse` also strips any footnote / `<a>` from a section header's bar when it wraps the section in an expander and puts them at the top of that section's details. The "All N keys" link was already inside its details. Not seen in a real run.


## 2026-11-29 -- Film Tagging: Press folded into Defense, "Ball screen coverage" in its spot

**CONFIRMED CHANGE (requested:** "combine the Press dropdown into the Defense dropdown ... make sure that it still works everywhere ... replace the Press spot with ball screen coverage.") `streamlit_app.py`, `_ft_field_widgets` + `_pr_payload` + the reload seed (`_ft_seed_from_saves`). **Nothing the parser reads changed**: the saved answers are still the separate `defense` and `press` (and `ball_screen_coverage`) answers.
* ONE "Defense" list = the defenses + the presses (the "None" press is gone from it; "--" / a defense means no press). The headline automatic answer is the model's press when it sees one, else its defense (its own defense guess stays pickable). A press choice is saved as the `press` answer and the `defense` answer is left out (the parser fills Man-to-Man, as it already did for a press); a defense choice is saved as `defense` and an automatic press is cleared. Typing an answer, "--", reloading a saved press, "Clear suggestions" and an untouched row all behave as before.
* The old Press slot is a "Ball screen coverage" list (field `ball_screen_coverage`). It is saved ONLY when the coach touched it AND no ball-screen row of the Actions table has its own coverage (the table wins); an automatic guess left alone is not saved (same rule as a coverage in a row with no action). A saved answer reloads into the list. 47 already turns a lone `ball_screen_coverage` answer into a "Ball Screen: <coverage>" entry in `coverage_detail`.
* NOT changed: the Previous Games Title check grid still has separate Defense and Press columns.
* Test: `~/wmtest/ftpress_t.py` (stubbed Streamlit; 16 checks covering both lists, press / defense / typed / clear / re-render / reload / the three coverage cases) all pass. Not seen in the live app: needs a commit and push of `streamlit_app.py`.


## 2026-11-30 -- the Plays card no longer headlines SLOB

**CONFIRMED BUG (requested:** "This card should have the same filters as the Play Call Summary and not allow SLOB to be a Play Call.") `87`, `_off_cards`. The "best play call" was picked from the unfiltered play-call rows, so out-of-bounds SLOB (7 uses, 1.29 PPP) won the PLAY CALLS card. The card's pool now drops rows whose situation is BLOB / SLOB (ATO or not) -- the Play call summary's own rule -- and any call named Blob / Slob, and the best call is chosen from the same pool as "Most used" (motion and inbounds already excluded). On the current data the best is now Cheetah (1.20 PPP on 5), not SLOB. Applies to both sides. Not seen in a real brief run yet.


## 2026-11-30 -- Film Tagging: a Situation dropdown under the Game picker

**CONFIRMED CHANGE (requested:** "have another dropdown for Situation so that they can tag only certain clips within the game ... only the Clutch moments or only the SLOB or BLOB clips.") `streamlit_app.py`: `_FT_SIT_ORDER`, `_ft_situation_tags(d)`, and the block under `d = pkgs[...]` in the Film Tagging tab.
* The batch's clips carry no situation, so each is looked up in `uww_play_calls.csv` (same date + game code, same clip number): the situation a coach already tagged; else Synergy's Transition / Offensive Rebound play type or the model's BLOB / SLOB guess; else Half court. Plus the clock situations from the play-by-play (known before any tagging): **Clutch moments** (last 5 min, margin <= 8, the project's own rule), Leading / Trailing by 10+. A clip can be in two (a clutch Transition clip).
* The list shows only options that have clips, with counts ("Clutch moments (28)"), and is hidden when there is only "All" to choose. Choosing one narrows `d["plays"]` before anything else is drawn, so the groups of 20, saved checks, Save, Fill-forward and Skip-clip all work on the narrowed list unchanged. Widget / store keys (`kp`, `_bk`, `_bid`, `_sfx`) carry the situation so an answer typed under one choice can't land on another's clip positions; saves are the same files as always (by clip_key), so a clip tagged in a filtered view shows as saved under All. "Skip this whole game" still counts and skips the whole game.
* LIMIT: BLOB / SLOB are only findable where a coach already tagged the situation (or the model guessed BLOB / SLOB): Synergy gives no out-of-bounds marker, so on an untagged game that choice has few or no clips. There is NO "Two for one" option -- nothing in the data identifies one yet.
* Test: `_ft_situation_tags` run against the real table for Hope@UWWhitewater (184 clips, all matched: Half court 153, Transition 20, Offensive rebound 11, Clutch 28, Trailing 1) and Franklin@Olivet (204: Leading by 10+ 69). The form itself not exercised in a live app. Backup: /tmp/streamlit_app.bak_before_situation_filter.py.

**CONFIRMED CHANGE (11/30, requested:** "Don't bring up clips until that selection is made. So do not default it to All Clips.") The Situation list starts on "-- choose a situation --"; nothing is drawn or fetched until a coach picks one, and "All" is now an explicit choice. A game with nothing but "All" to choose (no clock / situation split) skips the dropdown and opens straight away, as before.


## 2026-11-30 -- play-call videos from FastScout's Plays page (brief links to the app)

**CONFIRMED CHANGE (requested:** "I want to be able to view a small .mp4 video for each of the play calls. These play call videos are available here [fastscout.../plays/plays?league=NCAAB-III&season=26] and could be downloaded as part of one of the parser_models or parser_briefs notebooks." Asked how to show them: "Link to the app".)
* **What the page is** (looked at live in the built-in browser): our team's FastDraw playbook. Rows = season / team / series / play name; ~36 rows (2026-27 "Specials" + 2025-26 sets) have a ~5 s video, shown after clicking the row's thumbnail; its address is `fastdraw-api.fastmodelsports.com/v1/plays/<play id>/assets/<asset id>/video` (a `<video>` element; a page-context `fetch` of it is blocked by CORS, so the parser downloads through the Playwright context instead). **Our plays only** -- no video exists for an opponent's sets, so only OUR offense table gets links.
* **Parser: new section `55f_play_videos.py`** (+ a cell in parser_nb after 55e; registered in `_PM_MODEL` and the brief mode's run set; skipped in analysis runs). Uses the shared FastScout session (`run_in_fastscout_session`), lists the rows, clicks each row that has the video icon, reads the `<video>` address and saves `data/play_videos/<series+name key>_<season>.mp4`, plus `data/uww_play_videos.csv` (play_name, key, key2, series, season, file, bytes; newest season first). Skips files already there; a run within `PLAY_VIDEOS_RECHECK_HOURS` (24) of the last does nothing; `PLAY_VIDEOS_REFRESH`, `PLAY_VIDEOS_MAX` (test with a few), `RUN_PLAY_VIDEOS`, `PLAY_VIDEOS_URL`. Problems print `!!` and never stop the run. Out-of-bounds series (SLOB/BLOB/ELOB/ATO) get no plain-name key, so SLOB "Snap" is not taken for the play call "Snap".
* **Matching** uses the same key as the play diagrams (`_pd_key` / `_sb_pd_key`): play name, or "series + name". Checked against this season's tagged calls: Cheetah, Gold, Hawk, Hawkeye, Pistol, Secondary, Snap 30, Twins, Zona match; Motion / Flow / BLOB / SLOB and the opponent-style names have no video (expected).
* **Brief (87):** in the Play call summary, a small purple triangle (CSS-drawn, not a typed glyph) after a play call that has a video, and inside the opened row a link "watch this play's video in the app" -> `?page=analytics&playvideo=<file>`. Not on the bar itself (no links on expandable bars).
* **App:** `_pv_render()` at the top of Analytics > Play Diagrams: an expander "Play videos (N)" with a Play picker and `st.video`; the brief's link opens it with that play selected (`handle_brief_deeplink` pins the Play Diagrams tab and sets `pv_pick`). Videos sit in `data/play_videos` and go to GitHub with the rest of `data/` (the parser's data push).
* **NOT TESTED LIVE:** the shell cannot reach FastScout. The page structure and the video address were read in the browser; the click-through and the DOWNLOAD (Playwright `context.request.get` with the session's cookies, falling back to the bytes the page itself fetched) have not run. First run: `PLAY_VIDEOS_MAX = 3`, read the `[play videos]` lines in the log (`not saved -- ...` says whether it was a status, a content type or the click). File size also unknown: if the 36 clips are big, move them off `data/` (like the clip videos) before pushing.


## 2026-11-30 -- play videos: the downloader's click fixed (55f_play_videos.py)
First real run saved nothing past the first play: `tr.click()` from JavaScript is a synthetic click and makes FastScout's Plays page replace itself with a 404 (0 rows). `_pv_one` now tags the row, scrolls to it and clicks with Playwright's real mouse click, waits for the detail heading ("26-27 • 25-26 UWW • Specials • <name>") to end with the play's name before touching the thumbnail, reloads once if the list disappears, and removes its response listener each time. Still not seen in a real run: start with `PLAY_VIDEOS_MAX = 3` in parser_nb, then empty it. Check file sizes in the log; if large, host them like the clip videos instead of data/.


## 2026-11-30 -- merged keys no longer repeat themselves (87 `_ktv_merge_related`)
Requested after the Olivet brief printed "They secure only 61% of defensive boards" (the data-driven key) and, two bullets later, "Rebounding edge: they secure only 61% of opponents' misses" (the Game Plan line merged into it). The merge only dropped a line whose exact text was already there. It now also drops a line when at least half of its content words (4+ letters, filler removed) are already on the card, or when every number it quotes is already there. A different claim in the same topic stays (Olivet's "Teams have shot 60% on it" putback line shares 1 word of 6, so it is kept). Brief only; uww_ktv_keys.csv and the app keep every key. Not seen in a real run yet.


## 2026-11-30 -- "Go to our best play call" matches the offense section and says why it works against THIS opponent (83)
Requested: SLOB (a UWW key read "Go to our best play call: SLOB") can't be a play-call key -- same rule as the brief's PLAY CALLS card -- and the key should say why the call will work against the opponent; "note everything if you think the sample size is small."
- `_calls` in 83's play-call block now drops BLOB / SLOB / ELOB by situation ("(ATO)" stripped) and by name, for both our best call and their go-to / best calls. Their busiest inbounds set is still named in the go-to key's evidence (from `_calls_all`).
- The best-call key's reasoning/evidence now carry: the opponent's base defense (`uww_opp_defense`, non-sample rows only), how that play call has scored against that defense kind (zone / man) in our own clips, "no tagged ... against zone yet" when it has none, and their ball-screen coverage from `uww_ball_screen_coverage` (non-sample) or "none tagged yet". Anything under `_SMALL` = 15 possessions says "small sample: N possessions"; so does a call with under 15 uses.
- WATCH OUT: `uww_ball_screen_coverage.csv`, `uww_defense_by_situation.csv` (is_sample = True) are template rows, not Olivet's film (the defense-by-situation one claims 78% man-to-man while the 12 tagged possessions are 83% zone). Never use an `is_sample` row as evidence. `uww_screen_coverage_summary` "Defenses UWW faced" is OUR season against everyone, not the scouted team's coverage.
- Tested on the real tables (Olivet): best non-out-of-bounds call is Zona (10 uses); the reasoning reads "Olivet mostly plays 2-3 Zone ... we have no tagged Zona possessions against zone yet". Not seen in a real run.


## 2026-11-30 -- "What <opp> goes to most: Drive to the basket" is now "Don't allow <opp> to drive to the basket" (83 section I)
Requested: reword it, say which opponent player drives most, and which of our players gives up the most drive attempts. Only when the most-used look IS the drive to the basket (any other look keeps the old wording).
- Reasoning: their drive attempts and FG% (labeled small sample under 15), the player with the most drive attempts (+ the next two), then our side.
- Our side is NOT a defender count: the play-by-play has no defender, so it is opponents' drive attempts against us while each of our players (40+ minutes) was on the floor, per 40 minutes, against the team's own rate. When the top rate is under 115% of the team rate the key names NO player and says the gap is small (11/30 request); the numbers stay in the evidence. Olivet today: Nathan Richardson 24 of 102, Howard, Shenker; ours Lukenbill 20.0 / Grunewald 19.5 / Chestnut 18.7 per 40 vs team 18.0 (so: no one stands out).
- 87's merge `_side()` now treats "don't allow / do not allow" as a defense-side cue, so the new headline still merges with "Drive to the basket" keys on the right side and never with "Attack their weakest look: Drive to the basket". Not seen in a real run.


## 2026-11-30 -- the two action keys can be game planned
CONFIRMED CHANGE (requested: "This key to victory does not allow for coaches to game plan anything and doesn't really explain what Olivet does well."). 83 section A: "Take away their most efficient high-volume actions" and "Funnel them into their worst high-volume looks" now list, per action, FG% and attempts (small sample under 15), the top 3 shooters (small sample under 8 shots), shot mix (rim / three / mid), who feeds it most, and a plan (the section-30 call, or "don't help off it" for the funnel key). Built from `uww_opponent_prior_games_pbp` via `_act_detail` / `_act_key`; section 30's own rows are unchanged. Re-run parser_brief.

## 2026-11-30 -- the defense section is never an expander
CONFIRMED CHANGE (requested: "Olivet Defense should not be in a expandable section."). 87 `_sb_collapse`: a section titled ...DEFENSE with no headline cards (so it used to fall into the whole-section expander) now prints its header open with its body behind "Show the detail". With headline cards it already did this. Re-run parser_brief.

## 2026-12-01 -- "Crash the offensive glass"; putbacks are never a shot weakness
CONFIRMED CHANGE (requested: "I don't think it will ever matter how well a team shoots on putbacks ... a better key would be 'Crash the offensive glass'"). 83: the rebounding key is now "Crash the offensive glass" (no "fourth man from the perimeter" line), and the "Attack their weakest look" key drops "Putback off the offensive glass" before ranking (it used to keep it when the opponent was weak on the defensive glass, which printed "Teams have shot 60% on it ... hunt it"). If putbacks are the only tagged mechanic the key is skipped. Re-run parser_brief.

## 2026-12-01 -- best-play-call key: what has worked against their base defense
CONFIRMED CHANGE (requested: "You don't ever have to specifically say 'small sample' in either of the bullet points. Another bullet point would be what has been successful for us against the 2-3 zone"). 83 best-call key: "small sample" is gone from the reasoning (the evidence lines keep their counts); new sentence "against zone we have scored X PPP this season, best with <play calls> (n possessions)" from our own clips by `defense_faced` (inbounds sets excluded). Re-run parser_brief.

## 2026-12-01 -- "tagged possessions" wording replaced everywhere it is shown
CONFIRMED CHANGE (requested: "reword all of them to the same style"). Frequencies read "83% of the time, <team> <does X>"; samples read "(12 Poss)". 86: base defense is now "83% of the time, 2-3 Zone (12 Poss); also ...", pressure "Pressed 33% of the time (12 Poss)", the game-plan notes "N Poss". 83 and 87 read BOTH the new and the old format (`uww_opp_defense.csv` keeps the old text until parser_brief / parser_models rewrites it). 83 evidence "Us: 1.20 PPP (10 Poss)"; 87 tempo line "N% of the time, they shoot inside 10 seconds", lineup / what-to-play / meeting tables "N Poss". Method footnotes and the definition of "tagged" were left as written (they explain the term, they are not data).

## 2026-12-01 -- "Comparable opponents" card; the previous games moved into Team Comparison
CONFIRMED CHANGE (requested). 87: TEAM COMPARISON gets a 4th card, "Comparable opponents", from `uww_style_matchups.csv` (84): our record and scoring against the three teams most like the opponent, and the opponent's results against the three most like us. The RESULTS come from the two schedules, not from that file's `meetings` / `strip_text`, which are rebuilt from reconstructed box scores and disagree with the real scores (Hardin-Simmons showed "L 55-70"; Olivet won 89-74) -- and its FT-rate gaps read 0.0% for some teams, so `biggest_gaps` is not shown either. "Show the detail" now ends with the two comparable-opponent tables (match, alike in, differs in, result) and the opponent's previous games (record line, last five, every other game). The old RECENT RESULTS block under the opponent divider is gone from the normal brief and stays only in parser_analysis (no Team Comparison there; `_RS_MOVED` flag). Builders: `_recent_games_html`, `_cmp_opps`. Re-run parser_brief.

## 2026-12-01 -- CONFIRMED BUG: free throws missing from every scouted team's HOME-game play-by-play
Found by asking why the style-matchup / "Comparable opponents" data looked incomplete. In `uww_opponent_prior_games_box_score.csv` Olivet's three HOME games (11/6 Franklin, 11/7 Anderson, 11/28 Hardin-Simmons) had FTM = FTA = 0 and points 11-21 short of the real score (Olivet 66 against the real 87; Hardin-Simmons 55 against the real 74 -- the visiting team's free throws were gone too), while the two AWAY games matched exactly (62-71, 69-78).
Cause: a game whose play-by-play comes from the home team's own scorekeeper writes "<Player> Makes Free Throw" / "Misses Free Throw" with NO "(1 of 2)". `17_classify_each_raw_play_by_play_text_string.py` required it, so those lines (89 makes, 36 misses in the file) were `unclassified`. Every consumer of the box scores was affected: FT rate and the whole style profile (FT rate read 0.0% for those teams), the four factors, expected scoring, lineup +/- for opponents' home games, `uww_style_matchups`. Our OWN games were never affected (0 unclassified).
Fix: the "(n of m)" part is optional (17). `ft_num` / `ft_total` stay empty on those lines; the possession code (47, 41b, 86b) already treats an empty ft_num as the last free throw, so a two-shot trip can end a possession on its first shot in those games -- a known small distortion, only in possession counting.
Checked: the 25 unclassified "Makes Free Throw" lines in Franklin @ Olivet equal the real free-throw points (Olivet 11 + Franklin 14).
Still unclassified, left alone on purpose: 27 "<Team> Deadball Rebound" lines in the same home-game format (a team rebound with no offensive / defensive word, so it cannot be classed) and one "Misses 2PT Jump Shot" with no player.
To see it: run parser_models (core sections rerun because 17 changed), then parser_brief. Then re-check `uww_style_matchups.csv`: the `meetings` strings should now agree with the schedule, and the FT-rate gaps should no longer read 0.0%.

## 2026-12-01 -- free-throw trips numbered from the sequence; points checked against the final score
CONFIRMED CHANGE (requested: "do all of those and analyze the differences now for Olivet"). Follows the 17 fix above.
- 18 `ft_fill_trips` (called at the end of `build_pbp_events`): un-numbered free throws are grouped into trips -- same shooter,
  same team, consecutive lines, the clock moving at most `_FT_CLOCK_SLACK` = 3 s; subs, timeouts and team / deadball rebounds
  in between don't end a trip -- and get `ft_num` 1..n, `ft_total` n. Files that already write "(1 of 2)" are never touched.
  `ft_trip_note`: numbered / and-one (made basket by the shooter within 3 s before) / front end (one missed shot, no basket)
  / check (one MADE shot, no basket -- a line is probably missing). Exported in uww_opponent_prior_games_pbp.csv (80).
- 18 `pbp_points_check`, called per game in 26: prints "!! play-by-play points don't match the final score" when either
  team's rebuilt points differ from the schedule's final score.
Olivet, rebuilt from the five raw files with the new code:
- All 10 team totals equal the real final scores (before: the 3 home games were 11-21 points short per team).
- Trips: 56 two-shot trips and 13 and-ones in the 3 home games; no "check" left. Two edge cases found and handled: a basket
  logged a second before its foul (11/6, 4:23 / 4:22) and the clock running between two shots (11/7, 4:31 / 4:29).
- Olivet per-player FTM-FTA equals FastScout's official season line EXACTLY for all 8 players and the team (57-80) once the
  11/20 Saginaw Valley exhibition (D-II) is left out, which is what FastScout's "26-27 (D-III)" row does.
- Size of the old distortion: with ft_num empty every free throw ended a possession, so each two-shot trip added one phantom
  possession -- about 9 per team per home game, roughly 1 in 8 possessions, deflating PPP / ORB% / TOV% for those games.
Note for later: our pbp includes the D-II exhibition; FastScout's season stats do not. Decide whether exhibitions count.

## 2026-12-01 -- exhibitions are dropped from every schedule
CONFIRMED CHANGE (requested: "Exhibitions should not count anywhere."). 02 `build_team_schedule_from_html`: FastScout lists every
counting opponent with its record ("Franklin Grizzlies 3-3"); a non-D-III opponent has none, and FastScout's own season stats
leave those games out. Such rows are dropped before anything is built (prints "left out N exhibition game(s)"); the UPCOMING
row is never dropped (preseason briefs). Overrides: `EXHIBITION_GAMES` forces a game out, `COUNT_GAMES` forces one in
(entries "<opponent words> <Mon D>" or the opponent alone, in parser_nb). Tested on the saved schedule pages: Olivet loses
Saginaw Valley (11/20), Ripon loses Milwaukee (11/8), UW-Stout loses North Dakota St. EXH (11/23); Hope and the others lose
nothing. No Film Tagging batch or tagged clip exists for any of those games. Last season's archived tables (data_2025-26)
are not rebuilt by this.

## 2026-12-01 -- a section with only headline cards is never collapsed
CONFIRMED BUG (fixed; "Defense is still closed by default"). 87 `_sb_collapse`: OLIVET DEFENSE had its cards and nothing else, so the "cards + Show the detail" branch (which needed 2+ chunks) was skipped and the whole section went into a closed expander. Now any section with headline cards prints header + cards open, and adds "Show the detail" only when there is more under them. Applies to every section with cards, not only defense.

## 2026-12-01 -- three-level brief (BRIEF_LAYOUT), plus the fixes from the Olivet review
CONFIRMED CHANGE (requested: "build all of the things you recommended ... I want to be able to go back to the old version").
**Going back:** `BRIEF_LAYOUT = "classic"` in parser_brief's first cell (passed through run_parser options; 00 `_pm_apply_options`) restores the old layout; the error fixes below stay in both.
Full undo: the 83 / 87 / 87b files from before today are in `parser/Claude outputs/_before_levels_20261201/`.
Layout (87, all behind `_LV`):
- Keys: each group card = lead key + one sentence; "Details" = the rest of its reasoning and the group's other keys;
  "How we got this" = each key's evidence, score, source and app link.
- Team Comparison: one sentence ("<factor> decides it (PPG): ... <player> is the one to take away"); the four cards and
  tables are in the detail.
- Starter strip: one read per starter. Their lineup cards + tables go behind "Their lineups".
- Opponent DEFENSE keeps its first card at level 1; opponent OFFENSE keeps Actions / What they're good at / What they
  struggle with; the other cards move to the top of the detail (`_lv_split`, `_lv_cards`).
- Section footnotes (the ⓘN links) become a "How we got this" block with the note's own text (`_lv_fn`).
- Everything from the UW-WHITEWATER divider to the footer is one closed "UW-Whitewater" bar.
Test build on a copy of data/ (Olivet): ~400 words visible vs ~2,700 classic; 87b check 0 problems.
Previews: `parser/Claude outputs/preview_Olivet_NEW_levels.html` and `preview_Olivet_OLD_classic.html`.
Fixes (both layouts):
- 83: no "small sample" in any key's reasoning (the drive key, efficient-actions key, and the < 3 games note -- that
  note now goes to the evidence as "Built on N games of data"). "Olivet Comets's" -> `_ktv_nm` ("Olivet's").
  Counter-lineup key needs our five to have KTV_COUNTER_MIN_LINEUP_MINUTES (8) against comparable units (was 2:
  "+96.0 per 40"; now "+14.1" for a different five) and KTV_COUNTER_MIN_MINUTES (20) in all. Best-play-call key: when
  our best call has never been run against their base defense, the key is "Attack the <defense> with <call that has
  worked against it>" ("Attack the 2-3 Zone with Flow").
- 87: lineup cards no longer print Min/G twice; "What we're good at / struggle with" need BRIEF_GOOD_AT_MIN_USES (5)
  uses (RAM SCREEN on 2 was a headline) and no longer call the BEST defense family "hurt most against"; "Pressure
  moves our/their turnover rate"; a play call seen once is not "Most used" ("None repeated yet"); "1 time" plural;
  tempo card says "in transition on tagged film" (the keys use every shot); "nan" in the play-call clip tables.
- 87b: keys check reads the grouped KTV cards; roster check accepts the starters strip (both were false alarms).

## 2026-12-01 -- classic layout kept
Corey compared the two and chose the classic layout. `BRIEF_LAYOUT = "classic"` in parser_brief's first cell (he set it),
and 87's default is "classic" too (parser_analysis and any run without the option). The "levels" code stays, unused. The
error fixes from the Olivet review apply to the classic brief.

## 2026-12-01 -- keys show our own record, not advice (rule A9)
CONFIRMED CHANGE (requested). 83:
- "Crash the offensive glass": their DREB% then `_ktv_glass_lines` from our own play-by-play: our OREB% this season,
  by shot type, best / lowest five (12+ misses), by play call (6+ misses), our top offensive rebounders. "Finish every
  defensive possession with a box-out": their OREB% and top crasher, then the same lines for OUR defensive glass.
  `rebound_pairs(..., extra=(...))` now carries fields of the miss (uww_lineup, play_call, player); default unchanged.
- Efficient / funnel action keys: no "Plan:" and no "so we..." lead; each action now ends with how opponents have
  shot on that action AGAINST US this season (`_act_vs_us`, 5+ attempts).
- Turnover-actions key: reasoning = the numbers (section 30's advice sentence is no longer used).
- Removed: "-- hunt it", "take away the X and make someone else beat us" (now "It has scored X PPP against their Y
  overall"), "get them on the floor together" (now the trio's on/off number).
- CONFIRMED BUG (fixed): `_reb_shot_kind` compared shot_type to "3" as text; the CSV gives 3.0, so every missed three
  was counted as a two-point jumper in all rebounding numbers (keys, 86 game plan, rebound tables).

## 2026-12-01 -- data keys ranked by the matchup, not the opponent's number alone (rule A10)
CONFIRMED CHANGE (requested). 83: helpers `_ktv_clip`, `_ktv_chain_type`, `_ktv_vs_us` (opponents' shots / turnovers
AGAINST US by Synergy play type, cached), `_KTV_MATCHUP_GAP` = 5.
- Crash the offensive glass: impact = (their offensive boards allowed - ours normally) / 20; reasoning opens "Teams get
  back 37% of their misses against Olivet; we get back 36% of ours against everyone -- about the same". Olivet: 75 -> 51.1.
  Box-out key: same against what teams usually get against us.
- Take away / funnel actions: impact from their gap on each action AND how we defend that action vs our normal; each
  action says "Against us this season: X% on N attempts (we allow Y% on all shots)".
- Pressure the turnover actions: their TO rate vs their norm + our forced TO rate on that action vs our norm.
- Attack their weakest look: their defense on it vs their defense overall + how we shoot it vs our normal (Olivet cuts:
  48% vs 36%; we shoot 64% vs 41% -> top key, 90).
- What they go to most / drive key: their FG% on it vs their overall + what we allow on it vs what we allow overall.
- Left as they were (already relative to a baseline): best play call / zone call (vs our own PPP), feature our best
  look, lineup and trio keys (net ratings), go-to play call (volume). Staff keys untouched.
- 87 bottom-line "Rebounding:" sentence: only with a 5+ point gap, and no "our misses are live balls".
Note: the KTV group cards show the top keys of each group whatever their score, so a low key can still sit last on its card.

## 2026-12-01 -- matchup keys (83 section L)
CONFIRMED CHANGE (requested: "Build all 7 of these keys and any additional ones that could show up higher after tagging more
film or for another opponent. I will work on grouping these after there are lot of them built out."). New block "L. Matchup
keys" before `rebound_summary` in 83, helper `_ktv_mu_add` (impact = 0.15 + (their gap + our gap) / 40, confidence = n / 30;
a key is written only when their side favours it and the two together do). Tagged film is THIS SEASON only (from Aug 1 of
SEASON). Floors: `_KTV_MU_MIN_CLIPS` = 5 tagged possessions, `_KTV_MU_MIN_GAMES` = 2 box-score games. For a situation key, our
side below its floor is shown but counts 0 in the score.
Keys (each works for any opponent; which appear depends on the data):
- Situations, both ends: "Get a good look out of our timeouts" / "Be ready for their after-timeout plays"; "Score out of
  baseline (sideline) inbounds" / "Defend their baseline (sideline) inbounds plays"; "Push the ball in transition".
- Shot clock: "Get a shot up early in the shot clock" / "Keep them out of early offense"; "Get a shot up before late in the
  shot clock" / "Defend the end of the shot clock".
- Press: "Pressure them full court" / "Handle their press".
- Box scores: "Slow the game down" (pace gap + our transition defense on film); "Get the ball inside before shooting threes
  [against the zone]" or "Let it fly from three" (points per two vs per three, us and teams vs them); "Get to the free-throw
  line" / "Keep them off the free-throw line"; "Force turnovers" / "Take care of the ball"; "Close out on <shooters> at the
  three-point line" (10+ 3PA, 8+ points over their team).
- Late game: "Late in games: foul X; don't foul Y" (uww_late_game_foul_list); "End of halves: attack X" (two-for-one table,
  only players who foul more than their rotation).
Olivet test (copy of data/): Slow the game down 80.1, Close out on Richardson and Schipper 79.0, Get the ball inside ... zone
76.5, Be ready for their after-timeout plays 73.0, Defend the end of the shot clock 71.1, Get a shot up before late 65.1,
Late-game fouling 64.6, Get a shot up early 64.1, Keep them off the line 58.8, End of halves 49.2. Not built for Olivet (their
side doesn't favour it): baseline / sideline inbounds offense (Olivet allows 0.67 PPP on 6 BLOB, under their 0.71), the press
keys (we have not pressed on tagged film this season), free throws / turnovers on offense.
Not grouped yet -- Corey will group them once many are built. Expect overlap with older keys (transition is also in "Take away
their most efficient high-volume actions"; the three-point and inside keys touch "Shot quality" in Team Comparison).

## 2026-12-01 -- keys grouped (topics shared by 83 and 87)
CONFIRMED CHANGE (requested: "You do your best at grouping them"). One topic table in two places -- 87 `_ktv_merge_related._topic`
(folds a group into its best key, "Also covers") and 83 `ktv_topic` (one key per topic on the brief, now topic|side so an
offense key and a defense key on the same subject never knock each other off): paint, rebounding, free-throws (no longer
inside rebounding), zone (attacking their zone, inside vs three), perimeter (close outs), shot-clock, timeouts, tempo
(pace / transition), inbounds, their-actions (efficient + funnel), their-lineups, pressure (turnovers, press). Side cues for
the new headlines added to 87 `_side`; offense and defense keys still never merge.
A folded line with no number in it ("Monitor three-point shooting", "Scoring/pace context") stays in "Also covers" but is no
longer added to the lead key's reasoning (rule A9).
Olivet test: 8 keys folded, 21 left. Cards -- Offense: Attack their weakest look (cuts) 90; Get the ball inside before
shooting threes against the zone 84 (+ Attack the 2-3 Zone with Flow, Opponent strength: Active 2-3 Zone Defense); Get a shot
up before late in the shot clock 69 (+ early). Defense: Slow the game down 88 (+ Opponent strength: TRANSITION); Close out on
Richardson and Schipper 83; Take away their go-to play call 78. Personnel: Attack the Hardy / Richardson / Kretschman combo 77
(+ the worst five); Counter with ... 71; Late-game fouling 65.

## 2026-12-01 -- small samples pulled toward normal before scoring (rule A11)
CONFIRMED CHANGE (requested). 83 `_ktv_shr(v, n, base)` = (v*n + base*15)/(n+15), defined before section A. Used by every
matchup key (situations, shot clock, press, transition in "Slow the game down", close-out shooters and late-game FT% with
20 attempts), "Attack their weakest look", "What they go to most / drive", and the efficient / funnel actions' against-us
numbers. Olivet: after-timeout 73 -> 54.9 (off the brief), close out 79 -> 67, cuts 90 -> 75.5, end of shot clock 71 -> 65,
late-game fouling 65 -> 54.7. Brief (classic) builds, 87b no problems.

## 2026-12-01 (evening) -- the small-sample pull reversed (rule A11 rewritten)
Corey: "NO. 1.60 PPP on 10 possessions against their 0.80 average is a HUGE gap and needs to be HIGHER". The question before
("Do you really think this should be valued where it is?") meant TOO LOW; I misread it as too high. Reverted: `_KTV_MU_SHRINK`
0 (KTV_MU_SHRINK in parser_nb to turn it back on), the close-out and late-foul gaps raw again. Added: situation keys full
confidence at 10 possessions (`_KTV_MU_SITUATION_FULL`, `full_n` in `_ktv_mu_add`), and "be ready", "late in games", "end of
halves", "let it fly", "score", "handle", "don't allow" as instruction words. Olivet: after-timeout plays 90 (tied first),
close out 79, late-game fouling 71.6, drive key 74.9. Lesson: when Corey asks "should this be valued where it is?", ask which
way before changing anything.

## 2026-12-02 -- offensive keys name the calls / actions / players that work best (rule A12)
CONFIRMED CHANGE (requested). 83 helpers before section A: `_ktv_our_clips` (our offense, this season, cached),
`_ktv_best_within`, `_ktv_best_shots`. Added to: Attack their weakest look (our shots on that look), Attack the <defense>
with <call> (our clips against that defense), every offensive situation key (after timeouts, inbounds, transition), both
offensive shot-clock keys (early: what scores best early; late: what scores best BEFORE the late clock), Handle their
press, Get the ball inside (our best two-point shooters, 15+ attempts, 5+ points over the team; plus our clips against a
zone), Get to the free-throw line (who draws the most, per 100 shots), Take care of the ball (calls / players with the
fewest turnovers, 8+ possessions). Crash the offensive glass already had lineups / play calls / rebounders.
Known: our play_call column keeps Synergy-style titles ("Motion - Zoom", "Motion-ds-rhino"), so a raw title can appear.

## 2026-12-02 -- coach-noted credit on the key score
CONFIRMED CHANGE (requested: "We need to add additional credit to the score when it is noted in the coach's team strength or
keys to victory"). 83: new column `staff_bonus` (in _KTV_COLS and ktv_priority, score capped at 100). A computed key whose
ktv_topic (ignoring side) matches a staff item's topic gets KTV_STAFF_MATCH_BONUS (10) per kind of staff item that names it
-- Team Strengths, Keys to Victory (Coach Notes count as Keys to Victory) -- and its evidence gains "Noted by the coaches:
...". New topic "ball-movement" (ball movement / unselfish / passing / assists) so a future passing key can match the staff's
strength. 87 "Why" line names it: "noted by the coaches +10". Olivet: Slow the game down 80.1 -> 90.1 (TRANSITION!!!), Get
the ball inside ... zone 76.5 -> 86.5 and Attack the 2-3 Zone with Flow 55.5 -> 65.5 (Active 2-3 Zone Defense). This sits on
top of the brief's merge bonus (+4 per key folded in), so a strength folded into its data key counts twice, on purpose.
Olivet's report has no staff Keys to Victory yet (empty on FastScout), so only Team Strengths matched.

## 2026-12-02 -- Comparable opponents card: one team each way, and why
CONFIRMED CHANGE (requested: "Change this card to just the closest resembled opponents that we and Olivet have played and the
reasons why"). 84 `_sm_card_fields` also stores `closest_features` (the three stats where the two teams are closest, both
numbers) in uww_style_matchups.csv. 87 `_cmp_opps`: the card is the closest team to them that WE played (with our result) and
the closest team to us that THEY played (with their result), each with "Why:" lines as "Points per 100: Gustavus Adolphus
106.7, Olivet 105.2". The record / averages / the other matches stay in the detail tables. `_sb_strip_mascot` now drops a
two-word mascot whose first word is a colour or adjective (`_SB_MASCOT_FIRST_WORDS`: "Golden Gusties" -> Gustavus Adolphus).
84 runs in parser_brief, so one parser_brief run fills the new column.

## 2026-12-02 -- comparable-opponent rows expand to every category
CONFIRMED CHANGE (requested: "Allow these to be expanded to show the details of each of the categories"). 84 writes
`features_json` on each uww_style_matchups row (category closeness + every scored stat with both teams' numbers). 87 `_tbl`
in `_cmp_opps`: each team is an expandable pcs-r row (class pcs-cmp); opening it lists the categories closest first, tagged
"alike" / "differs most", each with a small Stat | <team> | <opponent or Us> table. A category with no data (Personnel, when
heights / scouting shares are missing) is left out. 84 runs in parser_brief, so one parser_brief run fills it.

## 2026-12-02 -- share-of-threes shown only when it differs (rule A13)
"Get the ball inside before shooting threes": the "(N% of their / our shots are threes)" parentheticals print only when the
two shares differ by 5+ points. Olivet: 40% vs 42% -> left out.

## 2026-12-02 -- wording: gap-first comparisons, premise first (rules D5, D6)
CONFIRMED CHANGE (requested). 83: `_ktv_best_within` / `_ktv_best_shots` now write one sentence per name, best first, at most
4 / 3 ("<name> scores N PPP more (v) than our average <situation>", "<name> shoots N% better (v%) than our average on it");
our Synergy titles print as "Motion (Zoom)" / "Motion (ds, rhino)". Inside-the-arc, free-throw and turnover lines use the
same pattern. The zone version of "Get the ball inside..." opens with "<opp> plays <defense> N% of the time on defense", plus
"and they are very active (scouting report: ...)" when a Team Strength names their zone (any strength naming a zone is
quoted; "very active" only when it says active). 87: reasoning splits into bullets before a sentence that starts with a
number too, and a folded key's sentences are checked one by one against the lead's (60% word overlap) so a repeated fact
("92% of the time, Olivet plays 2-3 Zone") is dropped.

## 2026-12-02 -- generalized the premise and the staff-strength wording (rule 0)
CONFIRMED CHANGE (requested: "make sure that you are generalizing ... instead of hard coding them"). 83, before section A:
`_ktv_base_defense()` / `_ktv_base_def_sentence()` ("<opp> plays <defense> N% of the time on defense", either stored text
format, any defense) used by every key that rests on their defense (the inside key -- now " against the zone" OR " against
man-to-man" from `_ktv_def_family()` -- and "Attack the <defense> with <call>"), replacing two different wordings and a
zone-only check. `_ktv_strength_clause(strength, first_sentence, topic_words, whole)` folds ANY matched Team Strength into ANY
matched key's first sentence: one describing word left after removing the topic's own words (`_KTV_TOPIC_WORDS`) and filler
-> "and they are <word>" ("very" when the staff note has "!"); otherwise "and the coaches list <strength> as a strength";
nothing when the key already says it; its own sentence when the first sentence also talks about us. The old zone+"active"
special case is gone. Tested on six strengths (Olivet's two and four made up: Aggressive Man-to-Man Pressure!!, Offensive
Rebounding, 1-3-1 Zone, Deep physical rotation). Olivet now reads "...92% of the time on defense and they are active" (no
"very": the staff note "Active 2-3 Zone Defense" has no emphasis) and "Slow the game down" gains "The coaches list
transition as a strength."


## 2026-12-02 -- Play Call Subcategory (Film Tagging + play_call_remap.csv)

Requested: "I want to add a Play Call Subcategory option to our play calls and film tagging. Here is how I want our stuff
grouped" (a table: Current Play Call -> Situation / Formation / Play Call / Play Call Subcategory / Actions).
- **Column** `play_call_sub` in uww_play_calls.csv (in PLAY_CALL_COLS). The detail level carries it:
  `play_call_detail` = "<Play Call> <Subcategory>" ("Twins Left", "Ram 15"), so play-call tables keep "Twins" together and
  the detail tables split it.
- **Film Tagging**: a "Play call subcategory" field right after Play call (`_TR_FIELDS` in 55c and 55b). Its answer list is
  every subcategory in use. Open batches get the field added by `_tag_refresh_people` (saves are keyed by field NAME, so
  nothing saved changes meaning). 47 `_pl_apply_app_tags` writes the answer to `play_call_sub`.
- **play_call_remap.csv** gained optional columns `Play Call Subcategory` and `Actions` (comma-separated, put into our
  action vocabulary: "Downscreen Action" = Down Screen, "Reject Screen" = Reject, "Ballscreen" = Ball Screen; added to
  play_actions, the first becomes the Main action when the clip has none) and uses `Team`. Rows with a Team apply before the
  all-teams rows; a team matches on its longest word ("UW-Whitewater" finds "Wisconsin-(Whitewater) Warhawks"). A
  subcategory a coach picked in Film Tagging is never overwritten by the file.
- Corey's 37 rows are in with Team = UW-Whitewater. Choices made for him (tell him / he can edit the file):
  "Snap 30" / "Snap 10" -> Snap + 30 / 10 (same pattern as his "Ram 15" and "53 Ram"); "RAM SCREEN" keeps Formation "Ram"
  as he wrote it; his blank "Ripon Motion #" row was left out. Calls in our film not in his table are unchanged: Panther,
  5 Out (and 5 Out Down Screen / DHO / Flare / Ball Screen / Zoom / Curl), Secondary, Set, P2, P4, 23, DHO,
  Motion-DS-Cobra-Punch, the BLOB / SLOB calls.


**Play call summary rows (12/2, requested: "I need the subcategories to be available in here. And instead of a 'By Game'
breakdown of each play call, maybe there should be a table that breaks down subcategory, result, player, etc.").** 87
`_pcs_body` (every Play call / BLOB-SLOB row in both offense sections) now opens to ONE breakdown table -- by subcategory
(only when the call has any), by player who finished it, by main action, by result -- with Poss, PPP and the purple play icon
that opens exactly those plays in Synergy. Groups with only non-possessions are shown under By result only. The old per-game
tables are gone; every single play (all games in one table, with a Subcategory column) is behind a closed "Every play (N)".
Player names use the lineup spelling ("McEwen", not "Mcewen").

## 2026-12-03 -- Film Tagging speed (review + items 1-4)

Measured on the live app 12/3 (app awake): open app 15 s; Analytics 20.5 s; pick a Film Tagging game 18 s; pick a situation
20 s to clip 1 (29 s to finish). Cause: Analytics drew all eight tabs on every rerun, so every pick paid for all of them.
Corey: "Let's do 1-4". All in streamlit_app.py (backup: parser/Claude outputs/streamlit_app_before_speed_20261203.py):
1. **Film Tagging is a fragment** (`render_film_tagging` -> `st.fragment(_ft_page)`; its reruns go through `_ft_rerun`,
   scope="fragment"). A pick or a save reruns only Film Tagging.
2. **Analytics draws only the open page**: `st.segmented_control` (radio fallback) replaces `st.tabs`. `_analytics_open_tab`
   still selects a page (now popped once, the choice then stays); `?atab=film` (or previous/team/players/video/numbers/court/
   diagrams) opens a page from the address.
3. **The game and situation live in the address**: `?page=analytics&atab=film&ftg=<batch slug>&fts=<situation>`, so a
   refresh / bookmark lands back on them. The situation still never defaults to All (Corey's 11/30 request).
   `handle_brief_deeplink` returns early for these (they are not brief links).
4. **Clip 1 first**: only clip 1 is fetched before drawing; clips 2-20 download in the background (8 at a time,
   `_CLIP_PENDING` tracks them) and `_ft_clip_ready` draws each as its file lands. The one-clip-at-a-time script now runs
   BEFORE the form and keeps hiding non-current clips for 3 minutes as they arrive.
Not yet seen running: re-measure after the push.

**Saved clips leave Film Tagging at once (12/3, requested: "Yes, let's hide saved clips right away").** A batch keeps every
clip it was built with until the parser rebuilds it, so saved clips used to come round again (Franklin@Olivet: 138 of 204
saved, still listed as "tag 204"). Now `_ft_page` drops saved and skipped clips from the batch before anything is drawn
(not for REOPEN "fix" batches), the list reads "tag 66 of 204 play(s) left", and the Game list's values are batch slugs
(a label that changes on every save would reset the pick). Every key on the page carries the hidden count (`_hsfx` in kp,
the group-of-20 key, the clip script's id; `_ft_seed_from_saves` seeds per view), so when a save hides more clips and the
list shortens, nothing typed for one clip can land on another -- the page starts fresh on what is left.

**"<press> into <defense>" is two tags (12/3, requested: "It is breaking apart currently '2-2-1 Press Into 2-3 Zone' and
'2-3 Zone'. The first part of that is the press that the team ran and the second part is the half-court defense").** 47
`_pl_split_press_into` (end of `_pl_decode_all`, so before the faced/played split, the play-by-play attach and every table)
turns a defense tagged "2-2-1 Press Into 2-3" / "2-2-1 into 2-3" / "2-2-1 Press Into Man" / "Diamond into 2-3" (also "->")
into defense_type = the half-court defense in the data's own spelling ("2-3" -> "2-3 Zone", "Man" -> "Man-to-Man") and
defense_press = True with defense_press_formation = the press ("2-2-1 Press"; " Press" is added when the words don't say
press / trap / run & jump; a press formation already tagged wins). The words as tagged stay in `defense_as_tagged`
(PLAY_CALL_COLS). Olivet on the 12/2 data: 43 clips moved from "2-2-1 Press Into 2-3" to 2-3 Zone + 2-2-1 Press.

**Keys rebuilt right before the brief (12/3 bug: the Base Defense card said 99% after the press-into fix, a key still said
84%).** 83 runs before 86 / 86b, which write uww_opp_defense, uww_ball_screen_coverage, uww_late_game_foul_list and
uww_two_for_one_attack -- so keys built from those always used the PREVIOUS run's tables. 87 now re-runs 83 first
(`KTV_REBUILD_BEFORE_BRIEF`, default True). Rule for new keys: a table 83 reads must be written before 87, and if it is
written after 83 this rebuild is what keeps the key current.

**Film Tagging save speed (12/3; measured on the live app: save -> next 20 ready in 13.9 s; Corey: "Yes, do all of those").**
streamlit_app.py (backup parser/Claude outputs/streamlit_app_before_savespeed_20261203.py):
1. A save goes into `_PR_JUST_SAVED` (in memory, every session) instead of clearing the saves list and fetching it again;
   `_pr_save_docs` merges it until the branch listing (2-minute cache) has the file. The deployed save files are read once
   per set of files (`_pr_local_save_docs`, keyed by names/times/sizes), not three times a page.
2. `load_table` caches a CSV until the FILE changes (path + mtime + size, `_load_table_file`) instead of 60 seconds -- the
   28 MB uww_play_calls was re-parsed on almost every save.
3. Film Tagging's save (`_pr_commit(..., background=True)`) counts at once and the GitHub write finishes on a thread
   (`_pr_bg_save`, cfg passed in -- no Streamlit calls off the page thread). A failure takes the save back out (its clips
   return) and `_ft_bg_failures` shows it at the top of Film Tagging with Try again / Download. Other saves (Player Number
   Tracking, Title checks) still save in the foreground.
4. Wording: "Next 20 below" (FT_SAVE_EVERY); the hidden line says saved-with-nothing clips are "nothing to tag".
Not seen running yet -- re-time after the push (12/3 baseline above).


## 2026-12-03 (evening) -- live save re-test, and a picker bug that lost the second block's save

Re-timed on the live app after Corey pushed the save-speed changes (Franklin@Olivet, blank test saves approved by Corey):
reload -> game list 3.6 s; pick game 1.0 s; pick All -> first clips playable ~5 s, all 20 at 6.7 s; each Next 15-50 ms.
Save on clip 20: run starts 1.4 s, "Saved clips 1-20" at 4.2 s (was 5.6), next block drawn 8.6-13.3 s, playable 14.6 s,
idle 15.2 s (was 13.9 / 15.1). The next-block wait did not shrink IN THIS TEST because the 20 clips were clicked through in
~8 s, before the background download of the next block could finish; a coach spending minutes on a block gets them pre-loaded.

**CONFIRMED BUG (introduced 12/3 with "tag X of Y left", fixed the same evening).** The second test (a block saved after
waiting 80 s) went back to "choose a game" and did NOT save (still 9 saves; nothing reached the saves branch). Cause: the
Game picker's TEXT changed after a save ("tag 46 of 66 left" -> "tag 26 of 66 left"), and the Situation picker's text
carried counts ("Half court (12)") that also change with every save now that saved clips are hidden. Streamlit matches a
picker's kept value against the options as shown, so the first click after a save found no match, reset the picker and
dropped that click -- for a coach, the second block's Save button lost the whole block's answers. Making the list's values
slugs (12/3) was not enough. Fix in streamlit_app.py: the Game picker shows only "<game> -- tag / check Titles / fix saved
plays"; the count left is a caption under it; the Situation picker shows plain names with "Clips left: ..." as a caption.
RULE: a selectbox's displayed text must not change between reruns while it holds a value -- put changing numbers in a caption.
Backup: parser/Claude outputs/streamlit_app_before_stablelabels_20261203.py. Not seen live yet -- needs a push.


## 2026-12-03 (night) -- Film Tagging: save in the button's callback (#1) and clips straight from GitHub (#2)

Requested: "Let's try #1 and #2 and I'll have the coaches try it out." streamlit_app.py only.
* **#2 clips from GitHub.** The repo is public, so `_ft_direct_url(path)` gives
  `https://raw.githubusercontent.com/<repo>/<videos branch>/<data path>?v=<blob sha>` and `_ft_video_html` draws a plain
  `<video preload="auto">` (st.markdown, unsafe HTML). The browser loads the clip itself (measured 0.9 s for a 1.3 MB clip);
  the app no longer downloads, reads or holds Film Tagging videos, and skips `_clip_here` / `_ft_prefetch_next` for them.
  `_vid_remote_list` now returns {path: sha} (the `?v=` keeps GitHub's 5-minute cache from serving a rebuilt clip stale).
  `_gh_repo_public` (cached 1 h) must say public. Falls back to the old download + st.video when the repo is private, the
  clip isn't on the branch, or `FT_DIRECT_VIDEO = False`. The page script sets the starting speed from `data-ftrate`.
* **#1 save in the callback.** The Save button has `on_click=_ft_save_cb`: Streamlit runs it BEFORE drawing, so one refresh
  shows "Saved" and the next 20 (it used to draw the old block again, save, then refresh a second time). The form's answers
  are read by the same `_ft_field_widgets` / `_ft_actions_editor` (new `ui=` argument) with `_FT_HEADLESS` in place of `st`:
  each widget returns st.session_state's submitted value exactly as the page would; tables get their edited / added rows
  applied. Works on a COPY of the store, kept only once the background save is started. Anything it can't be sure of
  (a deleted table row -> `_FtUnsure`, no GitHub secrets, any exception -> `st.session_state["_ft_cb_err"]`) changes
  nothing and the old in-page save runs. `_ft_cb_done = <block id>` stops the page saving the same block twice.
* Offline check (~/ftt/run.py on the Mac VM: the app exec'd against a stub streamlit, real Franklin batch): with no edits
  the headless pass stores exactly what the page pass does; a picked option, a typed answer and an added Actions row all
  reach the store and the payload; a deleted row makes it stand down.
* NOT seen live yet: needs a push. Check that the <video> survives st.markdown, the save, and the next 20 timing.
Backup: parser/Claude outputs/streamlit_app_before_savecb_directvideo_20261203.py.
* LIVE CHECK after the push (12/3 20:02, Franklin@Olivet, a blank test block -- Corey approved): clips load from
  raw.githubusercontent.com and play; reload straight onto the game + All -> clip 1 playable at 3.7 s (was ~15 s), all 20 at
  8.4 s. Save on clip 20: "Saved clips 1-20" 0.57 s after the click (was 4.2-5.6 s), next block (6 clips left) drawn by
  2.5 s, first clip playable 2.6 s, all at 4.5 s (was 14.6 / 15.2 s for 20). The save reached the saves branch (02:02:45Z,
  10 saves). After the save, changing the Situation kept the game picked -- the lost-second-save bug is fixed.
  Wording fix after: "Next 20 below" now says how many really come next (it said 20 with 6 left).
* 12/3 20:15 (requested: "Put this information on the bottom of that page"): the tagging scoreboard, the Motion-with-no-action
  list and the "Skipped by a coach" / "Saved and waiting for the next parser run" lines now sit at the BOTTOM of Film Tagging
  (`_ft_page_and_footer` -> `_ft_page(foot)` collects the two lines, `_ft_footer` draws them under a divider). The page opens
  on the header, then the Game picker. Backup: parser/Claude outputs/streamlit_app_before_ftfooter_20261203.py.
* 12/3 20:25 (requested): once a game is picked there is no "Tag N of M play(s) left" line (the list before picking still
  shows the counts), and "Skip this whole game" now sits ABOVE the Situation picker. Backup:
  parser/Claude outputs/streamlit_app_before_skipmove_20261203.py.


## 2026-12-03 (late) -- foul clips filed under the wrong team; "Every play" table out of the briefs

**CONFIRMED BUG (fixed, 47 `_pl_untagged_from_frames`).** Corey: "why these are being tagged as UWW offensive possessions"
(Ripon@UWWhitewater clips 88 / 95, "Joey Daun > Non Possession > Non Shooting Foul", coach-tagged "Ripon Motion #1").
The coach was RIGHT -- Ripon had the ball (88 -> 89 is Ripon's BLOB after the foul; 95 -> 96 the same). Synergy leaves Team
blank on its foul clips and names the player who DREW the foul. For captured (Export / clip-page) clips with a blank Team,
47 took the matched play-by-play play's team -- and on a foul clip that play is the FOUL, whose team is the fouling team,
i.e. the defense. So every such clip flipped: our five as "offense", their player as the man with the ball. Found 55 in
uww_play_calls.csv where the named player was in the DEFENSIVE five (19 on UWW's side, 36 on Olivet's games: Saginaw Valley
19, Howard Payne 13, Franklin 4; Hope 11/24 clip 66 Avery Sanchez is one). Fix: a foul clip (result says Foul, or the
string says Non Possession) with no Team is left blank there, and `_pl_fill_blank_team` -- written for exactly these clips --
gives it the named player's own team (369 of 372 from his other clips in the game, the rest from the play-by-play; Daun
has no other clip and is in the play-by-play as Ripon). Other blank-Team clips still take the matched play's team. Coach
answers are untouched (clip keys don't involve the team). This also clears the 11/19 "call names the other team" flag on
88 / 95: it was the possession side that was wrong, not the call.
**CONFIRMED CHANGE (requested: "I do not need these additional details in the briefs"):** 87 `_pcs_body` no longer draws
the "Every play (N)" table (game, clip, subcategory, player, result, five on the floor) under each play call; the
breakdown table and its Synergy play icons stay.
Backups: parser/Claude outputs/47_before_foulteam_20261203.py, 87_before_noeveryplay_20261203.py. Not seen in a run yet.


## 2026-12-03 (late) -- "Motion - Zoom" is Motion with Zoom as the main action

Corey: "Motion - Zoom is still being left as it's own play call instead of Zoom being the main action in Motion." Cause: his
play_call_remap.csv answers Zoom / Stagger-zoom with Play Call "Motion - Zoom" (also "Motion - Post" for post / Quick post /
PT, "Motion - Ricky" for Ricky), and `_pl_apply_remap` wrote that text as the call. Fix (47, generalized): a remap Play Call
written "<call> - <X>" sets the call to <call> and makes X the clip's MAIN action (first in play_actions, our spelling via
`_act_canon`; the coach's other actions stay after it). Log line: 'Play-call remap: "<call> - <action>" answers split ...'.
`REMAP_DASH_IS_ACTION = False` turns it off. Checked offline on uww_play_calls.csv: 7 Zoom, 6 Post, 2 Ricky clips -> Motion
with that main action, no call with " - " left. NOT covered (no remap row): "Zoom flair", "Zoom-Sci", "Spread Zoom Motion",
"5 Out Ricky" stay their own calls -- add remap rows if they should be Motion too.
Backup: parser/Claude outputs/47_before_dashaction_20261203.py.


## 2026-12-03 (late) -- parser_analysis briefs to match parser_brief

Corey: "I need the scouting brief that is made with parser_analysis to match the ones that we are now making with
parser_brief." The UW-Stout analysis on F: is from 11/12 (one game, Calvin 11/7; built on the old OneDrive repo with no
live FastScout session), so it predates the card layout, the starters strip, the offense/defense cards, Expand all, etc.
parser_analysis runs the SAME 87 (mode "analysis" = the brief's section set; `ANALYSIS_MODE` drops everything before the
opponent divider except the late-game foul list, the sections in `_AN_DROP`, and everything after the UW-WHITEWATER divider
up to MORE FROM THE APP + footer), so a re-run picks all of that up. What still carried UW-Whitewater into the team's own
part, now off in ANALYSIS_MODE (87):
* "Our fit: <our players>" in the player cards' Struggles-against lines (`_our_fits`) and `_atk_fit`.
* The "Plays like X (..., a team we have played) / How we did / Against us / With X on the floor -- our best five" line
  (`_similar_of` returns "").
* "OUR DEFENSE when we play it" columns in How they score against each defense (`_have_ours`), and the OUR DEFENSE IN IT
  columns of the full offense table (header + `_green`).
* Footer: Film tracking / Player Number Tracking lines name only the team's own film (is_uww rows and games with
  Whitewater / WWW in them dropped). The tagged-film lines already skipped us.
**CONFIRMED BUG (fixed, every brief):** the play-call breakdown under each OPPONENT play call (`_pcs_clips`, built 12/2)
took every non-UWW possession -- 47 stamps every clip of the run with scouted_opponent = this opponent -- so Olivet's
"Motion" (15 Poss) listed 79 clips: Gustavus, Hope, Elmhurst, Carroll, Transylvania, a banked UWW@Gustavus game ... Its
By subcategory / player / result counts were wrong. Now the same clips the row counts: side "Opponent", not a defensive
possession (Olivet: 137 tagged clips, Motion 17 before the season / situation filters). Same fix for the opponent's
"Possibly mis-tagged" list (it showed a Wash U clip from our own game).
NOT done (offered): a team-only top section for analysis briefs in place of Keys to Victory + Team Comparison (their record,
season averages and four factors against their own opponents, as cards). Not seen in a run yet.
Backup: parser/Claude outputs/87_before_analysismatch_20261203.py.
* 12/3 21:15 -- SUPERSEDES the "team-only" design above (requested: "I want both the Keys to Victory and Team Comparison to
  be in there. I want the entire brief to match."): parser_analysis now makes the WHOLE brief, exactly as parser_brief does,
  for a game against TEAM that isn't on the schedule. `ANALYSIS_FULL_BRIEF` (parser_analysis first cell: `FULL_BRIEF = True`,
  passed as an option; 00 `_pm_analysis_setup` stores it) switches off 87's `_an` dropping (`_an_on = ANALYSIS_MODE and not
  ANALYSIS_FULL_BRIEF`) and 87b's analysis checks. The EXTRA_GAMES entry stays type "scrimmage" (a real-game entry is dropped
  by 00b's season switch) with note "team analysis -- no game scheduled" for the banner. FULL_BRIEF = False = the old
  team-only report (the leak fixes above apply to it). Output still goes to F:\Backups\uwwmensbball_analysis\<Team>\ and is
  never pushed. The brief's app links still open the app, which shows the real upcoming opponent's data.
  Backups: parser/Claude outputs/00_before_analysisfull_20261203.py, 87b_before_analysisfull_20261203.py,
  parser_analysis_before_full_20261203.ipynb. Not seen in a run yet.
* 12/3 21:20 (requested): parser_analysis.ipynb's top cell now explains adding a game from a coach-tagged Synergy Export.csv
  with no video (the STOUT / Cal@WST way, 47 `_pl_merge_exports` + 46 `_syn_export_lineups` in parser_models, FastScout
  pbp fallback `_export_pbp_lineups`); its heading and output folder text were updated for the full-brief default.


## 2026-12-03 (late) -- a game skipped while parser_models runs still got its batch

Corey: "Why is parser_models doing this work right now? ... HowardPayne@OlivetCollege play videos made: 155 / 241". The run
started 18:47; 47 read the saves at that point (newest 19:24). A coach skipped HowardPayne@OlivetCollege (and
HardinSimmons@OlivetCollege) in the app at 20:11. 55c fetched the saves branch again when it started and HAD the skip files,
but `tag_queue` only trusted 47's `skipped` column / `_title_review_game_skips`, so it built the 241-clip batch anyway.
**CONFIRMED BUG (fixed, 55c):** `_tq_fresh_game_skips()` reads every whole-game skip / unskip from the saves folder as it is
when tag_queue starts (latest save per game wins); a game in it gets no batch (and an existing batch folder is removed),
unless PLAY_TAG_UNSKIP names it or "all". Checked against data/play_review_saves: 10 skipped games incl. HowardPayne and
HardinSimmons @ Olivet. The run in progress keeps the old code; the app already hides a skipped game, the videos land in the
clip cache, and the next run removes the batch. Backup: parser/Claude outputs/55c_before_freshskip_20261203.py.


## 2026-12-03 (late) -- export the play calls for grouping feedback

Requested: "I need a way to export the Play Call Summary main table (similar to attached) so I can provide feedback on how to
do groupings." App: `_play_call_grouping_table(clips)` + a "Download the play calls for grouping (N as tagged, CSV)" button
at the top of each Play call summary section (`render_play_call_section`, ours and the opponent's). One row per play call
AS TAGGED (play_call_as_tagged, else play_call) per team, this season's tagged clips, in play_call_remap.csv's columns:
Current Play Call, Situation, Formation, Play Call (what the parser makes of it now), Play Call Subcategory, Actions -- then
Team, Uses, Main action now, Situation now, Formation now. Sorted by team then uses. Excel-friendly (UTF-8 BOM). The same
files were made from the current data: parser/Claude outputs/play_call_grouping_UW_Whitewater_20261204.csv (48 calls) and
..._Olivet_Comets_20261204.csv (25). Backup: parser/Claude outputs/streamlit_app_before_pcexport_20261203.py.


## 2026-12-03 (late) -- grouping sheets are learned for every team

Requested: "When these are loaded back in for the play call groupings, I want you to learn from the changes so they apply for
future opponents as well as our own offensive play calls." 47:
* `_pl_merge_grouping_feedback()` (called at the top of `_pl_apply_remap`): every new / changed CSV in
  `parser\inputs\play_call_feedback\` (the app's grouping export, filled in) is merged into play_call_remap.csv, backed up to
  inputs\_backup\ first; done files are tracked in that folder's `_merged.json` (file name -> mtime). Rows go in with Team
  BLANK = every team, matched case/space/hyphen-insensitively (`_pl_name_key`, so "4-1 Motion" = "41 Motion"). A UW-Whitewater
  row already in the file (e.g. Over = Cheetah) is only changed by a UWW sheet, never by an opponent's. Field-wise: a filled
  cell replaces, a blank keeps (blank Play Call = keep the call). A row that only repeats the current call is skipped.
* Learned patterns for calls with NO row: "#N" or a single digit -> "Set #N" (learned from 1 -> Set #1); "<known call>-<known
  actions>" (no digits; the call must be a remap answer or a call run 3+ times) -> that call + those actions (learned from
  stagger-bs -> Stagger + Ball Screen); "<call> - X" is call + SUBCATEGORY X when X is used as a subcategory anywhere in the
  file (post / Ricky), else call + main action X (Zoom).
* Corey's Olivet sheet is in play_call_feedback\play_call_grouping_Olivet_Comets_20261204_corey.csv; the next run that runs
  47 merges it (offline on copies: 14 new rows, 7 changed, 4 no-ops; 168 clips change grouping across teams, incl. UWW's
  Ball Screen -> Motion / sub Ball Screen, BLOB Motion -> Motion / Blob Motion, SLOB Motion -> sub Slob Motion; Hope's
  #1-#4 -> Set #1-#4; every "4-1 Motion" -> 41 Motion). Not seen in a run yet.
Backups: parser/Claude outputs/47_before_feedback_20261203.py, play_call_remap_before_feedback_20261203.csv.


## 2026-12-04 -- tagged plays kept when a game is skipped; play-call keys by LOOK; weakest look from the tags

Corey (screenshots of "Attack Olivet's Hardy, Richardson, Kretschman combo" before / after): "why did the newest version of
the scouting brief lose the bullet with the synergy edits. 'Attack their weakest look' and 'Take away their go-to play
call' should both be related to the Play Calls, Play Call Subcategories, Actions and Players that are in the table below. I
do not know where the 'Cut to the basket' comes from ... We also can't have just 'Motion'".
* **CONFIRMED BUG (47 `_pl_apply_app_tags`):** "Skip this whole game" marked EVERY clip of the game skipped, tagged ones too,
  and a skipped clip is out of every table. HardinSimmons@Olivet (144 tagged, 20 left) and HowardPayne@Olivet were skipped
  12/3 20:11, so their tagged possessions vanished -- 922 skipped clips this season; Olivet's defensive sample fell from 260
  to 63 and the combo key lost "Olivet allows 1.02 PPP". A whole-game skip now covers only clips still to tag (Untagged / no
  Title, no answer, no Actions in the app). 55c's `_tq_fresh_game_skips` (12/3) still keeps the game out of Film Tagging.
  Checked on a copy: the bullets come back (34 / 45 Poss). Backup: 47_before_gameskipkeep_20261204.py.
* **83 LOOKS:** `_ktv_look(r)` = play call + coaches' subcategory ("Twins Left"); a generic call (`KTV_GENERIC_CALLS`:
  Motion, Flow, No Play Call) is joined to its subcategory else its main action ("Motion – Spread", "Motion – Ball
  Screen"); with neither it is not a look. Used by: J (their go-to / best play call -- now from their tagged half-court
  possessions by look, `_ktv_look_table`), K (our best play call + "against zone we've scored ... best with <looks>"),
  `_ktv_best_within` / `_ktv_best_shots` sentences, `_ktv_call_clips` (finds a look's plays for the Synergy links), and G
  drops a generic series. Olivet on a copy: "Take away their go-to play call: Motion – Spread" (Sam Howard, 1.27 PPP vs
  0.84), "Know their best play call: Flow – Ball Screen", "Go to our best play call: Motion – Zoom".
* **83 H rewritten:** "Attack their weakest look" = the ACTION every team has scored best on against them (coaches' main
  action; where none, Synergy's play type in our words: P&R handler/roll = Ball Screen, Hand Off = DHO, Off Screen =
  Off-Ball Screen, Cut, Spot-up, Post-up, ISO = Isolation -- Synergy's own wording is never printed), `KTV_LOOK_MIN_POSS` 6+,
  `KTV_LOOK_MIN_GAP_PPP` 0.10+ above their overall, shrunk 8 toward it; then OUR looks that run that action and our best
  finisher on it, each sentence linked to its plays. No tagged data -> no key. Olivet on a copy: "Attack their weakest look:
  the Post-up (Gold)" -- 1.12 PPP vs 0.75; Gold and 40 Back; Rashad Rogers 1.17.
Backup: parser/Claude outputs/83_before_looks_20261204.py. Not seen in a run yet -- needs parser_brief.
OPEN: "I want to be able to download these from the scouting brief" -- asked what "these" are.
* 12/4 08:10 (requested: "Downloading question was about the play call table so that I can provide grouping feedback"):
  87 puts the grouping sheet under each Play call summary (ours and theirs) as a "Download the play calls for grouping (N as
  tagged, CSV)" data: link -- same rows/columns as the app's download, embedded in the brief so it works offline; the note
  says to save it in parser\inputs\play_call_feedback\. Backup: parser/Claude outputs/87_before_pcdownload_20261204.py.


## 2026-12-04 -- parser_analysis ran on the wrong date (FramesNotReady for River Falls)

parser_analysis (TEAM UW-River Falls) stopped in 47: "banked game 6ab8bd5d... (banked): 241 clip(s) captured, none in
uww_plays.csv" = HowardPayne@Olivet, 11/30. Cause: `_pm_analysis_setup` sets EXTRA_GAMES, and 01 then replaces the run's
date with the day after UWW's last game (11/29) whenever EXTRA_GAMES is set -- so in every team analysis, games the team
played after our last game were "future" and dropped from the play calls (`_pl_untagged_from_frames` `_fut`), while the
frame check used REFERENCE_DATE (12/4) and called the dropped 11/30 game a gap. (HowardPayne is no longer banked -- skipped
whole, no open batch -- so the banked exemption didn't save it.) Fixes: 01 -- in ANALYSIS_MODE with a REFERENCE_DATE, the
run's date IS that date (prints "Team analysis: the run's date is ..."); 47 -- the frame check's `_fr_ref` is 01's
`reference_date` first, so the two can never disagree again. Backups: parser/Claude outputs/01_before_analysisdate_20261204.py,
47_before_frref_20261204.py. Not seen in a run yet.


## 2026-12-04 -- "Feature our best look" by look, not series; the school's name

Corey (River Falls analysis): "Feature our best look: BLOB -- We score 1.00 ... UW-River gives up 0.61 ... usually out of
Motion. This doesn't make sense. BLOB can't be out of Motion and BLOBs are not a Play Call or Play Call Subcategory."
* 83 G rewritten: our half-court LOOKS (`_ktv_look`; never inbounds, never a bare Motion) with KTV_BEST_LOOK_MIN_USES (5)+
  possessions at or above our average, matched to them through the look's main ACTION (what every team scores against them
  on it, KTV_LOOK_MIN_POSS 6+); the look whose action they defend worst, if at or above their overall. Headline "Feature our
  best look: <look> (<action>)"; two linked sentences (ours, theirs). The old series G is behind KTV_BEST_LOOK_BY_SERIES.
  Shared `_ktv_act_clips()` (coach main action, else Synergy play type in our words -- same mapping as H).
* `_ktv_school(name)`: the school without its mascot (last word, or two for Blue Devils / Flying Dutchmen / Red Hawks ...;
  bracketed state dropped); a name that starts a longer team name on file (analysis TEAM "UW-River Falls" vs "UW-River Falls
  Falcons") is kept whole. Was "UW-River".
* River Falls on a copy: "Feature our best look: Isolation (Ball Screen)" (1.12 PPP; they allow 1.01 on the ball screen vs
  0.79), "Attack their weakest look: the Cut (Gold)", go-to "DHO", best "Snap".
Backup: parser/Claude outputs/83_before_bestlook_20261204.py.


## 2026-12-04 -- our own banked game was left out of our tables

Corey: UW-WHITEWATER OFFENSE cards differ between the Olivet brief (08:52 run) and the River Falls analysis (09:32 run):
Motion 0.84 on 76 vs 0.75 on 96, Gold 22 vs 40 possessions, BLOB 21 vs 26 ... Cause: UWWhitewater@GustavusAdolphus (11/28,
93 of our possessions) was banked "for" Olivet; in the Olivet run a banked game routed "Opponent"/"Other" by its "for" team,
so it was side "Banked" and out of every UWW table (log: "UWW 1971 clip(s) in 15 game(s)"); in the analysis it routed UWW
("2145 in 16"). **CONFIRMED BUG (fixed, 47 `_pl_untagged_from_frames`):** a banked game whose page names UW-Whitewater is
ours -- hint "UWW", matched to our play-by-play (bank date only when no play-by-play matches). Re-run parser_brief and the
Olivet brief's UWW offense matches. Backup: parser/Claude outputs/47_before_bankuww_20261204.py.


## 2026-12-04 -- "Key tendencies" on every roster card

**CONFIRMED CHANGE (requested:** "Yes, let's build that" -- after a hand-written synthesis of Conner Schipper's card.)
`87_build_html_scouting_brief_for_upcoming.py` (753,667 b). `_key_tendencies(name, side)` sits just above
`_roster_player`, which now returns it as `ktend`; `_kt_html()` draws a purple-edged "KEY TENDENCIES" box at the top of
the reads row of every roster card (table layout) and under the shot profile (stacked layout). Both teams; opponent
lines end with what to do about it, ours only describe. Nothing names a player, team or set.

Candidates, each with its own floor, ranked by a fixed importance; up to 3 offense + 1 defense + 1 late game, filled to
`BRIEF_KT_MAX_LINES` (5) from what's left:
- how he scores most (Synergy play type of his own possessions, 20%+ and `BRIEF_KT_MIN_POSS` (4)+), plus the next one at 15%+;
  when that way isn't working (<= 0.80 PPP) the advice is "make him keep doing it"
- most dangerous / struggles as (a play type 0.25 PPP above / below his own average, >= 1.00 / <= 0.80); post-ups add block + shoulder
- the trigger / screener read he makes in his most-used action (uww_action_reads, 25%+ of those uses)
- his most common set (a look: a generic call only with its subcategory), 3+ possessions
- drive hand (70%+ of 5+ drives), shooting (real shooter 36%+ on 2+ a game / misses them / not a shooter)
- fouls, blocks, steals per 40 (2+ games, 10+ min a game); team defense on / off (15+ each way, only possessions with a
  five on file -- a blank lineup is not "off the floor"); the late-game foul call with makes-attempts
- a real-shooter line demotes a spot-up "scores most" line, which would mostly repeat it

Harness `~/kt/run.py` (device VM): exec's the functions against `data/` for the top 9 Olivet and 4 UWW players. Schipper
comes out: real shooter 8 of 12 / screener pops 3 and slips 3 of 6 / post-ups 0.17 PPP left block, right shoulder /
foul-prone 4.5 per 40 / don't foul late 83%. Not seen in a real `parser_brief` run yet.


## 2026-12-04 -- a play he made and passed out of now counts as his (post-ups, ball screens, isolations ...)

**CONFIRMED BUG (fixed; requested:** "change that line so a post player's passing out of the double counts too. Also change
anything similar to that for non-post players.") A possession was a player's only when he was credited on the clip, i.e.
he FINISHED it, so a post-up he kicked out of went to the shooter and every creator was judged on his own shots alone
(Schipper's post-ups read 0.17 PPP; with his passes out of the post they score 1.33).
- 87 (759,308 b): `_syn_chain()` / `_involved()` read every player in the Synergy string; each possession he was part of
  carries his play type, `_passed`, his own details and the finisher's play type. `_stop_tokens()` now stops at the next
  player, so a teammate's shot zone / defender distance is never read as his. Used by:
  - **Key tendencies**: "Used most as a ... % of his possessions" (was "of his finishes"); a new split line for ANY play type
    with 4+ possessions, 3+ passes, 2+ own shots, a 0.40 PPP gap and one half at 0.90+: "Out of the post (12 Poss): 0.17 PPP
    when he shoots it (6), 1.33 when he passes out of it (6), mostly to spot-up shooters -- make him score it himself:
    don't over-help, stay with spot-up shooters" (or "send help early and make him give it up" the other way). A play type
    with a split line gets no blended "struggles" / "most dangerous" verdict, and the "used most" line drops its advice.
    Post-up block / shoulder come from his own post-ups (passes included). "iso" is now known (Synergy writes ISO).
  - **How to stop him**: built from every possession he was part of; a pass-out is not his shot, foul drawn or shot zone.
- 47 (411,814 b) `_pl_player_tendencies`: `made` keeps every play he made with points and whether he passed;
  "Makes plays out of: post-up 12 -- shoots it 5 (0.20 PPP), passes out 7 (1.71 PPP)" replaces "Creates: passed out of
  ..." and is moved to the second line; "Post-ups:" counts his passes out of the post and splits by shoulder
  ("left shoulder 3 (0.67 PPP, passed out 2), right shoulder 4 (1.75 PPP, passed out 2), face-up 3 ..."); post_n /
  post_block / post_shoulder include them.
- (Superseded by the next entry: skipped clips now count everywhere.)
Harnesses: `~/kt/run.py` (87) and `~/kt/t47.py` (47) on the device VM.


## 2026-12-04 -- a skipped clip still counts (it only means "don't make us tag this")

**CONFIRMED CHANGE (requested:** "That's correct for everything that a skip was meant as 'don't make us tag this', not 'this
didn't happen'".) This REPLACES the 11/15-11/16 rule that a skipped clip "is never in any table". A clip a coach skipped in
Film Tagging -- one clip, a passed-over clip saved empty, or "Skip this whole game" -- is still a real possession:
- it stays OUT of Film Tagging (55c `tag_queue`, PLAY_TAG_UNSKIP brings it back) and out of 46's "have the coaches
  finished this game" gate -- unchanged;
- it now counts in every table and key built from the clips: all 7 skip filters in 83 and all 7 in 87 go through
  `_skip_drops()`, which is False unless `BRIEF_DROP_SKIPPED_CLIPS = True` (the way back). It has no coach tags, so the
  tag-based tables (play calls, formations, coach actions) leave it out on their own; the Synergy-based ones (play types,
  points, players, lineups, team PPP baselines, Key tendencies, How to stop him, the comparable-player lines) now use it.
- 47's log line now says "not tagged and not offered again, but still counted as possessions in every table".
Effect on Olivet: the 11/30 Howard Payne game (skipped whole) is back -- Schipper's card reads "Out of the post (15 Poss):
0.14 PPP when he shoots it (7), 1.50 when he passes out of it (8)", matching the hand count. Sizes: 83 227,060 b,
87 760,110 b.


## 2026-12-04 -- Keys to Victory details: where each sentence comes from, and how the score adds up

**CONFIRMED CHANGE (requested:** "I need the Keys to Victory details section to be much cleaner. I want to know where 'Olivet
plays 2-3 Zone 99% of the time on defense and they are active.' and 'Get the ball inside before shooting threes against the
zone' comes from as well as how they add to the overall score.")
- 83 (233,137 b): new column `reasoning_sources` on uww_ktv_keys (JSON [{"s": sentence, "src": [sources]}]). Helpers register
  what they write with `_ktv_src(text, label)`: the base-defense sentence ("Film Tagging: the defense coaches tagged on 141 of
  Olivet's defensive possessions", from uww_opp_defense / 86), the Team-Strength clause ("Coaches' scouting report (Team
  Strengths): ..."), the inside/outside shooting sentences and the player "shoots X% better" lines (box scores, with game
  counts), _ktv_best_within lines (our tagged shots), team-stat sentences, and the "From the numbers:" link. Anything not
  registered is guessed from its wording (`_ktv_src_guess`: lineup minutes / box scores / film), and a bare-number sentence
  takes the source of the sentence next to it.
- 83: a staff key with no reason now links the computed key whose HEADLINE shares its subject first (it had linked
  "Funnel them into their worst high-volume looks" to "BALL MOVEMENT & PAINT TOUCHES v. ZONE"); `_KTV_LINK_TOPICS` gained
  zone and "inside / touches" for paint; `ktv_topic` checks zone before paint (the staff zone key had given its coaches' bonus
  to "Don't allow Olivet to drive to the basket").
- 87 (771,068 b): an opened key row = "What it says" (each sentence + source chips), "Combined from N keys on the same
  subject" (each key, its source, its own score, which one gives the title / the score), "How the score of N adds up" (the
  parts of the key the score actually comes from: source, size of the edge, data behind it, instruction, the coaches' report
  naming it, then +4 per key combined, capped at 100). Groups kept in `_KTV_MERGED` (not `_KTV_GROUPS`, which is the card
  grouping). The old "Why / Also covers" lines remain only as a fallback if building the new one fails (printed).
  87's merge `_topic` checks zone before paint and `_side` reads "touches / ball movement / v. zone" as our offense.
- Harness: ~/brieftest/runboth.py (83 then 87 on ~/brieftest/data); preview `parser/Claude outputs/ktv_detail_preview.html`.
- (12/4, same evening; requested: "on each of the COMBINED KEYS ON THE SAME SUBJECT, I want to be able to expand that to see how
  the score adds up") each key under "Combined from" is a `<details class="kd-k">`: click it for that key's own score, part by
  part (`_kd_own_table`, the same parts as the main table, "Its score" at the bottom; a game-plan context line says it is not
  scored). Closed by default; "Expand all" and printing open them. 87 = 772,935 b.
- (12/4, 9:19 pm; requested: "I don't think we need this link because everything should be within the brief") the "All N keys
  with evidence and reasoning" app link under the keys table is off; `BRIEF_KTV_APP_LINK = True` brings it back. 87 = 773,359 b.
- (12/4, 9:21 pm; requested: 'The top section needs a header that says "FOUR FACTORS" similar to "SEASON AVERAGES, PER GAME"')
  TEAM COMPARISON's four-factors table now has its own `pc-sub` header "Four factors" (same style, shown in capitals) above
  its card. 87 = 773,478 b.


## 2026-12-04 -- the four factors are Keys to Victory

**CONFIRMED CHANGE (requested:** "Each of the FOUR FACTORS should be part of the keys to victory whether they are a main key or
included in the 'Also Covers' part of a different key to victory. The score for each of the four different factors should be
related to how big of a PPG difference it has.")
- 83 (239,418 b) `ktv_four_factors()`: the brief's Four Factors model (87 `_wm_what_matters`: midpoints of each team's rate and
  the other's matching defensive rate, average pace, possession identity, worth = points lost playing it at their rate). One
  key per factor ("Close the shot-quality gap (eFG%)", "Win the turnover battle (TOV%)", "Win the offensive-rebounding battle
  (ORB%)", "Win the free-throw battle (free-throw rate)" -- "Win" when the PPG difference is ours, "Close the gap" when it is
  theirs), category General, reasoning = the table's numbers + "worth +x points a game, the Nth of the four", sources
  registered as the four-factor model. impact = |PPG difference| / `KTV_FF_FULL_PPG` (6.0), confidence 1.0, so the score is
  50 + 40 x that share (+ the coaches' bonus when their report names the subject). Results in `_KTV_FF`.
- 87 (773,974 b): after its own table is computed, prints "!! Four Factors: the keys to victory and this table disagree on
  ..." if `_KTV_FF` and the table differ by more than 0.05 PPG -- the two copies of the model must stay the same.
- Olivet (harness): shot quality -8.6 -> its own key, 90; ORB +1.4 -> folded into "WIN REBOUNDS & TURNOVERS"; TOV +1.2 -> into
  "Pressure the actions they turn it over on"; FTR +0.7 -> into "Keep them off the free-throw line". Matches the table exactly.


## 2026-12-04 -- the "What we do better" / "What they do better" season averages are Keys to Victory too

**CONFIRMED CHANGE (requested:** "Do a similar thing with these two cards.") 83 (245,294 b) `ktv_season_edges()` rebuilds
87's season-average strip (`_sb_team_line`: per game from the box scores, points against from the other side of the same games)
with the cards' ranking (gap / the larger number). The cards' three per side (`KTV_TS_KEYS_PER_SIDE` = 3) become keys:
"Lean on our edge in <stat>" / "Neutralize their edge in <stat>", reasoning = both numbers, the gap, and "the biggest / second /
third edge we (they) have in the season averages". Size of the edge = relative gap / `KTV_TS_FULL_REL` (0.40), data behind it
1.0, so the score rises with the gap. Category from whose stat it is and which way it points (their blocks / steals / points
allowed = our Offense; their scoring, shooting, assists = our Defense; rebounds General). Results in `_KTV_TS`.
- 87 (775,224 b): prints "!! Team Comparison: the keys to victory and the season-average cards disagree on ..." if `_KTV_TS`
  and the strip's rows ever differ; merge topics gained "shooting" (shot quality / field-goal / eFG -- the eFG four factor and
  the FG% average fold together), blocks / rim protection -> paint, steals -> pressure, assists / ball movement ->
  ball-movement (83's ktv_topic the same); a Data-Driven key with no side cue in its wording takes its side from its category,
  so "Neutralize their edge in blocks" (our offense) no longer folds into "Don't allow Olivet to drive to the basket".
- Olivet (harness): blocks 3.0 v 5.2 -> 90 (own key, Offense); assists 9.8 v 15.8 -> 88 (own key, Defense); FG% 41.1 v 49.6
  -> 67.1, folded into "Close the shot-quality gap (eFG%)"; our turnovers 13.0 v 14.0 -> 57; points allowed 70.6 v 72.5 -> 53.
- (12/4, 9:35 pm; requested: "These cards can now be removed and just have the expander say 'Show the Team Comparison
  Details'") TEAM COMPARISON shows only its header and one bar, "Show the Team Comparison Details", with the Four Factors table,
  the season averages and the comparable-opponents tables behind it. `_sb_collapse` now reads a headline that is only
  `<span data-label="...">` as the bar's label. `BRIEF_TEAM_COMPARISON_CARDS = True` brings the four cards back. The
  season-average keys' reasoning says "(Team Comparison)" instead of naming the removed cards. 87 = 776,173 b, 83 = 245,243 b.
- (12/4, 9:37 pm; requested: "I don't even need the header, just move the 'Show the Team Comparison Details' right under the
  'All 25 Keys' expander") no TEAM COMPARISON section header: `_wm_what_matters` opens `<details class="rosdet tcdet">` ("Show
  the Team Comparison Details", the methodology footnote inside it) instead of calling section(), and closes it at its end.
  Its chunks ride in KEYS TO VICTORY (a fixed section), so the bar sits straight under "All N keys". The header comes back
  with BRIEF_TEAM_COMPARISON_CARDS = True, in the level layout (_LV), and in a no-UWW analysis (_an on, where it is dropped).
  87 = 776,694 b. (The `data-label` support added to `_sb_collapse` an hour earlier stays, unused.)


## 2026-12-04 -- "tells us what to do" only when it names something; turnover keys fold together

**CONFIRMED CHANGE (requested:** "I would argue that these two do not actually 'Tell us what to do'. I believe that those need to
be held for when there is a specific play call, action, player to use, etc. instead of just telling us something like 'take
better shots'.") 83 (249,898 b) `ktv_action_points(row)`: an instruction (staff key or action verb) gets +15 only when its
headline or reasoning names a player (surnames / full names from the rosters and box scores, with their capitals), a play call
on film (2+ uses, not a generic call), an action (ball screen, handoff, post-up, cut, drive, spot-up, iso, off-ball / down /
back screens, stagger, flare, roll man), a lineup / combo / "Counter with", or a specific situation or scheme (inbounds, BLOB /
SLOB, after timeouts, zone, 2-3, 1-3-1, press, trap, man-to-man, hedge, switch) -- `_KTV_SPEC_RX`, `ktv_names_something`.
Otherwise "A general instruction -- no player, play call or action named" (+8), like a description. Applies to staff keys
too (e.g. "WIN REBOUNDS & TURNOVERS" 80 -> 73). `ktv_priority` and 87's score breakdown (776,866 b) both use it, and the
breakdown names what it found ("It tells us what to do, and names it (Richardson)"). Verbs gained "go to", "funnel", "know".
**CONFIRMED CHANGE (requested:** "the first 2 and the 4th keys here are all very related to turnover battle") the season-average
Turnovers key is General (a battle at both ends, like rebounds), so "Pressure the actions they turn it over on", "Win the
turnover battle (TOV%)" and "Lean on our edge in turnovers" are one key now.
- (12/4, 10:10 pm; asked "Why is the 'Four factors, offensive rebounding ...' not actually one of the keys, but just a bullet
  point being referenced in WHAT IT SAYS?") It is a key ("Win the offensive-rebounding battle (ORB%)"), combined into the
  coaches' key; its reasoning is what WHAT IT SAYS shows because the coaches' key had none (83's "From the numbers" link). The
  note now says so ("... the reason from the key "X", which is combined into this one below") and that key carries a
  "gives the reason" tag under Combined from. 87 = 777,443 b.
- (12/4, 10:14 pm; requested: 'tag those with "computed from our data - four factors"') 87 `_kd_src_name(row)`: a Data-Driven
  key whose evidence starts "Team Comparison, Four Factors" is named "computed from our data - four factors" in the Combined-from
  chips and on the score's Source line. 87 = 777,823 b.
- (12/4, 10:18 pm; requested: "I think we are double counting when we use the Four Factors and the Season Averages for
  statistics that are extremely similar. I would remove the Season Averages from being keys for these ones.") 83 (250,577 b):
  season averages a four-factor key already covers are not keys -- `KTV_TS_FOUR_FACTOR_TWINS` = Field Goal % (eFG%),
  Turnovers (TOV%), Rebounds (ORB%); the next average on that side takes the slot. Olivet now: ours = points allowed only;
  theirs = blocks, assists, three-point % (which replaced FG%).


## 2026-12-04 -- Key tendencies are scored like Keys to Victory

**CONFIRMED CHANGE (requested:** "I would like a scoring system so that the top pieces of information (currently Key Tendencies)
can be provided for each player similar to the Keys To Victory.") 87 (784,584 b) `_key_tendencies` now returns every
candidate as a dict (group, text, score, parts), best first; `_kt_html` shows the `BRIEF_KT_MAX_LINES` (5) best with their score
chip, each line opening to how its score adds up, and the rest behind "N more tendencies, lower scores". Score, like a key:
source (`_KT_SRC_PTS`: Film Tagging reads 24, Synergy play types 20, late-game foul list 18, box scores 16, team defense on /
off 14) + 40 x size of the edge + 15 x data behind it + 15 when the line ends with something specific to do (8 for general
advice -- "make him keep doing it", "make him guard in every action", "a win for us" -- or none; our own cards only describe).
Edges and their full marks are in each `_add(...)` call (share of his possessions of 50%, PPP from his own average of 1.0,
drives one way, 3P% from 33 of 15 points, fouls per 40 from 3 of 3, blocks of 4, steals of 5, on/off of 0.50, FT% from 70 of
25). Small samples are shrunk first (`_kt_shrink`: 5 even drives, 10 threes at 33%, 10 FTs at 70%, 5 possessions at his own
average), so "5 of 5 drives right" counts as 75%. The old fixed priorities and the 3-offense / 1-defense / 1-late quota are
gone. Olivet: Schipper's top five = post split 88, real shooter 77, rim protection 74, screener pop/slip 68, used most as a
post-up player 64; foul-prone 63, drives right 61, ..., don't foul late 54 are behind the expander.
- (12/4, 11:19 pm; requested: "Similar to the Keys To Victory, I need to have simple to understand headers for each of these so
  that we can group similar ones together") 87 (788,624 b): `_kt_topic` gives every tendency a header from the subject named
  first in it (`_KT_TOPICS`: Post game, Shooting, Coming off screens, Ball screens with the ball, Setting screens, Transition,
  Cutting, Isolation, Handoffs, Offensive rebounding, Driving, His sets, Foul trouble, Rim protection, Steals, Team defense with
  him on, Late-game fouling). `_kt_group` makes one entry per header: the best line shows after the header, the others open under
  it ("+ ..."), and the entry scores best + KTV_MERGE_BONUS (4) per other line, at most 12, capped at 100 -- the KTV rule. The
  top BRIEF_KT_MAX_LINES entries (5) show; the rest are behind "N more, lower scores". Olivet: Schipper = Post game 92 (post split
  + used most as a post-up player), Shooting 81, Rim protection 74, Setting screens 68, Foul trouble 63.
- (12/4, 11:27 pm; requested: "Those are too simple of headers. I need information about what will be in the key.") 87
  (792,957 b): each line's header is now a short headline of what it says, with its number (`_kt_head`, built from the line
  itself): "Out of the post: his passes hurt more than his shots (1.50 v 0.14 PPP)", "Real three-point shooter (67%)", "Screener
  in ball screens: pops and slips", "Mostly a transition player (51% of his possessions, 1.03 PPP)", "Drives right (5 of 5)",
  "Don't foul him late (83% from the line)". The card shows headline + what to do (opponent) + score; opening it shows the full
  line, the other lines in its group and the score table. The topic (`_kt_topic`) still decides the grouping but is not shown.
  "a" -> "an" before a vowel in every line.


## 2026-12-04 (late) -- everything on the player card below "Plays like" is a scored Key tendency; role types explained

**CONFIRMED CHANGE (requested:** "Everything below the Plays Like section should be included in the players Key Tendencies. Group
similar Key Tendencies and adjust the scoring system accordingly similar to the Keys to Victory.") 87 (810,061 b):
- `_kt_ingest(r, name, side)` turns every line the card printed under "Plays like" into a candidate: the Offense / Defense reads
  and keys (coaches' report lines 30 when the notes row is source "Coach", computed keys 18, box-score reads 16, coaching flags
  20, player tracking 20), roles 12, Tendencies from the film (Film Tagging reads 24, 47 tendencies 20), Struggles against 18,
  the clutch 18, How he defends (box 16 / team on-off 14), How to attack him 18, How to stop him (its summary and every line,
  20; "His overall" is context and skipped). `_kt_cand` scores each one like `_add`: edge 0.50 unless the line has two PPP
  numbers to compare, data from its own count (possessions 15, post-ups 10, drives 12, shots / threes 30, games 6, minutes 150),
  +15 only for an instruction that names something specific (`_KT_INSTR_RX` + `_KT_SPEC_EXTRA` / 83's `_KTV_SPEC_RX`).
- Topics: `_KT_TOPICS_FIRST` (clutch, end of halves, late-game fouling, role, who should guard him, how teams have guarded him,
  weaker / stronger, lineups when he struggles, our players against him, drawing fouls) win outright; the rest
  (`_KT_TOPICS`, extended with foul trouble, rim protection, steals, shooting, scoring, screens, post, rebounding, playmaking,
  team defense, attacking him, role and minutes, sets, driving, cutting, transition) go by the earliest match in the line.
- `_kt_dedupe`: a line whose words are 60% inside another line of the same topic is dropped (no double bonus for one fact said
  twice); groups then score like combined keys (`_kt_group`, +4 a line, max +12, cap 100).
- `_kt_head` fallback is now the whole line clipped at ~110 characters (a clause cut lost the numbers).
- The card's Offense / Defense columns (rd2, with the clutch, Tendencies, Struggles, How to stop him, How he defends, How to
  attack him blocks) are no longer printed; `BRIEF_KT_ALL_IN = False` brings them back. "Plays like" and the lead lines stay.
  Stacked layout unchanged.
**CONFIRMED CHANGE (requested:** 'Add a section to the "How this brief was built" that explains each of the offensive and
defensive role types') "Offensive roles" (the 12, in 41b's decision order, cut-offs read from ROLE_* settings) and "Defensive
roles" (the 7, 55d's order, DROLE_* settings) lists follow "What the numbers mean", each with "How it is decided" and "When
nothing stands out" lines.
- (12/4, 11:42 pm; requested: "Prioritize Key Tendencies that are related to their offensive and defensive roles.") 87
  (812,947 b) `_kt_role_bonus`: a tendency whose topic is one his role is built on (`_KT_ROLE_TOPICS`, all 12 offensive and 7
  defensive roles -- e.g. Versatile Big: post game, shooting, setting screens; Anchor Big: rim protection, team defense with him
  on, foul trouble, attacking him on defense, rebounding) gets `BRIEF_KT_ROLE_BONUS` (10), shown as "Fits his role (<role>:
  <topic>)"; offensive lines are matched to his offensive role, defensive lines to his defensive role, capped at 100. "Used
  most: ball screen (handler) ..." now files under Ball screens with the ball. Harness with roles: ~/brieftest/runrole.py
  (injects offensive_role_for / defensive_role_for from the role CSVs -- runboth.py has no roles).


## 2026-12-05 -- Key tendencies tuned after the review of Schipper's card

**CONFIRMED CHANGE (requested:** "Yes, let's make all of those changes" -- the four from the review: sample weight, grouping by
adjustment, five-man numbers, label / context lines.) 87 (819,198 b), all players:
1. Sample counts more: a tendency's edge is worth up to `BRIEF_KT_EDGE_POINTS` (30, was 40) and its sample up to
   `BRIEF_KT_DATA_POINTS` (25, was 15); shrinkage is stronger (20 threes at 33%, 8 drives, 8 possessions, 5 per half of a
   shoot-or-pass split). Keys to Victory keep 40 / 15. A line that only gives "N of M" (a read used 1 of 1) uses M as its sample.
2. Grouped by the adjustment (`_kt_adj`): pops as a screener -> Shooting; "most aggressive out of" a ball screen / handoff, for a
   big -> his screens (Shooting when he pops); post-defender matchups -> Post game; hand-to-force matchups -> Driving; late-half
   foul lines -> Foul trouble; drawing fouls -> Late-game fouling; "run at him" -> Rim protection when he is a rim protector.
   "Makes plays out of: X" files under X. "Attack him early -- two quick ones" is Foul trouble. "our fit:" no longer makes a line
   a matchup. The Late-game fouling group always leads with the call. Dedupe also catches a line whose first 50 letters match one
   already in its group, and compares word overlap against the smaller line.
3. Five-man numbers (with him on, his team's five, run at him / scored on most with him in, team defense, the five he was in,
   our players / defenders on the floor) have their edge AND sample halved, say so in the score, and get no role bonus.
4. Not tendencies, no longer added: his role line, "Per 40 minutes ...", "His overall", "No Play Type" parts, a single coverage
   ("Defense (31 of 44 tagged): Man-to-Man") with nothing to compare, "positions are on file for only ...", 47's "Used most: ...",
   and 47's reads / drives / post-ups / plays-made lines when the card's own line on that subject exists.
Schipper's top five now: Post game 100, Rim protector 96 (with "run at him: cut"), Screener pops and slips 91 (with the real
three-point shooter line), Foul-prone 79 (with the 2-for-1 window), Don't foul him late 72 (with drawing fouls); 7 more behind
the expander.
- (12/5, 10:03 am; requested: '"Drives right (5 of 5)" ... should be ranked higher because it is 100% of the time') 87
  (820,264 b): a habit with no exception on film -- every drive one way, or the same read every time, with
  `BRIEF_KT_EVERY_TIME_MIN` (5)+ tries -- is not pulled toward even: full edge, and the score says "every one of his N drives
  went right -- not pulled toward even". One exception or fewer than 5 tries -> shrunk as before. Schipper: Drives right 57 -> 75,
  now 5th (above Don't foul him late, 72).


## 2026-12-05 -- the roster: starters' full cards on the page, stats in the header bar, number badges

**CONFIRMED CHANGE (requested:** "Let's remove the 5 starters cards and instead just show the starters from the full roster.
Move the season stats into the gray bar above it. Add the player number badges to the player images.") 87 (824,558 b):
- `_roster_card`: the five-card starters row (`_starter_strip`) is gone; the starters' full cards (`bench_table(..., bullets=
  True)`) are always on the page under "Starters", and the bar under them is "Bench -- every bench player's card" (the bench
  tiers, notes and links that were in "Full roster"). `BRIEF_STARTER_STRIP = True` brings back the row and the old "Full
  roster" bar.
- `bench_table` header bar (`pc-top-in`): photo with the jersey number badge (`pc-phw` / `pc-num`, from the bio or the "#N" in
  the bio line), name, bio, his two roles (`pc-roles`: Off ... · Def ... -- they lived on the old row and in the removed
  Offense / Defense columns), the eight season stats (`pc-hst`), then the late-game foul call. The separate stat row is gone
  (`BRIEF_CARD_STATS_ROW = True` puts it back). A player with no box score says so in the bar.


## 2026-12-05 -- Key tendencies at 75+, minutes credit, tendencies into the keys, KTV 2x2, "Plays like" closed

All in `87_build_html_scouting_brief_for_upcoming.py` (backup `parser/Claude outputs/87_before_kt_minutes_ktv_20261205.py`).
Requested: "Put the 'Plays Like' in an expander ... Only show Key Tendencies that are 75 or higher ... give some additional
credit to players that play a lot ... Any player tendencies that are 95 or higher should make it up into the Keys to Victory.
Make the Keys to Victory into 2 columns ... 'Offense' and 'Defense' ... 'Intangibles' and 'Personnel and Rotations'."

- **"Plays like"** is `<details class="rosdet simdet">` (`_sim_det`), closed, its summary naming the comparable player.
- **Shown on the card = score >= `BRIEF_KT_SHOW_MIN` (75)**, not a count; the rest are under "N more, lower scores (under 75)".
- **Minutes credit**: every tendency of a player at `BRIEF_KT_STARTER_MPG` (20)+ min a game gets `BRIEF_KT_STARTER_BONUS`
  (+8), at `BRIEF_KT_BACKUP_MPG` (12)+ `BRIEF_KT_BACKUP_BONUS` (+4); shown in the score table as "Plays a lot: ...".
- **Tendencies into the keys**: before the KTV merge, every opponent player with a box-score line is built and each grouped
  tendency scoring `BRIEF_KT_TO_KTV_MIN` (95)+ becomes a key -- "<surname>: <headline>", source "Player Tendencies" (green
  badge), score = the tendency's own score, category: his offense -> our Defense, his defense -> our Offense, late-game ->
  Personnel. The opened key shows the tendency's own score parts (`_kd_parts` reads `_KT_KTV`). `BRIEF_KT_TO_KTV = False`
  turns it off. Olivet: 7 added (Hardy post-ups, Schipper post passing / rim protection / screener, Richardson spot-ups ...).
  NOTE: these are built before THE FILM section exists, so they use `_roster_player_build` WITHOUT the film line and are NOT
  cached (`_RP_CACHE`); the roster card is built later with it. A film-only tendency therefore can't reach the keys.
- **KTV cards**: four groups in a 2-column grid (`.lcards.ktv-cards { display: grid; grid-template-columns: 1fr 1fr }`):
  Offense, Defense / Intangibles (General and anything else), Personnel and Rotations (`personnel`).
- Not seen in a real parser_brief run yet (harness only).


## 2026-12-05 -- distill + readability pass on the roster cards; DESIGN.md

Requested after reviewing pbakaus/impeccable ("Yes, let's do your suggestion": a distill / audit pass on the roster cards and
a DESIGN.md). Backup: `parser/Claude outputs/87_before_distill_20261205.py`. New file: **`DESIGN.md`** (repo root) -- the
brief's visual rules: layers, tokens, the readability floor, components, the rules earlier fixes taught.
- Distill: (1) the late-game foul call is no longer repeated as a Key tendency line when the card's header already shows it
  (`_kt_html(rows, foul_shown=...)`; it goes under "more"); (2) the "a player we have played ..." subtitle is gone from
  every "Plays like" bar -- said once in a roster note with what Key tendencies show; (3) "N more, lower scores (under 75)"
  -> "N more"; (4) "Plays like" is a plain line inside the card (`details.simdet` has no border / background).
- Readability: stat labels, Off/Def labels, the jersey badge, tendency labels and scores, flags raised to 0.64-0.68rem;
  `#888` greys on the header bars -> `#5f5f5f` (3.2:1 -> 5.75:1); the "Game Plan" badge #FF6B6B -> #c2410c (was 2.6:1).
- The check used: open every <details>, then per text element compare computed font size and contrast with the nearest
  painted background (playwright, in the cloud container, on a staged brief). Roster text is now all >= 10.2px and >= 4.5:1.


## 2026-12-05 -- the same pass on the whole brief; player-tendency keys on the Personnel card

Requested: "Yes, do the same pass on the entire brief." and, mid-pass, "All of the Player Tendencies should be in the Personnel
Area." All in 87; backup of the roster-only pass is `87_before_distill_20261205.py`.
- Readability, whole stylesheet: every font-size under 0.66rem raised to 0.66rem (15 rules: card labels `.lc-t`, `.hs-l`,
  `.kd-tag`, the defense-family band, `.ktvline .src`, `.rd-h`, `.pc-src`, `.photo-note`, ...; `sup.fn` left alone), and every
  `color: #888 / #999 / #aaa` -> #6b6b6b, #777 -> #666 (12 rules). Olivet test brief: zero text elements under 10.2px or under
  4.5:1 contrast with every <details> open.
- Key tendency headlines (`_kt_head`): "Weaker:/Stronger: X (category) -- n PPP" -> "Weakest spot: x (n PPP)" / "Best spot: x
  (n PPP) -- take it away"; "Their defense is worse with him on the floor (...)" -> "(0.77 v 0.52 PPP)"; otherwise the first
  sentence / first item before " · " or "; " when that is 30+ characters, and a 95+ character line's first " -- " clause.
- `_kt_topic`: a Weaker/Stronger line groups with his other lines on the subject its FIRST item names (transition, shooting
  ...), else stays in "Where he is weaker and stronger".
- Lineup cards: `_lu_dedupe` -- a shooters / glass line already printed on an earlier card in the row becomes "Who takes threes
  and who is on the glass: same as the 'Best +/-' card."
- Player-tendency keys (95+) are all category Personnel now (they fill the Personnel and Rotations card; with 3 keys a card,
  the staff's personnel keys -- the 3-man combo, the late-game foul list -- moved to the All keys table).


## 2026-12-05 -- what the coaches look for in a post player (from the Olivet report) -- NOT built yet

Corey: "compare your key tendencies for Conner to what the coaches have said about him. Make sure to note what they were
interested in because it should be given added importance in the scores for all future players of the same type. For all post
players, they want to know which shoulder they turn to and what shot type they use when they turn that way."
The coaches' Olivet report (inputs/12_5_26 Olivet Comets @ UW-Whitewater_scout.html), the bigs:
- Schipper: notes "Pick and pop 3's | RHD | LS Jump Hook / RS turn around jumper"; keys "Stunt 1 pass away!! | Extend his catches
  off the block | Win bumps & KEEP HIM LEFT!!"
- Kretschman: "LH Driver/Post/Cutter | RS/LH in post | CRASHES GLASS HARD"; keys "NRS | Anticipate LHD | MUST BOX OUT ON EVERY SHOT!!!"
- Okello: "Physical screener and roller | Prefers LS/RH"; keys "Win bumps!! | Extend his catches"
What they ask about a big, every time: (1) which shoulder he turns to, and the shot he uses each way; (2) his driving hand
(RHD / LHD); (3) the screener read (pop / roll); (4) where he catches (extend catches off the block, win bumps); (5) the glass.
Schipper's film (Synergy strings, 20 post-ups incl. the skipped 11/30 game): left shoulder 7 -- 0 of 4 shooting (hook 2,
jumper 1, drop step 1), 3 passes out, 0.29 PPP; right shoulder 8 -- 1 of 5 + a foul (jumper 3, drop step 1 make, up-and-under 1,
to basket 1 foul), 2 passes out (both made threes), 1.13 PPP; face-up / no move 5. Matches the coaches on shot type per shoulder
and supports "keep him left". Catch depth and bumps are not in our data.


## 2026-12-05 -- BUILT: post shoulders + the coaches' focus bonus for bigs

Requested: "Yes, let's build this out." (after the note above). All in 87; backup `87_before_post_shoulders_20261205.py`.
- `_kt_post_shoulders(m, name)` (called in `_key_tendencies`): every post-up HE started (Synergy string "<#> <name> > Post-Up >
  <block> > Left|Right Shoulder > ..."), per shoulder: turns, each shot type with makes / fouls (`_KT_SHOT_NAMES`: hook ->
  jump hook, jumper, drop step, up-and-under, to the basket, layup, dunk, spin, fadeaway), passes out, PPP. Needs
  BRIEF_KT_SHOULDER_MIN (4) turns. With 3+ each way and BRIEF_KT_SHOULDER_GAP (0.30) PPP apart: "keep him to his <weaker>
  shoulder" (specific, +15); otherwise "know his move each way". Edge = the PPP gap pulled toward even (k / (k + 3), k = the
  thinner side); one-sided = the share one way x 0.5. Headline: "Right shoulder 5: to the basket / up-and-under · left
  shoulder 5: jumper / jump hook (1.40 v 0.40 PPP)" (the most-used shot each way, two when tied). Topic "Post shoulders"
  (its own group; in `_KT_ROLE_TOPICS` for Versatile Big, Post Scorer, Roll & Cut Big). It replaces 47's short
  "Post-ups: N, mostly left block: right shoulder N" line when both exist.
- `_kt_focus_bonus`: a player whose role names a Big / Post gets BRIEF_KT_COACH_FOCUS_BONUS (+10, "What the coaches ask
  about every big: ...") on post shoulders, post game, driving, setting screens and rebounding lines. `BRIEF_KT_COACH_FOCUS`
  (role word -> topics) adds other player types.
- CORRECTION to the note above: the 11/20 Saginaw Valley game is an EXHIBITION, so it counts nowhere. Without it Schipper is
  right shoulder 5 (1.40 PPP: to the basket fouled, up-and-under 0/1, jumper 0/1, 2 passes out for made threes) and left
  shoulder 5 (0.40: jumper 0/1, jump hook 0/1, 3 passes out). The "keep him left" call still holds; the shot types are 1 each.
- Olivet: Schipper 100 (in his top five and a Key to Victory), Kretschman 81 (right shoulder 5 of 6 -- the coaches wrote
  "RS/LH in post"), Hardy 77 (jump hook both ways). Okello has too few post-ups on film.


## 2026-12-05 -- what the coaches look for in a guard (Olivet report) -- NOT built yet

Corey: "Now let's do the same thing for their guards. Compare our key tendencies for Nathan Richardson to what the coaches are
asking about." The coaches' notes on the Olivet guards / wings:
- Richardson: "Driver/Shooter & creator | Super Aggressive in transition & on defense | Prefers RHD, likes to pull up on drives";
  keys "Stop early in transition | KEEP OUT OF THE PAINT | Anticipate RHD"
- Shenker: "Shooter/Driver (took 15 3's in last game) | Leaks out every possession | Transition threat"; keys "Get back & stop
  in transition | No C & S 3's"
- Howard: "LH Shooter/Driver (43% last season) | Prefers LHD | Leaks out/sprints floor in transition"; keys "No C&S 3's |
  Anticipate LHD | Must stop in transition"
- Genuise: "LH Shooter/Driver | Runs the floor hard in transition"; keys "No C & S 3's | Stop in transition"
What they ask about a guard, every time: (1) shooter or driver, and catch-and-shoot threes; (2) his driving hand and what he
does off the drive (pull up / rim / pass); (3) transition -- does he leak out / run the floor, what he does in it; (4) keep
him out of the paint; (5) how aggressive he is on defense.
Richardson's film (no exhibitions): drives right 4 of 4 (2 off a catch, 1 spot-up, 1 isolation), pulls up on 3 of the 4 (1 of
2 + a foul); 24 transition trips (43% of his possessions): to the rim 14 (6 made, 4 fouled), jumpers 0 of 5, turnovers 5,
1 leak-out; catch-and-shoot threes 4 of 6; ball screens 11, passes out of 9 (0.45 PPP). DATA GAP: 271 of 376 "Foul" results
in uww_play_calls have no points (free throws not matched to the play-by-play), so every PPP that includes fouls drawn is low.


## 2026-12-05 -- BUILT: guards (off the drive, in transition, the coaches' focus for guards) + free throws on shooting fouls

Requested: "Yes, build all 4." Backups: `87_before_guards_20261205.py`, `47_before_ft_estimate_20261205.py`.
1. **47 `_pl_match`: free throws on an unmatched shooting foul.** `_pl_ft_estimate`: result "Foul" -> 2 FTs (3 when his part of
   the Synergy string is a three), "Make N Pts Foul" -> N + 1 FT, at HIS FT% from the play-by-play on file
   (`_pl_ft_rates`, PL_FT_MIN_ATTEMPTS 5+), else his team's (10+), else PL_FT_PCT_DEFAULT 0.70. points become fractional
   (e.g. 1.7); points_source = "estimated free throws (2 at his 85%)". "Non Shooting Foul" is untouched. Fills the 271 of 376
   "Foul" clips that had no points. Changes uww_play_calls.csv for every team on the next run (Film Tagging batches untouched).
2. **87 `_kt_drive_line`** (4+ drives, BRIEF_KT_DRIVE_MIN): from his own part of every Synergy string (`_kt_segments` splits a
   string at each "<#> <Name> >"), each "Drives Right/Left" and what followed (`_kt_finish`: pull-up / rim / catch-and-shoot /
   pass / turnover, with makes and fouls). "Off the drive (4 drives): right 4 of 4 -- pull-up 3 (1 of 2, fouled), rim 1 (1 of 1)
   -- anticipate the right hand, contest the pull-up". Headline "Drives right 4 of 4: pull-up 3, rim 1". Replaces the
   uww_player_tendencies drive count and 47's "Drives right: N of N" line when it exists; leads the Driving group.
3. **87 `_kt_transition_line`** (6+ trips): lanes (with the ball / wings / leak-outs / middle / trailer, `_KT_LANES`), what he does
   (rim, pull-up, catch-and-shoot three, turnovers), PPP. Advice: rim 40%+ -> "stop the ball early and build a wall"; 3+ (or 20%)
   leak-outs -> "someone gets back with him -- he leaks out"; turnovers 20%+ -> "pressure him in the open floor". It "splits"
   transition, so "Mostly a transition player" no longer says "make him keep doing it"; leads the Transition group.
4. **Coaches' focus for guards / wings** (`_KT_COACH_FOCUS`): ball handler, shooter, slasher, shot creator, finisher -> driving,
   transition, shooting (+ ball screens / off screens / isolation / fouls by role); point of attack, wing stopper -> steals.
   "What the coaches ask about every guard or wing: ...", +10.
Olivet (test copy with the FT fix applied): Richardson -- spot-up 100, In transition 24 trips (0.67 PPP: rim 14, turnovers 5,
pull-ups 0 of 3) 100, active hands 93, drives right 4 of 4 71 (under 75: four drives, the every-time rule needs 5); Shenker --
transition 36 trips with 7 leak-outs (coaches: "leaks out every possession"); Howard -- drives RIGHT 5 of 8 (coaches: "Prefers
LHD"); Genuise -- spot-up line still says "make him keep doing it" (0.60 PPP) where the coaches say "No C & S 3's".
Player-tendency keys at 95+: 12 for Olivet now (was 8).


## 2026-12-05 -- "Film and the coaches disagree" flag; Olivet's report notes were never read (fixed)

Requested: "I want you to add a flag if the film and the coaches disagree."
- **CONFIRMED BUG (fixed, 09):** Olivet's 12/5 report has no class year (some players no weight either), so every player line
  ("#23 • Nathan Richardson • G • 6'1" • 160 lbs • ") failed the notebook's PLAYER_LINE_RE (it requires a class) and NOT ONE
  Olivet player's Player Notes / Keys to Defending reached the brief or the app (`has_scouting_report` False for all of them).
  09 now tries `_PLAYER_LINE_LOOSE` (every field after the name may be blank) when the notebook's pattern misses
  (`_player_line`). Backup `parser/Claude outputs/09_before_noclass_20261205.py`. Seen only offline -- the next parser_brief
  brings the notes in (and with them the coaches' lines into Key tendencies, source "The coaches' scouting report").
- **87 `_coach_film_flags(name, side)`** (opponent players): reads the coaches' notes + keys (`_cf_text`: uww_player_profiles,
  else uww_opponent_rosters, else the Coach rows of uww_scouting_notes) for claims the film can test, by their shorthand
  (`_CF_RX`): RHD / LHD (v his drives, 4+, that hand 40% or less), LS / RS / NLS / NRS when ONE shoulder is named (v his shoulder
  turns), "leaks out" (v 6+ transition trips with no leak-out), "pull up" (v 4+ drives with no pull-up), "pick and pop" /
  "roller" (v his roll-man plays), "non-shooter" (v 8+ threes at 36%+), "shooter" (v 10+ threes under 28%), "crashes the glass"
  (v under 1.0 offensive board per 40, 4+ games). Each flag quotes the coaches' line and states the film. Shown as an orange
  "⚑ Film and the coaches disagree -- check it on film" box above Key tendencies (`_cf_html`, `.cf-flag`); the log prints
  "Film v coaches (<player>): ...". The coaches' words are never changed. BRIEF_CF_FLAGS = False / BRIEF_CF_SHARE (0.40) /
  BRIEF_CF_MIN (4). `_KT_FILM_M` keeps each player's clips from `_key_tendencies`; `_kt_post_shoulders` returns nl / nr.
- Olivet (test, with the report's notes put into the test data by hand): Howard -- "Prefers LHD" v drives right 5 of 8, and
  "LH Shooter/Driver (43% last season)" v 2 of 13 from three; Shenker -- "Shooter/Driver" v 4 of 15. Agreeing (no flag):
  Kretschman RS / NRS (right shoulder 5 of 6), LHD (left 4 of 4), crashes the glass (5.1 per 40); Hardy LS / NLS (left 6 of 9);
  Richardson RHD (right 4 of 4), pulls up (3 of 4); Shenker leaks out (7).


## 2026-12-05 -- STL and BLK on every card; the team leader in each stat in bold

Requested: "I would like blocks and steals per game added to the list for each player. Also, bold each of the stats for the
player when they lead their team in that category." 87 (backup `87_before_stl_blk_20261205.py`):
- Header stats are now GP, MIN, PTS, REB, AST, STL, BLK, FG%, 3P%, FT% (both layouts; grids 10 columns).
- `_team_leaders(stats_df)`: per team, the leader in each stat except GP (not a race); ties share it. A per-game leader needs half
  the team's games (BRIEF_LEADER_MIN_GAMES_SHARE 0.5); FG% needs 2+ attempts a game, 3P% 1+ a game, FT% 1+ a game and 5+ in all
  (BRIEF_LEADER_MIN_FGA / _3PA / _FTA). players_for now also returns FGA_total and FG3A_total for that.
- The leader's number and label are bold purple (`.pc-lead`); `table.pc2 .pc-lead b` is the one exception to the cards'
  "no bold" rule (`table.pc2 * { font-weight: 400 !important }`, requested earlier).


## 2026-12-05 -- the transition line rewritten: what HE finished, why it rates high, where his rim trips come from

Requested after Sam Howard's line ("29 trips ... rim 20, turnovers 5"): "Can you tell me if he has the ball on these 29 trips"
-- no: Synergy credits a possession to the man who ENDS it; Howard pushed it himself on 9, ran the wings on 13, leaked out on 3,
filled the middle on 2. Then "Yes, make those changes ... I need to know why this one is rated so high ... just mention that he
gets to the rim 65% of the time ... if he is one of the players that finishes the most in transition, say 'When in transition,
they are trying to find him and he tries to get to the rim 65% of the time'". 87 `_kt_transition_line(m, name, team)` (backup
`87_before_transition2_20261205.py`):
- Headline = the main takeaway: "In transition he gets to the rim 69% of the time (29 trips, 0.97 PPP)", or, when he is a top-two
  transition finisher on his team with 15%+ of its trips, "When in transition, they are trying to find him and he gets to the rim
  69% of the time ...". The verb follows his most common finish (`_KT_TR_VERB`: rim / turns it over / pulls up / spots up for a
  three). The body: "Finished N transition trips: <lanes incl. left / right wing> -- <outcomes>".
- Edge = the BEST of four reasons, each 0-1, pulled toward even by n / (n + 5), all four printed in the score: one thing (his top
  finish 40% -> 0 ... 80% -> 1), not the team (that finish v his team's rate in transition, +30 points = 1), leans on it (his
  transition share of possessions v the team's, +25 points = 1), their target (his share of the team's transition finishes,
  20% = 1). The team side comes from the same clips table (`_KT_TEAM_OFF`, filled in `_key_tendencies`; `_kt_first_seg`).
- Advice: rim trips mostly WITH the ball -> "stop the ball early and build a wall"; mostly running the lanes -> "sprint back and
  match up -- he finishes running <the left wing / the right wing / the wings>" (a side when it has 2x the other); leak-outs /
  turnovers as before.
- Howard: 50% of his possessions are transition (team 32%), rim 69% (team 59%), 19% of the team's transition finishes (2nd to
  Shenker 24%) -> "When in transition, they are trying to find him ..."; advice "sprint back and match up -- he finishes running
  the wings, someone gets back with him -- he leaks out". Richardson (with the ball 13 of 24) keeps "stop the ball early".


## 2026-12-05 -- transition score: teammates who finish more, and transition v half-court efficiency

Requested (Richardson): "I don't believe this should have a score of 100 then since there are 2 other players that could be on
the court that they could be looking for more in transition. Also should be decreased because he is not very good at finishing in
transitions compared to the rest of his half court game." 87 (backup `87_before_transition3_20261205.py`):
- "Their target" is multiplied by his trips / the team's top transition finisher's trips (Richardson 24 / Shenker 36): only the man
  they look for most gets the full reason. Richardson's edge 0.80 -> 0.53.
- New score part: his transition PPP v his half-court PPP (possessions he finished, 8+), +/- BRIEF_KT_TR_HC_PTS (12) at a 0.40 PPP
  gap, pulled toward even for a small sample: "He finishes worse in transition than in the half court (0.65 v 1.24 PPP on 29)"
  -10. Negative parts now print "-10" (`{p_:+.0f}`).
- CONFIRMED BUG (fixed): `_kt_group` lifted a preferred lead line to the group's top score -- right for the late-game call, wrong
  for transition / driving: Richardson's line was carried back to 100 by "Used most as a transition player" (96). Only the
  Late-game fouling group inherits now.
- Richardson: transition 100 -> 88 (3rd, after spot-up 100 and active hands 93). Shenker (the most) and Howard (2nd, better in
  transition than in the half court) stay at 100.


## 2026-12-05 -- four Key tendency fixes after Richardson's card

Requested: "Yes, make all of those changes". 87 (backup `87_before_four_fixes_20261205.py`):
1. **No double bonus**: `_kt_focus_bonus` skips a line that already has "Fits his role" -- one +10 for role OR coaches' focus.
2. **A "who should guard him" line joins the subject it is about** (`_kt_adj`): transition / sprint back / leaks out -> Transition;
   closeout / threes -> Shooting; box out / glass -> Rebounding; ball screens / hedge / switch -> Ball screens with the ball (post /
   hand as before). In `_kt_group` such a folded line rides along and adds NO merge points ("nadd"; the score table says so).
3. **Film agrees with the coaches: +10** (BRIEF_KT_COACH_AGREE_BONUS). `_coach_film_flags` now also fills `_CF_AGREE[(side, name)]`
   with (topic, the coaches' words, the film) for each claim the film confirms -- hand (60%+ that way), one shoulder (60%+),
   leaks out (2+), pulls up (half his drives+), pop (half+) / roll (40% pops or less), shooter (10+ threes at 36%+), non-shooter,
   crashes the glass (2.5+ per 40) -- and every line of that topic gets "Film agrees with the coaches: '<words>' -- <film>". It
   runs before the topics / adjustments in the `_rp` block; `_rp["cfflags"]` is the same call's disagreements.
4. "p&r ball handler" added to the "Ball screens with the ball" topic, so "Weakest spot: P&R ball handler" groups with the other
   ball-screen lines.
Richardson now: spot-up 100 (role +10, film agrees with "Driver/Shooter" 7 of 16 +10), active hands 93, transition 88, drives right
4 of 4 81 (coaches' focus +10, film agrees with "Prefers RHD, likes to pull up on drives" +10); "Defenders who sprint back" is
inside the transition line. Seen: with the 09 fix in, the coaches' own lines now compete too and some score high on source alone
(Genuise "LH Shooter/Driver" 100, Hardy "LS/RH" 90) -- worth a look.


## 2026-12-05 -- the coaches' lines in Key tendencies: scored like the rest, folded into the film's line

Requested: "Yes, do that" (after: the coaches' own lines scored high on their source alone -- Genuise "LH Shooter/Driver" 100,
Hardy "LS/RH" 90). 87 (backup `87_before_coachlines_20261205.py`):
- `_kt_cand`: a coaches' line's "data behind it" is 0.50 ("the coaches' own call, not a count"), not 1.0. Its headline spells
  out their shorthand (`_KT_SHORTHAND`): "LS/RH (LS = left shoulder, RH = right hand)". Candidates carry "coach": True.
- `_rp` block: a coaches' line the film confirms gets +10 "Film agrees with it: <film>"; one it contradicts gets -10 "Film
  disagrees with it: <film>" (matched to `_CF_AGREE` / the flags by the line's text).
- It then FOLDS into the film's line on the same subject (`_kt_coach_topics` / `_KT_COACH_TOPICS`, the first subject it names
  that has a film line: post shoulders / post game, driving, transition, setting screens, shooting, rebounding): c["fold"] =
  c["adj"]. In `_kt_group` a folded coaches' line never leads the group and adds no merge points; with no film line on its
  subject it stays on its own (Okello "Win bumps!!").
- Olivet: Hardy's "LS/RH" and "NLS" ride under his shoulder line, "Physical post (Non-shooter)" under his post-up line;
  Shenker's "Transition threat" / "Leaks out every possession" under his transition line; Genuise's "LH Shooter/Driver" under his
  spot-up line. Richardson's top four unchanged (100 / 93 / 88 / 81).


## 2026-12-05 -- a Key tendency group is headed by a line about its own subject

Requested (Schipper): "His headlines of the key tendencies don't even say that he is a good 3pt shooter." His shooting group was
led by "Screener in ball screens: pops and slips" (97, moved into Shooting by `_kt_adj` because the pop is a shot), so "Real
three-point shooter: 8 of 12 (67%)" (84) was hidden under it. `_kt_group` (backup `87_before_native_lead_20261205.py`): when the
top line was moved INTO the group from another subject and the group has a line of its own subject, that line leads, keeps the
higher score ("lifted"; the score table adds "Grouped with ... -- the higher score is kept"), and the headline names the other:
"Real three-point shooter (67%) · also: Screener in ball screens: pops and slips". Not for the preferred-lead groups (late game,
transition, driving) or coaches' folded lines. The Keys to Victory copy carries the same headline and the lift row.
Also: "free-throw shooter" lines are their own topic ("Free throws"), not "Shooting" -- Rogers' "Below-average free-throw shooter"
had become the lead of his shooting group.
Schipper's threes on film (asked: "Does he only shoot 3's off of the ball screen pop?"): no -- 10 on film: spot-up 5 (3 made),
pick-and-pop 2 (1), handoff 2 (1), transition 1 (0). Box score 8 of 12 in 4 games.


## 2026-12-05 -- Key tendency grouping review

Requested: "Yes, make that change. And find any other groupings that might need to be changed as well." 87 (backups
`87_before_grouping_review_20261205.py`, `87_before_grouping_review2_20261205.py`). Found by dumping every group on both teams:
1. **Pops -> Shooting only for a popper** (`_kt_pop_share`): the screener line joins Shooting only when he pops on 2/3+
   (BRIEF_KT_POP_SHARE) of 3+ screens. Schipper (pop 3 / slip 3) now has "Screener in ball screens: pops and slips -- get a hand up
   on the pop, guard the slip before the screen is set" and "Real three-point shooter (67%) -- close out hard" as two lines. A
   second read on 40%+ of his screens adds its own advice. Robinson's "Pop 1 of 1" no longer joined his shooting.
2. **One end of the floor per group**: the group key is (subject, offense/defense, direction). Madson's "As a point of attack"
   (defense) had headed his shooting; Robinson's "As a helper", Rogers' "As a mobile big", the clutch defense line under the clutch
   offense one -- all split.
3. **One direction per group** (`_kt_dir`, `_KT_WEAK_RX` / `_KT_STRONG_RX`): a strength and a weakness on one subject are two groups
   (Howard: "Most dangerous as a spot-up shooter (1.30)" and "Takes threes but misses them (15%)"; "Weakest spot: guarded" v "Best
   spot: open"). Neutral lines join the stronger-scoring side. A bare count ("Spot-ups: ...", "Cuts: ...", "Most aggressive out
   of: ...") gives way to the line that says the strength / weakness (Shenker: "Weakest as a spot-up shooter (0.58 PPP)"), keeping the
   higher score. Not for late game / transition / driving.
4. **"Other" never groups** (Chestnut's "Solid season field-goal percentage" + "Most aggressive out of" + his weakest clock). New
   topics: "two quick ones / foul trouble" -> Foul trouble (it was under Rim protection), "Driver -- % at the rim" -> Driving,
   "Poor at the line" / "Free throws: N%" / "free-throw shooter" -> Late-game fouling, "field-goal percentage" -> Scoring.
5. **"Don't attack him late in a half"** no longer joins Foul trouble (only "attack him" does).
6. **Drawing fouls** no longer folds into the late-game call (that group is hidden when the header shows the call); its edge is now
   his rate (pulled toward 8% by 10 possessions) above 8%, +10 points = 1 -- 4% scores nothing, 16% (Madson, Marino) a lot.
7. A "who should guard him" or coaches' folded line never heads a group, and can't be the "also:".


## 2026-12-05 -- Alma: Adam Dugener's card review (two bugs fixed, two lines proposed)

Corey: "Let's look at their best player. Tell me if you think this is going to give the coaches what they need to stop him."
- CONFIRMED BUG (fixed): a late-game group headed by an offense-tagged line ("Free throws: 80% on 35 attempts -- Do not foul") was
  labelled Offense and not hidden when the header shows the call -- `_kt_group` now sets g = "late" for Late-game fouling.
- CONFIRMED BUG (fixed): "His weakest spot: no play type (0.32 PPP, 5 Poss)" -- Synergy's "No Play Type" bucket is dropped from the
  weaker / stronger dimensions (and from the stop sentence).
- Found: Alma's film covers 3 of Dugener's 7 games (11/21 Rockford, 11/22 Earlham, 11/24 Wis. Lutheran); the 11/13, 11/14, 11/18
  games have _video pages in inputs but no clips in uww_play_calls; his 41-point game (11/9 Heidelberg) has none. No coaches'
  report for Alma in inputs yet (no Player Notes).
- His threes on film (22): spot-up catch-and-shoot 6 (5 made), off screens 5 (0 made, fouled twice; 4 of 5 "to shooter's left"),
  pull-up off a ball screen 4 (2 made), handoffs 3 (1), transition 2 (0). Ball screens 16: passes out 6, pull-up three 4, rim 4,
  mid-range 1, turnover 1. Proposed (not built): a "how he gets his threes" line and a "with the ball in ball screens" line.


## 2026-12-05 -- BUILT: "His threes" and "In ball screens" Key tendency lines

Requested: "Yes build all of those." (after Dugener's card). 87 (backup `87_before_threes_pnr_20261205.py`):
- `_kt_segments_next(m, name)`: his part of each Synergy string, the NEXT player's part (who he passed to) and the points.
- `_kt_three_line` (8+ threes on film, BRIEF_KT_THREES_MIN): by source (`_KT_3SRC`) -- catch-and-shoot (a spot-up that dribbles
  first is "attacks the closeout"), off screens (+ the side, "To Shooter's Left/Right", when 2x the other), off handoffs, pull-up off
  ball screens, on the pop, in transition, pull-up in isolation -- makes, fouls drawn on threes. Headline "His threes (8 of 20):
  catch-and-shoot 5 of 6 · off screens 0 of 3 (fouled 2) · pull-up off ball screens 2 of 4". Advice: the source he makes (4+, 60%+),
  the one he uses most (30%+), "contest without fouling him" at 2+ fouls; "live with his threes" at 30% or worse on 10+. Edge =
  best of concentration (top source share) and the hot source's make rate.
- `_kt_pnr_line` (6+ ball screens, BRIEF_KT_PNR_MIN): passes out (to the roller / a spot-up / a cutter), pull-up three, pull-up two,
  rim, turnovers, rejects. Advice: pull-up three 25%+ -> "go over the screen -- he pulls up"; rim 35%+ -> "keep him out of the
  middle and wall up"; passes 40%+ -> "tag the roll" / "stay home on his kick-outs"; turnovers 20%+ -> "show or trap"; rejects
  30%+ -> "take away the reject".
- Both lead their group (Shooting / Ball screens with the ball) and keep its top score (`lifted`).
- Two bugs from the review: a late-game group headed by an offense-tagged line is g = "late" (hidden with the header call); "No
  Play Type" is never a weaker / stronger spot.
Dugener: "His threes (8 of 20): catch-and-shoot 5 of 6 · off screens 0 of 3 (fouled 2) · pull-up off ball screens 2 of 4 -- don't
leave him on the catch, contest without fouling him" (100); "In ball screens (16, 0.94 PPP): passes out 7, pull-up three 4, rim 3 --
go over the screen -- he pulls up, stay home on his kick-outs" (89).


## 2026-12-05 -- "Draws a shooting foul" is a key tendency only when it is a lot

Requested: "What do you think coaches are supposed to do with 'Draws a shooting foul on XX% of his possessions'. Unless a player
draws an absorbent amount of shooting fouls, I don't think it needs to be a key tendency." 87 `_rp` block: the line is DROPPED when
his rate, pulled toward a typical 8% by 10 possessions, is under BRIEF_KT_FOUL_DRAW_MIN (15%); at or above it an opponent's line
gets "hands back and wall up -- he gets to the line" (+15, it says what to do). Olivet and Alma now have none; on our side only
Madson (41 of 254) and Marino (16 of 101) keep it.


## 2026-12-05 -- "Get the ball inside before shooting threes" needs a real gap; otherwise "Against their <defense>: ..."

Requested (Alma): "I don't think that the header and bullet points 2,3 and 4 are actually important because I'm not sure that we do
anything different than what their previous opponents have done. And I'm not sure that we are much better inside than outside.
Alma plays Man-to-Man 99% of the time on defense, Twins Right and Grunewald are the important bullet points here." 83 (backup
`parser/Claude outputs/83_before_inside_key_20261205.py`):
- The inside / outside key ("Get the ball inside ..." / "Let it fly from three ...") is written only when BOTH points-per-shot gaps
  are at least KTV_INSIDE_MIN_GAP (10 points per 100 shots): against them AND for us. Alma: 15 against them, 9.7 for us -> not
  written.
- Otherwise, when they have a base defense and our film has plays / players that beat it: `_ktv_def_key` writes "Against their
  man-to-man: run Twins Right, get Grunewald shots" -- the base-defense sentence and the `_ktv_best_within` bullets against that
  defense only (no shooting splits, no "X shoots better inside"). Headline = the best play or action + the best player ("run X",
  "use the X", "get X shots"). Impact 0.15 + best PPP edge / 2, confidence = our possessions against it / 60. Alma: 66.8.
- `_ktv_best_within`: a play call and an action on the very same possessions ("Motion -- Zoom" and "the Zoom") are one bullet.


## 2026-12-05 -- "Feature our best look" picked Twins Left on a tie-break (fixed)

Corey (Alma): "Is this really our best play call?" -- "Feature our best look: Twins Left (Ball Screen)", 0.82 PPP v our 0.80. 83
section G (backup `83_before_best_look_20261205.py`): looks were sorted by what THEY allow on the look's action only; Twins Left,
Zona and Isolation all run the Ball Screen (Alma allow 1.19), so the tie went to the most possessions (Twins Left 11). Now each look
scores our edge + their edge, each pulled toward even by KTV_LOOK_SHRINK (6) possessions; ours must be positive after the pull, and
a look whose action they have too few possessions on (KTV_LOOK_MIN_POSS) counts 0 on their side instead of being dropped. The
reasoning ends "Next best: <look>, <PPP>". Alma: Zona (1.29 PPP on 7, built on the Ball Screen) 80.2; then Isolation (1.13 on 8),
Motion -- Zoom (1.50 on 6, their side untested). Twins Right (1.67 against man-to-man) has under KTV_BEST_LOOK_MIN_USES (5)
half-court uses, so it is not a candidate here (it leads "Against their man-to-man").


## 2026-12-05 -- "Funnel them into their worst high-volume looks" -> one coverage call per look, players named

Corey (Alma): "How are we actually supposed to make the opponent run these things?" -> "Yes, build that." 83 (backup
`83_before_funnel_20261205.py`): the section-30 key is split into one key PER LOOK (KTV_FUNNEL_PER_LOOK = False restores it), each
headed by a coverage call (`_KTV_FUNNEL`, by play type) that names the players who miss on it (2+ shots, at or under the look's
rate + 5) and the exception who makes it (4+ shots, 5+ points over the team's overall shooting) -- `_funnel_head`:
"Live with the roll man: hedge or trap the ball, let Guerrazzi (2 of 7) and Malpass (0 of 2) finish" (75.5); "Switch or go under
handoffs to Sykes (1 of 6) and Bradley (1 of 4) -- except Dugener (6 of 11): stay attached to him" (75.9). Calls for ball handler
(go under / make him shoot), spot-up (help off), isolation (no help), post-up (play behind, no double), off screen (go under), cut
(stay home). The reasoning (who, shot mix, who feeds it, against us this season) and the "left out when our own defense points the
other way" rule are unchanged (`_act_key` per look). `_act_detail` now also returns the per-player dict.


## 2026-12-05 -- a minimum sample before a player tendency becomes a Key to Victory

Requested: "Yes." (to requiring a minimum before a player tendency is promoted -- Alma's "Williams: Mostly a spot-up shooter (50% of
his possessions, 0.00 PPP)" at ~10 minutes a game, "Rodich: ... gets to the rim 100% of the time" on 8 trips). 87, the
player-tendency injection before the KTV merge: the player must average BRIEF_KT_KTV_MIN_MPG (15)+ minutes; the line's own "Data
behind it" must be BRIEF_KT_KTV_MIN_DATA (0.60)+ of 1; and it must say what to do (a line with no instruction -- Collins' "His
threes (5 of 15)" -- stays on his card only; the late-game call is exempt). Alma: 2 player keys remain (Bradley's ball screens,
Dugener's threes). Note: the test data on F: is now Alma's, so an Olivet test run has no opponent box scores.


## 2026-12-05 -- Alma's Intangibles card: four-factor keys get an end of the floor; empty context keys stay off the cards

Corey (screenshot of Alma's Intangibles card: "Close the shot-quality gap (eFG%)", "Win the free-throw battle", and "Scoring/pace
context" with nothing under it): "Look at these:".
- CONFIRMED BUG (fixed, 87): the KTV cards were built from every key, including ones the parser marked brief_eligible False
  ("Scoring/pace context", a synthesized Game Plan line) and ones with no reasoning and no evidence. They never go on a card now.
- CONFIRMED CHANGE (83 four-factor keys, backup `83_before_ff_category_20261205.py`): category is Offense or Defense, not General:
  our side of the gap is our offense against their defense (midpoint EU), theirs is their offense against our defense (ET); the one
  further from a typical rate (KTV_FF_NORMS: eFG 50, TOV 17, ORB 29, FTR 32 -- not the matchup's own mean, which sits exactly
  halfway between EU and ET) in the direction of the gap decides. The reasoning adds the four raw rates:
  "We shoot 47.4% eFG and Alma allow 45.1; Alma shoot 51.6 and we allow 53.2." (`ktv_four_factors` returns "_raw".)
  Alma: shot quality -> Offense (Alma's defense holds teams to 45.1% eFG and we shoot 47.4%), offensive rebounding ->
  Offense, free-throw rate -> Offense, turnovers -> Defense.


## 2026-12-05 -- the shot-quality four factor becomes specific shot keys (or no key)

Requested: "It can be a key if there are specific things you can tell coaches about how to take better quality shots against their
defense or to make them take less quality shots when they're on offense. That's the main goal of this whole scouting report." 83
(backup `83_before_shot_quality_20261205.py`): the eFG four factor no longer writes "Close the shot-quality gap". `ktv_shot_quality_keys`
reads the Synergy string of every shot on file (uww_opponent_prior_games_pbp: their shots and every team's shots against them;
uww_pbp_events: ours) and classifies each (`_ktv_shot_kinds`): zone (rim / short / mid / three), open or guarded three,
catch-and-shoot or pull-up, the play type. A kind counts with KTV_SQ_MIN_SHOTS (10)+ shots and KTV_SQ_GAP (0.15)+ points per shot
from the overall, ranked by gap x sqrt(shots), one per family (`_ktv_shot_edges`). Wording per kind in `_KTV_SQ_LAB`.
- Offense: "Better shots against Alma's defense: attack the ball screen, find the roller" -- teams score 1.20 / 1.38 / 1.12 points a
  shot against them on the ball-screen handler / roll man / cuts (0.90 overall), with our own number on each.
- Defense: "Make Alma take worse shots: get back in transition, give them shots off screens" -- their best (transition 1.22,
  putbacks 1.38) and worst (off screens 0.27, guarded threes 0.76) against their 1.03.
Neither has anything specific -> no shot-quality key (Team Comparison still shows the gap). KTV_SHOT_QUALITY_KEYS = False -> neither.


## 2026-12-05 -- the shot-quality keys are their own subject in the KTV merge

Corey: "This is kind of a weirdly combined Key to Victory" -- 87's `_ktv_merge_related` folded "Slow the game down" (pace, both
teams' fast / slow games, transition PPP) into "Make Alma take worse shots: get back in transition, ..." because the word
"transition" put both on the "tempo" subject. Both 87's merge topics and 83's `ktv_topic` now give "better shots against" /
"take worse shots" headlines their own subject ("shot-selection", Offense / Defense side), checked first. Alma: the two keys are
separate again ("Make Alma take worse shots ..." 90, "Slow the game down" 71).


## 2026-12-05 -- Synergy links: banked games lost their play ids; the close-out key gets links

Corey: "These need synergy edits:" (Alma's "Take away their go-to play call: Set #1" and "Close out on Dugener at the three-point
line" had no "watch in Synergy" arrows).
- CONFIRMED BUG (fixed, 46 ~2557, backup `46_before_bank_iid_20261205.py`): the banked-game writer (every BANK_GAMES / ADD_GAMES
  game, every run) rebuilt inputs/_bank/<gid>_lineups.csv WITHOUT the "iid" column, erasing the play ids `_syn_backfill_iids` had
  saved -- so 47 `_syn_attach_iids` gave Alma@Earlham (11/22) and WisLutheran@Alma (11/24) no synergy_iid, and Set #1 (all 19 of
  its clips there) had nothing to open. It writes "iid" now. The two files were repaired in place from their saved
  _boxscore_data.json (222 and 244 play ids); the next parser_brief / parser_models run attaches them to the clips.
- 83 close-out key: "Dugener 50% on 52 threes, against Alma's 33.9% as a team." links to his threes on film, and "Teams shoot X%
  from three against us." to every three taken against us (`_ktv_link`, matched on the clip's last Synergy segment).


## 2026-12-06 -- Alma brief review, items #1-16 fixed

Corey asked for a full read of the Alma brief; items #1-16 (wrong / bugs) were then fixed. #6 ("Alma clutch table missing rows")
was a misread on my side (my text dump filtered out the result rows) -- the table was complete.

- **#1 stale records** (banner 3-2 / 4-3 the night both teams played). 02 `_schedule_fresh` now re-reads a saved schedule
  live whenever it lists a game dated before today with no result (`_schedule_has_unscored_past_game`), whatever its age.
  87 `_sb_fill_results` also fills any still-missing result from the box score (uww_pbp_box_score / opponent prior-games box)
  before the record, streak, recent games and "Teams like us" are built -- prints `[schedule] result filled from the box score`.
  Neutral-site games print "N: Rockford" and count as neutral, not away.
- **#2 surnames**: `uww_surname()` (defined, guarded, in 47 / 83 / 87) keeps particles and suffixes ("St. Martin",
  "De La Cruz", "Smith Jr."). Every `.split()[-1]` surname in 47/83/87 now calls it; 86 `_gp_last`, 87 `_pcs_sur` / `_sur`
  too. Sentence splitters in 83/87 no longer break after "St." / "Jr." / "Sr." / "Mt." / "vs." (that is what turned
  "St. Martin shoots..." into "Martin shoots...").
- **#3 last-season film on player cards**: 87 `_pcc_all` is this season only (BRIEF_THIS_SEASON_ONLY, same rule as 47
  season_play_calls); `_pcc_all_seasons` keeps every season for the head-to-head film. Madson: 14 of 48 -> 6 of 23.
- **#4 / #5 wrong fives**: 47 `_pl_check_fives` (after the export lineups) clears both fives on a clip when a five does not
  have five names or the player on the play is in neither five, then tries Synergy's own possession five for that clip
  (`_syn_attach_lineups`) and checks again. On the 12/5 data: 178 cleared, 138 refilled correctly from Synergy (Rockford@Alma had
  Earlham's players as Rockford's five on 112 clips -- root cause in the pbp lineup attach NOT found; this guard catches it),
  ~40 left blank (Earlham's Synergy lineup file is empty). lineup_source says "dropped: ..." / "Synergy (play-by-play five was
  wrong)"; 50 `_trk_fill_lineups` skips "dropped" clips. 87 `_clutch_tbl` drops a "clutch" clip whose own clock says first
  half or > 5:00 (Hope clip 185 "H2 7:29"), and the clutch table is in game order (half, clock), not clip number.
- **#7 Plays like / Comparable players**: 76 fills the upcoming opponent's position / height (live roster page) and
  Starter / Bench (box-score starts) before the comparison rebuild. 87 `_cmp_ok`: a comparison is printed only with evidence
  0.7+ (BRIEF_COMPARE_MIN_EVIDENCE) and positions that aren't opposite (G vs F/C); the table shows their player's position.
- **#8 / #9 definitions**: Min/G (lineups) = minutes / team games on file (what the code always did); PPG difference = what
  one factor is worth a game in this matchup.
- **#10 Teams like**: 84 "alike" only for categories at distance <= STYLE_ALIKE_MAX (0.6); 87 lists a team only at
  BRIEF_STYLE_MATCH_MIN (50)+ match, else "None is a close match yet (the closest ... is 44 of 100)". No empty card.
- **#11** late-game FT lines: "shoots 25% from the line (2-8), 38 points worse than ..." with source "Box scores: season free
  throws" (`_ktv_src`).
- **#12** 83 `rebound_pairs`: a missed free throw that is not the last of the trip (ft_num < ft_total) is not a rebound
  chance (it was pairing with the dead-ball team rebound: "50% offensive rebound on missed free throws"). The by-kind line
  now says whose rate it is ("By the kind of miss, we secure ...").
- **#13 names**: 47 `_pl_merge_spellings` splits "<call>-<piece>-..." into the call + actions when the first piece (or a call it
  starts with) is a play call on its own ("Motion-DS-Cobra-Punch", "Gold-Flip", "Twins Right-Twist"); actions that differ
  only in capitals take one spelling (mixed case wins). 47 `_pl_name_spellings` gives clip players the play-by-play's
  capitals when the letters are identical ("Mcewen" -> "McEwen", "Jr Lukenbill" -> "JR Lukenbill"). 87: more two-word mascots
  ("Polar Bears", "Student Princes", ...); Synergy's "1 Pts" / "0 Pts" results print as "Free throws (N made)".
- **#14** 86 `lineup_play_calls` ("What they run") counts only the unit's own possessions with the ball (it counted defensive
  clips -- "Ripon Motion #1" under our five) and never a call naming the other team; 87 `_unit_clips` skips those calls too.
- **#15** Built from: codes for the same team on the same date print as one game (label only; clips and Film Tagging untouched).
- **#16** 87b: the starters card ("Starters" + pc2 table) counts as the roster section; the player-tendency keys 87 adds
  (`_SB_BRIEF_ONLY_KEYS`) count as present.

Verified offline (harness ~/brieftest/runrolea.py + 87b; extracted-function tests for 47's five check, Synergy refill,
dash split, action capitals and name spellings). 47 / 76 / 84 / 86 changes need a parser_brief run to reach the data:
"Runs it" names, the rebound table's free-throw row and the "What they run" column update then. Film Tagging: saved answers
are untouched; an open batch may show corrected / blank lineups after the next models or tagging run.
Files: 02, 47, 50, 76, 83, 84, 86, 87, 87b, CLAUDE.md (backups in parser/Claude outputs/*_20261206.py).


## 2026-12-06 -- Alma review items #17-29: one possession rule, one baseline, one number per thing

Corey's decision rule: "the coaches need tendencies and not all games will be tagged" -> every yardstick is ALL FILM.

- **One possession rule** `uww_is_possession(df)` (guarded copies in 47 / 83 / 87): points known and not a Synergy "Non
  Possession" -- unless that non-possession still scored (bonus free throws). `uww_is_transition(df)`: the coaches' situation
  OR Synergy's play type. Used by 47's summaries and offense breakdown, every 83 pool (_mc, _ktv_act_clips, _ktv_all_poss,
  _hc) and 87's tables/cards (play-call table `_nonp`, lineup clips, points-allowed cards).
- **One baseline** 47 `uww_team_baselines.csv` (team x end offense/defense x pool all/half court/transition, this season, all
  film) + `team_baseline(team, end, pool)`. 47 summary `team_ppp` = that all-film value (was the tagged pool: Alma 0.77);
  summary `uses`/`ppp` count possessions only (fouls_drawn still every clip). 87 `_tb()` reads the table (rebuilds it from
  _pcc_all when missing) for the offense cards' average, the Tempo card's transition line ("1.00 PPP in transition (49 Poss)"),
  and the lineup cards' "team" numbers (they were the tagged-and-five-known pool, not crossed teams as first reported).
  Lineup PPP now uses every possession on film with the five known, tagged or not.
- **83**: "Feature our best look" says the look is counted in the half court ("1.29 PPP (7 Poss) on Zona in the half court");
  the shot-quality keys speak eFG% ("Teams shoot 60% eFG against Alma on the ball-screen handler"), never "points a shot";
  "against man-to-man we have scored" = every possession against it; "Attack their weakest look" uses the all-film averages.
- **#20 tempo**: no separate "Push the ball in transition"; one key (category Intangibles) from both ends -- both teams gain
  -> "Transition decides it: run after our stops, sprint back after our misses"; only us -> push; only them -> slow it down
  (pace reasons only ride with that one). KTV_TEMPO_MIN_GAIN 0.05.
- **#21** the full situation > formation > play call table is labelled "tagged possessions only".
- **#23 press**: verdict by PPP, turnovers included -- Alma: "turnover rate +11.0 ... but they score 0.88 PPP against it and
  0.75 without it -- don't press them for turnovers". Card adds "0.88 PPP pressed v 0.75 not". Best/worst defense family on the
  good-at / struggle cards must be 0.05+ off the same tagged pool's average (UWW's "struggle with Press 0.82" is gone).
- **#24** More keys: a row is dropped when any action it names is already a key's subject (letters match: Hand Off = handoffs).
- **#25** "Counter with" needs the five to be even or better season-wide and says both numbers; the 3-man table picks from the
  same numbers as the cards (no garbage-time / Feature-bar filter -- the Feature key keeps its own bar in 83).
- **#26 rebounding**: team rates in the box-out / crash keys are box-score ORB% (`_ktv_box_orb`, the four-factor number);
  `rebound_pairs` leaves a dead-ball team rebound unpaired (pairing rate 36% -> 33.5%, box 33.0%). For Alma the box-out key no
  longer fires (33% < REBOUND_RULES crash_rate 35).
- **#27** "What Alma will play against us" ball-screen line reads the same uww_screen_coverage_summary rows as their Defense
  section (per screen).
- **#28** the ball-screen line carries where they were set ("27, 0.96 PPP; high 17, side 10") and the partial "Ball screens:
  side/high" and "Most aggressive out of: ball screen" lines are not added when it exists.
- **#29 / #40** season-average keys are off (KTV_SEASON_AVG_KEYS = True brings them back); Team Comparison keeps the table.
- **Safety net** 87b "numbers": a play call quoted with the SAME possession count as its table row but a PPP 0.05+ away, or a
  team's "overall" for one end printed as more than one value -> problem. Run on the 12/5 brief it flags Alma's offense
  (0.77, 0.88); on the harness build only the stale 0.77 from the old summary remains (goes on the next parser_brief).

Verified with the harness (83+87+87b) and extracted-function tests of 47 (_pl_team_baselines, _pl_summarize: Zona 8 poss,
1.12, team 0.85 = the table). 47 needs a parser_brief run before its numbers reach the CSVs.
Files: 47, 83, 87, 87b, CLAUDE.md (backups parser/Claude outputs/*_20261206.py).


## 2026-12-06 -- Alma review items #30-37 (confusing wording, two scoring scales)

Corey: "Do all of the recommendations". All general rules, no opponent-specific code. Files: 83, 87, 87b (backups
parser/Claude outputs/*_p30*_20261206.py).

- **#30 headlines say the conclusion** (87 `_kt_head`): threes -> best split (3+ tries, 45%+) and worst (3+, 34% or less):
  "Three-point threat on the catch (5 of 6) · 0 of 3 off screens", else "Misses threes on the catch (2 of 8; 5 of 15 in all)";
  ball screens -> "Ball screens (27, 0.96 PPP): a passer first (13 of 27 passed out), then 6 to the rim"; drives -> "Drives left
  (9 of 12), mostly to the rim (8 of 12 drives)". Counts now go IN FRONT of their label in the lines themselves (`_kt_cnt`,
  `_kt_kind`): "3 pull-up twos (0 of 3)", "6 at the rim", "13 passes out" -- "pull-up two 3" read like "two-three".
- **#31** clutch card (offense sections, both teams): number = every clutch possession; "Most-run: Set #1, 2.00 PPP (4 Poss)" on
  its own line with that play's own numbers.
- **#32** KTV detail: "The coaches' own words" only for a staff source (Keys to Victory / Coach Notes / Team Strengths); a
  computed line says "Built from <source>, not the coaches' words". A key with no score says "Not scored on its own" once (no
  "Score: --" with a 61 under it).
- **#33** 83's inside/outside key evidence is eFG% (was points per shot). 87b flags any "<n.nn> (points) a/per shot".
- **#34 our players in our voice** (87 `_attack_him`, `_kt_head`, `_stop_him`; `_KT_CTX["opp"]` set by `_kt_ingest` /
  `_key_tendencies` so `_kt_cand` knows the side): on a UWW card "Best spot ... -- get him there", "Teams score most on him",
  "Our defense is worse with him on ... expect teams to make him part of every action", "Foul-prone ... expect teams to go at
  him", "As a helper: teams pull him off ...", "Stronger:" (no "don't give him these"), and never "Our fit".
- **#35 merges**: 87 `_side` reads "crash the / offensive glass / offensive rebound" as OUR offense (the word "crash" had made
  "Crash the offensive glass" a defense key and folded it into the box-out key); a player-tendency key merges only with keys
  naming the same player. 83 close-out key: "Teams shoot X% from three against us" moved from its reasoning to its evidence.
  83 `_ktv_shot_edges` ranks by gap x shots (was gap x sqrt(shots)) -> "Make Alma take worse shots: get back in transition,
  give them guarded threes" (0.76 on 63) instead of shots off screens (11).
- **#36 one scale**: a player tendency on the KTV list is scored like every key (83 ktv_priority shape): source 20
  ("Player Tendencies" added to KTV_BRIEF_RULES source_points) + 40 x edge + 15 x data + 15 (says what to do) / 8; the card's
  role / focus / grouping bonuses stay on the roster card (`_KT_KTV_PARTS` shows the parts when opened). At most
  BRIEF_KTV_PLAYER_PER_CARD (1) player-tendency key per KTV card. Alma: Dugener 82 (+merge 86), St. Martin 86, Bradley 65 (were
  100 / 100 / 100); Personnel card = combo 92, Dugener, late-game fouls 82.
- **#37** the "Four Factors ranking" definition now describes Team Comparison (priced for this matchup) and points to the app's
  dialog for Oliver's fixed 40/25/20/15.

Verified with the harness (~/brieftest, 83 + 87 + 87b): no errors; brief check only flags the stale 0.77 (clears on parser_brief).


## 2026-12-06 -- Alma review items #38-53 (sample sizes, non-advice lines, repeats, our defense, nine new pieces)

Corey: "Fix 38-44 as well" / "Also do 45-53, but make sure that they are general rules and not just hard coded for Alma."
Files: 83, 86, 86b, 87, 87b (backups parser/Claude outputs/*_p38*..p49*_20261206.py). 86 / 86b output reaches the brief on the
next parser_brief run (the harness doesn't run them; 86's foul list and contest rows were checked on their own).

**#38 sample sizes**
- 87 `_kt_group`: a Key-tendency group's score stops at 40 + 60 x the data behind its lead line (BRIEF_KT_CAP_BASE), shown in the
  breakdown ("Small sample ... the score stops at 64"); coaches' lines are exempt. "Used most as a ..." uses that play type's own
  possessions (Williams 100 -> 64). Unmeasured edge / count = 0.25 (BRIEF_KT_UNMEASURED; coaches' lines stay 0.50). "2 clutch
  possessions" now reads as a count. Lines ending "-- Neutral" are not tendencies.
- 86 foul list: clean small sample needs 6 attempts (GP_FOUL_SMALL_FTA, was 4), and any foul / don't-foul call needs the player on
  the floor for 10% of their clutch possessions when 8+ are on film (GP_FOUL_LATE_MIN_SHARE / _POSS). Malpass drops off.
- 87 clutch flag: 8+ clutch possessions (BRIEF_CLUTCH_FLAG_MIN_POSS), pick on PPP pulled 5 possessions toward the team.
- 87 lineup "Best points per possession" card: 12+ possessions (BRIEF_LU_PPP_MIN_POSS), 10%+ of floor time (BRIEF_LU_PPP_MIN_SHARE),
  ranked on PPP pulled 8 possessions toward the team's offense.
- 83: "Know their best play call" needs 6 uses (KTV_BEST_CALL_MIN_USES); situation keys print our PPP only with 5+ possessions
  ("We have only 3 tagged possessions after timeouts on defense so far"); "best with" calls need 3+ (_KTV_WITHIN_MIN).

**#39 lines that aren't advice** (87): weaker/stronger spots only by play type, shot zone, drive (shot clock only as weaker);
"His team's five when he finished" only when one shape is 0.15+ worse on 10+ possessions; "Defense they played with him on" only
when two can be compared; "(no jersey)" never printed as a defender. 86b / 83 / 87 2-for-1 "Attack" needs 1.0+ fouls per 40 over
their late-half rotation or 2+ fouls in 2-for-1 spots (TWO_FOR_ONE_ATTACK_MIN_GAP); "Avoid" needs a foul rate at or under it.

**#40** 83 bare four-factor keys need 1.0+ PPG (KTV_FF_MIN_PPG); free-throw keys 5+ FT per 100 shots apart (KTV_FT_MIN_GAP) or a
named player; "Force turnovers" 2+ points (KTV_TOV_MIN_GAP). **#41** 87 good-at / struggle cards name a defense family only when
the OTHER team plays it 15%+ (BRIEF_OTHER_DEF_MIN_SHARE, 20+ tagged). **#42** = the 2-for-1 gap above.

**#43** 87 `_ktv_one_per_subject` (after the merge): one key per subject (ball screen, roll man, handoff, transition, post-up, cuts,
off-ball screens, isolation, putbacks -- named in the headline outside brackets) per end; a listing key loses the item (and its
sentences), a single-subject key folds into the owner, a key that LEADS with the subject keeps it. Changed headlines go to
_SB_BRIEF_ONLY_KEYS. BRIEF_KTV_ONE_KEY_PER_SUBJECT = False turns it off.

**#44** our Defense section: best / worst by Synergy play type with 10+ possessions (BRIEF_OUR_DEF_MIN_POSS); the detail now has
"What scores on us, and how much <opp> uses it" (PPP allowed v our average, and the share of THEIR possessions of that kind) and
"How we have guarded screens".

**#45-53**
- 83 new keys (each with its own bar): **Break their press** (25%+ of their TAGGED defensive possessions pressed; types, our TO%
  pressed v not, who held on to it) -- replaces "Handle their press"; **Beat their <coverage>** (one coverage 30%+ of 8+ tagged ball
  screens; PPP allowed, their big on the floor for it, how we do against it, our screener reads 3+, a coverage -> answer table
  _KTV_COV_ANSWER); **When <scorer> sits** (15+ possessions each way, 0.10+ apart); **End of halves** from uww_two_for_one_plan
  (4+ chances; team fouls only when they are in the bonus most of the time); **Go at their bigs early** (a big at 5.0+ fouls per
  40 in 10+ minutes; our post-up / roll-man PPP and finisher). 83 / 87 side cues know "break their press / beat their / go at their bigs".
- 86 **shot quality by contest**: real rows from Synergy's Open / Guarded tags (20+ shots) with eFG% and what we allow; the brief's
  table shows the detail.
- 87 **"Before you read"** block under the banner (not in a team analysis): film coverage (a warning under half their games
  tagged: untagged games on file, games not exported), recent form (last 3, scoring change 5+, rotation changes: new / lost
  starter, 6+ minute moves, a 10-minute player missing the last 2), last meeting within a season (result, % of points still on
  each roster, tagged possessions).
- Not built (no data yet): #54-60 as listed.

Verified with the harness (83 + 87 + 87b): no errors; the brief check flags only the stale 0.77.

## 2026-12-06 -- late-game foul key: header only on the card
Corey: "When this is a Key To Victory, do not include any of those bullet points in the card. Instead, just put their FT% after
their names in the header." 83 writes "Late in games: foul St. Martin (25%), Dudas (44%) and Guerrazzi (52%); don't foul X (90%)";
87 prints no reasoning under a "Late in games:" key on the KTV card (it stays in the All-keys table and the app).

## 2026-12-06 -- "Attack their combo / lineup" keys say what the unit is bad at and how to attack it
Corey: "When we are recommending attacking a combo, we need to talk about what they have been bad at and how we can actually attack
them." 83 `_ktv_attack_unit(players, label)` (used by "Attack <opp>'s <trio> combo" and "Attack lineup of <five>"; replaces
_ktv_lineup_bullets there): with every one of them on the floor -- their defense (PPP allowed v their average, play types teams score
0.15+ over it on, KTV_UNIT_MIN 3+ Poss, turnovers they don't force) and their offense (PPP, turnover rate 5+ points over, worst play
types, the defense family that hurt them most); then how we attack: each weak play type with OUR PPP on it (5+) and our finisher,
the defense that hurt them when we play it (5%+ of our defense), pressure when they turn it over. The headline carries up to two of
those ("Attack Alma's Dugener, Sykes, Bradley combo: go at the ball screen, play man-to-man").

## 2026-12-06 -- player-tendency keys: three short lines on the KTV card
Corey (Dugener's card): "This again is too much information in the Keys To Victory card. Just say his overall 3PT %, what plays and
actions he is best at." 87 `_ktv_player_lines(player, topic)` replaces the card body of a Player Tendencies key (the full tendency
and anything merged into it stay on the roster card and in the All-keys table): (1) his season number for the subject -- shooting
3PT M of A (%), attempts a game; foul trouble fouls per 40; late-game FT%; otherwise PPG and FG%; (2) "Best plays" and (3) "Best
actions" he finishes, BRIEF_KTV_PLAYER_MIN_POSS (3)+ possessions, by PPP, two each. `_KT_KTV_META` keeps headline -> (player, topic).
- (12/6, follow-up: "Are those the best plays and actions where he gets his 5 of 6 catch 3's from?") When the headline names a KIND
  of three ("Three-point threat on the catch"), lines 2-3 count only those threes (same source rules as _kt_three_line), makes of
  attempts by play call and by action, and say how many of them have a play / action tagged.

## 2026-12-06 -- player-tendency KTV cards in Corey's format, untagged flags + red arrow to Film Tagging
Corey's example: "Dugener is a three-point threat (49%, 28/57) and very good with catch-and-shoot threes (83%, 5/6)" / "Be aware of
when they run Horns #1 (1/1), Knicks Motion (1/1) and Stagger (0/1)." [3 plays untagged] / "Be aware of when he is catching off a
ball screen (1/1)" [5 actions untagged] -- flags, not brackets, and a red arrow to Film Tagging with those plays ready to tag.
- 87 `_ktv_player_card(player, topic, head)` -> (sentence, bullets): shooting = season 3PT (threat at 36%+) + the headline's kind
  of three (very good 45%+, struggles 34%-); foul trouble = fouls per 40; late call = FT%; else "<surname>: <headline>". Bullets:
  plays and actions over those threes (makes/attempts) or over his finished possessions (PPP, 3+), then `_ktv_untag_flag`: a red
  pc-flag "N plays/actions untagged" (tooltip says how many can be opened) and an a.ktvtag red arrow per Film Tagging batch
  (data/play_tag/*/review.json "game" = "<date>|<game_code>") linking ?page=analytics&atab=film&ftg=<slug>&ftc=<clip numbers>.
  The card sentence is registered in _SB_BRIEF_ONLY_KEYS.
- streamlit_app.py Film Tagging: `ftc` narrows the chosen batch to those clips (saved ones already hidden), sets Situation to All,
  "Show the whole game" clears it; the link's (game, clips) are remembered in session_state["_ftc_for"] so picking another game
  never applies them to it; choosing "choose a game" drops ftc too.
- (12/6, "put a purple arrow right after (49%, 28/57) and (83%, 5/6) and take them to Synergy edit for those") the card sentence is
  HTML: a.ktvclip (_ktv_watch on synergy_iid) after his season 3PT -- every three of his on film this season -- and after the kind of
  three -- exactly those shots. The plain-text sentence goes to _SB_BRIEF_ONLY_KEYS.

## 2026-12-06 -- "Attack their combo / lineup" cards in Corey's format
Corey: "Alma's Dugener, Sykes, Bradley combo struggles on offense. * They are the worst of Alma's 3-man combinations (-30 +/- in 46
minutes) because of their offense scores 0.49 PPP less than the team average. * They struggle most when they run the ball screen
(0.00 PPP in 7 Poss), especially when teams did ____." -- no line about the end they are good at, no "play man-to-man"; "tell them
what previous teams did to Alma to defend their ball screens".
- 83 writes unit_players / unit_pm / unit_min / unit_kind on the combo and five keys (_KTV_COLS; the csv is reindexed to it) and no
  longer suggests "play <defense>".
- 87 `_ktv_unit_card(row)` builds the KTV card: sentence by weak end (0.10+ PPP worse than the team, 5+ Poss); "worst of ... because
  ..."; the worst play type on the weak end (3+, 0.15+) with "especially when teams ..." (tagged coverage 2+, else Synergy's "Defense
  Commits" split for ball screens); for a ball screen, what every team did against ALL their ball screens (second defender v stayed
  home, tagged coverages) + red flag "N coverages untagged" with the Film Tagging arrow; a turnover bullet; on a weak defense, the
  play type it defends worst and what we score on it.
- (12/6, follow-up) the team-wide ball-screen line left the combo card ("related to how the entire Alma team handles ball screen
  coverages ... that should be it's own key"). 83 new Defense key "Send a second defender at their ball screens" / "Stay home on
  their ball screens" (their P&R / handoff possessions on film, 20+; Synergy "Defense Commits" v not, 8+ each, 0.15+ apart; tagged
  coverages; who finishes most), card_flag = "bs_coverage" -> 87 adds the untagged-coverage flag + arrow to its card. The combo
  card's untagged flag now counts only the unit's own possessions of that play ("only include the untagged flag if there are some
  ball screens that are untagged with these 3 on the court").
- (12/6, "How do we still have 7 coverages untagged? ... we need to be able to see them in the film tagging section of the app (if
  available) or in a synergy edit") The 7 are WisLutheran@Alma (11/24) ball screens the coaches saved with play call + action and
  the Actions table's coverage left blank. Every untagged flag now also has the purple Synergy-editor arrow on exactly those plays;
  the red Film Tagging arrow still only for clips in a batch; the tooltip says how many were saved without the field and how to
  reopen them. 55c REOPEN_PLAYS accepts "coverage-missing": every saved ball-screen / handoff play with no coverage in the upcoming
  opponent's games goes into the game's fix batch.

## 2026-12-06 -- flagged clips go back into Film Tagging automatically (brief -> parser_models)
Corey: "Is there an easy way to put those clips back into the app when they are flagged as something to fix in a scouting report?"
-> build the fix-list version; "put in a print statement that says if I need to run the parser_models notebook".
- 87 `_ktv_untag_flag` records every flagged clip the coaches already SAVED (in no batch, decode_quality not Untagged) in
  globals()["_SB_RETAG_ROWS"] (reset each build); the end of the brief writes uww_brief_retag.csv (opponent, game_date, game_code,
  clip_number, field = plays / actions / coverages) every run and prints "!! Run parser_models: N saved clip(s) ... go back into
  Film Tagging" (or "Fix list: nothing ...").
- 55c `_tag_reopen` (parser_models / parser_tagging): with BRIEF_RETAG_AUTO (True) each listed clip whose field is STILL blank joins
  its game's "fix saved plays" batch (the REOPEN_PLAYS machinery; saved answers prefilled); prints "Fix saved plays: N clip(s) the
  scouting brief flagged ..." (00 models quiet_show shows it). Once saved, the field is filled, the next brief drops it, and the
  saved fix batch is removed as before. The next brief's red arrow points at the fix batch (?ftg=fix_...&ftc=...).

## 2026-12-06 -- End-of-halves key only when a team is really good at 2-for-1s
Corey: "This should probably only be included if one of the teams is really good at 2 for 1 possessions. If one team is, list out
what play calls and actions they have used during these situations."
- 86b: possessions carry primary_action (column added); uww_two_for_one_calls has an "Action" kind; new
  uww_two_for_one_summary.csv (team UWW / Opponent: chances, went, got, net_per_chance).
- 83 #50 rewritten: a team is "really good" with KTV_2FOR1_MIN_CHANCES (4)+ chances and KTV_2FOR1_GOOD_NET (+1.0)+ net points a
  chance; otherwise no key. Headline "End of halves: go for the 2-for-1 -- we are +x a chance" / "be ready for theirs -- <opp> are
  +x a chance"; reasoning = their 2-for-1 numbers + every play call / action / Synergy play type used in those possessions
  (uww_two_for_one_possessions, any count) with points and finisher, and how many have none tagged. Alma: +1.60 on 5 -> key (72).


## 2026-12-06 -- Intangibles: both-ends keys moved, seven situation keys added (83)

Corey: "Anything related to both offense and defense should be moved to intangibles. Tempo would be a good example. Add all
7 of these. #2, 3, 4, 5 and 7 should be Intangibles. #1 and 6 should be Offense if it's related to our Offense or Defense if
it's related to their Defense."

**Moved.** Every shot-clock key (`_KTV_TEMPO_CAT` in the shot-clock block) is now Intangibles. Staff free-text keys test a new
`Intangibles` pattern FIRST in `_ktv_categorize` (tempo, pace, both ends, battles, effort, energy, tough, physical, compete,
communicat, hustle, loose balls, 50/50, discipline, poise, composure, momentum, bonus). `_KTV_CATEGORY_ORDER` gained
"Intangibles". Left where they are on purpose: after-timeout (one end), late-game foul list and end-of-halves attack
(Personnel), "When <scorer> sits" (Personnel -- it is about who is on the floor).

**Added** (`_ktv_situation_keys()`, a function so its working names never overwrite the module-level names other
generators use -- the first version did and broke `_ktv_look` through `_ktv_txt`). Each has its own bar and is silent
for a team that doesn't clear it:
1. Late and close (tagged clutch possessions, 47's definition). Defense: "Late and close, take <X> away: he finishes N of
   <opp>'s M clutch possessions" when one finisher (4+, 30%+) or one look has them, else when they score 0.15+ better
   than overall; lists looks / actions / play types. Offense: "Late and close, go to <X>" -- a finisher / look / action
   with `KTV_CLUTCH_BEST_MIN` (5)+ clutch possessions and 0.15+ above our clutch PPP. Needs `KTV_CLUTCH_MIN_POSS` (10).
2. Starts of halves (play-by-play, first `KTV_START_SECONDS` 240 of each half): `KTV_START_MIN_MARGIN` 2.0 a half (one
   half on its own needs 1.5x that). "Jump on them early" / "Weather their start" / "Start faster".
3. Runs of `KTV_RUN_MIN_POINTS` (8)+ unanswered: `KTV_RUNS_PER_GAME` 1.0 and `KTV_RUNS_MIN_GAP` 0.5 apart from the other
   direction. Who scores them, and whether a timeout by the team being run on stopped it.
4. Up or down 10+ (their own games, so the margin is theirs): threes / quick shots / ball screens / press / zone, each
   share over the possessions where that field is TAGGED (Alma's 50 possessions up 10+ had nothing tagged and first
   read "0% press"); `KTV_MARGIN_MIN_POSS` 12, `KTV_MARGIN_MIN_SHIFT` 15 points.
5. Bonus: seconds left when the 7th / 10th team foul of a half came; this game's bonus time for each team = the midpoint of
   one side's fouling and the other's drawing. `KTV_BONUS_MIN_GAP` 2.0 minutes a half. "Get into the bonus" (with their
   foul-prone players) / "Stay out of the bonus".
6. Inbounds (BLOB + SLOB v the half court): Defense "Defend their inbounds plays: watch <set>" (go-to = 25%+, 3+ uses) or on
   a 0.10+ PPP gap; Offense "Score out of inbounds: run <set>" (3+ uses, 0.15+ above our inbounds). If the older
   BLOB / SLOB situation key already exists for that end, it gets the go-to sentences instead of a second key.
7. Rest (schedules, "Sat, Nov 7" dated into the season): back-to-back or `KTV_REST_TIRED_GAMES` (3rd)+ game in 5 days for one
   team only, or a `KTV_REST_LAYOFF_DAYS` (10)+ layoff 4+ days longer than the other team's.
All need `KTV_SITUATION_MIN_GAMES` (4) games a side. Play-by-play and schedules drop exhibitions (`_ktv_is_exh`,
inputs/_exhibition_games.csv); the running score rebuilt from the pbp matched every final for both teams.
`ktv_topic` gives each its own subject (clutch|def, clutch|off, starts, runs, margin, bonus, rest, inbounds|def/off).

Alma, 12/6: only "Late and close, take Guerrazzi away" (Defense) clears its bar. Alma are +1.7 a half-start, 1.0 runs a
game v 0.8 given up, 0.9 minutes of bonus apart, 7 days' rest each, and their up-10+ film is untagged. With the bars
lowered in a test, all seven wrote correct sentences (rest tested with two fake Alma games on 12/9 and 12/11).

## 2026-12-06 -- "Before you read" moved into "How this brief was built" (87)
Corey: "Remove the Before You Read section from the top and put it into the 'How this brief was built' section". `_ctx_strip()`
now fills `_CTX_LINES` instead of adding a card under the banner; the footer prints them after the "Prepared ahead..."
paragraph as "The film, recent form and last meeting behind this brief". Same three lines, same rules; still skipped in
analysis mode. The brief now goes banner -> Keys to Victory.

## 2026-12-06 -- CONFIRMED BUG: six Alma starters (76 + 86)
Corey: "I also have 6 starters listed." With no scouting report, 76 (my 12/6 change) set every Alma profile that started
half its games or more to "Starter" -- six players (St. Martin started 3 of 5) -- and 86's `_pt_report_starters` read
uww_player_profiles' role as the staff's word ("scouting report role"), so uww_personnel_tiers, the brief's roster and the
app all had six. Fixed both ends: 86 only takes a role from a row with has_scouting_report true (otherwise its starts /
minutes rule decides: started 2+ of the last 3, top five), and 76 marks at most five starters (most starts, then share).
For Alma that is Dugener, Collins, Bradley, Guerrazzi, Dudas; St. Martin (1 start in the last 3) goes to the bench.

## 2026-12-06 -- CONFIRMED BUG: banked games jumped ahead of our latest game (46)
Corey: "Why is parser_models not bringing in our latest game? Is it because it did 2 of the banked games first?" Yes. The 12/6
17:29 models run listed "1 of the upcoming opponent's, 1 of UWW's" still to capture, then spent both
VISION_MAX_GAMES_PER_RUN (2) slots on banked games (Caltech@CalLutheran 12/5, CalLutheran@Whittier 12/2): the sort put any
page not in `_vis_kind` (hand-listed / banked) first. New order (`_tier`): VISION_ALSO_GAMES / PLAYER_TRACKING_GAMES, then
UWW's and the upcoming opponent's games (VISION_CAPTURE_FIRST side first, newest first), then banked games.

## 2026-12-06 -- one Synergy arrow per different set of plays in a key (83 + 87)
Corey, on "Take away their go-to play call: Set #1" (three bullets, three arrows, all the same 19 plays): "These 3 should
have separate synergy edits, or only 2 separate ones on the first 2 and not one on the third."
- 83: the finisher sentence ("Joss Bradley finishes it most ...") links only HIS possessions of that call (6), in the go-to
  key and in "Know their best play call".
- 87 (general, every key): `_ktv_bullet(x, seen)` -- each key's bullets share a `seen` set of play-id sets; a bullet whose
  plays are exactly an earlier bullet's gets no arrow. Applied on the KTV cards, the level-2 details, the All-keys table and
  the detail breakdown. Set #1 now: 19 plays / Bradley's 6 / no arrow on the PPP line.

## 2026-12-06 -- roster card: roles line bigger, "Plays like" beside it, the rest in "N more" (87)
Corey: "Make the Offensive and Defensive roles a little more prevalent on the bottom. Add the 'Plays Like' to the right of the
defensive role with a small amount of information next to the plays like name. Then put the rest of the info in the '14 more'
expander." `.pc-roles` is 0.8rem / 600 / near-black with uppercase OFF / DEF / PLAYS LIKE labels; `_sim_short()` adds
"PLAYS LIKE Michael McNabb (G · Starter, Carroll (WI))" (name, position · role, team; the game date dropped) after the Def role.
The full block (how we did against him, who was on the floor) is the first thing inside the Key tendencies "N more" expander
(`_kt_html(..., extra=)`, which counts it as one more, and makes a "1 more" expander when there are no other lines). The
separate "Plays like" expander (`_sim_det`) is no longer drawn on the table layout.

## 2026-12-07 -- CONFIRMED BUG: play videos saved one a run (55f)
The 12/6 21:15 models run: "!! [play videos] not saved -- <play>: TimeoutError: Locator.click: Timeout 10000ms exceeded" for
29 of 36 plays. Every run since 11/30 saved exactly ONE new video (7 on file now), then every row click timed out: the video
player the last play opened stayed over the list. And because the index was rewritten, the next 24 h of runs skipped the
section ("checked less than 24 h ago"), so it crept forward one video a day.
- `_pv_clear()` closes the player (Escape twice, the <video> removed) after every play and before every row click.
- `_pv_click_row()`: if a click still can't land, the list URL is opened again and the row clicked once more; a second
  failure says Playwright's own reason (its last log line, e.g. "... intercepts pointer events").
- A run with failures leaves `data/play_videos/_retry`, which lifts the 24 h skip until a run saves them all.
Not seen in a real run yet -- the selector for the player itself was never seen (no screenshot of the page), so if it still
fails, the new message says what is in the way.

## 2026-12-07 -- "Better shots against <opp>'s defense": compared with every other defense, and our plays for it (83)
Corey: "This is really hard to understand as a coach. Can you tell me if it's actually important information compared to other
teams that Alma played? If we really are good at ball screens and finding the roller, then you need to list the plays that we do
that on."
- A kind of shot counts only if their opponents beat BOTH their own average and what every OTHER defense on file allows on it
  (`_ktv_shot_table_others`: their own shots in their games + both teams' shots in ours, a game v them left out) by
  `KTV_SQ_GAP_OTHERS` 0.10 points a shot (5 eFG points). Alma: handler 60% (others 47%), roll man 69% (others 31%) stay;
  cuts 56% (others 59%) drop.
- Handler + roll man are one sentence ("Their ball-screen defense is the weak spot ...").
- `_ktv_sq_our_plays(kinds)`: our possessions ending in those Synergy play types -- PPP v everything else, "Run them in"
  the looks (3+ Poss, at or above that average, ranked shrunk toward it; no "No play call", inbounds or isolation), our
  most-used look named when it is 0.15+ below, and the two best finishers (5+ Poss, shrunk). Each line opens its plays.
  Alma: our ball screens 0.90 PPP (71) v 0.85; Gold 1.75 (4); Motion - Ball Screen only 0.56 (16); Madson 1.08 (31).
- `_ktv_and` moved up (it was defined after this function's call).

## 2026-12-07 -- "Attack them with ball screens, looking for the roller" + arrows inside a sentence (83, 87)
Corey: 'Make the key header "Attack them with ball screens, looking for the roller". The first bullet point should say "Their
ball-screen defense is the weak spot. Possessions that end with the handler have 15% higher eFG (45 shots ▶) and the roll man have
24% higher eFG (16 ▶), compared to Alma's average eFG allowed (45%)." Remove the second bullet point.'
- When the ball-screen handler and/or roll man pass the shot-quality test, the key's headline is "Attack them with ball screens"
  (+ ", looking for the roller" when the roll man is one of them); other kinds keep "Better shots against <opp>'s defense: ...".
- The sentence is against THEIR average (the other-defenses test still decides whether it is written; those numbers moved to
  the evidence). It uses a colon, not a period, so the brief keeps it one bullet.
- "Our ball screens score X PPP ..." is no longer printed.
- NEW: `_ktv_link_at(sentence, anchor, clips)` registers an arrow INSIDE a sentence after `anchor` (uww_ktv_clip_links.csv has
  an `anchor` column); 87 `_ktv_bullet` draws each one right after its phrase ("(45 shots▶)", "(16▶)") and the `seen`
  rule still applies. The arrows open the shots that matched a tagged clip with Synergy video (28 of 45, 7 of 16 for Alma).

## 2026-12-07 -- arrows inside sentences, throughout the Keys to Victory (83, 87)
Corey: "Include those other arrows throughout our current keys to victory."
- 83 `_ktv_links_at(sentence_or_fragment, [(anchor, rows), ...])`: one arrow per item a sentence lists, right after the item's
  text. The registered text can be a FRAGMENT of the final sentence (87 matches it inside the bullet). Now on: the press key
  ("(46 of 98 tagged▶)", "Token Press (22▶)", "Mcewen 0 in 5▶"), the coverage key ("(15 of 48▶)", "(13 of 15▶)", our screener
  reads), the second-defender key (each side's possessions, each coverage, the finisher), bigs ("post-ups (30 Poss▶)", "finishing
  most (8▶)"), the action keys ("on 25 attempts▶", each "Dugener 11 shots (6 made▶)", "Against us ... on 7 attempts▶"), unit keys
  ("Where they struggle" items, the family line, "Attack it with" + finisher), "Attack their weakest look" (each look), drives
  ("(36 of their 162▶)", each next driver), "best with" against their defense, "Make <them> take worse shots" ("(13 shots▶)", their
  own shots of that kind), the ball-screen key (each look, each finisher), late and close (each finisher, each look / action / play
  type), and the 2-for-1 key (each call / action / play type -- 86b's possessions matched to clips by game, half, offense, clock).
- 87 `_ktv_bullet`: draws every registered inline arrow, then the sentence's own arrow -- right after its sample when it quotes
  exactly one ("(44 Poss▶)", "(13 shots▶)", else "2 in 8▶"), otherwise at the end. The `seen` rule (no two arrows in a key on the same
  plays) still applies, so e.g. "Madson scores ... against a press" has none: it is the same 12 plays as "Madson 1 in 12▶".
- 87 cards built in 87: `_ktv_rows_arrow(rows, title)`; the combo / five card has arrows after "(0.41 v 0.90▶)", "(... in 7 Poss▶)",
  the coverage clause and the defensive line; the player card's "Horns #1 (1/1▶)" items each open their own shots.
Alma brief: 50 arrows on the KTV cards (was ~25). An item with no Synergy video gets none (e.g. "Bradley 4 shots (1 made)").

## 2026-12-07 -- the press key rebuilt: "Be prepared for when they run a Run & Jump press" (83)
Corey asked for an analysis of "Break their press: bring it up with McEwen and Madson", then: "Yes, build all of this. The only
thing that I want to highlight more is when the press really does hurt. A good key to victory for Alma would be 'Be prepared for
when they run a Run & Jump press (0.43 PPP, 11 Poss)' with a bullet point that shows each press type and a bullet point on how
we've handled Run & Jump."
What the analysis found (Alma): teams scored MORE against their press (0.83 PPP, 10.9% TO) than against their un-pressed defense
(0.73, 13.5%); only 98 of 244 defensive possessions had the press field tagged; Token Press 22 poss 0.95 / 4.5% TO, Full-court M2M
13 poss 0.96 / 15%, Run & Jump 11 poss 0.43 / 18%. Our pressed TO gap (18.2 v 14.4) was ~1.7 turnovers on 44; we score MORE
pressed (0.91 v 0.83). "bring it up with" came from who ENDED the possession, not who brought it up; the "scores more" lines
rested on 3-12 possessions.
New block #45 (every opponent), against their own UN-pressed defense (press field tagged both ways):
- A type HURTS with `KTV_PRESS_TYPE_MIN_POSS` 8+ possessions and `KTV_PRESS_HURT_PPP` 0.20 less PPP or `KTV_PRESS_HURT_TO` 5 more
  turnover points -> "Be prepared for when they run a <type> press (PPP, Poss)", Offense, weighted up (impact 0.4 + 2 x gap,
  confidence n/12; Alma 81.8). Bullets: every press type (the hurting one first; PPP, TO%, Poss, each with an arrow) against
  "when they don't press"; how we have handled that type (+ every press when our sample is under 5, or "not faced it yet").
- Otherwise, pressing on 25%+ of 20+ tagged possessions: "Break their press" if it costs teams `KTV_PRESS_WHOLE_GAP` 0.10 PPP or 5 TO
  points, "Attack their press" if teams do better against it, nothing in between. Bullets: the types; our pressed v not (TO gap only
  at 2+ points and 15+ Poss); a finisher only with 8+ pressed possessions ("finished", not "bring it up"); `_ktv_best_within`
  lines with `min_n=5, show_n=True` ("(1.42, 12 Poss)"), the finisher not repeated.
- `ktv_topic`: "be prepared for when they run" is an offense key.

## 2026-12-07 -- "Contest every three" and the rebuilt "Make <them> take worse shots" (83)
Corey, on "Make Alma take worse shots: give them guarded threes": "Analyze this key and tell me a better way to explain this in
clear language for coaches that don't fully understand technical metrics. Is the guarded 3's information that different than their
overall average?" -> "Build all of those", with his wording: "Contest every three * They make 37% of open threes, but that drops to
29% when guarded * They get most of their open threes from XXX play calls * We currently give up XXX open threes per game and it
happens most often when XXX."
Finding: Alma 21/73 guarded threes (29%) = every other team on our film (29%); the old line set a three's eFG (43%) against ALL
their shots (51%); cuts 60% = others 61%; off screens 1 of 11. Real: open threes 22/60 (37%) v others 34%; 35% on all threes v 32%.
Rules (every opponent), replacing the defense half of `ktv_shot_quality_keys`:
1. plain numbers ("They make 24 of 40 shots on cuts (60%)"), no eFG on one kind of shot; nouns in `_KTV_SQ_NOUN`.
2. every kind against the SAME kind by every other offense on our film (`_ktv_shot_events_others_off`).
3/4. written only at `KTV_SQ_DEF_GAP` 5+ points apart on `KTV_SQ_DEF_MIN` 20+ shots each.
5. "Contest every three" (Defense) when open beat guarded by `KTV_CONTEST_GAP` 6+ (20+ each) and their open threes are at least
   as good as other teams'. Bullets: open v guarded (arrows on each %); where their open threes come from -- the coaches' looks
   when half or more are tagged, else how the play started (`_ktv_open3_source`: in transition, off ball movement, when the
   defense helps on a ball screen, ...) plus the few tagged calls; our open threes allowed per game and how they start (two
   most common, "when we help on a ball screen"). It owns the three-point kinds.
Labels fixed for a kind they are GOOD at: "pressure the pull-up" (was "live with pull-ups"), "close out on the mid-range jumper".
Alma: "Contest every three" (77.8, 6th of the Defense keys, so in the All-keys table, not on the card) and "Make Alma take worse
shots: pressure the pull-up" (33/83 pull-ups 40% v 30%; 12/32 isolation 38% v 23%).

## 2026-12-07 -- shot-quality defense keys compare the opponent with what WE allow (83)
Corey: "Who are the other teams?" (answer: every team on our film but Alma -- 15 teams, and 59 of the 158 pull-ups were OURS at
24%) -> "These types of comparisons need to be upcoming opponent (Alma) compared to what we have given up on defense this year."
- "Make <them> take worse shots": each kind is their shots v our opponents' shots AGAINST US this season (a game v them left out),
  `KTV_SQ_DEF_MIN` 20+ of theirs, `KTV_SQ_DEF_MIN_US` 10+ against us, 5+ points apart; worded "They make 31 of 67 shots by the
  ball-screen handler (46%); we allow 36% on them (14 of 39▶)".
- A kind is "take away" only if they also make it better than their own average, "give them" only if worse (Alma's transition --
  56%, we allow 64% -- had come out as "give them transition").
- With "Contest every three" written, threes, catch-and-shoot and spot-ups can't be "give them" (Alma spot-ups 37% v our 47%
  allowed had produced "give them spot-ups" beside "Contest every three").
- "Contest every three" no longer needs their open threes to beat anyone's: the open-v-guarded gap is the finding; what we allow on
  open threes (21/55, 38%) is in its evidence and its last bullet.
Alma: "Make Alma take worse shots: take away the ball screen" (one line). Not changed: the OFFENSE key ("Attack them with ball
screens") still tests Alma's defense against the other defenses on film -- asked Corey whether to mirror it (against what our
offense gets).

## 2026-12-07 -- matchup engine: attack / counter / stop by kind of play (83 `_ktv_matchup_kind_keys`)
Corey: "You do what you think is best for these comparisons. We are trying to find tendencies that we are offensively good at and
they are bad at, so that we can take advantage of them. We are also trying to find things that they are good at defending, but we
do often. We are also trying to find out what they are good at offensively and we are bad at defensively. All of these things matter."
One engine over every Synergy play type and kind of shot (open / guarded threes left out -- that is how the defense played it),
by POSSESSION PPP (turnovers and free throws count), each team against ITS OWN average (a play type v all its possessions, a kind of
shot v all its possessions that ended in a shot), `KTV_MK_MIN` 15+ possessions on each side of every comparison:
1 ATTACK (Offense) "Attack them with <X>": ours `KTV_MK_GOOD` 0.10+ over our average AND theirs allowed 0.10+ over their average.
  Bullets per kind: "Their weak spot: teams score 1.48 PPP on cuts against Alma (28 Poss▶), 0.95 on everything else." / "Our
  strength: we score ..." / `_ktv_sq_our_plays` (looks, most-used warning, finishers). Up to two kinds of different families.
2 COUNTER (Offense) "They take away <X> -- have a counter ready": theirs allowed `KTV_MK_TAKES` 0.15+ under their average AND it is
  `KTV_MK_OFTEN` 10%+ of our possessions; + "Lean on <attack kinds> instead".
3 STOP (Defense) "Take away their <X>": theirs 0.10+ over their average AND ours allowed 0.10+ over our average; + who finishes them.
It replaces the old shot-quality Offense key ("Attack them with ball screens ..." / "Better shots against ...") and the "Make <them>
take worse shots" Defense key; "Contest every three" stays. `KTV_MATCHUP_KINDS = False` brings the old ones back.
Alma: "Attack them with cuts and drives to the rim" (85.5), "They take away catch-and-shoot jumpers -- have a counter ready" (67.7),
"Take away their transition and cuts" (70.0). The ball-screen key is gone for Alma: they allow +0.14 PPP on ball screens but ours
are only +0.03 over our average -- not a strength of ours.

## 2026-12-07 -- CONFIRMED BUG: roster card stats ran together (87 CSS)
Corey's screenshot of Bradley's card: the ten stats read "31.62.88.24.22.0..." -- the roles line with "Plays like ..." made the
name block so wide the stat grid was squeezed to nothing. `.pc-who` is now `flex: 1 1 260px` (its lines wrap), each roles item
is a no-wrap `.pc-ri` span (a line breaks between items, never inside one), and `.pc-hst` keeps `flex: 1 0 400px` with columns of
at least 38px. Checked with a screenshot of the rebuilt Alma brief: "Plays like" drops to a second line, stats are readable.

## 2026-12-07 -- newer wording on more keys; no statistics in headlines (83, 87)
Corey: "I need this to read closer to what we've been building lately" (Attack them with cuts...), "Same with this one" (the press
key), "And I think we should remove any of the statistics from the headlines. Keep those as the first bullet points.", "Also check
these 3" (Transition decides it, Get a shot up early in the shot clock, End of halves).
Style: a short headline with no numbers; one sentence per point with BOTH teams in it ("They give up 1.48 PPP on cuts (28 Poss▶),
well above their 0.95 average, and we score 1.20 on ours (44 Poss▶)"); then plays / finishers.
- Matchup engine: attack / counter / stop sentences in that form; `_ktv_sq_our_plays(kinds, noun=)` -> "Madson finishes our cuts
  best (1.86 PPP, 10 Poss▶)". Transition is no longer an engine kind (the tempo key owns it; "Take away their transition and cuts"
  had been merged into "Transition decides it" by 87).
- Press: "Be ready for their Run & Jump press" + "Their Run & Jump holds teams to 0.43 PPP with 18% turnovers (11 Poss▶), far below
  the 0.73 ... (52 Poss▶)" / "Their other presses don't hurt: ..." / "We have seen it only 3 times ...". Its topic is "their-press" in
  83 AND 87's `_topic` (87 had folded "Pressure the actions they turn it over on" into it through the word "press").
- Transition: two sentences, one per end ("We score ... and Alma give up ...", "Alma score ... and we give up ..."), + their top
  finisher.
- Shot clock: the early and late keys of one end are ONE key (offense: "Get a shot up early in the shot clock"; defense: "Keep them
  out of early offense"), a sentence per part of the clock, + "Our best early in the clock: ..." from `_ktv_best_list` (5+ Poss,
  0.15+ over the slice, one arrow per item; `_ktv_best_line`).
- End of halves: "End of halves: be ready for their 2-for-1" / "go for the 2-for-1"; "What they run: ..." is one bullet (play
  calls when half or more are tagged, else Synergy play types + the tagged calls named).
- Headlines without numbers: second defender ("Send a second defender at their ball screens"), late and close ("Late and close,
  take Guerrazzi away" -- "Guerrazzi finishes 6 of their 17 clutch possessions ..." is now the first bullet; ours "Late and close, go
  to X"), funnel keys ("... let Guerrazzi and Malpass finish" + first bullet "Finishing as the roll man, Guerrazzi makes 3 of 8 ..."),
  starts / runs / bonus / rest, late-game foul ("Late in games: foul St. Martin, Dudas and Guerrazzi"; the card now shows ONE line,
  "From the line: St. Martin 25% (2 of 8), ... -- Alma shoot 62% as a team." -- this reverses the 12/6 "FT% in the header"), and the
  87 player card ("Dugener is a three-point threat and very good with catch-and-shoot threes" + "49% from three (28 of 57▶), 71% on
  catch-and-shoot threes (5 of 7▶)." as its first bullet; foul trouble and FT the same way).
- `_ktv_and` moved to the top of 83 (the press block runs before its old place).


## 2026-12-07 -- every Key to Victory in the newer wording

**CONFIRMED CHANGE (requested: "Yes, do it for all of them.")** after the cuts / press / no-stats-in-headlines work. Every key
the parser builds for Alma now reads: a short instruction headline with no numbers, then one sentence per point with both
teams in it, the sample in brackets with its Synergy arrow, compared against that team's own average ("They give up 1.62 PPP
on the Cut (20 Poss▶), well above their 0.95 average, and we score 1.08 on ours (35 Poss▶), above our 0.86 average").
`83_assemble_every_key_to_victory_into_one.py` (432 KB), `87_build_html_scouting_brief_for_upcoming.py`.

New helpers in 83 (beside `_ktv_links_at`): `_ktv_vs(v, base, who)` -> "well above their 0.95 average" ("well" at 0.25+),
and `_KTV_ACT_NOUN` (cut -> "on cuts", hand off -> "on handoffs", p&r roll man -> "as the roll man", ...).
`_ktv_mu_add(..., links=False)` for keys that register their own inline arrows. `_ktv_best_list` now drops an item that is
the same possessions as one already listed ("Motion - Rhino" and "the Rhino" were the same 3).

Keys rewritten: Feature our best look; Attack their weakest look; Go to our best play call (now uses the all-film 0.86, not
the play-call summary's 0.80, and leaves its own call out of "our other best"); after timeouts / BLOB / SLOB (both ends, plus
"Our best after timeouts: ..."); Beat their high hedge; Go at their bigs early; Against their man-to-man (headline and
reasoning now come from the same best list -- "run Motion - Rhino and Motion - Zoom"); Take away their most efficient
actions and the funnel keys ("Each is 5+ points...", "Who:", "Shot mix" gone; one both-teams sentence per action, then who
takes and makes them -- the funnel keys skip that, their first line names them); Pressure the actions they turn it over on;
Don't allow them to drive (the "don't point to any one player" sentence is gone); Set #1 (all-film 0.91 -- clears 87b's
"[numbers] 0.77, 0.91" warning); Close out on Dugener (makes and arrow); Late and close (one "They go to Set #1 (4) and Spain
(3), mostly off the ball screen (6 of 17)" line instead of Looks / Actions / Play types lists); Late in games (the per-player
free-throw sentences repeated "From the line" -- removed; the on-floor lines are one sentence); the lineup and combo keys
(worst five / trio lead, "NOT matchup-specific" gone, our unit's numbers first and its best list last, and a combo is no
longer told to "go at" a spot we score below our own average on -- Alma's offensive glass at 0.69).
87: the unit card ("... combo struggles at both ends") reads the same way, and **CONFIRMED BUG (fixed)**: the late-game card
cut "From the line: St. Martin ..." at "St." -- its sentence split had no St./Jr. guard.
Checked with the brief harness on Alma: 31 keys, the only brief-check items are the five that were there before (four "nan"
leftovers in a play list, the empty NEEDS TAGGING section). Backup:
`parser/Claude outputs/83_assemble_every_key_to_victory_into_one_before_allstyle_20261207.py`.


## 2026-12-10 -- Personnel keys weighed by how much of the game they touch

Corey asked whether Alma's Personnel keys were in the right order for a head coach; they were not (the 2-minute-a-game
worst five at 98 and the Dudas "not a three-point shooter" note at 90, with Dugener -- 20.2 a game, 49% from three -- off
the card). **CONFIRMED CHANGE (requested: "Yes, do those changes").**
- 83: lineup / combo keys' size of the edge is multiplied by minutes a game together (`_ktv_unit_w`: KTV_UNIT_FULL_MPG 10+
  = full, floor 0.15), with a "Playing time: ..." evidence line. `KTV_UNIT_MIN` 3 -> 8: a unit's play-type bullet (and its
  "go at the ..." headline verb) needs 8 possessions. Lineup keys no longer take the coaches'-report bonus -- their topic
  is only the verb on the headline ("pressure the ball" matched Alma's own strength "Take care of the ball").
- 87: player-tendency keys' edge is counted at his share of the game (35% minutes / 30, 65% share of team points / 20%,
  floor 0.20), shown in "How the score adds up". A main player (share 0.75+, BRIEF_KT_MAIN_W) also gets his best tendency
  scoring 70+ (BRIEF_KT_MAIN_MIN) as a key, so Guerrazzi has one. BRIEF_KTV_PLAYER_PER_CARD 1 -> 2. The unit card's
  struggle lines need KTV_UNIT_MIN (8) possessions too.
Alma, harness: Dugener 87 > late-game foul 78 > Dugener/Sykes/Bradley combo 75 > Dugener ball screens 68 > Bradley ball
screens 67 > Bradley active hands 66 > Dudas 66 > Guerrazzi offensive rebounder 65 > our trio 56 > counter five 40. Card:
Dugener, late-game foul, combo. Backups in parser/Claude outputs/*_before_personnel_20261210.py.


## 2026-12-10 -- Offense / Defense / Intangibles keys weighed by how often they happen

**CONFIRMED CHANGE (requested: "Yes", after "Do you believe the Defensive Keys To Victory are in the correct ranking order?").**
83 only (backup `parser/Claude outputs/83_..._before_volume_20261210.py`):
- Volume weighting, right before the final score: a computed Offense / Defense / Intangibles key's impact x
  (count per game / KTV_VOLUME_FULL_PG 12), between KTV_VOLUME_MIN_W 0.25 and KTV_VOLUME_MAX_W 1.5. The count is the FIRST
  count of the first sentence that quotes one (later counts in a sentence are the comparison), summed over sentences that
  open with the same two words ("They make ... on cuts", "They make ... in transition"), or the next sentence's if larger.
  Per game over their games (Defense), ours (Offense), the mean (Intangibles). Evidence line "How often: about N a game".
  Skipped: no count in the reasoning, staff / lineup / player keys.
- "Take away their go-to play call": impact = uses / THEIR games / KTV_GOTO_FULL_PG (8) -- it used the summary's own
  "games" (1 for Alma), so it was always 1.00 and sat at 90.
- Coaches' bonus: a Team Strength (the opponent's strength) no longer credits a key that says they're weak at it (headline
  starting attack / pressure / go at / exploit / beat / funnel / live with / switch or go under / go under / help off / make them).
- Box-out key also built when their ORB% is KTV_REB_GAP (4)+ points over what teams get against us (was a fixed 35%);
  first sentence in the newer wording.
- "Know their best play call": newer wording, all-film average.
Alma Defense now: efficient actions (cuts + transition) 82, box-out 82, drives 80, DEFENSIVE PRESSURE 77, contest 71, Set #1 69,
turnover pressure 67, handoffs 54, after timeouts 52, Set #2 48, roll man 46, late and close 43.
Offense: cuts and the rim 86, against their man-to-man 83, catch-and-shoot counter 77, Run & Jump press 66 (was 90), best call
60, high hedge 58, bigs 58, late and close 52, Zona 50 (7 possessions), timeouts 50.


## 2026-12-10 -- the cut / box-out / drive keys, generalized

**CONFIRMED CHANGE (requested: "Yes, and make sure these are generalized to all scouting briefs and all similar keys to
victory").** 83 (backup `parser/Claude outputs/83_..._before_defkeys_20261210.py`), 87 (one regex):
- "Take away their most efficient high-volume actions" is now ONE KEY PER ACTION (KTV_TAKEAWAY_PER_ACTION, like the funnel
  keys). Transition is left out -- the tempo key owns it (two keys had given two numbers). Headline from `_KTV_TAKE_HEAD` /
  `_ktv_takeaway_head`: the man who takes a third or more of those shots at the action's rate is named ("Stay attached to
  Guerrazzi on his cuts", "Close out on X on the catch", "Take away X's post-ups", ...), else the action ("Stay attached to
  their cutters"). In every action key: only players with 2+ made and at or above the team's overall shooting are listed
  (no "Malpass makes 1 of 4"); "teams make 60% against us on cuts", not "on them".
- Box-out: headline names a man with 25%+ of their offensive rebounds ("Box out Guerrazzi on every shot"), with a Synergy
  arrow on his count; the second line is `_ktv_kind_pair` -- the kind of miss they get back most, beside how we do on that
  kind ("They get back 39% of their missed threes (43 of 109), and we secure 67% of opponents' missed threes -- our lowest").
  The lineup / rebounder / by-kind lists are gone. "Crash the offensive glass" gets the same shape.
- The team-stats "averages N more rebounds a game" line is not added to a key that already gives the offensive-rebound rate.
- Coaches' strength sentence: "The coaches' report lists them as a good rebounding team on both ends" (`_ktv_strength_phrase`).
- Drives key: each driver with count and how often he makes them, with arrows; then "Most start in transition (59), then off
  a ball screen (45) and attacking a closeout (26)" from the Synergy play type of each drive (5+ each).
- CONFIRMED BUG (fixed): `box-?out` in ktv_topic (83) and the merge topic (87) did not match "Box out" (a space), so the new
  headline lost its rebounding topic and the coaches' bonus. Now `box[- ]?out`.
Alma Defense: box out Guerrazzi 84, drives 80, DEFENSIVE PRESSURE 77, contest 71, Set #1 69, turnover pressure 67, handoffs
54, after timeouts 52, cuts (Guerrazzi) 50, Set #2 48, roll man 46, late and close 43.


## 2026-12-10 -- Intangibles review, coaches' keys, and the two play-call keys combined

**CONFIRMED CHANGE (requested: "Yes, build all of these." and "combine 'Take away their go-to play call:' and 'Know their best
play call' keys so that they are a higher value").** Backups: `parser/Claude outputs/*_before_intangibles_20261210.py`.
- 83 coaches' keys with no reason: `_ktv_staff_numbers` gives one line of team numbers per subject the headline names
  (rebounding: ORB% both ways; FTs: free throws a game taken and given up; turnovers / pressure: per game committed and forced;
  threes: 3P% and allowed), from `_ktv_team_box` + `_ktv_box_orb`. A computed key is pointed to ("From the numbers: X") only
  when there are no team numbers, and only on the same end -- never copied. The pointer no longer earns "names it".
  `ktv_select_for_brief`'s "see key N" keeps the coaches' key's own lines. `_KTV_LINK_TOPICS`: "FTs" is fouls, any "pressure"
  is turnovers.
- 87: the coaches' keys (Keys to Victory / Coach Notes) are a "From the coaches" line above the cards, every one of them,
  with its team numbers; they no longer take card slots (BRIEF_KTV_STAFF_LINE = False puts them back). The All-keys note
  reads "the lines below are the team numbers on it, and the computed key on the same subject is ...". Plural acronyms keep
  their case in a sentence-cased headline ("FTs", was "FTS").
- 83 shot clock: half-court possessions only (transition left to the transition key), each side against its half-court
  average ("early in the half-court clock").
- 83 10+ margin keys: headline from our side ("If we get up 10+: expect more screens for the ball"); garbage time (2nd half
  or later, KTV_GARBAGE_SECONDS 300 or less left) left out; no "they allow ..." line.
- 83 end of halves: KTV_2FOR1_MIN_CHANCES 4 -> 6; plain words ("have gained 1.6 points each time", play types via
  _KTV_PT_SAY); our own line added when only theirs earned the key. Alma (5 chances) no longer gets it.
- 83 set keys: "Take away their go-to play call" + "Know their best play call" -> one key "Take away their go-to play calls:
  A and B" (KTV_MERGE_SET_KEYS), each call's sentences with its name, impact = both calls' uses per game / KTV_GOTO_FULL_PG
  + a quarter of the better call's PPP edge; the set "how" runs for each name.
Alma: From the coaches -- DEFENSIVE PRESSURE & CONNECTEDNESS, DOMINATE THEM INSIDE!!!, WIN: REBOUNDS, FTs, & TURNOVERS!!.
Defense card: box out Guerrazzi 84, go-to play calls Set #1 and Set #2 81, drives 80. Intangibles card: transition 75, get a
shot up early (half court) 71, if we get up 10+ 56.


## 2026-12-10 -- "From the coaches" line undone (option A)

Corey on the "From the coaches" line: "I don't like this. Why was this built?" -> **option A (CONFIRMED CHANGE)**:
- 87 `BRIEF_KTV_STAFF_LINE` now defaults False -- coaches' keys are back on the cards (a headline-only coaches' key is no
  longer filtered off a card, and never shows "Linked data key: ..." under it).
- 83 step 3: a coaches' key whose subject a computed key on the same end already covers shows its HEADLINE ONLY (evidence
  "Linked data key: X"); otherwise ONE line of team numbers, the first subject it names. No "From the numbers:" pointer text,
  no copied reasoning. `ktv_select_for_brief` "see key N" back to its old form.
Alma: Intangibles card = Transition, "Dominate them inside!!!", "Win: rebounds, FTs, & turnovers!!" (headlines only).


## 2026-12-10 -- grouping review of the Alma keys, and multi-subject coaches' keys as a bonus

**CONFIRMED CHANGE (requested: "Yes", after "tell me if you think all Keys to Victory are grouped correctly").** Backups
`parser/Claude outputs/*_before_grouping_20261210.py`.
- 83: a Team Strength about their DEFENSE (switch / zone / press / defend / man-to-man / block / trap / deny ...) is filed
  Offense; "both ends" is Intangibles; the rest stay Defense.
- 83: a Team Strength whose words are quoted inside a computed key (the strength clause) is brief_eligible False -- stays in
  the app, not printed again. 87's merge ignores brief_eligible False keys.
- 83: a coaches' key about ONE subject with no end of its own takes its linked computed key's category; 87 merges it as the
  LEAD of that key's group ("DOMINATE THEM INSIDE!!!" leads "Attack them with cuts and drives to the rim" on Offense). 87's
  one-subject-per-end pass counts the folded keys' subjects for such a lead (so "Attack their weakest look: the Cut" folds in).
- 83: both ends of one situation are one Intangibles key (KTV_COMBINE_BOTH_ENDS): "After timeouts: get a good look, and be
  ready for theirs", "Late and close: go to Madson; take Guerrazzi away", "Baseline / Sideline inbounds: score out of ours,
  defend theirs". ktv_topic / 87 _topic know the new headlines.
- 87 merge: a Player Tendencies key has no side, so it meets the team key that names him ("Guerrazzi: Mostly an offensive
  rebounder" folds into "Box out Guerrazzi on every shot").
- 83 funnel: "Live with the roll man: ... let Guerrazzi and Malpass finish on the roll" (it read as contradicting the keys
  that say to stop Guerrazzi elsewhere).
**CONFIRMED CHANGE (requested: 'Instead of having a keys to victory like "Win: rebounds, FTs, & turnovers!!", I think this
should just give additional points to any keys that include those 3 things').** 83 staff bonus: a coaches' Key to Victory
naming 2+ subjects (split on , & / and +) is brief_eligible False and each subject it names gives the coaches' bonus to the
computed keys on it (KTV_STAFF_MULTI_AS_BONUS).


## 2026-12-12 -- Cal Lutheran Intangibles review (parser_analysis brief)

**CONFIRMED CHANGE (requested: "I like all of those changes" + '"Get a shot up early in the shot clock" is an offense only Key,
so it shouldn't be in Intangibles. "Keep them out of early offense" is a defense only Key').** Backups
`parser/Claude outputs/*_before_cal_20261212.py`.
- 87 merge: a Lineup Scouting key only groups with other lineup keys (topic "their-lineups"). "Attack Cal Lutheran's ... combo:
  go at transition" had been folded under the coaches' "Transition Defense & Communication" through its headline's verb,
  pushing out the transition key's own lines. The folded keys' lines now come Data-Driven first, best score first.
- 83 `_ktv_dir` / `_ktv_vs`, 87 unit card: "the same as" when the two numbers agree to two decimals (was "above").
- 83 `_ktv_mu_add`: their side must clear KTV_MU_MIN_THEM_GAP (1.0 point = 0.02 PPP) -- no key on our side alone.
- 83 `_ktv_best_list`: every "Our best ..." item needs KTV_BEST_MIN_POSS (8) possessions.
- 83 shot clock: "Get a shot up early / before late" is Offense, "Keep them out of early offense / Defend the end of the shot
  clock" is Defense. Intangibles is for both-ends keys.
- 83 "Late and close, go to X" in the newer wording (sample + arrow, our average, "Our other best late and close" list).
Checked on Alma (F:\Backups\uwwmensball_analysis is not reachable from the Linux shell; re-run parser_analysis for Cal Lutheran).
- (12/12, same day, checked on a copy of the Cal Lutheran analysis folder with the new code -- harness ~/caltest) 83: "Don't
  allow <team> to drive" uses the full name (was "Cal"); a coaches' key on an end picks its linked computed key on that end
  ("Attack them INSIDE" now leads "Attack them with drives to the rim"). 87 merge: runs are their own topic ("Keep the
  pressure on: ... give up runs" no longer folds into "Pressure & Disrupt defensively"); a KTV card shows at most one key
  per player (Verkamp had both player slots).


## 2026-12-12 -- Cal Lutheran Defense review: contest key and drive key

**CONFIRMED CHANGE (requested: "Yes, build those.").** 83 only.
- "Contest every three": both percentages carry their counts ("29% of open threes (25 of 85)"). When their open-three
  shooting is KTV_CONTEST_POOR_GAP (3)+ points under what teams make on open threes against us, the headline is "Contest
  threes without flying by", the first line says so ("their 29% on open threes is below the 38% teams make against us, so a
  closeout that flies by them costs more than the three") and the edge counts KTV_CONTEST_POOR_W (0.5). Alma (37 v 38) unchanged.
- "Don't allow <team> to drive": drivers with 5+ drives (top four by volume) listed by how often they make them, with
  counts; one who makes them 5+ points better than the team does on drives, on 8+, is in the headline ("..., Verkamp most of
  all"). When transition is the biggest start, the line says its share ("Half of them start in transition (53 of 109), the
  rest mostly off a ball screen (26) and attacking a closeout (16)").
Cal Lutheran Defense card: drives (Verkamp) 82, Pressure & Disrupt (turnovers), contest without flying by 69.


## 2026-12-12 -- Cal Lutheran Offense review

**CONFIRMED CHANGE (requested: "Yes.").** 83 (backup `parser/Claude outputs/83_..._before_caloff_20261212.py`):
- Matchup engine: our half of an ATTACK / STOP sentence is set against our own average ("…and we score 1.07 on ours (134
  Poss), above our 0.96 average on shots"); a shot kind says "average on shots", a play type just "average". An ATTACK kind
  with no play list (shots at the rim) gets "Madson finishes the most of ours at the rim (49 of 134)".
- COUNTER key: "Ours come most from McEwen (33), Madson (16) and Robinson (13)" instead of "Lean on … instead".
- New box-score key "Take care of the ball" (Offense) when they force KTV_TO_FORCE_GAP (2.0)+ more turnovers a game than the
  average team on our box scores, and no film key speaks to their pressure: forced v that average, our turnovers a game, their
  steals leaders. (Cal Lutheran: 16.1 v 13.4, we 13.2; Crawford 1.7, Verkamp 1.4.)
- Team Strengths about forcing turnovers / steals / deflections / keeping teams off the line are filed Offense; the strength
  phrase keeps FT / PPP / ATO in capitals.
- Floors: KTV_OUR_CALL_MIN_USES 8 ("Go to our best play call"), KTV_BEST_LOOK_MIN_USES 5 -> 8, KTV_LOOK_MIN_POSS 6 -> 8.
  "Go to our best play call: X" + "Feature our best look: X…" on the same call are one key (the look key's other lines join).
Cal Lutheran Offense card: Take care of the ball, Attack them INSIDE (rim), catch-and-shoot counter.


## 2026-12-12 -- "Unknown until tagged" on the KTV cards, and the Lutheran routing bug

**CONFIRMED CHANGE (requested: "I also need more flags like this so that our coaches know what is most important to tag if
they aren't going to tag the full games. This may mean that you need to add bullet points that say things are unknown until
after the possessions are tagged.").** 87: each KTV card ends with an "Unknown until tagged" block when the possessions
behind it aren't tagged -- Offense: how they defend (man / zone / press), how they guard ball screens and handoffs; Defense:
their half-court play calls and actions; Intangibles: their after-timeout and inbounds plays. Each line carries the red
"N ... untagged" flag (Synergy + Film Tagging arrows, `_ktv_untag_flag`) and a blue "Tag 1st / 2nd / 3rd" chip ranking all
such lines in the brief by untagged count x weight (defense 3, ball screens 2, play calls 2, situations 1). Shown when
BRIEF_TAG_UNKNOWN_SHARE (50%)+ are untagged and BRIEF_TAG_UNKNOWN_MIN (10)+; only never-tagged clips count ("No call" saves
are never sent back). Cal Lutheran: "How Cal Lutheran defend ... 79 possessions untagged -- Tag 1st", ball screens 15 -- 2nd.
Alma (tagged) shows none.

**CONFIRMED BUG (fixed) -- 47 routing by one word of the name.** In the Cal Lutheran analysis copy, "WisLutheran@Alma" (Alma's
11/24 game, same day as Cal Lutheran @ George Fox) was filed as 194 Cal Lutheran offensive possessions against George Fox:
`_pg_opp` matched any one 4+-letter word of the upcoming opponent's name ("lutheran"). It now needs the SCHOOL: the run of the
name's first words squeezed together ("CalLutheran", "UWStout", "Alma", "NorthCentralIL"), 4+ letters, in the squeezed Game
cell. The app's own data had that game right (Alma 103 / Wisconsin Lutheran 91). Re-run parser_analysis for Cal Lutheran.
Backup `parser/Claude outputs/47_play_calls_before_lutheran_20261212.py`.


## 2026-12-12 -- "Unknown until tagged" counts the games that aren't in Film Tagging (Synergy edits)

**CONFIRMED CHANGE (requested:** "Is it possible to also include synergy edits to games we don't have in our film tagging.
This only includes one of their games.") Cal Lutheran has played 7 games; the flag counted only Caltech, because
George Fox and Whittier were skipped whole by a coach and the other four were never exported.

* **46 `_syn_opp_possessions()`** -- runs in EVERY job (outside `RUN_FRAME_CAPTURE`, so brief and analysis too). For each
  played game of the scouted opponent this season (`prev_games`, before min(reference date, today), exhibitions out) it
  takes the Synergy id from the schedule's own `synergy_game_id`, else the `_synergy_ids.json` cache, else `_syn_lookup`;
  reads any game whose possessions aren't on file yet into `inputs/_bank/<id>_lineups.csv` (the same events call the
  lineups come from -- no video); and writes every possession to **`<data>/uww_opp_synergy_possessions.csv`**
  (iid, description, offense / defense, `opp_on_offense` / `opp_on_defense`). `SYNERGY_OPP_POSSESSIONS = False` turns it off;
  `SYNERGY_OPP_POSS_MAX_GAMES` (15) caps a run. Log: `[synergy] <team>: N possession(s) from Synergy in X of Y game(s)`.
* **87, the Unknown-until-tagged block** -- the possessions of every game with no unskipped film are added (Synergy's,
  "Non Possession" left out; a skipped game's own clips when Synergy's aren't on file). They count toward the line's
  share / minimum and the Tag 1st/2nd/3rd ranking, and print as a second red pill after the film one:
  "79 possessions untagged [purple][red] + 195 in 2 games not in Film Tagging [purple]" -- that purple arrow opens exactly
  those possessions in Synergy's editor (one arrow per 500, Synergy's playlist limit); the tooltip lists the games with
  their counts and marks the ones a coach skipped. `_ktv_untag_flag(rows, what, extra=None)` + `_ktv_untag_extra`.
* **CONFIRMED BUG (fixed): an analysis brief never found Film Tagging's batches.** `_pm_analysis_setup` sets
  `APP_DATA_DIR` to the analysis copy, which has no `play_tag/`, so the red Film Tagging arrow was missing and untagged
  clips were described as "saved without it". 00 now records `FILM_TAGGING_DATA_DIR` (the app's data folder) and 87's
  `_ft_batches` reads it first.

Tested in `~/caltest`: Cal Lutheran's three lines now read 79 + 195, 15 + 72, 54 + 165 (the skipped George Fox and
Whittier games), each with the red arrow back. The other four games (Hardin-Simmons, Trinity, Stevens, Lewis & Clark)
are in the Synergy cache with no possessions on file -- the next run reads them (needs the Synergy sign-in). Alma
unchanged (9 "!!" lines as before).


## 2026-12-13 -- parser/postgame_review.ipynb: the scouting brief against the game

**CONFIRMED CHANGE (requested:** "I would like you to create another notebook that allows you to compare the latest scouting
report for each team and how we actually did against them.") New, standalone -- NOT a parser job, nothing in 00 runs it.

* `parser/postgame_review.ipynb` -- one settings cell (`TEAMS`, `DATA_DIR = "../data"`, `OUT_DIR = "../postgame_reviews"`,
  `SEASON_START`, `OPEN_REPORT`) and one run cell; the code is `parser_lib/postgame_review.py` (unnumbered on purpose, so
  no job picks it up). Writes `postgame_review.html`, `postgame_keys.csv`, `postgame_summary.csv` to OUT_DIR. Reads only
  data/ (`uww_pbp_box_score`, `uww_lineup_stints`, `uww_play_calls`, `uww_live_rosters`, the briefs); changes nothing.
* For each opponent in this season's box scores with a `scouting_brief_<team>.html` (the latest; dated / no-seniors copies
  ignored): result vs the brief's "Expected here"; four factors "Us here / Them here" vs the game; the season-averages
  strip (`hstat`, first two values = UWW / them this season) vs the game; projected starters (starters strip `sf-n`, else
  the "#23 Name #23" starter cards) vs `started`; their top scorers vs their per-game line in the brief
  (`player_lines`: each "N GP x MIN y PTS ..." goes to the nearest player name before it).
* **Keys**: read from the cards (`ktv-cards` / `lc-t` / `lc-n` / bullets) or the older `ktv-sentence` list.
  `measure_key` goes by the HEADLINE (bullets only when the headline names nothing measurable -- a zone key's bullets
  talk about threes): a lineup / combo (minutes together + our +/-, from the stints; "X did not play" when one didn't),
  a named player (his points / 3P% / rebounds / fouls vs his brief line; ours vs his average before the game), a play
  call after a colon (PPP when run in this game's film vs the team's whole-game PPP; under 3 runs = "Too few to judge";
  a look that isn't a call -- "Drive to the basket" -- falls to the topics), then topics: turnovers (ours / theirs /
  the battle), rebounds (margin / their ORB% / ours), free throws (made margin / their FTR / ours), threes, shot
  quality (eFG gap vs the brief's expected gap), transition (film PPP; theirs vs their own earlier film or, with too
  little, what we allowed), inside (2P%), shot clock (share before the late clock), pace, assists / blocks / steals.
  Done / Missed / Even (inside a tolerance) / Not measurable. A key is counted once: done when more of its measures were
  Done than Missed (`key_scores`).
* First run over the six games (Alma not in data yet): keys done 12 of 25 in wins, 0 of 10 in losses.
* (12/13, "Why is it not making the Alma one?") The Alma game (12/12) wasn't in data/: the last parser_models / parser_brief
  run was 12/11, before it -- only analysis runs since, and those write to the analysis folder. The notebook now names
  every schedule game already played with no box score in data/ ("!! (left out) ... run parser_brief").
* (12/14, "I ran parser_models but still do not get anything") parser_models does NOT refresh uww_pbp_box_score,
  uww_schedule or uww_lineup_stints in data/: its `_pm_save` writes only play calls and the tracking tables; the core
  tables (and the lineup stints, built in 60) reach data/ only through section 80, i.e. parser_brief / parser_analysis.
  The 12/14 10:04 models run had parsed the Alma game (W 81-58, 478 events) but data/ still ended at 12/05. Run
  parser_brief; with REFERENCE_DATE past 12/12 it builds the NEXT opponent's brief, so the pre-game Alma brief stays.
* (12/14, "The analysis for this should evaluate more of the bullet points that were from the scouting report") Every
  bullet under a key is now checked too (`measure_bullet`), one row each under its key. Each claim is measured for the
  player named just before it (else the bullet's / key's player or team): shooting % (three, catch-and-shoot threes =
  Synergy "No Dribble Jumper" + Long/3pt, off the dribble, on drives, at the rim, inside, FT, FG -- a number with no
  words of its own takes the kind of the one before it), PPP on a kind of play (Synergy play type, catch-and-shoot, at the
  rim, drives, early / late clock; the kind named NEAREST before the number wins), offensive rebound %, play calls named
  with a record ("Horns #1 (1/1)"), catching off a ball screen (handler's "Ball Delivered" to him) vs the screener
  (roll / pop / slip / screener tags), a lineup's two ends (inside a combo key every team number is the group's own
  possessions), "Season averages, X: we are at A and them at B", a scoring average, "plays zone N% of the time"
  (As scouted / Not as scouted). Skipped as non-claims: shares ("of the time", "shot mix"), differences ("5.9% better"),
  comparison averages ("their 0.95 average"), "when he shoots it". "they give up / hold teams to" = our offense; "teams ...
  against us" = theirs. A late-game foul key's headline is now the player's FT% vs his brief FT%. Rows: "See above" when
  an earlier line already checked it; "nothing ... checks this one" when nothing can.


## 2026-12-14 -- why parser_models stopped bringing in games (two bugs, one setting)

Asked: "Why is parser_models not bringing in more games?" From models_20261214_124805.log:

1. **CONFIRMED BUG (fixed, 46 `_syn_lookup`): every team's Synergy games page loads UW-Whitewater's 28 games.** Every
   "[synergy] <team>'s 2026-2027 games page" line since 12/8 says 28 -- 34 times a run -- so no other team's game was ever
   found, and all nine games added as FastScout links (UW-Platteville's seven, River Falls vs St. Scholastica, ...) end
   "not in Synergy's game list either -- put its Synergy game ID in BANK_GAMES". The page keeps the signed-in team's
   filter and ignores `teamAId`. `_syn_team_games` (resend Synergy's own /api/games request with the team id swapped) had
   been written for exactly this and was never called; `_syn_lookup` now calls it when the games page didn't have the
   game, and logs "<team>'s own game list (Synergy's request, team swapped in): N game(s)". NOT seen in a real run --
   it depends on the games page sending an /api/games request (`_SYN_LIST_REQS`); if the new line says 0, look there.
2. **CONFIRMED BUG (fixed, 46 the one-game-per-side gate `_game_state`): a game captured under another page of it held
   its side forever.** Cal Lutheran's Caltech game was captured as a banked box score; the schedule's page for it is the
   editor playlist URL, which has no frames of its own, so the gate said "no play calls from it yet" every run and would
   have kept saying it after the coaches tagged the game. Both URLs carry Synergy's game id (the playlist one quoted:
   "%2f6ac2..." -- unquote before matching); the gate now matches frames on it: Caltech reads 183 of 183 untagged.
3. **Setting, not a bug:** `VISION_RECENT_GAMES = 2` (parser_nb) -- only each side's two most recent games are captured.
   For Cal Lutheran that is Caltech (open in Film Tagging) and Whittier (skipped by a coach); their other five games
   (Hardin-Simmons, Trinity, Stevens, Lewis & Clark, George Fox -- skipped) can't come in at 2. And each side does one
   game at a time: the next one waits until the current one has <= VISION_WAIT_MAX_UNTAGGED (10) untagged clips.
* (12/14) **CONFIRMED CHANGE (requested: "It should always do any UWW games first, then banked games in the GAMES
  parameter, then the next upcoming opponent's (chronological order).")** 46's capture order is fixed: VISION_ALSO_GAMES /
  player-tracking games (asked for by name), then UWW's, then banked (BANK_GAMES / ADD_GAMES, hand-listed pages), then the
  upcoming opponent's -- each group OLDEST first (`_tier`, `_when`, `_okey`; banked dates from `_bank_date`). The
  one-game-per-side gate also walks each side oldest first and always UWW then opponent; VISION_CAPTURE_FIRST no longer
  changes anything. VISION_MAX_GAMES_PER_RUN (2) still caps a run, so with nine banked games queued the opponent's games
  wait until the banked ones are in. The "game pages still to capture" line now counts all three and lists the queue
  in order ("(a later run)" past the cap). Tested on a stand-in queue; not seen in a real run.


## 2026-12-14 -- FastScout's play-by-play left a player out; points put back (18 `pbp_fill_missing`)

Item #1 of the Cal Lutheran brief review ("Let's definitely start with #1"). **CONFIRMED BUG (fixed).** Cade Collins
(Cal Lutheran #9) is missing from FastScout's play-by-play in five of their seven games -- every make, miss, rebound and
turnover of his -- while the score column still counts his points: George Fox 69 counted / 84 real, Lewis & Clark 62 / 76,
Trinity 58 / 71, Hardin-Simmons and Stevens 2 short each. Everything built from the play-by-play understated them: points a
game 67.4 (real 74.0), the expected score, the four factors, per-game lines, the runs key, "Recent form" ("L 69-87 George
Fox" -- it was 84-87).
* `pbp_fill_missing(events, team, label, gid, score_col="uww_score")` (18, appended): every point the score column counts
  that no line of that team explains becomes a made shot / free throw at that moment (a basket logged up to 5 s later at
  the same clock closes the gap and nothing is added). Its scorer is the Synergy make by that team within
  PBP_FILL_SYNERGY_SECONDS (25) -- a player FastScout never names first; anyone else only if FastScout has no basket of
  his within 10 s. A player Synergy has and FastScout never names also gets his missed shots and turnovers back -- only
  when the two sources agree on most of the team's other players (crossed columns add nothing). Unnamed baskets have no
  player (the team total is right). Added rows: `reconstructed` = "synergy" / "score", raw_text says so; float
  event_order (x.5 / x.25). Log: "[pbp] <game>: <team> -- N point(s) and M other line(s) missing ..., added back (named
  from Synergy: ...)". PBP_FILL_MISSING = False turns it off.
* Synergy's events come from inputs/_bank/<gid>_lineups.csv (46 `_syn_opp_possessions` reads every game of the scouted
  opponent each run); the id from the schedule's synergy_game_id, else `pbp_synergy_gid(date, *teams)` (the
  _synergy_ids.json cache).
* Wired into 26 (the scouted opponent's games: both teams of each game) and 36 (our own games: both teams).
* Tested on the real files: all five Cal Lutheran games now add up to the final score, every missing basket named Cade
  Collins (15, 14, 13, 2, 2 points); our seven games and the opponents' side of Cal Lutheran's games change nothing.
* Not fixed by this: lineups -- FastScout has no subs for him either, so the five-man units with him on the floor are
  still built without him (Synergy's offense / defense lineups could fill that later).
* (12/15) **The 12/14 22:13 parser_brief stopped in 87** (`_lu_read`: "'int' object has no attribute 'lower'") on a Cal
  Lutheran unit with SIX names: the restored player had events but no substitutions, so 45 counted him a starter of every
  half. Fixed three ways: (1) `pbp_fill_missing` now gives a single missing player his subs -- at a moment where the team
  has one more "Subs Out" than "Subs In" (or the reverse) the missing line is his; FastScout's own four starters in a half
  mean he started it; if he still has no way in before his first line he comes in just before it. All seven Cal Lutheran
  games: five starters every half (George Fox 4 -> 5, Collins started) and five on the floor throughout. (2) Two points at
  one clock with no Synergy basket are his two free throws (Synergy's "Free Throw" lines) -- six baskets had been added
  with no player and 71's box score drops a row with no player (George Fox box 78, events 84). (3) 87 `_lu_read` no
  longer crashes on a count past five. A team-named "player" ("Cal Lutheran Defensive Rebound") is not counted as a starter.
  Not recoverable from either source: the missing player's rebounds, assists, steals and missed free throws.
* (12/15, the 07:49 brief) **CONFIRMED BUG (fixed, 71 + 42): "Late in games: ... don't foul DeVore or Collins" -- Collins
  100% (12 of 12).** The free throws `pbp_fill_missing` puts back are only ever MADE ones (his misses are lost with him), so
  his FT% read 100%, the header said "Don't foul late" and the team's line went 76% -> 80%. Reconstructed free throws now
  count for points but not FTM / FTA in both box-score builders (`reconstructed` column on the events). Verified in the
  07:49 run: every Cal Lutheran game's box score adds up to the final score (64 71 69 76 84 67 87), 74.0 a game, all
  472 stints five players, Collins 13-31 minutes, starts George Fox and Whittier. Pace 78.7 is real: their possessions
  match their opponents' game by game (George Fox went to OT, 96 each).

## 2026-12-15 -- the Cal Lutheran brief review, every recommended fix (requested: "Make all of your recommended fixes")
Backups: `parser/Claude outputs/{47,80,83,87,87b}_before_recfixes_20261215.py`. Checked by building the brief in
~/caltest (Cal Lutheran) and ~/brieftest (Alma): both build, brief check finds no problems.
* **Collins's card (87, 47, 80).** (1) The film three line ("Misses threes on the catch, 3 of 12 -- live with his
  threes", 3 filmed games) no longer heads the group or gives advice when the box scores cover more of his threes and call
  him a shooter (12 of 30, 7 games): the box line leads, the film split stays under it with the box number added. (2) 47's
  spot-up line said "catch-and-shoot 12 of 16 (14 from 3)" -- counts, read as makes; now "Spot-ups: 16 -- catch-and-shoot
  on 12, attacks the closeout on 4; 14 of the 16 were threes". (3) `reconstructed` is now in the opponent pbp export (80);
  `players_for` averages REB / AST / STL / BLK / TO over the games FastScout names him in and the card says how many
  ("the 2 of 7 games ..."), "--" when none. Needs a parser_brief run for (2) and (3) to reach the data.
* **Combo key on the card (87 `_ktv_unit_card`).** When its own clips find no weak end it returns None, so the card prints
  83's key -- "Attack ... combo: go at the ball screen, go at transition" and its bullets -- not "has been outscored (-39
  in 48 minutes)".
* **Bare keys (83, 87).** A coaches' paint key with no reason gets one both-teams rim line (`_ktv_rim_line`: "At the rim:
  teams make 55% against Cal Lutheran (47 of 86), and we make 54% (86 of 159)."). The situation keys' "alone" offense
  sentence says how we score there ("we have scored only 0.50 there (10 Poss)") instead of "2% of our possessions come
  after timeouts". A player-tendency card whose read has numbers (Verkamp) gets a numberless headline and the read as
  bullet one.
* **Lineup cards (87 `_tb`, `_lu_two_way`).** `_tb` matched teams by first word, so "cal" picked Caltech's row: "(team
  1.09)" both ways. Full name first now, first word only when unique. And a unit is read against the team's average over
  the same clips when the tagged-film baseline has fewer possessions (Cal Lutheran: 1 tagged game).
* **Small ones (87, 87b).** "Best against: nan" (blank situations); "nan" in a clutch row's five; "Plays like" points
  rounded and rate first ("1.13 PPP (20 Poss), 23 points"), shrunk ranking and "weakest" for a five that was ahead; the
  Motion card's number comes from the Play call summary's own row (`_ob_rows`, shared with that table) -- 0.83 (85) in
  both; an expander holding only a page break is no longer printed; 87b counted a table's own small header as the next
  section ("NEEDS TAGGING ... has nothing under it" was a false alarm -- it holds SHOT QUALITY BY CONTEST).
* **CAL LUTHERAN OFFENSE (87 `_syn_offense_html`).** With none of their offense coach-tagged the section was left out.
  It is now built from Synergy's play types over every possession of theirs on file (Film Tagging clips + Synergy-only
  games; a shooting foul credited at their FT%): five cards (PPP (Poss), share, who finishes it most, what WE give up on
  the same play type), the full table behind the expander, and a "For the tagging coach" line with the untagged counts
  and the red / purple arrows.

## 2026-12-15 -- Film Tagging: "Every game in Film Tagging -- tagged and skipped" (streamlit_app.py)
Requested: "add an expander that shows a table of all games that have been in the film_tagging part. That way I can see
how many possessions were tagged and how many were skipped." `_ft_games_summary(docs, batches)` (above `_ft_page`), shown
in a closed expander under the game picker's captions, before the "nothing to tag" return so it shows on an empty queue
too. One row per game with any Film Tagging save (the saves branch is the record) or an open batch: Possessions (the
parser's captured clips from uww_play_calls, else the clips saved + still in the batch), Tagged (an answer or action;
the larger of the app's saves and the parser's decode_quality count, which includes Synergy-Title-tagged games like
WWW@CAR), Skipped (saved empty / "Skip this whole game" = every clip), Not tagged yet, % tagged, Status (Open batch /
Done / Skipped whole game / Not in a batch now), Last save. Read-only; reuses the page's one read of the saves. Checked
offline against data/play_review_saves (285 files) and data/play_tag: 40 games. Games the parser no longer carries
and that were skipped whole with no saves show no possession count. Backup:
`parser/Claude outputs/streamlit_app_before_ftsummary_20261215.py`. Needs a commit and push to reach the app.
* (12/15, later) Moved to the bottom of the page with the other expanders (requested: "Put that expander at the bottom of the
  page with the others"): it is now drawn in `_ft_footer`, after the tagging scoreboard and "Motion plays tagged with no
  action". `_ft_page` leaves the saves it read in `_FT_LAST_DOCS` so the table does not read them a second time.
* (12/15, later) Filters on that table (requested: "I need a filter option in that table"): Status (multi-select, empty =
  all), Season (from the game date, July-June), and "Game contains" (ignores spaces and punctuation, so "UW Whitewater"
  finds every UWWhitewater game). The totals line counts only the rows shown.

## 2026-12-16 -- the "Unknown until tagged" block is gone from the KTV cards (87)
Requested: 'Remove the "Unknown until tagged" sections. Leave the flags next to the bullet points when necessary but do not
create new sections.' `_unk_html` is emptied unless `BRIEF_KTV_UNKNOWN_SECTION = True`, so no card gets the extra block (and
its "Tag 1st / 2nd / 3rd" chips go with it). The red "N ... untagged" flags on a key's own bullets are untouched. Checked in
~/caltest: 0 "Unknown until tagged", the bullet flags still print, brief check clean. Backup:
`parser/Claude outputs/87_before_nounknown_20261216.py`.

## 2026-12-16 -- Keys to Victory for a head coach's game plan (83, 87; requested "Build all of them")
From the Cal Lutheran KTV review. Backups: `parser/Claude outputs/{83,87}_before_gameplan_20261216.py`. Checked in ~/caltest
(Cal Lutheran) and ~/brieftest (Alma): both build, brief check clean.
* **Four factors in points (83 `_ktv_ff_size`).** A four-factor edge's size = its points a game / KTV_FF_FULL_PPG (now 3.0,
  was 6.0), for the bare four-factor keys AND the box-score "Take care of the ball" key (capped by the TOV value).
* **Rebounding key says the end it comes from (83).** Cal Lutheran's +1.5 rebounding edge is THEIR weak offensive glass
  (20.9%), so it is Defense: "Finish every stop with the rebound: they rarely get their misses back" (ORB headlines now
  depend on end and sign; "Crash the offensive glass" when it is ours).
* **Transition split (83).** "Transition decides it: ..." becomes "Run after our stops" (Offense) and "Sprint back after our
  misses: stop their transition" (Defense), each scored on its own end. KTV_TEMPO_ONE_KEY = True restores one key. The 87
  lede line "Tempo adjustment: ..." is now a plain sentence on the Defense side.
* **Turnovers per possession (83).** "Take care of the ball": forced rate 19.8% vs 18.6% average vs our 17.0%; needs
  KTV_TO_FORCE_GAP_PCT (1.0) points; a per-game line explains the pace. Team-stat lines that set THEIR defense beside OUR
  defense on an offense key (steals under ball security, blocks under the paint) are gone.
* **Paint key (83).** The rim line prints only with a 4+ point edge (KTV_RIM_EDGE_PTS); an offense paint key gets the
  free-throw edge, both teams.
* **Threes key (83).** Names the shooter exception (15+ 3PA, 36%+, 8+ over the team): "Contest threes without flying by,
  except Collins: close out", with his line second; "Close out on Collins" is set brief-ineligible ("Folded into").
  "; none has a play call tagged yet" dropped.
* **Coaches' keys fold (83 `_KTV_LINK_TOPICS`).** "sprint back / get back / run after" are transition words, so "SPRINT BACK &
  COMMUNICATE!!!" links to and leads the defensive transition key instead of standing alone.
* **One key per player (87 `_ktv_fold_player_keys`).** A player-tendency key whose man is in the headline of a higher-scoring
  computed key becomes a line of it (first one right after the line naming him; "Verkamp also draws a shooting foul ...").
  BRIEF_KTV_FOLD_PLAYER_KEYS = False keeps them apart.
* **Bullet cap (87).** BRIEF_KTV_CARD_BULLETS (4) lines per key on a card; the All-keys table keeps every line.
Result for Cal Lutheran: Offense -- Run after our stops 75, Take care of the ball 73, Attack the paint 73; Defense -- SPRINT
BACK (transition) 92, drives 92, Pressure 77 (threes-except-Collins 68 is 4th, off the 3-per-card row); Personnel -- the
combo key (4 lines), the late-game foul call. Take care of the ball still outranks the rebounding key (63) because of the
coaches'-report (+20) and names-a-player (+15) points.

## 2026-12-16 -- "Shooter" in the report is checked against volume, not only 3P% (85, 85b, 87)
Corey, on Verkamp and DeVore: "Are you currently only looking at their 3PT % to determine if they are a 3 PT shooter?" Yes:
85b flagged "Check: the report guards him as a shooter -- he is 25% on 28 threes" and 87's film-v-coaches box said they
disagree on 3P% alone (under 28% on 10+ threes). Now a player who takes READ_SHOOTER_VOLUME_PG / BRIEF_CF_SHOOTER_PG (2.5)+
threes a game or READ_SHOOTER_VOLUME_SHARE / BRIEF_CF_SHOOTER_SHARE (35%)+ of his shots from three IS a shooter, cold or not:
* 85 writes `fg3a_pg` and `fg3a_share` on each Data-Driven player row of uww_scouting_notes.
* 85b: with volume, no "Check:" line for a cold 3P% and none for "rarely spots up on film"; logged as action "agree"
  (87 prints only "flag"). Old data without the columns behaves as before.
* 87 `_cf`: with volume, "Film agrees with the coaches: ... takes 4.0 threes a game (37% of his shots), though he makes 25%
  (7 of 28)"; without it the disagreement now says the volume too ("and only 1.2 a game (15% of his shots)").
Cal Lutheran: Verkamp 4.0 a game / 37%, DeVore 2.7 / 38% -- both agree now. The yellow "Check:" line needs a parser_brief
run (85 / 85b); the red box is gone in the ~/caltest rebuild. Tested 85b on a stand-in row: volume -> agree, low volume ->
flag, no columns -> flag. Backups: `parser/Claude outputs/85*_before_volume_20261216.py`.

## 2026-12-16 -- lineup information in the keys and player cards; lineup cards behind an expander (83, 87)
Requested: "Yes, build all of it and then put the 5-man and 3-man combination cards in an expandable section similar to 'Show
the Team Comparison Details'". Backups: `parser/Claude outputs/87_before_lineupwrap_20261216.py` (and the 12/16 83 / 87 ones).
* **Lineup keys (83 `_ktv_lu_pick`, `_ktv_lu_why`).** Units need KTV_LU_MIN_MPG (8)+ minutes a game together. The most-used
  qualifying unit leads when its margin per 40 is KTV_LU_CLEAR_PER40 (8)+: bad -> "Attack their main trio (Young, DeVore,
  Verkamp)" ("their most-used trio: 13.4 minutes a game together (33% of their floor time), and they are -21 in 94 minutes");
  good -> "Know their main five / trio (...)". Otherwise the worst margin among qualifying units. 87's `_ktv_unit_card` stands
  down for "main" keys (its opening line is about the worst unit). Cal Lutheran's -39 Crawford/Collins/Verkamp trio (6.9 min
  a game) and the -14 five (3.0) no longer qualify.
* **Who closes (83 late-game key, 87 card).** "They close with A, B, C, D and E (on the floor together for N of M)" when one
  five is on 3+ and KTV_CLOSE_MIN_SHARE (25%)+ of their late, close possessions; the card shows it under "From the line".
  Cal Lutheran: no five qualifies (22 possessions, spread out); Alma: Collins, Sykes, Bradley, St. Martin, Guerrazzi (5 of 17).
* **Shape lines (83).** Minutes-weighted over every five: no true big on 60%+ -> a line on the drives / paint defense key;
  four or five players taking 1.5+ threes a game on 60%+ -> a line on the threes key (after the shooter exception). Inserted
  second so the card shows it. Cal Lutheran: no big 100%, 4+ shooters 66%.
* **Player-card lines (87, opponent only).** On / off margin per 40 from their stints (40+ min on, 20+ off, 10+ gap);
  "the one on the offensive glass in their most-used five" (1.0+ a game, the rest a third of that); "Closes games: on the
  floor for 91% of their late, close possessions (20 of 22)" at BRIEF_CLOSER_SHARE (75%)+ of 10+.
* **"Show the Lineup Details"** (`rosdet tcdet`, same as Team Comparison) now holds both teams' five-man / 3-man cards and the
  full tables, closed by default.
Checked in ~/caltest and ~/brieftest: both build, brief check clean.

## 2026-12-16 -- why 47_play_calls takes 12-15 minutes of a 19-minute parser_brief (and a clock in the log)
From the logs: 47 took 14.7 min (07:26), 14.8 (15:17) and 12.6 (18:10) -- two-thirds of the run. What it does each time:
every captured / exported clip of every game on file, 11,345 clips from 65 games -- UWW 2,514 (18 games), the opponent's 616
(3), and 8,215 from 44 "Other" / banked games the brief never uses (they are in the same uww_play_calls.csv because Film
Tagging and the app read it). Per game: video-tagging match onto the play-by-play, Synergy lineups and play ids (twice), the
saves (274 files), remaps, summaries; plus a live FastScout schedule scrape inside 47 for "export lineups" (30 s timeout seen).
No per-step timing existed, so the slow step was not known. Added (00 `_PMStream.write`): a silence of PARSER_LOG_GAP_S (10)+
seconds is written into the LOG as "  [gap] N s since the line above" -- the slow step is the line just above. Nothing else
changes. Next: read the next brief log's [gap] lines inside cell 110, then decide (candidates: skip games the brief doesn't
need in brief mode -- careful, uww_play_calls feeds Film Tagging; cache per game when its inputs are unchanged).

## 2026-12-17 -- Film Tagging's Situation list is per team (streamlit_app.py)
Requested: "In the film tagging situation drop down, can we separate those out by which team. I want to be able to select
UW-Whitewater Offense and UW-Whitewater ball screens." `_ft_situation_tags` now adds, for the clip's team on offense,
"<team> offense" and "<team> -- <situation>", plus "Ball screens" (Synergy P&R or a tagged ball-screen action). Leading /
Trailing by 10+ are scored from the play-by-play file's own team (side UWW = us, side Opponent = the scouted opponent) and
flip for the other team; with no known file team they are left off. The picker lists All, then UW-Whitewater offense and its
situations, then the other team's -- the team-less situations are no longer offered (a saved ?fts= of the old kind is
dropped). Checked on Alma@UWWhitewater: UW-Whitewater offense 95, ball screens 16, half court 73, transition 9, offensive
rebound 13, leading by 10+ 41; Alma 99 / 25 / 75 / 8 / 16, trailing by 10+ 44. Backup:
`parser/Claude outputs/streamlit_app_before_ftteams_20261217.py`. Needs a commit and push.

## 2026-12-17 -- parser_brief shows what a long section is doing (00, 47)
Requested: "parser_briefs also needs additional printouts during this long stretch" (47 sat on "... 47_play_calls (0 min):
starting"). The brief job (and analysis, which copies it) had no `quiet_status`, so the status line never moved. It now
follows each section's own progress lines -- "[synergy] ...", "[bank] ...", "Play calls: ...", "Frames matched ...",
"Captured clips ...", etc. -- with the minutes so far (378 of 4,469 lines in the 12/16 18:10 log match, 220 of them in 47).
47's untagged-clips loop also prints "  [play calls] untagged clips onto the play-by-play: game i of N (n clip(s), date)" per
captured game. Notebook output only changes in the one updating line; the log keeps everything (plus the 12/16 [gap] lines).
Backups: `parser/Claude outputs/00_before_briefstatus_20261217.py`, `47_before_progress_20261217.py`.

## 2026-12-17 -- our player cards say how to USE him, not how to guard him (87)
Requested: "re-think how we are displaying UW-Whitewater tendencies. Instead of them being how we would defend ourselves, it
needs to show things that we are good at or we do often, but talked about like how our coaches can affect those things" ->
"Yes, build it." Opponent cards are unchanged. Our cards (both roster layouts) go through `_kt_html_ours`: the same candidate
lines, each rewritten by `_ours_line` into one of three groups under "How to use him":
* Go to -- a strength as an instruction: "Put him in ball screens: 1.06 PPP (63 Poss) -- 28 passes out (...), 21 at the rim",
  "Push it to him in transition", "Use him as a cutter", "Get him attacking: he draws a shooting foul on 18% ...", "Late and
  close, he's a go-to" (8+ possessions, BRIEF_OURS_CLUTCH_MIN).
* What he does most -- usage and sets: "Most of his possessions: ball-screen handler, 36%", "Gold is his set", the post turns.
* Coach it -- a weakness as the fix: "Get his threes off the move: 4 of 16 catch-and-shoot", "Least productive: late clock ...
  -- get him the ball earlier in the clock" (`_OURS_LEVER`), "Drives right on 17 of 27 -- build his counter going left",
  "On defense: teams score 1.10 PPP on him in transition -- get him help back", "Watch his fouls", "They may foul him late".
Go to vs Coach it is the line's own PPP against our offense average (_tb), or its wording. Left off: the defense we faced,
defenders on the floor, ball-screen coverage faced, "a defender who ..." lines, team-defense on/off "about the same",
"Regular rotation minutes", 1-2 use screen reads. One line per subject per group (topic + a subject-word check), on the card
BRIEF_OURS_GO (4) / BRIEF_OURS_MOST (2) / BRIEF_OURS_COACH (3), the rest under "N more". Bullets are CSS dots (green / grey /
amber). Checked in ~/cttest (Caltech, new harness) and ~/brieftest (Alma): both build, brief check clean. Backup:
`parser/Claude outputs/87_before_ours_20261217.py`.


## 2026-12-17 -- the Caltech review: five fixes, plus two old card errors

Corey asked whether the Caltech brief's keys and tendencies were in the right order and had the right bullets ("Yes,
build them"). Tested on `~/cttest` (a Caltech copy of data/, with the Buena Vista rows taken out to stand in for fix 1).

1. **CONFIRMED BUG -- a shared mascot moved a game to the wrong team (47 `_pl_team_label`).** 183 clips of Buena Vista
   @ UW-Platteville (an Export.csv game) were filed as Caltech's offense, because "Buena Vista Beavers" and "Caltech
   Beavers" share only the word "beavers". A label's last word (its mascot) no longer counts as a match on its own; it
   needs a school word too. "Caltech" and "Beavers" alone still find Caltech; "Hope College Flying Dutchmen" still finds
   Hope. **The data on disk is wrong until parser_brief runs again.**
2. **The threes key follows the box scores (83).** A STOP-the-three key (three / open / guarded / catch-and-shoot) is
   dropped when the team shoots under `KTV_STOP3_MIN_PCT` (31) on 40+ box-score threes. Caltech shoot 27%.
3. **Film-vs-box both ways on player cards (87).** A cold box (30% or less) against a hot film number (45%+ on 3+) now
   leads with the box: Williamson reads "Takes threes but misses them: 10 of 36 (28%)", with his 6 of 13 on film below.
4. **The main five folds into the main trio (83)** when the trio sits inside it, so it is one key, not two.
5. **"VALUE THE BASKETBALL & DOMINATE FTs" gets its numbers.** It linked to the runs key through "Keep the
   **pressure** on", then to "Win the turnover battle" (THEIR turnovers, a Defense key), so it showed as a bare
   headline. Now "pressure" after "keep the" is not a turnover word, and a ball-security staff key links only to
   Offense keys. It reads "Turnovers: we turn it over 12.4 times a game and force 12.9; Caltech turn it over 15.4 and
   force 9.9."
- **Push / Slow keep their own end (83).** "Push the ball in transition" carried Caltech's transition defense sentence.
  Push keeps the "We score" lines, Slow keeps the rest.
- **CONFIRMED BUG (old) -- two blocks were skipped on every card (87).** 15 per Caltech run:
  - "lineup lines skipped (KeyError: 'stint_minutes')": an empty mask picked columns instead of rows. Now `.loc` with a
    bool mask.
  - "how-he-defends block skipped (UnboundLocalError a_)": `a_` was only set when there was enough off-floor film. Now
    his on-floor average is used.
  - Both now run clean: 0 skips on Caltech and Alma.
Backups: `parser/Claude outputs/47_before_mascot_20261217.py`, `83_before_caltech_20261217.py`, `87_before_caltech_20261217.py`.


## 2026-12-17 -- CALTECH DEFENSE cards: current rotation, one number per thing, carried into keys and cards, collapsed

Corey's question about the cards: "What information from these are currently in the Keys To Victory or player tendencies?"
Answer: almost none. He then asked: "Yes, build those three. Make sure that any of this information that should be in the
Keys to Victory or Player Tendencies, is in there. And then put the CalTech Defense cards behind a collapsible section."

- **CONFIRMED BUG -- "Who closes it down" named a player who isn't playing (87 `_sb_rotation` / `_sb_closers`).**
  - The card named Ryan Rodrigue at 2.5 steals + blocks a game. That was five plays in Caltech's first two games; he has
    not played since and has no roster card.
  - A player now counts only while he is in the current rotation: READ_MIN_GAMES (3)+ games, and on the floor in at
    least one of the team's last BRIEF_ROTATION_LAST (3) games.
  - Rates are per game from the box scores. Our own card uses the same rule.
  - Caltech now: Florescu 1.8, Williamson 1.5, Geffen 1.2, Fancher 1.0.
  - The live roster can't be the filter: Caltech's has only 6 players.
- **Points allowed uses the keys' numbers (87 `_def_cards`).**
  - The card was built from one tagged game (Linfield): 0.94 PPP and 13% turnovers. The keys said 0.99 and 14.3.
  - PPP now comes from the keys' own pool: every clip this season with them on defense, from any file.
  - Turnover rate and free-throw rate come from the four-factor box numbers (what their opponents did in every game).
  - Caltech: 0.99 PPP, 14.3% of trips end in a turnover, teams take 23 free throws per 100 shots.
  - Falls back to the film pool when there is no box score.
- **Player cards: a "Closes it down" line (87 `_def_more`, `_kt_cand`).**
  - The card's players get "Closes it down -- 1.5 steals + blocks a game (1.1 steals, 0.4 blocks in 8 games), second on
    the team: protect the ball when he is in the action". It replaces the per-40 "Disruptive" line.
  - It is scored as a measured line: edge = steals + blocks a game / BRIEF_CLOSER_FULL (2.5); data = its games. So it
    shows for Williamson (85), Geffen (81) and Florescu (79). Fancher (69) stays under "more".
  - Our players get the line without the instruction.
- **Keys (83 `_ktv_rotation_box` and a new block).**
  - An Offense key about turnovers that has reasoning of its own gets "Their steals come most from ..."
    (KTV_HANDS_STL 1.0+ a game, current rotation, top two). "Value the basketball & dominate FTs" now adds "Their steals
    come most from Williamson (1.1 a game)".
  - An Offense paint key gets "Their shot blocker(s): ..." (KTV_HANDS_BLK 0.8+).
  - "Take care of the ball" uses the same rotation rule.
- **CONFIRMED CHANGE -- the opponent's DEFENSE section is folded (87 `_sb_collapse`).** The header stays on the page. Its
  cards and tables sit behind one closed "Show the Defense Details" bar. BRIEF_OPP_DEFENSE_FOLD = False undoes it; our own
  defense section is unchanged.

Backups: `parser/Claude outputs/87_before_defcards_20261217.py`, `83_before_defcards_20261217.py`.


## 2026-12-17 -- CALTECH OFFENSE: the same treatment ("Do exactly the same thing with their offense")

- **Every card in Corey's screenshot was Buena Vista.** The 12:13 Caltech brief's offense cards included:
  - Motion / no set, Forbes in 3
  - Swing, Schipper
  - BLOB to Brink
  - "Top scorers on tagged plays: Rameker, MacKenzie, Forbes"
  All of them came from the 183 BV@WPL clips misrouted through the shared mascot (fixed in 47 earlier today). Caltech's
  own 171 film clips have no coach tags at all. After the next parser_brief run, the section is the Synergy view:
  - Post-Up 1.05 PPP (119 Poss), Florescu finishes the most
  - Spot-Up 0.69
  - Transition 0.70
  - P&R Ball Handler 0.50 (Williamson)
  - Offensive Rebound 0.83
  - plus the line for the tagging coach
  Tested on `~/cttest` by removing Caltech's BV-only rows from the three summary CSVs there.
- **ONE pool for their possessions (83 and 87 `uww_synergy_extra`, guarded in both).** The offense section read 481
  possessions: the film clips plus `uww_opp_synergy_possessions` for their other games. The keys and the player cards read
  the 171 clips alone, so the same thing had two numbers. Florescu's card said 22 post-ups at 0.68; the section said 63
  finishes at 1.05. Now the Synergy-only games join:
  - the keys' pools (83 `_ktv_pool_plus` in `_ktv_all_poss`, `_ktv_mk_sides`, `_ktv_rim_line`);
  - the defense card's Points allowed;
  - the opponent's player-card film lines (`_key_tendencies`).
  Games already in the clips are left out, and "Non Possession" lines are dropped. A shooting foul is credited two free
  throws at the shooter's FT%, the section's own rule. Results:
  - Florescu now reads "Mostly a post-up player (60% of his possessions, 1.05 PPP) — front him and bring help from the
    baseline". It became a Personnel key, so the post-up story is in the keys.
  - The keys and the defense card both say 0.89 PPP allowed (was 0.99 on film alone).
  - The keys now have "Attack them with spot-ups and cuts" (192 / 50 Poss) and "They take away pull-ups".
- **Rotation rule on player-tendency keys (87).** "Rodrigue is not a three-point threat" was a Personnel key. A player
  tendency now becomes a key only for a player in their current rotation (`_sb_rotation`).
- **CONFIRMED BUG -- "good at" and "struggle with" named the same set (87 `_off_cards` `_ranked`).** Both cards named Swing
  0.78, which is below their 0.84 average.
  - "Good at" now needs 0.05+ PPP above their average; "struggle with" needs 0.05+ below.
  - With no set on the good side, the "good at" card falls back to the best action.
  - The "struggle with" card is left off when nothing is below the average.
- **Folded.** The opponent's OFFENSE section works like its defense: header on the page, everything behind "Show the
  Offense Details" (BRIEF_OPP_OFFENSE_FOLD). The "For the tagging coach" line stays visible above the bar.
Backups: `parser/Claude outputs/87_before_offcards_20261217.py`, `83_before_offcards_20261217.py`.


## 2026-12-17 (night) -- the second Caltech KTV / tendency review, built ("I want you to build all of these")

- **One inside key (83, block before "Both ends of one situation").** Defense keys about post-ups, cuts, drives, rolls or
  the rim that name the same man (in the headline, or "<him> finishes / takes the most") merge into "Take away <him>
  inside: ...". Each part's finding comes first, then his lines. The drives key gives only its lines about him and the
  lineup-shape line. The merged key keeps the best impact and data; the parts are folded.
  - In 87, a player-tendency key on the same subject is no longer a second Personnel key. The team key takes its score
    when that is higher.
  - Caltech: "Take away Florescu inside: cuts, post-ups and drives" (86) is #2 on the Defense card, after Pressure.
- **"Live with their threes" (83).** A team under KTV_STOP3_MIN_PCT (31%) on 40+ box threes gets that headline, a first
  line with its team 3P% ("the help goes to the paint"), the shooter exception, the poor-shooting weight, and no
  "every closeout is a real one" lineup line (`_KTV_THREES_COLD`).
- **The turnover-giver line (83, "Pressure the actions").** The action rates come from the one pool when it has more
  possessions. An action no longer above their average is dropped (Caltech's ball screens: 13% against 19%). The first
  action names who gives it away most in the same bullet: rotation, 8+ trips, KTV_TO_GIVER_GAP (10)+ points over the team.
  Caltech: "...; Balami turns it over on 10 of his 21 transition trips (48%)."
- **Push follows the turnover edge (83).** When the four-factor TOV edge is ours, the push / run-after-our-stops key adds
  "<them> turn it over on 22.8% of possessions -- every turnover we force is a runout". It is worth at least
  KTV_PUSH_TOV_W (0.6) of that factor's size. "Run after our stops" (83) is now on the Offense card in place of
  "They take away pull-ups" (63).
- **One average per team.** `_ktv_pool_plus` now also feeds `_mc` (the matchup / tempo / transition keys), `_fc` (the
  situation keys) and `_ktv_act_clips` (the best-look key). The Synergy section's average counts every possession,
  "No Play Type" ones included, since most are turnovers. Caltech: offense 0.76 and defense 0.89 everywhere. The only
  other numbers left are the half-court averages (0.77 / 0.84), a different thing: shot-clock keys need the clock, which
  only film has.
- **CONFIRMED BUG -- Fancher's threes (87 `_kt_three_line`).** The card said "Misses threes on the catch (5 of 18) --
  don't leave him on the catch". The most-used source now earns its advice only when he makes it (BRIEF_KT_3_RESPECT,
  33%+); otherwise a 33%-or-worse shooter gets "live with his threes".
- **On/off sample (87).** The data part is the smaller side's minutes out of BRIEF_ONOFF_FULL_MIN (160), not 80.
  Fancher's (59 minutes off) drops from 76 to 62, under "more"; Balami's (160 / 160) stays at 78.
Backups: `parser/Claude outputs/83_before_review2_20261217.py`, `87_before_review2_20261217.py`.


## 2026-12-17 (night) -- the brief checks itself for contradictions; the Caltech roster page bug

**Consistency rules in the brief check (87b `_BC_RULES`, `brief_consistency`).** They run once per brief after 87 writes it.
Problems print with `!!` and go to `uww_brief_check.csv` with check = "consistency". Each rule comes from a real finding:
| rule | catches | prompted by |
|---|---|---|
| same thing on both sides | a name on both "good at" and "struggle with" | Swing 0.78 on both |
| key v player card | `_BC_OPPOSITES`: a key and 2+ player cards giving opposite instructions, or both on one card | "Contest every three" v "live with his threes" |
| headline v its instruction | `_BC_SELF_CONTRA`: "misses threes ... -- don't leave him" | Fancher |
| one average per team | "above / below their X (average)", grouped by team, end and base (all / half-court / on shots); > 0.02 apart is a problem, a hundredth is a note | 0.74 / 0.76 / 0.77 / 0.81 |
| current rotation | a key or a card headed by a player outside the current rotation | Rodrigue |
| one man, one subject | one player and subject on two keys | Florescu's post-ups |
| roster page read in full | 2+ player cards with "No roster-page details on file" | the GUARD/WING bug |

Tested against the 19:19 Caltech brief: it flags everything the review found by hand. Against the rebuilt Caltech copy it
flags only the roster page (the fix is below; the copy was built before it). Against Alma it gives two notes:
- our offense 0.85 / 0.86, and theirs 0.91 / 0.92 -- the offense cards' `_tb` team baselines against the keys' pool;
- worth unifying some day.

The first rule run also found a real wording bug (83). The counter key ("They hold teams to 0.81 PPP on pull-ups ... below
their 1.05 average") and the stop key compare a shot kind with their average ON SHOTS but did not say so. Both now add
" on shots" for shot kinds, as the pair key already did.

**CONFIRMED BUG -- the Caltech roster page (21 `_ROSTER_LINE_RE`).** Corey asked: "why does the caltech scouting report not
bring in the correct player information from" the FastScout roster page.
- The saved page (`inputs/Caltech Beavers - Roster_2026.html`) lists all 11 players. The line pattern only accepted a
  position of 1-4 letters ("G", "SG", "WING/CENT").
- So every "GUARD/WING" -- Balami, Rodrigue, Koclanes, Williamson, Geffen -- was skipped: live_rosters had 6 Caltech
  players, and three starters' cards said "No roster-page details on file".
- Positions may now be whole words joined by / or -. Checked against every saved roster page: Caltech 6 -> 11, every
  other team unchanged.
- Rodrigue is on their roster, so the rotation rule (box scores) is still what keeps him off the keys.
- The next run re-reads the page, because 21's file changed and that resets the core fingerprint.
Backups: `parser/Claude outputs/87b_before_consistency_20261217.py`, `21_before_position_20261217.py`.

**Automatic fixes (87b `brief_autofix`, BRIEF_AUTOFIX).** Corey asked whether the next brief would only list the
inconsistencies or fix them; on "Yes, set that up", the clear-cut cases are now fixed in the finished brief (both copies)
before the rules run:
- a "struggle with" card naming what the "good at" card names is removed;
- a Keys to Victory card key naming a player outside the current rotation is removed;
- a tendency whose instruction contradicts its numbers gets the instruction that follows the numbers (`_BC_FIX_TODO`).
  "Misses threes ... -- don't leave him" becomes "-- live with his threes ..."; "Real three-point shooter -- live with his
  threes" becomes "-- close out on him".

Everything else is a judgment call and stays a flag: a key against player cards, two averages, one man on two keys, the
roster page.

Each fix is listed as `fixed: [...]` in the log and the notebook (00 shows it under "done 87_..." with the `!!` lines, up
to 10) and in `uww_brief_check.csv` (severity "fixed"). A new fix belongs here only when one side is ALWAYS right.

Tested by planting all three in the 19:19 Caltech brief: all three fixed, nothing else touched (good-at card and other keys
kept), and the rules that ran afterwards no longer flagged them. On the rebuilt Caltech and Alma copies it fixed nothing,
which is correct. Backup: `parser/Claude outputs/00_before_fixedlines_20261217.py`.


---

## Session roll-up -- 12/15 into 12/17 (the Cal Lutheran and Caltech reviews)

Everything below is in its own dated entry above (12/15 to 12/17); this is the shape of it for the next chat.

**Where things stand (12/17 night).**
- Upcoming opponent: **Caltech Beavers**, UWW @ Caltech, Sat Dec 19 (REFERENCE_DATE 2026-12-19). Cal Lutheran (Dec 18) was
  the one before.
- Corey's last `parser_brief` run was 19:19. Everything built after it (the second Caltech review, the consistency rules and
  automatic fixes, the roster fix, the " on shots" wording) still needs a commit and a fresh `parser_brief` run.

**What this chat built, in order.**
1. Every Cal Lutheran recommended fix (12/15):
   - film v box shooting
   - `reconstructed` exported in 80
   - exact team match in `_tb`
   - the "nan" leftovers
   - the shrunk best / worst
   - Motion from `_ob_rows`
   - the empty-expander fix
   - Cal Lutheran offense from Synergy with a line for the tagging coach
2. Film Tagging (streamlit_app.py):
   - the "Every game in Film Tagging -- tagged and skipped" table, at the bottom with the other expanders, with Status /
     Season / "Game contains" filters
   - the Situation list per team (12/17)
3. Keys to Victory for a head coach (12/16):
   - the "Unknown until tagged" block removed
   - four-factor size
   - transition split into "Run after our stops" / "Sprint back after our misses"
   - the threes-shooter exception
   - player keys folded into team keys
   - 4 bullets a card
4. Shooting reads by volume as well as %: 2.5+ 3PA a game or 35%+ of his shots (85, 85b, 87).
5. Lineups:
   - lineup information in the keys and on the player cards (main five / trio, "They close with", shape lines, on/off)
   - lineup cards behind "Show the Lineup Details"
6. The parser_brief log:
   - `[gap] N s since the line above` lines
   - live status lines during 47
   - 47 still runs every time (Corey: "fine as is for now")
7. Our own player cards say how to USE him ("How to use him": go to / what he does most / coach it).
8. The Caltech reviews (12/17), in four rounds:
   - a. **Mascot routing bug (47 `_pl_team_label`).** "Buena Vista Beavers" filed 183 clips as Caltech's offense. A
     shared last word (the mascot) no longer matches on its own.
   - b. **Threes key.** It follows the box scores, and a cold team now gets "Live with their threes" (31% bar).
   - c. **Cards and fold.** Film v box both ways on player cards; the main five folded into the main trio.
   - d. **Coaches' keys.** A ball-security staff key links only to Offense keys; "pressure" in "keep the pressure on" is
     not a turnover word.
   - e. **Old card errors.** Two skipped-block errors on every opponent card (stint_minutes, a_).
   - f. **CALTECH DEFENSE cards.**
     - the current-rotation rule (3+ games and in one of the last 3), which removed Rodrigue
     - Points allowed uses the keys' numbers
     - "Closes it down" lines on player cards
     - steals / shot-blocker lines in the keys
     - the section folded behind "Show the Defense Details"
   - g. **CALTECH OFFENSE.** The screenshot was all Buena Vista.
     - ONE possession pool: `uww_synergy_extra` adds their Synergy-only games for the keys, the defense card and the
       player cards
     - good-at / struggle-with must be above / below their average
     - the section folded behind "Show the Offense Details", with the tagging-coach line kept on the page
     - player-tendency keys need the current rotation
   - h. **Second review.**
     - one "Take away <him> inside" key
     - the turnover-giver line (Balami)
     - Push / run-after-stops tied to the turnover edge
     - one average per team (pool-plus everywhere it applies)
     - Fancher's three-point instruction
     - on/off lines need 160 minutes
9. **The brief checks itself (87b).**
   - `_BC_RULES` -- seven consistency rules that print `!! [consistency]`
   - `brief_autofix` -- three clear-cut fixes that print `fixed: [...]`
   - Standing rule (section 2): every problem found by reading becomes a rule.
10. **Caltech's roster page (21).** "GUARD/WING" was not a position the line pattern accepted (6 of 11 players read).

**Files changed in this chat** (all with backups in `parser/Claude outputs/*_before_*_202612(15|16|17).py`):
- `00_parser_modes.py`
- `21_roster_pages.py`
- `47_play_calls.py`
- `80_head_to_head_2.py`
- `83_assemble_every_key_to_victory_into_one.py`
- `85_scouting_notes_and_keys_to_defending.py`
- `85b_read_reconcile.py`
- `87_build_html_scouting_brief_for_upcoming.py`
- `87b_brief_check.py`
- `streamlit_app.py`
- `CLAUDE.md`

**How these were tested** (scratch harnesses in the device_bash home, not the repo; they may not survive):
- `~/cttest/rb.py` -- Caltech: 83 + 87 + 87b on a copy of data/ with REFERENCE_DATE 2026-12-19
- `~/caltest/rb.py` -- Cal Lutheran
- `~/brieftest/bin/rb.py` -- Alma, run from ~/brieftest
- `~/bctest.py` / `~/aftest.py` -- the consistency rules and the automatic fixes on a given brief
- `~/lin.py <html> <out>` -- linearizes a brief for reading (strip `{L:...}`)
- To refresh a harness, copy the repo's `data/*.csv` into its data folder first.

**Open / next.**
- After the next parser_brief run:
  - read the `!! [consistency]` and `fixed:` lines;
  - read the `[gap]` lines in the 47 section (Corey was promised where the time goes);
  - confirm Caltech's roster reads 11 players.
- Alma shows two small average notes: our offense 0.85 / 0.86, theirs 0.91 / 0.92. These are the offense cards' `_tb`
  baselines against the keys' pool; unify if it matters.
- The half-court averages (shot-clock keys) stay film-only by design, because only film has the clock.


## 2026-12-18 -- why the GAMES list didn't all come in, and a skipped game that kept a capture slot

Corey asked why each game in parser_models' GAMES list was not exported and put into Film Tagging. Answer, from
`models_20261218_024330.log`:
- **Not part of that run:** the six Hamline / St. Norbert links never appear in the log; the notebook was saved at 7:25 AM,
  after the run.
- **Not played yet:** Platteville @ Dubuque (12/30), Oshkosh @ Platteville (1/2), Stevens Point @ Coe (12/20), MSOE @ Coe
  (12/19) and Concordia-Moorhead @ River Falls (12/29). FastScout's page has no score and no video yet, and the log's "no
  Synergy video link ... posted a day or two late" message is misleading for them. Offered: say "not played yet".
- **Already in Film Tagging:** Coe @ Platteville (12/9).
- **Queued for the next run:** Coe @ Elmhurst (11/21). VISION_MAX_GAMES_PER_RUN = 2 was used up by Cal Lutheran 12/18
  (Synergy not finished logging) and Buena Vista @ Gustavus.

**CONFIRMED BUG -- Buena Vista @ Gustavus kept a capture slot (00 `_bank_batch_open`).** A coach skipped that game whole,
so it had no batch, but it stayed banked: the match took "the first 4 letters of a team word anywhere in the folder name",
and "gust" is inside `tag_2026_11_24_UWPlatteville_AugustanaIL` (same date, open batch). Now a team word must match a whole
team part of the folder name, one inside the other. Checked against every game in `_bank_games.json` and every
`data/play_tag` folder: only Buena Vista @ Gustavus changes (now dropped); every game with an open batch is still kept.
Backup: `parser/Claude outputs/00_before_bankmatch_20261218.py`.


## 2026-12-18 -- "Plays like" v2 (new `parser_lib/85c_plays_like.py`, run from 85's last line; 87 `_similar_of`)

Requested: 'look into the "Plays Like" models that we have built and make them much better using all the data we have
available'.

**What v1 used.** player_comparison.py (section 32) compared listed position, height, the coaches' note tags and five
per-game box numbers. It runs before the play types, roles and Synergy data exist, so nothing about HOW a man plays went in.

**v2** runs at the end of 85, once all of that exists. It compares each upcoming player with every player of the other
teams on file this season, and last season's only when nobody this season scores 60+. Six families, each a 0-1
similarity with its own confidence:
| family | weight | what it compares |
|---|---|---|
| style | 4 | his Synergy play-type mix, from every clip this season plus Synergy-only games (`uww_synergy_extra`); 1 - total-variation distance; confidence = smaller sample / 40 possessions |
| shooting | 2 | three share and rim share of his shots (Synergy strings), plus 3P% shrunk toward 33% |
| production | 3 | per 40: points, rebounds, assists, steals + blocks, turnovers, free throws; z-scored and shrunk by minutes. From the profile when it has minutes, else from every box score on file |
| size | 2 | height (6 in. apart = 0) and G / W / B from the listed position ("GUARD/WING", "WING/CENT" read properly) |
| role | 1.5 | offensive role (41b): same 1, same family 0.5; plus the defensive role (55d) |
| notes | 1 | the coaches' tags, rarity-weighted |

Rules:
- Score = confidence-weighted average x 100, pulled toward 50 when the evidence is thin.
- A guard is never a big's match, and size + tags alone are not a match.
- A measured style under 0.35 (both samples real) rules a pair out. This caught Florescu (64% post-ups) being matched with
  Dudas (style 0.10).
- Top 3 per player. A player we have guarded on film (5+ possessions) leads when he is within 4 points of the best and his
  style agrees, so "How we did" has something to say.
- Every match carries a "why" built from its strongest families, e.g. "within 1 in. in height; both post-ups: 64% of his
  possessions, 44% of Blauch's; both post scorers".

**Files.**
- `uww_player_comparisons.csv` keeps ONE row per player, the shown match: the app's views read one row and one of them
  takes the last.
- `uww_player_comparisons_top.csv` holds all three.

**The brief (87).** The card line reads "Plays like X (pos · role, team) -- a team we have played; <why> (a 75/100 match).
How we did: ...", then "Also like: ..." for the other matches whose style agrees.
- v2 rows use evidence 0.35+ and score 55+ to show (BRIEF_COMPARE_MIN_EVIDENCE_V2, PLAYS_LIKE_SHOW_MIN).
- "weak match" follows the same 0.35.
- PLAYS_LIKE_V2 = False keeps v1.

**Caltech (tested on the current data).**
- Florescu -> Kyle Blauch (Hope), 75
- Williamson -> Brady Miller (Hope), 70; we held him to 0.71 PPP on 16 possessions
- Geffen -> Tucker Walther (Hope), 74
- Balami -> Sam Howard (Olivet), 68; 0.22 PPP on 9
- Getachew -> Donovan Collins (Alma), 75
- Fancher -> Vinnie Adjahoungbeta (Elmhurst), 59 -- the weakest; no close comparable on file
- 9 of 9 lead with a player we have guarded on film.

Backups: `parser/Claude outputs/85_before_playslike_20261218.py`, `87_before_playslike_20261218.py`.


## 2026-12-19 -- the Coe brief review (Dec 29 game; REFERENCE_DATE 2026-12-21)

Corey asked whether the Keys to Victory are in the right order with the right bullets, and to read the run's output.
Log: `brief_20261219_111903.log`.

**The run's own flags.**
- "their defense average is printed as 0.78, 0.81" -- a real bug, below.
- A "0 of 0" note.
- No Coe scouting report: FastScout has none for Dec 29 yet, so there are no staff keys.
- 45 clips out of clock order (47's CLIP ORDER CHECK).
- Hope's roster page read no lines.
- Plays like v2 matched deep-bench players on "0 points and 0 rebounds per 40".

**CONFIRMED BUG -- one team, two names (83 / 87 `uww_same_team`, `uww_canon_teams`).** FastScout says "Coe Kohawks"; Synergy's
clips say "Coe College Kohawks".
- Filters using == or "contains the full name" missed Coe's film (the defense card, the offense section, the player cards).
- `uww_synergy_extra` didn't see that UWPlatteville@CoeCollege was already in the clips, so it was counted twice (190 + 172).
- Now one rule decides "same team": the school words of one name, 3+ letters with generic words left out, are all in the
  other's. Every play_calls load in 83 (`_ktv_load`) and 87 (`_SbData`) rewrites the upcoming opponent's other names to its
  one name.
- Coe's averages now agree everywhere: defense 0.78, offense 0.88.
- The rebuilt pool brought out a "Take away their threes and cuts" key (Strauss 45 of 137 threes).

**Rhoden on two keys (87 player-key coverage).** "Rhoden: when in transition ..." led the Personnel card while "Sprint back
after our misses" already said "Rhoden finishes the most of theirs". A player-tendency key is now also covered by a team key
whose reasoning names him as its finisher, and "transition" / "sprint back" were added to the subjects.

**" on shots" on our side too (83 stop key).** "we give up 1.08 on threes, above our 0.96 average" now reads "average on
shots".

**Plays like v2 (85c).**
- A player needs PLAYS_LIKE_MIN_MINUTES (40) minutes or 5 possessions, on both sides.
- Production compares only when both have 40+ minutes.
- "set()" tags are read as none.

Backups: `parser/Claude outputs/83_before_teamcanon_20261219.py`, `87_before_teamcanon_20261219.py`.


## 2026-12-19 -- the brief's wording: rate first, one finding per sentence (the Coe before/after)

Requested: Corey asked which writing skills would help the brief; I showed before/after examples on the Coe brief using
brevity-briefing + plain-language, and he said "Yes, make all those changes". All of it is in the sentence TEMPLATES, so every
opponent's brief gets it. Backups: `parser/Claude outputs/{83,87,87b}_before_wording_20261219.py`.

**83 (keys)**
- `_ktv_against(v, b, who, tail)` -> "against their 1.02 average on shots": the rate first, the comparison second, and no
  "above / well above" direction word to argue with the numbers. Used by the Attack (`_pair`), Counter, Stop and transition keys.
- Each of those keys is now TWO sentences, one per team: "They score 1.13 PPP on threes (137 Poss), against their 1.02 average
  on shots. We give up 1.08 on threes (150 Poss), against our 0.96 average on shots." The "N% of their offense" clause left the
  Stop key's reasoning (it is still in the evidence / app). Counter: "...against their 0.92 average on shots. It is 12% of our
  offense (0.54 PPP, 68 Poss)."
- `_ktv_share(c, n)` -> "Strauss finishes the most: a third of them (45 of 137)" (plain "(45 of 137)" when the share is not a
  round one). Transition: "Rhoden finishes the most: a quarter of them (25 of 104) -- find him first." KEEP "<Sur> finishes the
  most": 83's one-man-one-subject merge and 87's coverage check both match it.
- The Pressure-the-actions bullet: our forced-turnover half is its own sentence, after their rate and the giver.
- Late-game foul key line: "Foul: Bryte 54% (27 of 50), ... · Don't foul: Rhoden 78% (29 of 37), ... · Team: 64%." (87 shows the
  card line when it starts "From the line" / "Foul:" / "Don't foul:"). Headline unchanged.
- "They play without a true big N% of the time" is about THEIR help defense, so it now rides only on an Offense key that attacks
  the rim (rim / paint / drive / inside / post / cut / roll in the headline). No such key -> the line is left out (Coe has none).

**87 (brief)**
- Transition tendency: "Their transition target: he gets to the rim on 80% of his trips, 1.02 PPP (20 trips) -- sprint back and
  find him on the left wing; pressure him in the open floor" (was "When in transition, they are trying to find him and he...").
- Ball-screen tendency: "Ball screens, a passer first: 0.64 PPP (69 Poss); passes out of 28, then 12 to the rim -- tag the roll".
- Plays like: "Plays like Seth Bunders (G, Ripon), a 68/100 match: both primary ball handlers; ..." -- "a team we have played"
  and the role dropped (the why says it), "(compared on ...)" is the hover text on "Plays like", "How we did: 0.93 PPP allowed
  (15 Poss), 14 points, 4 of 11 shooting, ...".
- CONFIRMED BUG (fixed): a PAST-season match (compared_season set and not SEASON -- Breitenbach -> 2025-26 Bunders) printed
  "How we did" and lineup lines from this season's games. It now prints neither.
- TEAM COMPARISON "Expected": three lines -- "Expected: Coe 72, UW-Whitewater 69" (leader first) / "Shot quality (eFG%) decides
  it: -3.0 points a game to them." / "How it's built: each team's season rates against the other's, at 70 possessions. A
  projection, not a prediction." (+ "Only N and M games so far: read the gap as a range." under 6 games). The long method is the
  new "Expected score" definition in "How this brief was built".

**87b (brief check) -- two new rules in `_BC_RULES`, scoped to the KTV cards and the key-tendency summaries (`_bc_key_text`)**
- "one sentence, not two": a sentence with a PPP or % in it over `BRIEF_CHECK_LONG_WORDS` (35) words.
- "one finding per sentence": two rate+sample findings joined by ", and".
- The one-average rule's regex reads "against"; the numbers check's our-offense pattern now needs a "We score" clause and skips
  "average on shots", or it read our DEFENSE average ("We give up ..., against our 0.84 average") as our offense.
- Both new rules found real ones on the first run (Rhoden's 38-word transition line; Caltech's 43-word turnover bullet), and
  both were fixed in the templates. Coe and Caltech harnesses: clean apart from Caltech's stale roster copy.

Not changed (said so to Corey): the drives key ("Don't allow Coe to drive...") keeps its wording; headlines are unchanged.


## 2026-12-21 -- Film Tagging: one team's offense across every game

CONFIRMED CHANGE (requested: "I want the film tagging in the application to allow for selecting all of UWPlatteville's
offensive possessions regardless of what game they are a part of"). `streamlit_app.py` only; nothing in the parser and no
batch is rebuilt. Backup: `parser/Claude outputs/streamlit_app_before_teamtag_20261221.py`.
- A **Team** list above Game (12/21, requested: "Instead of adding that to the Game drop down, create a new Team drop down"):
  "<team> offense -- every game (N games)" for every team on offense in `FT_TEAM_MIN_GAMES` (2)+ open Film Tagging batches
  (skipped games and "fix" batches are not counted). Picking a team hides the Game list; "-- no team (pick a game) --" is the
  default and leaves Game as it was. Session key `ft_team`; the address keeps it in `ftg` as before. Today: Platteville (7), Hamline, St. Norbert,
  Eau Claire, River Falls (2 each).
- `_ft_team_batch` is a VIEW: that team's plays (by each play's `offense`) from every batch, oldest game first, each keeping
  its own clip key, video (absolute path) and game (`_src`, `_src_game`; the clip header names the game). Situations come
  from each clip's own game (`_tags_of`); the Situation list shows only that team's choices. No "Skip this whole game" here.
- Saving: `_ft_team_split` turns the block's payload into ONE FILE PER GAME, with that game's "game" / "run" and the usual
  file name -- the same file a save from the game itself writes (plus `team_view`), so the parser, "already saved", the hidden
  saved clips and the per-game batches all behave exactly as before. `_ft_saved_clip_keys` / `_ft_skipped_clip_keys` take the
  union of the view's games. The no-callback fallback saves the split files directly (download buttons on failure).
- Tested offline on the real batches: 665 Platteville plays from 7 games, all Platteville offense, videos found; a 3-clip
  save from 2 games became 2 files, each with only its own game's clips. Not yet seen in the running app.


## 2026-12-21 -- Film Tagging: Defense starts on Man-to-Man

CONFIRMED CHANGE (requested: "Most teams play Man-to-Man defense and our tagging coaches want to default it to always that
instead of having it be blank"). `streamlit_app.py` only.
- `FT_FIELD_DEFAULTS = {"defense": "Man-to-Man"}` (beside `_pr_app_packages`); `_ft_apply_defaults` fills it into every Film
  Tagging batch (`play_tag` packages, so the Team view too) where a field has no coach answer and no automatic answer, spelled
  as the batch's own list spells it. Title-check batches are untouched. Add {field: value} pairs to default other fields.
- It acts like an automatic answer left alone: shown as plain "Man-to-Man" (no "!" -- it is a standing default, not the
  model's guess), saved with verdict "right", prefilled and accepted_default, so 47 takes it as the clip's tag and 53 (Tag
  model) does not learn from it. Changing it or setting it to -- works as before. Answers carry `"default": true`.
- A clip saved with NOTHING on it but untouched defaults is still "nothing to tag" (recorded as skipped, as since 11/16):
  `_pr_payload` drops those default-only answers first, so clicking Next through a free-throw clip doesn't tag it Man-to-Man.


## 2026-12-21 -- Film Tagging: the "1" hot key for a play call

CONFIRMED CHANGE (requested: "I want the coaches to be able to use the "1" key to create their own hot-key ... set the play
call to whatever text they enter. Then they could use that hot key for each possession until they re-set it").
`streamlit_app.py` only, in the Film Tagging browser script.
- The purple Previous / Next bar has a "1 =" box. Pressing **1** (not while typing in a box) puts that text into the clip on
  screen's play-call "or type another answer" box -- a typed answer wins over the list, so it is the play call when the block
  is saved. The bar flashes "play call: <text>"; with the box empty it says so and focuses it.
- The text is kept in the browser (localStorage "ftHot1", in-memory fallback) until the coach changes or empties it, so it
  carries across blocks, games, the Team view and refreshes. Enter / Esc in the box just leaves it (no Next).
- Python hands the script each clip's play-call box key (`_pck`, the widget key `<kp>_t_<run>_<pi>_<fi>_ft` -> class
  `.st-key-...`); the value is set with the native input setter + input / change events so Streamlit's form sees it.
- JS checked with `node --check`; not yet seen in the running app.


## 2026-12-21 -- parser_models exports up to 4 games a run

CONFIRMED CHANGE (requested: "Change it from exporting 2 games to exporting 4 games in parser_models"):
`VISION_MAX_GAMES_PER_RUN = 4` in parser_nb (was 2). 46 already takes the first N games of its ordered list, so nothing else
changed. A Synergy Editor export is roughly 10-15 minutes a game plus capture, so a run with 4 new games is that much longer.


## 2026-12-22 -- "Every game in Film Tagging" counts Synergy playlist-export tags

CONFIRMED CHANGE (requested: "In the 'Every game in Film Tagging -- tagged and skipped' table ... make sure to include any of
the tagging that was done within a Synergy playlist export as well"). `streamlit_app.py`, `_ft_games_summary` only.
- A game tagged in a coach's Synergy export (uww_play_calls rows with `tag_format` other than "App", e.g. Legacy /
  Structured) is listed even with no Film Tagging batch or save -- status "Tagged in Synergy". Such games usually have no
  video, so a game with no captured clips now counts all of its clips (before: captured clips only, so they read 0).
- Two new columns split "Tagged": "In Film Tagging" (tag_format "App" plus app saves since the last parser run) and "In
  Synergy export". The totals line and the footnote say so; exhibitions are left out of the parser's counts.
- Checked offline on the real data: WRF@NOR (183) and WRF@SOO (158) now appear, 100% tagged in Synergy; the Film Tagging
  games' numbers are unchanged.
- (12/22, requested: "change the "1" key in film tagging to be for filling in the formation and pressing the "2" key for
  filling in the play call") `FT_HOTKEYS = {"1": ("formation", ...), "2": ("play_call", ...)}` beside FT_SAVE_EVERY; the bar
  draws one "<key> =" box per entry (rebuilt when the map changes), each key fills that field's "or type" box on the clip on
  screen. Stored per FIELD (localStorage "ftHot_formation", "ftHot_play_call"), so the old play-call text in "ftHot1" does
  not land in the formation box. Add a key by adding an entry. JS checked with node --check.


## 2026-12-22 -- parser/inputs/uww_clip_frames.csv is no longer in git

GitHub Desktop refused the commit: uww_clip_frames.csv reached 105 MB (GitHub's limit is 100 MB; it was 99.6 MB at its last
commit). The app never reads it -- only the parser, from disk. Added to .gitignore and `git rm --cached` (index only; the
file stays on disk and the parser is unaffected). The next commit records it as deleted from the repo; history keeps the old
copies. Do not re-add it. If another parser/inputs file nears 100 MB, treat it the same way.
- (12/22, requested: "Also add a "3" key for ball screen coverage") FT_HOTKEYS gained "3" -> ball_screen_coverage. It fills
  the play-level "Ball screen coverage" or-type box; a typed answer there counts (the list path in _pr_payload), but a
  coverage in the clip's Actions table still wins, as before.


## 2026-12-22 -- Film Tagging dropdowns cut to fixed lists (Situation, Formation)

Corey marked every dropdown option Keep / Change / Remove in the Sheet "Film Tagging dropdown lists"
(https://claude.ai/artifact/Dji9K9Y7uRZcPzQq2HhMLw; source CSV in parser/Claude outputs/film_tagging_dropdowns_20261222.csv,
built from the `vocab` of every data/play_tag batch). Done so far: Situation and Formation.
- `FT_FIELD_OPTIONS` (streamlit_app.py, beside FT_FIELD_DEFAULTS): a field listed there offers only those choices, in that
  order; `_ft_apply_defaults` swaps them into every Film Tagging batch's vocab. Situation: Half court, ATO, BLOB, SLOB,
  Opener, Opener (2), None. Formation: 5 Out, 4-1, 3-2, Horns, BOX, Diamond, I FORM, Spread, Knicks, 77, ISO.
- Dropdown only: saved tags are untouched, an old answer outside the list still shows on its own clip, the "or type" box takes
  anything, the parser is unchanged. Transition / Offensive rebound left the Situation list on purpose (marked Remove); the
  Situation FILTER still finds them from Synergy's play type.
- Still to do when Corey marks them: Play call, Play call subcategory, Defense (+ press), Ball screen coverage -- and, if he
  wants, merging old spellings in the saved tags (that would be a parser rename map, e.g. PLAY_CALL_RENAMES).
- (12/22, requested: "I reordered the defense dropdowns and would like it that way in the app") `FT_FIELD_ORDER["defense"]`:
  the order from the Sheet (Man-to-Man, Token Press, 1-3-1 ... ZONE, then the press answers), nothing removed. Applied in
  `_ft_field_widgets` after the defense and press lists are merged; each answer is still saved to its own field (defense or
  press). Man-to-Man is also the default, so it shows first either way.


## 2026-12-22 -- Film Tagging Situation: "BLOB / SLOB (likely)"

Corey: "I believe that there are BLOB and SLOB possessions showing up in the film tagging situation of Half Court" -- true.
Checked against the 3,018 coach-tagged situations in uww_play_calls: 10.7% are BLOB / SLOB (324), and the untagged fallback
(Synergy play type, then pred_situation) found 14 of them; 298 read "Half court". The previous clip in the same game is the
tell: the SAME offense's non-shooting foul (122 OB / 34 not), Synergy "No Violation" (92 / 49) or "Non Possession" (9 / 4)
-> about 72% precise, 69% recall.
- `_ft_situation_tags` (streamlit_app.py): an untagged clip that would fall to "Half court" and follows such a clip is
  "BLOB / SLOB (likely)" -- its own Situation choice (in _FT_SIT_ORDER and the per-team list), out of Half court. A coach's
  play_situation, Synergy's Transition / Offensive rebound and a BLOB / SLOB model guess all still come first.
- Filter only: no tag is written and the parser is unchanged. Checked on UWW @ Cal Lutheran (12/18): 18 clips moved.
- Possible later step: feed the same "previous clip" signal to the parser's situation model (pred_situation) or to the
  BLOB/SLOB rows of the briefs' untagged estimates.


## 2026-12-22 -- a done banked game stayed banked because of the word "college"

Corey: "Why is it still doing things like this for games that are in the past?" -- 47 printing "[bank] Alma Scots vs Earlham
College Quakers: ... both fives found for 321 of 395 clip(s)" on every run. Alma vs Earlham (11/22) is in no GAMES list and
has no Film Tagging batch, but `_bank_batch_open` (00_parser_modes.py) matched it to that day's tag_2026_11_22_Hamilton_CoeCollege
batch: "college" from "Earlham College" is inside "CoeCollege". The 11/19 rule (a remembered game stays banked only while its
batch is open) therefore kept it, and 47 re-attached its lineups (FastScout play-by-play fallback) every run.
- Fix: words that name no one team (college, university, state, saint(s), tech, institute, christian, lutheran, wisconsin,
  illinois, north / south / east / west, central) are not matched on. Checked against inputs/_bank_games.json: Alma vs
  Earlham is now dropped; every game whose batch is really open still matches.
- Backup: parser/Claude outputs/00_before_bankwords_20261222.py.


## 2026-12-22 -- Coe KTV review (brief_20261222_192308), three fixes

Corey asked again whether the Coe keys are in the right order, whether the bullets are right, and whether the brief's
"tag this" flags point at the most important things. Brief check: clean (3 notes). Fixed:
- 83 "Pressure the actions they turn it over on" scored 73 on "16% of their ball screens against 14% on everything": its
  impact came from section 30's film-only gaps (ISO 30% v 13%, ball screens 23% v 13%), not the pooled rates the card prints.
  Now `_gl2` = the gaps as printed. In the Coe harness it left the top of the Defense card; "Take away their cuts" took its place.
- 83 "They play without a true big" landed on "Attack them with spot-ups and cuts" (the host regex had "cut") and split its
  "they give up / we score" pair. Host regex: rim|paint|drive|inside|post|roll; on an offense key the line goes LAST.
  Coe has no such key, so the line is left out.
- 87 our own players' cards said "Their transition target" (Madson). `_kt_transition_line(..., ours=side == "UWW")`.
Backups: parser/Claude outputs/83_before_coe2_20261222.py, 87_before_coe2_20261222.py.

Tagging analysis (told Corey, nothing built yet): Coe's offense 177 of 469 possessions tagged, defense 175 of 305; Hamilton
(186) and MSOE 12/19 (184) are untagged; 0 of 33 ball screens run AGAINST Coe have a coverage tagged; 118 of 175 tagged Coe
defensive possessions have no defense type. Proposed: a "What to tag next" list ranked by how much a tag could move a key
(edge size x usage x how thin the tagged sample is), with the clips linked.
Also seen: 54_tracking_insights took 46.4 min of the 76-min brief run.


## 2026-12-22 -- "What to tag next" (requested: "Yes. Build all of that.")

87 `_tag_next_rows()` / `_tagnext_html`: a ranked list that leads NEEDS TAGGING OR STAFF INPUT (BRIEF_TAG_NEXT = False turns it
off; BRIEF_TAG_NEXT_MAX = 6 rows; not in analysis-mode team reports). value = how much it matters to us x how big the gap
already looks x how thin the tagged sample is. Built from the opponent's this-season clips (_pcc_all, possessions, not
skipped). Candidates:
- coverage: ball screens run AGAINST them with no defense_coverage, weighed by our own ball-screen share of offense.
- defense: their defensive possessions with no defense_type (Film Tagging defaults to Man-to-Man: "check it, don't click
  through it").
- play type: each Synergy play type of their offense (10+ Poss, 5+ untagged) -- gap from their all-film average (_tb) x share
  x untagged share; the line prints the GAP, not a second "their average" (87b's one-average rule).
- inbounds: likely BLOB / SLOB (previous clip = their own non-shooting foul / No Violation / Non Possession) with no situation.
Each row reuses `_ktv_untag_flag` (red arrow -> Film Tagging clips, purple -> Synergy; saved-but-blank clips -> uww_brief_retag.csv
with field coverages / defenses / plays / situations). 55c's fix-saved-plays now understands "defenses" and "situations".
Coe harness: ball-screen coverage (18, 0 of 18 tagged, ball screens 24% of our offense), man or zone (94 of 143), spot-up (43),
post-up (21), transition (38), P&R ball handler (60). Caltech: man or zone first.
Also:
- The KTV player cards lost their "N plays / actions untagged" flags and the "No play calls / actions tagged on these yet"
  lines (they rode on 3-possession lines); the "Be aware of ..." lines stay.
- Coverage check: a tendency "Not a three-point shooter" is covered by a drive / paint / rim key that names him (Bryte), so it
  folds into that key instead of outranking it.
Backups: parser/Claude outputs/55c_before_tagnext_20261222.py (87/83 backups from the same day's Coe review).
Not built (said so): Rhoden's high-volume ball-screen line weighting; a small-sample discount on "Late and close"; 54's 46 min.
- (12/22, requested: "Make sure it includes a note if any of our games haven't been tagged") `_tag_next_ours()`: under the
  ranked list, always, "Our games not fully tagged" -- every UW-Whitewater game this season with 5+ (BRIEF_TAG_NEXT_OURS_MIN)
  untagged possessions (ours or theirs, not skipped), newest first, with red / purple arrows; or "every UW-Whitewater game this
  season is tagged". Coe harness: UWWhitewater@Caltech (Dec 19), 152 of 152 untagged.


## 2026-12-23 -- the COE OFFENSE / NEEDS TAGGING area cleaned up

Requested ("This area needs to be cleaned up", on a screenshot of COE DEFENSE / COE OFFENSE / NEEDS TAGGING):
- The opponent-offense "For the tagging coach" line said "none of Coe's offense is coach-tagged yet" while 68 of their 309
  possessions on film were, and carried six arrows plus "+ 338 in 4 games not in Film Tagging". It is now one sentence: how
  many ARE tagged (and how many more sit in games not in Film Tagging), and a link to What to tag next. The arrows live there.
  Keep its markup `<p class="mini"><b>For the tagging coach:</b>` -- _sb_collapse finds it by that to keep it out of the fold.
- WHAT TO TAG NEXT is its own section (id "tagnext"), always open (added to the BRIEF_FIXED_SECTIONS default), right above
  NEEDS TAGGING OR STAFF INPUT, which stays closed. A play-type row with a gap under 0.05 says "about what they score overall".
Backup: parser/Claude outputs/87_before_tagclean_20261223.py.
- (12/23, requested: "I don't need two headers for Offense and Defense. I think the collapsible area is a good enough header")
  The opponent OFFENSE / DEFENSE fold in _sb_collapse no longer prints the section's header bar: the closed bar
  (details.rosdet.tcdet.secfold) carries the section's title with its icon, its footnote marker and any season tag, and the
  tagging coach's line as a second line in the bar. CSS .secfold makes the bar read as a header. Our own sections unchanged.
- (12/23, requested: "COE OFFENSE tagging information should not be in there. And the What to Tag Next should be in a
  collapsible section.") The opponent-offense tagging line is no longer in that section's bar: the builder stores it in
  `_SB_TAG_COACH_LINE` (reset every build) and WHAT TO TAG NEXT prints it first. WHAT TO TAG NEXT is a closed bar
  (details.secfold, data-ownsect="1" -- _sb_collapse's _is_stop treats that as a section boundary, or it would fold into the
  section before it): "N things for the tagging coach, ranked, with the clips · M of our games not fully tagged". Removed from
  the BRIEF_FIXED_SECTIONS default.


## 2026-12-23 -- one red arrow per row (requested: "Why are there so many arrows?" -> "Yes, build those out")

A flag's clips from several games got one red Film Tagging arrow PER GAME (a Film Tagging link opened one game), next to
the purple Synergy arrow -- five arrows on a row with no labels.
- Brief (87 `_ktv_untag_flag`): clips from 2+ games get ONE red arrow, `?page=analytics&atab=film&ftk=<batch slug>:<clip>.<clip>|
  <batch slug>:...`. One game keeps the old ftg / ftc link. Applies to every untagged flag, not only What to tag next.
- App (streamlit_app.py `_ft_page`): `ftk` opens a "Clips from the scouting brief" view -- `_ft_team_batch(..., keep=)` builds
  it from exactly those clips, whoever had the ball (team None), across the named batches; it rides the Team view machinery,
  so each save is split back into one file per game. It selects itself once per link (`_ftk_used`), situation "All", and
  "Show every game again" clears it. Checked offline: 2 + 2 clips from two batches -> a 4-clip view.
Backup: parser/Claude outputs/streamlit_app_before_ftk_20261223.py.


## 2026-12-23 -- SHOT QUALITY BY CONTEST out of the brief

Requested ("I'm not sure this is important information"): Synergy's open / guarded split (Coe: 23 open, 56 guarded shots) has
no game-plan action and was the only thing NEEDS TAGGING OR STAFF INPUT still showed. `BRIEF_SHOT_CONTEST` (default False)
skips its staff_table; with nothing left, NEEDS TAGGING does not print at all. The app keeps the table. WHAT TO TAG NEXT is
unaffected (it is its own section now).


## 2026-12-23 -- UWW offense cards v the keys / tendencies; UWW OFFENSE folds

Requested: "Go through the UWW Offensive Cards and make sure that all of these show up in Keys to Victory and Player Tendencies
correctly. Then make this a collapsible section similar to how the opponents offense looks."
- 83 "Go to our best play call" ranks LOOKS (Motion - Zoom 1.44, 9 Poss); the cards rank named sets (Hawkeye 1.40, 10 Poss).
  The key now adds "Our best named set is Hawkeye (1.40 PPP, 10 Poss)" with its clips when the best named set (uw play_call_summary,
  Play call level, 8+ uses KTV_BEST_SET_MIN, no motion / flow / inbounds, above our average) is a different one.
- 87 What to tag next's ball-screen coverage row adds how OUR ball screens did against each coverage, from the same
  play_call_summary rows the Actions card prints ("0.33 PPP against over | high hedge (6 Poss), 0.50 against switch (6) ...").
- 87 _sb_collapse: UW-WHITEWATER OFFENSE now folds like the opponent's (its closed bar is the header);
  BRIEF_UWW_OFFENSE_FOLD = False brings the open cards back. Our defense is unchanged.
Not changed, told Corey: the Clutch card (0.96 PPP, 49 Poss) and the Late-and-close key (1.00, 53) use different pools, as do
the Tempo card's transition (1.05, 83) and "Run after our stops" (1.06, 106); BLOB 1.15 (35), Snap 0.44 (9) and DHO 0.60 (20)
have no key.
Backup: parser/Claude outputs/83_before_uwwcards_20261223.py.
- (12/23, requested: "Yes do all of those")
  * `_ktv_uww_card(level, name_rx)` (83): our own side of a key prints the card's number (uww_play_call_summary, side UWW, our
    offense, this brief's opponent). "Run after our stops" uses the Situation / Transition row; "Late and close" uses the
    Game situation / Clutch row (the line's link still opens the clips). Coe harness: 1.06 (77) and 1.00 (47), = the cards.
  * New keys from our own cards: "Limit our <action>s" -- a primary action with 15+ uses and 0.20+ under our average
    (KTV_OUR_WEAK_MIN / _GAP), who runs it most, and what teams score on it against this opponent; "Lean on our <BLOB / SLOB /
    ATO> sets" -- 20+ uses and 0.20+ over (KTV_OUR_SIT_MIN / _GAP), our most-run play call there, and how this opponent defends
    it. Coe: "Limit our handoffs" (0.60, 20 Poss; McEwen 11; teams 0.38 v Coe on 8) 47; "Lean on our BLOB sets" (1.15, 35;
    Motion 8 at 1.00; teams 0.38 v Coe on 8) 53. One of each at most.


## 2026-12-23 -- KTV review of Coe (brief_20261223_170304) and St. Norbert (analysis_20261223_190944)

Both brief checks clean. Fixed:
- 83 every sentence split skips "St." / "Mt." / "Jr." / "Sr." / "vs." -- the St. Norbert closeout key read "against St. Four or
  five of their players ... Norbert's 41% as a team." (the lineup-shape line was inserted after "St.").
- 83 `_ktv_share` now returns its own separator: ": a third of them (45 of 137)" or " (18 of 101)" -- "Cox finishes the most:
  (18 of 101)" had a stray colon. The "(c of n" link anchors are unchanged.
- 87 KTV player cards: "Be aware of ..." lines need 5+ possessions (BRIEF_KTV_PLAYER_MIN_POSS 3 -> 5): Bryte's card showed
  "Motion (1.10 PPP, 4 Poss)" and "a ball screen (1.13 PPP, 3 Poss)".
- 83 "Against their <defense>: ..." -- impact halved when we are not better against that defense (St. Norbert: man 100%, we
  score 0.87 against it v our 0.88; the key was 2nd of 36 on our best plays alone).
Told Corey, not changed: St. Norbert's "Man-to-Man 100%" may be the Film Tagging default (72 of 94 tagged); "Hawk" and
"Hawkeye" are two play calls (same set?); Bryte / Stuckey / Brown "draws a shooting foul" tendencies rank 75-79 on 7-11 fouls.
Backups: parser/Claude outputs/83_before_review1223_20261223.py, 87_before_review1223_20261223.py.


## 2026-12-23 -- "Questions for the tagging coach" in WHAT TO TAG NEXT

Requested: questions like "Hawk / Hawkeye -- same set?" "to show up under the WHAT TO TAG NEXT section because that's the
person that would look into it". 87 `_tag_questions()`, under the ranked list (before "Our games not fully tagged"), up to 8,
each with a purple Synergy arrow on the clips:
- two play calls of ours or the opponent's (3+ Poss each) that look like one set: one name the start of the other inside a
  word ("Hawk" / "Hawkeye"), or spelling ratio >= 0.86. Skipped: names differing only by a number ("Horns #1" / "#2",
  "Snap 10" / "20") and a name that is the other plus another WORD ("SLOB" / "SLOB Motion" -- a variant). Answer -> merge
  with PLAY_CALL_RENAMES (47 / parser_nb).
- a team tagged in one defense on 95%+ of 30+ tagged defensive possessions (Film Tagging's Man-to-Man default): "is it real?"
The bar's summary adds "· N questions". Coe harness: Hawkeye / Hawk; Coe Man-to-Man 49 of 49; ours Man-to-Man 396 of 396.


## 2026-12-23 -- drives: both hands, and "both ways"

Requested (Beck, UW-Oshkosh analysis: "Beck drove right on 4 of 8 but it is making it sound like he always drives right. I would
want to know how well he does driving both ways ... even if it doesn't add to the overall point total"). 87:
- `_kt_drive_line`: the detail line adds " · By hand: right N, X.XX PPP -- <finishes>; left N, X.XX PPP -- <finishes>" when he
  has drives both ways. Information only: the edge / score are unchanged.
- The headline is "Drives both ways (4 right, 4 left), ..." when the stronger hand is under 60% of his drives; otherwise
  "Drives right (6 of 9), ..." as before. The "Off the drive" parsers (headline builder, UWW how-to-use-him) ignore the tail.
Coe harness: a 9-right / 9-left driver reads right 1.18 PPP (7 at the rim, fouled 4) v left 0.00 (0 of 5 at the rim, 3 turnovers).


## 2026-12-23 -- the formations and play calls behind every tendency and key

Requested (Beck's drives, UW-Oshkosh): "I would want to know which formations or play calls that are happening when he is driving.
If that information is not available yet because a lack of tagging, I would want bullet point or information line there that says
it's unknown which of those happened until tagged. I want this generalized to all keys to victory and player tendencies." 87:
- `_KT_CTX_TOPICS` maps a line's words to the Synergy part it is about (drives, pull-ups, threes, ball screens, the roll, post-ups,
  spot-ups, off screens, handoffs, cuts, isolations; transition / putbacks -> nothing, they have no formation or call). The
  earliest match in the line wins.
- `_kt_ctx_rows(m, name, rx)`: his possessions where HIS part of the string matches (not in transition).
- `_kt_ctx_from_rows(rows)`: "Formations: 5 Out (22), 4-1 (2) · Play calls: Gold (15), Motion (11), +8 more" (spellings merged
  ignoring case / punctuation), then the never-tagged ones as the usual `_ktv_untag_flag(..., "possessions")` (red / purple
  arrows) and "N saved without a formation or play call". None tagged -> "Formation and play call: unknown until tagged" + flag.
  Only decode_quality Untagged / blank rows go to the flag, so nothing saved is put on the re-tag list. `BRIEF_CTX_MIN` (2).
- Player tendencies: every offense candidate gets `ctx_for = (side, name)`; the line is drawn under the headline on opponent
  cards (`_kt_html`) and our "How to use him" cards (`_kt_html_ours`). Information only, no score change.
- Keys to Victory: `_ktv_key_ctx(k)` -- the plays 83 registered for the key's sentences (`uww_ktv_clip_links`), or, for a
  player-tendency key, his possessions of that play type. Shown on the card under the lead key and every other key.
Coe harness: 97 such lines, brief check clean.


## 2026-12-23 -- drives say how well he finishes, and which hand he finishes better with

Requested: "I also need to know how well he finishes those, either PPP or shooting % ... And if he drives left more often but
finishes better when driving right, we also need to know that information." 87 `_kt_drive_line`: the text gains
" · Finish: 0.59 PPP, 2 of 9 shooting" (all his drives; shooting = his own shots off the drive, fouls left out) and each hand in
"By hand" gains its shooting. The headline (~4857) reads
"Drives both ways (9 right, 9 left), mostly to the rim (12 of 18): 0.59 PPP, 2 of 9 shooting · better going right (1.18 v 0.00 PPP)"
-- the hand part only when each hand has BRIEF_KT_HAND_MIN (3)+ drives and the gap is BRIEF_KT_HAND_GAP (0.25)+ PPP, so it also
catches "Drives left (8 of 11) ... · better going right". "(12 of 18 drives)" became "(12 of 18)" to stay under 87b's 35-word
sentence rule; the "Off the drive" / "Drives ..." parsers ignore the new tail. PPP uses the clip's points (free-throw trips carry
expected points, e.g. 1.40). Score unchanged.


## 2026-12-24 -- Tagging Model Feedback: the ball-screen coverage model, reported and taught every parser_models run

Requested: "I really want to work on getting the ball screen coverages to be accurate ... report to me how well it does, as well as
create another collapsible section ... called "Tagging Model Feedback" that shows the 5 highest confidence ... and the 5 lowest
confidence ... clips of ball screen possessions. Give me a way to export the results to feed this information into our models. I would
like to do this every time parser_models is run."
- **`55g_coverage_feedback.py`** (new; run from 55c just before the clip-video push, only when RUN_TAG_MODEL). Prints `[coverage model]`
  lines (shown live, 00 quiet_show): held-out accuracy v always guessing, by coverage, by how sure it was, coaches' feedback so far, how
  many tagged ball screens have no coverage. Picks the COVERAGE_FEEDBACK_CLIPS (5) most and least sure ball-screen clips with no coverage
  and with video, never one already answered. Writes `data/model_feedback/coverage/feedback.json` + videos (videos branch, .gitignore'd on
  main) and a row in `data/uww_coverage_model_history.csv`. It keeps its own small model: when 53 falls back to "always the usual answer"
  every clip has the same confidence, so 53's own numbers can't rank clips.
- **App**: `render_tagging_model_feedback()`, an expander under "Every game in Film Tagging". Save writes
  `play_review_coverage_feedback_<run>_<time>.json` on the saves branch, `kind: "coverage_feedback"`, list `feedback` -- on purpose NOT
  `answers`, so nothing that reads Film Tagging saves sees it: no clip becomes tagged, no batch changes. CSV export of every answer.
- **53**: `_tm_feedback_answers()` adds those answers as coverage labels (a coach's own tag always wins).
- **CONFIRMED BUG (fixed, 53)**: every spelling was its own coverage ("switch", "HIgh Hegde", "under1") and "none" / "No ball screens" were
  learned as coverages. `_tm_cov_labels` gives each one name for teaching only (tags unchanged); COVERAGE_LABEL_RENAMES adds more.
- **CONFIRMED BUG (fixed, 53)**: the frame PCA was refit every run, so with TRAIN_MODELS = False a saved model that uses frames read numbers
  that no longer meant what it had learned. Saved to `_tag_model/frame_pca.joblib` when models train, reused when they don't.
- **What the offline test found**: 26 Nov model 30% v 30% guessing. With 262 cleaned labels the best of 21 input / setting combinations got 32% v 31%.
  The model mostly says Switch. Showing it up to 8 tagged clips of the same defense in the same game got 37%. Nothing in the 5 whole-court
  frames or the Synergy string says much about coverage: more labels first, then pictures of the screen itself.
- Harness: `~/covwork/run.py auto|false`, `t.py` (app, streamlit AppTest). Not seen in a real run yet.


## 2026-12-24 -- first real run of Tagging Model Feedback (models_20261224_044528, 136 min), and the 30-minute video push
- Ball-screen coverage: 26% right v 27% always guessing "Switch" (354 clips, 31 games held out in turn). Found Switch 66 of 94, High Hedge
  12 of 46, Drop 6 of 45, Over 3 of 69, Under 3 of 34, Flat Hedge 2 of 30, Stay 0 of 22, Jam 0 of 14. 75%+ sure: 3 of 6 right. 1,304 ball
  screens in tagged plays have no coverage; 402 of them were saved in Film Tagging (uww_play_calls, tag_format App).
- Full retrain, other fields v guessing: primary action 75 v 56, screener 67 v 12, formation 52 v 35 (now trusted), situation 77 v 69,
  defense 97 v 91, off-ball coverage 58 v 51, play call 46 v 45, press 85 v 85, screen defender 16 v 29.
- **CONFIRMED BUG (fixed, 55c `_push_clip_videos`)**: the "flatten" push at the end re-offers every clip and timed out after 30 min on every
  recent run (12/6 to 12/24). The clips themselves were already on GitHub. Off now (VIDEOS_FLATTEN = False); this supersedes the 11/17 note
  that the flattening push "carries a single commit object". The videos branch now keeps history, so it grows.


## 2026-12-24 -- close-up pictures of the screen for the ball-screen coverage model

Requested: "Do not set up those 5 games back into film tagging. You should build the close-up pictures of the screen so we can make the
model better." (So: never reopen saved plays for coverages unless Corey asks.)
- **`53c_screen_closeups.py`** (new, run from 53) + **`ball_spotter.pt`** (0.3 MB, trained 12/24 on 627 ball sightings from 98 of our clips).
  Per clip, ~6 frames a second at 960 wide: players (yolo11n), ball (yolo11s + the spotter), follow the man with the ball with the
  camera's pan taken out, pick the 2 moments when 2-3 players bunch up on him away from the rest, cut 6 close-ups from 0.4 s before to
  1.9 s after each, turn them into numbers (yolo11s-cls -> PCA 12). No team colours: that failed too often.
- Saved per clip: `_tag_model/closeups/<sha>.jpg` (rows = the 2 moments), `.json` (when), numbers in `closeup_numbers_v1.pkl`. Order:
  tagged coverages newest first, then the COVERAGE_CLOSEUP_UNTAGGED (80) newest ball screens with no coverage. A clip with no film is retried.
- **`COVERAGE_CLOSEUP_MINUTES`** (parser_models' first cell, 60): the most time a run spends on new ones. ~45 s a clip on 2 cores.
- Coverage field ONLY gets two more input sets, "closeups" and "context+closeups"; used only when best on held-out games (needs 40+ tagged
  clips with close-ups). 55g compares every set each run, also with TRAIN_MODELS = False, and prints "(learned from: ...)".
- **Evidence so far** (95 clips, 11 games, 5 coverages, unseen games): the 2 close-ups 39%, whole court 35%, always the usual 33% -- about 6
  clips, not proven. By eye one of the 2 moments is players bunched on the ball in ~60% of clips; pair-of-teammates rules managed ~25%.
  Next: with the crops of all ~350 tagged clips in `_tag_model/closeups`, retest here (other image model, a learned screen picker).
- F:\Backups\uwwmensbball_tracking was not reachable; test clips came from the old `videos` commits in .git (git reflog origin/videos).


## 2026-12-24 -- research: how others read ball-screen coverage (Corey: "what other options could we do")

- McIntyre, Brooks, Guttag, Wiens (Michigan, Sloan 2016): 340 hand-tagged NBA screens, ONLY pairwise distances of the four players, lined up
  on the screen moment -> 69% on over / under / switch / trap (199 of 340 were "over" = 59%). Arena tracking cameras. About our number of tags.
- The NBA / AWS version also works from positions (29 body points, 60 a second). Video chatbots: best tactic score 38% (BasketTactics).
- Coverage is really two questions -- what the on-ball defender did, where the big was and what he did next.
- Worth testing: Roboflow's basketball detector (has a "player-in-possession" class; its SAM2 tracking runs 1-2 frames a second on a T4 GPU);
  SkillCorner opendata-basketball (MIT, 10 ACB games, 25 fps, coverage type on picks, labels made by a model); V-JEPA 2.
- To buy: SkillCorner tracking from broadcast video. No price or Division III coverage found.
- Corey 12/24: do steps 1 (two questions) and 2 (the coach marks the screen moment).


## 2026-12-24 -- coverage as two questions, and the coach marks the screen (steps 1 and 2)

Requested: "Let's hold off on the close-up run ... Then do steps 1 and 2."
- **Two questions.** 53 `_tm_cov_parts` turns every coverage answer into what the man guarding the ball did (Over / Under / Switch) and what the
  screener's man did (Drop / Flat Hedge / High Hedge / Switch); maps COVERAGE_ON_BALL / COVERAGE_BIG. Coaches often tag both ("Ball Screen:
  Over | Ball Screen: Drop"); the one-answer label kept only the first. 55g learns and scores each question on its own (`_cfb_parts`), prints
  them, writes `parts` in feedback.json and columns in uww_coverage_model_history.csv, and shows both guesses on every clip.
- Saved tags, Film Tagging and the one-answer model are unchanged; the clips are still picked by the one-answer model.
- **Harness result (UWW + Coe film only, no other games): screener's man 58% v 50% guessing on 101 clips (High Hedge 10 of 22, Drop 8 of 20);
  man on the ball 50% v 52% on 98.** An earlier check on the first tag only, 202 clips: 42% v 40% and 59% v 58%. So: a hint for the
  screener's man, not proof. The next parser_models run scores it on all games.
- **The app** (Tagging Model Feedback): two dropdowns a clip instead of one, a "Mark the screen here" button (pause, click; the seconds land in a
  box that can be typed too), saved as `on_ball`, `big`, `screen_at`. `_tmf_answer` works out right / wrong; answering only the question the
  model's answer does not belong to saves "can't tell" for the score but still teaches that question. Checked in a real browser, before and
  after a page rerun.
- **53c** cuts the close-up at the marked moment when there is one (marked clips first), and prints how often its own guess was within a second.
  Close-ups themselves are on hold.
Backups: parser/Claude outputs/*_before_twoparts_20261224.py. Not seen in a real run yet.


## 2026-12-24 -- step 3: player positions around the screen, and "Mark the screens"

Requested: "Ok, let's continue now that we did steps 1 and 2."
- **Tested first** on the 98 test clips, unseen games: distances between the four men at the GUESSED moments 34% v 32% always guessing (the
  two-question version: worse). As expected -- the guess is right on ~60% of clips at best, and many clips hold two screens, where only the
  coach knows which one he tagged. So the marks come first.
- **"Mark the screens"** (new tab in Tagging Model Feedback): 55g offers COVERAGE_MARK_CLIPS (100, Corey 12/24) clips whose coverage is ALREADY tagged and not
  marked (`to_mark` in feedback.json; coverages in turn, newest first; at most 40 minutes of video making a run). The app shows the tag, 10
  clips a page; Save brings the next 10. Saved as kind "coverage_feedback" with a `marks` list ({clip_key, screen_at}; None = no screen).
  53 `_tm_screen_marks` reads both kinds of mark. Nothing is tagged again; no Film Tagging batch or saved answer is touched.
- **Positions** (53c `_cu_men`): the man with the ball, the man nearest to him before the screen, the two others nearest at the screen; their 6
  distances at 7 moments. Saved with the pictures (closeup_numbers_v2.pkl), offered to the coverage model as "closeup positions" and
  "context+closeup positions", used only when they score best on unseen games. A planted signal is found (86% v 35%) -- the wiring works;
  that number says nothing about real film.
- Checked: the new tab in a real browser (mark, "No screen", save, next 10); a marked clip is cut at its moment (4.27 s for a mark at 4.2).
Backups: parser/Claude outputs/*_before_marks_20261224.py. Not seen in a real run yet.


## 2026-12-24 -- the Hamline report was St. Norbert's pages under Hamline's name

Corey: "Why does Hamline scouting report not look correct".
- **Cause.** parser_analysis had TEAM = "Hamline Pipers" but TEAM_URL still held St. Norbert's page from the run before. The run saved St.
  Norbert's schedule and roster as "Hamline Pipers - ...", so no game was Hamline's: "they've played 0", no team stats, lineups or player
  numbers, St. Norbert's players in the roster, and keys from 66 tagged Hamline possessions only. Every other saved team page was checked: right.
- **Fixed.** (1) parser_analysis: TEAM_URL = "" (the run finds the team on the saved schedules; Hamline's page is found). (2) 02
  `_add_extra_games`: a TEAM_URL that belongs to another team is replaced by the team's own page, with a `!!` line. (3) 02 `_team_page_ok`:
  a FastScout page names its team in its title; a saved page of another team is moved to inputs/_wrong_team_scrapes and read again
  (schedules and rosters), and a run whose link can't be matched any other way STOPS and says whose page it is.
- **Also fixed in 21**: "Hope Flying Dutchmen - Roster (web).html" (the college site's page) was picked before Hope's FastScout roster, so
  Hope had no roster ("no player lines matched"); and a roster was matched on the first word of the name only.
Tested on copies of the real pages. Backups: 02_ / 21_ / parser_analysis_before_wrongteam_20261224. Needs a parser_analysis run.


## 2026-12-26 -- why Coe / St. Norbert / Hamline showed less offense than Alma

Corey: "Why am I missing a lot of the Offensive stuff from the latest COE, St. Norberts, and Hamline scouting reports but the latest Alma one had it".
The full cards need coach-tagged possessions of THEIR offense; with none, the section is Synergy's play types (12/15). Three different reasons:
- **Coe -- CONFIRMED BUG (fixed, 00 `bank_is_current`).** The only tagged Coe offense is Platteville @ Coe (12/9, 58 Poss). A banked game counted
  only for its "for" team (Platteville), so Coe's brief never saw it; a game with no "for" counted for nobody. Now either team in the game
  counts (`_bank_same_school`: the school's words, never the mascot; initials too, "MSOE").
- **Coe @ MSOE -- CONFIRMED BUG (fixed, 47 `_pl_opp_offense_label`).** Synergy's "Milwaukee School of Engineering" matched no known name and was
  treated like a blank Team = Coe's offense: 84 MSOE possessions counted as Coe's (their average read 0.83; 0.78 without them). In a game
  where other clips name the scouted team, a different name is now the other team. `_pl_team_label` also reads initials.
- **Hamline -- nothing lost; their offense isn't tagged.** The 66 tagged plays of Hamline @ River Falls are RIVER FALLS' offense (Hamline's 81
  possessions were skipped with the whole game, 12/22). The first 12/24 report credited them to Hamline (same blank-Team hole, no
  play-by-play that run) and I told Corey they were Hamline's: wrong. Open batch with their offense: Eau Claire @ Hamline (12/5, 88 Poss).
- **St. Norbert -- same cards and tables as Alma**, inside the section that is collapsed by default since the 12/23 change.
Verified: matching on all 38 banked games x 20 teams; 47's tail rebuilt with the corrected rows and the Coe brief rendered (Motion, Play calls,
Actions, BLOB / SLOB cards + tables). Not seen in a real run. Backups: 00_ / 47_before_bothteams_20261226.py.


## 2026-12-26 -- "Starts and ends of halves", and the real game clock (87)

Requested: "Similar to the "Clutch situations" section within the Opponent and UWW offensive sections, I want one that lists out any End of Half and
End of Game situations (within the last 3 minutes) as well as Start of Game and Start of Half situations (first 3 minutes)."
- `_edge_html(side)`, right under Clutch situations (and under Synergy's play-type table when none of their offense is tagged). Four rows -- Start of
  game, End of first half, Start of second half, End of game (overtime's last 3 too) -- each Poss / PPP, opening to most-run calls, actions,
  finishers (End of game: by score) and one table per game with Synergy links. Every possession, any score, tagged or not ("--" = not tagged).
  BRIEF_EDGE_MINUTES = 3. The per-game tables are Clutch's own, now a shared function (`_pcs_games`).
- **CONFIRMED BUG (fixed in the brief): a clip's clock is Synergy's log, and it runs fast** -- 0:00 in the Hope game with 1:22 left; only 28% of
  shots / turnovers within 10 s of the play-by-play, half off by 46+ s; and after its clock ran out, end-of-half plays were logged as H2.
  `_game_clock` / `_side_clock` line each game's clips up with the play-by-play in order (same player, same result; halftime gap in the video; the
  rest placed between by video time). All paired plays within 10 s; the four windows count 89/91/86/102 shots+turnovers v 91/93/89/103 in the play-by-play.
  Clutch situations now shows these times too (which plays are clutch is unchanged; none of the 49 falls outside the last 5 minutes).
- (The parser itself was corrected the same day -- next entry.)
Harness: ~/bt47/clk.py. Backup: 87_before_edges_20261226.py. Not seen in a real run.

## 2026-12-26 -- "Correct everything": the real game clock, points and fives in the parser (47)

Asked: correct the clock in the parser itself, bring back the missing clutch possessions, fix the times in Film Tagging, change no saved tags.
- **Real clock (47 `_pl_align_game`, `_pl_true_clock`, first thing in `_pl_match`).** Each game's clips are lined up with the play-by-play in game order
  (same player, same result; halftime = 5+ minutes with no play in the video; a trip to the line is one play). `period` / `time_remaining_seconds`
  are now the real ones; Synergy's are kept in `synergy_period` / `synergy_clock_s`. Lined-up plays match first (matched_by "synergy string" or the
  new "game order"); "clock + result" no longer guesses in a lined-up game. Unmatched clips are placed between by video time. A game that doesn't
  line up (< 15 plays or < half) keeps Synergy's clock. Synergy's own lineup / play-id files are on Synergy's clock: they use `_pl_syn_clock`.
- `_pl_saved_clocks`: banked / other teams' games get the clock too when `_film_pbp` has their play-by-play (clock only).
- `_pl_situation_by_clock`: clips with no matched play get their game situation from the score at that moment (the missing clutch possessions).
- **CONFIRMED BUG (fixed): points counted twice.** Clips sharing a team and clock time each got everything scored then (a floor foul and the three off
  the inbound = 6). `_pl_shared_points`: each score goes to one clip.
- **CONFIRMED BUG (fixed): the two fives the wrong way round.** Teams were matched to Synergy's names on words of 4+ letters, so "Coe Kohawks" never fit
  "CoeCollege": 76 of 78 Coe possessions v Stevens Point listed Stevens Point's five as the offense, and Coe @ MSOE (12/19) took players from the 12/20 game.
  `_syn_name_fit` / `_syn_side` / `_syn_same_game` compare both teams and take the better fit (banked games, Synergy lookup, play ids).
- Clip order check leaves out clips whose clock was only worked out from their place in the game.
- 55c `_tag_refresh_people`: open batches show the corrected clock. 87 `_game_clock` uses the data as it is when `synergy_clock_s` is there.
- Clip key = date | clip number | Synergy text, no clock in it: no batch reopens or reorders, no saved answer changes.
Offline run of the whole section, before -> after (12/24 data): matched UWW plays this season 1,321 -> 1,497 of 1,612; points v final scores over 12 full games off
by 91 -> 28 in all; UWW clutch clips 108 -> 149; clip order problems 47 -> 0; man with the ball in the listed five, Coe's games 83% -> 100%, UWW 100% both.
UWW offense 0.87 both; Coe 0.72 -> 0.73. No tag, team, side or clip key changed on any of 3,946 clips. Open batches (copies): same plays, only `clock` differs.
Not seen in a real run. Look for "Game clock: N game(s) lined up". Harness: ~/r47/run.py <47 file> <out> "Coe Kohawks" opp_coe_kohawks.pkl; ~/r47/c3.py, c4.py.
Backups in parser/Claude outputs: 47_play_calls_before_clock_20261226.py, 55c_play_review_before_clock_20261226.py, 87_before_clock_20261226.py.

## 2026-12-27 -- renamed "Tagging Ball Screens Model Feedback"; marking the screen comes first

Corey: "Name it "Tagging Ball Screens Model Feedback" and how is the coach supposed to inform you of when the ball screen takes place." The marking tab was
the second tab with no steps, and the app code for it only went up with his 12/27 08:32 commit (the 100 clips went up 12/26). Now: the new name everywhere
(app, 53, 55c, 55g), "1. Mark when the screen happens" is the first tab with numbered steps, and a yellow line says how many clips are waiting.
Saves are unchanged (kind "coverage_feedback", list "marks"; nothing reads the "game" text). Tested in a browser with the real 100-clip list.
Seen working in real runs 12/26: 47's "Game clock: 50 game(s) lined up" (brief and 3 analyses).
After the 100 are marked: COVERAGE_CLOSEUP_MINUTES = 120 in parser_models, run it, read "learned from:".
Backup: parser/Claude outputs/streamlit_app_before_ballscreens_name_20261227.py.

## 2026-12-27 -- first test of player positions around the marked screens; the coach now clicks two men

Corey: "Teach the model from player positions around the screen. Analyze how well this does and then give me new clips for both". 10 clips checked + 30 marked.
- **Result: not good enough yet.** One-answer model with the new answers 28% v 26% guessing (365 clips, unseen games); man on the ball 42% v 41% (now with Stay);
  screener's man 44% v 33%. Clips to check: most sure 3 of 5 right, least sure 1 of 5.
- **Why positions had been worth nothing:** the guessed moment was within 1 s of the coach's on 11 of 40 (luck: 9); at the marked moment the tracker had
  the right ball handler on 15 of 35 (coach, referee, off-ball men otherwise); yolo11n missed men inside the screen.
- **With the right moment and men** (yolo11m on 2 s; the men picked by eye, knowing the tag, so take it with care): screener's man to the ball at the screen, median
  player heights: High Hedge 1.0, Switch 2.3, Flat Hedge / Jam 2.4, Drop 3.1 (HH v rest p = 0.004, 32 clips). Alone it calls High Hedge or not 78% v 75% (one
  clip). All four coverages from positions: 28% v 31% -- no better than guessing. 32 clips from 13 games is too few; the study had 340.
- **Two clicks** (app `_tmf_mark_script`, `_tmf_mark_read`): "Mark the screen here" pauses, then asks for the man with the ball and the screener's man on the picture
  (Skip keeps the time only). Box text "6.4 | 51.2,60.3 | 63.0,55.1"; saved as `screen_at`, `ball_xy`, `big_xy` (shares of the picture).
- **53c `screen_men_matrix`** measures the gap at 0 / 0.5 / 1.0 / 1.6 s from the video the coach marked (_vision_frames no longer holds those games), keeps it in
  `_tag_model/screen_men_v1.pkl`; 53 offers "context+screen distances" to the coverage model; 55g `_cfb_positions` prints and scores it every run ("By coverage" tab).
  `inputs/_screen_men_by_eye_20261227.json` = the 34 men I picked by eye for clips marked before the clicks existed (used only while that mark stands).
- **CONFIRMED BUG (fixed):** "Stay (screen not used)" was dropped from the man-on-the-ball question (53 COVERAGE_ON_BALL).
- 55g `_cfb_to_mark`: coverages taken in turn per GAME too, and the old small film (Oshkosh @ Whitewater 1/3, 560 wide, 4 fps) is left out.
- **New clips, made without a parser run:** feedback.json has 10 new clips to check (their videos are the open Film Tagging batches' own, "../../play_tag/...", already on the
  videos branch) and 69 to mark, reordered. A row was added to uww_coverage_model_history.csv.
Tested: the two clicks in a real browser; 53c / 55g on the real clips and saves. Not seen in a real parser run. Backups: parser/Claude outputs/*_before_twoclicks_20261227.*,
feedback_before_20261227.json. How to redo this offline: device ~/covwork (ans.py -> s1.py -> s3.py, saves from the public repo's saves branch).

## 2026-12-27 (evening) -- second round of marks: the High Hedge signal did not hold up, and the clicks now ask for three men

Corey: "We have finished marking some ball screens ... Teach the model from player positions ... Analyze ... give me new clips for both". 40 more marks: 33 with two
men, 7 "no screen". Nothing new saved in "Check the model's guesses".
- **CONFIRMED BUG (mine, fixed): the second click said "THE SCREENER'S MAN"**, read as the man being screened: ~26 of 33 clicks were on the ball handler's own defender (the
  ball-handler click was right on all 33). The app now asks for three: man with the ball, HIS DEFENDER, THE OTHER DEFENDER (`ball_xy`, `on_xy`, `big_xy`). 53
  `_tm_screen_men` uses a save's men only when it has `on_xy`; the 33 use inputs/_screen_men_by_eye_20261227b.json (second defender picked by eye with the tag HIDDEN; 2 left out).
- **Result, not good enough:** one answer 28% v 26% (358 clips); man on the ball 41% v 41%; screener's man 44% v 33% (from the older inputs, not positions).
- **Positions, blind check on the new clips:** High Hedge 1.6 v Switch 1.2 player heights -- the morning's High Hedge finding (p = 0.004, men picked knowing the tag) did NOT repeat
  (p = 0.8). Drop was 3.1 both times (p = 0.08 on all 60). All four coverages from positions 33% v 27% on 60 clips, picking the best of 9 settings: not a real gain.
  Close-ups cut at the marked moment and place (yolo11s-cls): 28% at best v 27%.
- 53: a tagged clip marked "No screen to mark" (7, mostly spot-ups and cuts) is left out of what the coverage model learns from. The tag is unchanged.
- `_tag_model/screen_men_v1.pkl` seeded with the 65 measured clips, so the next parser_models doesn't redo them.
- New clips: 10 new to check, 29 left to mark (of 153 tagged ones with film not marked; the next parser_models run makes videos for more, up to 100). All
  tagged clips together come to ~225, so 300 needs new coverages: "Check the model's guesses" gives a coverage AND the men at once.
- `on_xy` is saved but not measured yet: next step, add his distance (Over / Under / Switch) in 53c `_sm_measure`.
Tested: three clicks in a real browser, 53 / 55g on the real saves. Not seen in a real parser run. Backups: *_before_noscreen_20261227.py,
streamlit_app_before_threeclicks_20261227.py, feedback_before_20261227b.json. Offline: ~/covwork ans.py -> s1.py -> s5.py; cloud /root/mk (ck.py, blind.py, bm.py).

## 2026-12-27 (night) -- 30 clips to check at a time, and one set of words in Tagging Ball Screens Model Feedback

Corey: "Yes, let's do that and make sure the wordings are clear everywhere."
- **30 clips** (55g COVERAGE_FEEDBACK_CLIPS 5 -> 15 at each end). No more than a third of a group with the same guess (they came out all Switch), unless there aren't
  enough others. feedback.json already has 30 new ones, videos on GitHub.
- **The app** (`_tmf_check_tab`): 10 a page, each page saves on its own; a clip marked but not answered stays with its mark; "Show the clips I already saved" reopens
  them. It is now tab 1, marking tagged clips tab 2.
- **Words, the same everywhere (steps, clicks, questions, tables, log): man with the ball, his defender (guarding the ball), screener, other defender (guarding the
  screener).** Never "the screener's man" in anything a coach reads. Tab names never change with the counts (Streamlit jumps to tab 1 when they do).
Tested in a real browser: mark, answer, save, next page, reopen and change, tab 2. Not seen in a real parser run. Backups: *_before_30clips_20261227.py.

## 2026-12-29 -- the UW-River Falls analysis brief: another team's scouting reports, wrong year, wrong game

Corey: "scouting_brief_UW_River_Falls.html did not work correctly". The 20:17 `parser_analysis` run finished, but the brief
had OLIVET's keys / team strengths, UW-OSHKOSH's notes, "they've played 0 games" (First Games brief), no starters and no
roster details, and "no game scheduled" (we play there Sat, Jan 2, 2027). Four causes, each fixed in general:

1. **Another team's report saved under River Falls' name.** `02._extra_game_scout_report` always asked for NEXT season's
   documents page (`season=27`; right only before a season). That tab does not exist, so the click fell through to FastScout's
   library of EVERY team's reports, and the row was matched on the date alone: `12_5_26 UW-Whitewater @ UW-River
   Falls_scout.html` (from 12/4) is Olivet's, `1_3_26 ... UW-River Falls Falcons_scout.html` (12/29) is UW-Oshkosh's.
   Now: the season is the one the game is in; a row naming the team is preferred; a report page whose title ("Olivet -
   ScoutBuilder") names another team is never saved; and `01.find_scout_files` checks every saved report's title and moves
   wrong ones to `inputs/_wrong_team_scrapes`. Over both seasons' files only those two are flagged.
2. **REFERENCE_DATE "2026-01-02" for Jan 2, 2027.** `00._pm_analysis_setup` reads a date before the season that lands in it
   one year later as that later year, with a `!!` line.
3. **Two names for one team.** With files for "UW-River Falls" and "UW-River Falls Falcons", 20 took the first match; the
   games and roster are under the full name. The longest match wins now.
4. **"No game scheduled".** `02._analysis_scheduled_game`: when the analyzed team is on UWW's schedule on / after the run's
   date, that game's date, place and scouting report are used. No scheduled game = no report looked for.

Also: any older report on an opponent counted as "already have it", so the NEXT game's own report was not downloaded -- this
would have blocked River Falls' real Jan 2 report, and every second meeting (`_scout_on_file`). 08's date check uses an added
game's `real_date`. The new-season check is skipped mid-season (about 2 minutes a run). 47 `_scv_one_spelling`: "Switch" /
"switch", "Flat Hedge" / "Flat hedge" are one coverage in uww_screen_coverage.

Tested offline: cells 1-58 replayed on a linked copy of inputs (full name, 20 players, their 9 games, Away, Jan 2), plus the
date / report / rematch rules on their own. NOT seen in a real run: the FastScout download itself and the finished brief.
The new brief is `scouting_brief_UW_River_Falls_Falcons.html`; the old `scouting_brief_UW_River_Falls.html` is the bad one.
The app's data\ also holds River Falls rows made from Olivet's report (uww_opponent_game_plans / _rosters) until the next
parser_models / parser_brief run. Backups: `parser/Claude outputs/*_before_1229.py`.

## 2026-12-29 (late) -- Keys to Victory: measured against OTHER teams, and the UW-River Falls review built

Corey asked whether the River Falls keys were in the right order; approved the review with "Yes, build all of that."

**The scoring fault.** The matchup engine (83 `_ktv_matchup_kind_keys`) set each play type against the team's OWN average.
Spot-ups, cuts and transition beat that for nearly every team, so they scored a full edge in every brief. Each kind is now set
against the same kind for every other team on film, same end (`_KTV_MK_OTH`, `_ktv_mk_others`, wording "against 0.74 for other
teams"). Needs 40+ possessions by others (`KTV_OTHERS_MIN`), 25+ on each side (`KTV_MK_MIN_OTH`), 0.05+ each and 0.15+ together
(`KTV_MK_EACH`, `KTV_MK_BOTH`). `KTV_VS_OTHER_TEAMS = False` = the old way. Play CALLS still use the team's own average.

**New keys (83):** ball handler + roll man are one kind, `pt:p&r` ("Attack them with ball screens: hit the roller");
`_ktv_mk_ball_screens` "Stick with our ball-screen coverage"; `_ktv_mk_scorer` "Take away <scorer>'s post-ups and box him out"
(his own finishes; his roster card also counts passes out, so its number differs); `_ktv_mk_our_best` "Get McEwen spot-ups ...";
"Don't count on transition points: they get back" (allow 0.15+ less than others, `KTV_GET_BACK_GAP`) replaces "Run after our stops".

**Bullets fixed:** a go-to call 0.10+ under their average is one to live with ("Take away their best play call: Snap -- live with
DHO"); threes key names up to 3 shooters (36%+, 15+) and who to help off (28% or worse, 15+); "go under" names a man on 5+ shots
and never a shooter; "Man-to-Man 100%" gives tagged / not tagged; "Go at their bigs early" -> "Get to the free-throw line: go at
<him> early" when the FT factor is ours; rest edge is its own key; "If we get up / fall behind 10+" is off the cards
(`KTV_MARGIN_ON_BRIEF`), still in the All-keys table.

**Two players, one surname** (Drew / Reid Tengblad): `uww_set_shared_names` + `uww_surname` (same function in 47 / 83 / 87 -- keep
them identical) print first names for 3+ game players on one team who share a surname.

**87b:** a surname no longer matches inside a hyphenated one (their Ian Johnson v our Teague-Johnson had REMOVED a valid key); an
action named like a play call ("Pass") isn't compared to that call's row. **87:** offense cards use the keys' average
(`_KTV_AVG`), so 0.85 / 0.87 is one number; an analysis no longer says clips "go back into Film Tagging". **47:** an analysis run
fetches the coaches' newest saves through the app's own saves folder (NOT testable offline).

Tested offline: full 83-87 rebuilds for River Falls (brief check 9 problems -> 1, wording), Coe and St. Norbert (0); keys for
Hamline. NOT seen in a real run. The cards still show 3 keys each (Corey, 11/24), so River Falls' 4th Defense key ("Stick with
our ball-screen coverage") and 4th Offense key are in the All-keys table. Backups: `parser/Claude outputs/*_before_1229b.py`.
Offline harness: `~/kt2/run.py <data folder> <out> "<Opponent>"` on the device VM.


## 2026-12-29 (last round, 21:53) -- Keys to Victory wording, tested 12/31
CONFIRMED CHANGE (requested: "Make those changes but leave it at 3 keys per card."). `83_assemble_every_key_to_victory_into_one.py`:
the ball-screen card puts both teams on one line, names our rollers and warns when our most-used ball-screen set scores
below our own rate; `KTV_SQ_PLAYS_MIN` 3 -> 5; the post key says how to guard him ("Front him and bring help from the
baseline"); the first transition line carries the other teams' number and names who gets to the rim on the break; "Counter
with" prints that five's OWN minutes against similar units; source labels say Box scores / Film. Backup:
`parser/Claude outputs/..._before_1229c.py`.
Tested 12/31 on copies of three teams' data (River Falls, Coe, St. Norbert): no errors in 83 / 85 / 86 / 87. Brief check: Coe
and St. Norbert clean; River Falls has one 36-word sentence. NOT seen in a real parser run yet.

## 2026-12-31 -- "What if" game simulations (new notebook, nothing else touched)
CONFIRMED CHANGE (requested: "I want to run a simulation study that helps play out the game from a certain situation. Maybe
create a notebook in the parser folder that allows me to do something similar in the future.").
- `parser/game_simulation.ipynb` = the settings (GAME, HALF, CLOCK, PLANS, CHANGE, N) + one run cell. Code:
  `parser_lib/game_simulation.py`. No parser job runs it. It only READS `inputs*/*_pbp.html`; it writes under
  `parser/simulations/` (`games/` = play-by-plays saved by hand, `reports/`, `extra_box.csv` = box scores for games the
  parser has not saved yet, `_league_late_game.json` = cache, re-measured when the number of saved games changes).
- How it works: possession by possession. Time used, shot mix, turnovers, foul speed and rebounds late in games are measured
  from every saved D-III play-by-play (333 on 12/31). Player rates = season so far + this game up to the moment, pulled
  toward the league average (`SHRINK`). Exhibitions never count. Bonus: one-and-one on fouls 7-9, two from 10; offensive
  fouls count toward the team total.
- `PLANS`: the FIRST is what really happened. `start` (seconds), `guard_first`, `quick`, `target`. We never foul when ahead
  or when within 3 with more than 35 s left. Built for when we are BEHIND.
- **The test to repeat if the engine is changed:** `backtest(F)` plays average teams from 153 real late states (leader up 4-12,
  60-150 s, one per game): tie-or-win 4.7% simulated v 4.6% real; regulation wins 3.4% v 2.6%.
- FastScout quirk: "2 of 2" can be listed before "1 of 2", and team events carry the team's name ("Wis.-Whitewater").
- First study: St. Norbert 12/30, down 52-60 at 1:34, their ball, our next foul the 9th. Guard then foul 0.55%, foul at
  1:34 0.63%, foul and take our time on offense 0.44% (200,000 finishes each). Report:
  `simulations/reports/St_Norbert_12_30_26_foul_at_1_34.html`, copy beside the St. Norbert brief
  (`what_if_foul_at_1_34.html`).
- `simulations/games/12_30_26 ..._pbp.html` was rebuilt from the FastScout page (shot types shortened to 2PT / 3PT, no TV
  timeouts or jump balls). It is for the simulation only. Rows of `extra_box.csv` are ignored once that game's play-by-play is
  in `inputs/`.
- 12/31, requested: the report no longer has "Our chance as the real game went on", "For next time: when to start fouling"
  or "What would change the answer" (nor are they simulated any more); "Who to foul" sits in the answer box at the top.
- 12/31, requested ("Add a section to the bottom ... how the outcome could have changed most by something the coach could
  have done ... give the top 3 things but explain only the main one"): `coach_levers` / `_coach_html`, whole game, hindsight
  from the play-by-play: the substitution stretch that cost most, the best five that was broken up, their best shooter
  getting loose; ranked by points, first one explained. `BRIEF` in the notebook = the brief to check the shooter line against
  (None = skip). New league facts: `lead` (what a margin is worth at each minute, two even teams) and `runs` (3 minutes after
  a 7-0 run: +0.19 with a timeout, 126 cases; +0.21 without, 857 -- a timeout alone does not stop a run).
  St. Norbert 12/30: Madson and Rogers out at 10:54 H1 up 16-14 with McEwen and Teague-Johnson already sitting -> 3-13.
- 12/31, requested: "What we could have changed most" sits above "How this works, and how far to trust it"; each of the three
  has its own closed "Why" section (what happened, what to do instead, what it was worth) and none is open by default.
- 12/31, requested: "How this works, and how far to trust it" starts closed and holds the two notes that were under "What we could have changed most".


## 2026-12-31 -- "Every game in Film Tagging": names, player-name titles, every Synergy game
CONFIRMED CHANGE (requested: "Weren't there more River Falls games that were tagged from Synergy?" -> "Yes, make those 4 fixes").
`streamlit_app.py`, `_ft_games_summary` and helpers; display only, no save, batch or parser file touched.
- Games show as "UW-River Falls at Carleton" (`_ft_game_name`: the code's two sides matched to the teams its clips name); the
  code moved to a last column, "Code". The search box looks in both, so "River" finds WRF@CCK.
- A Synergy Title that is only a player's name (`decode_note` "title is a player name...") counts as not tagged yet, not as
  tagged: WRF@NOR 77 of 183, BV@WPL 62 of 183, WWW@AC and WWW@COE 0. New statuses "Partly tagged in Synergy" (more than 5% left)
  and "Player names only".
- Every game in `parser/inputs/uww_plays.csv` (the coach-tagged Synergy exports) is listed even when the parser keeps it out of
  uww_play_calls (two other teams): WRF@CCK, WRF@SOO, WEC@WSP, Cal@WST, BV@WPL. Its counts match 47's game by game. If that file
  is ever renamed or ignored in git, those games drop off the list and nothing else changes.
Backup: `parser/Claude outputs/streamlit_app_before_everygame_20261231.py`.


## 2027-01-01 -- Coe 12/29 and St. Norbert 12/30 missing from Film Tagging
Asked: "determine why the latest 2 UWW games are not available in film tagging". From `models_20261231_134742.log` and
`models_20270101_081958.log`:
- **Coe:** on 12/31 an "Export: RF" window was still open in Synergy Editor, so the parser rightly did not press OK. Before the 1/1
  run a Coe export folder with ONE clip (number 231 of 231) appeared on F: (not made by the parser), and the run took it as the
  whole game.
- **St. Norbert:** never tried. `VISION_WAIT_FOR_COACHES = True` works on one unfinished game a side, oldest first, so it waited
  behind Coe. River Falls - Illinois Tech 12/30 waited the same way behind River Falls - Concordia.
CONFIRMED BUG (fixed, `46_frame_capture.py`, `_vx_too_small`): an export folder with less than half of the clips Synergy has for the
game (`VISION_EXPORT_MIN_SHARE` 0.5 of `inputs/_bank/<id>_lineups.csv`; under 60 when that is not on file) is moved to `_uncoded` and
the game exported again. Never when more than that is already captured. If the NEW export is that small too, it is not used and a
`!!` line says to close Synergy Editor. Tested on a stand-in of the folders (6 cases), not in a real run yet.
CONFIRMED CHANGE (requested): `VISION_WAIT_FOR_COACHES = False` in parser_nb cell 108 for this catch-up run. **SET IT BACK TO True**
once the three games are in Film Tagging. `VISION_REEXPORT_GAMES` stays [] -- the new check redoes Coe by itself, and a game left in
that list would be thrown away and exported again on every run.
Backups in `parser/Claude outputs/`: `46_frame_capture_before_smallexport_20270101.py`, `parser_nb_before_20270101.ipynb`.

### 2027-01-01 (afternoon) -- after `models_20270101_125246.log`
- Illinois Tech @ River Falls is in Film Tagging (199 clips). The small-export check worked: Coe's 1-clip folder was moved to
  `_uncoded`. Coe's new export then failed: Synergy Editor stayed on the Illinois Tech edit, so OK was not pressed.
- St. Norbert 12/30: Synergy had not finished logging it (its Game Breakdown had no play clips). Re-checked every run.
- CONFIRMED BUG (fixed, `46_frame_capture.py`): when the export window is for another game, `_sst_restart_editor` closes Synergy
  Editor, opens this game in a fresh one and tries ONE more time (`_sst_editor_export` -> `_sst_editor_export_once`). The Editor is
  only force-closed when it holds a full-game edit the parser opened; a coach's own playlist ("Export: RF") that won't close gets a
  `!!` line instead, and nothing is touched while an export is still being written. Tested with a stand-in Editor (7 cases), not
  in a real run yet. Backup: `parser/Claude outputs/46_frame_capture_before_editorretry_20270101.py`.
- `VISION_WAIT_FOR_COACHES` stays False until Coe AND St. Norbert are in, then back to True. `VISION_RECENT_GAMES = 2`: once the
  1/2 River Falls game counts as played (REFERENCE_DATE 1/3 or later), Coe is the 3rd most recent and is no longer captured.
- St. Norbert 12/30 IS logged (seen on Synergy 1/1, 15:55: 201 clips, 140 play clips). CONFIRMED BUG (fixed, `_syn_game_logged`,
  `_syn_logged_text`): the "is it logged" check could read the breakdown page before its numbers loaded. It now waits up to 60 s
  for the table's own rows, and only a loaded table without play clips means "not logged". The game was also added to
  `inputs/_synergy_logged.json` by hand, so the next run exports it. Not seen in a real run yet.


## 2027-01-01 (evening) -- coaches' keys filed under the wrong end, and the River Falls ranking review
CONFIRMED BUG (fixed; Corey: "Yes, fix those that are in the wrong area of the brief"). `83_assemble_every_key_to_victory_into_one.py`;
backup `parser/Claude outputs/83_..._before_20270101.py`.
- "Defensive pressure and communication" printed under Offense ("communicat" = Intangibles, then it took the end of the key it was
  linked to) and "Ball Movement and Attacking Closeouts" under Defense ("closeout"). New `_ktv_own_end` / `_KTV_END_RX`: a coaches'
  key whose words name exactly one end is filed there first. Checked on every coaches' key on file (12 opponents): the changed
  ones are all to the right end (St. Norbert's "Ball Movement & Closeout Attacks" had the same fault).
- "Pack the paint" is a strength of their DEFENSE: Offense now.
- A coaches' item about one end no longer gives its +10 or its sentence to a key on the other end ("Pack the paint" had backed
  "Don't allow River Falls to drive", "Very good defensive rebounding team" had backed "Box out Thompson").
Tested offline with full 83-87 rebuilds for River Falls and 83 for St. Norbert / Coe (those copies hold no coaches' report, so they only show nothing else moved). NOT seen in a real run: needs parser_brief.

**Ranking review -- PROPOSED, NOT BUILT (waiting on Corey).** The coaches' top three: offense = run after our stops, early shot, line /
Cleary; defense = Thompson inside, sprint back, stick with our ball-screen coverage. Tried on a copy (device VM `~/k0102/ed2.py`):
(1) transition, shot clock and coverage count as naming something (+15, was +8; "sprint" / "stick with" were not action verbs);
(2) "win the ... battle" / "close the ... gap" keys get 0 action points and one coaches' bonus at most;
(3) the ball-screen key's size uses our edge too (0.33), not only theirs (0.07). Result: defense = sprint 87, Thompson 87, ball screens 86;
offense = run 81 first. Early shot stays 62: 0.85 v 0.80 and 0.82 v 0.80 is a small edge.
Also found: **Cleary has not played since Dec 9** (missed Dec 19, 29, 30), so 87b removes the free-throw key when it reaches a card;
83's "Go at their bigs early" does not check the rotation. Reid Tengblad is next at 4.9 fouls per 40 (bar 5.0). "Bayramlar ... find him
first" goes by count only (0.73 PPP in transition; Havlik 1.53). Only 17 of our 149 ball screens defended have a coverage tagged.


## 2027-01-01 (night) -- the coaches' order built into the keys, and an executive summary to email
CONFIRMED CHANGE (requested: "Yes, let's do all of these"). The PROPOSED list in the section above is now BUILT. Backups
`parser/Claude outputs/83_... / 87_..._before_20270101.py` (83's is from before the wrong-area fix too).
- **Scoring (83):** transition, shot clock and coverage count as naming something; "sprint" / "stick with" are instructions; computed
  "Win the ... battle" / "Close the ... gap" keys (`_KTV_RESULT_RX`) get 0 action points and the coaches' bonus once; the ball-screen
  key's size = their edge + ours (cap 0.35). 87: a team key that a player's own tendency also backs gets `KTV_MERGE_BONUS` (+4).
- **Rotation (83 `_ktv_in_rotation`):** the bigs / free-throw key, the late-game foul key and the transition names never name a man out of
  their rotation; `KTV_BIG_FOUL_MIN` 5.0 -> 4.5. 87: "Best in the clutch" cards skip them too.
- **Bullets (83):** sprint back names who SCORES on the break (`_ktv_tr_hurt`, 8+ trips at the team's rate or better); run after our stops
  says who to get it to and who gets the early look; the ball-screen key says how often we send a second defender ("Defense Commits"),
  that it leaks on the kick-out, and who passes out of it; it names our coverage once 10+ are tagged and one is half of them
  (`KTV_OUR_COV_MIN`); an attack-closeouts key shows our drives off the catch (`_ktv_closeout_line`).
- **87:** "Closes games ..." stays on the player card, never a key; "How we guard ball screens" is a WHAT TO TAG NEXT row; the long drive
  line is two sentences.
Tested offline, full 83-87: River Falls, Coe, St. Norbert -- no errors, brief check 0 problems. River Falls: Defense = Thompson 91, sprint
back 87, ball screens 86; Offense = run 81, ball movement / closeouts 80, free-throw line (Reid Tengblad) 66. Early shot 62, now also a line
on the run key. NOT seen in a real run.

CONFIRMED CHANGE (requested: "a cell at the very bottom of parser_brief and parser_analysis ... He is needing an executive summary").
New `parser_lib/exec_summary.py` (`show_exec_summary`), last cell of both notebooks: reads the FINISHED brief's HTML (KTV cards, the
roster card of the best player) and shows 3 offense keys, 3 defense keys, each with one number from its own bullets, and 3 tendencies,
with a "Copy for email" button. Best player = top scorer a game in the rotation; `BEST_PLAYER` overrides. It changes no file. It reads
87's markup (`lcards ktv-cards`, `lc-n`, `ktv-bul`, `ktv-why`, `p-hd-nm`, `kt-t`, `kt-todo`): change those and change it here too.

CONFIRMED BUG (fixed the same night): the new WHAT TO TAG NEXT row "How we guard ball screens" put 121 saved clips from OUR games on
`uww_brief_retag.csv`, which parser_models reopens in Film Tagging. The row no longer feeds that list (`no_reopen`), and the 121 rows were
taken out of the file before any parser_models run read them. The 250 River Falls clips (the 12/6 rule) are still on it.

CONFIRMED CHANGE (requested 2027-01-01: "No, do not add those River Falls clips."): `BRIEF_RETAG_AUTO = False` in parser_nb cell 2, so
parser_models reopens nothing from `uww_brief_retag.csv`. The brief still lists the clips and says nothing is reopened. True = the 12/6 rule.
