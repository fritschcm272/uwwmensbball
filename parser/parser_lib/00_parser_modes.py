import pandas as _pm_pd
import re as _pm_re
# 00_parser_modes.py -- run ONLY the parts of the parser a job needs (requested: "separate the parser notebooks into different
# notebooks based on what I need to accomplish without it needing to run every single thing").
#
# The three small notebooks next to parser_nb.ipynb each run one of these:
#   parser_models.ipynb  -> run_parser("models")   make the models better: frame capture, jersey-number reader, player
#                                                   tracking (starters checks, player checks), court calibration, the tag
#                                                   model (automatic Titles), the Play review / Film Tagging batches.
#                                                   No scouting brief.
#   parser_tagging.ipynb -> run_parser("tagging")  new clips for the coaches to tag, fast: frame capture + play calls + the
#                                                   Film Tagging batches. No tag model (automatic Titles), no tracking.
#   parser_brief.ipynb   -> run_parser("brief")    the scouting brief and the app's data for the upcoming opponent, from
#                                                   everything done before: no capture, no tracking, no model training --
#                                                   the last run's tracking / court / automatic-Title results are reused.
#
# How it works: it runs parser_nb.ipynb's own cells, in order, with the settings saved in that notebook (change a setting
# THERE and save it -- one place for every setting). Sections a job doesn't need are skipped, and the slow steps a job doesn't
# need are switched off (their last results are put back -- nothing is lost). The full notebook still runs everything.
#
# After a stop (court calibration, starters check) or an error, continue from a section without redoing the ones above it:
#   run_parser("models", start_at="50_player_tracking")
import json as _pm_json
import re as _pm_re
import os as _pm_os

# the sections every job needs: schedules, rosters, play-by-play, lineups, ... (01-45)
_PM_CORE_MAX = 45
_PM_MODEL = {"46_frame_capture", "47_play_calls", "48_jersey_number_recognizer", "49_jersey_number_reader_test",
             "50c_outfit_check", "50d_reid_check", "50_player_tracking", "50b_detector_compare", "51_court_mapping",
             "53_tag_model", "54_tracking_insights", "55_court_insights", "55c_play_review", "55d_defensive_roles",
             "55e_film_quality", "55f_play_videos", "88_tracking_review_export", "46a_frame_archive", "89_cleanup", "90_model_versions"}

PARSER_MODES = {
    "models": {
        "label": "Make the models better (tracking, court, jersey numbers, automatic Titles, checks for the app)",
        "run": _PM_MODEL,
        "flags": {},                                                        # the notebook's own settings
        "save": "models",
        # CONFIRMED CHANGE (requested: "parser_models needs to remove the print out and tables similar to parser_brief"):
        # one "done" line per section; everything else goes to the log. The lines you act on still show up AS THEY HAPPEN
        # (quiet_show): problems ("!!"), the Synergy export, the court calibration and the starters check.
        "quiet": True,
        # (+ the tracking scorecard and the jersey-vote test -- requested: compare the new tracking with the old)
        "quiet_show": r"!!|\[synergy-login\] Synergy emailed|\[export\]|\[court\]|\[starters\]|\[scorecard\]|jersey vote \(|Starters to validate|calibrat|STOP"
                      r"|\[videos\] (\d+ new|pushing|push failed|\d+ of \d+|.*nothing to push)|\[clip cache\]|\[play review\] copied"
                      r"|\[coverage model\]"        # (12/24) how good the ball-screen coverage model is, every run
                      r"|Fix saved plays",          # (12/6) the brief's fix list reopening clips shows as it happens
        # the one updating status line: each section's steps and progress (see _PmQuietBuf)
        "quiet_status": r"\[(tracking|court|play review|tag model[^\]]*|recognizer|jersey|outfit|reid|frame archive|frame capture|saves)\]|min left|so far|step \d|clip videos written|Frame capture"
                        r"|\[videos\]|\[clip cache\]|\[film tagging\]|Film Tagging:|\[play review\]|\[disk\]",
    },
    "tagging": {
        "label": "New clips for Film Tagging, fast (no automatic Titles, no tracking)",
        "run": {"46_frame_capture", "47_play_calls", "50_player_tracking", "53_tag_model", "55c_play_review"},
        "flags": {"46_frame_capture": {"RUN_FRAME_CAPTURE": True},
                  "50_player_tracking": {"RUN_PLAYER_TRACKING": False},     # (its code is still needed; last results kept)
                  "53_tag_model": {"RUN_TAG_MODEL": False},                 # no automatic Titles (last ones kept)
                  "55c_play_review": {"RUN_PLAY_REVIEW": False, "RUN_TAG_QUEUE": True}},
        "save": "tagging",
        # CONFIRMED CHANGE (requested: "Does parser_tagging have a similar 'quiet' output as the parser_brief and
        # parser_models notebooks?"): one "done" line per section; everything else goes to the log. Shown as it happens:
        # problems ("!!"), the Synergy export, each game's Film Tagging result (clips to tag / left out / removed / no
        # batch) and the tagging-progress lines; the updating status line follows frame capture and the play videos.
        "quiet": True,
        "quiet_show": r"!!|\[synergy-login\] Synergy emailed|\[export\]|STOP|\[film tagging\]|Film Tagging: .*(clip\(s\) to tag|left out|removed|no batch|rebuilt)"
                      r"|Film Tagging -- tagging progress|^  \d{4}-\d\d-\d\d .*clip\(s\) tagged",
        "quiet_status": r"Frame capture|\[frame archive\]|Frame archive|Film Tagging: .*(checking|reading|making the video|open batch)"
                        r"|min left|so far|step \d",
    },
    "brief": {
        "label": "Scouting brief + app data for the upcoming opponent, from everything done before",
        "run": {"46_frame_capture", "47_play_calls", "50_player_tracking", "51_court_mapping", "53_tag_model",
                "54_tracking_insights", "55_court_insights", "55c_play_review", "55d_defensive_roles", "55e_film_quality",
                "55f_play_videos", "90_model_versions", "*brief*"},
        "flags": {"46_frame_capture": {"RUN_FRAME_CAPTURE": False},       # loads the captured clips, captures nothing
                  "50_player_tracking": {"RUN_PLAYER_TRACKING": False},
                  "51_court_mapping": {"RUN_COURT_MAPPING": False},
                  "53_tag_model": {"RUN_TAG_MODEL": False},
                  "55c_play_review": {"RUN_PLAY_REVIEW": False, "RUN_TAG_QUEUE": False}},
        "save": None,                                                       # section 80 exports everything
        "quiet": True,                                                      # one "done" line per section (see run_parser)
        # CONFIRMED CHANGE (requested 12/17: "parser_briefs also needs additional printouts during this long stretch" -- 47 sat
        # on "... 47_play_calls (0 min): starting" for 12-15 minutes). The one updating status line now follows each section's
        # own progress lines -- "  [synergy] 2026-11-07 Franklin@Hope: ...", "  Play calls: ...", "  Frames matched ..." -- with
        # the minutes so far, so a long section shows what it is doing. Everything still goes to the log in full.
        "quiet_status": r"^\s{2,6}(\[[a-z][a-z ]*\]|[A-Z][A-Za-z()/' -]{2,45}:|Frames matched|Captured clips|Skipped in the app|"
                        r"App tags|Banked games|Motion:|This season only|Team baselines|Reading|Building|Writing|Wrote)",
    },
}
# CONFIRMED CHANGE (requested: "a parser_analysis.ipynb notebook that allows me to choose a season and a team to analyze ...
# the same as the scouting briefs, but not including any of the UW-Whitewater information"). Same sections as the brief;
# the chosen team is scouted as if it were the next game, everything is written to ../data_analysis/<team>/ (the app's
# data folder is never touched), and the brief leaves out every UW-Whitewater section.
PARSER_MODES["analysis"] = dict(PARSER_MODES["brief"], label="Team analysis brief (no UW-Whitewater sections) -- "
                                                              "written to data_analysis, the app's data is not touched")


def _pm_num(name):
    m = _pm_re.match(r"^(\d+)", str(name))
    return int(m.group(1)) if m else None


def _pm_wanted(mode, section):
    """Does this job run this section?"""
    plan = PARSER_MODES[mode]
    n = _pm_num(section)
    if n is not None and n <= _PM_CORE_MAX and section not in _PM_MODEL:
        return True                                                        # 01-45: every job
    if section in plan["run"]:
        return True
    if "*brief*" in plan["run"] and n is not None and 56 <= n <= 87:
        return True                                                        # the brief sections 56-87
    return False


def _pm_save(kind):
    """The models / tagging jobs skip the brief's export (section 80): their own results are written here instead."""
    d = globals().get("APP_DATA_DIR") or OUTPUT_DIR
    tabs = {"uww_play_calls": globals().get("play_calls")}
    if kind == "models":
        tabs.update({"uww_player_tracks": globals().get("player_tracks"),
                     "uww_tracking_report": globals().get("tracking_report"),
                     "uww_trk_event_candidates": globals().get("trk_event_candidates"),
                     "uww_trk_lineup_slots": globals().get("trk_lineup_slots"),
                     "uww_tag_model_report": globals().get("tag_model_report")})
        tabs.update(globals().get("_ti_tables") or {})
        tabs.update(globals().get("_cz_tables") or {})
    n = 0
    for name, df in tabs.items():
        if not isinstance(df, pd.DataFrame) or df.empty:
            continue                                                       # nothing new: the last file stays
        try:
            df.to_csv(_pm_os.path.join(d, f"{name}.csv"), index=False)
            n += 1
        except Exception as e:
            print(f"  [{kind}] {name}.csv not saved ({type(e).__name__}: {e})", flush=True)
    print(f"[{kind}] saved {n} table(s) to {d} -- commit and push the data folder for the app", flush=True)


import io as _pm_io_mod
import time as _pm_time


class _PmQuietBuf(_pm_io_mod.StringIO):
    """Quiet mode's capture: everything is kept for the log; a line matching `show` (a regex) also goes to the notebook
    right away."""

    # CONFIRMED CHANGE (requested: "this has taken a long time -- can you make a better description"). Two things while a
    # quiet section runs: (1) ONE status line in the notebook that keeps updating in place -- the section, its current step
    # and its latest progress ("frames checked for players: 120 / 400 (30%) -- 2.1 min so far, ~5 min left"); lines that
    # match `status` (a regex) feed it. (2) The log file is written AS the section runs (it used to be written when the
    # section finished), so the log always shows where a long run is.
    def __init__(self, show=None, out=None, status=None, log=None, header=None, section=""):
        super().__init__()
        self._rx = _pm_re.compile(show) if show else None
        self._st_rx = _pm_re.compile(status) if status else None
        self._step_rx = _pm_re.compile(r"\[(?:tracking|court|play review|tag model[^\]]*|recognizer|export)\] (?:step [\w.]+:.*|[A-Z].*)")
        self._out = out
        self._part = ""
        self._section = section
        self._step = ""
        self._st_len = 0
        self._t0 = _pm_time.time()
        self._fh = None
        if log:
            try:
                self._fh = open(log, "a", encoding="utf-8")
                if header:
                    self._fh.write(header)
                    self._fh.flush()
            except Exception:
                self._fh = None

    def _status(self, text):
        if self._out is None:
            return
        el = (_pm_time.time() - self._t0) / 60
        line = f"  ... {self._section} ({el:.0f} min): {text}"[:220]
        pad = max(0, self._st_len - len(line))
        self._out.write("\r" + line + " " * pad)
        self._out.flush()
        self._st_len = len(line)

    def end_status(self):
        """Clears the status line (the 'done' line is printed in its place)."""
        if self._out is not None and self._st_len:
            self._out.write("\r" + " " * self._st_len + "\r")
            self._out.flush()
            self._st_len = 0

    def write(self, s):
        n = super().write(s)
        if self._fh is not None:
            try:
                # CONFIRMED CHANGE (12/16, asked: "Why does '47_play_calls (0 min): starting' take so long during parser_brief?").
                # The log had no clock inside a section, so a slow step couldn't be told from a fast one. A silence of
                # PARSER_LOG_GAP_S (10)+ seconds before a line is written into the log as "[gap] N s since the line above", so
                # the slow step is the one just above the gap. Log file only; the notebook output is unchanged.
                _now = _pm_time.time()
                _last = getattr(self, "_t_last", None)
                if _last is not None and str(s).strip() and _now - _last >= float(globals().get("PARSER_LOG_GAP_S", 10)):
                    self._fh.write(f"  [gap] {_now - _last:.0f} s since the line above\n")
                if str(s).strip():
                    self._t_last = _now
                self._fh.write(str(s))
                self._fh.flush()
            except Exception:
                pass
        if self._out is not None and (self._rx is not None or self._st_rx is not None):
            self._part += str(s)
            *lines, self._part = self._part.split("\n")
            for ln in lines:
                if self._rx is not None and self._rx.search(ln):
                    self.end_status()
                    self._out.write(ln + "\n")
                    self._out.flush()
                elif self._st_rx is not None and self._st_rx.search(ln):
                    txt = ln.strip()
                    if self._step_rx.search(ln) and "min left" not in ln and "so far" not in ln:
                        self._step = _pm_re.sub(r"^\[[^\]]+\]\s*", "", txt)[:110]
                        self._status(self._step)
                    else:
                        self._status((self._step[:60] + " | " if self._step else "")
                                     + _pm_re.sub(r"^\[[^\]]+\]\s*", "", txt))
        return n

    def finish(self):
        self.end_status()
        if self._fh is not None:
            try:
                self._fh.close()
            except Exception:
                pass
            self._fh = None


def _pm_core_fingerprint(nb, upto):
    """Everything the core sections (01-45: schedules, rosters, play-by-play, lineups ...) read: their cells' code and
    settings, their parser_lib files, the FastScout pages in INPUT_DIR (names, sizes, times), today's date."""
    import hashlib as _h
    import datetime as _dt
    parts = [str(_dt.date.today())]
    lib = globals().get("PARSER_LIB") or _pm_os.path.join(_pm_os.getcwd(), "parser_lib")
    for ci, cell in enumerate(nb["cells"][:upto]):
        if cell.get("cell_type") != "code":
            continue
        src = "".join(cell.get("source") or [])
        parts.append(src)
        for sec in _pm_re.findall(r'run_section\("([^"]+)"', src):
            f = _pm_os.path.join(lib, sec if sec.endswith(".py") else sec + ".py")
            try:
                st_ = _pm_os.stat(f)
                parts.append(f"{sec}:{st_.st_size}:{int(st_.st_mtime)}")
            except OSError:
                parts.append(f"{sec}:missing")
    ind = globals().get("INPUT_DIR") or "./inputs"
    try:
        for e in sorted(_pm_os.scandir(ind), key=lambda e: e.name):
            # (left out: files the run itself rewrites every time -- caches "_*", the film tables "uww_*", and the
            # FastScout / Synergy pages saved at each login)
            if e.is_file() and not e.name.startswith(("_", "uww_", "myTeam - ", "Synergy - ")):
                st_ = e.stat()
                parts.append(f"in:{e.name}:{st_.st_size}:{int(st_.st_mtime)}")
    except OSError:
        pass
    return _h.md5("\n".join(parts).encode("utf-8", "replace")).hexdigest()


# CONFIRMED CHANGE (requested: "Is parser_models always re-training things or is it possible to set a new game, get the
# video export and apply the current models for player number tracking and film tagging? Maybe add some simple options that
# I can change in the first cell"). run_parser(..., options={...}) -- set in the job notebook's first cell:
#   TRAIN_MODELS = False   use the SAVED tag model (automatic Titles) and jersey-number reader as they are: no retraining,
#                          no new training crops. (TAG_MODEL_RETRAIN = False, JERSEY_TRAIN_NOW = False,
#                          JERSEY_TRAIN_ADD_FRAMES = False.) True / None = parser_nb's own settings ("auto").
#   ADD_GAMES = [...]      games added to PLAYER_TRACKING_GAMES for this run (same name format as the _pbp files, e.g.
#                          "11_12_25 Beloit Buccaneers @ Carroll (WI) Pioneers"): exported from Synergy, tracked, and given a
#                          Film Tagging batch (PLAY_TAG_INCLUDE_TRACKING_GAMES). Games already listed are not doubled.
# Nothing else changes: existing Film Tagging batches and saved answers are untouched. (The quick per-game pieces tracking
# learns from the coach checks each run -- referee / team colors, player look -- still run; they are part of applying.)
def _pm_apply_options(G):
    o = G.get("_PM_OPTIONS") or {}
    # CONFIRMED CHANGE (requested 12/1: "Put the BRIEF_LAYOUT in the parser_brief notebook"): "levels" = the three-level
    # brief, "classic" = the layout before 12/1. Set in parser_brief's first cell; parser_nb's own value (if any) otherwise.
    if o.get("BRIEF_LAYOUT"):
        G["BRIEF_LAYOUT"] = str(o["BRIEF_LAYOUT"]).strip().lower()
    if o.get("TRAIN_MODELS") is False:
        G["TAG_MODEL_RETRAIN"] = False
        G["JERSEY_TRAIN_NOW"] = False
        G["JERSEY_TRAIN_ADD_FRAMES"] = False
    # CONFIRMED CHANGE (requested: "another simple option to decide if I want to do player tracking or film tagging during
    # the parser_models run"). DO_PLAYER_TRACKING = False: no tracking (the last tracks are kept), no player checks for
    # Player Number Tracking, and the jersey reader / its tests are skipped. DO_FILM_TAGGING = False: no new Film Tagging
    # batches and the open ones are left exactly as they are. Either way nothing saved is touched.
    if o.get("DO_PLAYER_TRACKING") is False:
        G["RUN_PLAYER_TRACKING"] = False
        G["RUN_PLAY_REVIEW"] = False
        G["RUN_JERSEY_RECOGNIZER"] = False
    # CONFIRMED CHANGE (requested: PLAYER_TRACKING_TYPE right under DO_PLAYER_TRACKING): "Starters" = only the starters
    # check (3 frames of the first clip, back each run until all 10 starters are listed; no clips past it), "5 Clips" /
    # "20 Clips" = after the starters are saved, each run tracks up to 5 / 20 clips past the last one checked.
    _ptt = str(o.get("PLAYER_TRACKING_TYPE") or "").strip().lower()
    if _ptt:
        G["PLAY_REVIEW_STARTERS"] = True
        G["STARTERS_PICTURES"] = 3
        if "starter" in _ptt:
            G["TRACK_NEW_GAME_PACE"] = "Starters"
        else:
            _m = _pm_re.search(r"(\d+)", _ptt)
            G["TRACK_NEW_GAME_PACE"] = f"{int(_m.group(1)) if _m else 5} clips at a time"
    # (12/24) the most minutes a run spends making new close-ups of the screen for the coverage model (53c)
    if o.get("COVERAGE_CLOSEUP_MINUTES") is not None:
        G["COVERAGE_CLOSEUP_MINUTES"] = float(o["COVERAGE_CLOSEUP_MINUTES"])
    if o.get("DO_FILM_TAGGING") is False:
        G["RUN_TAG_QUEUE"] = False
    # CONFIRMED CHANGE (requested: an option under DO_FILM_TAGGING, FILM_TAGGING_SUGGESTIONS): False = Film Tagging batches
    # start every field blank -- no automatic answers / model suggestions (coaches tag from scratch).
    G["FILM_TAGGING_SUGGESTIONS"] = o.get("FILM_TAGGING_SUGGESTIONS", True) is not False
    # CONFIRMED CHANGE (requested: reopen saved plays for edits) -- see _tag_reopen in 55c
    if "REOPEN_PLAYS" in o:
        G["PLAY_TAG_REOPEN"] = o.get("REOPEN_PLAYS") or []
    if o.get("BANK_GAMES"):
        G["BANK_GAMES"] = o.get("BANK_GAMES")
    # CONFIRMED CHANGE (requested: PLAYER_TRACKING_GAMES in parser_models "so that I know to do it"): when parser_models
    # gives the list, it replaces parser_nb's
    if o.get("PLAYER_TRACKING_GAMES") is not None:
        _ptg = o.get("PLAYER_TRACKING_GAMES")
        G["PLAYER_TRACKING_GAMES"] = [_ptg] if isinstance(_ptg, str) else list(_ptg or [])
    add = o.get("ADD_GAMES") or []
    if isinstance(add, str):
        add = [add]
    add = [str(x).strip() for x in add if str(x).strip()]
    # CONFIRMED CHANGE (requested: "For the ADD_GAMES parameter, can I give it the game ID from fastscout instead"). An
    # ADD_GAMES entry can be a FastScout game link (".../teams/<team>/games/<game>/boxscore?...") or "fastscout:<game>".
    # It becomes a BANK_GAMES entry: Frame capture opens that FastScout page, reads the game's Synergy video link (the
    # Synergy game ID) and remembers it in inputs/_bank_games.json; from there it is exported, tracked and given a Film
    # Tagging batch like any banked game (date / teams / "for" looked up from the export).
    _fs_add = [x for x in add if _fs_game_key(x)]
    if _fs_add:
        add = [x for x in add if x not in _fs_add]
        _bg = G.get("BANK_GAMES") or []
        _bg = [_bg] if isinstance(_bg, (str, dict)) else list(_bg)
        # CONFIRMED BUG (fixed; run of 11/13 "stuck" at 46_frame_capture): this runs before EVERY section, so the link was
        # added to BANK_GAMES again each time (33 copies, each opened on FastScout). Only links not already there are added.
        _have = {(_fs_game_key(e.get("fastscout_url")) or (None, None))[1] for e in _bg if isinstance(e, dict) and e.get("fastscout_url")}
        _have |= {_fs_game_key(e)[1] for e in _bg if isinstance(e, str) and _fs_game_key(e)}
        G["BANK_GAMES"] = _bg + [{"fastscout_url": x} for x in dict.fromkeys(_fs_add) if _fs_game_key(x)[1] not in _have]
    for _b in bank_games() if G.get("BANK_GAMES") else []:     # banked games are tracked too (Player Number Tracking)
        add.append(f"{_b['date'].month}_{_b['date'].day}_{str(_b['date'].year)[2:]} {_b['label']}")
    if add:
        G["PLAYER_TRACKING_GAMES"] = list(dict.fromkeys(list(G.get("PLAYER_TRACKING_GAMES") or []) + add))


# CONFIRMED CHANGE (requested: bank a game for a LATER opponent -- "Wisconsin-Platteville played Thiel tonight ... should not be
# used in any of the Carroll or Ripon scouting briefs ... only for when we play Platteville later in the year").
def _bank_batch_open(k):
    """Does this remembered game still have an open Film Tagging batch in the app? That is
    <data>/play_tag/tag_<date>_<teams>/review.json -- the file 55c writes for a batch and removes with it.
    Matched on the game's date plus one of its team names, the same loose match _vx_find_export uses, because
    the folder spells teams its own way ("Wisconsin-(Platteville) Pioneers vs Thiel" -> Thiel_UWPlatteville).
    A game with no date on file is KEPT: better a wasted slot than dropping something we cannot identify."""
    _date = str(k.get("date") or "")[:10].replace("-", "_")
    if not _date:
        return True
    _data = (globals().get("APP_DATA_DIR") or globals().get("OUTPUT_DIR")
             or _pm_os.path.join(_pm_os.getcwd(), "..", "data"))
    # CONFIRMED BUG (fixed 12/22: "Why is it still doing things like this for games that are in the past?" -- Alma vs
    # Earlham (11/22) was still banked, and 47 spent minutes on its lineups every run). "college" from "Earlham College
    # Quakers" is inside "CoeCollege" of that day's Hamilton @ Coe batch, so the game looked open. Words that name no one
    # team are not matched on.
    _generic = {"college", "university", "univ", "state", "saint", "saints", "tech", "institute", "christian", "lutheran",
                "wisconsin", "illinois", "north", "south", "east", "west", "central"}
    _words = [w for w in _pm_re.split(r"[^a-z]+", str(k.get("label") or "").lower()) if len(w) > 3 and w not in _generic]
    _pref = "tag_" + _date
    try:
        _names = [n for n in _pm_os.listdir(_pm_os.path.join(_data, "play_tag")) if n.startswith(_pref)]
    except OSError:
        return False
    for _n in _names:
        # CONFIRMED BUG (fixed 12/18, requested "Do #2" -- why Buena Vista @ Gustavus still took a capture slot after a coach
        # skipped the whole game): the match was "the first 4 letters of a team word anywhere in the folder name", and "gust"
        # (Gustavus) is inside "AugustanaIL" -- Platteville vs Augustana, same day, open batch -- so the skipped game stayed
        # banked. Now a team word must match a whole team in the folder name: one inside the other ("platteville" in
        # "uwplatteville", "wash" in "washington"), the folder's part 4+ letters.
        _toks = [t for t in _n[len(_pref):].lower().split("_") if t]
        if _words and not any(w in t or (len(t) >= 4 and t in w) for w in _words for t in _toks):
            continue
        if _pm_os.path.isfile(_pm_os.path.join(_data, "play_tag", _n, "review.json")):
            return True
    return False


# BANK_GAMES (parser_models' first cell): [{"synergy_id": "<24 characters after /games/>", "date": "Nov 6, 2026",
#   "label": "UW-Platteville Pioneers vs Thiel", "for": "UW-Platteville Pioneers"}]. A banked game is exported from Synergy,
# captured, tracked (Player Number Tracking) and given a Film Tagging batch NOW -- whatever the run's date -- but its plays
# count for the scouting tables / brief ONLY when its "for" team is the upcoming opponent (until then they are "Other").
def _bank_cache_path():
    return _pm_os.path.join(globals().get("INPUT_DIR") or "./inputs", "_bank_games.json")


def _bank_cache(update=None):
    """What was looked up for each banked game from its Synergy export: {synergy_id: {date, label, for}}."""
    p = _bank_cache_path()
    try:
        with open(p, encoding="utf-8") as fh:
            c = _pm_json.load(fh) or {}
    except Exception:
        c = {}
    if update:
        c.update(update)
        try:
            with open(p, "w", encoding="utf-8") as fh:
                _pm_json.dump(c, fh, indent=1)
        except Exception:
            pass
    return c


def _fs_game_key(x):
    """A FastScout game link or "fastscout:<id>" -> (team id or None, game id); anything else -> None."""
    x = str(x or "").strip()
    m = _pm_re.search(r"fastscout\.fastmodelsports\.com/teams/([^/?#]+)/games/([^/?#]+)", x)
    if m:
        return m.group(1), m.group(2)
    m = _pm_re.match(r"^fastscout:\s*([A-Za-z0-9_-]{10,})$", x, _pm_re.I)
    return (None, m.group(1)) if m else None


def bank_games(with_unknown=False):
    """CONFIRMED CHANGE (requested: "can it look up the date, label and for from just the synergy_id?"): an entry can be just
    {"synergy_id": "..."} (or a bare ID string). Date, label and "for" are filled from the game's Synergy export after it
    is exported (Frame capture: the export's date, its two teams, and the one that's on our schedule) and remembered in
    inputs/_bank_games.json; anything typed in BANK_GAMES wins. Until the export exists the game has no date
    (with_unknown=True lists it anyway, for Frame capture)."""
    out, cache = [], _bank_cache()

    def _gid_of(e):
        if isinstance(e, str):
            e = {"fastscout_url": e} if _fs_game_key(e) else {"synergy_id": e}
        if not isinstance(e, dict):
            return None, None
        if e.get("fastscout_url") and not e.get("synergy_id"):   # FastScout game link: its Synergy ID once looked up
            _fk = _fs_game_key(e["fastscout_url"])
            e = dict(e, synergy_id=((cache.get("_fastscout") or {}).get(_fk[1]) if _fk else None) or "")
        return e, str(e.get("synergy_id") or "").strip().lower()

    _entries = list(globals().get("BANK_GAMES") or [])
    # CONFIRMED CHANGE (requested 11/15: "Hope is an upcoming opponent, so we added it through ADD_GAMES because they
    # aren't the 'next' opponent and we want to keep those games available in the app for coaches to tag"). A game banked
    # once STAYS banked: every game remembered in inputs/_bank_games.json is listed even after it leaves BANK_GAMES /
    # ADD_GAMES in parser_models' first cell. Emptying ADD_GAMES on 11/15 dropped Franklin @ Hope, its clips became
    # "Other", and 55c removed its 212-clip Film Tagging batch from the app. BANK_GAMES_DROP = ["<synergy id>"] (or "all")
    # forgets one on purpose; BANK_GAMES_STICKY = False goes back to "only what the cell lists".
    # CONFIRMED CHANGE (requested 11/19: "I have removed the Thiel game from BANK_GAMES, so it should not be
    # trying to do anything further with it until that is put back in there. The same should be true with
    # ADD_GAMES and EXTRA_GAMES"). Sticky-forever was too broad: Thiel left the cell, a coach had skipped the
    # whole game so it had no batch at all, and every run still spent one of its two frame-capture slots
    # completing it. Stickiness now keeps a game ONLY while it still has an open Film Tagging batch -- the
    # thing the 11/15 change existed to protect. Everything else honours the cell: out of BANK_GAMES /
    # ADD_GAMES means out, until it is put back. Saved answers do not keep a game banked on their own: they
    # live on the 'saves' branch and in data/play_review_saves, and un-banking never touches them (a game
    # whose batch a coach SKIPPED has saves and no batch -- exactly Thiel's case).
    if globals().get("BANK_GAMES_STICKY", True):
        _drop = globals().get("BANK_GAMES_DROP") or []
        _drop = {str(x).strip().lower() for x in ([_drop] if isinstance(_drop, str) else list(_drop))}
        _have = {g for g in (_gid_of(e)[1] for e in _entries) if g}
        for _gid in cache:
            _gid = str(_gid).strip().lower()
            if len(_gid) == 24 and _gid not in _have and _gid not in _drop and "all" not in _drop:
                if not _bank_batch_open(cache.get(_gid) or {}):
                    continue
                _entries.append({"synergy_id": _gid, "remembered": True})
    for e in _entries:
        e, gid = _gid_of(e)
        if e is None or len(gid) != 24:
            continue
        k = dict(cache.get(gid) or {})
        k.update({x: e[x] for x in ("date", "label", "for") if e.get(x)})
        try:
            d = _pm_pd.Timestamp(k.get("date")).normalize() if k.get("date") else None
            d = None if d is None or _pm_pd.isna(d) else d
        except Exception:
            d = None
        if d is None and not with_unknown:
            continue
        out.append({"gid": gid, "date": d, "label": str(k.get("label") or f"banked game {gid}").strip(),
                    "for": str(k.get("for") or "").strip(), "remembered": bool(e.get("remembered"))})
    return out


def _bank_words(name):
    return [w for w in _pm_re.split(r"[^a-z]+", str(name or "").lower()) if len(w) > 3 and w not in ("pioneers", "college")][:2]


def bank_game_for(gid=None, game_date=None, teams=()):
    """The banked game matching a Synergy game id, or a date (within a day) plus a team named like its "for" team."""
    for b in bank_games():
        if gid and str(gid).lower() == b["gid"]:
            return b
        if game_date is not None:
            try:
                dd = abs((_pm_pd.Timestamp(game_date).normalize() - b["date"]).days)
            except Exception:
                continue
            txt = " ".join(str(t).lower() for t in teams)
            # CONFIRMED BUG (fixed; Franklin @ Hope, added by its FastScout link, got no Film Tagging batch): a banked game
            # with no "for" team (neither team is on our schedule) never matched, because only the "for" team's name was
            # compared. With no "for", either team named in its label matches.
            _ws = _bank_words(b["for"]) or [w for t_ in _pm_re.split(r"\s+vs\.?\s+", b["label"]) for w in _bank_words(t_)[:1]]
            if dd <= 1 and any(w in txt for w in _ws):
                return b
    return None


def _bank_same_school(a, b):
    """The same school under two spellings ("Coe College Kohawks" / "Coe Kohawks", "Wisconsin-(River Falls) Falcons" / "UW-River
    Falls Falcons", "Milwaukee School of Engineering" / "MSOE Raiders"). The school's words decide, never the mascot."""
    def words(t):
        w = [x for x in _pm_re.findall(r"[a-z]+", str(t or "").lower()) if len(x) > 2 and x not in ("university", "college", "the")]
        return w, (w[:-1] if len(w) > 1 else w)[:2]
    (wa, sa), (wb, sb) = words(a), words(b)
    if not wa or not wb:
        return False
    if set(sa) <= set(wb) or set(sb) <= set(wa):
        return True
    ini = lambda t: "".join(x[0] for x in _pm_re.findall(r"[a-z]+", str(t).lower()))
    return any(len(w[0]) >= 3 and w[0] == ini(o) for w, o in ((wa, b), (wb, a)))


def bank_is_current(b):
    """True when either team in the banked game is this run's upcoming opponent (then its plays count as theirs).
    CONFIRMED BUG (fixed 12/26: "Why am I missing a lot of the Offensive stuff from the latest COE ... reports"): only the "for" team
    counted. Platteville @ Coe (12/9) was banked for Platteville, so the 58 Coe possessions the coaches tagged there -- the only
    tagged Coe offense there is -- never reached the Coe brief, and its offense section fell back to Synergy's play types. A game
    with no "for" team (Coe @ Elmhurst) never counted for anybody."""
    up = str(globals().get("upcoming_opponent_short") or "")
    if not b or not up:
        return False
    return any(_bank_same_school(t, up) for t in [b["for"]] + _pm_re.split(r"\s+vs\.?\s+", b["label"]) if t)


_PM_TRACKING_ONLY = {"48_jersey_number_recognizer", "49_jersey_number_reader_test", "50b_detector_compare",
                     "50c_outfit_check", "50d_reid_check", "88_tracking_review_export"}


def _pm_analysis_setup(G, o):
    """parser_analysis: the chosen team becomes the "next game" (an EXTRA_GAMES scrimmage dated after the run's date, so
    every game it has played so far counts), and the run writes to ../data_analysis/<team>/ -- a copy of the app's data
    folder (without the film / tracking pictures) so the app's own files are never changed."""
    import shutil as _sh
    team = str(o.get("TEAM") or "").strip()
    if not team:
        raise ValueError("parser_analysis: set TEAM in its first cell (the team's name the way FastScout writes it)")
    season = str(o.get("SEASON") or "").strip()
    cur = str(G.get("SEASON") or "").strip()
    if season and cur and season.lower() != "auto" and cur.lower() != "auto" and season != cur:
        raise ValueError(f"parser_analysis: SEASON {season!r} -- only the parser's current season ({cur}) can be analyzed "
                         f"so far (last season's FastScout files were moved to the inputs_<season> folder by the season switch)")
    ref = str(o.get("REFERENCE_DATE") or "").strip() or _pm_pd.Timestamp.now().strftime("%Y-%m-%d")
    # CONFIRMED BUG (fixed 12/29; "scouting_brief_UW_River_Falls.html did not work correctly"): REFERENCE_DATE was typed
    # "2026-01-02" for a game on Jan 2, 2027. The season switch fell back to today, but the made-up game kept Jan 3, 2026 and
    # another team's report from that day was downloaded. January-July dates typed with the season's first year mean the year
    # after: a date before the season that lands inside it one year later is read that way, and the run says so.
    _sy = _pm_re.match(r"\s*(\d{4})\s*-", season if season and season.lower() != "auto" else cur)
    try:
        _rt = _pm_pd.Timestamp(ref)
        if _sy:
            _s0 = _pm_pd.Timestamp(int(_sy.group(1)), 8, 1)
            if _rt < _s0 <= _rt + _pm_pd.DateOffset(years=1):
                _fix = (_rt + _pm_pd.DateOffset(years=1)).strftime("%Y-%m-%d")
                print(f"  !! REFERENCE_DATE {ref} is before the {season or cur} season started -- read as {_fix} (the same day this "
                      f"season). Type the year as {_fix[:4]} to stop this message.", flush=True)
                ref = _fix
    except Exception:
        pass
    G["REFERENCE_DATE"] = ref
    nxt = (_pm_pd.Timestamp(ref) + _pm_pd.Timedelta(days=1)).strftime("%b %d, %Y")
    # CONFIRMED CHANGE (requested 12/3: "I want both the Keys to Victory and Team Comparison to be in there. I want the entire
    # brief to match"). ANALYSIS_FULL_BRIEF (default True) = the analysis brief is the WHOLE scouting brief, exactly as
    # parser_brief makes it, for a game against this team that isn't on the schedule (Keys to Victory, Team Comparison, our
    # own part -- everything). False = the old team-only report (no UW-Whitewater sections). The game stays a "scrimmage" to
    # the parser (a real-game EXTRA_GAMES entry is dropped by the season switch); its note says it's an analysis.
    full = o.get("ANALYSIS_FULL_BRIEF")
    full = bool(G.get("ANALYSIS_FULL_BRIEF", True)) if full is None else bool(full)
    G["ANALYSIS_FULL_BRIEF"] = full
    # "analysis": 02 (_analysis_scheduled_game) swaps in the real date and place when this team IS on our schedule
    g = {"opponent": team, "location": "Neutral", "type": "scrimmage", "real_date": nxt, "analysis": True}
    if full:
        g["note"] = "team analysis \u2014 no game scheduled"
    if o.get("TEAM_URL"):
        g["opponent_url"] = o["TEAM_URL"]
    G["EXTRA_GAMES"] = [g]
    G["ANALYSIS_TEAM"] = team
    src = G.get("OUTPUT_DIR") or "../data"            # (parser_nb's own data folder, set in its first cell)
    slug = _pm_re.sub(r"[^A-Za-z0-9]+", "_", team).strip("_")
    # CONFIRMED CHANGE (requested: "Why is it creating a full folder structure here" -> off OneDrive, copy less): the copy
    # goes to ANALYSIS_DIR (default F:\Backups\uwwmensbball_analysis, else data_analysis next to the data folder) and holds
    # only what the run reads: the data folder's own files (the last run's tables it reuses) plus the coaches' saved
    # answers, logos, player photos and brand files -- no film, tracking pictures, reviews or briefs.
    _root = str(o.get("ANALYSIS_DIR") or G.get("ANALYSIS_DIR") or r"F:\Backups\uwwmensbball_analysis")
    if not _pm_os.path.isdir(_pm_os.path.splitdrive(_root)[0] + "\\" if _pm_os.path.splitdrive(_root)[0] else _root):
        _root = _pm_os.path.join(_pm_os.path.dirname(_pm_os.path.abspath(src)), "data_analysis")
    dst = _pm_os.path.join(_root, slug)
    if _pm_os.path.abspath(src) != _pm_os.path.abspath(dst):
        _keep_dirs = {"play_review_saves", "logo", "player_images", "brand", "uww_player_pictures", "staff_input_templates",
                      "staff_inputs"}
        _pm_os.makedirs(dst, exist_ok=True)
        for n_ in _pm_os.listdir(src):
            p_ = _pm_os.path.join(src, n_)
            try:
                if _pm_os.path.isfile(p_):
                    _sh.copy2(p_, _pm_os.path.join(dst, n_))
                elif n_ in _keep_dirs:
                    _sh.copytree(p_, _pm_os.path.join(dst, n_), dirs_exist_ok=True)
            except Exception as _ce:
                print(f"  (analysis copy: {n_} not copied -- {type(_ce).__name__}: {_ce})", flush=True)
    # CONFIRMED BUG (fixed 12/12, found with "This only includes one of their games"): Film Tagging's batches live in the
    # APP's data folder, which the line below swaps for the analysis copy -- so an analysis brief never found a game's batch:
    # no red "tag these in Film Tagging" arrow, and its untagged clips were described as "saved without it". The brief reads
    # the batches from FILM_TAGGING_DATA_DIR (the app's own data folder) instead.
    G["FILM_TAGGING_DATA_DIR"] = _pm_os.path.abspath(src)
    G["OUTPUT_DIR"] = G["APP_DATA_DIR"] = dst
    print(f"ANALYSIS: {team} -- every game they've played before {ref}; written to {dst} (the app's data is not touched)"
          + (" -- the full scouting brief, as parser_brief makes it" if full else " -- team-only report, no UW-Whitewater sections"),
          flush=True)


def _pm_push_data(mode):
    """Commit the app's data folder and push it to the branch the app is deployed from -- ONLY that folder.
    CONFIRMED CHANGE (requested: "When running the parser_models, can't it push this stuff for me?" -> "Yes, both and
    the default"). A run that makes something for the app (a Film Tagging batch, a court calibration request, the
    scouting tables) left it sitting on disk until Corey remembered to open GitHub Desktop; the court-calibration stop
    on 11/17 is a run that cannot continue until its own output has been published. This commits data/ -- the clip
    videos are .gitignore'd there and go to the videos branch on their own -- and pushes it. It NEVER touches
    streamlit_app.py, the parser's own files or anything else in flight: both the add and the commit are limited to
    that one path. Nothing is pulled, merged, forced or rewritten; if the branch has moved on, it says so and stops.
    PUSH_DATA_TO_MAIN = False leaves everything to be pushed by hand, as before."""
    G = globals()
    if not bool(G.get("PUSH_DATA_TO_MAIN", True)):
        return
    import subprocess as _sp
    _git = "git"
    try:
        if callable(G.get("_find_git")):
            _git = G["_find_git"]() or "git"
    except Exception:
        pass
    _env = dict(_pm_os.environ, GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    out = _pm_os.path.abspath(G.get("OUTPUT_DIR") or "../data")
    if not _pm_os.path.isdir(out):
        return

    def _git_run(*a, t=600):
        return _sp.run([_git, *a], capture_output=True, text=True, timeout=t, env=_env)

    r = _git_run("-C", out, "rev-parse", "--show-toplevel", t=120)
    if r.returncode != 0:
        print("  [data] the data folder isn't in a git repository -- not pushed", flush=True)
        return
    top = _pm_os.path.normpath(r.stdout.strip())
    rel = _pm_os.path.relpath(out, top).replace(_pm_os.sep, "/")
    want = str(G.get("APP_BRANCH", "main"))
    now = _git_run("-C", top, "rev-parse", "--abbrev-ref", "HEAD", t=120).stdout.strip()
    if now != want:
        print(f"  [data] the repo is on {now!r}, not {want!r} -- not pushed (switch back and push it in GitHub Desktop)",
              flush=True)
        return
    st = _git_run("-C", top, "status", "--porcelain", "--", rel, t=600).stdout.strip()
    if not st:
        print("  [data] nothing new for the app", flush=True)
        return
    n = len(st.splitlines())
    if _git_run("-C", top, "add", "-A", "--", rel, t=1800).returncode != 0:
        print("  [data] couldn't stage the data folder -- not pushed", flush=True)
        return
    _msg = f"{mode}: app data ({n} file(s)) -- {_pm_time.strftime('%Y-%m-%d %H:%M')}"
    c = _git_run("-C", top, "commit", "-q", "-m", _msg, "--", rel, t=1800)
    if c.returncode != 0:
        print(f"  [data] couldn't commit the data folder: {(c.stderr or c.stdout).strip()[:200]} -- not pushed", flush=True)
        return
    print(f"  [data] committed {n} file(s) in {rel}/ -- pushing to {want}...", flush=True)
    pu = _git_run("-C", top, "push", "origin", want, t=3600)
    if pu.returncode != 0:
        print(f"  [data] push refused -- the commit IS made, push it in GitHub Desktop: "
              f"{pu.stderr.strip()[-300:]}", flush=True)
        return
    print(f"  [data] {n} file(s) pushed to {want} -- the app picks them up in a minute", flush=True)


def _pm_scratch(mode):
    """Put the parser's scratch space on the same drive as the data, clear what earlier runs left there, and say how much
    room is left.
    CONFIRMED BUG (fixed; the 11/16 20:45 models run: 566 ffmpeg writes died with "[Errno 28] No space left on device",
    three model caches went unsaved and five Film Tagging batches were dropped). Every clip video for the app is written
    to the system temp folder first and copied into data/play_tag after, so a run writes gigabytes to whatever drive TEMP
    is on -- the C: drive -- however much room the data drive has. A run that stops partway leaves its whole batch behind
    there too (1.2 GB of play_tag_* folders had piled up by 11/17). Scratch now follows the data (PARSER_TEMP_DIR, by
    default uwwmensbball_temp at the top of the data drive), the parser's own leftovers older than PARSER_TEMP_KEEP_HOURS
    are cleared at the start of a run, and both drives' free space is printed (a warning below PARSER_MIN_FREE_GB)."""
    import tempfile as _tf, shutil as _sh, time as _tm
    G = globals()
    _said = G["_PM_SCRATCH_LINES"] = []                    # copied into the log once it exists (this runs before it does)

    import builtins as _bi

    def print(*a, **k):                                    # noqa: A001 -- same call, kept for the log as well
        _said.append(" ".join(str(x) for x in a))
        return _bi.print(*a, **k)

    out = _pm_os.path.abspath(G.get("OUTPUT_DIR") or "../data")
    drive = _pm_os.path.splitdrive(out)[0]
    want = G.get("PARSER_TEMP_DIR") or (_pm_os.path.join(drive + _pm_os.sep, "uwwmensbball_temp") if drive
                                        else _pm_os.path.join(out, "_scratch"))
    try:
        _pm_os.makedirs(want, exist_ok=True)
        _tf.tempdir = want
        _pm_os.environ["TMP"] = _pm_os.environ["TEMP"] = want      # ffmpeg and the other child processes too
    except Exception as _e:
        want = _tf.gettempdir()
        print(f"!! couldn't make the scratch folder ({type(_e).__name__}: {_e}) -- staying on {want}", flush=True)
    # an interrupted run leaves a whole batch of clip videos behind; clear the parser's own folders, nobody else's
    keep_h = float(G.get("PARSER_TEMP_KEEP_HOURS", 6))
    freed, n = 0, 0
    for base in dict.fromkeys([want, _tf.gettempdir()]):
        try:
            names = _pm_os.listdir(base)
        except Exception:
            continue
        for name in names:
            if not name.startswith(("play_tag_", "play_review_", "lean_")):
                continue
            d = _pm_os.path.join(base, name)
            try:
                if not _pm_os.path.isdir(d) or _tm.time() - _pm_os.path.getmtime(d) < keep_h * 3600:
                    continue
                sz = sum(_pm_os.path.getsize(_pm_os.path.join(dp, f)) for dp, _dn, fns in _pm_os.walk(d) for f in fns)
                _sh.rmtree(d, ignore_errors=True)
                if not _pm_os.path.exists(d):
                    freed, n = freed + sz, n + 1
            except Exception:
                continue
    print(f"  [disk] scratch folder: {want}"
          + (f" -- cleared {n} leftover folder(s) from earlier runs ({freed / 1024 ** 3:.2f} GB)" if n else ""), flush=True)
    need = float(G.get("PARSER_MIN_FREE_GB", 10))
    for label, path in (("data", out), ("scratch", want)):
        try:
            free = _sh.disk_usage(path).free / 1024 ** 3
        except Exception:
            continue
        print(f"  [disk] {label} ({_pm_os.path.splitdrive(path)[0] or path}): {free:.1f} GB free", flush=True)
        if free < need:
            print(f"!! only {free:.1f} GB free for the {label} -- this run writes clip videos and frames and needs about "
                  f"{need:.0f} GB. Free space before it gets there, or the run ends with 'No space left on device'.",
                  flush=True)
    return want


def _pm_split_games(o):
    """CONFIRMED CHANGE (requested 11/22: "combine ADD_GAMES, BANK_GAMES and EXTRA_GAMES into one thing"). One list,
    GAMES, in parser_models' first cell; each entry is sorted into the three settings the rest of the parser already
    reads, so nothing downstream changes:
      * a FastScout game link, "fastscout:<id>", or a "<m>_<d>_<yy> <away> @ <home>" name  -> ADD_GAMES
      * a 24-character Synergy game ID, or a dict with "synergy_id" / "fastscout_url"       -> BANK_GAMES
      * a dict with "opponent" (a scrimmage / game not on FastScout, scouted as the next)   -> EXTRA_GAMES
    The three old settings still work and are merged with GAMES, so an old notebook runs unchanged."""
    g = o.get("GAMES")
    if g is None:
        return o
    g = [g] if isinstance(g, (str, dict)) else list(g or [])
    add, bank, extra = [], [], []
    for e in g:
        if isinstance(e, dict):
            (extra if e.get("opponent") and not (e.get("synergy_id") or e.get("fastscout_url")) else bank).append(e)
        elif isinstance(e, str) and e.strip():
            x = e.strip()
            if len(x) == 24 and _pm_re.fullmatch(r"[0-9a-fA-F]{24}", x):
                bank.append(x)
            else:
                add.append(x)
    def _merge(key, new):
        old = o.get(key) or []
        old = [old] if isinstance(old, (str, dict)) else list(old)
        o[key] = old + [x for x in new if x not in old]
    _merge("ADD_GAMES", add)
    _merge("BANK_GAMES", bank)
    _merge("EXTRA_GAMES", extra)
    return o


def run_parser(mode, start_at=None, stop_after=None, notebook="parser_nb.ipynb", quiet=None, fresh=False, options=None):
    """Run parser_nb.ipynb's cells for one job: "models", "tagging" or "brief" (see the top of this file).
    start_at = a section name ("50_player_tracking") to continue from after a stop -- the sections above it are not run
    again (their results are still in this notebook's memory from the earlier run). stop_after = a section to stop after.
    CONFIRMED CHANGE (requested: "for the parser_brief, can we only print out when each cell is done instead of printing out the
    stuff from the cell?"): quiet (the brief's default; quiet=False shows everything) prints one line per section when it's
    done -- with its time and any "!!" problem lines -- and writes everything else to a log file
    (inputs/_logs/<job>_<date>.log). If a section fails, the last lines it printed are shown with the error."""
    if mode not in PARSER_MODES:
        raise ValueError(f"mode must be one of {list(PARSER_MODES)}")
    G = globals()
    plan = PARSER_MODES[mode]
    with open(notebook, encoding="utf-8") as fh:
        nb = _pm_json.load(fh)
    print(f"=== {mode.upper()}: {plan['label']} ===", flush=True)
    _pm_scratch(mode)
    G["_PM_OPTIONS"] = _pm_split_games(dict(options or {}))
    G["_SYNERGY_NO_CODE_THIS_RUN"] = False      # a new run asks for a code again (see login_to_synergy)
    G["ANALYSIS_MODE"] = (mode == "analysis")
    if G["_PM_OPTIONS"]:
        _o = G["_PM_OPTIONS"]
        print("Options: " + ("models NOT retrained (saved tag model + jersey reader used as they are)"
                             if _o.get("TRAIN_MODELS") is False else "models retrain as parser_nb says")
              + (f"; games added to Player Number Tracking + Film Tagging: {', '.join(map(str, [_o['ADD_GAMES']] if isinstance(_o.get('ADD_GAMES'), str) else _o.get('ADD_GAMES')))}"
                 if _o.get("ADD_GAMES") else "")
              + ("; player tracking OFF" if _o.get("DO_PLAYER_TRACKING") is False else "")
              + ("; Film Tagging OFF" if _o.get("DO_FILM_TAGGING") is False else ""), flush=True)
    # CONFIRMED BUG (fixed 11/14; parser_brief stopped in 47 with "2026-11-11 Elmhurst Bluejays vs DePauw Tigers: 195 clip(s)
    # captured, none in uww_plays.csv"). The brief ran on parser_nb's old REFERENCE_DATE ("2026-11-8" -> Ripon) while
    # parser_models had moved to "2026-11-15" (Elmhurst), so Elmhurst's game was nobody's game. parser_brief's first cell
    # says "this job uses what parser_models saved" (inputs\_upcoming_game.json) -- but the code that saves and reads that
    # file was not in this file (nor in any commit): the json on disk was last written 11/12. Restored here:
    #   models            -> writes its REFERENCE_DATE / EXTRA_GAMES to inputs\_upcoming_game.json
    #   brief / tagging   -> read it (unless the job notebook passes its own) and run on the same game
    # They are applied where the models job's are: right before 00b_season_switch (see _run_section below).
    _ug_path = _pm_os.path.join(G.get("INPUT_DIR") or "./inputs", "_upcoming_game.json")
    # CONFIRMED BUG (fixed 11/19): this only recorded a models run that was given an EXPLICIT REFERENCE_DATE. A models
    # run with none (the common case -- it means today) left the file saying whatever the last explicit run said, so the
    # brief compared its date against a stale one. With the 11/19 auto-run in place that is worse than a wrong warning:
    # it would start a models run for a game models had already prepared. The EFFECTIVE date is written now -- the
    # option when there is one, today when there is not, the same fallback the options cell uses for REFERENCE_DATE.
    if mode == "models":
        try:
            _eff_ref = str(G["_PM_OPTIONS"].get("REFERENCE_DATE") or "").strip() \
                or _pm_pd.Timestamp.now().strftime("%Y-%m-%d")
            with open(_ug_path, "w", encoding="utf-8") as _fh:
                _pm_json.dump({"REFERENCE_DATE": _eff_ref,
                               "EXTRA_GAMES": G["_PM_OPTIONS"].get("EXTRA_GAMES") or []}, _fh, indent=1)
        except Exception as _e:
            print(f"!! could not save the upcoming game to {_ug_path} ({_e}) -- parser_brief / parser_tagging will not see it",
                  flush=True)
    elif mode in ("brief", "tagging"):
        try:
            with open(_ug_path, encoding="utf-8") as _fh:
                _ug = _pm_json.load(_fh)
        except Exception:
            _ug = None
        # (11/14, requested: "add the REFERENCE_DATE to the parser_brief") the job notebook's own date wins; when it is
        # not the one parser_models saved, say so -- film / tagging were prepared for THAT game
        _own = G["_PM_OPTIONS"].get("REFERENCE_DATE")
        if _own is not None:
            # CONFIRMED CHANGE (requested 11/19: "have it stop the notebook and explain that I should run parser_models
            # with that reference date ... or better yet, have it automatically call out and run parser_models with that
            # reference date"). A warning line was not enough: the 11/18 20:59 brief ran on 2026-11-13 while the film and
            # tagging on disk had been prepared for 2026-11-15, and it stopped 40 minutes later inside 47 with a message
            # about captured frames. The mismatch is known HERE, before any section runs, so it is dealt with here:
            #   BRIEF_AUTORUN_MODELS = True  (default) runs parser_models on this date first, then goes on with the job
            #   BRIEF_AUTORUN_MODELS = False stops the notebook now and says what to run
            # Either way nothing downstream sees a half-prepared run. The models job is long (around 50 min on a full
            # run) and pushes data when it finishes -- the banner says so before it starts.
            _saved = str(_ug.get("REFERENCE_DATE")) if isinstance(_ug, dict) and _ug.get("REFERENCE_DATE") else None
            _differs = bool(_saved) and _saved != str(_own)
            print(f"Upcoming game: REFERENCE_DATE = {_own!r} (set in this notebook)"
                  + (f" -- !! parser_models last ran on {_saved!r}" if _differs else ""), flush=True)
            if _differs:
                _auto = G.get("BRIEF_AUTORUN_MODELS", G["_PM_OPTIONS"].get("AUTORUN_MODELS", True))
                _why = (f"The film, tagging and tables on disk were prepared by parser_models for {_saved}, not for "
                        f"{_own}. Running {mode} on them gives a brief for one game built on another game's run "
                        f"(it is what stopped the 11/18 brief inside 47_play_calls).")
                if not _auto:
                    raise RuntimeError(
                        f"{_why}\n\nRun this first, then this notebook again:\n"
                        f"    run_parser(\"models\", options={{\"REFERENCE_DATE\": \"{_own}\"}})\n\n"
                        f"Or set BRIEF_AUTORUN_MODELS = True to have it run automatically, or clear this notebook's "
                        f"REFERENCE_DATE to use the one parser_models prepared ({_saved}).")
                print("=" * 100
                      + f"\n  {_why}\n  BRIEF_AUTORUN_MODELS is on, so parser_models runs first on {_own}. It is the "
                        f"long job (around 50 min on a full run) and it pushes data when it finishes.\n"
                        f"  Set BRIEF_AUTORUN_MODELS = False to stop with instructions instead of running it.\n"
                      + "=" * 100, flush=True)
                _keep = dict(G.get("_PM_OPTIONS") or {})
                try:
                    run_parser("models", notebook=notebook,
                               options={**_keep, "REFERENCE_DATE": _own})
                finally:
                    G["_PM_OPTIONS"] = _keep
                print(f"=== back in {mode.upper()}: parser_models has prepared {_own}; carrying on ===", flush=True)
            if G["_PM_OPTIONS"].get("EXTRA_GAMES") is None and isinstance(_ug, dict) and _ug.get("EXTRA_GAMES") is not None:
                G["_PM_OPTIONS"]["EXTRA_GAMES"] = _ug["EXTRA_GAMES"]
        elif isinstance(_ug, dict) and _ug.get("REFERENCE_DATE"):
            for _k in ("REFERENCE_DATE", "EXTRA_GAMES"):
                if G["_PM_OPTIONS"].get(_k) is None and _ug.get(_k) is not None:
                    G["_PM_OPTIONS"][_k] = _ug[_k]
            print(f"Upcoming game from parser_models: REFERENCE_DATE = {G['_PM_OPTIONS'].get('REFERENCE_DATE')!r}"
                  + (f", EXTRA_GAMES = {G['_PM_OPTIONS'].get('EXTRA_GAMES')}" if G["_PM_OPTIONS"].get("EXTRA_GAMES") else ""),
                  flush=True)
        else:
            print(f"!! no upcoming game saved by parser_models ({_ug_path}) -- using parser_nb's REFERENCE_DATE. Run "
                  "parser_models once to set the game.", flush=True)
    started = start_at is None
    if not started and "run_section" not in G:
        raise RuntimeError("start_at needs an earlier run in this notebook (run it once without start_at first)")
    _skipped = []
    G["_pm_depth"] = 0
    import io as _pm_io
    import sys as _pm_sys
    import time as _pm_time
    import contextlib as _pm_ctx
    quiet = plan.get("quiet", False) if quiet is None else bool(quiet)
    _real_out = _pm_sys.stdout
    _log = None
    if quiet:
        _ld = _pm_os.path.join(G.get("INPUT_DIR") or "./inputs", "_logs")
        _pm_os.makedirs(_ld, exist_ok=True)
        _log = _pm_os.path.join(_ld, f"{mode}_{_pm_time.strftime('%Y%m%d_%H%M%S')}.log")
        print(f"(quiet: one line per section; everything else goes to {_log})", flush=True)
        try:                                               # the disk/scratch report is printed before this file exists
            with open(_log, "a", encoding="utf-8") as _fh:
                _fh.write("\n".join(G.get("_PM_SCRATCH_LINES") or []) + "\n")
        except Exception:
            pass
    G["_pm_quiet"] = (quiet, _real_out)
    # CONFIRMED CHANGE (requested: "does parser_models really need to run all of the cells through 44 ... when it is being
    # run for a game that stopped at court calibration? nothing should change for the same game"). The core sections
    # (01-45) are skipped when THIS notebook session already ran them and nothing they read has changed since: their cells
    # and settings, their code, the FastScout pages in INPUT_DIR, the date (_pm_core_fingerprint). Their results are still in
    # memory, exactly as after a start_at. A restarted kernel has nothing in memory, so it runs them; run_parser(...,
    # fresh=True) forces them.
    _first_model = next((ci for ci, c in enumerate(nb["cells"]) if c.get("cell_type") == "code" and any(
        (_pm_num(x) is not None and _pm_num(x) > _PM_CORE_MAX) or x in _PM_MODEL
        for x in _pm_re.findall(r'run_section\("([^"]+)"', "".join(c.get("source") or [])))), len(nb["cells"]))
    _core_fp = _pm_core_fingerprint(nb, _first_model) if start_at is None else None
    # CONFIRMED BUG (fixed; REFERENCE_DATE moved to "2026-11-15" in parser_models and the run still worked on Ripon): the
    # upcoming game is decided in 01-45, but a new REFERENCE_DATE / EXTRA_GAMES didn't count as "changed", so they were skipped
    if _core_fp is not None:
        _core_fp = str(_core_fp) + "|" + _pm_json.dumps([G["_PM_OPTIONS"].get("REFERENCE_DATE"),
                                                          G["_PM_OPTIONS"].get("EXTRA_GAMES"), mode], default=str)
    _skip_core = bool(start_at is None and not fresh and G.get("_pm_core_ok") and G.get("_pm_core_fp") == _core_fp
                      and "run_section" in G)
    if _skip_core:
        print("(sections 01-45 skipped: this session already ran them and nothing they read has changed -- "
              "run_parser(..., fresh=True) runs them again)", flush=True)
    elif start_at is None:
        G["_pm_core_ok"] = False
    for ci, cell in enumerate(nb["cells"]):
        if cell.get("cell_type") != "code":
            continue
        src = "".join(cell.get("source") or [])
        secs = _pm_re.findall(r'run_section\("([^"]+)"', src)
        is_setup = "def run_section(" in src
        if start_at is None and ci >= _first_model and not G.get("_pm_core_ok"):
            # the core cells all ran: remember what they read, as it is NOW (they save the pages they scrape)
            G["_pm_core_ok"], G["_pm_core_fp"] = True, _pm_core_fingerprint(nb, _first_model)
        if _skip_core and ci < _first_model and not is_setup:
            continue
        if not started:
            if start_at in secs:
                started = True
            elif not is_setup:
                continue
        lines = [ln for ln in src.splitlines() if not ln.lstrip().startswith(("%", "!"))]   # no shell / magic lines
        code = "\n".join(lines)
        if not code.strip():
            continue
        if not quiet:
            exec(compile(code, f"<{notebook} cell {ci}>", "exec"), G)
        else:
            _buf = _PmQuietBuf(plan.get("quiet_show"), _real_out, status=plan.get("quiet_status"), log=_log,
                               header=f"\n===== cell {ci} {', '.join(secs)} =====\n", section=", ".join(secs) or f"cell {ci}")
            _disp = G.get("display")
            _to_log = lambda *a, **k: _buf.write("".join(str(x) for x in a) + "\n")       # tables go to the log too
            G["display"] = _to_log
            # CONFIRMED BUG (fixed; "I'm still getting some printouts of tables in the parser_brief"): _show() (01) draws
            # tables with IPython's own display(), imported inside the call -- that bypassed the swap above and went
            # straight to the notebook. IPython's display() is swapped too while a quiet cell runs.
            _ipy_mods, _ipy_old = [], []
            for _mn in ("IPython.display", "IPython.core.display_functions", "IPython.core.display"):
                _m = _pm_sys.modules.get(_mn)
                if _m is not None and hasattr(_m, "display"):
                    _ipy_mods.append(_m)
                    _ipy_old.append(_m.display)
                    _m.display = _to_log
            try:
                with _pm_ctx.redirect_stdout(_buf), _pm_ctx.redirect_stderr(_buf):
                    exec(compile(code, f"<{notebook} cell {ci}>", "exec"), G)
            except BaseException:
                _tail = _buf.getvalue().splitlines()[-60:]
                _real_out.write("\n".join(["--- the last lines it printed ---"] + _tail) + "\n")
                _real_out.flush()
                raise
            finally:
                for _m, _o in zip(_ipy_mods, _ipy_old):
                    _m.display = _o
                if _disp is not None:
                    G["display"] = _disp
                else:
                    G.pop("display", None)
                _buf.finish()                               # (the log was written as the section ran)
        if is_setup:
            # the notebook's run_section, wrapped: a section this job doesn't need is skipped, and the job's switches are
            # set right before a section runs (after its cell's own settings)
            _orig = G["run_section"]
            if not getattr(_orig, "_pm_wrapped", False):
                def _run_section(name, _orig=_orig):
                    base = _pm_os.path.basename(str(name))[:-3] if str(name).endswith(".py") else str(name)
                    m = G.get("_PARSER_MODE")
                    depth = G.get("_pm_depth", 0)
                    if depth == 0 and m:                 # (a section that runs another one -- e.g. the frame hooks -- always does)
                        if not _pm_wanted(m, base) or (base in _PM_TRACKING_ONLY and
                                                       (G.get("_PM_OPTIONS") or {}).get("DO_PLAYER_TRACKING") is False):
                            _skipped.append(base)
                            return None
                        for k, v in PARSER_MODES[m]["flags"].get(base, {}).items():
                            G[k] = v
                        _pm_apply_options(G)                 # the job notebook's first-cell options (see above)
                        # CONFIRMED CHANGE (requested: "parser_brief needs the reference date or game parameters in it
                        # instead of parser_nb"): REFERENCE_DATE / EXTRA_GAMES given by the job notebook replace
                        # parser_nb's -- set once, right before the season switch (which may still adjust them)
                        if base == "00b_season_switch":
                            _o_ = G.get("_PM_OPTIONS") or {}
                            for _k_ in ("REFERENCE_DATE", "EXTRA_GAMES"):
                                if _o_.get(_k_) is not None:
                                    G[_k_] = _o_[_k_]
                            if G.get("ANALYSIS_MODE"):
                                _pm_analysis_setup(G, _o_)
                    G["_pm_depth"] = depth + 1
                    _q, _out = G.get("_pm_quiet") or (False, None)
                    _t0 = _pm_time.time()
                    _mark = _pm_sys.stdout.tell() if _q and depth == 0 and hasattr(_pm_sys.stdout, "tell") else None
                    _cb = _pm_sys.stdout if isinstance(_pm_sys.stdout, _PmQuietBuf) else None
                    if _cb is not None and depth == 0:
                        _cb._section, _cb._step, _cb._t0 = base, "", _pm_time.time()   # the status line names this section
                        _cb._status("starting")
                    try:
                        r_ = _orig(name)
                    finally:
                        G["_pm_depth"] = depth
                    if _q and depth == 0 and _out is not None:
                        if _cb is not None:
                            _cb.end_status()
                        _probs = []
                        if PARSER_MODES.get(m or "", {}).get("quiet_show"):
                            _mark = None                       # (already shown as they happened)
                        if _mark is not None and hasattr(_pm_sys.stdout, "getvalue"):
                            # (12/17) the brief check's automatic fixes ("fixed: [...]") show here too, beside its problems
                            _probs = [ln.strip() for ln in _pm_sys.stdout.getvalue()[_mark:].splitlines()
                                      if "!!" in ln or ln.lstrip().startswith("fixed: [")][:10]
                        _out.write(f"done  {base}  ({_pm_time.time() - _t0:.0f} s)\n"
                                   + "".join(f"      {ln}\n" for ln in _probs))
                        _out.flush()
                    return r_
                _run_section._pm_wrapped = True
                G["run_section"] = _run_section
            G["_PARSER_MODE"] = mode
        if stop_after and stop_after in secs:
            break
    if not started:
        raise ValueError(f"start_at={start_at!r}: no cell in {notebook} runs that section")
    if plan.get("save"):
        _pm_save(plan["save"])
    if quiet:
        G["_pm_quiet"] = (False, None)
        print(f"[{mode}] finished -- everything the sections printed is in {_log}", flush=True)
    if _skipped:
        print(f"[{mode}] skipped {len(_skipped)} section(s) this job doesn't need: " + ", ".join(_skipped), flush=True)


# the data goes up whether the run finished or stopped on the way (the court-calibration stop is exactly that case)
_pm_run_parser_core = run_parser


def run_parser(mode, *a, **k):
    try:
        return _pm_run_parser_core(mode, *a, **k)
    finally:
        try:
            _pm_push_data(mode)
        except Exception as _e:
            print(f"  [data] not pushed ({type(_e).__name__}: {_e}) -- push the data folder in GitHub Desktop", flush=True)
