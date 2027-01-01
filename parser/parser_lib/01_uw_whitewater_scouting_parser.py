# 01_uw_whitewater_scouting_parser.py -- code for the notebook section "UW-Whitewater Schedule and Scout Report Parser -- Portable Version"
# Runs inside the notebook via run_section("01_uw_whitewater_scouting_parser"); its settings are in that notebook cell.

# UW-Whitewater Schedule and Scout Report Parser -- Portable Version
#
# Converted from the Databricks notebook. All Databricks-specific dependencies replaced:
# - /Volumes/... and /Workspace/... paths -> configurable INPUT_DIR / OUTPUT_DIR below
# - dbutils.widgets -> plain variables below (edit these directly -- no widget UI outside Databricks)
# - spark.createDataFrame / saveAsTable -> removed (CSV export only)
# - display() -> print()
# - dbutils -> removed
# - ai_query() -> OpenAI client (via player_comparison module, when USE_LLM is enabled)

import email
import glob
import json
import logging
import math
import os
import re
import sys
from collections import Counter
from datetime import datetime, timedelta
from email import policy
from io import StringIO

import pandas as pd
from bs4 import BeautifulSoup

# --- _show(): readable tables ---------------------------------------------------------------------------------------
# Sections that used to print() a whole table now call _show(table, rows=N): in Jupyter it draws a normal table
# (display), capped at N rows with a "... M more rows" line; outside Jupyter it falls back to a trimmed print.
# Set SHOW_ROWS in a settings cell to see more rows; the full tables stay in memory and in the saved CSVs.
SHOW_ROWS = globals().get("SHOW_ROWS", 15)


def _show(obj, title=None, rows=None):
    rows = int(rows or globals().get("SHOW_ROWS", 15))
    if title:
        print(title)
    if isinstance(obj, pd.Series):
        obj = obj.to_frame() if obj.name is not None else obj.rename("value").to_frame()
    if not isinstance(obj, pd.DataFrame):
        print(obj)
        return
    if obj.empty:
        print("  (no data)")
        return
    shown = obj.head(rows)
    try:
        from IPython.display import display as _ipy_display
        with pd.option_context("display.max_columns", 40, "display.width", 220, "display.max_colwidth", 70):
            _ipy_display(shown)
    except Exception:
        print(shown.to_string(max_colwidth=50))
    if len(obj) > rows:
        print(f"  ... {len(obj) - rows:,} more row(s) of {len(obj):,} (SHOW_ROWS = {rows})")


# "Today's date" for the run: games on/after it are treated as not yet played; the first UWW game on/after it is the
# upcoming game. CONFIRMED CHANGE (requested: "Where is the today's date to change"): set in the notebook's first settings
# cell (REFERENCE_DATE), no longer only here. With EXTRA_GAMES set (a scrimmage scouted as the next game), it is set
# AUTOMATICALLY to the day after UWW's last game on file -- found from the dated UWW game files in INPUT_DIR
# ("3_7_26 UW-Whitewater @ ..._pbp / _scout / _video") -- so every 2025-26 game counts as played and the scrimmage is next.
def _auto_reference_after_last_game():
    last = None
    for f in glob.glob(os.path.join(INPUT_DIR, "*")):
        b = os.path.basename(f)
        # CONFIRMED BUG (fixed): the upcoming game's own scouting report ("11_7_26 UW-Whitewater @ Carroll ..._scout.html",
        # downloaded before the game) counted as UWW's last game, so the run's date jumped to 11/8/26 and EXTRA_GAMES' game
        # was dropped. Only _pbp / _video files (made after a game is played) count.
        if "whitewater" not in b.lower() or not re.search(r"_(pbp|video)", b, re.I):
            continue
        m = re.match(r"^(\d{1,2})_(\d{1,2})_(\d{2,4})\s", b)
        if not m:
            continue
        y = int(m.group(3)) + (2000 if len(m.group(3)) == 2 else 0)
        try:
            d = datetime(y, int(m.group(1)), int(m.group(2)))
        except ValueError:
            continue
        last = d if last is None or d > last else last
    return last


reference_date_str = str(globals().get("REFERENCE_DATE") or "2026-1-7")
# CONFIRMED BUG (fixed 12/4, parser_analysis for UW-River Falls stopped with FramesNotReady on the 11/30 HowardPayne@Olivet
# game): parser_analysis sets EXTRA_GAMES (the team as a game the day after ITS reference date, today by default), and this
# rule then moved the run's date back to the day after UWW's last game (11/29) -- so every game the analyzed team played
# after our last game was "in the future" and left out, and the frame check (which uses REFERENCE_DATE) disagreed with the
# play calls (which use this date). A team analysis now runs on its own REFERENCE_DATE.
_rd_analysis = bool(globals().get("ANALYSIS_MODE")) and str(globals().get("REFERENCE_DATE") or "").strip()
if _rd_analysis:
    print(f"Team analysis: the run's date is {reference_date_str} (parser_analysis' REFERENCE_DATE) -- every game played "
          f"before it counts")
if not _rd_analysis and [g for g in (globals().get("EXTRA_GAMES") or []) if g and g.get("opponent")]:
    _last_game = _auto_reference_after_last_game()
    if _last_game is not None:
        _ref = _last_game + timedelta(days=1)
        reference_date_str = f"{_ref.year}-{_ref.month}-{_ref.day}"
        print(f"EXTRA_GAMES is set: the run's date is {reference_date_str}, the day after UWW's last game on file "
              f"({_last_game:%m/%d/%y}) -- every game on file counts as played, the extra game is next. "
              f"(REFERENCE_DATE is ignored while EXTRA_GAMES is set.)")
    else:
        print("EXTRA_GAMES is set but no dated UWW game files were found in INPUT_DIR -- using REFERENCE_DATE.")
reference_date = datetime.strptime(reference_date_str, "%Y-%m-%d")
# CONFIRMED CHANGE (requested: bring in Carroll's 2026-27 scouting report): this was hard-coded to "yes" (a testing switch
# left on), so the upcoming game's own report was ignored even when it was on disk. It is now the notebook setting
# BEFORE_SCOUT (default "no" = use the upcoming game's report when there is one).
before_scout = str(globals().get("BEFORE_SCOUT", "no"))   # "yes" = run as if the UPCOMING opponent's own scouting report does not exist yet,
                         # even when a "*_scout.html"/"*_scout.pdf" file for that game IS sitting in
                         # INPUT_DIR. Reports for games BEFORE the upcoming one are still used normally, and
                         # nothing is deleted from disk -- the upcoming game's report is simply filtered out
                         # of every scout-file lookup (and never re-downloaded) for this run. "no" = normal
                         # behaviour: use every report found.
_before_scout_enabled = str(before_scout).strip().lower() in {"yes", "y", "true", "1"}

os.makedirs(OUTPUT_DIR, exist_ok=True)


# --- Scout-report file discovery (honours `before_scout` above) ------------------------------------------
# Every cell that looks for scouting reports goes through find_scout_files() instead of globbing
# "*_scout.*" directly, so the `before_scout` switch has exactly ONE place to take effect rather than
# needing the same filter repeated (and kept in sync) at each glob site -- the "two places that both claim
# to mean the same thing" pattern that has bitten this notebook before.
_SCOUT_FILENAME_DATE_RE = re.compile(r"^(\d{1,2})_(\d{1,2})_(\d{2,4})\s")


def scout_file_game_date(path):
    """Parse the game date out of a "<M>_<D>_<YY> <Away> @ <Home>_scout.<ext>" filename.

    Returns a datetime, or None when the filename doesn't carry a parseable date."""
    m = _SCOUT_FILENAME_DATE_RE.match(os.path.basename(path))
    if not m:
        return None
    month, day, year = (int(g) for g in m.groups())
    if year < 100:
        year += 2000
    try:
        return datetime(year, month, day)
    except ValueError:
        return None


# CONFIRMED BUG (fixed 12/29; the UW-River Falls brief carried Olivet's keys and UW-Oshkosh's players): two reports saved under
# River Falls' name were other teams' -- FastScout's documents page had not opened, the run was on the library of EVERY team's
# reports, and the row was matched on the date alone. A saved report names its team in the page title ("Olivet -
# ScoutBuilder"), so every report is checked against its own file name here, where all of them are listed: one that names
# another team is moved to <inputs>/_wrong_team_scrapes (kept, never deleted) and never read. No title = left alone.
_SCOUT_TEAM_WORDS_COMMON = {"north", "south", "east", "west", "saint", "state", "college", "university", "central",
                            "wisconsin", "the"}


def scout_page_team(src):
    """The team a FastScout report page (path or html) says it is about, or None when it doesn't say."""
    try:
        if len(str(src)) < 1000:
            with open(src, encoding="utf-8", errors="replace") as fh:
                src = fh.read(400000)
        m = re.search(r"<title[^>]*>\s*(.*?)\s+-\s+ScoutBuilder\s*</title>", str(src)[:400000], re.I | re.S)
        return (m.group(1).replace("&amp;", "&").replace("&#39;", "'").strip() or None) if m else None
    except Exception:
        return None


def scout_team_matches(page_team, team):
    """False only when the page names a different team than `team`."""
    if not page_team or not team:
        return True
    n = lambda v: re.sub(r"[^a-z0-9]+", "", str(v).lower())
    if n(page_team) in n(team) or n(team) in n(page_team):
        return True
    w = lambda v: {x for x in re.split(r"[^a-z0-9]+", str(v).lower()) if len(x) > 3} - _SCOUT_TEAM_WORDS_COMMON
    return bool(w(page_team) & w(team))


def _scout_drop_wrong_team(paths):
    keep = []
    for p in paths:
        base = re.sub(r"^\d+_\d+_\d+\s+|_scout\.html$", "", os.path.basename(p), flags=re.I)
        sides = [x.strip() for x in base.split(" @ ", 1)]
        opp = next((x for x in sides if "whitewater" not in x.lower()), None) if len(sides) == 2 else None
        got = scout_page_team(p) if opp and p.lower().endswith(".html") else None
        if scout_team_matches(got, opp):
            keep.append(p)
            continue
        try:
            d = os.path.join(os.path.dirname(p) or ".", "_wrong_team_scrapes")
            os.makedirs(d, exist_ok=True)
            os.replace(p, os.path.join(d, f"{datetime.now():%Y%m%d_%H%M%S} {os.path.basename(p)}"))
            _what = "moved to _wrong_team_scrapes"
        except OSError as _oe:
            _what = f"couldn't be moved ({_oe}), not read"
        print(f"  !! {os.path.basename(p)} is {got}'s scouting report, not {opp}'s -- {_what}", flush=True)
    return keep


def find_scout_files(directory, extensions=("pdf", "html")):
    """Glob the scouting reports in `directory`, dropping the upcoming game's own report when
    `before_scout` is "yes".

    "Upcoming game" is identified by DATE rather than by opponent name, because this runs before the
    upcoming opponent has been resolved: reference_date is by definition the cutoff for "not yet played",
    so any report whose filename date is on/after it belongs to the upcoming matchup (or a later one that
    is out of scope for this run anyway). Reports dated strictly before reference_date -- the opponent's
    earlier games, and every previously-scouted opponent -- are always kept."""
    paths = []
    for ext in extensions:
        paths.extend(glob.glob(f"{directory}/*_scout.{ext}"))
    paths = _scout_drop_wrong_team(sorted(paths))
    if not _before_scout_enabled:
        return paths

    kept, dropped, undated = [], [], []
    for p in paths:
        game_date = scout_file_game_date(p)
        if game_date is None:
            # Fail open: an undated filename can't be attributed to a specific game, so keep it rather
            # than silently dropping a report that may belong to a past opponent.
            undated.append(p)
            kept.append(p)
        elif game_date >= reference_date:
            dropped.append(p)
        else:
            kept.append(p)
    if dropped:
        print(f"  [before_scout=yes] Ignoring {len(dropped)} scouting report(s) dated on/after "
              f"{reference_date_str}: {[os.path.basename(p) for p in dropped]}")
    if undated:
        print(f"  [before_scout=yes] WARNING: could not read a game date from "
              f"{[os.path.basename(p) for p in undated]} -- keeping these; rename them to the "
              f"'<M>_<D>_<YY> <Away> @ <Home>_scout.<ext>' convention if one is the upcoming game's report.")
    return kept


print(f"Input directory: {INPUT_DIR}")
print(f"Output directory: {OUTPUT_DIR}")
print(f"LLM comparisons: {'enabled' if USE_LLM else 'disabled'}")
print(f"Reference date: {reference_date_str}")
print(f"Before scout: {before_scout} -- "
      + ("ignoring the upcoming opponent's own scouting report for this run"
         if _before_scout_enabled else "using every scouting report found"))

# Hosted URL of the Streamlit scouting app (e.g. "https://uww-scouting.streamlit.app"). The scouting brief links
# every condensed section into the app with it; leave blank and the brief prints "(in the app)" instead of links.
#
# SET THIS. With it blank, EVERY link in the emailed brief is dead text -- player names, "Clips, actions and
# spots", "All of our lineups", all of it. The staff gets a brief that says "(in the app)" 17+ times with no
# way to get there. Put the deployed URL in the string below (it wins over the environment variable), or
# export UWW_APP_URL before running.

# The notebook cell reads UWW_APP_URL before anything has loaded the .env file (section 02 loads it later for the
# FastScout login), so load .env here -- next to the notebook or one folder up -- and pick the URL up from it.
if not str(APP_BASE_URL or "").strip():
    try:
        from dotenv import load_dotenv
        for _envp in (os.path.join(os.getcwd(), ".env"), os.path.join(os.path.dirname(os.getcwd()), ".env")):
            if os.path.isfile(_envp):
                load_dotenv(_envp, override=False)
    except ImportError:
        pass
    APP_BASE_URL = os.environ.get("UWW_APP_URL", "") or ""
    if APP_BASE_URL:
        print("APP_BASE_URL taken from UWW_APP_URL in .env")

if APP_BASE_URL:
    # A bare host is a RELATIVE href once it lands in the brief -- the browser resolves it against
    # wherever the file sits, so the link opens file:///.../uwwmensbball-new.streamlit.app/?page=...
    # instead of the app. Also repairs the usual scheme typos (https//host, https:/host).
    _raw_app_url = APP_BASE_URL
    APP_BASE_URL = APP_BASE_URL.strip().strip('"\'').rstrip("/")
    APP_BASE_URL = re.sub(r"^(https?)(?::/{0,2}|/{1,2})", r"\1://", APP_BASE_URL, flags=re.I)
    if not re.match(r"^https?://", APP_BASE_URL, flags=re.I):
        APP_BASE_URL = "https://" + APP_BASE_URL
    APP_BASE_URL = APP_BASE_URL.rstrip("/")
    if APP_BASE_URL != _raw_app_url:
        print(f"  APP_BASE_URL normalized: {_raw_app_url!r} -> {APP_BASE_URL}")
    print(f"Brief links -> {APP_BASE_URL}")
else:
    print("WARNING: APP_BASE_URL is blank -- the scouting brief will render every app link as dead "
          "\"(in the app)\" text. Set APP_BASE_URL in this cell (or the UWW_APP_URL env var) to make the "
          "brief's links actually open the app.")
