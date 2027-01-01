# 47_play_calls.py -- code for the notebook section "Play calls: uww_plays.csv (every tagged clip, all games), decoded and joined onto the play"
# Runs inside the notebook via run_section("47_play_calls"); its settings are in that notebook cell.

import re

# CONFIRMED BUG (fixed 12/6: the Alma brief's key "Martin: Foul-prone" and "Runs it: ...Martin..." were Logan St. Martin --
# every short name was the last word of the full name). uww_surname() keeps a surname particle ("St. Martin",
# "Van Dyke", "De La Cruz") and a suffix ("Smith Jr."). The same function is defined in 47, 83 and 87 (whichever runs
# first wins), so a section run on its own still has it.
if "uww_surname" not in globals():
    _UWW_NAME_PARTICLES = {"st", "st.", "ste", "ste.", "saint", "van", "von", "der", "den", "de", "del", "della", "da",
                           "di", "du", "la", "le", "dos", "das", "ten", "ter", "el", "al", "bin", "abu"}
    _UWW_NAME_SUFFIX = re.compile(r"(?i)^(jr|sr|ii|iii|iv|v)\.?$")

    def uww_surname(name):
        """The name a coach says out loud: "Logan St. Martin" -> "St. Martin", "Greg Smith, Jr." -> "Smith Jr."."""
        w = str(name if name is not None else "").replace(",", " ").split()
        if not w:
            return ""
        # (12/29, River Falls' Drew and Reid Tengblad: "foul Tengblad; don't foul Tengblad") two players of one team with one
        # surname are written with their first names -- uww_set_shared_names fills the set
        if " ".join(w).lower() in (globals().get("_UWW_SHARED_NAMES") or ()):
            return " ".join(w)
        suf = ""
        if len(w) > 1 and _UWW_NAME_SUFFIX.match(w[-1]):
            suf = " " + w.pop()
        i = len(w) - 1
        while i > 1 and w[i - 1].lower() in _UWW_NAME_PARTICLES:
            i -= 1
        return " ".join(w[i:]) + suf

# CONFIRMED CHANGE (12/6, Corey: "the coaches need tendencies and not all games will be tagged"). ONE rule for what a
# possession is, used by 47 (summaries, baselines), 83 (keys) and 87 (cards, tables) -- Zona printed 1.29, 1.12 and 1.22
# because each counted possessions its own way. A clip is a possession when its points are known and it is not a Synergy
# "Non Possession" -- unless that non-possession still put points up (bonus free throws after a non-shooting foul).
# Defined (guarded) in 47, 83 and 87; whichever runs first wins.
if "uww_is_possession" not in globals():
    def uww_is_possession(df):
        if df is None or len(df) == 0:
            return pd.Series(dtype=bool)
        pts = pd.to_numeric(df["points"], errors="coerce") if "points" in df.columns else pd.Series(float("nan"), index=df.index)
        s = df["synergy_string"].astype(str).str.lower() if "synergy_string" in df.columns else pd.Series("", index=df.index)
        r = df["result"].astype(str).str.lower() if "result" in df.columns else pd.Series("", index=df.index)
        nonp = s.str.contains("non possession") | r.str.contains("non possession|non shooting foul|no violation|kicked ball")
        return pts.notna() & (~nonp | (pts > 0))

    def uww_is_transition(df):
        """Transition by either tag -- the coaches' situation or Synergy's play type (most of the film is only Synergy's)."""
        a = df["play_situation"].astype(str).str.contains("transition", case=False, na=False) if "play_situation" in df.columns \
            else pd.Series(False, index=df.index)
        b = df["synergy_play_type"].astype(str).str.lower().eq("transition") if "synergy_play_type" in df.columns \
            else pd.Series(False, index=df.index)
        return a | b

# --- Play calls: uww_plays.csv (every tagged clip, all games), decoded and joined onto the play-by-play ------
# CONFIRMED CHANGE (requested): play-call data now comes from exactly two files in INPUT_DIR --
#   uww_plays.csv        UW-Whitewater's own tagged offensive possessions, every game this season
#   opponent_plays.csv   the UPCOMING opponent's tagged offensive possessions from their prior games
# Both are the video-tagging tool's clip export (one row per possession: Title, Result, Date, Pd., Clock,
# Player, Team, Synergy String, ...). The play call lives in "Title", typed as shorthand with where on the
# floor it was run ("OK State- DHO RS- Pat Miller", "41- BS LS- Reject", "Blob-Box-Curl"), so every title is
# DECODED below into situation / set / actions / location, and the raw title is always kept beside it.
#
# JOIN. Each clip is matched to one play-by-play event of the team on offense, scored in this order:
#   1. same game date + period, and the clip's Synergy String equals the event's video_description
#      (the _video.mhtml export carries the identical string, so this is an exact fingerprint)
#   2. same player, clock within _PL_CLOCK_TOL seconds, and an event type the clip's Result allows
#   3. clock within 3 seconds and a compatible event type, when the player name is spelled differently
# One event takes at most one clip. Unmatched clips are NOT dropped: they stay in uww_play_calls.csv with
# matched_event=False, so the play-call breakdowns still count them -- only their pbp-derived points are
# replaced by the points the Result tag implies.
#
# POINTS. A matched clip scores what the play-by-play says the offense scored at that clock stamp (made
# shots plus free throws, so and-ones and trips to the line count). An unmatched clip falls back to its
# Result tag, and a foul with no play-by-play behind it is left unknown rather than guessed.
#
# This supersedes the old "*_plays_*.csv" season log path in the recap cell above (that glob is removed).

_PL_UWW_FILE = os.path.join(INPUT_DIR, "uww_plays.csv")
_PL_OPP_FILE = os.path.join(INPUT_DIR, "opponent_plays.csv")
_PL_CLOCK_TOL = 12          # seconds; clip clocks are typed at the moment of the result, give or take a stoppage
_PL_UWW = "UW-Whitewater"
_PL_EVENT_COLS = ["play_call", "play_series", "play_situation", "play_actions", "primary_action",
                  "play_location", "finish_spot", "play_title", "play_decode_quality",
                  "defense_type", "defense_press", "defense_press_formation", "defense_coverage",
                  "possession_side", "defense_faced", "defense_played", "coverage_faced", "coverage_played"]
_pl_problems = []


# ---- Last season's games keep their film (season switch) ------------------------------------------------------------
# CONFIRMED CHANGE (requested: switch the parser to 2026-27 but "Keep 2025-26 film"). Every run saves this season's
# play-by-play (UWW's games and the upcoming opponent's) in inputs\_film_pbp\<season>\. After the season switch
# (00b_season_switch), the film cells -- play calls, tracking, the Play review / Film Tagging batches -- run on this
# season's play-by-play PLUS last season's saved one, so the clips of last season's games keep matching their play-by-play:
# all of UWW's games (WashU, ...), and an opponent's games whenever that team is the upcoming opponent again (a team that
# isn't up next is "Other" film, the same as within a season). film_pbp_end() (called by the first brief cell and the export) takes last season's
# rows back out, so every season number in the brief and the app is this season's only.
_FILM_SEASON_COL = "_film_season"


def _film_slug(name):
    return re.sub(r"[^a-z0-9]+", "_", str(name or "").lower()).strip("_") or "opponent"


def _film_pbp_save():
    season = globals().get("SEASON_NOW")
    if not season:
        return
    d = os.path.join(INPUT_DIR, "_film_pbp", season)
    try:
        os.makedirs(d, exist_ok=True)
        for df, name in ((globals().get("pbp_events"), "uww"),
                         (globals().get("pbp_events_upcoming"), "opp_" + _film_slug(globals().get("upcoming_opponent_short")))):
            if isinstance(df, pd.DataFrame) and not df.empty:
                df.drop(columns=[_FILM_SEASON_COL], errors="ignore").to_pickle(os.path.join(d, name + ".pkl"))
    except Exception as e:
        print(f"  !! film play-by-play not saved ({type(e).__name__}: {e})", flush=True)


def _film_pbp_begin():
    last = globals().get("LAST_SEASON")
    if not last or globals().get("_film_pbp_active"):
        return
    d = os.path.join(INPUT_DIR, "_film_pbp", last)
    mine = "opp_" + _film_slug(globals().get("upcoming_opponent_short")) + ".pkl"
    added = {}
    # (opponents: only the UPCOMING opponent's own games from last season -- the film cells treat the upcoming opponent's
    # games as "Opponent" and every other team's as "Other", exactly as within a season)
    for var, files in (("pbp_events", ["uww.pkl"]), ("pbp_events_upcoming", [mine])):
        cur = globals().get(var)
        cur = cur if isinstance(cur, pd.DataFrame) else pd.DataFrame()
        parts, seen = [], set(cur["game_date"].dropna().astype(str)) if "game_date" in cur.columns else set()
        for f in files:
            f = f if os.path.isabs(f) else os.path.join(d, f)
            if not os.path.exists(f):
                continue
            try:
                old = pd.read_pickle(f)
            except Exception as e:
                print(f"  !! {os.path.basename(f)} (last season's film play-by-play) not read: {type(e).__name__}: {e}")
                continue
            if "game_date" in old.columns:
                old = old[~old["game_date"].astype(str).isin(seen)]
                seen |= set(old["game_date"].dropna().astype(str))
            if not old.empty:
                parts.append(old)
        if parts:
            old = pd.concat(parts, ignore_index=True).assign(**{_FILM_SEASON_COL: last})
            if cur.empty:
                globals().setdefault("_film_pbp_empty", {})[var] = cur          # put back as it was (film_pbp_end)
                globals()[var] = old
            else:
                globals()[var] = pd.concat([cur.assign(**{_FILM_SEASON_COL: "current"}), old], ignore_index=True)
            added[var] = (old["game_date"].nunique() if "game_date" in old.columns else 0, len(old))
    globals()["_film_pbp_active"] = bool(added)
    if added:
        print(f"  Film: last season's ({last}) play-by-play added for the film cells -- "
              + ", ".join(f"{'UWW' if v == 'pbp_events' else 'opponents'} {g} game(s)" for v, (g, _n) in added.items())
              + ". The brief cells see this season's only.", flush=True)


def film_pbp_end():
    """Take last season's film rows back out of pbp_events / pbp_events_upcoming (the brief and the export are this
    season's only). The rows keep everything the film cells added to them."""
    if not globals().get("_film_pbp_active"):
        return
    for var in ("pbp_events", "pbp_events_upcoming"):
        df = globals().get(var)
        if isinstance(df, pd.DataFrame) and _FILM_SEASON_COL in df.columns:
            keep = df[df[_FILM_SEASON_COL].astype(str) == "current"].drop(columns=[_FILM_SEASON_COL]).reset_index(drop=True)
            globals()[var] = (globals().get("_film_pbp_empty") or {}).get(var, keep) if keep.empty else keep
    globals()["_film_pbp_active"] = False
    globals()["_film_pbp_empty"] = {}


film_pbp_end()                       # (a re-run of this cell starts from this season's rows)
_film_pbp_save()
_film_pbp_begin()

# --- Play-title decoder ------------------------------------------------------------------------------------
# The "Title" column is the tagger's shorthand, typed live and inconsistently:
#   "OK State- DHO RS- Sci Sc- STS -RE"   "Blob-Box-Curl"   "5 out- pass 5 -flair"   "41- BS LS- Reject"
# Structure, when there is one: [situation] - [formation / named set] - [action] - [action] ... - [spot]
# Hyphens are the separator, EXCEPT inside formations ("4-1", "2-1-1") and "Hi-Lo", which are protected first.
# Every clip keeps its raw title next to the decode, and decode_quality says how much to trust it.

_PD_SITUATIONS = [
    (r"\bblob\b", "BLOB"), (r"\bslob\b", "SLOB"),
    # "timepit" is the tagger's own typo/shorthand for "timeout" -- functionally the same situation as ATO
    # (a play run after a stoppage), so it's folded into the same pattern rather than given its own category.
    (r"\bato\b|\btime\s*out\b|\btimepit\b", "ATO"), (r"\bopener\b", "Opener"),
    # NEW (from the coaches' latest tagging): "tran" is by far the most common untagged word in the new
    # opponent_plays.csv (42 clips) -- without this, every one of them silently fell back to the "Half
    # court" default, which is a real miscategorization, not just an unrecognized word.
    (r"\btran(?:s(?:ition)?)?\b", "Transition"),
    # CONFIRMED CHANGE (requested): "BO" (Bad Offense -- no real setup, just a quick shot) is a situation option, like BLOB / ATO.
    # It is NOT filtered out of anything.
    (r"\bbo\b|\bbad\s*offen[cs]e\b", "BO"),
]
# Named sets / formations. kind "formation" is an alignment ("5 Out", "4-1"); kind "set" is a named play
# ("Panther", "OK State") and outranks a formation when naming the call.
_PD_SETS = [
    (r"\b5\s*out\b", "5 Out", "formation"),
    (r"\b4~1\b|\b41\b", "4-1", "formation"),
    (r"\b3~2\b|\b32\b", "3-2", "formation"),
    (r"\b2~3\b|\b23\b", "2-3", "formation"),
    (r"\b2~1~1\b", "2-1-1", "formation"),
    (r"\b33\b", "33", "formation"),
    (r"\bhilo\b", "Hi-Lo", "formation"),
    (r"\bhorns\b", "Horns", "formation"),
    (r"\bdiamond\b", "Diamond", "formation"),
    (r"\bbox\b", "Box", "formation"),
    (r"\bline\b|\blline\b|\bl\b", "Line", "formation"),
    (r"\bstairs\b", "Stairs", "set"),
    (r"\bokstate\b", "OK State", "set"),
    (r"\bpan(?:th|ht)er\b", "Panther", "set"),  # "panhter" is a letter-transposed typo, matched the same way
    (r"\bp4\b", "P4", "set"),                   # one of our own plays (uww_plays.csv)
    (r"\bchaos\b|\bchoas\b", "Chaos", "set"),   # "choas" is a letter-transposed typo of "chaos"
    (r"\bcheetah\b", "Cheetah", "set"),
    (r"\bflop\b", "Flop", "set"),
    (r"\bhighway\b", "Highway", "set"),
    (r"\bpistol\b", "Pistol", "set"),
    (r"\bmonty\b", "Monty", "set"),
    # NEW (data-driven from opponent_plays.csv / uww_plays.csv's latest tagging -- these are the highest-
    # frequency unrecognized words in the new files, in order of how often they showed up):
    (r"\bflow\b", "Flow", "formation"),           # 46 clips -- reads as a base half-court offense, like "5 Out"
    (r"\bchin\b", "Chin", "formation"),            # 34 clips (incl. "chin,")
    (r"\btwins?\b", "Twins", "set"),               # 7 clips -- CONFIRMED CHANGE (requested: "Twins" is a PLAY CALL, formation "No Formation")
    (r"\bsnap\b", "Snap", "set"),                  # 7 clips
    (r"\bblack\b", "Black", "set"),                # 5 clips -- a color-coded call
    (r"\bbulldog\b", "Bulldog", "set"),            # 3 clips
    (r"\bpinch\b", "Pinch", "set"),                # ~7 clips across variants ("pinch set", "pinch-over-zoom")
    (r"\bblocker[\s-]*mover\b", "Blocker-Mover", "set"),  # 6 clips
]
# Actions. rank 1 = a named/signature action that identifies the play; 2 = a screen or handoff action;
# 3 = connective movement (pass, swing, follow) that describes HOW the ball got there, not what the play is.
_PD_ACTIONS = [
    (r"\bpat\s*miller\b", "Pat Miller", 1), (r"\bgren(?:ade|dae)\b", "Grenade", 1),
    (r"\bhammer\b", "Hammer", 1), (r"\bzoom\b", "Zoom", 1), (r"\bt?twirl\b", "Twirl", 1),
    (r"\bbreddy\b", "Breddy", 1), (r"\bricky\b|\bric\b", "Ricky", 1), (r"\bivo\b", "IVO", 1),
    (r"\bspain\b", "Spain", 1), (r"\bmotion\b", "Motion", 1), (r"\blob\b", "Lob", 1), (r"\brip\b", "Rip", 1),
    (r"\bxai?vi?er\s*screen\b", "Xavier Screen", 1), (r"\bshoulder\s*screen\b", "Shoulder Screen", 1),
    (r"\bguards?\s*cross\b", "Guards Cross", 1),  # NEW -- 20 clips in opponent_plays.csv
    (r"\bucla\b", "UCLA", 1),                     # NEW -- "UCLA screen"/"UCLA cut", 3 clips
    (r"\bbig\s*on\s*big\b", "Big-on-Big", 1), (r"\bexh?ac?h?n?g?e?\b|\bexchange\b", "Exchange", 2),
    (r"\bdho\b|\bdh\b|\bhandoff\b|\bhand\s*off\b", "DHO", 2),
    (r"\bbs\s*scree?n?\b|\bball\s*screens?\b|\bbs\b", "Ball Screen", 2),
    (r"\bdown\s*screens?\b|\bds\b", "Down Screen", 2), (r"\bup\s*screen\b", "Up Screen", 2),
    (r"\bstagger\b", "Stagger", 2), (r"\bsts\b", "Screen the Screener", 2),
    # "double" is used for either a double screen or a stagger screen depending on the tagger -- kept as one
    # label rather than guessing which, since the coaches themselves described it as ambiguous.
    (r"\bdouble\b", "Double/Stagger Screen", 2),
    # "ored"/"oreb" mark an offensive rebound on the clip -- a result note, not what generated the shot, so
    # it's rank 3 (won't outrank a real action like Ball Screen or DHO as the primary_action).
    (r"\boreb\b|\bored\b", "Offensive Rebound", 3),
    (r"\bsci(?:ssors)?\b(?:\s*sc\b)?", "Scissors", 2), (r"\b\d\s*screen\s*\d\b", "Screen", 2),
    (r"\bfla(?:i|)re?\b|\bflairs?\b|\bflares?\b", "Flare", 2), (r"\bcurl\b", "Curl", 2),
    (r"\bdd\b", "Double Drag", 2), (r"\breject\b|\brj\b", "Reject", 2), (r"\bslip\b", "Slip", 2),
    (r"\bpop\b", "Pop", 2), (r"\bget\b", "Get", 2), (r"\bgive\b", "Give", 2),
    (r"\biso\b", "ISO", 2), (r"\bpost\b|\bpt\b", "Post Touch", 2), (r"\bclear\b", "Clear", 3),
    (r"\bbc\s*cut\b", "Backcut", 2), (r"\bcut\b", "Cut", 3), (r"\bflash\b", "Flash", 3),
    (r"\bfollow\b", "Follow", 3), (r"\bswing\b", "Swing", 3), (r"\bpass\b", "Pass", 3),
    (r"\bdribble\b|\bpush\s*thru\b", "Dribble Entry", 3), (r"\bstand\b", "Stand", 3),
]
_PD_LOCATIONS = [
    (r"\blw\b", "Left Wing"), (r"\brw\b", "Right Wing"), (r"\blc\b", "Left Corner"), (r"\brc\b", "Right Corner"),
    (r"\bls\b|\bleft\s*side\b|\bleft\b", "Left Side"), (r"\brs\b|\bright\s*side\b|\bright\b", "Right Side"),
    (r"\blb\b", "Left Block"), (r"\brb\b", "Right Block"), (r"\ble\b", "Left Elbow"), (r"\bre\b", "Right Elbow"),
    (r"\btop(?:\s*key)?\b", "Top"), (r"\bother\s*side\b", "Opposite Side"), (r"\bwing\b", "Wing"),
]
_PD_REVIEW = r"\brewatch\b|\btbd\b|\bmess\s*up\b|\?"
_PD_IGNORE = r"\bset\b|\bhalf\b|\bplay\b|\bgl\b|\bout\b|\baround\b"

# --- Defense-tag decoder (NEW: coaches' updated Title logic) ------------------------------------------------
# Titles now also carry the DEFENSE this team's offense faced on the clip -- e.g.
#   "5 OUT- PASS- DS- CURL: M2M SOFT HEDGE"   "UWW M2M D- BLOB"   "FLOW: M2M PRESS- SWITCH"
#   "5 OUT: M2M-SWITCH"   "OVER-CHEETAH: M2M D- DROP"   "Flow: M2M: Deny"
# In uww_plays.csv that's the OPPONENT's defense while UWW ran the play; in opponent_plays.csv it's the
# defense the upcoming opponent faced in their own prior game. Extracted as its own set of fields and
# blanked out of the working text before the offense decoder below runs, so "m2m", "press", "switch" etc.
# never show up as unrecognized leftover text (which used to knock otherwise-clean titles down to Partial).
_PD_PRESS_FORMATIONS = [
    (r"\b1\s*-\s*2\s*-\s*1\s*-\s*1\b", "1-2-1-1 Press"),
    (r"\b1\s*-\s*2\s*-\s*2\b", "1-2-2 Press"),
    # Fixed-width look-around so a stray "2-1-2?" (an unrelated, already-flagged-for-review guess) doesn't
    # get misread as a "1-2" press just because "1-2" appears as a substring of a longer digit run.
    (r"(?<!\d-)\b1\s*-\s*2\b(?!-\d)", "1-2 Press"),
]
# Checked in order: a named coverage before the bare word it's built from ("soft hedge" before "hedge").
_PD_COVERAGE = [
    (r"\bsoft\s*hedge\b", "Soft Hedge"), (r"\bflat\s*-?\s*hedge\b", "Flat Hedge"),
    (r"\bhigh\s*-?\s*hedge\b", "High Hedge"),   # requested coverage
    (r"\bhedge\b", "Hedge"),
    (r"\bswitch\b", "Switch"),
    (r"\bice\b", "Ice"), (r"\bdrop\b", "Drop"), (r"\bdeny\b", "Deny"), (r"\bjam\b", "Jam"),
    # NEW, data-driven from the latest tagging:
    (r"\bshow\b", "Show"),      # 13 clips, usually "show and get back/recover" -- a real coverage, not hedge
    (r"\bunder\b", "Under"),    # 6 clips -- go under the screen
    (r"\bfight\b", "Fight"),    # 6 clips -- fight over the screen, distinct from a switch or a hedge
    (r"\btoken\b", "Token"),    # 11 clips (incl. "token,")
    (r"\bblitz\b", "Blitz"),    # 2 clips -- aggressive double-team on the ball screen
]
_PD_PRESS_WORD = r"\bpress\b|\bpres\b|\bprss\b|\bpresss\b"
# Pure marker noise that only ever rides along with a defense tag ("UWW M2M D", "5 OUT- M2M D") -- the
# team-name prefix and a bare trailing "D" (for "Defense") add nothing once defense_type is captured.
# "uwsp"/"uswp" (79 clips combined, incl. the "uwsp," variant): NOT a third party -- this is UW-Stevens
# Point's OWN marker for themselves, the same role "uww" plays in our own file (the upcoming opponent as of
# Jan 7 is Stevens Point, and this is how their tagger writes their own team name next to the defense they
# were in). It names who was on defense, which the Team/opponent columns already carry, so it adds nothing
# once defense_type is captured. A future scouted team's own tagging will very likely use its own
# abbreviation the same way -- add it here when it shows up as unrecognized leftover text.
_PD_DEFENSE_NOISE = r"\buww\b|\buwsp\b|\buswp\b|\bd\b"


def decode_defense_tag(title):
    """Pull the opponent-defense fields out of a raw Title: defense_type (Man-to-Man / N-N Zone / Zone),
    defense_press (bool), defense_press_formation (named press alignment, if stated), and defense_coverage
    (ball-screen/on-ball call: Switch, Hedge, Soft Hedge, Ice, Drop, Deny, Jam -- pipe-joined if more than
    one is tagged). Returns (fields dict, remaining text with every matched token blanked to a space) so the
    caller can run the ordinary offense decode on what's left."""
    t = " " + re.sub(r"\s+", " ", str(title or "")).lower().strip() + " "
    out = {"defense_type": None, "defense_press": False, "defense_press_formation": None, "defense_coverage": ""}

    # Zone subtype ("2-3 zone", "3-2 zone", "1-3-1 zone") before the bare word, else Man-to-Man.
    zm = re.search(r"\b(\d)\s*-\s*(\d)(?:\s*-\s*(\d))?\s*zone\b", t)
    if zm:
        out["defense_type"] = "-".join(g for g in zm.groups() if g) + " Zone"
        t = t[:zm.start()] + " " * (zm.end() - zm.start()) + t[zm.end():]
    elif re.search(r"\bzone\b", t):
        out["defense_type"] = "Zone"
        t = re.sub(r"\bzone\b", " ", t)
    # "mwm" and a bare "m2" are typos/truncations of "m2m" seen repeatedly in the latest tagging (4 and 6
    # clips) -- same meaning, just fat-fingered.
    if re.search(r"\bm2m\b|\bmwm\b|\bm2\b", t):
        out["defense_type"] = out["defense_type"] or "Man-to-Man"
        t = re.sub(r"\bm2m\b|\bmwm\b|\bm2\b", " ", t)

    for pat, name in _PD_PRESS_FORMATIONS:
        pm = re.search(pat, t)
        if pm:
            out["defense_press"], out["defense_press_formation"] = True, name
            t = t[:pm.start()] + " " * (pm.end() - pm.start()) + t[pm.end():]
            break
    if re.search(_PD_PRESS_WORD, t):
        out["defense_press"] = True
        t = re.sub(_PD_PRESS_WORD, " ", t)

    coverage = []
    for pat, name in _PD_COVERAGE:
        if re.search(pat, t):
            coverage.append(name)
            t = re.sub(pat, " ", t)
    out["defense_coverage"] = " | ".join(dict.fromkeys(coverage))

    if out["defense_type"] or out["defense_press"] or coverage:
        t = re.sub(_PD_DEFENSE_NOISE, " ", t)
    # The colon/semicolon (and an occasional "+" joining two coverages, e.g. "Drop+Press") are the new
    # tagging convention's own delimiter between offense and defense -- strip them here rather than let
    # them fall through to the offense decoder as unrecognized punctuation (which used to knock an
    # otherwise-clean title down to "Partial" on every single title that used the new format).
    t = re.sub(r"[:;+]", " ", t)
    return out, re.sub(r"\s+", " ", t).strip()


def _pd_prep(title):
    t = " " + str(title or "").lower().strip() + " "
    # Only real alignments are protected -- "33- 5 BS" is a set name, a separator, then the five man.
    t = re.sub(r"(?<!\d)([1-3])\s*-\s*([1-3])\s*-\s*([1-3])(?!\d)", r"\1~\2~\3", t)
    t = re.sub(r"(?<!\d)(4\s*-\s*1|3\s*-\s*2|2\s*-\s*3|1\s*-\s*4)(?!\d)",
               lambda m: re.sub(r"\s*-\s*", "~", m.group(1)), t)
    t = re.sub(r"\bhi\s*-?\s*lo(?:w)?\b", "hilo", t)
    t = re.sub(r"\bok\s*st(?:ate)?\b", "okstate", t)
    t = re.sub(r"\b5\s*out\b", "5 out", t)
    t = re.sub(r"\bbig\s+sci\b", "sci", t)
    return t


def _decode_play_title_legacy(title, known_players=()):
    """Decode one Title into structured fields. Never raises; an undecodable title comes back with
    decode_quality "No call" or "Needs review" and its raw text intact."""
    raw = re.sub(r"\s+", " ", str(title or "")).strip()
    out = {"play_title": raw, "play_call": None, "play_series": None, "play_situation": "Half court",
           "play_formation": None, "play_set": None, "play_actions": "", "primary_action": None,
           "play_location": None, "finish_spot": None, "featured_player": None, "decode_quality": "Clean",
           "decode_note": "", "defense_type": None, "defense_press": False, "defense_press_formation": None,
           "defense_coverage": ""}
    if not raw:
        out.update(decode_quality="No call", decode_note="blank title")
        return out
    low = raw.lower()
    # A title that is only a player's name is the tagger marking who, not what.
    players = {str(p).lower(): str(p) for p in known_players if str(p).strip()}
    if low.strip(" -") in players:
        out.update(decode_quality="No call", featured_player=players[low.strip(" -")],
                   decode_note="title is a player name, not a play")
        return out
    review = bool(re.search(_PD_REVIEW, low))
    # Defense fields come out of the RAW title first (order-independent of where they sit -- before or
    # after a colon, or the whole title), and every matched token is blanked before the offense decoder
    # below ever sees the text, so "m2m", "press", "switch" etc. never land in play_actions or notes.
    defense_fields, defense_stripped = decode_defense_tag(raw)
    out.update(defense_fields)
    prepped = _pd_prep(defense_stripped)
    segments = [s.strip() for s in prepped.split("-") if s.strip()]

    situations, formations, sets, actions, locations, notes = [], [], [], [], [], []
    for seg in segments:
        rest = " " + seg + " "
        found = []  # (position, kind, value, extra)
        for pat, name in _PD_SITUATIONS:
            for m in re.finditer(pat, rest):
                found.append((m.start(), "situation", name, None)); rest = rest[:m.start()] + " " * (m.end() - m.start()) + rest[m.end():]
        for pat, name, kind in _PD_SETS:
            for m in re.finditer(pat, rest):
                found.append((m.start(), kind, name, None)); rest = rest[:m.start()] + " " * (m.end() - m.start()) + rest[m.end():]
        for pat, name, rank in _PD_ACTIONS:
            for m in re.finditer(pat, rest):
                found.append((m.start(), "action", name, rank)); rest = rest[:m.start()] + " " * (m.end() - m.start()) + rest[m.end():]
        for pat, name in _PD_LOCATIONS:
            for m in re.finditer(pat, rest):
                found.append((m.start(), "location", name, None)); rest = rest[:m.start()] + " " * (m.end() - m.start()) + rest[m.end():]
        # A trailing "3" after a spot is the finish ("LW 3" = left-wing three).
        three = re.search(r"\b3\b", rest)
        if three:
            found.append((three.start(), "three", "3", None)); rest = rest[:three.start()] + " " + rest[three.end():]
        rest = re.sub(_PD_REVIEW + "|" + _PD_IGNORE, " ", rest)
        # The five/four man referenced inside an action ("pass 5", "5 BS", "DHO 4") -- kept as context only.
        rest = re.sub(r"\b[1-5]\b", " ", rest)
        leftover = rest.strip()
        if leftover:
            # Anything left is either a player's name ("Madson", "PT BROCK") or shorthand we don't know.
            hit = next((players[p] for p in players
                        if any(w and re.search(r"\b" + re.escape(w) + r"\b", leftover) for w in p.split())), None)
            if hit:
                out["featured_player"] = out["featured_player"] or hit
            else:
                notes.append(leftover)
        seg_kinds = {f[1] for f in found}
        is_last = seg is segments[-1]
        if is_last and seg_kinds and seg_kinds <= {"location", "three"} and not leftover:
            spots = [f[2] for f in sorted(found, key=lambda f: f[0]) if f[1] == "location"]
            if spots:
                out["finish_spot"] = spots[-1]
        for _, kind, value, extra in sorted(found, key=lambda f: f[0]):
            if kind == "situation":
                situations.append(value)
            elif kind == "formation":
                formations.append(value)
            elif kind == "set":
                sets.append(value)
            elif kind == "action":
                actions.append((value, extra))
            elif kind == "location":
                locations.append(value)
            elif kind == "three" and locations:
                out["finish_spot"] = f"{locations[-1]} 3"
            elif kind == "three":
                out["finish_spot"] = "3"

    dedupe = lambda xs: list(dict.fromkeys(xs))  # noqa: E731
    situations, formations, sets = dedupe(situations), dedupe(formations), dedupe(sets)
    oob = next((s for s in situations if s in ("BLOB", "SLOB")), None)
    if "BO" in situations:
        out["play_situation"] = "BO"                  # bad offense wins over every other situation word
    elif oob:
        out["play_situation"] = oob + (" (ATO)" if "ATO" in situations else "")
    elif "ATO" in situations:
        out["play_situation"] = "ATO"
    elif "Opener" in situations:
        out["play_situation"] = "Opening set"
    elif "Transition" in situations:
        out["play_situation"] = "Transition"
    # "Line" and "Box" only mean a formation under an inbounds play; elsewhere "L" is noise.
    if not oob:
        formations = [f for f in formations if f not in ("Line", "Box")]
    out["play_formation"] = formations[0] if formations else None
    out["play_set"] = sets[0] if sets else None
    out["play_actions"] = " | ".join(dedupe(a for a, _ in actions))
    ranked = sorted(((r, i, a) for i, (a, r) in enumerate(actions)), key=lambda x: (x[0], x[1]))
    out["primary_action"] = ranked[0][2] if ranked and ranked[0][0] <= 2 else (ranked[0][2] if ranked else None)
    out["play_location"] = locations[0] if locations else None

    # Name the call: [OOB] + (named set, else formation) + primary action when it adds something.
    base = out["play_set"] or out["play_formation"]
    parts = []
    if oob:
        parts.append(oob)
    if base:
        parts.append(base)
    if out["primary_action"] and out["primary_action"] != base and (not base or ranked[0][0] <= 2):
        # A named set carries its own identity ("Panther"); only add an action to it when it's a signature one.
        if not (out["play_set"] and ranked[0][0] > 1):
            parts.append(out["primary_action"])
    out["play_call"] = " ".join(parts) if parts else None
    out["play_series"] = (oob if oob else None) or out["play_set"] or out["play_formation"] or (
        "Motion / no set" if actions else None)

    if out["play_call"] is None:
        if out["play_situation"] == "Transition":
            # requested: a purely transition possession has no set call (was "Transition (unspecified)")
            out["decode_quality"] = "No call"
            out["decode_note"] = "transition: no set call"
        elif situations:
            out["play_call"] = f"{out['play_situation']} (unspecified)"
            out["play_series"] = out["play_situation"].replace(" (ATO)", "")
            out["decode_quality"] = "Partial"
        else:
            out["decode_quality"] = "No call"
    if notes:
        out["decode_note"] = "unrecognized: " + ", ".join(notes)
        if out["decode_quality"] == "Clean":
            out["decode_quality"] = "Partial"
    if review:
        out["decode_quality"] = "Needs review"
        out["decode_note"] = ("tagger flagged it (rewatch/TBD/?/mess up)" + ("; " + out["decode_note"] if out["decode_note"] else ""))
    return out


# --- Structured tag decoder (NEW: coaches' structured Title format, Sept 2026) ------------------------------
# CONFIRMED CHANGE (requested): coaches now tag every clip in ONE fixed shape instead of free shorthand:
#     <Offensive formation>-<Play call>(<offensive detail>, <detail>, ...): [<Press>] <Defensive formation> (<defensive detail>, ...)
#     e.g.  "5 out-Motion(pass 5,ds,reject,bs): m2m (5tl,12drop)"
# Every piece now has a fixed SLOT, so it is read by position rather than guessed by keyword:
#   * text before the FIRST ":" is offense, after it is defense (legacy titles used ":" and "-" loosely --
#     that looseness is exactly why the old keyword decoder kept landing things in the wrong column)
#   * offense: the last "-" before "(" splits formation from play call; the parentheses hold the ordered
#     offensive details. No play call -> "Motion" (staff default). No formation -> left blank, not guessed.
#   * defense: optional press word/formation, then the defensive formation, then parentheses holding
#     "<defender jersey #><coverage code>" details ("5tl" = defender #5 top-locked the down screen,
#     "12drop" = defender #12 dropped on the ball screen). Press goes before a dash: ": 122 - m2m" = 1-2-2
#     press back to man. No press -> "None" (staff default). Defense-only possessions are just ": m2m" / "m2m".
#   * each defensive detail is paired to the offensive SCREEN it answers (down-screen codes to ds, ball-screen
#     codes to bs, then by order) and exported as coverage_detail, so "how do they guard the down screen" is
#     one filter instead of a text search.
# Detection: a title is read this way only if it has "(" ... ")" AND a ":" -- every legacy title in
# uww_plays.csv fails that test (the one legacy title with parens, "FLOW (ZOOM) - M2M D", has no colon), so
# the old keyword decoder still handles last season's clips unchanged and nothing already exported moves.
# Anything the structured reader doesn't recognize is NOT dropped: it's listed in decode_note as a tag error
# and the clip is marked Partial, so the app's existing "clips needing attention" table becomes the coaches'
# tag-fix list.

# Coverage codes that answer a DOWN SCREEN / off-ball screen vs a BALL SCREEN. Codes in both (switch) pair by
# order. Confidence "Inferred" = my reading of the shorthand; confirm with staff and flip to "Standard".
# CONFIRMED CHANGE (coach answers, parser_check_WOS_at_WWW_1-3-26.xlsx): over and top lock are used on BALL screens too
# (so they pair with either kind); stay = the ball handler REJECTS the screen and the defender stays with him;
# switch2nd = stayed on the first screen, switched the second; show&GB = show (soft or hard hedge) then get back to the
# screener. rj and token are PRESSES, never coverages (handled by the press reader).
_PT_OFFBALL_COVERAGE = {
    "trail": ("Trail", "Standard"), "chase": ("Trail", "Standard"), "cheat": ("Cheat", "Standard"),
    "thru": ("Through", "Standard"), "through": ("Through", "Standard"),
    "bump": ("Bump", "Standard"), "front": ("Front", "Standard"),
}
_PT_BALL_COVERAGE = {
    "drop": ("Drop", "Standard"), "hedge": ("Hedge", "Standard"), "softhedge": ("Soft Hedge", "Standard"),
    "flathedge": ("Flat Hedge", "Standard"),     # requested coverage ("flat hedge" / "flat-hedge" / "12flathedge")
    "highhedge": ("High Hedge", "Standard"),     # requested coverage ("high hedge" / "high-hedge" / "12highhedge")
    "sh": ("Soft Hedge", "Inferred"), "show": ("Show", "Standard"), "ice": ("Ice", "Standard"),
    "blue": ("Ice", "Inferred"), "blitz": ("Blitz", "Standard"), "trap": ("Blitz", "Standard"),
    "under": ("Under", "Standard"), "fight": ("Fight", "Standard"),
    "jam": ("Jam", "Inferred"), "weak": ("Weak", "Inferred"),
    "stay": ("Stay (reject)", "Standard"), "switch2nd": ("Stay, then Switch 2nd", "Standard"),
    "show&gb": ("Show & Get Back", "Standard"), "showgb": ("Show & Get Back", "Standard"),
    "show&getback": ("Show & Get Back", "Standard"),
}
_PT_EITHER_COVERAGE = {"switch": ("Switch", "Standard"), "sw": ("Switch", "Inferred"), "siwtch": ("Switch", "Standard"),
                       "swtich": ("Switch", "Standard"), "over": ("Over", "Standard"),
                       "tl": ("Top Lock", "Standard"), "toplock": ("Top Lock", "Standard"), "lock": ("Top Lock", "Inferred"),
                       "deny": ("Deny", "Standard"),
                       "none": ("No coverage / lost", "Inferred"), "late": ("Late", "Inferred")}
# Offensive actions that are SCREENS a defender can "cover" -- only these get paired to a defensive detail.
_PT_OFFBALL_SCREENS = {"Down Screen", "Up Screen", "Flare", "Stagger", "Double/Stagger Screen",
                       "Screen the Screener", "UCLA", "Screen", "Pin Down", "Back Screen", "Cross Screen", "Swing Screen"}
_PT_BALL_SCREENS = {"Ball Screen", "DHO", "Double Drag", "Get", "High Ball Screen", "Ricky (rescreen)", "Zoom",
                    "Double Ball Screen"}
# New structured-tag vocabulary not in the legacy _PD_ACTIONS list (checked first, exact token match).
_PT_EXTRA_ACTIONS = {"pd": ("Pin Down", 2), "pin down": ("Pin Down", 2), "bks": ("Back Screen", 2),
                     "back screen": ("Back Screen", 2), "cs": ("Cross Screen", 2), "cross screen": ("Cross Screen", 2),
                     "roll": ("Roll", 3), "short roll": ("Short Roll", 3), "ghost": ("Ghost", 2),
                     "straight cut": ("Straight Cut", 2),   # requested (Synergy-tagged UWW game)
                     "drive": ("Drive", 3), "kick": ("Kick Out", 3), "shot": ("Shot", 3),
                     # coach definitions (parser_check_WOS_at_WWW_1-3-26.xlsx)
                     "hi bs": ("High Ball Screen", 1), "high bs": ("High Ball Screen", 1), "hibs": ("High Ball Screen", 1),
                     "high ball screen": ("High Ball Screen", 1), "double bs": ("Double Ball Screen", 1),
                     "swing": ("Swing (pass across)", 3), "swing screen": ("Swing Screen", 2),
                     "ricky": ("Ricky (rescreen)", 1), "zoom": ("Zoom", 1),
                     "doubleclear": ("Double Clear", 3), "double clear": ("Double Clear", 3),
                     "slip": ("Slip", 3), "dd": ("Dribble Drive", 3), "dribble drive": ("Dribble Drive", 3),
                     "cornercut": ("Corner Cut", 3), "cutcorner": ("Corner Cut", 3), "cut corner": ("Corner Cut", 3), "corner cut": ("Corner Cut", 3),
                     "flash": ("Flash", 3), "pop": ("Pop", 3), "iso": ("Iso", 3),
                     "doublecut": ("Double Cut", 3), "double cut": ("Double Cut", 3),
                     "p-wing": ("Pass to Wing", 3), "pass wing": ("Pass to Wing", 3),
                     "pass corner": ("Pass to Corner", 3), "reject": ("Reject", 3), "cut": ("Cut", 3), "pass": ("Pass", 3)}
# Named plays typed INSIDE the offense parentheses ("5 out(Over)" = the 5-out set called Over).
_PT_PLAYS_IN_DETAILS = {"over": "Over"}
# Press type inside press( ): coaches -- presses are man presses and always fall back into man.
_PT_PRESS_CODES = {"rj": "Run & Jump", "r&j": "Run & Jump", "runandjump": "Run & Jump", "12": "1-2-2 Press",
                   "122": "1-2-2 Press", "1-2-2": "1-2-2 Press", "token": "Token Press", "m2m": "Full-court M2M Press",
                   "man": "Full-court M2M Press", "221": "2-2-1 Press", "1211": "1-2-1-1 Press"}
# Press slot (before " - " in the defense half, per staff: "1-2-2 press back to man" is coded ": 122 - m2m").
# Bare digit strings are press alignments here: "122" -> 1-2-2 Press, "1211" -> 1-2-1-1, "221" -> 2-2-1.
_PT_PRESS_DIGITS = r"^\s*([1-4])-?([1-4])-?([1-4])?-?([1-4])?\s*(?:press)?\s*$"
# Offensive plays that are CALLS, not formations, even when typed alone ("Flow(ds,bs): m2m ()").
_PT_PLAY_CALL_NAMES = {"flow": "Flow", "motion": "Motion"}
_PT_PRESS_TYPES = [(r"\br\s*\+\s*j\b|\brun\s*(?:and|&|\+)\s*jump\b", "Run & Jump"),
                   (r"\b1\s*-\s*2\s*-\s*1\s*-\s*1\b", "1-2-1-1 Press"), (r"\b1\s*-\s*2\s*-\s*2\b", "1-2-2 Press"),
                   (r"\b2\s*-\s*2\s*-\s*1\b", "2-2-1 Press"), (r"\b1\s*-\s*2\b", "1-2 Press"),
                   (r"\bm2m\s*press\b|\bfull\s*court\b", "Full-court M2M Press"), (_PD_PRESS_WORD, "Press")]
_PT_DEF_FORMATIONS = [(r"\bm2m\b|\bman\b|\bmwm\b", "Man-to-Man"), (r"\b(\d)\s*-\s*(\d)(?:\s*-\s*(\d))?\s*zone\b", None),
                      (r"\b(\d)\s*-\s*(\d)(?:\s*-\s*(\d))?\b", None), (r"\bbox\s*(?:and|&|\+)\s*1\b|\bbox\s*1\b", "Box-and-1"),
                      (r"\btriangle\s*(?:and|&|\+)\s*2\b", "Triangle-and-2"), (r"\bmatch\s*up\b|\bmatchup\b", "Match-up Zone"),
                      (r"\bzone\b", "Zone")]


def _pt_normalize(title):
    """Forgive the coding slips the coaches named (parser_check_WOS_at_WWW_1-3-26.xlsx) before decoding:
    '::press(rj)' / ':;press(rj)' -> ':press(rj)'; '5out(ds)::m2m' -> one colon; '2NDH-' dropped (the half is known);
    'blob(line)-m2m' -> 'blob(line):m2m'; 'm2m D' -> 'm2m'; 'm2m(rj)' -> 'press(rj)' (rj is always the press);
    'double bs:(under)' -> 'double bs:m2m(under)'."""
    t = str(title or "")
    t = t.replace(";", ":")
    t = re.sub(r"^\s*:+\s*", ":", t)
    t = re.sub(r":\s*:+", ":", t)
    t = re.sub(r"^\s*2ndh\s*-\s*", "", t, flags=re.I)
    if ":" not in t:
        t = re.sub(r"\)\s*-\s*(?=(?:m2m|man|press|zone)\b)", "):", t, flags=re.I)
    t = re.sub(r"\b(m2m)\s+d\b", r"\1", t, flags=re.I)
    t = re.sub(r"\bpres{1,3}\s*\(", "press(", t, flags=re.I)       # 'presss(rj)', 'pres(rj)'
    t = re.sub(r"\bprss\s*\(", "press(", t, flags=re.I)
    t = re.sub(r"\bm2m\s*\(\s*(rj)\s*\)", r"press(\1)", t, flags=re.I)
    t = re.sub(r":\s*\(", ":m2m(", t)
    # CONFIRMED CHANGE (requested: UWW games tagged in Synergy -- "Motion Zoom" should be Play Call "Motion" + Action "Zoom";
    # "Motion-Ds-Straight Cut Ghost" should be No Formation, Play Call "Motion", Actions "Down Screen", "Straight Cut",
    # "Ghost"). A title that STARTS with a play-call word (motion / flow) followed by "-" pieces has no formation: every
    # piece after it is an action -> "motion-ds-straight cut-ghost: m2m" is read as "Motion(ds, straight cut, ghost): m2m".
    if ":" in t:
        _off, _def = t.split(":", 1)
        _m = re.match(r"^\s*([^()\-]+?)\s*-\s*([^()]+?)\s*$", _off)
        # CONFIRMED CHANGE (requested: "Snap Ball Screen" -> Play Call "Snap" + Action "Ball Screen", same with "Twins Ball
        # Screen", both "No Formation"): the same for any named SET in that first piece ("snap 30-bs", "twins left-bs") --
        # the call is the set's name, the qualifier after it ("30", "left") is dropped.
        _first = _m.group(1).strip().lower() if _m else ""
        _call = _PT_PLAY_CALL_NAMES.get(_first)
        if _m and _call is None:
            _call = next((nm for pat, nm, kind in _PD_SETS if kind == "set" and re.fullmatch(
                r"\s*(?:" + pat + r")(?:\s+(?:\d+|left|right|l|r))?\s*", _pd_prep(_first))), None)
        if _m and _call and _m.group(2).strip(" -"):
            _acts = [x.strip() for x in re.split(r"\s*-\s*", _m.group(2)) if x.strip()]
            # (a named set only when every piece is a known action -- a legacy title like "TWINS- BS RS: M2M D- SWITCH"
            # keeps the legacy reader, which understands it)
            if _first in _PT_PLAY_CALL_NAMES or all(_pt_action(x)[0] for x in _acts):
                t = _call + "(" + ", ".join(_acts) + "):" + _def
    return t


def _pt_tokens(txt):
    """Details inside ( ) -> tokens. Commas are the standard; the coaches often used dashes the same way
    ('over-swing-ricky', 'over-switch'), so both separate -- except inside a digit alignment ('1-2-2') and 'p-wing'."""
    t = re.sub(r"\bp-wing\b", "p~wing", str(txt or ""), flags=re.I)
    t = re.sub(r"(?<=\d)-(?=\d)", "~", t)
    return [x.replace("~", "-").strip() for x in re.split(r"[,\-]", t) if x.strip()]


def _pt_player_detail(tok):
    """'denymadz' / 'deny 15' / 'double madz' -> 'Denied madz' / 'Double-teamed #15' (a player, not a screen)."""
    m = re.match(r"^(deny|double)\s*(?:team(?:ed)?)?\s*#?\s*(.*)$", tok.strip(), re.I)
    who = m.group(2).strip() if m else tok
    who = f"#{who}" if re.fullmatch(r"\d{1,2}", who) else who
    return ("Denied " if m and m.group(1).lower() == "deny" else "Double-teamed ") + who


def is_structured_title(title):
    """Clearly the new shape: parentheses AND a colon (offense : defense)."""
    t = str(title or "")
    return ":" in t and "(" in t and ")" in t


def _pt_parse_defense(def_txt):
    """Defense half of a structured tag -> (fields, detail text, errors).
    Shape: [<press> -] <defensive formation> [(<details>)]   e.g. "122 - m2m (5tl)", "m2m (12drop)", "- 23"."""
    errors = []
    # CONFIRMED CHANGE (coach answers): 'press(<type>)' -- what's in the parentheses is the PRESS TYPE (rj = Run & Jump,
    # 12 = 1-2-2, token, m2m = man press) and a press always falls back into man; a SECOND parenthesis is the ball-screen
    # coverage ('press(rj)(switch)', 'press(12)((switch))'), a third can deny / double a player ('(denymadz)').
    press_code = None
    m = re.search(r"\bpress\s*\(([^()]*)\)", def_txt, re.I)
    if m:
        press_code = m.group(1).strip().lower()
        def_txt = def_txt[:m.start()] + " press " + def_txt[m.end():]
    def_txt = re.sub(r"\(\s*\(", "(", def_txt)
    def_txt = re.sub(r"\)\s*\)", ")", def_txt)
    groups = re.findall(r"\(([^()]*)\)", def_txt)
    if len(groups) > 1:
        def_txt = re.sub(r"\([^()]*\)", " ", def_txt) + " (" + ", ".join(groups) + ")"
    dhead, ddetails, ok = _pt_split_paren(def_txt)
    if not ok:
        errors.append("defense parentheses unbalanced")
    d = re.sub(_PD_DEFENSE_NOISE, " ", " " + dhead.lower() + " ")
    # Protect digit alignments ("2-3 zone", "1-2-2") before splitting press from defense on the dash.
    # Only a TIGHT dash is part of an alignment ("2-3", "1-2-2"); a spaced dash is the press separator, so
    # "1211 - 23" is press 1-2-1-1 back to a 2-3 zone.
    prot = re.sub(r"(?<=\d)-(?=\d)", "~", d)
    segs = [x.replace("~", "-").strip() for x in prot.split("-")]
    if len(segs) >= 2:
        press_txt, form_txt = segs[0], " ".join(x for x in segs[1:] if x)
    else:
        press_txt, form_txt = "", segs[0]
    press = None
    if press_txt:
        m = re.match(_PT_PRESS_DIGITS, press_txt)
        if m:
            press = "-".join(g for g in m.groups() if g) + " Press"
        else:
            press = next((name for pat, name in _PT_PRESS_TYPES if re.search(pat, press_txt)), None)
            if press is None:
                errors.append(f"unknown press '{press_txt}'")
                press = press_txt.upper()
    else:
        # No " - " slot: a press word can still ride inside ("m2m press", "r+j m2m").
        for pat, name in _PT_PRESS_TYPES:
            m = re.search(pat, form_txt)
            if m:
                press = name
                form_txt = (form_txt[:m.start()] + " " + form_txt[m.end():]).strip()
                break
    form_txt = re.sub(_PD_PRESS_WORD, " ", form_txt).strip()
    dform = None
    m = re.fullmatch(r"([1-4])-?([1-4])(?:-?([1-4]))?\s*(?:zone)?", form_txt)
    if m:  # "23" / "2-3" / "2-3 zone" / "131"
        dform = "-".join(g for g in m.groups() if g) + " Zone"
        form_txt = ""
    else:
        for pat, name in _PT_DEF_FORMATIONS:
            m = re.search(pat, form_txt)
            if m:
                dform = name or ("-".join(g for g in m.groups() if g) + " Zone")
                form_txt = (form_txt[:m.start()] + " " + form_txt[m.end():]).strip()
                break
    if form_txt:
        errors.append(f"unrecognized defense text '{form_txt}'")
    if dform is None and not press_code and press is None:
        errors.append("no defensive formation")
    if press_code:
        code_ = re.sub(r"[\s_]", "", press_code)
        if code_ in _PT_PRESS_CODES:
            press = _PT_PRESS_CODES[code_]
        else:
            errors.append(f"unknown press type '{press_code}'")
            press = press or "Press"
    if dform is None and press is not None:
        dform = "Man-to-Man"                        # coaches: presses fall back into man
        errors = [e for e in errors if e != "no defensive formation"]
    fields = {"defense_type": dform, "defense_formation": dform, "defense_press": press is not None,
              "defense_press_formation": press if press not in (None, "Press") else None}
    return fields, ddetails, errors


def _pt_action(token):
    """One offensive detail token -> (canonical action, rank, position number or None)."""
    tok = re.sub(r"\s+", " ", token.lower()).strip()
    pos = None
    m = re.search(r"\b([1-5])\b", tok)
    if m:  # "pass 5" / "5 bs" -- a POSITION (1-5), not a jersey number, on the offense side
        pos = int(m.group(1))
        tok = (tok[:m.start()] + tok[m.end():]).strip()
    if tok in _PT_EXTRA_ACTIONS:
        return (*_PT_EXTRA_ACTIONS[tok], pos)
    for pat, name, rank in _PD_ACTIONS:
        if re.fullmatch(r"\s*(?:" + pat + r")\s*", tok):
            return name, rank, pos
    return None, None, pos


def _pt_coverage(code):
    """'tl' -> ('Top Lock', 'offball', conf); unknown -> (None, None, None)."""
    c = re.sub(r"[\s\-_]", "", code.lower())
    for table, fam in ((_PT_OFFBALL_COVERAGE, "offball"), (_PT_BALL_COVERAGE, "ball"), (_PT_EITHER_COVERAGE, "either")):
        if c in table:
            return table[c][0], fam, table[c][1]
    return None, None, None


def _pt_split_paren(text):
    """'5 out-Motion(pass 5,ds)' -> ('5 out-Motion', 'pass 5,ds', ok). ok=False on unbalanced parens."""
    if text.count("(") != text.count(")") or text.count("(") > 1:
        ok = False
    else:
        ok = True
    m = re.search(r"\(([^()]*)\)", text)
    if not m:
        return text.strip(), "", ok
    return (text[:m.start()] + " " + text[m.end():]).strip(), m.group(1), ok


def decode_structured_title(title, known_players=()):
    """Decode a title written in the structured format. Same output keys as the legacy decoder plus
    tag_format / play_details / defense_formation / defense_details / coverage_detail."""
    raw = re.sub(r"\s+", " ", str(title or "")).strip()
    out = {"play_title": raw, "play_call": None, "play_series": None, "play_situation": "Half court",
           "play_formation": None, "play_set": None, "play_actions": "", "primary_action": None,
           "play_location": None, "finish_spot": None, "featured_player": None, "decode_quality": "Clean",
           "decode_note": "", "defense_type": None, "defense_press": False, "defense_press_formation": None,
           "defense_coverage": "", "tag_format": "Structured", "play_details": "", "defense_formation": None,
           "defense_details": "", "coverage_detail": ""}
    errors = []
    if ":" in raw:
        off_txt, def_txt = raw.split(":", 1)
    else:  # defense-only tag ("m2m", "122 - m2m (5tl)") -- a possession tagged from the defense's side
        off_txt, def_txt = "", raw
    if not off_txt.strip():
        dfields, ddetails, derr = _pt_parse_defense(def_txt)
        out.update(dfields)
        out.update(tag_format="Structured (defense only)", play_situation="Half court", play_set=None,
                   decode_quality="No call", decode_note="defense-only tag")
        if derr:
            out["decode_note"] += "; tag errors: " + "; ".join(derr)
        dd = [t for t in _pt_tokens(ddetails) if not re.match(r"^(deny|double)", t.strip().lower())]
        _pl_d = [_pt_player_detail(t) for t in _pt_tokens(ddetails) if re.match(r"^(deny|double)", t.strip().lower())]
        codes = [re.fullmatch(r"#?\s*(\d{1,2})?\s*([a-z+&0-9 ]+?)", t.lower()) for t in dd]
        names = [(_pt_coverage(m.group(2))[0] or m.group(2), m.group(1)) if m else (t, None) for t, m in zip(dd, codes)]
        _fams = {n: fam for (n, _j), m in zip(names, codes) if m for _x, fam, _c in [_pt_coverage(m.group(2))]}
        out["defense_details"] = " | ".join([f"#{j} {n}" if j else n for n, j in names] + _pl_d)
        # No offensive details to pair with, so the screen is named by the coverage code's family.
        _fam_label = {"offball": "Off-ball screen", "ball": "Ball Screen"}
        out["coverage_detail"] = " | ".join(
            f"{_fam_label.get(_fams.get(n) or '', 'Screen')}: {n}{f' (def #{j})' if j else ''}" for n, j in names)
        out["defense_coverage"] = " | ".join(dict.fromkeys(n for n, _ in names))
        return out

    # ---- Offense: formation - play call (details) ----
    head, details, ok = _pt_split_paren(off_txt)
    if not ok:
        errors.append("offense parentheses unbalanced")
    head = head.strip(" -")
    # Split formation / play call on the LAST dash that isn't inside a digit alignment ("4-1", "1-2-2").
    protected = re.sub(r"(?<=\d)\s*-\s*(?=\d)", "~", head)
    parts = [p.replace("~", "-").strip() for p in protected.rsplit("-", 1)] if "-" in protected else [head]
    if len(parts) == 2:
        formation_txt, call_txt = parts
    else:
        # One word: a known formation ("5 out(...)") means default Motion; anything else is the call.
        one = parts[0]
        is_form = one.strip().lower() not in _PT_PLAY_CALL_NAMES and any(k == "formation" and re.search(p, _pd_prep(one)) for p, _, k in _PD_SETS)
        formation_txt, call_txt = (one, "") if is_form else ("", one)

    # Situation words can sit in either slot ("Blob-Line(...)", "Tran-Motion(...)").
    situations = []

    def _pull_situations(txt):
        for pat, name in _PD_SITUATIONS:
            if re.search(pat, txt.lower()):
                situations.append(name)
                txt = re.sub(pat, " ", txt, flags=re.I)
        return txt.strip(" -")

    formation_txt, call_txt = _pull_situations(formation_txt), _pull_situations(call_txt)
    # "Blob-Line(...)": once the situation word is pulled out, a lone formation left in the CALL slot is the
    # formation, and the call falls back to the Motion default.
    if not formation_txt and call_txt and call_txt.strip().lower() not in _PT_PLAY_CALL_NAMES and any(
            k == "formation" and re.fullmatch(r"\s*(?:" + p + r")\s*", _pd_prep(call_txt)) for p, _, k in _PD_SETS):
        formation_txt, call_txt = call_txt, ""
    formation = None
    if formation_txt:
        prepped = _pd_prep(formation_txt)
        hit = next(((name, pat) for pat, name, kind in _PD_SETS if re.search(pat, prepped)), None)
        formation = hit[0] if hit else formation_txt.strip().title()
        if hit and re.sub(hit[1], " ", prepped).strip(" -"):
            errors.append(f"extra text in formation '{formation_txt.strip()}' (one formation, then '-', then the call)")
        if not hit:
            errors.append(f"new formation '{formation_txt.strip()}' (add to _PD_SETS if real)")
    call = call_txt.strip()
    if call.lower() in _PT_PLAY_CALL_NAMES:
        call, call_is_action = _PT_PLAY_CALL_NAMES[call.lower()], False
    elif call:
        prepped = _pd_prep(call)
        hit = next((name for pat, name, kind in _PD_SETS if re.fullmatch(r"\s*(?:" + pat + r")\s*", prepped)), None)
        act = _pt_action(call)[0]
        call = hit or act or call.title()
        call_is_action = hit is None and act is not None
    else:
        call = "Motion"  # staff default when no play call is tagged
        call_is_action = False
    call_defaulted = not call_txt.strip()               # no call typed: "Motion" is only the half-court default
    actions, detail_labels = [], []
    spots = []
    moved_cov = []                                  # coverage words typed on the offense side ('bs(stay)')
    oob_now = any(x in ("BLOB", "SLOB") for x in situations)
    toks = _pt_tokens(details)
    # BLOB / SLOB: the first word in ( ) is the inbounds formation ('blob(line)', 'blob(box, sts)') -- coaches
    if oob_now and toks and not formation and any(
            k == "formation" and re.fullmatch(r"\s*(?:" + p + r")\s*", _pd_prep(toks[0])) for p, _, k in _PD_SETS):
        formation = next(name for p, name, k in _PD_SETS if k == "formation" and re.fullmatch(r"\s*(?:" + p + r")\s*",
                                                                                               _pd_prep(toks[0])))
        toks = toks[1:]
    for tok in toks:
        # a named play typed inside the parentheses ('5 out(Over)') is the play call
        if tok.lower() in _PT_PLAYS_IN_DETAILS and call == "Motion":
            call = _PT_PLAYS_IN_DETAILS[tok.lower()]
            detail_labels.append(f"play: {call}")
            continue
        # a coverage word on the offense side belongs to the defense ('bs(stay):m2m(over)')
        if _pt_action(tok)[0] is None and _pt_coverage(tok)[0] is not None:
            moved_cov.append(tok)
            continue
        # Optional floor spots ("LW", "RS", "LW 3") may ride in the details; they go to location/finish.
        loc = next((lname for lpat, lname in _PD_LOCATIONS
                    if re.fullmatch(r"\s*(?:" + lpat + r")(?:\s*3)?\s*", tok.lower())), None)
        if loc:
            spots.append(loc + (" 3" if re.search(r"\b3\s*$", tok) else ""))
            detail_labels.append(spots[-1])
            continue
        name, rank, pos = _pt_action(tok)
        if name is None:
            errors.append(f"unknown offensive detail '{tok}'")
            detail_labels.append(tok)
            continue
        actions.append((name, rank, pos))
        detail_labels.append(name + (f" -> {pos}" if pos else ""))
    if spots:
        out["play_location"] = spots[0].replace(" 3", "")
        out["finish_spot"] = spots[-1] if len(spots) > 1 or spots[-1].endswith(" 3") else None
    out["play_formation"] = formation
    out["play_set"] = call
    out["play_details"] = " | ".join(detail_labels)
    out["play_actions"] = " | ".join(dict.fromkeys(a for a, _, _ in actions))
    ranked = sorted(((r, i, a) for i, (a, r, _) in enumerate(actions)), key=lambda x: (x[0], x[1]))
    out["primary_action"] = ranked[0][2] if ranked else None

    # ---- Defense: [press -] formation (details) ----
    dfields, ddetails, derr = _pt_parse_defense(def_txt)
    errors += derr
    out.update(dfields)

    # ---- Defensive details: "<jersey><code>", paired to the offensive screen they answer ----
    if call_is_action and call in (_PT_OFFBALL_SCREENS | _PT_BALL_SCREENS) and not any(a == call for a, _, _ in actions):
        actions.append((call, 1, None))             # the call itself is the screen ('bs:m2m(tl)')
    offball = [i for i, (a, _, _) in enumerate(actions) if a in _PT_OFFBALL_SCREENS]
    ball = [i for i, (a, _, _) in enumerate(actions) if a in _PT_BALL_SCREENS]
    used, cov_names, cov_detail, ddl = set(), [], [], []
    reminders = []
    for tok in moved_cov + _pt_tokens(ddetails):
        if re.match(r"^(deny|double)", tok.strip().lower()):
            ddl.append(_pt_player_detail(tok))
            continue
        m = re.fullmatch(r"#?\s*(\d{1,2})?\s*([a-z+&0-9 ]+?)", tok.lower())
        if not m:
            errors.append(f"unreadable defensive detail '{tok}'")
            continue
        jersey, code = m.group(1), m.group(2).strip()
        name, fam, _conf = _pt_coverage(code)
        if name is None:
            errors.append(f"unknown coverage code '{code}'")
            name = code
        pool = offball if fam == "offball" else ball if fam == "ball" else offball + ball
        target = next((i for i in sorted(pool) if i not in used), None)
        if target is None:
            target = next((i for i in offball + ball if i not in used), None)
        if target is not None:
            used.add(target)
            screen = actions[target][0]
        else:
            screen = "Ball Screen" if fam == "ball" else "Off-ball screen" if fam == "offball" else "Screen"
            reminders.append(f"'{tok}': no screen tagged on offense to pair it with")
        if not jersey:
            # coaches: missing numbers were forgotten, not meant -- the tag still reads; the note says what to add
            reminders.append(f"add the defender's jersey number to '{tok}'")
        cov_names.append(name)
        # Jersey is the DEFENDER's number (staff-confirmed): "5tl" = defender #5 top-locked the down screen.
        cov_detail.append(f"{screen}: {name}{f' (def #{jersey})' if jersey else ''}")
        ddl.append(f"#{jersey} {name}" if jersey else name)
    out["defense_details"] = " | ".join(ddl)
    out["coverage_detail"] = " | ".join(cov_detail)
    out["defense_coverage"] = " | ".join(dict.fromkeys(cov_names))

    # ---- Situation / call naming, same conventions as the legacy decoder so summaries line up ----
    situations = list(dict.fromkeys(situations))
    oob = next((s for s in situations if s in ("BLOB", "SLOB")), None)
    if "BO" in situations:
        out["play_situation"] = "BO"                  # bad offense wins over every other situation word
    elif oob:
        out["play_situation"] = oob + (" (ATO)" if "ATO" in situations else "")
    elif "ATO" in situations:
        out["play_situation"] = "ATO"
    elif "Transition" in situations:
        out["play_situation"] = "Transition"
    # Motion and action-named calls ("Horns-BS") read with their formation ("5 Out Motion", "Horns Ball
    # Screen"); a named set ("Panther") carries its own identity, same as the legacy naming.
    base = f"{formation} {call}" if formation and (call == "Motion" or call_is_action) else call
    out["play_call"] = f"{oob} {base}" if oob else base
    out["play_series"] = oob or call
    out["play_call_default"] = bool(call_defaulted)
    # CONFIRMED CHANGE (requested: "there should be no set calls when a possession is purely transition"). A transition
    # possession with no play call tagged gets NO set call -- not the "Motion" default -- and no formation guess from the
    # Tag model; a call a coach actually tagged ("tran-horns-panther") is kept (that possession flowed into a set).
    if call_defaulted and out["play_situation"] == "Transition":
        out.update(play_set=None, play_call=None, play_series=None)
        out["decode_note"] = (out["decode_note"] + "; " if out["decode_note"] else "") + "transition: no set call"
    if errors:
        out["decode_quality"] = "Partial"
        out["decode_note"] = "tag errors: " + "; ".join(errors)
    if reminders:
        out["decode_note"] = (out["decode_note"] + "; " if out["decode_note"] else "") + "reminders: " + "; ".join(reminders)
    if re.search(_PD_REVIEW, raw.lower()):
        out["decode_quality"] = "Needs review"
        out["decode_note"] = "tagger flagged it" + ("; " + out["decode_note"] if out["decode_note"] else "")
    return out


def _pt_is_defense_only(title):
    """A no-colon title that is ENTIRELY a defense tag ("m2m", "122 - m2m", "23 (12drop)")."""
    t = str(title or "").strip()
    if not t or ":" in t:
        return False
    fields, _d, errs = _pt_parse_defense(t)
    return not errs and fields["defense_type"] is not None


def decode_play_title(title, known_players=()):
    """Router. Every title is re-decoded from its raw text on every run (nothing cached), so a change to the
    tagging standard only needs a change here.
      1. parentheses + colon                -> structured decoder
      2. no colon, and the whole title is a defense tag ("m2m", "122 - m2m") -> structured, defense only
      3. colon + formation dash, no parentheses ("5 out-Motion: m2m") -> structured IF it reads with zero tag errors, else
         the legacy keyword decoder (legacy titles like "UWW M2M: BLOB" misuse the colon)
      4. everything else                    -> legacy keyword decoder
    Both decoders return the same keys so _pl_decode_all builds consistent columns."""
    out = None
    raw_title = title
    title = _pt_normalize(title) if str(title or "").strip() else title
    try:
        if is_structured_title(title) or _pt_is_defense_only(title):
            out = decode_structured_title(title, known_players)
        elif ":" in str(title or "") and "-" in str(title).split(":", 1)[0]:
            trial = decode_structured_title(title, known_players)
            if "tag errors" not in trial["decode_note"]:
                out = trial
    except Exception as exc:  # never let one bad tag stop the parser -- surface it instead
        out = _decode_play_title_legacy(title, known_players)
        out.update(tag_format="Structured (failed)", decode_quality="Needs review", play_details="",
                   defense_formation=out.get("defense_type"), defense_details="", coverage_detail="",
                   decode_note=f"structured decode failed: {exc}")
    if out is None:
        out = _decode_play_title_legacy(title, known_players)
        out.update(tag_format="Legacy" if str(title or "").strip() else None, play_details=out.get("play_actions", ""),
                   defense_formation=out.get("defense_type"), defense_details="", coverage_detail="")
    # Situation stated in the tag wins; otherwise _pl_infer_situation fills it from Synergy / play-by-play.
    out["situation_source"] = "Tag" if out["play_situation"] != "Half court" else None
    out["play_title"] = re.sub(r"\s+", " ", str(raw_title or "")).strip() or out.get("play_title")
    # Situation-only titles ('tran', 'tran:m2m', 'oreb') -- coaches: fine as is, a possession with no play call
    off_part = str(title or "").split(":", 1)[0].strip().lower()
    sit_only = {"bo": "BO", "bad offense": "BO", "bad offence": "BO", "tran": "Transition", "transition": "Transition", "oreb": "Offensive rebound",
                "o-reb": "Offensive rebound", "putback": "Offensive rebound"}
    if off_part in sit_only:
        out.update(play_situation=sit_only[off_part], situation_source="Tag", play_set=None, play_call=None,
                   play_series=None, decode_quality="No call",
                   decode_note=(out.get("decode_note") or "situation only (no play call)"))
    return out


# Plain-English meaning for every shorthand the decoder knows, and how sure that reading is. Exported so the
# brief and the app can print it -- a coach should be able to see exactly how "RIC" became "Ricky".
PLAY_GLOSSARY = pd.DataFrame([
    ("BLOB / SLOB", "Baseline / sideline out-of-bounds play", "Standard"),
    ("ATO", "After-timeout play", "Standard"),
    ("BO", "Bad offense: no real setup, a quick shot (a situation, like ATO)", "Standard"),
    ("Opener", "First set of a half", "Inferred"),
    ("5 Out / 4-1 (41) / 3-2 (32) / 2-3 (23)", "Floor alignment: perimeter-post split", "Standard"),
    ("33", "Named set (alignment not stated)", "Inferred"),
    ("HiLo / Hi-Low", "High-low post alignment", "Standard"),
    ("Horns", "Two bigs at the elbows", "Standard"),
    ("Box / Line / Stairs / 2-1-1", "Inbounds alignments", "Standard"),
    ("OK State, Panther, Cheetah, Flop, Highway, Pistol, Monty", "Named sets from the staff's playbook", "Standard"),
    ("DHO / DH / handoff", "Dribble handoff", "Standard"),
    ("BS", "Ball screen", "Standard"),
    ("DS", "Down screen", "Standard"),
    ("STS", "Screen the screener", "Standard"),
    ("Sci / Sci Sc", "Scissors cut off the post", "Inferred"),
    ("Flair / Flare", "Flare screen", "Standard"),
    ("RJ / Reject", "Ball handler rejects the screen", "Standard"),
    ("DD", "Double drag ball screen", "Inferred"),
    ("IVO", "Iverson cut", "Inferred"),
    ("RIC / Ricky", "Named action (ricochet screen) -- confirm with staff", "Inferred"),
    ("Zoom / Twirl / Grenade / Hammer / Pat Miller / Breddy / Rip / Spain", "Named actions", "Standard"),
    ("PT", "Post touch -- confirm with staff", "Inferred"),
    ("BC Cut", "Backdoor cut", "Inferred"),
    ("LW RW LC RC LS RS LB RB LE RE Top", "Left/right wing, corner, side, block, elbow; top of the key", "Standard"),
    ("LW 3 / top key 3", "Where the three-point shot came from", "Standard"),
    ("Rewatch / TBD / ? / mess up", "Tagger flagged the clip for review -- excluded from set rankings", "Standard"),
    # Defense faced (new tagging logic, after the colon: "... : M2M SOFT HEDGE")
    ("M2M", "Man-to-man defense", "Standard"),
    ("2-3 / 3-2 / 1-3-1 Zone / Zone", "Zone defense, with subtype when stated", "Standard"),
    ("Press / 1-2-1-1 / 1-2-2 / 1-2", "Full-court press, with formation when named", "Standard"),
    ("Switch / Hedge / Soft Hedge / Ice / Drop", "Ball-screen coverage call", "Standard"),
    ("Deny / Jam", "On-ball or off-ball denial call", "Inferred"),
    ("Show / Under / Fight / Blitz", "More ball-screen coverage calls -- show and recover, go under, fight "
     "over the top, or trap it", "Standard"),
    ("Token", "A named ball-screen coverage call -- confirm the read with staff", "Inferred"),
    # New situation and set names, from the coaches' latest tagging convention:
    ("Tran / Transition", "Live-ball offense before the defense is set, as its own situation (not folded "
     "into Half court). A purely transition possession has NO set call -- no Motion default, no suggested play call "
     "or formation; a set the coach tags after it (tran-horns-panther) is kept", "Standard"),
    ("Flow / Chin / Twins / Snap / Black / Bulldog / Pinch / Blocker-Mover", "Named sets or formations",
     "Standard"),
    ("Guards Cross / UCLA", "Named actions -- two guards exchange; a screen off a UCLA cut", "Standard"),
    # Structured tag format (Sept 2026): "5 out-Motion(pass 5,ds,reject,bs): m2m (5tl,12drop)"
    ("Formation-Call(details): [Press] Defense (details)", "Structured tag: formation, play call (Motion if "
     "blank), ordered offensive details; press (None if blank), defensive formation, coverage details", "Standard"),
    ("pass 5 / 5 bs", "Number inside the OFFENSE parentheses = position (1-5), not jersey", "Standard"),
    ("tl", "Top lock on an off-ball screen", "Standard"),
    ("trail / chase / cheat / over / through / bump", "Off-ball (down/flare/pin) screen coverages", "Standard"),
    ("drop / hedge / show / ice / blitz / under / fight / switch", "Ball-screen coverages", "Standard"),
    ("R+J", "Run-and-jump press", "Standard"),
    ("122 - m2m", "Press slot before the dash: 1-2-2 press, falling back to man-to-man (1211, 221, 12 likewise)",
     "Standard"),
    ("5tl", "DEFENDER #5 top-locked the screen (the number is the defender's jersey)", "Standard"),
    ("m2m (alone)", "Defense-only tag on a possession where only the defense is being charted", "Standard"),
    # coach definitions (parser_check_WOS_at_WWW_1-3-26.xlsx, Questions for coaches)
    ("HI BS", "High (center) ball screen", "Standard"),
    ("Over (offense)", "5-out play call: go over the 5 man after the pass to him", "Standard"),
    ("Swing", "Pass across the middle of the court", "Standard"),
    ("Swing Screen", "Screen set on the low block", "Standard"),
    ("Ricky", "A screen followed by an immediate rescreen", "Standard"),
    ("Doubleclear / Doublecut", "Two players clear / cut out to open an iso", "Standard"),
    ("Slip", "Screener slips to the basket before/without setting the screen", "Standard"),
    ("Ghost", "Run up like a screen, then run through it without setting it", "Standard"),
    ("Stagger", "Two players set down screens in a row for one player", "Standard"),
    ("Zoom", "Dribble handoff with a screen from a player in between", "Standard"),
    ("DD", "Dribble drive", "Standard"),
    ("Flash / Pop / Iso", "Flash to the ball / screener pops out for 3 / one player on his own", "Standard"),
    ("P-wing / Pass corner", "Pass to the wing / pass to the corner", "Standard"),
    ("Line / Box (inbounds)", "Line: two in the corners, two on the blocks. Box: one on each elbow and each block", "Standard"),
    ("Over (coverage)", "On-ball defender goes over the screen and stays with his man", "Standard"),
    ("Under (coverage)", "Defender goes under the screen and stays on his man", "Standard"),
    ("Switch", "The two defenders trade men on the screen", "Standard"),
    ("Stay", "Ball handler rejects the screen; the defender stays with him", "Standard"),
    ("Show & GB", "Show (soft or hard hedge), then get back to the screener", "Standard"),
    ("Switch2nd", "Stayed on the first screen, switched the second", "Standard"),
    ("TL", "Top lock", "Standard"),
    ("RJ / press(rj)", "Run-and-jump press (falls back into man)", "Standard"),
    ("press(12)", "1-2-2 press (falls back into man)", "Standard"),
    ("Token", "Token press: pressure without going for steals", "Standard"),
    ("deny / double + player", "Denied a player the ball / double-teamed him (e.g. denymadz, deny15)", "Standard"),
], columns=["shorthand", "meaning", "confidence"
])


def _pl_norm(text):
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


def _pl_result_points(result):
    """Points a Result tag implies, or None when it doesn't say (a drawn foul, 'No Violation')."""
    t = re.sub(r"\s+", " ", str(result or "")).strip().lower()
    if t == "make 3 pts":
        return 3
    if t == "make 2 pts":
        return 2
    m = re.match(r"^(\d) pts$", t)
    if m:
        return int(m.group(1))
    if t.startswith("miss") or t in ("turnover", "shot clock violation", "kicked ball"):
        return 0
    return None


def _pl_compatible(result, event_type):
    t = str(result or "").lower()
    if t.startswith("make"):
        return event_type == "made_shot"
    if t.startswith("miss"):
        return event_type == "missed_shot"
    if "no violation" in t:
        return False                     # Synergy's "No Violation": nothing happened -- no play-by-play event to match
    if "turnover" in t or "violation" in t:
        return event_type == "turnover"
    if "foul" in t or re.match(r"^\d pts$", t):
        return event_type in ("free_throw_made", "free_throw_missed", "made_shot", "foul")
    return False


def _pl_load(path, label):
    if not os.path.exists(path):
        _pl_problems.append(f"{os.path.basename(path)} not found in INPUT_DIR -- {label} play calls skipped")
        return pd.DataFrame()
    try:
        df = pd.read_csv(path)
    except Exception as e:
        _pl_problems.append(f"{os.path.basename(path)}: could not read ({e})")
        return pd.DataFrame()
    need = {"Title", "Result", "Date", "Pd.", "Clock", "Player", "Team"}
    if need - set(df.columns):
        _pl_problems.append(f"{os.path.basename(path)}: missing column(s) {sorted(need - set(df.columns))}")
        return pd.DataFrame()
    df = df[df["Player"].notna() & df["Title"].notna()].copy()
    # CONFIRMED BUG (fixed; found in the real uww_plays.csv): the 2025-12-20 WWW@AC game was in the file TWICE (rows 1-208 and
    # 209-416, all with clip number 0). Every play was counted double in the scouting numbers, and the second copy could never get
    # frames, so the frame check stopped the run. When a game's rows are two copies of each other (the second half repeats the
    # first), the second copy is dropped here. Legit repeats inside one game (two identical free throws) are not touched.
    _dk = [c for c in ("Pd.", "Clock", "Player", "Result", "Synergy String") if c in df.columns]
    if "Game" in df.columns and len(_dk) >= 4:
        _drop = []
        for _gm, _g in df.groupby(["Game", "Date"], dropna=False):
            _n = len(_g) // 2
            if len(_g) < 20 or len(_g) % 2:
                continue
            _a = pd.Series(list(map(tuple, _g.iloc[:_n][_dk].astype(str).values))).value_counts()
            _b = pd.Series(list(map(tuple, _g.iloc[_n:][_dk].astype(str).values))).value_counts()
            _shared = sum(min(int(_a.get(k_, 0)), int(c_)) for k_, c_ in _b.items())
            if _shared >= 0.9 * _n:
                _drop += list(_g.index[_n:])
                print(f"  {os.path.basename(path)}: {_gm[0]} {_gm[1]} is in the file twice ({len(_g)} rows = 2 x {_n}) -- "
                      f"dropped the second copy ({_n} rows) so nothing is counted double. Remove it from the file when you can.")
        if _drop:
            df = df.drop(index=_drop)
    df["game_date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
    _future = df["game_date"].notna() & (df["game_date"] >= reference_date.date())
    if int(_future.sum()):
        print(f"  {os.path.basename(path)}: dropped {int(_future.sum())} clip(s) dated on/after {reference_date_str}.")
    df = df[~_future]
    df["period"] = df["Pd."].apply(_recap_period_label)
    df["time_remaining_seconds"] = df["Clock"].apply(_clock_to_seconds)
    df["player"] = df["Player"].astype(str).str.strip()
    df["result"] = df["Result"].astype(str).str.strip()
    df["game_code"] = df.get("Game", pd.Series(index=df.index, dtype=object))
    ss = df.get("Synergy String", pd.Series(index=df.index, dtype=object))
    df["synergy_string"] = ss
    # First step after "<jersey> <name> > " -- how the possession ENDED in Synergy's terms (Spot-Up, P&R Ball
    # Handler, ...). Different from the play call, which is what was drawn up.
    df["synergy_play_type"] = ss.astype(str).str.extract(r"^\s*\d*\s*[^>]+>\s*([^>]+?)\s*(?:>|$)")[0]
    df["clip_number"] = df.get("#")
    # CONFIRMED CHANGE (requested): a game whose clips all have number 0 (or none) -- e.g. WWW@AC -- gets clip numbers 1, 2, 3 ... in
    # the order its rows sit in uww_plays.csv (which is the game's order). Every clip then has its own number: the review's
    # picture files, the clip-order check and the matching of repeated plays no longer depend on a number that is the same for all.
    if "Game" in df.columns:
        _cn = pd.to_numeric(df["clip_number"], errors="coerce")
        for _gm, _idx in df.groupby(["Game", "Date"], dropna=False).groups.items():
            if (_cn.loc[_idx].fillna(0) == 0).all():
                df.loc[_idx, "clip_number"] = range(1, len(_idx) + 1)
                print(f"  {os.path.basename(path)}: {_gm[0]} {_gm[1]} had no clip numbers (all 0) -- numbered its {len(_idx)} "
                      f"rows 1-{len(_idx)} in file order.")
    return df.reset_index(drop=True)


def _pl_team_label(csv_team, labels):
    """Map a clip's Team ("Aurora University") onto the play-by-play's label ("Aurora Spartans") by word
    overlap. None when nothing overlaps -- a guess here would attribute a possession to the wrong team."""
    words = {w for w in re.findall(r"[a-z]+", str(csv_team).lower()) if len(w) > 2 and w not in ("university", "college", "the")}
    if "whitewater" in words:
        return _PL_UWW if _PL_UWW in labels else None
    # CONFIRMED BUG (fixed 12/17, the Caltech brief: 183 clips of Buena Vista @ UW-Platteville, a coach-tagged Synergy export,
    # went in as Caltech's offense). "Buena Vista Beavers" shares only the mascot with "Caltech Beavers", and any one word was
    # enough. The mascot (a label's last word) no longer decides a match on its own: the school's words must overlap, unless
    # the clip's Team is the mascot alone. Carroll (WI) Pioneers / UW-Platteville Pioneers had the same exposure.
    best, score = None, 0
    # (12/26) a school FastScout writes as its initials: "Milwaukee School of Engineering" = "MSOE Raiders"
    _ini = "".join(w[0] for w in re.findall(r"[a-z]+", str(csv_team).lower()))
    for lab in labels:
        _l0 = (re.findall(r"[A-Za-z]+", str(lab)) or [""])[0]
        if len(_l0) >= 3 and _l0.isupper() and _l0.lower() == _ini:
            return lab
    for lab in labels:
        lw_l = [w for w in re.findall(r"[a-z]+", str(lab).lower()) if len(w) > 2]
        lw = set(lw_l)
        mascot = {lw_l[-1]} if len(lw_l) >= 2 else set()
        if not (words & (lw - mascot)) and (words - mascot):
            continue
        s = len(words & lw)
        if s > score:
            best, score = lab, s
    return best


# CONFIRMED BUG (fixed 12/26, "Correct everything"): the half and clock on a clip came from Synergy's own log, and that clock runs fast --
# 0:00 in the Hope game with 1:22 left to play, Coe @ MSOE almost two minutes off; only 28% of our shots and turnovers were within
# 10 s of the play-by-play, and once Synergy's clock ran out the rest of the half was logged as the next one. Everything matched BY
# that clock ("player + clock", "clock + result") could land on another play. A game's clips and its play-by-play are both in game
# order, so they are now lined up play by play -- same player, same result, never going back in time -- and each clip takes the
# half and clock of its play; clips with no play of their own are placed between their neighbors by where they are in the video.
# Synergy's own half / clock are kept (synergy_period, synergy_clock_s): its lineup and play-id files are on that clock.
import numpy as np

_PL_CLOCK_LOG = []


def _pl_align_game(C, E):
    """One game's clips and play-by-play -> ({clip: event} pairs, {clip: (period, seconds left)}), or None when they don't line up."""
    if C.empty or E is None or E.empty or not {"event_order", "event_type", "player", "period", "time_remaining_seconds"} <= set(E.columns):
        return None
    E = E.assign(_eo=pd.to_numeric(E["event_order"], errors="coerce"), es_=pd.to_numeric(E["time_remaining_seconds"], errors="coerce"))
    E = E[E["_eo"].notna() & E["es_"].notna() & E["period"].notna()].sort_values("_eo", kind="stable")
    pers, start = list(dict.fromkeys(E["period"].astype(str))), {}
    if not pers:
        return None
    length = lambda q: 300.0 if str(q).upper().startswith("OT") else 1200.0
    t0 = 0.0
    for q in sorted(pers, key=lambda q: (0 if q == "H1" else 1 if q == "H2" else 2, q)):
        start[q] = t0
        t0 += length(q)

    def back(e_):
        q = [k for k in sorted(start, key=start.get) if start[k] <= e_ + 1e-6][-1]
        if e_ <= start[q] + 1e-6 and start[q] > 0:                   # exactly the end of the half before
            q = [k for k in sorted(start, key=start.get) if start[k] < start[q]][-1]
        return q, round(max(0.0, start[q] + length(q) - e_), 1)
    nm = lambda x: re.sub(r"[^a-z]", "", str(x or "").lower())
    kind = {"made_shot": "make", "missed_shot": "miss", "turnover": "turn", "free_throw_made": "ft", "free_throw_missed": "ft"}
    plays, seen_ft = [], None
    for i, r in zip(E.index, E.itertuples(index=False)):
        k = kind.get(str(r.event_type))
        if not k or not nm(r.player):
            continue
        el = start[str(r.period)] + length(r.period) - r.es_
        if k == "ft":                                               # a trip to the line is one play: its first free throw
            if seen_ft == (nm(r.player), el):
                continue
            seen_ft = (nm(r.player), el)
        plays.append((i, el, nm(r.player), k))

    def ck(v):
        t = str(v or "").strip().lower()
        if t.startswith(("make", "miss")):
            return t[:4]
        if t.startswith("turnover"):
            return "turn"
        return "ft" if (t.startswith("foul") or t == "shooting foul" or re.match(r"^\d pts?$", t)) else None
    cn = pd.to_numeric(C["clip_number"], errors="coerce") if "clip_number" in C.columns else pd.Series(np.nan, index=C.index)
    vid = pd.to_numeric(C["_vs"], errors="coerce") if "_vs" in C.columns else pd.Series(np.nan, index=C.index)
    use_vid = vid.notna().mean() >= 0.9
    pos = (vid if use_vid else cn).dropna().sort_values(kind="stable")
    if len(pos) < 20:
        return None
    cl = [(i, x, nm(C.at[i, "player"]), ck(C.at[i, "result"])) for i, x in pos.items()]
    cl = [c for c in cl if c[2] and c[3]]
    half, sv = None, pos.to_numpy()
    if use_vid and len(sv) > 40:                                    # halftime, when it is in the video: 5+ minutes with no play
        gp = np.diff(sv)
        lo, hi = int(len(sv) * .3), int(len(sv) * .7)
        b = lo + int(np.argmax(gp[lo:hi]))
        if gp[b] >= 300:
            half = (sv[b] + sv[b + 1]) / 2
    desc = E["video_description"].map(_pl_norm).to_dict() if "video_description" in E.columns else {}
    sig = {i: _pl_norm(C.at[i, "synergy_string"]) for i, *_ in cl} if "synergy_string" in C.columns else {}
    N, M = len(cl), len(plays)
    ok = lambda c, p: c[2] == p[2] and c[3] == p[3] and (half is None or (c[1] < half) == (p[1] <= 1200))
    wt = lambda c, p: (0.9 if c[3] == "ft" else 1.0) + (0.01 if sig.get(c[0]) and sig.get(c[0]) == desc.get(p[0]) else 0.0)
    S = [[0.0] * (M + 1) for _ in range(N + 1)]
    for x in range(N - 1, -1, -1):
        c, row, nxt = cl[x], S[x], S[x + 1]
        for y in range(M - 1, -1, -1):
            v = nxt[y] if nxt[y] >= row[y + 1] else row[y + 1]
            if ok(c, plays[y]):
                w = nxt[y + 1] + wt(c, plays[y])
                v = w if w > v else v
            row[y] = v
    x = y = 0
    got = {}
    while x < N and y < M:
        c, p = cl[x], plays[y]
        if ok(c, p) and abs(S[x][y] - S[x + 1][y + 1] - wt(c, p)) < 1e-9:
            got[c[0]] = (c[1], p[1], p[0])
            x, y = x + 1, y + 1
        elif S[x + 1][y] >= S[x][y + 1]:
            x += 1
        else:
            y += 1
    if len(got) < 15 or len(got) < 0.5 * min(N, M):
        return None                                                 # not the same game, or too little to go by
    ax, ae = [g[0] for g in got.values()], list(np.maximum.accumulate([g[1] for g in got.values()]))
    if half is not None:
        ax += [float(sv[sv < half][-1]) + 5, float(sv[sv > half][0]) - 15]
        ae += [1199.0, 1200.5]
    o = np.argsort(ax, kind="stable")
    ax, ae = np.array(ax, float)[o], np.array(ae, float)[o]
    clock = {}
    for i, x in pos.items():
        if i in got:
            e = E.loc[got[i][2]]
            clock[i] = (e["period"], float(e["es_"]))
        elif x < ax[0]:
            clock[i] = back(max(1.0, ae[0] - 15))
        elif x > ax[-1]:
            q, c_ = back(ae[-1])
            clock[i] = (q, max(0.0, c_ - 15))
        else:
            clock[i] = back(float(np.interp(x, ax, ae)))
    return {i: g[2] for i, g in got.items()}, clock


def _pl_syn_clock(r):
    """The clip's half and clock as Synergy logged them (its lineup / play-id files use that clock)."""
    s_ = pd.to_numeric(r.get("synergy_clock_s"), errors="coerce")
    if pd.notna(s_):
        return r.get("synergy_period"), s_
    return r.get("period"), pd.to_numeric(r.get("time_remaining_seconds"), errors="coerce")


def _pl_true_clock(clips, by_game):
    """Every game's clips on the play-by-play's clock -> (clips, {clip: event} for all of them, the games that were lined up)."""
    clips = clips.copy()
    if "synergy_clock_s" not in clips.columns:
        clips["synergy_period"], clips["synergy_clock_s"] = clips["period"], clips["time_remaining_seconds"]
    pairs, done = {}, set()
    if clips.empty or "clip_number" not in clips.columns:
        return clips, pairs, done
    clips["period"], clips["time_remaining_seconds"] = clips["period"].astype(object), clips["time_remaining_seconds"].astype(object)
    # (the fuller copy of a game first: UWW @ Carroll is on file under two codes, and a play goes to one clip only)
    for (gd, gc), C in sorted(clips.groupby(["game_date", _pl_txt(clips["game_code"])]), key=lambda kv: -len(kv[1])):
        E = by_game.get(gd)
        try:
            hit = _pl_align_game(C, E) if E is not None else None
        except Exception as e:
            print(f"  (game clock: {gd} {gc} left on Synergy's -- {type(e).__name__}: {e})", flush=True)
            hit = None
        if not hit:
            continue
        was = pd.to_numeric(C["synergy_clock_s"], errors="coerce")
        off = [abs(hit[1][i][1] - was[i]) for i in hit[0] if pd.notna(was[i]) and str(hit[1][i][0]) == str(C.at[i, "synergy_period"])]
        pairs.update(hit[0])
        done.add((gd, gc))
        for i, (q, c_) in hit[1].items():
            clips.at[i, "period"], clips.at[i, "time_remaining_seconds"] = q, c_
        _PL_CLOCK_LOG.append((str(gd), gc, len(hit[0]), float(np.median(off)) if off else 0.0))
    return clips, pairs, done


def _pl_shared_points(clips, ev, scoring):
    """{clip: points} for clips that share a team and a clock time: every basket / free throw goes to ONE of them.
    CONFIRMED BUG (fixed 12/26, "Correct everything"): each of them got everything scored at that moment -- a foul on the floor and the
    three made off the inbound at 3:55 counted 6 points, a missed three and the putback both counted the basket. A score goes to the clip
    matched to that very play, else to the same player's clip, else to the last clip before it."""
    out = {}
    if scoring.empty or "event_order" not in ev.columns:
        return out
    hit = clips[clips["event_index"].notna()]
    if hit.empty:
        return out
    k = ["game_date", "team", "period", "time_remaining_seconds"]
    at = ev.loc[list(hit["event_index"])]
    tab = pd.DataFrame({"clip": list(hit.index), "event": list(at.index), "who": at["player"].astype(str).str.lower().values,
                        "o": pd.to_numeric(at["event_order"], errors="coerce").values, "gc": hit["game_code"].astype(str).values,
                        **{c: at[c].values for c in k}})
    made = {key: g for key, g in scoring.groupby(k)}
    for key, g in tab.groupby(k + ["gc"]):                          # (a game on file under two codes: each copy is counted by itself)
        if len(g) < 2:
            continue
        out.update({c: 0 for c in g["clip"]})
        g = g.sort_values("o")
        for i, s_ in (made[key[:4]].iterrows() if key[:4] in made else ()):
            o, who = pd.to_numeric(s_["event_order"], errors="coerce"), str(s_["player"]).lower()
            own, same, before = g[g["event"] == i], g[g["who"] == who], g[g["o"] <= o]
            pick = own if len(own) else (same.iloc[[(same["o"] - o).abs().argmin()]] if len(same) else before.tail(1) if len(before) else g.head(1))
            out[pick["clip"].iloc[0]] += int(s_["_pts"])
    return out


def _pl_match(clips, events, offense_label_for):
    """Attach event_index / matched_by / pbp points to each clip. `offense_label_for(clip_row, game_labels)`
    returns the play-by-play team label for the clip's offense."""
    clips = clips.copy()
    clips["event_index"] = pd.NA
    clips["matched_by"] = None
    clips["points"] = None
    clips["points_source"] = None
    if clips.empty:
        return clips
    # CONFIRMED BUG (fixed here): the offense team was only resolved for clips whose game had play-by-play, so
    # a game with no _pbp file dropped every clip out of the team's scouting (offense_team was blank). Resolve
    # it from every label we know about, play-by-play or not.
    _all_labels = set(events["team"].dropna().unique()) if not events.empty else set()
    _all_labels |= {_PL_UWW} | ({upcoming_opponent_short} if upcoming_opponent_short else set())
    clips["team"] = [offense_label_for(c, _all_labels) for _, c in clips.iterrows()]
    ev = (events[events["team"].notna() & events["player"].notna()].copy() if not events.empty
          else pd.DataFrame(columns=list(events.columns) + ["team", "player"]))
    ev["_desc"] = ev["video_description"].apply(_pl_norm) if "video_description" in ev.columns else ""
    _ft_rates = _pl_ft_rates(events)     # (12/5) free-throw rates for the shooting fouls the play-by-play didn't match
    by_game = {g: grp for g, grp in ev.groupby("game_date")} if not ev.empty else {}
    used = set()
    clips, _pairs, _lined = _pl_true_clock(clips, by_game)
    for i, e_ in _pairs.items():                       # the plays lined up in game order come first
        c, e = clips.loc[i], ev.loc[e_]
        team = offense_label_for(c, set(by_game[c["game_date"]]["team"].dropna().unique())) or c["team"]
        if team is not None and str(team) != str(e["team"]):
            continue                                   # (the same name on both teams)
        if e_ in used:
            continue
        clips.at[i, "team"] = team if team is not None else e["team"]
        clips.at[i, "event_index"] = e_
        clips.at[i, "matched_by"] = "synergy string" if e["_desc"] and e["_desc"] == _pl_norm(c.get("synergy_string")) else "game order"
        used.add(e_)
    for i, c in clips.iterrows():
        if pd.notna(c["event_index"]):
            continue
        grp = by_game.get(c["game_date"])
        if grp is None:
            continue
        team = offense_label_for(c, set(grp["team"].dropna().unique())) or c["team"]
        clips.at[i, "team"] = team
        if team is None:
            continue
        cand = grp[(grp["team"] == team) & (grp["period"] == c["period"])]
        cand = cand[~cand.index.isin(used)]
        if cand.empty:
            continue
        sig = _pl_norm(c.get("synergy_string"))
        secs = c["time_remaining_seconds"]
        best, how = None, None
        if sig:
            hit = cand[cand["_desc"] == sig]
            if not hit.empty:
                if secs is not None and pd.notna(secs):
                    hit = hit.assign(_dt=(hit["time_remaining_seconds"] - secs).abs()).sort_values("_dt")
                best, how = hit.index[0], "synergy string"
        if best is None and secs is not None and pd.notna(secs):
            cand = cand.assign(_dt=(cand["time_remaining_seconds"] - secs).abs(),
                               _ok=cand["event_type"].apply(lambda e: _pl_compatible(c["result"], e)))
            same = cand[(cand["player"].str.lower() == c["player"].lower()) & (cand["_dt"] <= _PL_CLOCK_TOL)]
            same = same.sort_values(["_ok", "_dt"], ascending=[False, True])
            if not same.empty:
                best, how = same.index[0], "player + clock"
            else:
                near = cand[cand["_ok"] & (cand["_dt"] <= 3)].sort_values("_dt")
                if (c["game_date"], str(c.get("game_code"))) in _lined:
                    near = near.iloc[0:0]              # lined up already: another player's play is not this one
                if not near.empty:
                    best, how = near.index[0], "clock + result"
        if best is not None:
            used.add(best)
            clips.at[i, "event_index"] = best
            clips.at[i, "matched_by"] = how
    # CONFIRMED CHANGE (coach: "why is this play not in the play-by-play?" -- Clip 20, "(no clock)", a Non Possession >
    # Non Shooting Foul). Synergy leaves the clock blank on some clips (non-possession fouls, violations), so they
    # never matched. Clips are numbered in game order, so the matched clips before and after one bracket its clock:
    # inside that window, the one event of the same kind by the same player (EITHER team -- a non-possession foul is
    # the fouling team's) is its match. Its period / clock are filled in from that event.
    for gd, gclips in clips.groupby("game_date"):
        grp = by_game.get(gd)
        if grp is None or "clip_number" not in gclips.columns:
            continue
        order = gclips.assign(_cn=pd.to_numeric(gclips["clip_number"], errors="coerce")).sort_values("_cn")
        idx = list(order.index)
        for pos, i in enumerate(idx):
            c = clips.loc[i]
            if pd.notna(c["event_index"]) or not isinstance(c.get("player"), str) or not c["player"].strip():
                continue
            prev_ev = next((clips.at[j, "event_index"] for j in reversed(idx[:pos]) if pd.notna(clips.at[j, "event_index"])), None)
            next_ev = next((clips.at[j, "event_index"] for j in idx[pos + 1:] if pd.notna(clips.at[j, "event_index"])), None)
            if prev_ev is None and next_ev is None:
                continue
            lo_o = ev.at[prev_ev, "event_order"] if prev_ev is not None and "event_order" in ev.columns else None
            hi_o = ev.at[next_ev, "event_order"] if next_ev is not None and "event_order" in ev.columns else None
            cand = grp[~grp.index.isin(used)]
            if lo_o is not None:
                cand = cand[cand["event_order"] >= lo_o]
            if hi_o is not None:
                cand = cand[cand["event_order"] <= hi_o]
            window = cand
            cand = window[(window["player"].str.lower() == c["player"].strip().lower())
                          & window["event_type"].apply(lambda e: _pl_compatible(c["result"], e))]
            how_ = "clip order + player"
            if cand.empty and "foul" in str(c.get("result") or "").lower():
                # Synergy names the player who DREW the foul; the play-by-play names who COMMITTED it (the other team) --
                # coach: clip 22, Metcalf-Grassman's "Non Shooting Foul" is Brock Marino's foul at 14:56
                _them = c.get("team")
                cand = window[(window["event_type"] == "foul") & (window["team"] != _them)] if _them else window.iloc[0:0]
                how_ = "clip order + foul by the defense"
            if len(cand) == 1:
                best = cand.index[0]
                used.add(best)
                clips.at[i, "event_index"] = best
                clips.at[i, "matched_by"] = how_
                e = ev.loc[best]
                for col in ("period", "time_remaining_seconds", "time_remaining"):
                    if col in clips.columns and col in e.index and ((c["game_date"], str(c.get("game_code"))) in _lined
                                                                    or pd.isna(c.get(col)) or c.get(col) in (None, "")):
                        clips.at[i, col] = e[col]
    # Points from the play-by-play: everything the offense scored at the matched event's clock stamp.
    for i in clips.index[clips["matched_by"].eq("player + clock")]:
        if (clips.at[i, "game_date"], str(clips.at[i, "game_code"])) in _lined:
            _e = ev.loc[clips.at[i, "event_index"]]
            clips.at[i, "period"], clips.at[i, "time_remaining_seconds"] = _e["period"], _e["time_remaining_seconds"]
    clips["time_remaining_seconds"] = pd.to_numeric(clips["time_remaining_seconds"], errors="coerce")
    scoring = ev[ev["event_type"].isin(["made_shot", "free_throw_made"])].copy() if not ev.empty else pd.DataFrame()
    pts_at = {}
    if not scoring.empty:
        scoring["_pts"] = scoring.apply(
            lambda r: 1 if r["event_type"] == "free_throw_made"
            else int(pd.to_numeric(pd.Series([r.get("shot_type")]), errors="coerce").fillna(2).iloc[0]), axis=1)
        pts_at = scoring.groupby(["game_date", "team", "period", "time_remaining_seconds"])["_pts"].sum().to_dict()
    _split = _pl_shared_points(clips, ev, scoring)
    # the matched event's event_order -- a stable link from a clip to its play-by-play row (the app's play-by-play
    # opens each play's possession replay with it; requested)
    clips["pbp_event_order"] = pd.NA
    for i, c in clips.iterrows():
        if pd.notna(c["event_index"]):
            e = ev.loc[c["event_index"]]
            clips.at[i, "pbp_event_order"] = e.get("event_order")
            clips.at[i, "points"] = (_split[i] if i in _split else
                                     int(pts_at.get((e["game_date"], e["team"], e["period"], e["time_remaining_seconds"]), 0)))
            clips.at[i, "points_source"] = "play-by-play"
        else:
            p = _pl_result_points(c["result"])
            if p is not None:
                clips.at[i, "points"] = p
                clips.at[i, "points_source"] = "result tag"
            else:
                # CONFIRMED BUG (fixed 12/5, requested: "Yes, build all 4" -- the free-throw fix): a shooting foul whose free
                # throws never matched the play-by-play had NO points, so it counted as 0 in every PPP (271 of 376 "Foul" clips
                # on 12/5) and every player who gets to the line read worse than he is. Now: the free throws he would shoot --
                # 2, 3 on a fouled three, 1 after a make ("Make 2 Pts Foul") -- at HIS free-throw rate from the play-by-play on
                # file (PL_FT_MIN_ATTEMPTS, 5+), else his team's, else PL_FT_PCT_DEFAULT (0.70). points_source says so.
                est = _pl_ft_estimate(c, _ft_rates)
                if est is not None:
                    clips.at[i, "points"] = est[0]
                    clips.at[i, "points_source"] = est[1]
    return clips


def _pl_ft_rates(events):
    """{("player", normalised name): FT%, ("team", team): FT%} from the play-by-play's free throws."""
    out = {}
    if events is None or events.empty or "event_type" not in events.columns:
        return out
    ft = events[events["event_type"].isin(["free_throw_made", "free_throw_missed"])]
    if ft.empty:
        return out
    made = ft["event_type"].eq("free_throw_made")
    mn = int(globals().get("PL_FT_MIN_ATTEMPTS", 5))
    for key, col in (("player", "player"), ("team", "team")):
        if col not in ft.columns:
            continue
        g = made.groupby(ft[col].astype(str).map(lambda x: _pl_norm(x) if key == "player" else x)).agg(["sum", "count"])
        for k, r in g.iterrows():
            if r["count"] >= (mn if key == "player" else 10):
                out[(key, k)] = float(r["sum"]) / float(r["count"])
    return out


def _pl_ft_estimate(c, rates):
    """(points, source) for a shooting foul with no play-by-play points, or None when the clip is not one."""
    t = re.sub(r"\s+", " ", str(c.get("result") or "")).strip().lower()
    if "non shooting" in t or "foul" not in t:
        return None
    m = re.match(r"make (\d) pts", t)
    if m:
        base, n_ft = int(m.group(1)), 1
    elif t in ("foul", "shooting foul"):
        sy = str(c.get("synergy_string") or "").lower()
        own = re.split(r" > \d+ [a-z]", sy)[0] if sy else ""
        base, n_ft = 0, (3 if re.search(r"long/3pt|3 ?pt|three", own) else 2)
    else:
        return None
    pct, how = rates.get(("player", _pl_norm(c.get("player")))), "his"
    if pct is None:
        pct, how = rates.get(("team", c.get("team"))), "his team's"
    if pct is None:
        pct, how = float(globals().get("PL_FT_PCT_DEFAULT", 0.70)), "a default"
    return round(base + n_ft * pct, 2), f"estimated free throws ({n_ft} at {how} {100 * pct:.0f}%)"


def _pl_situation_by_clock(clips, events):
    """The game situation (clutch, up / down 10+) of clips with no play of their own, from the score at their moment.
    CONFIRMED BUG (fixed 12/26, "Correct everything"): only a clip matched to a play had one, so 21 of our possessions sitting between
    two clutch possessions were missing from every clutch number."""
    out = clips["game_situation"].copy() if "game_situation" in clips.columns else pd.Series(None, index=clips.index, dtype=object)
    need = {"game_date", "period", "time_remaining_seconds", "uww_score", "opp_score", "event_order"}
    if events is None or events.empty or not need <= set(events.columns):
        return out
    ev = events[events["uww_score"].notna() & events["opp_score"].notna() & events["time_remaining_seconds"].notna()]
    games = {k: g.sort_values("event_order") for k, g in ev.groupby("game_date")}
    rank = lambda q: {"H1": 1, "H2": 2}.get(str(q), 3 + (int(str(q)[2:] or 1) if str(q).startswith("OT") else 0))
    n = 0
    for i in clips.index[clips["event_index"].isna() & clips["time_remaining_seconds"].notna() & clips["period"].notna()]:
        g = games.get(clips.at[i, "game_date"])
        if g is None:
            continue
        q, t = rank(clips.at[i, "period"]), float(clips.at[i, "time_remaining_seconds"])
        rk = g["period"].map(rank)
        before = g[(rk < q) | ((rk == q) & (pd.to_numeric(g["time_remaining_seconds"], errors="coerce") > t))]
        u, o = (before.iloc[-1]["uww_score"], before.iloc[-1]["opp_score"]) if len(before) else (0, 0)
        out.at[i] = _gs_situation({"uww_score": u, "opp_score": o, "period": clips.at[i, "period"], "time_remaining_seconds": t})
        n += out.at[i] is not None
    if n:
        print(f"  Game situation from the clock and score for {n} clip(s) with no play of their own", flush=True)
    return out


def _pl_saved_clocks(clips):
    """Games of teams we aren't scouting this run (Film Tagging's games for later opponents) on the real clock too, from the play-by-play
    an earlier run saved for either team (inputs\\_film_pbp\\<season>\\opp_*.pkl). Only the half and clock: nothing is matched."""
    try:
        root, frames = os.path.join(INPUT_DIR, "_film_pbp"), []
        days = set(pd.to_datetime(clips["game_date"], errors="coerce").dt.strftime("%Y-%m-%d").dropna())
        for f in sorted(glob.glob(os.path.join(root, "*", "opp_*.pkl"))):
            try:
                e = pd.read_pickle(f)
            except Exception:
                continue
            if not isinstance(e, pd.DataFrame) or e.empty or "game_date" not in e.columns:
                continue
            e = e[pd.to_datetime(e["game_date"], errors="coerce").dt.strftime("%Y-%m-%d").isin(days)]
            frames += [g for _, g in e.groupby("game_date")]
        out = clips
        for E in frames:                                            # one team's one game: only the clips it lines up with move
            d = pd.to_datetime(E["game_date"].iloc[0]).strftime("%Y-%m-%d")
            m = pd.to_datetime(out["game_date"], errors="coerce").dt.strftime("%Y-%m-%d").eq(d)
            if "_clk_done" in out.columns:
                m &= ~out["_clk_done"].eq(True)
            if not m.any():
                continue
            sub, _, done = _pl_true_clock(out[m], {k: E for k in out.loc[m, "game_date"].unique()})
            out = out.copy() if out is clips else out
            for c in ("synergy_period", "synergy_clock_s", "_clk_done"):
                if c not in out.columns:
                    out[c] = None
            for c in ("period", "time_remaining_seconds", "synergy_period", "synergy_clock_s"):
                out[c] = out[c].astype(object)
                out.loc[sub.index, c] = sub[c]
            ok = [(k, str(g)) in done for k, g in zip(sub["game_date"], sub["game_code"])]
            out.loc[sub.index[ok], "_clk_done"] = True
        out["time_remaining_seconds"] = pd.to_numeric(out["time_remaining_seconds"], errors="coerce")
        return out.drop(columns=["_clk_done"], errors="ignore")
    except Exception as e:
        print(f"  (game clock of the other games left on Synergy's -- {type(e).__name__}: {e})", flush=True)
        return clips


def _pl_lineup_for(clips, events, lineup_col):
    """The 5-man unit on the floor at the matched pbp event, pulled onto each clip -- not decoded from the
    clip itself, so this runs after _pl_match assigns event_index, using whichever per-event lineup column
    that side's events carry (see the "On-court 5-man lineups" cells: uww_lineup for our own games,
    self_lineup for the opponent's prior games). None for an unmatched clip; there's no pbp moment to read
    a lineup from, and guessing one from context wouldn't be honest about what's actually known."""
    out = pd.Series([None] * len(clips), index=clips.index, dtype=object)
    if lineup_col not in events.columns:
        return out
    matched = clips["event_index"].notna()
    if matched.any():
        out.loc[matched] = clips.loc[matched, "event_index"].map(events[lineup_col])
    # CONFIRMED BUG (fixed; coach: Wheaton @ North Park clip 219 -- "it does not have the correct lineup of 5 NPA players,
    # there is definitely a #0 and a #2 on the court"). The clip (Carson Grier's post-up that drew a foul at 4:10) was matched
    # to his free throw at 4:07, and the lineup was read THERE -- after North Park subbed #0 Smith Jr. and #2 Garrison out
    # during the stoppage. A clip matched to a free throw, substitution, timeout or dead-ball rebound now takes the lineup at
    # the action that started that stoppage (the foul), before any substitution made during it (~4% of clips, every game).
    if matched.any() and "lineup" in str(lineup_col) and "event_type" in events.columns and "event_order" in events.columns:
        _dead = {"free_throw_made", "free_throw_missed", "sub_in", "sub_out", "timeout", "team_deadball_rebound_offensive",
                 "team_deadball_rebound_defensive", "period_marker"}
        _keys = [k_ for k_ in ("game_date", "opponent") if k_ in events.columns]
        _grp = events.groupby(_keys, dropna=False) if _keys else [(None, events)]
        _prev = {}                                    # event index -> the index before it in the same game
        for _g, _e in _grp:
            _o = _e.sort_values("event_order")
            _ix = list(_o.index)
            _prev.update({b_: a_ for a_, b_ in zip(_ix, _ix[1:])})
        _typ, _per = events["event_type"].astype(str), events.get("period")
        for ci_ in clips.index[matched]:
            e_ = clips.at[ci_, "event_index"]
            if e_ not in events.index or _typ.get(e_) not in _dead:
                continue
            p0 = _per.get(e_) if _per is not None else None
            while _typ.get(e_) in _dead and e_ in _prev and (_per is None or _per.get(_prev[e_]) == p0):
                e_ = _prev[e_]
            if e_ != clips.at[ci_, "event_index"]:
                v_ = events.at[e_, lineup_col]
                if isinstance(v_, str) and v_.strip():
                    out.at[ci_] = v_
    # CONFIRMED CHANGE (coaches: "a few times player numbers and names are not showing up" in Film Tagging -- the Screener /
    # Trigger / Screen defender lists were empty on 9 of Wash U's 169 clips). A clip that matched no play-by-play event
    # (Synergy's "No Violation", "Kicked Ball", a transition push that ended in a foul ...) but HAS its half and game clock
    # still has a known five: whoever was on the floor at that clock. It's read from the last play-by-play action at or
    # before that moment (substitutions and timeouts at the same clock are skipped -- the clip happened before them).
    # Only the lineup columns; PLAY_CALLS_LINEUP_BY_CLOCK = False turns it off.
    if "lineup" in str(lineup_col) and globals().get("PLAY_CALLS_LINEUP_BY_CLOCK", True):
        _before = out.copy()
        try:
            out = _pl_lineup_by_clock(clips, events, lineup_col, out)
        except Exception as e:
            print(f"  (lineups by game clock not filled for {lineup_col}: {type(e).__name__}: {e})", flush=True)
        # CONFIRMED CHANGE (review of the 10/27 afternoon run: half the lineups the jersey reads contradicted were clips that
        # never matched the play-by-play, so their five came from Synergy's game clock -- which is minutes off on some clips).
        # Such a clip's five now comes from the MATCHED clips right before and after it in the game: the same five on both
        # sides -> that five; different (a substitution in between) -> the clock's five if it's one of the two, else the five
        # of the nearer one. Clips are numbered in game order. PLAY_CALLS_LINEUP_FROM_NEIGHBORS = False = clock only.
        if globals().get("PLAY_CALLS_LINEUP_FROM_NEIGHBORS", True) and "clip_number" in clips.columns:
            try:
                _gk = [c_ for c_ in ("game_date", "game_code") if c_ in clips.columns]
                _valid = lambda v: isinstance(v, str) and v.strip() != ""
                for _g, _gc in (clips.groupby(_gk, dropna=False) if _gk else [(None, clips)]):
                    _ord = _gc.assign(_cn=pd.to_numeric(_gc["clip_number"], errors="coerce")).sort_values("_cn")
                    _ids = list(_ord.index)
                    _cn = list(_ord["_cn"])
                    _good = [j for j, ix in enumerate(_ids) if matched.get(ix, False) and _valid(_before.get(ix))]
                    if not _good:
                        continue
                    for j, ix in enumerate(_ids):
                        if matched.get(ix, False):
                            continue
                        pj = max((g_ for g_ in _good if g_ < j), default=None)
                        nj = min((g_ for g_ in _good if g_ > j), default=None)
                        pv = _before.get(_ids[pj]) if pj is not None else None
                        nv = _before.get(_ids[nj]) if nj is not None else None
                        cands = [v for v in (pv, nv) if _valid(v)]
                        if not cands:
                            continue
                        cv = out.get(ix)
                        if _valid(cv) and cv in cands:
                            continue                      # the clock's five agrees with a neighbor: keep it
                        if pv == nv or len(cands) == 1:
                            out.at[ix] = cands[0]
                        else:
                            dp = abs(_cn[j] - _cn[pj]) if pj is not None else 1e9
                            dn = abs(_cn[nj] - _cn[j]) if nj is not None else 1e9
                            out.at[ix] = pv if dp <= dn else nv
            except Exception as e:
                print(f"  (lineups from neighboring clips not filled for {lineup_col}: {type(e).__name__}: {e})", flush=True)
    return out


_PL_NOT_ACTION = {"sub_in", "sub_out", "timeout", "period_marker", "period_start", "period_end", "game_end"}


def _pl_lineup_by_clock(clips, events, lineup_col, out):
    """Fill `out` (a lineup per clip) for clips with no lineup yet but a half + game clock, from the play-by-play."""
    need = out.isna() | (out.astype(str).str.strip() == "")
    for c in ("period", "time_remaining_seconds", "game_date"):
        if c not in clips.columns or c not in events.columns:
            return out
    t_clip = pd.to_numeric(clips["time_remaining_seconds"], errors="coerce")
    need &= t_clip.notna() & clips["period"].notna()
    if not need.any():
        return out
    ev = events.assign(_t=pd.to_numeric(events["time_remaining_seconds"], errors="coerce"),
                       _o=pd.to_numeric(events["event_order"], errors="coerce") if "event_order" in events.columns
                       else pd.Series(range(len(events)), index=events.index))
    ev = ev[ev["_t"].notna() & ev[lineup_col].notna() & (ev[lineup_col].astype(str).str.strip() != "")]
    if ev.empty:
        return out
    ev = ev.assign(_act=~ev["event_type"].astype(str).isin(_PL_NOT_ACTION) if "event_type" in ev.columns else True)
    groups = {k: g.sort_values(["_t", "_o"], ascending=[True, False]) for k, g in
              ev.groupby([ev["game_date"].astype(str), ev["period"].astype(str)])}
    n = 0
    for i in clips.index[need]:
        g = groups.get((str(clips.at[i, "game_date"]), str(clips.at[i, "period"])))
        if g is None:
            continue
        T = float(t_clip[i])
        # AT the clip's moment: the last ACTION then (subs / timeouts at the same clock come after the play). Otherwise the
        # last event of any kind before it (a sub earlier in the stoppage has happened by then).
        same = g[(g["_t"] == T) & g["_act"]]
        at = same if not same.empty else g[g["_t"] > T]       # the clock counts down: larger = earlier in the half
        if at.empty:
            at = g[g["_t"] == g["_t"].max()]                   # before the half's first event: its starting five
        row = at[at["_t"] == at["_t"].min()].sort_values("_o").iloc[-1]
        out.at[i] = row[lineup_col]
        n += 1
    if n:
        print(f"  Lineups: {n} clip(s) with no matched play-by-play event got their {lineup_col.replace('_', ' ')} "
              f"from the game clock", flush=True)
    return out


def _pl_decode_all(clips, roster_names):
    if clips.empty:
        return clips
    decoded = pd.DataFrame([decode_play_title(t, roster_names) for t in clips["Title"]], index=clips.index)
    out = pd.concat([clips, decoded], axis=1)
    # captured clips with no Title (see _pl_untagged_from_frames): nothing was decoded -- say so plainly
    if "_untagged" in out.columns:
        u = out["_untagged"].fillna(False).astype(bool)
        if u.any():
            for c in decoded.columns:
                out[c] = out[c].astype(object)
                out.loc[u, c] = None
            out.loc[u, "decode_quality"] = "Untagged"
            out.loc[u, "decode_note"] = "no Title yet -- clip captured from the film; tag it in the app's Play review"
    return _pl_split_press_into(_pl_apply_app_tags(out))


# ---- Tags typed in the app (Play review / Film Tagging) are the clip's tags ----------------------------------------------
# CONFIRMED CHANGE (requested: coaches tag games in the app only, not in Synergy's Title field; "build that and everything
# else that you need to make this work better"). Every Title answer saved from the app (data/play_review_saves: "right" =
# the automatic answer shown, "wrong" + a typed answer = that answer) is written onto its clip HERE, before the possession
# split, lineups and every scouting table -- so a clip tagged in the app counts in the play-call, defense, situation and
# game-plan tables exactly like a coach Title:
#   * a clip with no Title gets its fields from the app (tag_format "App"; decode_quality "App tag", or "No call" when only
#     defense was tagged -- the same rule as a defense-only Title)
#   * a clip WITH a coach Title keeps it, except fields a coach corrected in the app (TAG_MODEL_REVIEW_OVERRIDES_TITLE,
#     not prefilled rows -- the same rule the Tag model uses)
# A typed answer is stored in the spelling already in use when it matches one apart from capitals / spaces / punctuation.
# PLAY_CALLS_USE_APP_TAGS = False turns this off.
_PL_APP_FIELDS = ("situation", "formation", "play_call", "primary_action", "defense", "press",
                  "ball_screen_coverage", "offball_coverage", "screen_defender")
_PL_BALL_FAMILY = r"(?:Ball Screen|DHO|Get|Double Drag)"
_PL_NO_PRESS = {"none", "nopress", "no", "nopressure"}


def _pl_ckey_norm(k):
    """Clip key "<date>|<clip number>|<Synergy string>" with the clip number written as a whole number (3, not 3.0)."""
    parts = str(k).split("|", 2)
    if len(parts) < 3:
        return str(k)
    gd, cn, ss = parts
    try:
        f_ = float(cn)
        cn = str(int(f_)) if f_.is_integer() else cn
    except (TypeError, ValueError):
        pass
    return f"{gd}|{cn}|{ss.strip()}"


def _pl_app_answers():
    """{normalized clip key: {field: (answer, prefilled)}} from every saved review, read once per run."""
    cached = globals().get("_pl_app_answers_cache")
    if cached is not None:
        return cached
    by = {}
    try:
        ans = title_review_answers()
        marks = globals().get("_title_review_marks") or {}
        for (ck, f), v in ans.items():
            if f in _PL_APP_FIELDS and str(v or "").strip():
                by.setdefault(_pl_ckey_norm(ck), {})[f] = (str(v).strip(), bool((marks.get((ck, f)) or {}).get("prefilled")))
    except Exception as e:
        print(f"  (app tags not read: {type(e).__name__}: {e})", flush=True)
    globals()["_pl_app_answers_cache"] = by
    return by


def _pl_title_save_ok(d, mtime):
    """Should this Film Tagging / Title save be USED? CONFIRMED CHANGE (coach, about "Take away their go-to set: 5 Out
    Motion -- Marvin Haslett finishes it": "those came from coach checks they did before the Synergy exporting of video
    and our new coach film tracking versions"). Title and Actions answers saved before the tracking reset (the restart
    on the 1920-wide Synergy exports -- inputs/_tracking/_reset.json) are set aside, the same rule the player checks
    already follow, and so is any save whose coach name says it was a test ("CoreyTEST"). Set
    TITLE_CHECKS_BEFORE_RESET = True (play-calls cell) to use the old ones again."""
    if "test" in str(d.get("coach") or "").lower():
        _pl_title_skip_note("test", d)
        return False
    if globals().get("TITLE_CHECKS_BEFORE_RESET", False):
        return True
    try:
        with open(os.path.join(globals().get("TRACK_DIR") or os.path.join(INPUT_DIR, "_tracking"), "_reset.json"), encoding="utf-8") as fh:
            reset_at = pd.Timestamp(json.load(fh)["at"]).tz_convert("UTC")
    except Exception:
        return True                                   # no reset on record: nothing is old
    try:
        t = pd.Timestamp(d.get("saved"))
        if pd.isna(t):
            raise ValueError("no saved time")
        t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    except Exception:
        t = pd.Timestamp(mtime or 0, unit="s", tz="UTC")
    if t < reset_at:
        _pl_title_skip_note("old", d)
        return False
    return True


def _pl_title_skip_note(kind, d):
    """Say once per run which saves were set aside (and why)."""
    seen = globals().setdefault("_pl_title_skipped", {})
    k = (kind, d.get("game"), d.get("coach"), d.get("saved"))
    if k in seen:
        return
    seen[k] = True
    if not globals().get("_pl_title_skip_said"):
        globals()["_pl_title_skip_said"] = True
        print("  Film Tagging: answers saved before the tracking reset, and test saves, are set aside "
              "(TITLE_CHECKS_BEFORE_RESET = True uses the old ones again):", flush=True)
    print(f"    - {d.get('game')} by {d.get('coach') or 'unknown coach'}, saved {d.get('saved')} -- "
          + ("a test save" if kind == "test" else "before the restart on the Synergy exports"), flush=True)


_pl_title_skipped, _pl_title_skip_said = {}, False   # reset each run, so the set-aside list prints once per run


def _pl_app_actions():
    """{normalized clip key: [action rows in order]} from Film Tagging's Actions tables (saves' "actions"), latest save of a
    clip wins (a save that emptied a clip's table clears it). Each row: action (DHO, PC5, Pistol, Over, PC2, 77, Ram or
    typed), trigger (the offensive player who starts it), trigger_action (Cobra, Fox, ..., Use / Reject / Split Ball Screen),
    screener, screener_action (Roll, Pop, ...), coverage, screen_defender, prefilled. A cell can hold several answers
    joined with " / " (the app lets a coach pick more than one or type their own). CONFIRMED CHANGE (requested: several actions in one play -- e.g. two ball screens -- recorded separately)."""
    cached = globals().get("_pl_app_actions_cache")
    if cached is not None:
        return cached
    docs = []
    try:
        for f in _review_files(_play_review_file_saves()):
            d = _review_doc(f)
            if d is not None and (d.get("actions") or d.get("actions_cleared")) and _pl_title_save_ok(d, os.path.getmtime(f)):
                docs.append((str(d.get("saved", "")), os.path.getmtime(f), d))
    except Exception as e:
        print(f"  (app actions not read: {type(e).__name__}: {e})", flush=True)
    by, coach_edited = {}, set()
    for _s, _m, d in sorted(docs, key=lambda x: (x[0], x[1])):
        this = {}
        for a in d.get("actions") or []:
            this.setdefault(_pl_ckey_norm(a.get("clip_key")), []).append(a)
        for ck, rows in this.items():
            # an untouched (prefilled) table never replaces one a coach edited in an earlier save (see title_review_answers)
            if all(a.get("prefilled") for a in rows) and ck in coach_edited:
                continue
            # requested: an untouched automatic row with NO action (only a coverage, screener ...) wasn't confirmed -- left out
            if all(a.get("prefilled") for a in rows):
                rows = [a for a in rows if str(a.get("action") or "").strip()]
                if not rows:
                    continue
            if not all(a.get("prefilled") for a in rows):
                coach_edited.add(ck)
            by[ck] = sorted(rows, key=lambda a: int(a.get("order") or 0))
        for ck in d.get("actions_cleared") or []:
            by.pop(_pl_ckey_norm(ck), None)
    globals()["_pl_app_actions_cache"] = by
    return by


def _pl_cov_entries(detail):
    if detail is None or (isinstance(detail, float) and pd.isna(detail)):
        return []
    return [x.strip() for x in str(detail).split("|") if x.strip() and x.strip().lower() not in ("nan", "none")]


# Film Tagging action names -> the screen family the coverage tables read ("Ball Screen: Drop (def #3)"). The family
# name sits right before the colon -- 53's labels, 54's screen check and the screen-coverage table all read it there.
_PL_APP_BALL_RX = re.compile(r"ball screen|p&r|pick|\bget\b|drag|pistol|\b77\b|\bram\b|zoom|ricky", re.I)
_PL_APP_DHO_RX = re.compile(r"\bdho\b|hand ?-?off", re.I)
_PL_APP_DOWN_RX = re.compile(r"\bpc5\b|down ?screen", re.I)
_PL_APP_OFFBALL_NAMES = ("Down Screen", "Flare", "Stagger", "Up Screen", "Pin Down", "Back Screen", "Cross Screen", "UCLA",
                         "Screen the Screener", "Double/Stagger Screen")


def _pl_app_cov_family(coverage):
    """'Drop' -> 'ball', 'Top Lock' -> 'offball', 'Switch' -> 'either', unknown -> None (by coverage NAME)."""
    key = re.sub(r"[^a-z0-9]+", "", str(coverage or "").lower())
    for table, fam in ((globals().get("_PT_OFFBALL_COVERAGE") or {}, "offball"), (globals().get("_PT_BALL_COVERAGE") or {}, "ball"),
                       (globals().get("_PT_EITHER_COVERAGE") or {}, "either")):
        for code, val in table.items():
            if key and (key == re.sub(r"[^a-z0-9]+", "", str(val[0]).lower()) or key == re.sub(r"[^a-z0-9]+", "", code)):
                return fam
    return None


def _pl_app_screen_label(x):
    """The screen a Film Tagging action row's coverage answered, named the way the Title decoder names it."""
    act, trg = str(x.get("action") or ""), str(x.get("trigger_action") or "")
    fam = _pl_app_cov_family(x.get("coverage"))
    ball = fam == "ball" or (fam != "offball" and bool(_PL_APP_BALL_RX.search(f"{act} {trg}") or _PL_APP_DHO_RX.search(act)))
    if ball:
        if _PL_APP_DHO_RX.search(act):
            return "DHO"
        for nm in ("Get", "Double Drag"):
            if act.strip().lower() == nm.lower():
                return nm
        return "Ball Screen"
    for nm in _PL_APP_OFFBALL_NAMES:
        if act.strip().lower() == nm.lower():
            return nm
    if _PL_APP_DOWN_RX.search(act):
        return "Down Screen"
    if fam == "offball" or re.search(r"\bover\b|screen ?away", act, re.I):   # Over = pass to the 5, screen away
        return "Off-ball screen"
    return "Screen"


def _pl_unskip_match(r):
    """Does PLAY_TAG_UNSKIP put this clip back into Film Tagging? "all" = every skipped clip; "<game>" = that game's;
    "<game> <clip #>" = one clip (the same way PLAY_TAG_REOPEN names a play)."""
    req = globals().get("PLAY_TAG_UNSKIP") or []
    req = [req] if isinstance(req, str) else list(req)
    gc, n = str(r.get("game_code") or ""), r.get("clip_number")
    for q in (str(x).strip() for x in req if str(x).strip()):
        if q.lower() == "all":
            return True
        m = re.match(r"^(.*?)\s+#?(\d+)$", q)
        if m and m.group(1).strip():
            try:
                if m.group(1).strip().lower() in gc.lower() and int(float(n)) == int(m.group(2)):
                    return True
            except (TypeError, ValueError):
                continue
        elif q.lower() in gc.lower():
            return True
    return False


# CONFIRMED CHANGE (requested 12/3: "It is breaking apart currently '2-2-1 Press Into 2-3 Zone' and '2-3 Zone'. The first part
# of that is the press that the team ran and the second part is the half-court defense that they ran"). A defense tagged
# "<press> into <half-court defense>" (typed in a Title or picked / typed in Film Tagging's Defense list) is TWO answers: the
# press is the clip's press (defense_press = True, defense_press_formation = "2-2-1 Press"), the half-court defense is its
# defense ("2-3" -> "2-3 Zone", "Man" -> "Man-to-Man"). So "2-2-1 Press Into 2-3" counts as 2-3 Zone in every base-defense
# number, and as a 2-2-1 press in every press number. The words as tagged are kept in `defense_as_tagged`.
_PL_INTO_RX = re.compile(r"^\s*(.+?)\s+(?:into|in to|->|=>|>)\s+(.+?)\s*$", re.I)


def _pl_half_court_name(v, known):
    """'2-3' / '2-3 zone' / 'man' / 'M2M' -> the spelling the data already uses ('2-3 Zone', 'Man-to-Man')."""
    t = re.sub(r"\s+", " ", str(v)).strip()
    low = t.lower()
    if re.fullmatch(r"(m2m|man|man to man|man-to-man|mtm)", low):
        t = "Man-to-Man"
    else:
        m = re.fullmatch(r"(\d)\s*-\s*(\d)(?:\s*-\s*(\d))?(?:\s*zone)?", low)
        if m:
            t = "-".join(g for g in m.groups() if g) + " Zone"
    k = re.sub(r"[^a-z0-9]+", "", t.lower())
    return known.get(k, t)


def _pl_split_press_into(df):
    if df is None or df.empty or "defense_type" not in df.columns:
        return df
    src = df["defense_formation"] if "defense_formation" in df.columns else df["defense_type"]
    hit = src.astype(str).str.contains(r"\b(?:into|in to)\b|->|=>", case=False, regex=True, na=False)
    if not hit.any():
        return df
    df = df.copy()
    for c in ("defense_as_tagged", "defense_press_formation"):
        if c not in df.columns:
            df[c] = None
    known = {}
    for v in pd.concat([df["defense_type"], src]).dropna().astype(str):
        if not _PL_INTO_RX.match(v):
            known.setdefault(re.sub(r"[^a-z0-9]+", "", v.lower()), v)
    n = 0
    for i in df.index[hit]:
        raw = str(src.at[i])
        m = _PL_INTO_RX.match(raw)
        if not m:
            continue
        press, half = m.group(1).strip(), _pl_half_court_name(m.group(2), known)
        if not re.search(r"\b(press|trap|run\s*&?\s*jump)\b", press, re.I):
            press = press + " Press"
        press = re.sub(r"\bpress\b", "Press", press, flags=re.I)
        df.at[i, "defense_as_tagged"] = raw
        df.at[i, "defense_type"] = half
        if "defense_formation" in df.columns:
            df.at[i, "defense_formation"] = half
        df.at[i, "defense_press"] = True
        _pf = df.at[i, "defense_press_formation"]
        if not (isinstance(_pf, str) and _pf.strip() and _pf.lower() != "nan"):
            df.at[i, "defense_press_formation"] = press
        n += 1
    if n:
        print(f"  Press into a half-court defense: {n} clip(s) split into the press and the defense -- e.g. "
              + ", ".join(f"'{a}' -> {b} + {c}" for a, b, c in
                          df.loc[hit, ["defense_as_tagged", "defense_type", "defense_press_formation"]]
                          .dropna().drop_duplicates("defense_as_tagged").head(4).itertuples(index=False, name=None)),
              flush=True)
    return df


def _pl_apply_app_tags(out):
    if out.empty or not globals().get("PLAY_CALLS_USE_APP_TAGS", True):
        return out
    by = _pl_app_answers()
    _skipped = globals().get("_title_review_skips")
    if _skipped is None:
        title_review_answers()                                   # fills _title_review_skips as well
        _skipped = globals().get("_title_review_skips") or set()
    # a whole game a coach skipped = every clip of it skipped (see title_review_answers)
    _gskipped = globals().get("_title_review_game_skips") or set()
    _gkey = lambda r: re.sub(r"\s+", " ", f"{r.get('game_date')}|{r.get('game_code')}").strip().lower()   # noqa: E731
    if not by and not _pl_app_actions() and not _skipped and not _gskipped:
        return out
    out = out.copy()
    if "skipped" not in out.columns:
        out["skipped"] = False
    norm = lambda x: re.sub(r"[^a-z0-9#]+", "", str(x).lower())
    blank = lambda v: v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() in ("", "None", "nan")
    col_of = {"situation": "play_situation", "formation": "play_formation", "play_call": "play_set", "play_call_sub": "play_call_sub",
              "primary_action": "primary_action", "defense": "defense_formation", "press": "defense_press_formation"}
    vocab = {f: {} for f in col_of}
    for f, c in col_of.items():
        if c in out.columns:
            for v in out[c].dropna().astype(str):
                vocab[f].setdefault(norm(v), v)
    canon = lambda f, v: vocab.get(f, {}).get(norm(v), v)
    for c in ("situation_source", "play_actions", "trigger_actions", "screener_actions", "action_players", "action_results",
              "screen_taggers", "coverage_detail", "defense_coverage", "tag_format", "play_title",
              "decode_note", "defense_type", "defense_press", "play_call", "play_series", "play_call_default"):
        if c not in out.columns:
            out[c] = None
    override = globals().get("TAG_MODEL_REVIEW_OVERRIDES_TITLE", True)
    n_new = n_fix = 0
    acts_by = _pl_app_actions()
    _num_of = {}
    for _team, _bk in (_pl_jersey_book() if "_pl_jersey_book" in globals() else {}).items():
        for _j, _nm in _bk.items():
            _num_of.setdefault(norm(_nm), _j)

    def _jer(v, first=False):
        # player name(s) -> jersey(s); a cell can name several players ("Smith / Jones" -> "3/24")
        js = [j for j in (_num_of.get(norm(p_)) for p_ in re.split(r"\s*/\s*", str(v or "")) if p_.strip()) if j]
        return (js[0] if js else None) if first else ("/".join(js) or None)
    n_multi = 0
    _n_skip = _n_gskip = 0
    for idx, r in out.iterrows():
        _ck = _pl_ckey_norm(f"{r.get('game_date')}|{r.get('clip_number')}|{r.get('synergy_string')}")
        # CONFIRMED BUG (fixed 12/4: the "Attack Olivet's Hardy, Richardson, Kretschman combo" key lost its "Olivet allows 1.04
        # PPP" bullet). "Skip this whole game" marked EVERY clip of the game skipped -- the clips the coaches had already
        # tagged too -- and a skipped clip is left out of every table. Coaches skip a game when they are DONE with it
        # (HardinSimmons@Olivet: 144 plays tagged, 20 left), so its tagged plays vanished from the briefs. A whole-game skip
        # now covers only the clips still to tag: no coach Title, no answer and no Actions saved in the app.
        _gsk = (_gkey(r) in _gskipped and _ck not in _skipped
                and (r.get("decode_quality") == "Untagged" or blank(r.get("play_title")))
                and not by.get(_ck) and not acts_by.get(_ck))
        if (_ck in _skipped or _gsk) and not _pl_unskip_match(r):
            out.at[idx, "skipped"] = True
            _n_skip += 1
            _n_gskip += int(_ck not in _skipped)
        a = by.get(_ck) or {}
        untagged = r.get("decode_quality") == "Untagged" or blank(r.get("play_title"))
        # the play's Actions table (Film Tagging): used like the answers -- always on an untagged clip, on a coach-Titled
        # clip only when a coach changed it
        _acts = [x for x in (acts_by.get(_ck) or []) if x.get("action") or x.get("coverage") or x.get("screener_action")
                 or x.get("trigger") or x.get("trigger_action") or x.get("result") or x.get("screen_defender")
                 or any(any(p_.get(k_) for k_ in ("offense", "offense_did", "defender", "defender_did"))
                        for p_ in (x.get("players") or []) if isinstance(p_, dict))]
        if _acts and not untagged and (not override or all(x.get("prefilled") for x in _acts)):
            _acts = []
        if not a and not _acts:
            continue
        use = {f: canon(f, v) for f, (v, pre) in a.items() if untagged or (override and not pre)}
        if not untagged:
            # a coach-Titled clip: only fields the app answer actually changes
            cur = {"situation": r.get("play_situation"), "formation": r.get("play_formation"), "play_call": r.get("play_set"),
                   "play_call_sub": r.get("play_call_sub"),
                   "primary_action": r.get("primary_action"), "defense": r.get("defense_formation"),
                   "press": r.get("defense_press_formation") if r.get("defense_press") in (True, "True", "true") else "None"}
            use = {f: v for f, v in use.items() if f not in cur or norm(cur[f]) != norm(v)}
        if not use and not _acts:
            continue
        def put(c, v, _i=idx):
            out.at[_i, c] = v
        if "situation" in use:
            put("play_situation", use["situation"])
            put("situation_source", "Tag")
        if "formation" in use:
            put("play_formation", use["formation"])
        if "play_call" in use:
            put("play_set", use["play_call"])
        if "play_call_sub" in use:            # (12/2) Play Call Subcategory from Film Tagging
            put("play_call_sub", use["play_call_sub"])
        if "primary_action" in use:
            put("primary_action", use["primary_action"])
            if blank(out.at[idx, "play_actions"]):
                put("play_actions", use["primary_action"])
        if "defense" in use:
            put("defense_formation", use["defense"])
            put("defense_type", use["defense"])
        if "press" in use:
            if norm(use["press"]) in _PL_NO_PRESS:
                put("defense_press", False)
                put("defense_press_formation", None)
            else:
                put("defense_press", True)
                put("defense_press_formation", None if norm(use["press"]) == "press" else use["press"])
                if blank(out.at[idx, "defense_formation"]):
                    put("defense_formation", "Man-to-Man")      # coaches: presses fall back into man
                    put("defense_type", "Man-to-Man")
        elif untagged and blank(out.at[idx, "defense_press"]) and ("defense" in use):
            put("defense_press", False)
        for f in ("ball_screen_coverage", "offball_coverage"):
            if f in use and _PL_NO_COV_RX.match(str(use[f])):
                use.pop(f)                                # "No screens": nothing to record as a coverage
        if any(f in use for f in ("ball_screen_coverage", "offball_coverage", "screen_defender")):
            ent = _pl_cov_entries(out.at[idx, "coverage_detail"])
            for f, fam_rx, label in (("ball_screen_coverage", _PL_BALL_FAMILY, "Ball Screen"),
                                     ("offball_coverage", r"(?!" + _PL_BALL_FAMILY + r")[^:]+", "Off-ball screen")):
                if f not in use:
                    continue
                i_ = next((i for i, e in enumerate(ent) if re.match(fam_rx + r"\s*:", e)), None)
                if i_ is None:
                    ent.append(f"{label}: {use[f]}")
                else:
                    scr, rest = ent[i_].split(":", 1)
                    jer = re.search(r"\(def #\d{1,2}\)", rest)
                    ent[i_] = f"{scr}: {use[f]}" + (f" {jer.group(0)}" if jer else "")
            m_ = re.search(r"#?\s*(\d{1,2})", str(use.get("screen_defender") or ""))
            if m_ and ent:
                ent[0] = re.sub(r"\s*\(def #\d{1,2}\)", "", ent[0]) + f" (def #{m_.group(1)})"
            put("coverage_detail", " | ".join(ent))
            put("defense_coverage", " | ".join(dict.fromkeys(re.sub(r"\s*\(def #\d{1,2}\)", "", e.split(":", 1)[1]).strip()
                                                               for e in ent if ":" in e)))
        if _acts:
            # every action, in order: play_actions lists them all, and each one the defense covered is its own coverage
            # entry ("Ball Screen: Drop (def #3)") -- so two ball screens count twice in the screen-coverage tables
            _names = [canon("primary_action", x["action"]) for x in _acts if x.get("action")]
            if _names:
                put("play_actions", " | ".join(_names))
                put("primary_action", _names[0])
            # requested: what started each action -- the trigger player and what he did (Cobra, Fox, Use Ball Screen, ...),
            # one entry per action that has one, in order: "Pistol (#3): Use Ball Screen | DHO (#5): Snake"
            _ta = []
            for x in _acts:
                if x.get("trigger_action") or x.get("trigger"):
                    _tn = _jer(x.get("trigger"))
                    _ta.append(f"{x.get('action') or 'Action'}" + (f" (#{_tn})" if _tn else "")
                               + f": {x.get('trigger_action') or 'Trigger'}")
            if _ta:
                put("trigger_actions", " | ".join(_ta))
            # requested: what the screener did (Roll, Pop, Slip, ...) -- one entry per action that has one, in order:
            # "Ball Screen (#32): Roll | Ball Screen (#4): Pop"
            _sa = []
            for x in _acts:
                if x.get("screener_action"):
                    _sn = _jer(x.get("screener"))
                    _sa.append(f"{x.get('action') or 'Screen'}" + (f" (#{_sn})" if _sn else "") + f": {x['screener_action']}")
            if _sa:
                put("screener_actions", " | ".join(_sa))
            # CONFIRMED CHANGE (requested: Film Tagging's Players table -- one row per matchup: the role, the offensive player
            # and what he did, the defender guarding him and what HE did). Every player row of every action, in order, as
            # JSON (action_players) -- read by the action reads table (uww_action_reads), offense AND defense; and what
            # came of each action (action_results: "Pistol: Kick-out 3 | Ram: Shot at the rim"). Saves from before the
            # Players table have no player rows: their trigger / screener fields stand in for them.
            _ap = []
            for x in _acts:
                _prs = x.get("players")
                if not isinstance(_prs, list):
                    _prs = [{"role": "Ball handler (trigger)", "offense": x.get("trigger"), "offense_did": x.get("trigger_action")},
                            {"role": "Screener", "offense": x.get("screener"), "offense_did": x.get("screener_action"),
                             "defender": x.get("screen_defender")}]
                for p_ in _prs:
                    if not isinstance(p_, dict) or not any(p_.get(k_) for k_ in ("offense", "offense_did", "defender",
                                                                                   "defender_did")):
                        continue
                    _ap.append({"order": x.get("order"), "action": x.get("action"), "role": p_.get("role"),
                                "offense": p_.get("offense"), "offense_jersey": _jer(p_.get("offense"), first=True),
                                "offense_did": p_.get("offense_did"),
                                "defender": p_.get("defender"), "defender_jersey": _jer(p_.get("defender"), first=True),
                                "defender_did": p_.get("defender_did")})
            if _ap:
                put("action_players", json.dumps(_ap, ensure_ascii=False))
            _rs = [f"{x.get('action') or 'Action'}: {x['result']}" for x in _acts if x.get("result")]
            if _rs:
                put("action_results", " | ".join(_rs))
            # each coverage as its own entry, named by screen family the way the Title decoder writes it
            # ("Ball Screen: Drop (def #3)") so the coverage tables and the tag model read app tags like Titles
            _ent = []
            for x in _acts:
                if not x.get("coverage") or _PL_NO_COV_RX.match(str(x.get("coverage"))):
                    continue                              # none, or the coach typed "No screens" (no screen to cover)
                _dn = _jer(x.get("screen_defender"), first=True)
                _ent.append(f"{_pl_app_screen_label(x)}: {x['coverage']}" + (f" (def #{_dn})" if _dn else ""))
            # CONFIRMED CHANGE (requested: Film Tagging's Tagger column -- "the defender that helps on the screen actions" --
            # in the screen-defense tables, "so you can see who helps most and how often"): every tagger of every action,
            # with the screen and the coverage it helped on, as JSON (screen_taggers) -> uww_screen_taggers below
            _tg = []
            for x in _acts:
                for _nm in [p_.strip() for p_ in str(x.get("tagger") or "").split(" / ") if p_.strip()]:
                    _mj = re.match(r"^#(\d{1,2})\b\s*(.*)$", _nm)
                    _tg.append({"screen": _pl_app_screen_label(x), "coverage": x.get("coverage") or None,
                                "jersey": _mj.group(1) if _mj else _jer(_nm, first=True),
                                "name": (_mj.group(2) if _mj else _nm) or None})
            if _tg:
                put("screen_taggers", json.dumps(_tg, ensure_ascii=False))
            if _ent:
                put("coverage_detail", " | ".join(_ent))
                put("defense_coverage", " | ".join(dict.fromkeys(str(x["coverage"]) for x in _acts if x.get("coverage")
                                                                 and not _PL_NO_COV_RX.match(str(x.get("coverage"))))))
            if len(_acts) > 1:
                n_multi += 1
            if not use:
                if _names:
                    use = {"primary_action": _names[0]}
                elif any(x.get("trigger_action") or x.get("trigger") or x.get("screener_action") for x in _acts):
                    use = {"offense_action": True}
                else:
                    use = {"ball_screen_coverage": _acts[0].get("coverage")}
        # the play call and series, named the way the Title decoder names them
        offense = any(f in use for f in ("formation", "play_call", "primary_action", "offense_action")) or not untagged
        sit = out.at[idx, "play_situation"]
        if offense and blank(sit):
            put("play_situation", "Half court")
            sit = "Half court"
        oob = next((w for w in ("BLOB", "SLOB") if str(sit or "").upper().startswith(w)), None)
        call = out.at[idx, "play_set"]
        if str(sit or "") == "Transition":
            # requested: no set call on a purely transition possession -- an automatic (prefilled) play call / formation
            # the coach left untouched is dropped; one he picked himself is kept (that possession flowed into a set)
            _pre = lambda f_: f_ in use and bool((a.get(f_) or (None, False))[1])
            if _pre("play_call"):
                call = None
                for _c in ("play_set", "play_call", "play_series"):
                    put(_c, None)
            if _pre("formation"):
                put("play_formation", None)
        if blank(call) and offense and str(sit or "") != "Transition":
            call = "Motion"                               # staff default when no play call is tagged
            put("play_set", call)
            put("play_call_default", True)
        form = out.at[idx, "play_formation"]
        if not blank(call):
            base = f"{form} {call}" if not blank(form) and call == "Motion" else call
            put("play_call", f"{oob} {base}" if oob else base)
            put("play_series", oob or call)
        flds = ", ".join(sorted(use))
        if untagged:
            n_new += 1
            put("tag_format", "App")
            put("decode_quality", "App tag" if any(f in use for f in ("formation", "play_call", "primary_action")) else "No call")
            put("decode_note", f"tagged in the app ({flds})")
            off_txt = " ".join(str(x) for x in (None if blank(sit) or str(sit) == "Half court" else sit,
                                                  None if blank(form) else form, None if blank(call) else call) if x)
            dpress = out.at[idx, "defense_press_formation"] if out.at[idx, "defense_press"] is True else None
            def_txt = " - ".join(str(x) for x in (dpress, out.at[idx, "defense_formation"]) if not blank(x))
            cov_txt = out.at[idx, "defense_coverage"]
            put("play_title", "[app] " + (off_txt or "defense") + (f": {def_txt}" if def_txt else "")
                + (f" ({cov_txt})" if not blank(cov_txt) else ""))
        else:
            n_fix += 1
            note = str(out.at[idx, "decode_note"] or "")
            put("decode_note", (note + "; " if note else "") + f"corrected in the app ({flds})")
    if _n_skip or (_skipped and globals().get("PLAY_TAG_UNSKIP")):
        _back = len(_skipped) - _n_skip
        print(f"  Skipped in the app: {_n_skip} clip(s) the coaches marked \"skip\" -- not tagged and not offered again, but still counted as possessions in every table"
              + (f" ({_n_gskip} of them from {len(_gskipped)} whole game(s) skipped)" if _n_gskip else "")
              + (f"; {_back} put back by PLAY_TAG_UNSKIP" if _back > 0 else ""), flush=True)
    if n_new or n_fix:
        print(f"  App tags: {n_new} clip(s) tagged in the app (no Title) and {n_fix} coach Title(s) corrected in the app "
              f"-- used in every play-call table like a Title"
              + (f"; {n_multi} play(s) with more than one action recorded" if n_multi else ""), flush=True)
    return out


def _pl_attach(events, clips):
    """Write the decoded fields onto matched events. An existing play_call (from a coach recap) is kept
    where this file has nothing for that event."""
    events = events.copy()
    for col in _PL_EVENT_COLS:
        if col not in events.columns:
            events[col] = None
    matched = clips[clips["event_index"].notna()]
    for _, c in matched.iterrows():
        idx = c["event_index"]
        for col in _PL_EVENT_COLS:
            src = "decode_quality" if col == "play_decode_quality" else col
            val = c.get(src)
            if val is not None and not (isinstance(val, float) and pd.isna(val)) and val != "":
                events.at[idx, col] = val
    return events


# ---- Shot clock, estimated from the game clock (no shot-clock column exists in the play-by-play) --------
# CONFIRMED CHANGE (requested): estimated from when each possession started and when it ended, using NCAA
# men's basketball rules (Division III plays the same shot clock as D1/D2): 30 seconds on any change of
# possession -- a make, a turnover, a defensive rebound, the last free throw of a trip, the start of a
# period -- and a 20-second reset when the SAME team keeps the ball off its own offensive rebound (the
# 2019-20 NCAA rule change). There is no shot-clock column to read, so this reconstructs the clock's state
# at every event by walking each game/period in order and tracking whose possession it is and when that
# possession began; the game-clock reading at the moment a possession starts stands in for the shot-clock
# reset, and the moment of the matched event (usually the shot or turnover) gives the reading it ended at.
# This is an ESTIMATE, not a read of an actual shot-clock display -- see decode_note-style caveats below on
# where it can be off, and _SC_QUALITY_NOTE, exported alongside the numbers.
_SC_END_TEAM_EVENTS = {"made_shot", "turnover"}       # possession moves to the other team immediately
_SC_MISS_EVENTS = {"missed_shot", "free_throw_missed"}  # possession is undecided until the rebound
_SC_OFF_REBOUND = {"rebound_offensive", "team_deadball_rebound_offensive"}   # same team keeps it -- reset to 20
_SC_DEF_REBOUND = {"rebound_defensive", "team_deadball_rebound_defensive"}   # ball changes hands -- reset to 30
_SC_FT_MADE = {"free_throw_made"}                      # treated as ending the trip -- see the caveat below
_SC_QUALITY_NOTE = (
    "Estimated from the game clock using NCAA men's shot-clock rules (30 sec on a change of possession, "
    "20 sec after an offensive rebound), not read from an actual shot-clock display. A possession is timed from "
    "the moment the previous one ended (made basket, turnover, defensive rebound or last free throw) -- the "
    "inbound itself is a second or two later. Substitutions, timeouts and fouls don't restart it; every free "
    "throw of a trip carries the time used when the foul happened. 0 seconds is real on putbacks and on free "
    "throws in the same second as a change of possession."
)


def estimate_shot_clock(events):
    """Returns (shot_clock_used, shot_clock_max) as two Series aligned to `events`' index -- seconds run off
    the shot clock when each event happened, and the reset ceiling (30 or 20) that applied to the
    possession it happened during. None where the game clock or event type is missing.

    CONFIRMED BUG (fixed; the coach-review workbook showed 101 of 154 matched clips at 0 seconds used). Two causes:
      1. The play-by-play never records the moment a possession BEGINS, and a new possession was started at its own
         first recorded event (usually the shot / turnover / foul being measured) -> 0 seconds. A possession now
         starts when the previous one ENDED: the made basket, turnover, defensive rebound or LAST free throw.
      2. Any event by the other team -- a substitution, timeout, a defensive foul -- was taken as a possession change
         and restarted the clock. Only events that show who HAS the ball (shots, free throws, turnovers, rebounds,
         assists) decide possession now; subs, timeouts, fouls, steals and blocks never restart it."""
    used = pd.Series([None] * len(events), index=events.index, dtype=object)
    cmax = pd.Series([None] * len(events), index=events.index, dtype=object)
    if events.empty or "team" not in events.columns:
        return used, cmax
    ev = events[events["time_remaining_seconds"].notna() & events["event_type"].notna()].sort_values("event_order")
    if ev.empty:
        return used, cmax
    offense_events = {"made_shot", "missed_shot", "free_throw_made", "free_throw_missed", "turnover"}
    for _keys, grp in ev.groupby(GAME_KEYS + ["period"], dropna=False):
        poss_team, poss_start, poss_max = None, None, 30
        last_end = None                              # clock when the last possession ended (the next one starts here)
        last_shot = (None, None)                     # (clock, seconds used) of the last made shot -- for its assist
        trip = (None, None)                          # (clock, seconds used) when a free-throw trip began (the foul)
        for idx, row in grp.sort_values("event_order").iterrows():
            et, clock, team = row["event_type"], float(row["time_remaining_seconds"]), row.get("team")
            if et == "period_marker":
                poss_team, poss_start, poss_max, last_end = None, None, 30, clock
                continue
            if last_end is None:
                last_end = clock                     # first event of the period we can see
            in_trip = trip[0] == clock and (et in _SC_FT_MADE or et in _SC_MISS_EVENTS and et.startswith("free_throw")
                                            or et.startswith("team_deadball"))
            if in_trip:
                # between free throws of one trip: the dead-ball "rebound" is bookkeeping, not a new shot clock
                used.at[idx] = trip[1]
                cmax.at[idx] = poss_max if poss_start is not None else 30
                last_ft_ = et in _SC_FT_MADE and (pd.isna(row.get("ft_num")) or pd.isna(row.get("ft_total"))
                                                  or row.get("ft_num") == row.get("ft_total"))
                if last_ft_:
                    poss_team, poss_start, poss_max, last_end = None, None, 30, clock
                continue
            if et in _SC_DEF_REBOUND and isinstance(team, str):
                poss_team, poss_start, poss_max = team, clock, 30
            elif et in _SC_OFF_REBOUND and isinstance(team, str):
                poss_team, poss_start, poss_max = team, clock, 20
            elif et in offense_events and isinstance(team, str) and team != poss_team:
                # this team has the ball: its possession began when the previous one ended
                poss_team, poss_start, poss_max = team, last_end, 30
            elapsed = None
            if et == "assist" and last_shot[0] == clock:
                elapsed = last_shot[1]               # the pass that set up the basket: same moment as the basket
            elif poss_start is not None:
                elapsed = min(max(poss_start - clock, 0.0), poss_max)
            elif last_end is not None:
                # nobody has recorded the ball yet (a foul, steal, timeout before the offense's first event):
                # the clock has been running since the last possession ended
                elapsed = min(max(last_end - clock, 0.0), 30.0)
            used.at[idx] = elapsed
            cmax.at[idx] = poss_max if poss_start is not None else (30 if elapsed is not None else None)
            if et == "made_shot":
                last_shot = (clock, elapsed)
            if et.startswith("free_throw") and trip[0] != clock:
                trip = (clock, elapsed)              # first free throw of the trip: the time used at the foul
            last_ft = et in _SC_FT_MADE and (pd.isna(row.get("ft_num")) or pd.isna(row.get("ft_total"))
                                              or row.get("ft_num") == row.get("ft_total"))
            if et in _SC_END_TEAM_EVENTS or last_ft:
                poss_team, poss_start, poss_max, last_end = None, None, 30, clock
            elif et in _SC_DEF_REBOUND:
                last_end = clock
            # missed shots / missed free throws: the possession stays open until the rebound
    return used, cmax


for _sc_df_name in ("pbp_events", "pbp_events_upcoming"):
    _sc_df = globals()[_sc_df_name]
    if not _sc_df.empty:
        _sc_used, _sc_max = estimate_shot_clock(_sc_df)
        _sc_df["shot_clock_used"] = _sc_used
        _sc_df["shot_clock_max"] = _sc_max
        globals()[_sc_df_name] = _sc_df

# ---- Personnel grouping TYPE (two bigs / base five / small-ball), not the literal 5-man unit -------------
# CONFIRMED CHANGE (requested): the literal on-court lineup is already broken out, player by player, in
# Top Lineups -- Personnel Grouping Tendencies should instead pool tendencies across every lineup that
# shares a personnel PROFILE (how many traditional bigs are on the floor), the way a coach actually talks
# about it ("their two-big lineup runs more post touches"), not repeat the same five names again.
#
# "Big" here means one of a team's two highest-rebounding players by tagged rebounds in the play-by-play --
# a self-contained stand-in for position/height that needs nothing beyond the play-by-play already built.
# It's an approximation (a high-rebounding wing could get swept in, and a team's true second big could be
# a close third) -- good enough to separate a traditional frontcourt from a small-ball group, not a
# roster-accurate positional breakdown.
_PG_TYPE_LABELS = ("Two-big lineup", "Base five (one big)", "Small / shooting five (no true big)")
_PG_REBOUND_EVENTS = ["rebound_offensive", "rebound_defensive", "team_deadball_rebound_offensive",
                      "team_deadball_rebound_defensive"]


def _pg_rebound_leaders(events, team_label, top_n=2):
    if events.empty or "team" not in events.columns or not team_label:
        return set()
    reb = events[(events["team"] == team_label) & events["event_type"].isin(_PG_REBOUND_EVENTS)
                & events["player"].notna()]
    if reb.empty:
        return set()
    return set(reb["player"].value_counts().head(top_n).index)


def _pg_grouping_type(lineup_str, bigs_set):
    if not lineup_str or not bigs_set or not isinstance(lineup_str, str):
        return None
    members = [p.strip() for p in lineup_str.split(",") if p.strip()]
    if not members:
        return None
    n_big = sum(1 for m in members if m in bigs_set)
    return _PG_TYPE_LABELS[0] if n_big >= 2 else _PG_TYPE_LABELS[1] if n_big == 1 else _PG_TYPE_LABELS[2]


_pg_uww_bigs = _pg_rebound_leaders(pbp_events, _PL_UWW)
_pg_opp_bigs = _pg_rebound_leaders(pbp_events_upcoming, upcoming_opponent_short)

# ---- Granular grouping labels from real roster positions (requested) ---------------------------------
# "Two bigs / one big / no big" is coarse -- it can't tell a three-guard look from a four-guard one. The
# roster-page scrape now supplies each player's listed position, so a lineup can be described the way a coach
# says it out loud: "3G-1W-1B". Guard/Wing/Big is the grouping that survives FastScout's position strings
# ("G", "G/F", "F/C", "W"); the first letter decides, with F treated as a wing only when paired with a guard.
# Falls back to the rebound-based two-big/one-big/no-big label for a team with no roster positions on file,
# so nothing depends on the scrape having run.
_PG_POS_GROUP = {"G": "G", "W": "W", "F": "W", "C": "B"}


def _pg_position_map():
    ros = globals().get("live_rosters")
    out = {}
    if ros is None or getattr(ros, "empty", True) or "position" not in ros.columns:
        return out
    for _, r in ros.iterrows():
        pos = str(r.get("position") or "").strip().upper()
        if not pos:
            continue
        first, parts = pos[0], [p for p in re.split(r"[/-]", pos) if p]
        group = _PG_POS_GROUP.get(first, "W")
        if first == "F":
            group = "B" if any(p.startswith("C") for p in parts) else "W"
        out[_ros_norm_name(r.get("name")) if "_ros_norm_name" in globals()
            else re.sub(r"\s+", " ", str(r.get("name"))).strip().lower()] = group
    return out


_pg_positions = _pg_position_map()


def _pg_shape_label(lineup_str):
    """"3G-1W-1B" when every player's position is known, else None."""
    if not lineup_str or not isinstance(lineup_str, str) or not _pg_positions:
        return None
    members = [p.strip() for p in lineup_str.split(",") if p.strip()]
    groups = [_pg_positions.get(re.sub(r"\s+", " ", m).strip().lower()) for m in members]
    if not members or any(g is None for g in groups):
        return None
    counts = {g: groups.count(g) for g in ("G", "W", "B")}
    return "-".join(f"{counts[g]}{g}" for g in ("G", "W", "B") if counts[g])


def _pg_grouping_label(lineup_str, bigs_set):
    return _pg_shape_label(lineup_str) or _pg_grouping_type(lineup_str, bigs_set)

# ---- Game situation (leading/trailing big, or clutch), reusing the SAME clutch definition already used
# elsewhere in this pipeline (see the "Clutch-time event log" cell: last 5 minutes of the 2nd half or any
# overtime, score within 8) rather than inventing a second one. Both pbp_events and pbp_events_upcoming carry
# "uww_score"/"opp_score" columns holding the score of whoever's game this is (the team_label / self_team
# passed into build_pbp_events) vs the other team -- so the identical formula applies to either dataframe
# unchanged; for pbp_events_upcoming these are the SCOUTED opponent's own score and their opponent's score
# that game, not literally UWW's.
_GS_CLUTCH_MARGIN = 8
_GS_CLUTCH_SECONDS = 300
_GS_BLOWOUT_MARGIN = 10


def _gs_situation(row):
    if pd.isna(row.get("uww_score")) or pd.isna(row.get("opp_score")):
        return None
    margin = row["uww_score"] - row["opp_score"]
    if (row.get("period") != "H1" and pd.notna(row.get("time_remaining_seconds"))
            and row["time_remaining_seconds"] <= _GS_CLUTCH_SECONDS and abs(margin) <= _GS_CLUTCH_MARGIN):
        return f"Clutch (last 5 min, margin \u2264 {_GS_CLUTCH_MARGIN})"
    if margin >= _GS_BLOWOUT_MARGIN:
        return f"Leading by {_GS_BLOWOUT_MARGIN}+"
    if margin <= -_GS_BLOWOUT_MARGIN:
        return f"Trailing by {_GS_BLOWOUT_MARGIN}+"
    return None  # a comfortable middle -- not one of the situations this breakdown is built to flag


for _gs_df_name in ("pbp_events", "pbp_events_upcoming"):
    _gs_df = globals()[_gs_df_name]
    if not _gs_df.empty and {"uww_score", "opp_score", "period", "time_remaining_seconds"}.issubset(_gs_df.columns):
        _gs_df["game_situation"] = _gs_df.apply(_gs_situation, axis=1)
        globals()[_gs_df_name] = _gs_df

# ---- Offensive vs DEFENSIVE possessions ----------------------------------------------------------------
# Until now every clip in these files was an OFFENSIVE possession, so "defense_type" unambiguously meant
# "the defense this team faced". Once defensive possessions are tagged too, that same field means the
# OPPOSITE thing on half the rows -- the defense this team PLAYED -- and nothing downstream would notice:
# "Aurora scored 1.15 PPP against man" would quietly average together with "Aurora's opponents scored 1.15
# against Aurora's man". Both numbers look plausible. That is exactly the two-things-one-name drift that
# has bitten this project before, so the ambiguity is resolved HERE, once, and the ambiguous field is split
# into two explicitly-named ones that can never be confused downstream.
def _pl_possession_side(df, own_team):
    """Offense when the clip's own team has the ball, Defense when it doesn't. Falls back to Offense with a
    loud problem note when the team can't be read, because silently guessing is what this function exists
    to prevent."""
    if df.empty:
        return df
    df = df.copy()
    if "team" not in df.columns:
        df["possession_side"] = "Offense"
        _pl_problems.append(f"{own_team} plays file has no readable Team column -- every clip assumed to be "
                            f"an OFFENSIVE possession. If defensive possessions are tagged in it, every "
                            f"defense-split table is wrong. Fix the export's Team column.")
        return df
    _own = df["team"].astype(str) == str(own_team)
    _unknown = df["team"].isna() | (df["team"].astype(str).str.strip() == "")
    df["possession_side"] = _own.map({True: "Offense", False: "Defense"})
    df.loc[_unknown, "possession_side"] = "Offense"
    if int(_unknown.sum()):
        _pl_problems.append(f"{own_team} plays file: {int(_unknown.sum())} clip(s) have no Team value -- "
                            f"assumed OFFENSIVE possessions. Check them before trusting defense splits.")
    # The split. defense_faced is what the tagged team's OFFENSE saw; defense_played is what that team's
    # own DEFENSE was in. Exactly one of the two is populated on any given clip.
    _is_off = df["possession_side"] == "Offense"
    for _src, _faced, _played in (("defense_type", "defense_faced", "defense_played"),
                                  ("defense_coverage", "coverage_faced", "coverage_played"),
                                  ("defense_press", "press_faced", "press_played"),
                                  ("defense_press_formation", "press_formation_faced", "press_formation_played")):
        if _src not in df.columns:
            continue
        df[_faced] = df[_src].where(_is_off)
        df[_played] = df[_src].where(~_is_off)
    return df


# ---- Situation, from what's already known about the play (staff: coaches won't tag BLOB/SLOB/ATO/Tran) ----
# CONFIRMED CHANGE (requested): a situation typed in the tag always wins (situation_source "Tag"). Otherwise:
#   * ATO        -- the last non-substitution play-by-play event before the matched event in the same game and
#                   period is a timeout, and the play ended within one shot clock (30 s) of it
#   * Transition -- Synergy classified the possession as Transition
# BLOB vs SLOB cannot be told apart from the play-by-play or the Synergy string (neither records where the
# inbound happened), so those still need the tag -- they are never guessed.
_SIT_SKIP_EVENTS = {"sub_in", "sub_out", "unclassified"}


def _pl_infer_situation(clips, events):
    if clips.empty:
        return clips
    clips = clips.copy()
    if "situation_source" not in clips.columns:
        clips["situation_source"] = None
    keys = [k for k in GAME_KEYS + ["period"] if not events.empty and k in events.columns]
    ordered = (events[events["event_type"].notna()].sort_values("event_order")
               if not events.empty and "event_order" in events.columns else pd.DataFrame())
    groups = {k: g for k, g in ordered.groupby(keys, dropna=False)} if keys and not ordered.empty else {}
    for i, c in clips.iterrows():
        if c.get("situation_source") == "Tag":
            continue
        idx = c.get("event_index")
        if idx is not None and not pd.isna(idx) and idx in events.index and groups:
            ev = events.loc[idx]
            key = tuple(ev[k] for k in keys) if len(keys) > 1 else ev[keys[0]]
            grp = groups.get(key)
            if grp is not None and idx in grp.index:
                prior = grp.loc[:idx].iloc[:-1]
                prior = prior[~prior["event_type"].isin(_SIT_SKIP_EVENTS)]
                if not prior.empty and prior.iloc[-1]["event_type"] == "timeout":
                    t0, t1 = prior.iloc[-1]["time_remaining_seconds"], ev["time_remaining_seconds"]
                    if pd.notna(t0) and pd.notna(t1) and 0 <= t0 - t1 <= 30:
                        clips.at[i, "play_situation"] = "ATO"
                        clips.at[i, "situation_source"] = "Play-by-play (timeout)"
                        continue
        if str(c.get("synergy_play_type") or "").strip().lower() == "transition":
            clips.at[i, "play_situation"] = "Transition"
            clips.at[i, "situation_source"] = "Synergy"
            # requested: no set call on a purely transition possession -- the "Motion" default (no call was tagged) goes
            if c.get("play_call_default") is True or str(c.get("play_call_default")).lower() == "true":
                for _c in ("play_set", "play_call", "play_series"):
                    if _c in clips.columns:
                        clips.at[i, _c] = None
                clips.at[i, "decode_note"] = ((str(c.get("decode_note")) + "; ") if isinstance(c.get("decode_note"), str)
                                              and c.get("decode_note") else "") + "transition (Synergy): no set call"
            continue
        clips.at[i, "situation_source"] = "Default (Half court)"
    return clips


# ---- Defender names for the jersey numbers in the defensive details ------------------------------------
# Staff-confirmed: "5tl" = the DEFENDER wearing #5 top-locked the screen. The number belongs to defense_team.
# Jersey -> name comes from (1) live_rosters (roster pages), then (2) the Synergy strings in both play files,
# which always start "<jersey> <name> >" for the player who finished the play. A number that can't be matched
# is left as "#5" -- never guessed.
def _pl_jersey_book():
    book = {}
    ros = globals().get("live_rosters")
    if isinstance(ros, pd.DataFrame) and not ros.empty and {"team", "jersey_number", "name"} <= set(ros.columns):
        for _, r in ros.iterrows():
            j = re.sub(r"\D", "", str(r["jersey_number"]))
            if j:
                book.setdefault(str(r["team"]), {})[j] = str(r["name"]).strip()
    for raw in (globals().get("_pl_uww_raw"), globals().get("_pl_opp_raw")):
        if not isinstance(raw, pd.DataFrame) or raw.empty or "Team" not in raw.columns:
            continue
        for team, ss in zip(raw["Team"], raw.get("synergy_string", pd.Series(dtype=object))):
            m = re.match(r"^\s*(\d{1,2})\s+([^>]+?)\s*>", str(ss or ""))
            if m and str(team).strip():
                book.setdefault(str(team).strip(), {}).setdefault(m.group(1), m.group(2).strip())
    return book


def _trk_numbers_for_game(game_date, game_code, report=None):
    """name (lower case) -> jersey number FOR ONE GAME, most trusted first:
         1. that same game's Synergy descriptions ("15 Collin Madson > ...")
         2. the current roster pages (live_rosters)
         3. any other source (every Synergy description ever seen) -- majority, only if nothing better
    CONFIRMED BUG (fixed; found by the coach: Collin Madson labelled #0, he wears #15). Every Synergy description from
    every game was pooled and the LAST one won -- one entry listed Madson as #0. A conflict is added to `report`."""
    out = {}
    pcs = globals().get("play_calls")
    if isinstance(pcs, pd.DataFrame) and "synergy_string" in pcs.columns:
        same = pcs[(pcs["game_date"].astype(str) == str(game_date)) & (pcs["game_code"].astype(str) == str(game_code))]
        for ss in same["synergy_string"].dropna().astype(str):
            for j_, n_ in re.findall(r"(?:^|>)\s*(\d{1,2})\s+([A-Za-z][^>]*?)\s*(?=>|$)", ss):
                out.setdefault(n_.strip().lower(), j_)
    ros = globals().get("live_rosters")
    if isinstance(ros, pd.DataFrame) and not ros.empty and {"jersey_number", "name"} <= set(ros.columns):
        for _, r in ros.iterrows():
            j_ = re.sub(r"\D", "", str(r["jersey_number"]))
            if j_:
                out.setdefault(str(r["name"]).strip().lower(), j_)
    votes = {}
    for team_book in _pl_jersey_book().values():
        for j_, n_ in team_book.items():
            votes.setdefault(str(n_).strip().lower(), {}).setdefault(j_, 0)
            votes[str(n_).strip().lower()][j_] += 1
    for n_, v in votes.items():
        if n_ not in out:
            out[n_] = max(v, key=v.get)
        elif report is not None and any(j_ != out[n_] for j_ in v):
            report.append(f"{n_.title()}: #{out[n_]} in this game / current roster, "
                          + ", ".join(f"#{j_}" for j_ in v if j_ != out[n_]) + " elsewhere")
    return _NameNums(out)


class _NameNums(dict):
    """CONFIRMED BUG (fixed; "CAR #? Greg Smith Jr." -- he's #42): the roster writes "Greg Smith, Jr.", Synergy writes
    "Greg Smith Jr.", so the exact-name lookup missed. Names are also looked up with punctuation and spaces ignored."""
    # CONFIRMED BUG (fixed; "CAR #? Greg Smith" -- the play-by-play drops the "Jr." the roster has): a Jr./Sr./II/III/IV
    # suffix is ignored too
    _k = staticmethod(lambda x: re.sub(r"[^a-z0-9]+", "", re.sub(r"[\s,]+(?:jr|sr|ii|iii|iv|v)\.?\s*$", "", str(x).lower().strip())))

    def __init__(self, d):
        super().__init__(d)
        self._loose = {}
        for k_, v_ in d.items():
            self._loose.setdefault(self._k(k_), v_)

    def get(self, key, default=None):
        if dict.__contains__(self, key):
            return dict.get(self, key)
        return self._loose.get(self._k(key), default)

    def __contains__(self, key):
        return dict.__contains__(self, key) or self._k(key) in self._loose

    def __getitem__(self, key):
        v_ = self.get(key, _NameNums)
        if v_ is _NameNums:
            raise KeyError(key)
        return v_


def _review_doc(path):
    """The saved review in a .json file (a dict with a 'checks' and/or 'answers' list), or None for anything else.
    CONFIRMED CHANGE (requested: "accept any .json files in those folders" -- e.g. a review renamed oct-1st.json). Inside
    the review folders (play_review, track_validation, title_review) a review is recognized by what's in it, not by its
    name; any other .json there is ignored. (Downloads still only looks at the browser's own names.)"""
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except Exception:
        return None
    if isinstance(d, dict) and (isinstance(d.get("checks"), list) or isinstance(d.get("answers"), list)):
        return d
    return None


def _review_parts(doc):
    """Which parts of a review a saved file holds: "titles" (Title answers), "players" (player checks). CONFIRMED CHANGE
    (requested: the player checks done separately from the Title checks). The app saves each part as its own file with
    "part"; files from the local review page (and older app saves) hold both."""
    if not isinstance(doc, dict):
        return set()
    # CONFIRMED CHANGE (requested: validate each game's 10 starters on the tipoff clip): a starters save is its own part
    if doc.get("part") in ("titles", "players", "starters"):
        return {doc["part"]}
    return ({"titles"} if isinstance(doc.get("answers"), list) else set()) | ({"players"} if isinstance(doc.get("checks"), list) else set())


def _review_saves_dir():
    """THE one place every saved review lives: <data>/play_review_saves (the Streamlit app commits each coach's Title and
    player checks there). CONFIRMED CHANGE (requested: everything in the data folder -- the Title and player-number
    validations are done in the Streamlit app now, not in review.html pages)."""
    d = os.path.join(globals().get("APP_DATA_DIR") or globals().get("OUTPUT_DIR") or ".", "play_review_saves")
    os.makedirs(d, exist_ok=True)
    first = not _saves_synced["done"]
    _sync_saves_branch(d)
    if first:
        _saves_summary(d)
    return d


def _saves_summary(d):
    """CONFIRMED CHANGE (question: "does this show that 7 save files were used?" -- it didn't). Once per run: every saved
    review file the parser reads, per game -- how many, which coaches, the latest save, and the plays they cover."""
    try:
        per, bad = {}, []
        for f in glob.glob(os.path.join(d, "*.json")):
            try:
                with open(f, encoding="utf-8") as fh:
                    doc = json.load(fh)
            except Exception as e:
                bad.append(f"{os.path.basename(f)} ({os.path.getsize(f)} bytes, {type(e).__name__})")
                continue
            if isinstance(doc, dict) and doc.get("kind") in ("coverage_plan", "court_calibration", "coverage_feedback"):
                continue                     # not a review (coverage plans / court calibrations saved in the app)
            g = per.setdefault(str(doc.get("game") or "?"), {"n": 0, "coaches": set(), "latest": "", "plays": set(),
                                                                "changed": 0})
            g["n"] += 1
            g["coaches"].add(str(doc.get("coach") or "someone"))
            g["latest"] = max(g["latest"], str(doc.get("saved") or "")[:16].replace("T", " "))
            ch = [a for a in doc.get("answers") or [] if not a.get("prefilled")]
            ch += [a for a in doc.get("actions") or [] if not a.get("prefilled")]
            ch += [a for a in doc.get("checks") or []]
            g["changed"] += len(ch)
            g["plays"] |= {str(a.get("clip_key")) for a in ch}
        if not per:
            print(f"  [saves] no saved review files in {d}", flush=True)
            return
        print(f"  [saves] {sum(g['n'] for g in per.values())} saved review file(s) read from play_review_saves:", flush=True)
        for game, g in sorted(per.items()):
            print(f"    {game}: {g['n']} file(s) by {', '.join(sorted(g['coaches']))} (latest {g['latest']} UTC) -- "
                  f"{len(g['plays'])} play(s) with coach answers", flush=True)
        if bad:
            print(f"  [saves] {len(bad)} save file(s) can't be read (NOT used): " + "; ".join(bad[:10]), flush=True)
    except Exception as e:
        print(f"  [saves] summary not made ({type(e).__name__}: {e})", flush=True)


_saves_synced = {"done": False}


def _find_git():
    """Path to git.exe / git. CONFIRMED BUG (fixed): "[saves] saves branch not fetched (FileNotFoundError: [WinError 2])" -- the
    notebook's Python couldn't find git because it isn't on the PATH (GitHub Desktop keeps its own copy). Looks on the PATH first,
    then GitHub Desktop's bundled git and the usual Git for Windows folders. GIT_EXE (a setting) overrides everything."""
    import shutil
    import glob as _g
    forced = str(globals().get("GIT_EXE", "") or "").strip()
    if forced and os.path.exists(forced):
        return forced
    found = shutil.which("git")
    if found:
        return found
    pats = []
    for base in (os.environ.get("LOCALAPPDATA"), os.path.join(os.path.expanduser("~"), "AppData", "Local")):
        if base:
            pats += [os.path.join(base, "GitHubDesktop", "app-*", "resources", "app", "git", "cmd", "git.exe"),
                     os.path.join(base, "Programs", "Git", "cmd", "git.exe")]
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), r"C:\Program Files", r"C:\Program Files (x86)"):
        if base:
            pats.append(os.path.join(base, "Git", "cmd", "git.exe"))
    for pat in pats:
        hits = sorted(_g.glob(pat))
        if hits:
            return hits[-1]
    return None


def _sync_saves_branch(d):
    """CONFIRMED CHANGE (the app's Save used to commit to the branch Streamlit Cloud deploys from, restarting the app on every
    save): the app now commits saves to their own branch (REVIEW_SAVES_BRANCH, default "saves"). Once per run, fetch that branch
    and copy any save file this folder doesn't have yet into it -- no checkout, no merge, your working branch is untouched
    (the copied files are new files you can commit with your next push, or leave alone). REVIEW_SAVES_BRANCH = "" turns it off."""
    # CONFIRMED BUG (fixed; "court calibration was done, but" the notebook still stopped for it): the saves branch was fetched
    # ONCE per notebook session, so a calibration (or starters / player checks) saved in the app after that was never seen
    # until the kernel restarted. It's fetched again when the last fetch is over SAVES_REFETCH_S (120) seconds old.
    _age = __import__("time").time() - float(_saves_synced.get("at") or 0)
    if _saves_synced["done"] and _age < float(globals().get("SAVES_REFETCH_S", 120)):
        return
    _saves_synced["done"] = True
    _saves_synced["at"] = __import__("time").time()
    br = str(globals().get("REVIEW_SAVES_BRANCH", "saves") or "").strip()
    if not br:
        return
    try:
        import subprocess as _sp
        import types
        git_ = _find_git()
        if not git_:
            print("  [saves] git not found (not on the PATH, no GitHub Desktop / Git for Windows install) -- saves on the app's saves "
                  "branch were not fetched. Set GIT_EXE = r\"C:\\path\\to\\git.exe\" to point at it.", flush=True)
            return
        # CONFIRMED BUG (fixed 12/29): parser_analysis works on a copy of the data folder outside the repo, so it never fetched the
        # coaches' newest saves. The app's own saves folder (FILM_TAGGING_DATA_DIR) is read from git; new files go to both.
        _src_d = d
        _app_d = globals().get("FILM_TAGGING_DATA_DIR")
        if _app_d and os.path.isdir(os.path.join(str(_app_d), os.path.basename(d))) and os.path.abspath(str(_app_d)) != os.path.abspath(os.path.dirname(d)):
            _src_d = os.path.join(str(_app_d), os.path.basename(d))
        run_ = lambda *a: _sp.run([git_, "-C", _src_d, *a], capture_output=True, text=True, timeout=90)
        top = run_("rev-parse", "--show-toplevel")
        if top.returncode != 0:
            print("  [saves] not inside a git repository -- saves on the app's saves branch were not fetched", flush=True)
            return
        top_dir = top.stdout.strip()
        # CONFIRMED BUG (fixed; a coach's 7 saves from the app never reached the parser -- "0 new"): a plain "git fetch origin
        # saves" only moves origin/saves when the clone's fetch settings cover that branch, so origin/saves could stay on
        # an old commit and the newest saves were never seen. The branch is now fetched straight into origin/saves.
        if run_("fetch", "origin", f"+refs/heads/{br}:refs/remotes/origin/{br}").returncode != 0:
            print(f"  [saves] couldn't fetch branch '{br}' from GitHub (none yet, or offline) -- using the saves already here", flush=True)
            return
        rel = os.path.relpath(_src_d, top_dir).replace(os.sep, "/")
        ls = _sp.run([git_, "-C", top_dir, "ls-tree", "-r", f"origin/{br}", "--", rel], capture_output=True, text=True, timeout=90)
        # "<mode> blob <sha>\t<path>" -> {path: sha}. CONFIRMED BUG (fixed; a coach's 7 saves on the branch were never copied,
        # silently): reading each file by "branch:path" failed on Windows for those names and the failure wasn't reported.
        # Files are now read by their blob id (no path involved) and any failure is printed.
        _blobs = {}
        for _ln in ls.stdout.splitlines():
            _meta, _, _pth = _ln.partition("\t")
            if _pth.endswith(".json") and len(_meta.split()) == 3:
                _blobs[_pth.strip('"')] = _meta.split()[2]
        ls = types.SimpleNamespace(stdout="\n".join(_blobs))
        # CONFIRMED BUG (fixed; 23 saves on the branch, 16 read, "0 new"): a file already in the folder was skipped by NAME, so
        # a copy that was empty or cut short (e.g. OneDrive out of space when it was written) was never replaced and the
        # coach's save was silently unreadable. Every branch file is now compared with the copy here and rewritten if
        # it differs.
        n_new = n_fixed = 0
        for path in [x for x in ls.stdout.splitlines() if x.endswith(".json")]:
            dst = os.path.join(d, os.path.basename(path))
            blob = _sp.run([git_, "-C", top_dir, "cat-file", "blob", _blobs[path]], capture_output=True, timeout=60)
            if blob.returncode != 0:
                print(f"  [saves] couldn't read {os.path.basename(path)} from the branch: "
                      f"{blob.stderr.decode(errors='replace').strip()[:200]}", flush=True)
                continue
            had = os.path.exists(dst)
            if had:
                try:
                    with open(dst, "rb") as fh:
                        if fh.read() == blob.stdout:
                            continue
                except Exception:
                    pass
            try:
                with open(dst, "wb") as fh:
                    fh.write(blob.stdout)
                n_fixed += had
                n_new += not had
            except Exception as we:
                print(f"  [saves] couldn't write {os.path.basename(path)} ({type(we).__name__}: {we}) -- is the disk / "
                      f"OneDrive full?", flush=True)
        if n_fixed:
            print(f"  [saves] {n_fixed} saved review file(s) here were damaged or out of date -- replaced from the branch", flush=True)
        # CONFIRMED CHANGE (requested: coaches upload a diagram of each play in the app -- Analytics > Play Diagrams -- and
        # the briefs show them): the saves branch's data/play_diagrams/ folder is copied next to the saves
        # (<data>/play_diagrams), new / changed files only.
        try:
            _pd_rel = (os.path.dirname(rel) + "/play_diagrams").lstrip("/")
            _pd_dst = os.path.join(os.path.dirname(d), "play_diagrams")
            _pls = _sp.run([git_, "-C", top_dir, "ls-tree", "-r", f"origin/{br}", "--", _pd_rel],
                           capture_output=True, text=True, timeout=90)
            _n_pd = 0
            for _ln in _pls.stdout.splitlines():
                _meta, _, _pth = _ln.partition("\t")
                if len(_meta.split()) != 3:
                    continue
                _dst = os.path.join(_pd_dst, os.path.basename(_pth.strip('"')))
                if os.path.exists(_dst):
                    continue
                _b = _sp.run([git_, "-C", top_dir, "cat-file", "blob", _meta.split()[2]], capture_output=True, timeout=60)
                if _b.returncode == 0:
                    os.makedirs(_pd_dst, exist_ok=True)
                    with open(_dst, "wb") as fh:
                        fh.write(_b.stdout)
                    _n_pd += 1
            if _n_pd:
                print(f"  [saves] {_n_pd} new play diagram(s) copied into {os.path.relpath(_pd_dst, top_dir)}", flush=True)
        except Exception as _pde:
            print(f"  [saves] play diagrams not copied ({type(_pde).__name__}: {_pde})", flush=True)
        _tip = run_("log", "-1", "--format=%ci  %s", f"origin/{br}").stdout.strip()
        _n_br = len([x for x in ls.stdout.splitlines() if x.endswith(".json")])
        print(f"  [saves] fetched branch '{br}': {n_new} new saved review file(s) copied into {rel} "
              f"({_n_br} on the branch; its newest commit: {_tip or '?'})", flush=True)
    except Exception as e:
        print(f"  [saves] saves branch not fetched ({type(e).__name__}: {e})", flush=True)


def _run_parts_saved(slug, run):
    """Which parts of a game's review run are saved: a subset of {"titles", "players"}. Saves are matched on the game (its
    slug) AND the run id -- one parser pass stamps the same run id on every game it reviews."""
    parts = set()
    for f in glob.glob(os.path.join(_review_saves_dir(), "*.json")):
        d = _review_doc(f)
        if d is None or str(d.get("run")) != str(run):
            continue
        if re.sub(r"[^A-Za-z0-9]+", "_", str(d.get("game"))).strip("_") != slug:
            continue
        parts |= _review_parts(d)
    return parts


class StartersNeeded(Exception):
    """Raised to STOP the notebook until a game's 10 starters are validated in the app (Player Number Tracking)."""


def _pr_game_slug(game):
    return re.sub(r"[^A-Za-z0-9]+", "_", str(game)).strip("_")


def _starters_identified(d):
    """The names a starters save puts on a player in the picture: a box checked as him (or "correct" on a box tracking named
    him), or a player with no box marked with who he is."""
    out = set()
    for c in d.get("checks") or []:
        v = c.get("verdict")
        if v in ("wrong", "wrong team") and c.get("true_name"):
            out.add(str(c["true_name"]))
        elif v == "correct" and (c.get("assigned") or c.get("true_name")):
            out.add(str(c.get("true_name") or c.get("assigned")))
    for m in d.get("missed") or []:
        if m.get("true_name"):
            out.add(str(m["true_name"]))
    return out


def starters_saved_all(include_incomplete=False):
    """CONFIRMED CHANGE (requested: "I want to be given a clip right at the tipoff for each game ... I will then validate and
    determine the actual 10 starters"). The latest saved starters validation of each game, from the app's saves (part
    "starters") -> {game slug: {"starters": {team: [5 names]}, "clip_key": ..., "coach": ..., "saved": ..., "complete": bool,
    "missing": [names]}}. Saves made before a tracking reset are set aside (the same rule as the player checks).
    CONFIRMED CHANGE (requested: "I don't want to move on to clip #2 until all 10 starters have been correctly identified"):
    a game's starters only count as done ("complete") once EVERY one of its ten starters has been put on a player in the
    starters picture -- a checked box, or a no-box mark saying who he is -- over all of that game's starters saves. Until then
    the game stays on its starters check (it comes back each run, with the ones still missing); only complete games are
    returned unless include_incomplete."""
    out, ident = {}, {}
    reset_at = tracking_reset_time() if "tracking_reset_time" in globals() else None
    for f in glob.glob(os.path.join(_review_saves_dir(), "*.json")):
        d = _review_doc(f)
        if d is None or d.get("part") != "starters" or not isinstance(d.get("starters"), dict):
            continue
        try:
            if _saved_before_reset(d.get("saved"), os.path.getmtime(f), reset_at):
                continue
        except Exception:
            pass
        st_ = {str(t): [str(n) for n in (v or []) if str(n).strip()] for t, v in d["starters"].items() if str(t).strip()}
        if not any(st_.values()):
            continue
        slug = _pr_game_slug(d.get("game"))
        ident.setdefault(slug, set()).update(_starters_identified(d))
        if slug not in out or str(d.get("saved") or "") >= str(out[slug].get("saved") or ""):
            out[slug] = {"starters": st_, "clip_key": d.get("starters_clip_key"), "coach": d.get("coach"),
                         "saved": d.get("saved"), "run": d.get("run")}
    _nk = lambda x: re.sub(r"[^a-z0-9]+", "", str(x).lower())
    for slug, v in out.items():
        have = {_nk(n) for n in ident.get(slug, set())}
        v["missing"] = [n for names in v["starters"].values() for n in names if _nk(n) not in have]
        v["complete"] = (not v["missing"]) and sum(len(x) for x in v["starters"].values()) >= 10
    if not globals().get("STARTERS_REQUIRE_ALL_10", True):
        for v in out.values():
            v["complete"] = True
    return out if include_incomplete else {k: v for k, v in out.items() if v["complete"]}


# CONFIRMED CHANGE (requested: "I want this to be the process for right now for new games. I want there to be an option that
# I can set that is 'One clip at a time', '40 clips at a time', 'All Offensive Clips' or 'All Clips'"). A NEW game -- one with
# no player checks saved before this process (or already in it: its starters are saved) -- goes:
#   1. its first possession is tracked and the notebook stops for the STARTERS check (play review);
#   2. after that, each run tracks more of it by TRACK_NEW_GAME_PACE:
#        "One clip at a time"  -- the clips you've checked so far + the next one (check it, run again, the next one comes)
#        "40 clips at a time"  -- the clips you've checked so far + the next 40 (any number works: "10 clips at a time")
#        "All Offensive Clips" -- every possession of the scouted team on offense (the upcoming opponent in its games,
#                                 UWW in ours)
#        "All Clips"           -- the whole game
# (Every game since "I want all games to do the same thing": a game with earlier checks keeps every clip up to its last
# checked one tracked, and earlier results of clips not tracked this run are kept -- see _trk_carry_previous.)
# PLAY_REVIEW_STARTERS_GAMES (None = every new game) can limit the process to games whose "date|code" holds one of its words.
def new_game_pace():
    """TRACK_NEW_GAME_PACE -> ("n", clips per run) / ("offense", None) / ("all", None)."""
    v = str(globals().get("TRACK_NEW_GAME_PACE", "One clip at a time") or "").strip().lower()
    # CONFIRMED CHANGE (requested: PLAYER_TRACKING_TYPE "Starters"): only the starters' first clip, even after they're saved
    if "starter" in v:
        return ("starters", None)
    if "all" in v and "off" in v:
        return ("offense", None)
    if "all" in v:
        return ("all", None)
    m = re.search(r"(\d+)", v)
    return ("n", max(1, int(m.group(1))) if m else 1)


def new_game_info():
    """(starters saved per game slug, game slugs with player checks saved OUTSIDE the new-game process). Checks saved
    before the tracking reset don't count (they were on the old frames)."""
    st = starters_saved_all()
    old = set()
    reset_at = tracking_reset_time() if "tracking_reset_time" in globals() else None
    for f in glob.glob(os.path.join(_review_saves_dir(), "*.json")):
        d = _review_doc(f)
        if d is None or d.get("part") == "starters" or not d.get("checks"):
            continue
        try:
            if _saved_before_reset(d.get("saved"), os.path.getmtime(f), reset_at):
                continue
        except Exception:
            pass
        old.add(_pr_game_slug(d.get("game")))
    return st, old


def new_game_in_process(game, info=None):
    """True when this game ("date|code") goes through the new-game process (starters check, then TRACK_NEW_GAME_PACE)."""
    if not globals().get("PLAY_REVIEW_STARTERS", True):
        return False
    want = globals().get("PLAY_REVIEW_STARTERS_GAMES")
    want = [want] if isinstance(want, str) else list(want or [])
    if want and not any(str(w).lower() in str(game).lower() for w in want):
        return False
    # CONFIRMED CHANGE (requested: "I want all games to do the same thing so that it is cleaner. I don't want to lose anything
    # previously done though"): EVERY game goes through it now -- games with earlier checks too (their checked clips stay
    # tracked: the pace counts from the last clip checked, and earlier results of clips not tracked this run are kept).
    return True


# CONFIRMED CHANGE (requested: separate notebooks -- "really quickly get my coaches new clips" / "create the scouting brief ...
# based on everything we've done before"). When the slow model steps are switched off (player tracking, court mapping, the tag
# model), their results from the last run are put back instead of being lost: the play calls' model columns (track_*,
# court_*, pred_*, suggested_title) from the last uww_play_calls.csv, and the model tables from their CSVs.
_MODEL_COL_PREFIXES = ("track_", "court_", "pred_")
_MODEL_COLS = ("suggested_title",)


def reuse_previous_model_columns(df, prefixes=None, label="model results"):
    """Fill this run's play calls (df, changed in place) with the last run's model columns, clip by clip (game date | clip
    number | Synergy text). Track / court columns only where the clip's tracking frames are the same. -> clips filled."""
    if not isinstance(df, pd.DataFrame) or df.empty:
        return 0
    p_ = os.path.join(globals().get("APP_DATA_DIR") or OUTPUT_DIR, "uww_play_calls.csv")
    if not os.path.exists(p_):
        return 0
    try:
        prev = pd.read_csv(p_, low_memory=False)
    except Exception as e:
        print(f"  [reuse] last run's play calls not read ({type(e).__name__}: {e})", flush=True)
        return 0
    pre = tuple(prefixes or _MODEL_COL_PREFIXES)
    cols = [c for c in prev.columns if c.startswith(pre) or (prefixes is None and c in _MODEL_COLS)]
    if not cols:
        return 0
    _k = lambda d: [_pl_ckey_norm(f"{a}|{b}|{c}") for a, b, c in zip(d["game_date"], d["clip_number"], d["synergy_string"])]
    prev = prev.assign(_k=_k(prev)).drop_duplicates("_k", keep="last").set_index("_k")
    keys = _k(df)
    n = 0
    for c in cols:
        if c not in df.columns:
            df[c] = None
    for pos, (idx, k) in enumerate(zip(df.index, keys)):
        if k not in prev.index:
            continue
        same_frames = ("track_files" not in df.columns or "track_files" not in prev.columns
                       or str(df.at[idx, "track_files"]) == str(prev.at[k, "track_files"]))
        hit = False
        for c in cols:
            if c.startswith(("track_", "court_")) and not same_frames:
                continue
            cur = df.at[idx, c]
            if cur is None or (isinstance(cur, float) and pd.isna(cur)):
                v = prev.at[k, c]
                if not (isinstance(v, float) and pd.isna(v)):
                    df.at[idx, c] = v
                    hit = True
        n += hit
    print(f"  [reuse] {label}: the last run's results put back on {n:,} clip(s) ({len(cols)} column(s))", flush=True)
    return n


def reuse_previous_table(name, default=None):
    """The last run's <data>/<name>.csv (a model table this run didn't rebuild), else default (an empty table)."""
    p_ = os.path.join(globals().get("APP_DATA_DIR") or OUTPUT_DIR, f"{name}.csv")
    try:
        t = pd.read_csv(p_, low_memory=False)
        print(f"  [reuse] {name}: the last run's {len(t):,} row(s)", flush=True)
        return t
    except Exception:
        return default if default is not None else pd.DataFrame()


def _run_complete(slug, run):
    """A game's review run is done when BOTH parts are saved (in one file or two)."""
    return {"titles", "players"} <= _run_parts_saved(slug, run)


def _review_files(folder):
    """Every review .json anywhere under a folder (recognized by its contents)."""
    return sorted({os.path.abspath(f) for f in glob.glob(os.path.join(folder, "**", "*.json"), recursive=True)
                   if _review_doc(f) is not None})


def _play_review_file_saves():
    """The folder every saved review is read from: <data>/play_review_saves. CONFIRMED CHANGE (requested: everything in the
    data folder). Reviews no longer go through run folders or Downloads. ONE TIME, any review .json found in the old
    places (INPUT_DIR/play_review, track_validation, title_review, the top of INPUT_DIR, Downloads / OneDrive's Downloads)
    is COPIED into the data folder (originals left alone; the parser doesn't read them any more). A marker file in the
    folder records that this was done; delete it to migrate again."""
    import shutil
    import hashlib
    saves = _review_saves_dir()
    marker = os.path.join(saves, ".migrated_from_input_dir")
    if os.path.exists(marker):
        return saves
    home = os.path.expanduser("~")
    srcs = []
    for sub in ("play_review", "track_validation", "title_review"):
        srcs += _review_files(os.path.join(INPUT_DIR, sub)) if os.path.isdir(os.path.join(INPUT_DIR, sub)) else []
    for pat in ("track_validation_*.json", "play_review_*.json", "title_review_*.json"):
        for base in (INPUT_DIR, os.path.join(home, "Downloads"), os.path.join(home, "OneDrive", "Downloads")):
            srcs += [f for f in glob.glob(os.path.join(base, pat)) if _review_doc(f) is not None]
    moved = 0
    for f in sorted(set(os.path.abspath(x) for x in srcs)):
        with open(f, "rb") as fh:
            blob = fh.read()
        h8 = hashlib.md5(blob).hexdigest()[:8]
        dst = os.path.join(saves, os.path.basename(f))
        if os.path.exists(dst):
            with open(dst, "rb") as fh:
                if fh.read() == blob:
                    continue                                   # already there, same content
            root, ext = os.path.splitext(os.path.basename(f))
            dst = os.path.join(saves, f"{root}_{h8}{ext}")     # same name, different content: keep both
            if os.path.exists(dst):
                continue
        shutil.copy2(f, dst)
        moved += 1
    with open(marker, "w", encoding="utf-8") as fh:
        fh.write(f"migrated {moved} review file(s) from the old folders on {pd.Timestamp.now().isoformat(timespec='seconds')}\n")
    print(f"Reviews: copied {moved} saved review file(s) from the old input / Downloads folders into {saves} -- "
          "from now on reviews are read from there only (commit and push that folder with the rest of the data).", flush=True)
    return saves


def _track_dir_move():
    """CONFIRMED CHANGE (requested: move the tracking files off C:). The tracking files (detections, look fingerprints,
    court placements, jersey reads ... ~370 MB, rewritten every run) lived in <inputs>\\_tracking, inside OneDrive on C:,
    and filled the disk. They now live in TRACK_DIR (frame-capture cell: the F: drive). The first run after the change MOVES
    everything from the old folder to the new one (files already there are kept), so C: gets the space back; later runs
    find nothing left to move. Runs once per session."""
    import shutil as _sh
    if globals().get("_track_dir_moved"):
        return
    new = globals().get("TRACK_DIR")
    old = os.path.join(INPUT_DIR, "_tracking") if "INPUT_DIR" in globals() else None
    if not new or not old or os.path.normcase(os.path.abspath(new)) == os.path.normcase(os.path.abspath(old)):
        globals()["_track_dir_moved"] = True
        return
    try:
        os.makedirs(new, exist_ok=True)
    except Exception as e:
        print(f"  [tracking files] {new} can't be used ({type(e).__name__}: {e}) -- staying in {old}", flush=True)
        globals()["TRACK_DIR"] = old
        globals()["_track_dir_moved"] = True
        return
    n_mv = n_keep = 0
    mb = 0.0
    if os.path.isdir(old):
        for name in os.listdir(old):
            src, dst = os.path.join(old, name), os.path.join(new, name)
            try:
                if os.path.exists(dst):
                    n_keep += 1
                    continue
                sz = os.path.getsize(src) if os.path.isfile(src) else sum(
                    os.path.getsize(os.path.join(r_, f_)) for r_, _d, fs_ in os.walk(src) for f_ in fs_)
                _sh.move(src, dst)
                n_mv += 1
                mb += sz / 1e6
            except Exception as e:
                print(f"  [tracking files] {name} not moved ({type(e).__name__}: {e}) -- it stays in {old}", flush=True)
    if n_mv:
        print(f"  [tracking files] moved {n_mv} item(s), {mb:,.0f} MB, from {old} to {new} (TRACK_DIR)"
              + (f"; {n_keep} already there were kept" if n_keep else ""), flush=True)
    globals()["_track_dir_moved"] = True


_track_dir_move()


def tracking_reset_time():
    """When player tracking was last started over (TRACKING_RESET_ID, frame-capture section), else None."""
    try:
        with open(os.path.join(globals().get("TRACK_DIR") or os.path.join(INPUT_DIR, "_tracking"), "_reset.json"), encoding="utf-8") as fh:
            return pd.Timestamp(json.load(fh)["at"]).tz_convert("UTC")
    except Exception:
        return None


def _saved_before_reset(saved, mtime, reset_at):
    """True when a saved review was made before the tracking reset (its "saved" time, else the file's time)."""
    if reset_at is None:
        return False
    try:
        t = pd.Timestamp(saved)
        if pd.isna(t):
            raise ValueError("no saved time")
        t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    except Exception:
        t = pd.Timestamp(mtime or 0, unit="s", tz="UTC")
    return t < reset_at


def coach_checks_all():
    """Every coach check, merged -> (checks, files).
    Reads every review .json in <data>/play_review_saves (saved from the Streamlit app). Files are merged in the order they were SAVED: if the same box
    (same frame, same spot) was checked more than once, the latest check wins. Each check carries its "game".
    CONFIRMED CHANGE (coach: three checks files in one game folder -- are they all used?). Player tracking, the jersey
    reader test and the recognizer's training set all use this ONE merge now (the reader test used to keep the FIRST
    file's answer for a re-checked box, and the recognizer saved a crop from every file)."""
    # CONFIRMED CHANGE (requested: everything in the data folder): one folder, <data>/play_review_saves
    prdir = _play_review_file_saves()
    files = sorted(set(_review_files(prdir)))                 # any review .json, whatever its name
    docs = []
    for f in files:
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
            docs.append((str(d.get("saved", "")), os.path.getmtime(f), d))
        except Exception:
            continue
    merged = {}
    # CONFIRMED CHANGE (requested: start player tracking over on the 1920-wide Synergy exports). Player checks saved before
    # the reset were made on the old web frames (deleted; another size and other moments of the play): set aside -- tracking,
    # the reader test and the review queues use only checks made on the new frames. (Their jersey crops stay in the reader's
    # training set. Film Tagging answers follow the same cutoff -- see _pl_title_save_ok.)
    reset_at = tracking_reset_time()
    n_old = 0
    for _saved, _mt, d in sorted(docs, key=lambda x: (x[0], x[1])):
        if d.get("checks") and _saved_before_reset(_saved, _mt, reset_at):
            n_old += len(d.get("checks") or [])
            continue
        for c in d.get("checks", []):
            key = (c.get("frame_file"), round(float(c.get("px", 0))), round(float(c.get("py", 0))))
            # CONFIRMED BUG (fixed; coach: "will this show up as correct?" -- "correct" on a box shown as "looks like #11 JR
            # Lukenbill? 94%"). On a box with NO name, "correct" was saved with no player, and that read as "not a player"
            # (the box was set aside and taught to the player model as a non-player). "correct" on an unnamed box now means
            # the SUGGESTION was right (that player, counted as a right guess); with no suggestion it says nothing and is left out.
            if c.get("verdict") == "correct" and not c.get("assigned") and not c.get("true_name"):
                if c.get("hidden_guess"):
                    c = dict(c, verdict="wrong", true_name=c["hidden_guess"], accepted_suggestion=True)
                else:
                    continue
            merged[key] = dict(c, game=d.get("game"))
    if n_old and not globals().get("_cc_reset_said"):
        globals()["_cc_reset_said"] = True
        print(f"  Player checks: {n_old} made before the tracking reset ({reset_at:%Y-%m-%d %H:%M} UTC) set aside -- they "
              f"were on the old frames. Only checks on the new 1920-wide frames are used.", flush=True)
    return list(merged.values()), files


_PL_ACTION_DERIVED = ("ball_screen_coverage", "offball_coverage", "screener", "screen_defender")
# a coverage a coach types to say there was NO screen ("No screens", "none", "n/a") -- not a coverage
_PL_NO_COV_RX = re.compile(r"^\s*(no\s*screens?|none|no\s*coverage|n\s*/?\s*a|-+)\s*$", re.I)


def _pl_no_action_clips(d):
    """Clip keys whose Actions table in this save has rows but no action in any of them."""
    by = {}
    for a in d.get("actions") or []:
        by.setdefault(a.get("clip_key"), []).append(a)
    return {ck for ck, rows in by.items() if not any(str(r.get("action") or "").strip() for r in rows)}


def title_review_answers():
    """Answers from the Auto-Title review pages (title_review_*.json) -> {(clip_key, field): value}.
    'right' = the automatic answer shown was right; 'wrong' + a typed answer = that answer. Every file under
    <data>/play_review_saves is merged in the order saved --
    the latest answer for a clip's field wins. Used by the Tag model (as labels for untagged clips) and the review."""
    prdir = _play_review_file_saves()
    docs = []
    for f in _review_files(prdir):                                            # any review .json, whatever its name
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
            if (d.get("answers") or d.get("skipped")) and not _pl_title_save_ok(d, os.path.getmtime(f)):
                continue                       # before the restart on the Synergy exports, or a test save
            docs.append((str(d.get("saved", "")), os.path.getmtime(f), d))
        except Exception:
            continue
    out, marks = {}, {}
    # CONFIRMED CHANGE (question: a coach saved the same batch 7 times): every save carries EVERY field of every play --
    # the ones he changed AND the untouched defaults (prefilled). A later save made from a fresh page (the app reloaded, so
    # his earlier changes weren't on screen) used to put the defaults back over his earlier answers. Now an untouched
    # default never replaces an answer a coach actually gave; only a later real answer does.
    coach_given = set()
    # CONFIRMED CHANGE (requested 11/15: "a way for the coach to mark the clip as skipped, but that still counts as saving
    # and they won't want to see it again"). A save carries "skipped" / "unskipped" clip keys from Film Tagging's "Skip this
    # clip" box. Merged in save order like the answers, so the coach's latest word wins. A skipped clip is NOT tagged: it
    # keeps decode_quality "Untagged", stays out of every play-call table, and is simply never offered again
    # (55c tag_queue) until PLAY_TAG_UNSKIP names it.
    _skips = {}
    # (11/16, requested: "a 'Skip this full game' option for coaches") a save can skip a WHOLE game instead of single
    # clips -- {"game": "<date>|<game code>", "skipped_game": true}. Latest save for a game wins, same as the clip skips.
    _gskips = {}
    for _s, _m, d in sorted(docs, key=lambda x: (x[0], x[1])):
        _no_act = _pl_no_action_clips(d)
        _g_ = re.sub(r"\s+", " ", str(d.get("game") or "")).strip().lower()
        if _g_ and d.get("skipped_game"):
            _gskips[_g_] = True
        elif _g_ and d.get("unskipped_game"):
            _gskips[_g_] = False
        for _ck in (d.get("skipped") or []):
            _skips[_pl_ckey_norm(_ck)] = True
        for _ck in (d.get("unskipped") or []):
            _skips[_pl_ckey_norm(_ck)] = False
        for a in d.get("answers", []):
            key = (a.get("clip_key"), a.get("field"))
            if a.get("prefilled") and key in coach_given:
                continue
            # CONFIRMED CHANGE (requested: "when he didn't add an action ... you didn't accept this as a correct Coverage").
            # An untouched automatic coverage / screener / screen defender on a play whose Actions table has NO action was
            # never confirmed by the coach -- it isn't taken as the clip's answer.
            if a.get("prefilled") and a.get("field") in _PL_ACTION_DERIVED and a.get("clip_key") in _no_act:
                continue
            if not a.get("prefilled"):
                coach_given.add(key)
            marks[key] = a
            if a.get("verdict") == "right" and a.get("auto") not in (None, ""):
                out[key] = a["auto"]
            elif a.get("verdict") == "wrong" and str(a.get("correct") or "").strip():
                out[key] = str(a["correct"]).strip()
            else:
                out.pop(key, None)
    globals()["_title_review_marks"] = marks          # every mark (incl. "can't tell"), for the accuracy report
    globals()["_title_review_skips"] = {ck for ck, on in _skips.items() if on}
    globals()["_title_review_game_skips"] = {g for g, on in _gskips.items() if on}
    return out


def _pl_name_defenders(clips):
    if clips.empty or "defense_team" not in clips.columns:
        return clips
    clips = clips.copy()
    book = _pl_jersey_book()
    labels = set(book)

    def _lookup(team):
        if team is None or (isinstance(team, float) and pd.isna(team)):
            return {}
        # Roster pages, Synergy exports and the play-by-play name teams differently ("Wisconsin-(Whitewater)
        # Warhawks" vs "UW-Whitewater"), so merge every book entry that maps to this team either way.
        merged = {}
        for key in labels:
            if key == team or _pl_team_label(key, {team}) == team or _pl_team_label(team, {key}) == key:
                for j, n in book[key].items():
                    merged.setdefault(j, n)
        return merged

    def _named(row):
        cd = str(row.get("coverage_detail") or "")
        if "def #" not in cd:
            return None
        names = _lookup(row.get("defense_team"))
        return re.sub(r"def #(\d{1,2})", lambda m: f"def #{m.group(1)} {names[m.group(1)]}" if m.group(1) in names
                      else m.group(0), cd)
    clips["coverage_defenders"] = clips.apply(_named, axis=1)
    return clips


# ---- One plays file (requested): uww_plays.csv holds EVERY tagged clip -------------------------------------
# CONFIRMED CHANGE (requested): the staff keeps ONE export, uww_plays.csv, with UWW's games AND the opponents'
# games together. Which file a clip was in used to decide how it was treated (UWW side vs upcoming-opponent
# side). Now each clip's GAME decides, from its own Team values and dates:
#   UWW       the game is in UWW's play-by-play (pbp_events), or UW-Whitewater is one of its teams
#   Opponent  otherwise, the game is in the upcoming opponent's play-by-play (pbp_events_upcoming), or the
#             upcoming opponent is one of its teams -- their prior games, scouted as before
#   Other     a game between two other teams (e.g. last week's opponent vs someone else). Not part of this
#             week's scouting tables, but its coach tags still train the tag model.
# A meeting between UWW and the upcoming opponent counts as a UWW game (it's in UWW's play-by-play). The
# head-to-head sections read clips by date from either side, so they're unaffected.
# If an old opponent_plays.csv is still in INPUT_DIR it's merged in, and any clip that's in both files is kept
# once (UWW file first).
def _pl_txt(series):
    """Text for building keys: missing -> "" (pandas 3's astype(str) keeps NaN, which breaks key joins)."""
    return series.map(lambda v: "" if v is None or (not isinstance(v, str) and pd.isna(v)) else str(v))


# ---- Synergy exports dropped in the tracking backup folder (requested) ----------------------------------------
# CONFIRMED CHANGE (requested: "write code that goes into any folders within F:\Backups\uwwmensbball_tracking that
# have an export.csv and put that data in for me"): before uww_plays.csv is read, every Export.csv under
# SYNERGY_EXPORT_ROOT (any depth, any capitalisation) is checked, and each GAME in it (Game code + Date) that isn't
# already in uww_plays.csv is appended to it. Rules:
#   * a game already in uww_plays.csv is never touched or added twice -- re-running is safe;
#   * only coach-TAGGED games are added: a plain Synergy export titles every clip with the player's name, and those
#     games already come in through Film Tagging / frame capture, so adding them would count their plays twice.
#     A game counts as tagged when 30%+ of its clips have a Title that isn't one of the clip's player names;
#   * the columns are lined up to uww_plays.csv's; a file missing Title/Result/Date/Pd./Clock/Player/Team is skipped;
#   * before the first write of a run, uww_plays.csv is copied to inputs/_backup/uww_plays_<date-time>.csv.
# Set SYNERGY_EXPORT_ROOT = "" to turn it off.
SYNERGY_EXPORT_ROOT = globals().get("SYNERGY_EXPORT_ROOT", r"F:\Backups\uwwmensbball_tracking")


# Games that came in from an Export.csv (Game|YYYY-MM-DD). They're tag-only games with no captured frames, so the
# frame check below doesn't stop the run for them (CONFIRMED BUG fixed: FramesNotReady on WWW@RIP / EC@WWW / WWW@STC).
_PL_EXPORT_LIST = os.path.join(os.path.dirname(_PL_UWW_FILE), "_synergy_export_games.json")


def _pl_export_games():
    try:
        import json
        with open(_PL_EXPORT_LIST, encoding="utf-8") as fh:
            return set(json.load(fh))
    except Exception:
        return set()


def _pl_merge_exports():
    root = globals().get("SYNERGY_EXPORT_ROOT") or ""
    if not root or not os.path.isdir(root):
        if root:
            print(f"  Synergy exports: {root} not found -- skipped (plug the drive in, or set SYNERGY_EXPORT_ROOT).")
        return
    paths = []
    for d, _subs, files in os.walk(root):
        paths += [os.path.join(d, f) for f in files if f.lower() == "export.csv"]
    if not paths:
        return
    need = ["Title", "Result", "Date", "Pd.", "Clock", "Player", "Team"]
    base = pd.read_csv(_PL_UWW_FILE, dtype=str) if os.path.exists(_PL_UWW_FILE) else pd.DataFrame(columns=need + ["Game"])
    _gk = lambda df: (df.get("Game", pd.Series("", index=df.index)).fillna("").astype(str).str.strip() + "|"  # noqa: E731
                      + pd.to_datetime(df["Date"], errors="coerce").dt.strftime("%Y-%m-%d").fillna(""))
    have = set(_gk(base)) if len(base) else set()
    add, said, _done = [], [], set(_pl_export_games())
    for path in sorted(paths):
        rel = os.path.relpath(path, root)
        try:
            ex = pd.read_csv(path, dtype=str)
        except Exception as e:
            said.append(f"{rel}: could not read ({e})")
            continue
        if set(need) - set(ex.columns):
            said.append(f"{rel}: missing column(s) {sorted(set(need) - set(ex.columns))} -- skipped")
            continue
        ex = ex[ex["Player"].notna() & ex["Title"].notna()].copy()
        ex["_gk"] = _gk(ex)
        for gk, g in ex.groupby("_gk"):
            if gk in have:
                continue
            ttl = g["Title"].astype(str).str.strip().str.lower()
            pls = g["Player"].astype(str).str.lower()
            tagged = sum(t not in p for t, p in zip(ttl, pls)) / max(len(g), 1)
            if tagged < 0.3:
                said.append(f"{rel}: {gk.replace('|', ' ')} has no coach tags (titles are player names) -- not added")
                continue
            add.append(g.drop(columns="_gk"))
            have.add(gk)
            _done.add(gk)
            said.append(f"{rel}: {gk.replace('|', ' ')} -- added {len(g)} clip(s) to uww_plays.csv")
    for m in said:
        print("  Synergy exports: " + m)
    if not add:
        return
    cols = list(base.columns) if len(base.columns) else list(add[0].columns)
    new = pd.concat([a.reindex(columns=cols) for a in add], ignore_index=True)
    if os.path.exists(_PL_UWW_FILE):
        import shutil
        bdir = os.path.join(os.path.dirname(_PL_UWW_FILE), "_backup")
        os.makedirs(bdir, exist_ok=True)
        shutil.copy2(_PL_UWW_FILE, os.path.join(bdir, "uww_plays_" + pd.Timestamp.now().strftime("%Y%m%d_%H%M%S") + ".csv"))
    pd.concat([base, new], ignore_index=True).to_csv(_PL_UWW_FILE, index=False)
    import json
    with open(_PL_EXPORT_LIST, "w", encoding="utf-8") as fh:
        json.dump(sorted(_done), fh, indent=1)


def _pl_load_all():
    try:
        _pl_merge_exports()
    except Exception as e:                                # never stop the run over the export folder
        print(f"  Synergy exports: skipped ({e})")
    frames = []
    for path, label in ((_PL_UWW_FILE, "UW-Whitewater"), (_PL_OPP_FILE, "opponent")):
        if os.path.exists(path):
            df = _pl_load(path, label)
            if not df.empty:
                df["_file"] = os.path.basename(path)
                frames.append(df)
    if not frames:
        _pl_problems.append(f"{os.path.basename(_PL_UWW_FILE)} not found in INPUT_DIR -- play calls skipped")
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    if len(frames) > 1:
        # Same clip in both files: same game, half, clock, player, Synergy description and result. The n-th
        # repeat within a file is kept distinct, so two real free throws with identical text aren't merged.
        key = ["game_code", "game_date", "period", "Clock", "player", "synergy_string", "result"]
        k = pd.concat([_pl_txt(df[c]) for c in key], axis=1).agg("|".join, axis=1)
        df["_occ"] = df.groupby([df["_file"], k]).cumcount()
        dup = (k + "#" + df["_occ"].astype(str)).duplicated(keep="first")
        print(f"  opponent_plays.csv is still in INPUT_DIR -- merged with uww_plays.csv ({int(dup.sum())} clip(s) "
              f"were in both and kept once). Once everything is in uww_plays.csv, delete opponent_plays.csv.")
        df = df[~dup].drop(columns="_occ").reset_index(drop=True)
    return df


def _pl_route(df):
    """'UWW' / 'Opponent' / 'Other' for every clip, decided per game (Game code + date)."""
    if df.empty:
        return pd.Series(dtype=object)
    uww_dates = set(pbp_events["game_date"].dropna()) if not pbp_events.empty else set()
    opp_dates = set(pbp_events_upcoming["game_date"].dropna()) if not pbp_events_upcoming.empty else set()
    gkey = _pl_txt(df["game_code"]) + "|" + _pl_txt(df["game_date"])
    route = pd.Series(index=df.index, dtype=object)
    for _, idx in df.groupby(gkey).groups.items():
        teams = set(df.loc[idx, "Team"].dropna().astype(str))
        d = df.loc[idx[0], "game_date"]
        has_uww = any(_pl_team_label(t, {_PL_UWW}) for t in teams)
        has_opp = bool(upcoming_opponent_short) and any(_pl_team_label(t, {upcoming_opponent_short}) for t in teams)
        _hint = df.loc[idx, "_route_hint"].dropna() if "_route_hint" in df.columns else pd.Series(dtype=object)
        if len(_hint):
            r = str(_hint.iloc[0])                         # a captured game: the side its clip page came from
        elif has_uww and d in uww_dates:
            r = "UWW"
        elif has_opp and d in opp_dates:
            r = "Opponent"
        elif has_uww:
            r = "UWW"
        elif has_opp:
            r = "Opponent"
        else:
            r = "Other"
        route.loc[idx] = r
    return route


# ---- Captured clips with NO Title (requested) ----------------------------------------------------------------
# CONFIRMED CHANGE (requested: "Yes let's do it this way ... moving forward we are going to have coaches only tag games within
# the application and not in the Synergy Title field ... We may not need to use that file at all"). Every clip captured
# from Synergy's clip page (frame-capture cell) becomes a play-call row even when its game is NOT in uww_plays.csv:
# Synergy's own description, player, team and result from the clip page, and its half + clock from the play-by-play
# event the same clip number was aligned to by the video-tagging cells (video_clip_number). Those rows have no coach
# Title -- they get tracked, named, mapped on the court and reviewed like any clip, the tag model writes an automatic
# Title for them, and the coaches' answers in the app's Play review are their tags. Games that ARE in uww_plays.csv
# keep their coach Titles exactly as before. PLAY_CALLS_FROM_FRAMES = False turns this off.
def _pl_words(t):
    return {w for w in re.findall(r"[a-z]+", str(t).lower()) if len(w) > 2 and w not in ("university", "college", "the")}


def _pl_untagged_from_frames(tagged):
    cf = globals().get("clip_frames")
    if not globals().get("PLAY_CALLS_FROM_FRAMES", True) or not isinstance(cf, pd.DataFrame) or cf.empty \
            or "frame_files" not in cf.columns:
        return pd.DataFrame()
    cf = cf[cf["frame_files"].notna() & cf["description"].notna()].copy()
    if cf.empty:
        return pd.DataFrame()
    cf["_d"] = pd.to_datetime(cf["clip_date"], errors="coerce").dt.date
    # CONFIRMED BUG (fixed; second run: the 386 "untagged" clips were the SAME clips as games already in uww_plays.csv --
    # counted twice). Tagged games were spotted by date + Team, but the clip page's Team is usually blank. Now it's done
    # CLIP BY CLIP, the same way frames are joined to tagged clips: same Synergy description + player within a day = the
    # clip is already in uww_plays.csv. Only captured clips with no tagged counterpart are added.
    from collections import Counter as _Ctr
    _nrm = lambda x: re.sub(r"\s+", " ", str(x if x is not None else "")).strip().lower()
    tagged_left = _Ctr()
    if isinstance(tagged, pd.DataFrame) and not tagged.empty and "synergy_string" in tagged.columns:
        for _, t_ in tagged.iterrows():
            gd_ = t_.get("game_date")
            if gd_ is not None and not (isinstance(gd_, float) and pd.isna(gd_)):
                tagged_left[(_nrm(t_.get("synergy_string")), _nrm(t_.get("player")), gd_)] += 1
    # the play-by-play events each clip number was aligned to (video-tagging cells), by date
    evs = []
    for _src in ("pbp_events", "pbp_events_upcoming"):
        _e = globals().get(_src)
        if isinstance(_e, pd.DataFrame) and not _e.empty and "video_clip_number" in _e.columns:
            _cols = [c for c in ("game_date", "video_clip_number", "period", "time_remaining_seconds", "team") if c in _e.columns]
            evs.append(_e[_e["video_clip_number"].notna()][_cols].assign(_src=_src))
    ev = pd.concat(evs, ignore_index=True) if evs else pd.DataFrame()
    if not ev.empty:
        ev["_n"] = pd.to_numeric(ev["video_clip_number"], errors="coerce")
        ev["game_date"] = pd.to_datetime(ev["game_date"], errors="coerce").dt.date
        ev = ev.dropna(subset=["_n", "game_date"]).drop_duplicates(["game_date", "_n"])
    # CONFIRMED BUG (fixed; first run: all 386 untagged clips landed in "Other" and the run crashed). Which side a captured
    # game is on now comes from WHERE its clip page was found -- UWW's schedule or the upcoming opponent's prior games --
    # and from the play-by-play it was matched to, not only from the clip page's Team column (often blank).
    _urls, _url_dates, _url_opp = {}, {}, {}
    for _sn, _side in (("uww_team_schedule", "UWW"), ("prev_games", "Opponent")):
        _sd = globals().get(_sn)
        if isinstance(_sd, pd.DataFrame) and "video_url" in _sd.columns:
            for _, _sr in _sd[_sd["video_url"].notna()].iterrows():
                _u = str(_sr["video_url"])
                _urls.setdefault(_u, _side)
                if _side == "UWW" and str(_sr.get("opponent") or "").strip():
                    _url_opp.setdefault(_u, str(_sr.get("opponent")).strip())   # our opponent in that game
                # the game's real date, from the schedule the clip page was found on
                _sgd = _sr.get("game_date")
                if _sgd is None or (not isinstance(_sgd, str) and pd.isna(_sgd)):
                    try:
                        _sgd = parse_schedule_date(_sr.get("date"), globals().get("uww_season_start_year"))
                    except Exception:
                        _sgd = None
                if _sgd is not None and not (not isinstance(_sgd, str) and pd.isna(_sgd)):
                    try:
                        _url_dates.setdefault(_u, pd.Timestamp(_sgd).date())
                    except Exception:
                        pass
    rows, n_games, n_timed = [], 0, 0
    # (12/17, requested: "parser_briefs also needs additional printouts during this long stretch") one progress line per
    # captured game while its untagged clips are matched onto the play-by-play -- parser_brief's status line follows it
    _pg_groups = cf.groupby(cf.get("source_url", pd.Series("", index=cf.index)), dropna=False)
    _pg_n = _pg_groups.ngroups
    for _pg_i, (_url, g) in enumerate(_pg_groups, 1):
        print(f"  [play calls] untagged clips onto the play-by-play: game {_pg_i} of {_pg_n} "
              f"({len(g)} clip(s){', ' + str(g['clip_date'].iloc[0])[:10] if 'clip_date' in g.columns and len(g) else ''})", flush=True)
        d = g["_d"].dropna().min()
        teams = set().union(*[_pl_words(t) for t in g["team"].dropna().unique()]) if "team" in g.columns else set()
        if d is None or pd.isna(d):
            continue
        def _is_tagged(r_):
            k_ = (_nrm(r_.get("description")), _nrm(r_.get("player")))
            for dd in (0, -1, 1):
                kk = (*k_, d + pd.Timedelta(days=dd).to_pytimedelta())
                if tagged_left.get(kk, 0) > 0:
                    tagged_left[kk] -= 1
                    return True
            return False
        g = g[[not _is_tagged(r_) for _, r_ in g.iterrows()]]
        if g.empty:
            continue                                       # every clip of this game is in uww_plays.csv
        n_games += 1
        # CONFIRMED BUG (fixed; the WashU game (3/7) was filed as "2026-03-06 UWWhitewater@Wash(StLouis)" and matched to
        # the LORAS play-by-play, so the app showed no plays for WashU): Synergy's clip page dates a game a day early, and
        # the nearest play-by-play within a day was the game the day before. The game's date now comes from the schedule
        # the clip page was found on; the old "nearest within a day" guess is only the fallback for hand-listed pages.
        _sd0 = _url_dates.get(str(_url))
        # CONFIRMED BUG (fixed; review of the 10/23 run: "2026-02-26 MarianWI@MSOE" -- an MSOE game, captured when MSOE was the
        # upcoming opponent -- was filed as a UWW game against UW-Platteville: its 191 clips went into UWW's own play calls, the
        # brief's film line ("2 tracked games ... vs UW-Platteville") and tracking). Once MSOE was no longer the opponent, its clip
        # page was on neither schedule, and the fallback took the nearest play-by-play within a day -- UWW's own game. A page
        # found on neither schedule whose Game cell names neither UWW nor the upcoming opponent is now "Other": not matched to
        # anyone's play-by-play, kept out of UWW's / the opponent's tables, tracking and reviews.
        _pg_games = " ".join(str(x) for x in g.get("clip_game", pd.Series(dtype=object)).dropna().unique())
        _pg_uww = bool(re.search(r"WWW|whitewater", _pg_games, re.I))
        # CONFIRMED BUG (fixed 12/12; the Cal Lutheran analysis: "WisLutheran@Alma", an Alma game on the same day as Cal Lutheran @
        # George Fox, went in as 194 Cal Lutheran possessions -- any one word of the name ("lutheran") was enough). The page must
        # name the SCHOOL: the run of the name's first words, squeezed together ("CalLutheran", "UWStout", "Alma", "NorthCentralIL"),
        # 4+ letters, found in the squeezed Game cell.
        _pg_sq = re.sub(r"[^a-z0-9]", "", _pg_games.lower())
        _pg_w = [re.sub(r"[^a-z0-9]", "", w) for w in str(upcoming_opponent_short or "").lower().split()]
        _pg_opp = bool(upcoming_opponent_short) and any(
            len("".join(_pg_w[:k])) >= 4 and "".join(_pg_w[:k]) in _pg_sq for k in range(len(_pg_w), 0, -1))
        _pg_other = (_sd0 is None and _urls.get(str(_url)) is None and bool(_pg_games.strip())
                     and not _pg_uww and not _pg_opp)
        if _pg_other:
            gd0, e_ = d, pd.DataFrame()
        elif _sd0 is not None:
            gd0 = _sd0
            e_ = ev[ev["game_date"] == gd0] if not ev.empty else pd.DataFrame()
        else:
            # CONFIRMED BUG (fixed 11/18; same family as the MarianWI@MSOE note above). With no schedule page and no
            # date of its own, a captured game took the nearest play-by-play within a day -- and in parser_brief
            # (RUN_FRAME_CAPTURE = False, so _urls is empty) that was OUR game on the same date: Elmhurst@Ripon (11/07,
            # the day we played Carroll) and Elmhurst@Hope (11/14, the day we played Ripon) were both routed "UWW",
            # 356 clips of Elmhurst film became our own, and Ripon's sets ("Ripon Motion #2", top player Jack Field)
            # showed up under Whitewater's offense in the Play Call Summary. models routed them "Opponent" from _urls,
            # so the brief and the app disagreed. A page whose Game cell names exactly one of the two teams is now
            # matched ONLY against that team's play-by-play -- no match at all beats a match to the wrong game.
            _ev = ev
            if not _ev.empty and "_src" in _ev.columns and _pg_uww != _pg_opp:
                _ev = _ev[_ev["_src"] == ("pbp_events" if _pg_uww else "pbp_events_upcoming")]
            e_ = _ev[[abs((x - d).days) <= 1 for x in _ev["game_date"]]] if not _ev.empty else pd.DataFrame()
            gd0 = min(e_["game_date"].unique(), key=lambda x: abs((x - d).days)) if not e_.empty else d
            if not e_.empty:
                e_ = e_[e_["game_date"] == gd0]
        e_by_n = {int(r["_n"]): r for _, r in e_.iterrows()} if not e_.empty else {}
        hint = "Other" if _pg_other else _urls.get(str(_url))
        # a banked game (BANK_GAMES): its own date, and "Other" until its team is the upcoming opponent
        _bk = bank_game_for(gid=_sst_game_id_of(_url)) if "bank_game_for" in globals() and "_sst_game_id_of" in globals() else None
        # CONFIRMED BUG (fixed 12/4: "The first image is from the Olivet scouting brief and the second one is from River Falls
        # analysis. Why are they different if they were both run today?"). Our own 11/28 game at Gustavus Adolphus was banked
        # (BANK_GAMES, "for" Olivet), and a banked game was routed "Opponent"/"Other" by its "for" team -- so in the Olivet
        # brief all 93 of OUR possessions from it were side "Banked" and left out of every UW-Whitewater table (Motion 76 Poss
        # there, 96 in the River Falls analysis, where it routed as ours). A banked game that is one of OUR games is ours:
        # it routes UWW and is matched to our play-by-play like any of our games.
        if _bk is not None and _pg_uww:
            hint = "UWW"
            if e_.empty:
                gd0 = _bk["date"].date()
        elif _bk is not None:
            gd0, e_ = _bk["date"].date(), pd.DataFrame()
            e_by_n = {}                                    # (never another game's play-by-play)
            hint = "Opponent" if bank_is_current(_bk) else "Other"
        # CONFIRMED CHANGE (requested: banked games' half and game clock -- the "easy part" of their play-by-play): read from
        # the game's own Synergy export (Export.csv's Pd. / Clock, by clip number). No lineups (that needs the play-by-play).
        _bk_clock = {}
        # CONFIRMED CHANGE (requested: games found on Synergy before FastScout posts them): a game with a Synergy export and
        # no play-by-play matched (UWW @ Carroll, 11/7/26) also takes its half / clock from Export.csv
        _gid_x = _sst_game_id_of(_url) if "_sst_game_id_of" in globals() else None
        if _bk is not None or (_gid_x and not e_by_n):
            try:
                _hit = (_vx_registry() or {}).get(_bk["gid"] if _bk is not None else _gid_x) or {}
                _fx = next((os.path.join(r_, _hit["folder"], "Export.csv") for r_ in _vx_roots()
                            if _hit.get("folder") and os.path.isfile(os.path.join(r_, _hit["folder"], "Export.csv"))), None)
                if _fx:
                    for _, x_ in pd.read_csv(_fx, dtype=str).iterrows():
                        _n_ = pd.to_numeric(x_.get("#"), errors="coerce")
                        if pd.notna(_n_):
                            _bk_clock[int(_n_)] = (_recap_period_label(x_.get("Pd.")) if pd.notna(x_.get("Pd.")) else None,
                                                   _clock_to_seconds(x_.get("Clock")) if pd.notna(x_.get("Clock")) else None)
            except Exception as _bce:
                print(f"  (banked game's half / clock not read: {type(_bce).__name__}: {_bce})", flush=True)
        if hint is None and _pg_uww != _pg_opp:
            hint = "UWW" if _pg_uww else "Opponent"        # the page's Game cell names one of them and not the other
        if hint is None and not e_.empty and "_src" in e_.columns:
            hint = "UWW" if (e_["_src"] == "pbp_events").mean() >= 0.5 else "Opponent"
        if hint is None and any(("WWW" in str(x).upper() or "WHITEWATER" in str(x).upper()) for x in g.get("clip_game", pd.Series(dtype=object)).dropna()):
            hint = "UWW"
        for _, r in g.iterrows():
            n = pd.to_numeric(pd.Series([r.get("position")]), errors="coerce").iloc[0]
            if pd.isna(n):
                continue
            m = e_by_n.get(int(n))
            n_timed += m is not None
            desc = str(r["description"])
            _team = r.get("team")
            # CONFIRMED BUG (fixed 12/3: "why these are being tagged as UWW offensive possessions" -- Ripon@UWWhitewater clips
            # 88 / 95, "Joey Daun > Non Possession > Non Shooting Foul", came out as OUR offense). Synergy leaves the Team blank
            # on its foul clips and names the player who DREW the foul, so his team had the ball. The play-by-play play matched
            # to such a clip is the FOUL, whose team is the team that committed it -- the defense. So a foul clip with no Team
            # is left blank here and _pl_fill_blank_team gives it the named player's own team (55 clips were flipped, Olivet's
            # games included). Every other blank-Team clip still takes the matched play's team (the shooter's / ball handler's).
            _foul_clip = bool(re.search(r"\bfoul\b", str(r.get("result") or ""), re.I)
                              or "non possession" in desc.lower())
            if (_team is None or (isinstance(_team, float) and pd.isna(_team)) or not str(_team).strip()) and m is not None \
                    and not _foul_clip:
                _team = m.get("team")                      # the clip page had no Team: the matched play's team
            # CONFIRMED BUG (fixed; Film Tagging: "it is always showing the UWW lineup in the screener options even though in
            # this clip UWW is on defense"). Synergy gives the team as a 3-4 letter code ("WAS", "WWW"); matched against the
            # play-by-play's team names nothing overlapped, so EVERY clip fell back to UW-Whitewater -- counted as our
            # possession, with our five as the offense. A code is now turned into the team's name: WWW = us; the other code in
            # one of our games = that game's opponent; else the matched play-by-play play's team.
            _t = str(_team or "").strip()
            if re.fullmatch(r"[A-Z]{2,5}", _t):
                if _t == "WWW":
                    _team = _PL_UWW
                elif hint == "UWW" and _url_opp.get(str(_url)):
                    _team = _url_opp[str(_url)]
                elif m is not None and str(m.get("team") or "").strip():
                    _team = m.get("team")
            _bc = _bk_clock.get(int(n)) if _bk_clock else None
            rows.append({"Title": "", "Result": r.get("result"), "Date": str(gd0), "Pd.": None, "Clock": None,
                         "Player": r.get("player"), "Team": _team, "Game": r.get("clip_game"),
                         "Synergy String": desc, "#": int(n), "_route_hint": hint,
                         "game_date": gd0, "period": m["period"] if m is not None else (_bc[0] if _bc else None),
                         "time_remaining_seconds": m["time_remaining_seconds"] if m is not None else (_bc[1] if _bc else None),
                         "player": str(r.get("player") or "").strip(), "result": str(r.get("result") or "").strip(),
                         "game_code": r.get("clip_game"), "synergy_string": desc,
                         "synergy_play_type": (re.findall(r"^\s*\d*\s*[^>]+>\s*([^>]+?)\s*(?:>|$)", desc) or [None])[0],
                         "clip_number": int(n), "_vs": r.get("video_start_s"),
                         "_file": "(captured clips, no Title)", "_untagged": True,
                         "_bank": _bk is not None})
    out = pd.DataFrame(rows)
    if not out.empty:
        _fut = out["game_date"].notna() & (pd.to_datetime(out["game_date"]).dt.date >= reference_date.date())
        _fut &= ~out.get("_bank", pd.Series(False, index=out.index)).fillna(False).astype(bool)   # banked games stay
        out = out[~_fut].reset_index(drop=True)
        print(f"  Captured clips with no Title: {len(out)} clip(s) from {n_games} game(s) not in uww_plays.csv added as "
              f"play calls ({n_timed} placed on the play-by-play clock through the video-tagging match; the rest have no "
              f"half / clock, so no lineups). The app's Play review is where they get tagged.", flush=True)
    return out


globals().pop("_pl_app_answers_cache", None)        # app tags are re-read every run (new saves since the last run)
globals().pop("_pl_app_actions_cache", None)        # ...and the Actions tables
_pl_all_raw = _pl_load_all()
_pl_untagged = _pl_untagged_from_frames(_pl_all_raw)
if not _pl_untagged.empty:
    _pl_all_raw = pd.concat([_pl_all_raw, _pl_untagged], ignore_index=True)
    _pl_problems[:] = [p_ for p_ in _pl_problems if "not found in INPUT_DIR" not in p_]   # the file is optional now
# CONFIRMED BUG (fixed; coach: "Why was this one tagged as a UWW possession?" -- WashU clip 106, "3 Josh Kim > Non Possession >
# Non Shooting Foul"). Synergy leaves the Team column BLANK on its "Non Shooting Foul" clips (all 9 blank-Team clips of the
# WashU game were these). A UWW game's blank Team was read as UW-Whitewater, so every one became OUR offensive possession --
# here Richie Warren fouled Josh Kim at 15:08, WashU had the ball. Synergy names the player who DREW the foul, i.e. the
# offense (coach-confirmed earlier: clip 22, Metcalf-Grassman's Non Shooting Foul was Brock Marino's foul). A blank Team is
# now filled with the named player's own team: from the same game's other clips where he's listed with a team, else from
# the play-by-play's roster for that game. Only clips with no player stay blank.
def _pl_fill_blank_team(raw):
    if raw.empty or "Team" not in raw.columns or "player" not in raw.columns:
        return raw
    _blank = raw["Team"].isna() | (raw["Team"].astype(str).str.strip().isin(["", "nan", "None"]))
    _named = raw["player"].notna() & (raw["player"].astype(str).str.strip() != "")
    if not (_blank & _named).any():
        return raw
    raw = raw.copy()
    _nm = lambda s: re.sub(r"[^a-z]+", "", str(s).lower())
    _gk = lambda r: (str(r.get("game_code") or ""), str(r.get("game_date") or "")[:10])
    known = {}                                   # (game, player) -> Team, from the same game's other clips
    for _, r in raw[~_blank & _named].iterrows():
        known.setdefault((_gk(r), _nm(r["player"])), str(r["Team"]).strip())
    pbp = {}                                     # (date, player) -> team label, from the play-by-play
    for _src in ("pbp_events", "pbp_events_upcoming"):
        _ev = globals().get(_src)
        if isinstance(_ev, pd.DataFrame) and not _ev.empty and {"player", "team", "game_date"} <= set(_ev.columns):
            for (_d, _p, _t), _ in _ev.dropna(subset=["player", "team", "game_date"]).groupby(
                    [_ev["game_date"].astype(str).str[:10], "player", "team"]):
                pbp.setdefault((_d, _nm(_p)), _t)
    n_clip = n_pbp = 0
    for i in raw.index[_blank & _named]:
        r = raw.loc[i]
        t = known.get((_gk(r), _nm(r["player"])))
        if t:
            n_clip += 1
        else:
            d0 = pd.to_datetime(r.get("game_date"), errors="coerce")
            for dd in (0, -1, 1):
                if pd.isna(d0):
                    break
                t = pbp.get(((d0 + pd.Timedelta(days=dd)).strftime("%Y-%m-%d"), _nm(r["player"])))
                if t:
                    n_pbp += 1
                    break
        if t:
            raw.at[i, "Team"] = t
    if n_clip or n_pbp:
        print(f"  Blank Team on {int((_blank & _named).sum())} clip(s) (Synergy's Non Shooting Foul clips): filled with the named "
              f"player's own team -- {n_clip} from his other clips in the game, {n_pbp} from the play-by-play "
              f"(he drew the foul, so his team had the ball)", flush=True)
    return raw


_pl_all_raw = _pl_fill_blank_team(_pl_all_raw)
_pl_all_raw["_route"] = _pl_route(_pl_all_raw) if not _pl_all_raw.empty else None
_pl_split = {r: (_pl_all_raw[_pl_all_raw["_route"] == r].drop(columns="_route").reset_index(drop=True)
                 if not _pl_all_raw.empty else pd.DataFrame()) for r in ("UWW", "Opponent", "Other")}
if not _pl_all_raw.empty:
    _games = {r: (_pl_txt(g["game_code"]) + _pl_txt(g["game_date"])).nunique() for r, g in _pl_all_raw.groupby("_route")}
    print("  Play clips by game type: " + ", ".join(
        f"{r} {len(_pl_split[r])} clip(s) in {int(_games.get(r, 0))} game(s)" for r in ("UWW", "Opponent", "Other")))

# ---- UW-Whitewater ------------------------------------------------------------------------------------
_pl_uww_raw = _pl_split["UWW"]
_pl_roster = set(pbp_events["player"].dropna().astype(str)) if not pbp_events.empty else set()
_pl_uww = _pl_decode_all(_pl_uww_raw, _pl_roster | set(_pl_uww_raw.get("player", [])))
if not _pl_uww.empty:
    _pl_uww = _pl_match(_pl_uww, pbp_events, lambda c, labels: _pl_team_label(c["Team"], labels) or _PL_UWW)
    _pl_uww["side"] = "UWW"
    _pl_uww = _pl_possession_side(_pl_uww, _PL_UWW)
    # UWW's opponent in that game, from the play-by-play itself.
    _pl_date_opp = (pbp_events.dropna(subset=["game_date"]).groupby("game_date")["opponent"].first().to_dict()
                    if not pbp_events.empty else {})
    _pl_uww["opponent"] = _pl_uww["game_date"].map(_pl_date_opp)
    # CONFIRMED BUG (fixed; UWW @ Carroll 11/7/26 from Synergy before FastScout posted its play-by-play: Carroll's
    # possessions had NO offense team, so Film Tagging and the tables lost them). With no play-by-play for the date, the
    # opponent comes from UWW's schedule, else from the clips' own Team column (the team that isn't us).
    _miss_o = _pl_uww["opponent"].isna()
    if _miss_o.any():
        _sched_o = {}
        _us = globals().get("uww_team_schedule")
        if isinstance(_us, pd.DataFrame) and not _us.empty and "opponent" in _us.columns:
            for _, _sr in _us.iterrows():
                _sgd = _sr.get("game_date")
                if _sgd is None or (not isinstance(_sgd, str) and pd.isna(_sgd)):
                    try:
                        _sgd = parse_schedule_date(_sr.get("date"), globals().get("uww_season_start_year"))
                    except Exception:
                        _sgd = None
                if _sgd is not None and not (not isinstance(_sgd, str) and pd.isna(_sgd)):
                    _sched_o[pd.Timestamp(_sgd).date()] = str(_sr["opponent"])
        for _d0 in _pl_uww.loc[_miss_o, "game_date"].dropna().unique():
            _o = _sched_o.get(pd.Timestamp(_d0).date())
            if not _o and "Team" in _pl_uww.columns:
                _tm = _pl_uww.loc[_pl_uww["game_date"] == _d0, "Team"].dropna().astype(str)
                _tm = _tm[~_tm.str.contains("whitewater|^WWW$", case=False, regex=True)]
                _o = _tm.mode().iloc[0] if len(_tm) else None
            if _o:
                _pl_uww.loc[_miss_o & (_pl_uww["game_date"] == _d0), "opponent"] = _o
    # Who actually had the ball -- no longer "always us". On a defensive possession the opponent is the
    # offense and we are the defense.
    _pl_uww_off = _pl_uww["possession_side"] == "Offense"
    _pl_uww["offense_team"] = _pl_uww["opponent"].where(~_pl_uww_off, _PL_UWW)
    _pl_uww["defense_team"] = _pl_uww["opponent"].where(_pl_uww_off, _PL_UWW)
    _pl_uww["on_court_lineup"] = _pl_lineup_for(_pl_uww, pbp_events, "uww_lineup")
    # Both fives, by who had the ball (requested) -- the tag model uses them to learn matchups and to limit
    # "who screened" / "who guarded the screen" to the players actually on the floor.
    _pl_uww_their5 = _pl_lineup_for(_pl_uww, pbp_events, "opp_lineup")
    _pl_uww["offense_lineup"] = _pl_uww["on_court_lineup"].where(_pl_uww_off, _pl_uww_their5)
    _pl_uww["defense_lineup"] = _pl_uww_their5.where(_pl_uww_off, _pl_uww["on_court_lineup"])
    _pl_uww["personnel_grouping_type"] = _pl_uww["on_court_lineup"].apply(lambda lu: _pg_grouping_label(lu, _pg_uww_bigs))
    _pl_uww["game_situation"] = _pl_lineup_for(_pl_uww, pbp_events, "game_situation")
    _pl_uww["game_situation"] = _pl_situation_by_clock(_pl_uww, pbp_events)
    _pl_uww["shot_clock_used"] = _pl_lineup_for(_pl_uww, pbp_events, "shot_clock_used")
    _pl_uww["shot_clock_max"] = _pl_lineup_for(_pl_uww, pbp_events, "shot_clock_max")
    _pl_uww = _pl_infer_situation(_pl_uww, pbp_events)
    _pl_uww = _pl_name_defenders(_pl_uww)
    pbp_events = _pl_attach(pbp_events, _pl_uww)

# ---- Upcoming opponent --------------------------------------------------------------------------------
_pl_opp_raw = _pl_split["Opponent"]
# CONFIRMED BUG (fixed 12/26, found with "Why am I missing a lot of the Offensive stuff from the latest COE, St. Norberts, and
# Hamline scouting reports"): a clip whose Team matched no known name was treated like a BLANK Team -- "assumed offense" of the
# scouted team. All 84 of MSOE's possessions in Coe @ MSOE counted as Coe's, and with no play-by-play every River Falls
# possession counted as Hamline's. In a game where other clips do name the scouted team, a different name is the other team.
_PL_OPP_GAMES = set()
if upcoming_opponent_short and not _pl_opp_raw.empty and "Team" in _pl_opp_raw.columns:
    for _, _pog in _pl_opp_raw.groupby(_pl_txt(_pl_opp_raw["game_code"]) + "|" + _pl_txt(_pl_opp_raw["game_date"])):
        if any(_pl_team_label(t_, {upcoming_opponent_short}) for t_ in _pog["Team"].dropna().astype(str).unique()):
            _PL_OPP_GAMES.add((str(_pog["game_code"].iloc[0]), str(_pog["game_date"].iloc[0])))


def _pl_opp_offense_label(c, labels):
    lab = _pl_team_label(c["Team"], labels)
    t = "" if pd.isna(c["Team"]) else str(c["Team"]).strip()
    if lab is None and t and (str(c.get("game_code")), str(c.get("game_date"))) in _PL_OPP_GAMES:
        return t
    return lab


_pl_opp_roster = (set(pbp_events_upcoming["player"].dropna().astype(str))
                  if not pbp_events_upcoming.empty else set())
_pl_opp = _pl_decode_all(_pl_opp_raw, _pl_opp_roster | set(_pl_opp_raw.get("player", [])))
if not _pl_opp.empty:
    # The file is supposed to be THIS week's opponent. If none of its Team values overlap the upcoming
    # opponent's name, it is last week's file -- say so rather than scouting the wrong team.
    # CONFIRMED BUG (fixed; MSOE scrimmage run: the opponent's captured games never became play calls). Only the coach-tagged
    # rows are checked here -- clips captured from the upcoming opponent's own game pages are their games by where they came
    # from, and their Team is often blank (Synergy's clip page), which made this check throw every one of them away.
    _pl_tagged_opp = _pl_opp[_pl_opp["_untagged"].isna() | ~_pl_opp["_untagged"].fillna(False).astype(bool)] \
        if "_untagged" in _pl_opp.columns else _pl_opp
    _pl_teams = _pl_tagged_opp["Team"].dropna().unique()
    if upcoming_opponent_short and len(_pl_teams) and not any(_pl_team_label(t, {upcoming_opponent_short}) for t in _pl_teams):
        _pl_problems.append(f"Upcoming-opponent clips are for {list(_pl_teams)}, not {upcoming_opponent_short} -- "
                            f"check the Team column. Opponent play calls skipped.")
        _pl_opp = pd.DataFrame()
if not _pl_opp.empty:
    _pl_opp = _pl_match(_pl_opp, pbp_events_upcoming, _pl_opp_offense_label)
    _pl_opp["side"] = "Opponent"
    _pl_opp = _pl_possession_side(_pl_opp, upcoming_opponent_short)
    _pl_opp_off = _pl_opp["possession_side"] == "Offense"
    # In pbp_events_upcoming, `opponent` is the THIRD PARTY they played that game.
    _pl_up_opp = (pbp_events_upcoming.dropna(subset=["game_date"]).groupby("game_date")["opponent"].first().to_dict()
                  if not pbp_events_upcoming.empty else {})
    _pl_opp["opponent"] = _pl_opp["game_date"].map(_pl_up_opp)
    # (12/26) no play-by-play for the date: the other team is the one its clips name
    for _, _oi in _pl_opp[_pl_opp["opponent"].isna()].groupby(["game_code", "game_date"], dropna=False).groups.items():
        _on = _pl_opp.loc[_oi][~_pl_opp_off.loc[_oi]]["team"].dropna().astype(str)
        if len(_on):
            _pl_opp.loc[_oi, "opponent"] = _on.mode().iloc[0]
    # CONFIRMED BUG (fixed; MSOE film: 91 of MSOE's own possessions had no offense team, so every offense-only read --
    # their sets, the go-to-set key, film coverage -- skipped them). A clip with a blank Team is taken as the upcoming
    # opponent's offense (_pl_possession_side), but offense_team was copied from that blank Team. It now names them.
    _pl_opp_team_known = _pl_opp["team"].notna() & (_pl_opp["team"].astype(str).str.strip() != "")
    _pl_opp["offense_team"] = (_pl_opp["team"].where(_pl_opp_team_known, upcoming_opponent_short)
                               .where(_pl_opp_off, _pl_opp["opponent"]))
    _pl_opp["defense_team"] = _pl_opp["opponent"].where(_pl_opp_off, upcoming_opponent_short)
    _pl_other = _pl_opp["team"].notna() & (_pl_opp["team"] != upcoming_opponent_short)
    if int(_pl_other.sum()):
        print(f"  Upcoming-opponent games: {int(_pl_other.sum())} clip(s) are the OTHER team's offense -- kept, "
              f"but excluded from {upcoming_opponent_short}'s play-call scouting.")
    _pl_opp["on_court_lineup"] = _pl_lineup_for(_pl_opp, pbp_events_upcoming, "self_lineup")
    _pl_opp_their5 = _pl_lineup_for(_pl_opp, pbp_events_upcoming, "their_lineup")
    _pl_opp["offense_lineup"] = _pl_opp["on_court_lineup"].where(_pl_opp_off, _pl_opp_their5)
    _pl_opp["defense_lineup"] = _pl_opp_their5.where(_pl_opp_off, _pl_opp["on_court_lineup"])
    _pl_opp["personnel_grouping_type"] = _pl_opp["on_court_lineup"].apply(lambda lu: _pg_grouping_label(lu, _pg_opp_bigs))
    _pl_opp["game_situation"] = _pl_lineup_for(_pl_opp, pbp_events_upcoming, "game_situation")
    _pl_opp["game_situation"] = _pl_situation_by_clock(_pl_opp, pbp_events_upcoming)
    _pl_opp["shot_clock_used"] = _pl_lineup_for(_pl_opp, pbp_events_upcoming, "shot_clock_used")
    _pl_opp["shot_clock_max"] = _pl_lineup_for(_pl_opp, pbp_events_upcoming, "shot_clock_max")
    _pl_opp = _pl_infer_situation(_pl_opp, pbp_events_upcoming)
    _pl_opp = _pl_name_defenders(_pl_opp)
    pbp_events_upcoming = _pl_attach(pbp_events_upcoming, _pl_opp)

# ---- Other teams' games (training data for the tag model only) ------------------------------------------
_pl_other_raw = _pl_split["Other"]
_pl_other = _pl_decode_all(_pl_other_raw, set(_pl_other_raw.get("player", []))) if not _pl_other_raw.empty else pd.DataFrame()
if not _pl_other.empty:
    # No play-by-play for these games: points come from the Result tag, situation from Synergy.
    _pl_other = _pl_match(_pl_other, pd.DataFrame(columns=["team", "player", "game_date", "event_type"]),
                          lambda c, labels: (str(c["Team"]).strip() if pd.notna(c["Team"]) else None) or None)
    _pl_other = _pl_saved_clocks(_pl_other)
    _pl_other["side"] = "Other"
    _pl_other["possession_side"] = "Offense"   # from the point of view of the team with the ball
    _pl_other["team"] = _pl_txt(_pl_other["Team"]).str.strip()
    _pl_other["offense_team"] = _pl_other["team"]
    _pl_game_teams = (_pl_other.groupby(["game_code", "game_date"])["team"].apply(lambda t: sorted(set(t)))
                      .to_dict())
    _pl_other["defense_team"] = _pl_other.apply(
        lambda r: next(iter(set(_pl_game_teams.get((r["game_code"], r["game_date"]), [])) - {r["team"]}), None)
        if len(set(_pl_game_teams.get((r["game_code"], r["game_date"]), [])) - {r["team"]}) == 1 else None, axis=1)
    _pl_other["opponent"] = _pl_other["defense_team"]
    _pl_other = _pl_infer_situation(_pl_other, pd.DataFrame())
    # CONFIRMED BUG (fixed; the Thiel @ Platteville run made no Film Tagging batch and tracked nothing): "Other" plays are
    # split off into play_calls_other below, which Film Tagging and tracking never read. A banked game (BANK_GAMES) is
    # marked side "Banked": it stays with the play calls (Film Tagging, tracking), and every scouting table -- they take
    # only "UWW" / "Opponent" -- still leaves it out until its team is the upcoming opponent.
    if "bank_game_for" in globals() and bank_games():
        _bm = pd.Series([bank_game_for(game_date=r.get("game_date"), teams=(r.get("offense_team"), r.get("defense_team"),
                                                                             r.get("game_code"))) is not None
                         for _, r in _pl_other.iterrows()], index=_pl_other.index)
        if _bm.any():
            _pl_other.loc[_bm, "side"] = "Banked"
            print(f"  Banked games: {int(_bm.sum())} clip(s) kept for Film Tagging / tracking, left out of every scouting "
                  "table until their team is the upcoming opponent", flush=True)

if _PL_CLOCK_LOG:
    _pcl = pd.DataFrame(_PL_CLOCK_LOG, columns=["date", "game", "plays", "off"])
    print(f"  Game clock: {len(_pcl)} game(s) lined up with the play-by-play, {int(_pcl['plays'].sum())} plays; Synergy's own clock was off by "
          f"{_pcl['off'].median():.0f} s in the usual game, most in "
          + ", ".join(f"{r_.game} ({r_.off:.0f} s)" for r_ in _pcl.sort_values("off", ascending=False).head(3).itertuples()), flush=True)

for _df_name in ("pbp_events", "pbp_events_upcoming"):
    _df = globals()[_df_name]
    for _col in _PL_EVENT_COLS:
        if _col not in _df.columns:
            _df[_col] = None

# ---- Captured frames, joined onto each clip ---------------------------------------------------------------
# CONFIRMED CHANGE (requested): the frame-capture cell records where each clip's 5 frames are
# (uww_clip_frames.csv); the tag model below the play-calls cell learns from them. The clip page and the
# export describe the same clip with the SAME Synergy description and player, but can date a game a day apart
# (the Oshkosh game is "Jan 2, 2026" on the clip page, 1/3/2026 in the export), so the join is description +
# player, the nearest date within a day, then the n-th occurrence in clip order (repeated descriptions such
# as free throws stay one-to-one).
_PL_FRAME_COLS = ["frame_files", "track_files", "track_times", "video_start_s"]


def _pl_attach_frames(clips):
    clips = clips.copy()
    cf = globals().get("clip_frames")
    for c in _PL_FRAME_COLS:
        clips[c] = None
    if clips.empty or not isinstance(cf, pd.DataFrame) or cf.empty or "frame_files" not in cf.columns:
        return clips
    norm = lambda s: s.astype(str).str.replace(r"\s+", " ", regex=True).str.strip().str.lower()
    for _c in ("track_files", "track_times", "video_start_s"):
        if _c not in cf.columns:
            cf = cf.assign(**{_c: None})
    v = cf[cf["frame_files"].notna()].copy()
    if v.empty:
        return clips
    v["_key"] = norm(v["description"]) + "|" + norm(v["player"])
    v["_date"] = pd.to_datetime(v["clip_date"], errors="coerce").dt.date
    v["_pos"] = pd.to_numeric(v["position"], errors="coerce")
    v = v.sort_values(["_key", "_date", "_pos"]).drop_duplicates(["_key", "_date", "_pos"], keep="last")
    v["_occ"] = v.groupby(["_key", "_date"]).cumcount()
    dates_by_key = v.groupby("_key")["_date"].apply(lambda d: sorted(set(x for x in d if x is not None)))
    c = clips.copy()
    c["_key"] = norm(c["synergy_string"]) + "|" + norm(c["player"])
    c["_ord"] = pd.to_numeric(c.get("clip_number"), errors="coerce")

    def _near(row):
        cands = dates_by_key.get(row["_key"], [])
        gd = row["game_date"]
        if gd is None or pd.isna(gd):
            return None
        gd = pd.Timestamp(gd).date()
        best = min(cands, key=lambda d: abs((d - gd).days), default=None)
        return best if best is not None and abs((best - gd).days) <= 1 else None
    c["_vdate"] = c.apply(_near, axis=1)
    # CONFIRMED BUG (fixed; the clip-order check flagged 4 WWW@AC clips): a game exported with every clip number = 0 left the
    # order of identical plays (same Synergy String + player) to chance, so the 2nd "Brock Marino post-up" could get the 1st one's
    # frames. Ties on the clip number now fall back to game order (period, then clock counting down), with a stable sort.
    _pd_rank = c["period"].astype(str).map(lambda x: {"H1": 1, "H2": 2}.get(x, 3 if x.startswith("OT") else 9)) \
        if "period" in c.columns else 0
    c["_pd_o"] = _pd_rank
    c["_clk_o"] = -pd.to_numeric(c.get("time_remaining_seconds"), errors="coerce").fillna(-1) if "time_remaining_seconds" in c.columns else 0
    c = c.sort_values(["_key", "_vdate", "_ord", "_pd_o", "_clk_o"], kind="mergesort")
    c["_occ"] = c.groupby(["_key", "_vdate"], dropna=False).cumcount()
    m = c.reset_index().merge(v[["_key", "_date", "_occ"] + _PL_FRAME_COLS],
                              left_on=["_key", "_vdate", "_occ"], right_on=["_key", "_date", "_occ"],
                              how="left", suffixes=("_drop", ""))
    m = m.set_index("index")
    for col in _PL_FRAME_COLS:
        clips[col] = m[col].reindex(clips.index)
    return clips


# ---- One table of every clip -------------------------------------------------------------------------
PLAY_CALL_COLS = [
    "play_call_as_tagged",     # CONFIRMED CHANGE 11/23: the call as tagged, when play_call_remap.csv changed it
    "side", "scouted_opponent", "offense_team", "defense_team", "opponent", "game_date", "game_code", "period",
    "time_remaining_seconds", "player", "result", "points", "points_source", "matched_event", "matched_by",
    "synergy_period", "synergy_clock_s",       # (12/26) as Synergy logged them; period / time_remaining_seconds are the real ones
    "play_title", "play_call", "play_series", "play_situation", "play_formation", "play_set", "play_actions",
    "primary_action", "play_location", "finish_spot", "featured_player", "decode_quality", "decode_note",
    # Film Tagging's Actions table (requested): what started each action and what each screener did
    "trigger_actions", "screener_actions", "action_players", "action_results", "screen_taggers",
    "synergy_play_type", "synergy_string", "on_court_lineup", "personnel_grouping_type", "game_situation",
    "shot_clock_used", "shot_clock_max", "shot_clock_situation",
    # NEW: the defense this offense faced on the clip, from the coaches' updated Title tagging (see
    # decode_defense_tag). "defense_team" above is WHICH team was on defense; these are WHAT they played.
    "defense_type", "defense_press", "defense_press_formation", "defense_coverage",
    # A coach's play call that names the OTHER team (see _pl_foreign_call): kept on the clip, kept out of the
    # play tables. Listed here because a column missing from PLAY_CALL_COLS is silently reindexed away.
    "call_names_other_team",
    # Offense vs Defense possession, and the unambiguous split of the four fields above (see
    # _pl_possession_side). Prefer defense_faced / defense_played over the raw defense_type downstream:
    # the raw field means opposite things on offensive and defensive possessions.
    "possession_side", "defense_faced", "defense_played", "coverage_faced", "coverage_played",
    "press_faced", "press_played", "press_formation_faced", "press_formation_played",
    # NEW (structured tags): which format the Title was read with, the ordered offensive details, and each
    # defensive coverage paired to the screen it answered ("Down Screen (#5): Top Lock | Ball Screen (#12): Drop").
    "tag_format", "play_details", "defense_formation", "defense_details", "coverage_detail",
    # NEW: where play_situation came from (Tag / Play-by-play (timeout) / Synergy / Default) and the coverage
    # detail with defender names filled in from the jersey numbers.
    "situation_source", "coverage_defenders",
    # NEW (11/22): Synergy's own game id and play id for the clip (_syn_attach_iids) -- the brief's "watch in Synergy" links.
    # (a column missing from this list is reindexed away -- the Thiel "skipped" lesson)
    "synergy_game_id", "synergy_iid",
    # NEW: the matched play-by-play event's event_order (links a clip to its play-by-play row)
    "pbp_event_order",
    # NEW: where this clip's captured frames are (frame-capture cell) and its place in the export -- the tag
    # model cell after this one adds its predictions (pred_*) and the Suggested Title.
    "frame_files", "clip_number",
    # NEW: both teams' five on the floor, by who had the ball (from the play-by-play lineups).
    "offense_lineup", "defense_lineup",
    # NEW: this clip's dense tracking frames (frame-capture cell), read by the player-tracking cell, and each
    # frame's time in the full-game video (links possessions to each other).
    "track_files", "track_times", "video_start_s",
    # CONFIRMED BUG (fixed 11/18): "skipped" was missing from this list, so the reindex just below threw away the
    # column _pl_apply_app_tags had filled a moment earlier -- "Skipped in the app: 196 clip(s)" was printed and then
    # the flag was gone. 55c tag_queue falls back to all-False when the column isn't there, so every clip a coach
    # skipped was offered again: the 11/18 11:39 run built a 196-clip batch for 2026-11-06 Thiel@UWPlatteville, a
    # game a coach had skipped WHOLE at 11:11, and the 14 single-clip skips were being re-offered too.
    "skipped",
    # (12/2) a clip from an exhibition game (non-D-III opponent, see _pl_exhibition_mask): kept for Film Tagging,
    # left out of every table built from film
    "exhibition",
    # (12/2) Play Call Subcategory -- "Twins" + "Left", "Ram" + "15" -- from Film Tagging or play_call_remap.csv
    "play_call_sub",
    # (12/3) a "<press> into <defense>" tag as it was written, before 47 split it into the press and the defense
    "defense_as_tagged",
]
_pl_frames = []
for _f in (_pl_uww, _pl_opp, _pl_other):
    if _f is None or _f.empty:
        continue
    _f = _pl_attach_frames(_f)
    _f["scouted_opponent"] = upcoming_opponent_short
    _f["matched_event"] = _f["event_index"].notna()
    # Bucketed for the "Shot clock tendencies" breakdown. Boundaries are seconds USED (not remaining),
    # scaled to the standard 30-second clock -- an offensive-rebound putback (20-second max) can only ever
    # land in Early or Organized, which is correct: it genuinely can't have used more than 20 seconds.
    _sc_used = pd.to_numeric(_f["shot_clock_used"], errors="coerce") if "shot_clock_used" in _f.columns \
        else pd.Series(float("nan"), index=_f.index)
    _f["shot_clock_situation"] = pd.cut(
        _sc_used, bins=[-0.01, 9, 19, 100],
        labels=["Early clock (0-9 sec used)", "Organized offense (10-19 sec used)", "Late clock (20+ sec used)"],
    ).astype(object).where(_sc_used.notna(), None)
    _pl_frames.append(_f.reindex(columns=PLAY_CALL_COLS))
play_calls = pd.concat(_pl_frames, ignore_index=True) if _pl_frames else pd.DataFrame(columns=PLAY_CALL_COLS)
# Other teams' games are kept apart: the scouting tables, brief and app only ever see UWW and upcoming-
# opponent clips (play_calls), exactly as before. The tag model trains on both.
if isinstance(globals().get("clip_frames"), pd.DataFrame) and not clip_frames.empty:
    print(f"  Frames matched to {int(play_calls['frame_files'].notna().sum())} of {len(play_calls)} clip(s) "
          f"({len(clip_frames)} captured).")
    # CONFIRMED CHANGE (coach: "frames for three games but only one gets a Play review"). Frames only become play
    # calls (and then tracking and reviews) when the game's clips are in the tagged export (uww_plays.csv) -- say, page
    # by page, what was captured and what matched, and which tagged games have no frames yet.
    _used_ff = set(play_calls["frame_files"].dropna().astype(str))
    for (_lab, _url), _cfp in clip_frames.groupby([clip_frames.get("source_label", pd.Series("", index=clip_frames.index)),
                                                   clip_frames.get("source_url", pd.Series("", index=clip_frames.index))],
                                                  dropna=False):
        _n_m = int(_cfp["frame_files"].dropna().astype(str).isin(_used_ff).sum())
        _note = ("" if _n_m else " -- NONE match a tagged clip: this game isn't in uww_plays.csv (export its clips from "
                                 "Synergy into it to track and review them)")
        print(f"    captured page {str(_lab)[:45]!r}: {len(_cfp)} clip(s), {_n_m} matched to tagged clips{_note}")
    for (_gd, _gc), _g in play_calls.groupby(["game_date", "game_code"], dropna=False):
        if _g["frame_files"].isna().all():
            if (_g["side"] == "Other").all():
                print(f"    tagged game {_gd} {_gc}: {len(_g)} clip(s), no frames -- a game between two other teams (not UWW or the "
                      f"upcoming opponent), which Frame capture doesn't capture; used from its Titles only")
                continue
            print(f"    tagged game {_gd} {_gc}: {len(_g)} clip(s), NO frames -- capture it (Frame capture, "
                  f"VISION_ONLY_GAME = that game)")


class FramesNotReady(Exception):
    """Raised to STOP the notebook when captured frames and the tagged plays (uww_plays.csv) don't line up."""


# CONFIRMED CHANGE (requested: stop the notebook when (1) a game has frames captured but isn't in uww_plays.csv, or
# (2) plays in uww_plays.csv don't have frames captured yet). A small allowance per game for clips the capture
# occasionally misses; FRAMES_STOP_IGNORE_GAMES for games you've decided not to capture / tag; a test capture
# (VISION_TEST_CLIPS) only gets a note. Raised at the top level (no try/except around it), so it halts "Run All".
if isinstance(globals().get("clip_frames"), pd.DataFrame) and not clip_frames.empty and globals().get("FRAMES_STOP_FOR_GAPS", True):
    _ign = [str(x).lower() for x in globals().get("FRAMES_STOP_IGNORE_GAMES", [])]
    _ignored = lambda *labels: any(i and any(i in str(l).lower() for l in labels) for i in _ign)
    _allow = int(globals().get("FRAMES_MISSING_PLAYS_ALLOWED", 2))
    # CONFIRMED CHANGE (requested 11/19, after the 11/18 20:59 brief stopped on "2026-11-14 Elmhurst Bluejays vs Hope
    # Flying Dutchmen: 178 clip(s) captured, none in uww_plays.csv"). That run had REFERENCE_DATE = 2026-11-13 to rebuild
    # the Ripon brief, so both 11/14 games were in the FUTURE and belonged to no side of the run -- their captured frames
    # looked orphaned and this guard stopped a run that was working as asked. A game played AFTER the reference date
    # cannot be part of that run, so it is noted and skipped instead. Frames for games ON or BEFORE the date are still
    # checked exactly as before, which is what the guard is for.
    # (12/4) the run's own date (01's reference_date -- what the play calls above were cut at), else REFERENCE_DATE
    _fr_ref = pd.to_datetime(globals().get("reference_date") or globals().get("REFERENCE_DATE"), errors="coerce")

    def _fr_game_date(lab, rows):
        """The captured game's own date: its label starts with it ("2026-11-14 Ripon Red Hawks"), else clip_date."""
        _m = re.match(r"\s*(\d{4}-\d{2}-\d{2})", str(lab))
        if _m:
            return pd.to_datetime(_m.group(1), errors="coerce")
        for _c in ("clip_date", "game_date", "date"):
            if _c in rows.columns:
                _d = pd.to_datetime(rows[_c], errors="coerce").dropna()
                if len(_d):
                    return _d.min()
        return pd.NaT
    _gaps_capt, _gaps_tag, _gaps_part = [], [], []
    _used_ff = set(play_calls["frame_files"].dropna().astype(str))
    for (_lab, _url), _cfp in clip_frames.groupby([clip_frames.get("source_label", pd.Series("", index=clip_frames.index)),
                                                   clip_frames.get("source_url", pd.Series("", index=clip_frames.index))],
                                                  dropna=False):
        # CONFIRMED BUG (fixed; the run stopped on "2026-02-21 Ripon Red Hawks vs Beloit Buccaneers: 175 clip(s) captured,
        # none in uww_plays.csv" when its Synergy export had written 0 videos -- every row was an error, nothing captured):
        # a game whose rows have NO frames at all isn't "captured"; it gets a note and the run goes on.
        if _cfp["frame_files"].dropna().astype(str).str.strip().eq("").all():
            print(f"  (frame check: {_lab}: no frames captured yet ({len(_cfp)} clip row(s), all with errors) -- not "
                  "stopping; re-export it in Synergy Editor and it is captured next run)", flush=True)
            continue
        # CONFIRMED BUG (fixed 11/15): a game whose captured clips have NO Synergy description (an export made before
        # Synergy coded the game) can never become play calls -- _pl_untagged_from_frames needs the description -- so the
        # old "export its tagged clips from Synergy into uww_plays.csv" stop asked for something no export could give.
        # It is a note now, with the real cause. (46 no longer registers such an export at all; this covers the clips
        # already in uww_clip_frames.csv from before that fix.)
        if "description" in _cfp.columns and not _cfp["description"].notna().any():
            print(f"  (frame check: {_lab}: {len(_cfp)} captured clip(s) have no Synergy description -- the export was "
                  f"made before Synergy coded the game, so no play calls can be built from it. Re-export the game once "
                  f"Synergy's coding is up; not stopping the run.)", flush=True)
            continue
        if not _cfp["frame_files"].dropna().astype(str).isin(_used_ff).any() and not _ignored(_lab, _url):
            _gdt = _fr_game_date(_lab, _cfp)
            if pd.notna(_fr_ref) and pd.notna(_gdt) and _gdt.date() > _fr_ref.date():
                print(f"  (frame check: {_lab}: played after this run's reference date "
                      f"({_fr_ref.date()}) -- not part of this run, so its {len(_cfp)} captured clip(s) are not a gap)",
                      flush=True)
                continue
            _gaps_capt.append(f"    - {_lab}: {len(_cfp)} clip(s) captured, none in uww_plays.csv")
    for (_gd, _gc), _g in play_calls.groupby(["game_date", "game_code"], dropna=False):
        if _ignored(f"{_gd} {_gc}", _gc, _gd):
            continue
        # CONFIRMED BUG (fixed; the run stopped on "2026-01-03 WEC@WSP: 140 tagged play(s), NO frames"): games between two
        # other teams ("Other" -- not UWW, not the upcoming opponent) are never captured by Frame capture, so they can never
        # get frames. They don't stop the run; their Titles still feed the tag model.
        if "side" in _g.columns and (_g["side"] == "Other").all():
            continue
        _miss = _g[_g["frame_files"].isna()]
        # CONFIRMED CHANGE (the 2025-12-20 / 12-30 stops listed 242 + 36 "missing" plays that were almost all "Non Possession >
        # Free Throw" rows): free-throw lines in the tagged file are not possessions and Synergy's clip page doesn't list them, so
        # no capture can ever fill them. They don't count toward the gap check (FRAMES_COUNT_FREE_THROWS = True counts them again).
        if not globals().get("FRAMES_COUNT_FREE_THROWS", False) and len(_miss) < len(_g):
            _ft = _miss["synergy_string"].fillna("").astype(str).str.contains(r"Non Possession", case=False, regex=True)
            if _ft.any():
                print(f"  (frame check: {int(_ft.sum())} non-possession line(s) (free throws, no violation) in {_gd} {_gc} have no clip on Synergy's page and are not counted)")
            _miss = _miss[~_ft]
        # A tagged play with NO frames that is an exact copy (same period, clock, player, result and Synergy String) of another
        # row of the game that DOES have frames is a duplicate row in uww_plays.csv (e.g. the game exported twice, the copy with
        # clip number 0) -- no capture can fill it. It is counted and named, and doesn't stop the run
        # (FRAMES_COUNT_DUPLICATES = True counts them as gaps again).
        if len(_miss) and len(_miss) < len(_g) and not globals().get("FRAMES_COUNT_DUPLICATES", False):
            _k = ["synergy_period", "synergy_clock_s", "player", "result", "synergy_string"]
            if all(c in _g.columns for c in _k):
                _have = set(map(tuple, _g[_g["frame_files"].notna()][_k].astype(str).values))
                _dup = _miss[_k].astype(str).apply(tuple, axis=1).isin(_have)
                if _dup.any():
                    print(f"  (frame check: {int(_dup.sum())} play(s) in {_gd} {_gc} without frames are exact copies of plays "
                          f"that have frames -- duplicate rows in uww_plays.csv, e.g. clip number 0 -- not counted; "
                          f"remove the duplicates from the file when you can)")
                    _miss = _miss[~_dup]
        if len(_miss) == len(_g) and f"{_gc}|{str(_gd)[:10]}" in _pl_export_games():
            print(f"  (frame check: {_gd} {_gc} came in from a Synergy Export.csv -- coach tags only, no frames needed)")
            continue
        if len(_miss) == len(_g):
            _gaps_tag.append(f"    - {_gd} {_gc}: {len(_g)} tagged play(s), NO frames")
        elif len(_miss) > _allow:
            _ex = "; ".join(f"#{int(r['clip_number']) if pd.notna(r.get('clip_number')) else '?'} "
                            f"{str(r.get('synergy_string') or '')[:45]}" for _, r in _miss.head(5).iterrows())
            _gaps_part.append(f"    - {_gd} {_gc}: {len(_miss)} of {len(_g)} tagged plays have no frames (e.g. {_ex})")
    if _gaps_capt or _gaps_tag or _gaps_part:
        _test = bool(globals().get("VISION_TEST_CLIPS"))
        print("  " + "=" * 100)
        print(("  NOTE (test capture -- not stopping): " if _test else "  STOPPED: ")
              + "the captured frames and uww_plays.csv don't line up yet.")
        if _gaps_capt:
            print("  Games with frames captured that are NOT in uww_plays.csv -- export their tagged clips from Synergy into "
                  "uww_plays.csv:")
            print("\n".join(_gaps_capt))
        if _gaps_tag:
            print("  Tagged games with NO frames -- run Frame capture for each (VISION_ONLY_GAME = that game):")
            print("\n".join(_gaps_tag))
        if _gaps_part:
            print(f"  Tagged games missing frames for more than {_allow} play(s) -- rerun Frame capture for that game "
                  "(only the missing clips are captured):")
            print("\n".join(_gaps_part))
        print("  Then rerun from the Frame capture cell (or this cell, if only uww_plays.csv changed).")
        print("  To go on without a game, add it to FRAMES_STOP_IGNORE_GAMES (e.g. \"WEC@WSP\"); to turn this check off, "
              "FRAMES_STOP_FOR_GAPS = False.")
        print("  " + "=" * 100, flush=True)
        if not _test:
            raise FramesNotReady("captured frames and uww_plays.csv don't line up -- see the list printed above")

# ---- Motion, in coordination with what the team actually runs ---------------------------------------------------------
# CONFIRMED CHANGE (requested: "I don't want anything to just say 'motion', but instead it needs to be in coordination with
# the play call. Every team runs a motion offense but they all do things differently" -- recommendations 1, 2 and 6).
#   play_call_base   = the call as decoded before this step (e.g. "5 Out Motion")
#   play_call        = a Motion call becomes its FAMILY, from the first defining action:
#                      "Screen Motion", "DHO Motion", "Off-ball screen Motion", "Cutting Motion", "Drive Motion",
#                      "Motion (other)", or "Motion (no action tagged)" -- every table, the brief and the app read this
#   play_call_detail = formation + Motion + the first two actions in order ("5 Out Motion: DHO > Ball Screen"); a detail a
#                      team ran fewer than MOTION_DETAIL_MIN (3) times rolls up to "<family>: other"
#   play_call_family = the family alone ("Screen"); not-Motion calls keep their own call in every column.
# Coaches' typed answers are cleaned the same way (PLAY_ANSWER_ALIASES: typos, case, a defense typed as a play call), only
# when read -- nothing saved is changed.
PLAY_ANSWER_ALIASES = globals().get("PLAY_ANSWER_ALIASES") or {
    "play_call": {"intrnasntionrandommovement": None, "set bs": "Set", "twinsleft": "Twins", "m2m": None},
    "formation": {"motion": None, "theresnotreallyone": None},
    "primary_action": {"flair": "Flare", "isolation": "ISO", "blitzcollin": None},
    "ball_screen_coverage": {"hihghegde": "High Hedge", "highhegde": "High Hedge"},
    "offball_coverage": {"theremotionjacob": None, "2": None},
}
_MOTION_FAMILIES = [
    # CONFIRMED CHANGE (requested: "rename the Ball-screen Motion to be just Screen Motion")
    ("Screen", r"ball ?screen|\bbs\b|drag|pick|p&r|pnr|\bpc5\b|spain|double ball"),
    ("DHO", r"\bdho\b|hand ?off|weave|pistol|zoom|\bgive\b|follow"),
    ("Off-ball screen", r"down ?screen|stagger|flare|flair|cross ?screen|back ?screen|screen the screener|pin ?down|curl|"
                        r"flex|\bram\b|elevator|\bivo\b|iverson|ricky|rescreen|ghost|scissors|pat miller|away"),
    ("Cutting", r"cut|flash|backdoor|basket ?cut|split"),
    ("Drive", r"drive|\biso\b|isolation|double clear|clear"),
]
# moving the ball, not the action that defines the possession -- skipped to find the first defining action
_MOTION_SKIP = r"pass to corner|swing|twins|throw to the pinch|post entry|entry|\bflow\b|offensive rebound|no play|reversal"
MOTION_DETAIL_MIN = int(globals().get("MOTION_DETAIL_MIN", 3))


def _pl_answer_alias(field, v):
    """A coach's typed answer, cleaned (PLAY_ANSWER_ALIASES); None = not a real answer for this field."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return v
    k = re.sub(r"[^a-z0-9#]+", "", str(v).lower())
    al = PLAY_ANSWER_ALIASES.get(field, {})
    return al[k] if k in al else v


def _pl_motion_family(actions):
    """[action, ...] in order -> (family, [defining actions shown in the detail])."""
    acts = [a for a in actions if a and str(a).strip()]
    defining = [a for a in acts if not re.search(_MOTION_SKIP, str(a), re.I)]
    for a in defining:
        for fam, rx in _MOTION_FAMILIES:
            if re.search(rx, str(a), re.I):
                return fam, (defining or acts)[:2]
    if defining:
        return "other", defining[:2]
    return None, acts[:2]


def _pl_motion_detail(df):
    if df is None or df.empty or "play_call" not in df.columns:
        return df
    df = df.copy()
    for f, c in (("play_call", "play_set"), ("formation", "play_formation"), ("primary_action", "primary_action")):
        if c in df.columns:
            df[c] = df[c].map(lambda v, f=f: _pl_answer_alias(f, v))
    df["play_call_base"] = df["play_call"]
    df["play_call_detail"] = df["play_call"]
    df["play_call_family"] = None
    mot = df["play_call"].astype(str).str.contains(r"\bmotion\b", case=False, regex=True, na=False)
    for i in df.index[mot]:
        r = df.loc[i]
        acts = [a.strip() for a in str(r.get("play_actions") or "").split("|") if a.strip() and a.strip() != "nan"]
        if not acts and isinstance(r.get("primary_action"), str) and r.get("primary_action").strip():
            acts = [r.get("primary_action").strip()]
        fam, shown = _pl_motion_family(acts)
        sit = str(r.get("play_situation") or "")
        oob = next((x for x in ("BLOB", "SLOB") if sit.startswith(x)), None)
        pre = f"{oob} " if oob else ""
        form = r.get("play_formation")
        form = f"{form} " if isinstance(form, str) and form.strip() and form.lower() not in ("motion", "nan") else ""
        if fam is None:
            label = f"{pre}Motion (no action tagged)"
            detail = f"{pre}{form}Motion (no action tagged)"
        elif fam == "other":
            label = f"{pre}Motion (other)"
            detail = f"{pre}{form}Motion: " + " > ".join(shown)
        else:
            label = f"{pre}{fam} Motion"
            detail = f"{pre}{form}Motion: " + " > ".join(shown)
        # CONFIRMED CHANGE (requested: "Let's remove any of that code so that it stays what the coaches tagged it. I will
        # find a different way to group them later"): a Motion play call is NOT renamed any more -- "RIPON MOTION #3" stays
        # "RIPON MOTION #3" in play_call, play_call_detail and play_series. Only the family is noted (play_call_family, used
        # by the separate Motion breakdown table); label / detail above are no longer applied.
        df.at[i, "play_call_family"] = fam or "no action tagged"
    return df


play_calls = _pl_motion_detail(play_calls)
_n_mot = int(play_calls["play_call_family"].notna().sum()) if "play_call_family" in play_calls.columns else 0
if _n_mot:
    print(f"  Motion: {_n_mot} possession(s) with Motion in the play call -- kept as the coaches tagged them (family noted "
          "for the Motion breakdown table only)", flush=True)

# ---- Banked games: play-by-play and 5-man lineups (requested: "I need the hard parts built as well so that I can get the 5
# man lineups on the court for each team in film tagging") -------------------------------------------------------------
# CONFIRMED CHANGE. For each banked game (BANK_GAMES): its FastScout play-by-play -- a saved "<m>_<d>_<yy> ..._pbp.*" file in
# the inputs folder if there is one, else read live: the "for" team's FastScout page for that game's season, the schedule
# row with the same Synergy game ID (or date), its box score's Play By Play tab (saved for the next run). Both teams' fives
# are rebuilt from the substitutions (the same rule as the on-court lineups section: each half's starters = players whose
# first event isn't a sub-in, then subs applied in order), and each banked clip gets the fives on the floor at its half /
# clock (Synergy export) -- offense_lineup / defense_lineup, which Film Tagging shows.
def _syn_name_fit(team, syn):
    """How well a team's name fits Synergy's short one: the letters of its words found in it ("Coe Kohawks" in "CoeCollege" = 3,
    "Cal Lutheran Kingsmen" in "CalLutheran" = 11, in "Caltech" = 3; a school known by its initials counts too: MSOE)."""
    flat = re.sub(r"[^a-z]+", "", str(syn or "").lower())
    w = [x for x in re.findall(r"[a-z]+", str(team or "").lower())]
    n = sum(len(x) for x in {x for x in w if len(x) > 2 and x not in ("the", "college", "university", "uni", "wisconsin")} if x in flat)
    ini = "".join(x[0] for x in w)
    return n or (len(ini) if len(ini) >= 3 and flat.startswith(ini) else 0)


def _syn_side(team, off, dfn):
    """Which of a possession's two Synergy teams this is: "offense", "defense", or None when neither (or both alike) fits.
    CONFIRMED BUG (fixed 12/26, "Correct everything"): only words of 4+ letters were compared, so "Coe Kohawks" never fit "CoeCollege" and
    the two fives were written the wrong way round on 76 of Coe's 78 possessions against Stevens Point."""
    a, b = _syn_name_fit(team, off), _syn_name_fit(team, dfn)
    return "offense" if a > b else "defense" if b > a else None


def _syn_same_game(df, names):
    """True for the clips whose two teams are this Synergy game's two teams (a game a day apart against somebody else is not it:
    Coe @ MSOE on 12/19 took players from Coe v Stevens Point on 12/20)."""
    names = [n for n in dict.fromkeys(str(x) for x in names if isinstance(x, str) and x.strip())][:2]
    if len(names) < 2:
        return pd.Series(True, index=df.index)
    memo = {}

    def fits(o, d):
        o, d = (o if isinstance(o, str) else ""), (d if isinstance(d, str) else "")
        if (o, d) not in memo:
            so, sd = _syn_side(o, *names) if o else None, _syn_side(d, *names) if d else None
            memo[(o, d)] = (so is not None or not o) and (sd is not None or not d) and bool(so or sd) and not (so and so == sd)
        return memo[(o, d)]
    dcol = "defense_team" if "defense_team" in df.columns else "opponent"
    return pd.Series([fits(o, d) for o, d in zip(df["offense_team"], df[dcol])], index=df.index, dtype=bool)


def _bank_words_t(name):
    return {w for w in re.split(r"[^a-z]+", str(name or "").lower()) if len(w) > 3
            and w not in ("pioneers", "college", "university", "wisconsin")}


def _bank_pbp_raw(b):
    d = b["date"]
    stem = f"{d.month}_{d.day}_{d.strftime('%y')}"
    fw = _bank_words_t(b["for"])
    vd = globals().get("volume_dir") or INPUT_DIR
    for f_ in sorted(glob.glob(os.path.join(vd, f"{stem}*_pbp.*"))):
        if any(w in os.path.basename(f_).lower() for w in fw):
            try:
                return parse_pbp_mhtml(f_), os.path.basename(f_)
            except Exception as e:
                print(f"  [bank] {os.path.basename(f_)} not read ({type(e).__name__}: {e})", flush=True)
    if not (globals().get("fastscout_username") and globals().get("fastscout_password")):
        return None, "no saved play-by-play file and no FastScout login"
    # CONFIRMED BUG (fixed; Synergy names like "Wisconsin-(Platteville) Pioneers" missed the saved
    # "UW-Platteville Pioneers" schedule -- try the UW- spelling and the bare school word too)
    url = None
    _alts = [b["for"]]
    _m = re.match(r"\s*Wisconsin\s*-?\s*\(?\s*([A-Za-z .'-]+?)\s*\)?\s+(\S.*)$", str(b["for"]))
    if _m:
        _alts += [f"UW-{_m.group(1).strip()} {_m.group(2).strip()}", f"UW-{_m.group(1).strip()}"]
    for _n in _alts:
        if "_extra_find_team_url" in globals():
            try:
                url, _txt = _extra_find_team_url(_n)
            except Exception:
                url = None
        if url:
            break
    if not url:
        _sd = globals().get("volume_dir") or INPUT_DIR
        for _f in glob.glob(os.path.join(_sd, "* - Schedule*.html")):
            _team = os.path.basename(_f).split(" - Schedule")[0]
            if fw & _bank_words_t(_team) and "_extra_find_team_url" in globals():
                try:
                    url, _txt = _extra_find_team_url(_team)
                except Exception:
                    url = None
                if url:
                    break
    if not url:
        return None, f"{b['for']}'s FastScout page not found on the saved schedules"
    season = f"{(d.year if d.month >= 8 else d.year - 1) % 100:02d}"
    url = re.sub(r"season=\d+", f"season={season}", url) if "season=" in url else \
        url + ("&" if "?" in url else "?") + f"league={globals().get('FASTSCOUT_DOCS_LEAGUE') or 'NCAAB-III'}&season={season}"
    html_ = run_in_fastscout_session(lambda page, u=url: scrape_rendered_html(page, u))
    soup_ = BeautifulSoup(html_, "lxml")
    game_url = None
    for tr in [r for r in soup_.find_all("tr") if r.find_all("td")]:
        hrefs = [a["href"] for a in tr.find_all("a", href=True)]
        box = [h for h in hrefs if "/boxscore" in h]
        if not box:
            continue
        if b.get("gid") and any(b["gid"] in h.lower() for h in hrefs):     # (no ID -> match by date only)
            game_url = _resolve_team_link(box[0])
            break
        try:
            gd_ = parse_schedule_date(tr.find_all("td")[0].get_text(" ", strip=True), d.year if d.month >= 8 else d.year - 1)
            if gd_ is not None and abs((pd.Timestamp(gd_).normalize() - d).days) <= 1:
                game_url = _resolve_team_link(box[0])
        except Exception:
            pass
    if not game_url:
        return None, f"the game isn't on {b['for']}'s {season} FastScout schedule yet (or has no box score)"
    save = os.path.join(vd, f"{stem} {re.sub(r'[^A-Za-z0-9 ()@.-]+', ' ', b['label']).strip()}_pbp.html")
    raw = run_in_fastscout_session(lambda page, u=game_url, sp=save: scrape_pbp_live(page, u, save_path=sp))
    return raw, f"read from FastScout ({game_url})"


def _bank_lineups(raw, b):
    """Play-by-play events for both teams with each team's five ('lineup') at every event."""
    labels = raw.attrs.get("column_teams") or {}
    fw = _bank_words_t(b["for"])
    self_col = next((c for c in ("uww_text", "opp_text") if fw & _bank_words_t(labels.get(c))), "uww_text")
    other = labels.get("opp_text" if self_col == "uww_text" else "uww_text") or "Opponent"
    ev = build_pbp_events(raw, other, b["date"], self_team=b["for"], self_column=self_col)
    ev = ev[ev["event_type"] != "period_marker"].copy()
    tl = set(globals().get("TEAM_LEVEL_EVENT_TYPES") or [])
    real = ev[ev["player"].notna() & ~ev["event_type"].isin(tl)].sort_values("event_order")
    out = []
    for team in (b["for"], other):
        te = real[real["team"] == team]
        for per, pe in te.groupby("period", sort=False):
            first = pe.groupby("player").first()
            cur = set(first[first["event_type"] != "sub_in"].index)
            out.append((per, 10 ** 6, team, frozenset(cur)))           # start of the half
            for _, r in pe[pe["event_type"].isin(["sub_in", "sub_out"])].iterrows():
                (cur.add if r["event_type"] == "sub_in" else cur.discard)(r["player"])
                if len(cur) == 5:
                    out.append((per, r["time_remaining_seconds"], team, frozenset(cur)))
    return pd.DataFrame(out, columns=["period", "secs", "team", "five"]), b["for"], other


def _bank_five_at(lu, team, period, secs):
    x = lu[(lu["team"] == team) & (lu["period"].astype(str) == str(period))]
    if x.empty or secs is None or pd.isna(secs):
        return None
    x = x[pd.to_numeric(x["secs"], errors="coerce") >= float(secs)]   # the clock counts down: the last change before it
    return ", ".join(sorted(x.iloc[-1]["five"])) if len(x) and len(x.iloc[-1]["five"]) == 5 else None


def _bank_attach_lineups(df):
    if df is None or df.empty or "side" not in df.columns or "bank_games" not in globals():
        return df
    for b in bank_games():
        if not b["for"]:
            continue
        m = (df["side"] == "Banked") | (df["side"] == "Opponent")
        m &= pd.Series([bank_game_for(game_date=r.get("game_date"), teams=(r.get("offense_team"), r.get("defense_team"),
                                                                            r.get("game_code"))) is b or
                        (bank_game_for(game_date=r.get("game_date"), teams=(r.get("offense_team"), r.get("defense_team"),
                                                                             r.get("game_code"))) or {}).get("gid") == b["gid"]
                        for _, r in df.iterrows()], index=df.index)
        if not m.any():
            continue
        # CONFIRMED CHANGE (requested: 5-man lineups for banked games): Synergy's own possession lineups (Frame capture ->
        # inputs/_bank/<gid>_lineups.csv) come first -- a clip is matched by its Synergy description, else by half +
        # game clock + team with the ball. FastScout's play-by-play is only the fallback.
        _lp = os.path.join(INPUT_DIR, "_bank", f"{b['gid']}_lineups.csv")
        if os.path.exists(_lp):
            try:
                _L = pd.read_csv(_lp, dtype={"description": str, "offense": str, "defense": str,
                                             "offense_lineup": str, "defense_lineup": str})
                m &= _syn_same_game(df, _L["offense"].dropna().unique())
                if not m.any():
                    continue
                _nd = lambda x: re.sub(r"[^a-z0-9]+", "", str(x).lower())
                _by_d = {}
                for _, lr in _L.iterrows():
                    _by_d.setdefault(_nd(lr["description"]), []).append(lr)
                _per = lambda v: {"H1": 1, "H2": 2}.get(str(v), pd.to_numeric(str(v).replace("OT", ""), errors="coerce") + 2
                                                        if str(v).startswith("OT") else pd.to_numeric(v, errors="coerce"))
                n_ok = 0
                for i in df.index[m]:
                    r = df.loc[i]
                    hit = (_by_d.get(_nd(r.get("synergy_string"))) or [None])[0]
                    if hit is None:
                        pr_, ck_ = _per(_pl_syn_clock(r)[0]), _pl_syn_clock(r)[1]
                        if pd.notna(pr_) and pd.notna(ck_):
                            c_ = _L[(pd.to_numeric(_L["period"], errors="coerce") == pr_)].copy()
                            c_ = c_[[_syn_side(r.get("offense_team"), o, d) != "defense" for o, d in zip(c_["offense"], c_["defense"])]]
                            c_["d"] = (pd.to_numeric(c_["clock_s"], errors="coerce") - ck_).abs()
                            c_ = c_[c_["d"] <= 10].sort_values("d")
                            hit = c_.iloc[0] if len(c_) else None
                    if hit is None:
                        continue
                    same = _syn_side(r.get("offense_team"), hit["offense"], hit["defense"]) != "defense"
                    ol, dl = (hit["offense_lineup"], hit["defense_lineup"]) if same else (hit["defense_lineup"], hit["offense_lineup"])
                    if isinstance(ol, str) and isinstance(dl, str):
                        df.at[i, "offense_lineup"], df.at[i, "defense_lineup"] = ol, dl
                        n_ok += 1
                print(f"  [bank] {b['label']}: Synergy lineups -- both fives found for {n_ok} of {int(m.sum())} clip(s)",
                      flush=True)
                if n_ok:
                    continue
            except Exception as e:
                print(f"  [bank] {b['label']}: Synergy lineups not used ({type(e).__name__}: {e})", flush=True)
        try:
            raw, how = _bank_pbp_raw(b)
        except Exception as e:
            raw, how = None, f"{type(e).__name__}: {e}"
        if raw is None:
            print(f"  [bank] {b['label']}: no play-by-play -- {how}; Film Tagging shows full rosters instead of the fives",
                  flush=True)
            continue
        lu, t_for, t_oth = _bank_lineups(raw, b)
        fw = _bank_words_t(t_for)
        n_ok = 0
        for i in df.index[m]:
            r = df.loc[i]
            off_is_for = bool(fw & _bank_words_t(r.get("offense_team")))
            f_for = _bank_five_at(lu, t_for, r.get("period"), r.get("time_remaining_seconds"))
            f_oth = _bank_five_at(lu, t_oth, r.get("period"), r.get("time_remaining_seconds"))
            df.at[i, "offense_lineup"] = f_for if off_is_for else f_oth
            df.at[i, "defense_lineup"] = f_oth if off_is_for else f_for
            n_ok += bool(f_for and f_oth)
        print(f"  [bank] {b['label']}: play-by-play {how}; both fives found for {n_ok} of {int(m.sum())} clip(s)", flush=True)
    return df


for _c_ in ("offense_lineup", "defense_lineup"):
    if _c_ not in play_calls.columns:
        play_calls[_c_] = None
play_calls[["offense_lineup", "defense_lineup"]] = play_calls[["offense_lineup", "defense_lineup"]].astype(object)
try:
    play_calls = _bank_attach_lineups(play_calls)
except Exception as _ble:
    print(f"  [bank] lineups not worked out ({type(_ble).__name__}: {_ble})", flush=True)


def _syn_attach_lineups(df):
    """CONFIRMED CHANGE (requested: Synergy game lookup for games FastScout hasn't posted): any game found on Synergy
    (inputs/_synergy_ids.json) whose possession lineups were saved (inputs/_bank/<id>_lineups.csv) fills both fives on
    its clips that have none yet -- matched by Synergy description, else half + game clock + team with the ball."""
    try:
        with open(os.path.join(INPUT_DIR, "_synergy_ids.json"), encoding="utf-8") as fh:
            games = (json.load(fh) or {}).get("games") or {}
    except Exception:
        return df
    _nd = lambda x: re.sub(r"[^a-z0-9]+", "", str(x).lower())
    _flat = lambda x: re.sub(r"[^a-z]+", "", str(x).lower())
    _per = lambda v: {"H1": 1, "H2": 2}.get(str(v), pd.to_numeric(str(v).replace("OT", ""), errors="coerce") + 2
                                            if str(v).startswith("OT") else pd.to_numeric(v, errors="coerce"))
    for gid, g in games.items():
        lp = os.path.join(INPUT_DIR, "_bank", f"{gid}_lineups.csv")
        if not os.path.exists(lp) or not g.get("date"):
            continue
        gd_ = pd.to_datetime(df["game_date"], errors="coerce").dt.strftime("%Y-%m-%d")
        m = (gd_ == g["date"]) & df["offense_lineup"].isna()
        m &= _syn_same_game(df, (g.get("home_short") or g.get("home"), g.get("away_short") or g.get("away")))
        if not m.any():
            continue
        L = pd.read_csv(lp, dtype={"description": str, "offense": str, "defense": str, "offense_lineup": str, "defense_lineup": str})
        by_d = {}
        for _, lr in L.iterrows():
            by_d.setdefault(_nd(lr["description"]), []).append(lr)
        n_ok = 0
        for i in df.index[m]:
            r = df.loc[i]
            hit = (by_d.get(_nd(r.get("synergy_string"))) or [None])[0]
            if hit is None:
                pr_, ck_ = _per(_pl_syn_clock(r)[0]), _pl_syn_clock(r)[1]
                if pd.notna(pr_) and pd.notna(ck_):
                    c_ = L[pd.to_numeric(L["period"], errors="coerce") == pr_].copy()
                    c_ = c_[[_syn_side(r.get("offense_team"), o, d) != "defense" for o, d in zip(c_["offense"], c_["defense"])]]
                    c_["d"] = (pd.to_numeric(c_["clock_s"], errors="coerce") - ck_).abs()
                    c_ = c_[c_["d"] <= 10].sort_values("d")
                    hit = c_.iloc[0] if len(c_) else None
            if hit is None:
                continue
            same = _syn_side(r.get("offense_team"), hit["offense"], hit["defense"]) != "defense"
            ol, dl = (hit["offense_lineup"], hit["defense_lineup"]) if same else (hit["defense_lineup"], hit["offense_lineup"])
            if isinstance(ol, str) and isinstance(dl, str):
                df.at[i, "offense_lineup"], df.at[i, "defense_lineup"] = ol, dl
                n_ok += 1
        print(f"  [synergy] {g['date']} {g.get('name')}: Synergy lineups -- both fives found for {n_ok} of {int(m.sum())} "
              f"clip(s) with none from the play-by-play", flush=True)
    return df


try:
    play_calls = _syn_attach_lineups(play_calls)
except Exception as _sle:
    print(f"  [synergy] lineups not worked out ({type(_sle).__name__}: {_sle})", flush=True)


def _syn_attach_iids(df):
    """CONFIRMED CHANGE (requested 11/22: "click on that opponent name ... auto-select the plays so they can be watched").
    Every clip gets Synergy's game id and its play id ("iid", from inputs/_bank/<id>_lineups.csv -- 46 _syn_backfill_iids).
    Matched by the Synergy description (the same string as synergy_string); identical descriptions in one game are told apart
    by half + clock, else by order (clips and iids both run in game order), and no iid is given to two clips."""
    for c_ in ("synergy_game_id", "synergy_iid"):
        if c_ not in df.columns:
            df[c_] = None
        df[c_] = df[c_].astype(object)
    try:
        with open(os.path.join(INPUT_DIR, "_synergy_ids.json"), encoding="utf-8") as fh:
            games = (json.load(fh) or {}).get("games") or {}
    except Exception:
        return df
    _nd = lambda x: re.sub(r"[^a-z0-9]+", "", str(x).lower())
    _flat = lambda x: re.sub(r"[^a-z]+", "", str(x).lower())
    _per = lambda v: {"H1": 1, "H2": 2}.get(str(v), pd.to_numeric(str(v).replace("OT", ""), errors="coerce") + 2
                                            if str(v).startswith("OT") else pd.to_numeric(v, errors="coerce"))
    gd_all = pd.to_datetime(df["game_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    for gid, g in games.items():
        lp = os.path.join(INPUT_DIR, "_bank", f"{gid}_lineups.csv")
        if not os.path.exists(lp) or not g.get("date"):
            continue
        try:
            L = pd.read_csv(lp, dtype={"iid": str, "description": str})
        except Exception:
            continue
        if "iid" not in L.columns or L["iid"].isna().all():
            continue
        m = gd_all == g["date"]
        if not m.any():
            continue
        m &= _syn_same_game(df, (g.get("home_short") or g.get("home"), g.get("away_short") or g.get("away")))
        if not m.any():
            continue
        L["_n"] = L["description"].map(_nd)
        L["_i"] = pd.to_numeric(L["iid"], errors="coerce")
        L = L.dropna(subset=["_i"]).sort_values("_i")
        used, n_ok = set(), 0
        sub = df[m].copy()
        sub["_cn"] = pd.to_numeric(sub["clip_number"], errors="coerce")
        for i in sub.sort_values("_cn").index:
            r = df.loc[i]
            c_ = L[(L["_n"] == _nd(r.get("synergy_string"))) & ~L["iid"].isin(used)]
            if c_.empty:
                continue
            if len(c_) > 1:
                pr_, ck_ = _per(_pl_syn_clock(r)[0]), _pl_syn_clock(r)[1]
                if pd.notna(pr_) and pd.notna(ck_):
                    t_ = c_[pd.to_numeric(c_["period"], errors="coerce") == pr_].copy()
                    t_["_d"] = (pd.to_numeric(t_["clock_s"], errors="coerce") - ck_).abs()
                    t_ = t_[t_["_d"] <= 10].sort_values("_d")
                    c_ = t_ if len(t_) else c_
            hit = c_.iloc[0]
            used.add(hit["iid"])
            df.at[i, "synergy_game_id"], df.at[i, "synergy_iid"] = gid, str(hit["iid"])
            n_ok += 1
        print(f"  [synergy] {g['date']} {g.get('name')}: Synergy play ids -- {n_ok} of {int(m.sum())} clip(s) matched", flush=True)
    return df


try:
    play_calls = _syn_attach_iids(play_calls)
except Exception as _sie:
    print(f"  [synergy] play ids not attached ({type(_sie).__name__}: {_sie})", flush=True)


def _export_pbp_lineups(df):
    """CONFIRMED CHANGE (requested: "I want it to be able to get the 5 man lineups that are on the court without the full
    video export ... from the play-by-play data from fastscout"). A coach-tagged Synergy Export.csv merged from the backup
    folder (e.g. Calvin @ UW-Stout) whose clips still have no fives after Synergy's lineups (_syn_attach_lineups) gets them
    from FastScout's play-by-play: the game is found on a team's FastScout page by its date, its play-by-play is read (and
    saved, so it's read once), both fives are worked out at every substitution, and each clip takes the fives at its own half
    and game clock (Export.csv's Pd. / Clock). This season's games only (last season's come with their play-by-play)."""
    if "_pl_export_games" not in globals() or df is None or df.empty:
        return df
    try:
        keys = _pl_export_games()
    except Exception:
        return df
    start = pd.Timestamp(int(globals().get("SEASON_START_YEAR") or 2000), 8, 1)
    opp_words = set()
    _us = globals().get("uww_team_schedule")
    if isinstance(_us, pd.DataFrame) and "opponent" in _us.columns:
        for o_ in _us["opponent"].dropna():
            opp_words |= _bank_words_t(o_)
    gd_all = pd.to_datetime(df["game_date"], errors="coerce")
    for key in sorted(keys):
        code, _, d_ = str(key).partition("|")
        d0 = pd.to_datetime(d_, errors="coerce")
        if pd.isna(d0) or d0 < start:
            continue
        m = (gd_all.dt.normalize() == d0.normalize()) & (df["game_code"].astype(str) == code)
        need = m & df["offense_lineup"].isna()
        if not need.any() or "WWW" in code.upper():
            continue
        teams = [t for t in pd.concat([df.loc[m, "offense_team"], df.loc[m, "defense_team"]]).dropna().astype(str).unique() if t.strip()]
        if len(teams) < 2:
            teams = [t for t in df.loc[m, "Team"].dropna().astype(str).unique()] if "Team" in df.columns else teams
        if not teams:
            continue
        t_for = next((t for t in teams if _bank_words_t(t) & opp_words), teams[0])
        b = {"gid": "", "date": d0.normalize(), "label": " vs ".join(teams[:2]), "for": t_for}
        try:
            raw, how = _bank_pbp_raw(b)
        except Exception as e:
            raw, how = None, f"{type(e).__name__}: {e}"
        if raw is None:
            print(f"  [export lineups] {d0.date()} {code}: no FastScout play-by-play yet -- {how}", flush=True)
            continue
        try:
            lu, tf_, to_ = _bank_lineups(raw, b)
        except Exception as e:
            print(f"  [export lineups] {d0.date()} {code}: play-by-play not read ({type(e).__name__}: {e})", flush=True)
            continue
        fw = _bank_words_t(tf_)
        n_ok = 0
        for i in df.index[need]:
            r = df.loc[i]
            off_is_for = bool(fw & _bank_words_t(r.get("offense_team")))
            f_for = _bank_five_at(lu, tf_, r.get("period"), r.get("time_remaining_seconds"))
            f_oth = _bank_five_at(lu, to_, r.get("period"), r.get("time_remaining_seconds"))
            if f_for and f_oth:
                df.at[i, "offense_lineup"] = f_for if off_is_for else f_oth
                df.at[i, "defense_lineup"] = f_oth if off_is_for else f_for
                n_ok += 1
        print(f"  [export lineups] {d0.date()} {code}: FastScout play-by-play {how}; both fives for {n_ok} of {int(need.sum())} "
              f"clip(s)", flush=True)
    return df


try:
    play_calls = _export_pbp_lineups(play_calls)
except Exception as _ele:
    print(f"  [export lineups] skipped ({type(_ele).__name__}: {_ele})", flush=True)


def _pl_check_fives(df):
    """CONFIRMED BUG (fixed 12/6, the Alma brief): Alma's clutch table showed Dugener finishing clip 203 with five deep-bench
    players on the floor, Hope's overtime clips listed four players, and 25 Rockford@Alma clips had a five that did not
    include the man who took the shot -- the play-by-play's substitutions (or a clip's clock) were off. A five is only kept
    when it has five names and the player Synergy credits with the play is in one of the two fives; otherwise both fives
    are cleared (lineup_source says why), so no lineup table, clutch table or "Runs it" line is built on a wrong five."""
    if df is None or df.empty or not {"player", "offense_lineup", "defense_lineup"} <= set(df.columns):
        return df
    _k = lambda s: re.sub(r"[^a-z]", "", str(s).lower())            # noqa: E731
    _names = lambda v: [_k(x) for x in str(v).split(",") if _k(x)] if isinstance(v, str) else []   # noqa: E731
    if "lineup_source" not in df.columns:
        df["lineup_source"] = None
    df["lineup_source"] = df["lineup_source"].astype(object)
    bad = []
    for i, r in df.iterrows():
        ol, dl = _names(r.get("offense_lineup")), _names(r.get("defense_lineup"))
        if not ol and not dl:
            continue
        who = _k(r.get("player"))
        short = (ol and len(ol) != 5) or (dl and len(dl) != 5)
        missing = bool(who) and who not in ol and who not in dl
        if short or missing:
            bad.append((i, "not five names" if short else "the player on the play is in neither five"))
    for i, why in bad:
        for c in ("offense_lineup", "defense_lineup", "on_court_lineup"):
            if c in df.columns:
                df.at[i, c] = None
        df.at[i, "lineup_source"] = f"dropped: {why}"
    if bad:
        _bg = df.loc[[i for i, _ in bad]].groupby("game_code").size().sort_values(ascending=False)
        print(f"  [lineups] {len(bad)} clip(s) had a five that can't be right (four names, or the man on the play not in "
              f"either five) -- left blank: " + ", ".join(f"{g} {n}" for g, n in _bg.items()), flush=True)
    return df


def _pl_name_spellings(df):
    """CONFIRMED BUG (fixed 12/6: the brief printed Synergy's "Kelton Mcewen" and "Jr Lukenbill" next to the box score's
    "Kelton McEwen" and "JR Lukenbill"). A clip's player takes the play-by-play's spelling of the same name -- only when the
    letters are identical and only the capitals differ, so no name is ever changed into another player's."""
    if df is None or df.empty or "player" not in df.columns:
        return df
    _k = lambda s: re.sub(r"[^a-z]", "", str(s).lower())             # noqa: E731
    canon = {}
    for _ev in (globals().get("pbp_events"), globals().get("pbp_events_upcoming")):
        if isinstance(_ev, pd.DataFrame) and "player" in _ev.columns:
            for n_ in _ev["player"].dropna().astype(str).unique():
                if n_.strip() and not n_.isupper():
                    canon.setdefault(_k(n_), n_.strip())
    if not canon:
        return df
    new = df["player"].map(lambda v: canon.get(_k(v), v) if isinstance(v, str) and v.strip() else v)
    n_ = int((new.astype(str) != df["player"].astype(str)).sum())
    df["player"] = new
    if n_:
        print(f"  Player names: {n_} clip(s) given the play-by-play's capitals (e.g. 'Mcewen' = 'McEwen')", flush=True)
    return df


try:
    play_calls = _pl_name_spellings(play_calls)
except Exception as _nse:
    print(f"  Player names: spellings not matched ({type(_nse).__name__}: {_nse})", flush=True)

try:
    play_calls = _pl_check_fives(play_calls)
    # a cleared clip gets Synergy's own five for that possession when the game's Synergy lineups are saved (Rockford@Alma:
    # the play-by-play gave 112 of its clips Earlham's players), and is checked again
    if play_calls["lineup_source"].astype(str).str.startswith("dropped").any():
        play_calls = _syn_attach_lineups(play_calls)
        _refilled = play_calls["lineup_source"].astype(str).str.startswith("dropped") & play_calls["offense_lineup"].notna()
        play_calls.loc[_refilled, "lineup_source"] = "Synergy (play-by-play five was wrong)"
        if "on_court_lineup" in play_calls.columns and "possession_side" in play_calls.columns:   # the file's own team's five
            _own_off = play_calls["possession_side"].astype(str) == "Offense"
            play_calls.loc[_refilled & _own_off, "on_court_lineup"] = play_calls.loc[_refilled & _own_off, "offense_lineup"]
            play_calls.loc[_refilled & ~_own_off, "on_court_lineup"] = play_calls.loc[_refilled & ~_own_off, "defense_lineup"]
        play_calls = _pl_check_fives(play_calls)
except Exception as _cfe:
    print(f"  [lineups] five check skipped ({type(_cfe).__name__}: {_cfe})", flush=True)
play_calls_other = play_calls[play_calls["side"] == "Other"].reset_index(drop=True)
play_calls = play_calls[play_calls["side"] != "Other"].reset_index(drop=True)

# ---- This season only, for everything the brief and the app's scouting tables show ------------------------
# CONFIRMED CHANGE (requested: "Because the scouting brief for Ripon should have both teams playing at least 1 game prior
# during the season, it should not include any film tagging data from the prior year"). Once the run is on a new season
# (the season switch has happened), every summary built from here on -- play calls, situations, the offense breakdowns,
# screen coverage, ball-screen defense, coach notes, passing -- uses THIS season's clips only. play_calls itself keeps
# every season (Film Tagging, tracking and the models still use last season's film). BRIEF_THIS_SEASON_ONLY = False
# brings last season's clips back into the tables.
_PL_EXH = {}


def _pl_exhibition_list():
    """inputs/_exhibition_games.csv (02 writes it) + EXHIBITION_GAMES from the notebook -> [(date, [words])]."""
    if "l" in _PL_EXH:
        return _PL_EXH["l"]
    out = []
    try:
        p_ = os.path.join(INPUT_DIR, "_exhibition_games.csv")
        if os.path.exists(p_):
            for _, r in pd.read_csv(p_).iterrows():
                out.append((str(r["game_date"])[:10], [str(r["team"]), str(r["opponent"])]))
    except Exception as e_:
        print(f"  (exhibition list not read: {type(e_).__name__}: {e_})", flush=True)
    _PL_EXH["l"] = out
    return out


def _pl_exhibition_mask(df):
    """True for a clip of an exhibition game: same date, and the non-D-III opponent named in the clip's teams / game code.
    Matched on the opponent's first distinctive word ("Saginaw", "Milwaukee"), since Synergy, FastScout and the game
    code spell teams differently."""
    m = pd.Series(False, index=df.index)
    lst = _pl_exhibition_list()
    if not lst or df.empty or "game_date" not in df.columns:
        return m
    _skip = {"university", "college", "state", "the", "of", "saint", "st", "univ"}
    _txt = pd.Series("", index=df.index)
    for c in ("offense_team", "defense_team", "game_code", "team"):
        if c in df.columns:
            _txt = _txt + " " + df[c].astype(str).str.lower()
    _gd = pd.to_datetime(df["game_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    for d_, (team, opp) in lst:
        w = next((x for x in re.findall(r"[a-z]+", opp.lower()) if len(x) >= 4 and x not in _skip), None)
        if w:
            m |= (_gd == d_) & _txt.str.contains(w, regex=False)
    return m


def season_play_calls(df):
    # CONFIRMED CHANGE (requested 12/2: "drop exhibition games from everything built from tagged film"): exhibition clips
    # leave every table built from film here, whatever the season setting (Film Tagging keeps them: 47 restores the full
    # play_calls after the summaries, and the CSV keeps every clip with its "exhibition" flag).
    if isinstance(df, pd.DataFrame) and not df.empty:
        _ex = df["exhibition"].astype(str).str.lower().isin(["true", "1"]) if "exhibition" in df.columns else _pl_exhibition_mask(df)
        if _ex.any():
            df = df[~_ex].reset_index(drop=True)
    if not globals().get("BRIEF_THIS_SEASON_ONLY", True) or not globals().get("LAST_SEASON") or not isinstance(df, pd.DataFrame) \
            or df.empty or "game_date" not in df.columns:
        return df
    start = pd.Timestamp(int(globals().get("SEASON_START_YEAR") or 2000), 8, 1)
    return df[pd.to_datetime(df["game_date"], errors="coerce") >= start].reset_index(drop=True)


# CONFIRMED CHANGE (requested: "BLOB #1" and "Blob #1" showed as two play calls -- "Things like this need to be combined on
# the scouting briefs"). Names that differ only in capitals, spacing or punctuation spacing are one play call: every
# spelling takes the one used most often (ties: the earliest). Applied to play_call and play_call_detail for every season.
# CONFIRMED CHANGE (requested: "Everywhere when reporting, Formations of 'I Form', 'I-Form', 'Iform' and 'iform' need to be
# combined. Formations with '--' need to be combined with 'No Formation'. Formations with '41', '4 1', '4-1' and '4- 1' need
# to be combined."). Formations too now, and spellings are matched ignoring capitals, spaces and hyphens / punctuation
# (letters, digits and # only). A formation of only dashes ("--", "-") or "none" = no formation (blank -> "No Formation").
# CONFIRMED CHANGE (requested: '"RIPON MOTION", and "Ripon Motion left" should all be "Ripon Motion #1"'). Play calls that
# are the same set under another name: {the name as tagged -> the name to report}. Matched like the spellings below
# (capitals, spaces, punctuation, a bracket note and "option" ignored). Add to it in parser_nb (PLAY_CALL_RENAMES = {...}).
PLAY_CALL_RENAMES = globals().get("PLAY_CALL_RENAMES") or {
    "RIPON MOTION": "Ripon Motion #1",
    "Ripon Motion left": "Ripon Motion #1",
    "Ripon Motion #2": "Ripon Motion #2",         # (also "Ripon Motion Option #2", "RIPON MOTION #2 (RICKY)" -- requested)
    # CONFIRMED CHANGE (requested: "spelling mistakes of Scissors that need to be grouped together")
    "Scisors": "Scissors", "Sciorss": "Scissors", "Sissors": "Scissors", "Scissor": "Scissors",
    "Sciorss Left": "Scissors Left", "Scisors Left": "Scissors Left",
    "Pinch R": "Pinch", "Pinch L": "Pinch",       # requested: "Pinch and Pinch R should be the same"
}


def _pl_name_key(x):
    k_ = re.sub(r"\([^)]*\)", " ", str(x).lower())
    k_ = re.sub(r"\b(?:option|opt)\b\.?", " ", k_)
    k_ = re.sub(r"[^a-z0-9#]+", "", k_)
    return k_ or str(x).lower()


# CONFIRMED BUG (fixed 11/18, same request): play_series and play_set are written at decode time (lines ~444 / ~938),
# BEFORE this runs, so they kept the raw spelling -- "30 Snap" and "Snap 30" were two different Series in the brief's
# tables even once the play call itself had been merged. They are merged here too now.
def _pl_merge_spellings(df, cols=("play_call", "play_call_detail", "play_formation", "play_series", "play_set")):
    n_ch = 0
    _ren = {_pl_name_key(a): b for a, b in (PLAY_CALL_RENAMES or {}).items()}
    # CONFIRMED CHANGE (requested: "Pinch ,Bs(3,4)" should be Play Call "Pinch" with an Action of "Ball Screen"): a play call
    # typed with actions after a comma -> the call before the comma; the rest go to play_actions when EVERY piece is a known
    # action (a bracket note like "(3,4)" is dropped). Anything else is left as typed.
    if "play_call" in df.columns:
        for _i, _v in df["play_call"].items():
            if not isinstance(_v, str) or "," not in _v:
                continue
            _t = re.sub(r"\([^)]*\)", " ", _v)
            _pcs = [x.strip() for x in _t.split(",") if x.strip()]
            if len(_pcs) < 2:
                continue
            _acts = [_pt_action(x)[0] for x in _pcs[1:]]
            if not all(_acts):
                continue
            df.at[_i, "play_call"] = _pcs[0]
            if "play_actions" in df.columns:
                _old = [x for x in str(df.at[_i, "play_actions"] or "").split(" | ") if x.strip() and x != "nan"]
                df.at[_i, "play_actions"] = " | ".join(dict.fromkeys(_old + _acts))
            n_ch += 1
    # CONFIRMED BUG (fixed 12/6: our play-call table listed "Motion-DS-Cobra-Punch", "Gold-Flip", "Gold-Twist" and "Twins
    # Right-Twist" as play calls of their own). A call typed "<call>-<piece>-<piece>" is the call before the first dash when
    # that name is a play call on its own elsewhere in the film (or Motion / Flow); every piece after it joins the play's
    # actions (a known action by its name, anything else as typed). A digits-only name ("4-1", "1-3-1") is left alone.
    if "play_call" in df.columns:
        _known = {_pl_name_key(v) for v in df["play_call"].dropna().astype(str) if "-" not in v and v.strip()}
        _known |= {_pl_name_key(v) for v in _PT_PLAY_CALL_NAMES.values()}
        _n_dash = 0
        for _i, _v in df["play_call"].items():
            if not isinstance(_v, str) or "-" not in _v or re.fullmatch(r"[\d\s\-#]+", _v):
                continue
            _pcs = [x.strip() for x in re.split(r"\s*-\s*", _v) if x.strip()]
            _bk = _pl_name_key(_pcs[0])
            # the call itself, or a known call it starts with ("Twins Right" when only "Twins" is on file)
            if len(_pcs) < 2 or not (_bk in _known or any(len(k_) >= 4 and _bk.startswith(k_) for k_ in _known)):
                continue
            _acts = [_pt_action(x)[0] or x.strip().title() for x in _pcs[1:]]
            for _c in ("play_call", "play_call_detail", "play_set", "play_series", "play_call_base"):
                if _c in df.columns and isinstance(df.at[_i, _c], str) and df.at[_i, _c].strip().lower() == _v.strip().lower():
                    df.at[_i, _c] = _pcs[0]
            if "play_actions" in df.columns:
                _old = [x for x in str(df.at[_i, "play_actions"] or "").split(" | ") if x.strip() and x != "nan"]
                df.at[_i, "play_actions"] = " | ".join(dict.fromkeys(_old + _acts))
            if "primary_action" in df.columns:
                _pa = df.at[_i, "primary_action"]
                if not isinstance(_pa, str) or not _pa.strip() or _pa.strip().lower() == "nan":
                    df.at[_i, "primary_action"] = _acts[0]
            _n_dash += 1
            n_ch += 1
        if _n_dash:
            print(f"  Play calls: {_n_dash} clip(s) typed '<call>-<action>' split into the call and its actions "
                  f"(e.g. 'Motion-DS-Cobra' = Motion + Down Screen, Cobra)", flush=True)
    # (12/6) actions written only in different capitals ("cobra" / "Cobra", "RHINO" / "Rhino") are one action: each takes
    # the most-used spelling, a mixed-case one winning over all-capitals or all-lowercase
    _acols = [c for c in ("primary_action", "play_actions") if c in df.columns]
    if _acols:
        _tok = pd.Series([x.strip() for c in _acols for v in df[c].dropna().astype(str) for x in v.split(" | ")
                          if x.strip() and x.strip().lower() != "nan"], dtype=object)
        if len(_tok):
            _canon_a = {}
            for _k_, _g in _tok.groupby(_tok.str.lower()):
                _vc = _g.value_counts()
                _canon_a[_k_] = max(_vc.index, key=lambda sp: (not (sp.isupper() or sp.islower()), _vc[sp]))
            _fix1 = lambda v: _canon_a.get(v.strip().lower(), v) if isinstance(v, str) else v                   # noqa: E731
            if "primary_action" in df.columns:
                _new = df["primary_action"].map(_fix1)
                n_ch += int((_new.astype(str) != df["primary_action"].astype(str)).sum())
                df["primary_action"] = _new
            if "play_actions" in df.columns:
                df["play_actions"] = df["play_actions"].map(
                    lambda v: " | ".join(dict.fromkeys(_fix1(x.strip()) for x in v.split(" | "))) if isinstance(v, str) else v)
    # CONFIRMED CHANGE (requested 11/18: '"Twins Right Twirl" is really "Twins Right" play call with "Twirl" as the
    # trigger action'). A call that ENDS in one of these words is split: the word leaves the name and joins the play's
    # actions, so "Twins Right" and "Twins Right Twirl" stop being two different calls in every table that groups by
    # play call. Only the listed words move. A blanket "the last word is a known action" rule would also take apart
    # "5 Out Motion" and "Snap Zoom" -- Motion and Zoom are known actions AND calls in their own right -- so new ones
    # are added here on purpose: PLAY_CALL_TRAILING_ACTIONS = ["Twirl", "Swirl", "Cobra", ...].
    _TRAIL = [str(x).strip() for x in (globals().get("PLAY_CALL_TRAILING_ACTIONS") or ["Twirl", "Swirl"]) if str(x).strip()]
    if _TRAIL and "play_call" in df.columns:
        _trx = re.compile(r"^(?P<base>.+?)\s+(?P<act>" + "|".join(re.escape(w) for w in _TRAIL) + r")\s*$", re.I)
        _n_tr = 0
        for _i, _v in df["play_call"].items():
            if not isinstance(_v, str) or not _v.strip():
                continue
            _m = _trx.match(_v.strip())
            if not _m or not _m.group("base").strip():
                continue
            _base = _m.group("base").strip()
            _word = next((w for w in _TRAIL if w.lower() == _m.group("act").lower()), _m.group("act"))
            _act = _pt_action(_word)[0] or _word.title()
            # the call's own name, and the names derived from it at decode time
            for _c in ("play_call", "play_call_detail", "play_set", "play_series", "play_call_base"):
                if _c in df.columns and isinstance(df.at[_i, _c], str) and df.at[_i, _c].strip().lower() == _v.strip().lower():
                    df.at[_i, _c] = _base
            if "play_actions" in df.columns:
                _old = [x for x in str(df.at[_i, "play_actions"] or "").split(" | ") if x.strip() and x != "nan"]
                df.at[_i, "play_actions"] = " | ".join(dict.fromkeys(_old + [_act]))
            if "primary_action" in df.columns:
                _pa = df.at[_i, "primary_action"]
                if not isinstance(_pa, str) or not _pa.strip() or _pa.strip().lower() == "nan":
                    df.at[_i, "primary_action"] = _act
            _n_tr += 1
            n_ch += 1
        if _n_tr:
            print(f"  Play calls: {_n_tr} clip(s) had a trailing action taken out of the name and put with the play's "
                  f"actions ({', '.join(_TRAIL)}) -- e.g. 'Twins Right Twirl' = 'Twins Right' + Twirl", flush=True)
    for c in ("play_call", "play_call_detail", "play_set", "play_call_base"):
        if c in df.columns and _ren:
            _k = df[c].map(lambda v: _pl_name_key(v) if isinstance(v, str) and v.strip() else None)
            _hit = _k.isin(list(_ren))
            if _hit.any():
                df.loc[_hit, c] = _k[_hit].map(_ren)
                n_ch += int(_hit.sum())
    if "play_formation" in df.columns:
        _nf = df["play_formation"].astype(str).str.strip().str.lower().str.match(r"^(?:-+|none|no formation|n/?a)?$") \
            & df["play_formation"].notna()
        n_ch += int(_nf.sum())
        df.loc[_nf, "play_formation"] = None
    for c in cols:
        if c not in df.columns:
            continue
        v = df[c]
        ok = v.notna() & (v.astype(str).str.strip() != "")
        if not ok.any():
            continue
        txt = v[ok].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
        # CONFIRMED CHANGE (requested: '"Ripon Motion #2", "Ripon Motion Option #2" and "RIPON MOTION #2 (RICKY)" should all
        # be grouped together'): a note in brackets and the word "option" / "opt" don't make a different play call
        # CONFIRMED CHANGE (requested 11/18: '"Snap 30" and "30 Snap" should always be made "Snap 30". Anything
        # similar should follow the same rules'). The key used to keep word ORDER, so the two were different calls.
        # It is now the call's words SORTED, so any re-ordering of the same words is one call.
        _base = (txt.str.lower().str.replace(r"\([^)]*\)", " ", regex=True)
                 .str.replace(r"\b(?:option|opt)\b\.?", " ", regex=True)
                 .str.replace(r"[^a-z0-9#]+", " ", regex=True).str.strip())
        key = _base.map(lambda t: " ".join(sorted(t.split())))
        key = key.where(key != "", txt.str.lower())

        def _canon_pick(vc):
            """The spelling to keep. Most-used, as before -- except where the ONLY difference is a bare number that
            moved from the front to the back ("30 Snap" / "Snap 30"), where the name leads and the number follows,
            however the coaches happened to type it most often. The test is deliberately narrow: drop the bare
            numbers and what is left must be identical, in the same order, in every spelling -- so "5 Out Motion"
            and "Motion 5 Out" (where "Out" also moves) are still settled by usage, and a formation number that
            leads a call stays where it is."""
            sps = list(vc.index)
            _bare = lambda w: bool(re.fullmatch(r"#?\d+", w))  # noqa: E731
            _rest = lambda sp: tuple(w.lower() for w in sp.split() if not _bare(w))
            pool = sps
            if len(sps) > 1 and len({_rest(sp) for sp in sps}) == 1:
                _tail = [sp for sp in sps if sp.split() and not _bare(sp.split()[0])]
                if _tail:
                    pool = _tail
            return max(pool, key=lambda sp: (vc[sp], "(" not in sp, -sps.index(sp)))

        canon = {}
        for k_, grp in txt.groupby(key, sort=False):
            vc = grp.value_counts(sort=False)
            # (the most-used spelling; a spelling with no bracket note wins a tie)
            canon[k_] = _canon_pick(vc)
        new_v = key.map(canon)
        n_ch += int((new_v != v[ok].astype(str)).sum())
        df.loc[ok, c] = new_v
    if n_ch:
        print(f"  Play-call / formation names: {n_ch} clip(s) written the same way as the most-used spelling (e.g. 'Blob #1' = "
              f"'BLOB #1', 'I-Form' = 'I Form', '4-1' = '41', '30 Snap' = 'Snap 30', '--' = No Formation)",
              flush=True)
    return df


play_calls = _pl_merge_spellings(play_calls)


# CONFIRMED CHANGE (requested 11/23: "I have worked with our coaches and need a way to update the information from the film
# tagging after we have seen the scouting briefs" -- a table of Current Play Call -> what the Situation, Formation and Play
# Call should actually be). The table is parser\inputs\play_call_remap.csv, columns Current Play Call, Situation, Formation,
# Play Call (optional: Team = only that offense team; blank = every team). It is applied HERE, to the finished clip table, so
# it never touches the coaches' saved answers, the Film Tagging batches or the saves branch -- delete a row (or the file) and the
# next run puts the tagged values back. The call as the coaches tagged it is kept in `play_call_as_tagged`.
# Rules: one pass, matched on the tagged name only (so DD -> Dribble Drive is NOT then sent on to Motion by the
# "Dribble Drive" row); names match ignoring capitals, spaces, punctuation, a bracket note and "option" (as the renames do);
# "No Formation" = no formation; the Situation is written the way the data already spells it ("Half Court" = "Half court");
# a blank cell leaves that field alone. Add rows by editing the file; REMAP_PLAY_CALLS = False turns it off.
# CONFIRMED CHANGE (requested 12/3: "When these are loaded back in for the play call groupings, I want you to learn from the
# changes so they apply for future opponents as well as our own offensive play calls"). Corey downloads the play calls as
# tagged (app: Play call summary > "Download the play calls for grouping"), fills in how each should be grouped, and drops
# the file in parser\inputs\play_call_feedback\. Every run, each new or changed file there is merged into
# play_call_remap.csv (backed up first to inputs\_backup\):
#   * a row is learned for EVERY team (Team left blank), not just the team it was exported for -- so the next opponent that
#     tags "Spread Motion" or "stagger-bs" gets the same grouping, and so does our own offense;
#   * except where a UW-Whitewater row already exists for that call (a choice about OUR call, e.g. Over = Cheetah): an
#     export of our own calls updates that row; another team's sheet never changes it;
#   * field by field: a filled-in cell replaces the old answer, a blank one keeps it (blank Play Call = keep the call);
#   * a row that only repeats what the parser does now (same call, nothing else filled in) teaches nothing and is skipped.
# The patterns in those answers are then generalised in _pl_apply_remap (numbers, call-actions, "<call> - <X>").
PLAY_CALL_FEEDBACK_DIR = globals().get("PLAY_CALL_FEEDBACK_DIR") or os.path.join(INPUT_DIR, "play_call_feedback")
_PL_REMAP_COLS = ["Current Play Call", "Situation", "Formation", "Play Call", "Play Call Subcategory", "Actions", "Team"]


def _pl_merge_grouping_feedback(remap_path):
    import glob as _gl
    import json as _js
    fdir = globals().get("PLAY_CALL_FEEDBACK_DIR") or ""
    if not fdir or not os.path.isdir(fdir):
        return
    done_p = os.path.join(fdir, "_merged.json")
    try:
        with open(done_p, encoding="utf-8") as fh:
            done = _js.load(fh)
    except Exception:
        done = {}
    files = [f for f in sorted(_gl.glob(os.path.join(fdir, "*.csv")))
             if done.get(os.path.basename(f)) != int(os.path.getmtime(f))]
    if not files:
        return
    if os.path.exists(remap_path):
        t = pd.read_csv(remap_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        t.columns = [str(c).strip() for c in t.columns]
    else:
        t = pd.DataFrame(columns=_PL_REMAP_COLS)
    for c in _PL_REMAP_COLS:
        if c not in t.columns:
            t[c] = ""
    _uwk = lambda v: "whitewater" in str(v).lower() or str(v).strip().upper() == "WWW"   # noqa: E731
    n_new = n_upd = n_same = 0
    for f in files:
        try:
            fb = pd.read_csv(f, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        except Exception as e:
            print(f"  !! Play-call feedback: couldn't read {os.path.basename(f)} ({type(e).__name__}: {e})", flush=True)
            continue
        fb.columns = [str(c).strip() for c in fb.columns]
        if not {"Current Play Call", "Play Call"} <= set(fb.columns):
            print(f"  !! Play-call feedback: {os.path.basename(f)} has no Current Play Call / Play Call column -- skipped", flush=True)
            continue
        for _, r in fb.iterrows():
            cur = str(r.get("Current Play Call") or "").strip()
            if not cur:
                continue
            ans = {c: str(r.get(c) or "").strip() for c in ("Situation", "Formation", "Play Call", "Play Call Subcategory", "Actions")}
            if not any(ans[c] for c in ("Situation", "Formation", "Play Call Subcategory", "Actions")) \
                    and _pl_name_key(ans["Play Call"] or cur) == _pl_name_key(cur):
                n_same += 1
                continue
            k = _pl_name_key(cur)
            same_call = t["Current Play Call"].map(_pl_name_key) == k
            ours = same_call & t["Team"].map(_uwk)
            if _uwk(r.get("Team")) and ours.any():
                tgt = t.index[ours]
            else:
                gen = same_call & (t["Team"].astype(str).str.strip() == "")
                if gen.any():
                    tgt = t.index[gen]
                else:
                    t = pd.concat([t, pd.DataFrame([{c: "" for c in t.columns} | {"Current Play Call": cur}])], ignore_index=True)
                    tgt = [t.index[-1]]
                    n_new += 1
                    n_upd -= 1
            for i in tgt:
                for c, v in ans.items():
                    if v:
                        t.at[i, c] = v
            n_upd += 1
        done[os.path.basename(f)] = int(os.path.getmtime(f))
    if n_new or n_upd:
        import shutil
        if os.path.exists(remap_path):
            bdir = os.path.join(os.path.dirname(remap_path), "_backup")
            os.makedirs(bdir, exist_ok=True)
            shutil.copy2(remap_path, os.path.join(bdir, "play_call_remap_" + pd.Timestamp.now().strftime("%Y%m%d_%H%M%S") + ".csv"))
        t.to_csv(remap_path, index=False, encoding="utf-8-sig")
    with open(done_p, "w", encoding="utf-8") as fh:
        _js.dump(done, fh, indent=1)
    print(f"  Play-call feedback ({', '.join(os.path.basename(f) for f in files)}): {n_new} new grouping(s) and {n_upd} "
          f"changed in play_call_remap.csv, for every team; {n_same} row(s) only repeated the current grouping", flush=True)


def _pl_apply_remap(df):
    if not globals().get("REMAP_PLAY_CALLS", True) or df is None or df.empty or "play_call" not in df.columns:
        return df
    _fp = globals().get("PLAY_CALL_REMAP_FILE") or os.path.join(INPUT_DIR, "play_call_remap.csv")
    try:
        _pl_merge_grouping_feedback(_fp)                  # (12/3) the coaches' grouping sheets, learned for every team
    except Exception as _fbe:
        print(f"  !! Play-call feedback not merged ({type(_fbe).__name__}: {_fbe})", flush=True)
    if not os.path.exists(_fp):
        return df
    try:
        _t = pd.read_csv(_fp, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except Exception as _e:
        print(f"  !! Play-call remap: couldn't read {os.path.basename(_fp)} ({type(_e).__name__}: {_e}) -- not applied", flush=True)
        return df
    _t.columns = [str(c).strip() for c in _t.columns]
    _need = ["Current Play Call", "Situation", "Formation", "Play Call"]
    if any(c not in _t.columns for c in _need):
        print(f"  !! Play-call remap: {os.path.basename(_fp)} needs the columns {', '.join(_need)} -- not applied", flush=True)
        return df
    if "play_call_as_tagged" not in df.columns:
        df["play_call_as_tagged"] = None
    _sit_lc = {}
    if "play_situation" in df.columns:
        for _v, _n in df["play_situation"].dropna().astype(str).str.strip().value_counts().items():
            _sit_lc.setdefault(_v.lower(), _v)
    _form_lc = {}
    if "play_formation" in df.columns:
        for _v, _n in df["play_formation"].dropna().astype(str).str.strip().value_counts().items():
            _form_lc.setdefault(_pl_name_key(_v), _v)
    _keys = df["play_call"].map(lambda v: _pl_name_key(v) if isinstance(v, str) and v.strip() else None)
    _teams = df["offense_team"].astype(str).str.lower() if "offense_team" in df.columns else None
    # CONFIRMED CHANGE (requested 12/2: "I want to add a Play Call Subcategory option to our play calls and film tagging. Here is
    # how I want our stuff grouped"). Two optional columns: "Play Call Subcategory" (written to play_call_sub when the clip has
    # none yet -- a subcategory a coach picked in Film Tagging wins) and "Actions" (comma-separated; added to play_actions in
    # our own vocabulary -- "Downscreen Action" = Down Screen, "Reject Screen" = Reject, "Ballscreen" = Ball Screen -- and the
    # first one becomes the Main action when the clip has none). A row with a Team is applied before the rows for every team.
    _xtra = {c: (_t[c] if c in _t.columns else pd.Series("", index=_t.index)) for c in ("Play Call Subcategory", "Actions")}
    _avocab = {}
    if "play_actions" in df.columns:
        for _v in df["play_actions"].dropna().astype(str):
            for _a in re.split(r"\s*\|\s*", _v):
                _a = _a.strip()
                _ak = re.sub(r"[^a-z]", "", _a.lower())
                # the capitalized spelling wins ("Cobra" over "cobra")
                if _a and (_ak not in _avocab or (_avocab[_ak][:1].islower() and _a[:1].isupper())):
                    _avocab[_ak] = _a
    for _ab, (_an, _w) in (globals().get("_PT_EXTRA_ACTIONS") or {}).items():
        _avocab.setdefault(re.sub(r"[^a-z]", "", str(_an).lower()), str(_an))

    def _act_canon(a):
        k = re.sub(r"[^a-z]", "", str(a).lower())
        for k2 in (k, re.sub(r"action$", "", k), re.sub(r"(screen)?action$", "", k), re.sub(r"screen$", "", k)):
            if k2 and k2 in _avocab:
                return _avocab[k2]
        return str(a).strip()
    _extra_of = {}
    _subs_known = {_pl_name_key(x) for x in _xtra["Play Call Subcategory"] if str(x).strip()}
    _rules, _seen = [], {}
    _t = _t.assign(_team_first=[0 if ("Team" in _t.columns and str(x).strip()) else 1 for x in (_t["Team"] if "Team" in _t.columns else [""] * len(_t))])
    _t = _t.sort_values("_team_first", kind="stable")
    for _ri, _r in _t.iterrows():
        _cur = str(_r["Current Play Call"]).strip()
        if not _cur:
            continue
        _sub = str(_xtra["Play Call Subcategory"].get(_ri, "")).strip()
        _acts_ = [_act_canon(a) for a in re.split(r"\s*,\s*", str(_xtra["Actions"].get(_ri, ""))) if a.strip()]
        _tm = str(_r["Team"]).strip().lower() if "Team" in _t.columns else ""
        _k = (_pl_name_key(_cur), _tm)
        if _k in _seen and _seen[_k] != tuple(str(_r[c]).strip() for c in _need[1:]):
            print(f"  !! Play-call remap: '{_cur}' is listed twice with different answers -- the later row wins", flush=True)
        _seen[_k] = tuple(str(_r[c]).strip() for c in _need[1:])
        _extra_of[_k] = (_sub, _acts_)
        _rules.append((_k[0], _tm, _cur, _seen[_k]))
    _done = df["play_call"].isna() & False                         # clips already changed (one pass)
    _hit_n, _by = 0, {}
    _snap_call = df["play_call"].copy()
    for _k, _tm, _cur, (_sit, _form, _call) in {(a, b): (a, b, c, d) for a, b, c, d in _rules}.values():
        _m = (_keys == _k) & ~_done
        if _tm and _teams is not None:
            # (12/2) a team is matched on its longest word, so "UW-Whitewater" also finds "Wisconsin-(Whitewater) Warhawks"
            _tw = max(re.findall(r"[a-z]+", _tm) or [_tm], key=len)
            _m = _m & _teams.str.contains(re.escape(_tw), na=False)
        if not _m.any():
            continue
        _done = _done | _m
        _hit_n += int(_m.sum())
        _by[_cur] = int(_m.sum())
        df.loc[_m, "play_call_as_tagged"] = _snap_call[_m]
        _sub, _acts_ = _extra_of.get((_k, _tm), ("", []))
        if _sub:
            if "play_call_sub" not in df.columns:
                df["play_call_sub"] = None
            _bl = _m & df["play_call_sub"].map(lambda v: not (isinstance(v, str) and v.strip()))
            df.loc[_bl, "play_call_sub"] = _sub
        if _acts_:
            for _c in ("play_actions", "primary_action"):
                if _c not in df.columns:
                    df[_c] = None
            for _ix in df.index[_m]:
                _have = [a for a in re.split(r"\s*\|\s*", str(df.at[_ix, "play_actions"] or "")) if a.strip() and a.lower() != "nan"]
                _hk = {re.sub(r"[^a-z]", "", a.lower()) for a in _have}
                _have += [a for a in _acts_ if re.sub(r"[^a-z]", "", a.lower()) not in _hk]
                df.at[_ix, "play_actions"] = " | ".join(_have) or None
                _pa = df.at[_ix, "primary_action"]
                if not (isinstance(_pa, str) and _pa.strip() and _pa.lower() != "nan"):
                    df.at[_ix, "primary_action"] = _acts_[0]
        if _call:
            # CONFIRMED CHANGE (requested 12/3: "Motion - Zoom is still being left as it's own play call instead of Zoom being
            # the main action in Motion"). A remap answer written "<Play Call> - <X>" ("Motion - Zoom", "Motion - Post",
            # "Motion - Ricky") now means: the play call is the part before the dash, and X is the clip's MAIN action (put
            # first in play_actions, in our own spelling; the coach's other actions stay after it). Any "<call> - <action>"
            # row in play_call_remap.csv works the same way. REMAP_DASH_IS_ACTION = False keeps "Motion - Zoom" as one call.
            _dash = re.match(r"^\s*(.+?)\s+-\s+(.+?)\s*$", _call) if globals().get("REMAP_DASH_IS_ACTION", True) else None
            # (12/3, learned from the coaches' grouping sheet: post -> Motion / subcategory Post, Ricky -> Motion / Ricky)
            # an X the coaches use as a SUBCATEGORY anywhere in the file is the subcategory ("Motion - Post" -> Motion, Post);
            # any other X is the main action ("Motion - Zoom" -> Motion + Zoom)
            if _dash and _pl_name_key(_dash.group(2)) in _subs_known:
                _call = _dash.group(1).strip()
                if "play_call_sub" not in df.columns:
                    df["play_call_sub"] = None
                _bl2 = _m & df["play_call_sub"].map(lambda v: not (isinstance(v, str) and v.strip()))
                df.loc[_bl2, "play_call_sub"] = next((x for x in _xtra["Play Call Subcategory"] if _pl_name_key(x) == _pl_name_key(_dash.group(2))),
                                                     _dash.group(2).strip())
                _dash = None
            if _dash:
                _call, _dact = _dash.group(1).strip(), _act_canon(_dash.group(2))
                for _c in ("play_actions", "primary_action"):
                    if _c not in df.columns:
                        df[_c] = None
                _dk = re.sub(r"[^a-z]", "", _dact.lower())
                for _ix in df.index[_m]:
                    _have = [a for a in re.split(r"\s*\|\s*", str(df.at[_ix, "play_actions"] or ""))
                             if a.strip() and a.lower() != "nan" and re.sub(r"[^a-z]", "", a.lower()) != _dk]
                    df.at[_ix, "play_actions"] = " | ".join([_dact] + _have)
                    df.at[_ix, "primary_action"] = _dact
                _by_act = globals().setdefault("_PL_REMAP_DASH_ACTIONS", {})
                _by_act[f"{_call} + {_dact}"] = _by_act.get(f"{_call} + {_dact}", 0) + int(_m.sum())
            _base = _call.split(" - ")[0].strip()
            for _c in ("play_call", "play_call_detail", "play_set", "play_call_base"):
                if _c in df.columns:
                    df.loc[_m, _c] = _call
            if "play_series" in df.columns:
                # the series follows the call when it was just the call's own name (BLOB / SLOB series stay as they were)
                _ser = df["play_series"].map(lambda v: _pl_name_key(v) if isinstance(v, str) else None)
                _sm = _m & (_ser == _k)
                df.loc[_sm, "play_series"] = _base
        if _sit and "play_situation" in df.columns:
            df.loc[_m, "play_situation"] = _sit_lc.get(_sit.lower(), _sit)
        if _form and "play_formation" in df.columns:
            if _pl_name_key(_form) in ("noformation", "none"):
                df.loc[_m, "play_formation"] = None
            else:
                df.loc[_m, "play_formation"] = _form_lc.get(_pl_name_key(_form), _form)
    _da = globals().get("_PL_REMAP_DASH_ACTIONS") or {}
    if _da:
        print("  Play-call remap: \"<call> - <action>\" answers split into the call and its main action -- "
              + ", ".join(f"{k} ({v})" for k, v in sorted(_da.items())), flush=True)
        _da.clear()
    # (12/3) PATTERNS learned from the answers, for calls that have no row of their own (a new opponent's, or a new one of ours):
    #   * a bare number: when the coaches answered "1" -> "Set #1", every bare number is "Set #N";
    #   * "<call>-<actions>": when they answered e.g. "stagger-bs" -> Stagger + Ball Screen, any "<call>-<known actions>"
    #     is that call (as the file groups it, if it does) with those actions.
    _pat_n = {}
    if "play_call" in df.columns and len(_rules):
        _gen_call = {_k: _c for _k, _tm, _cu, (_s, _f, _c) in _rules if not _tm and _c}
        _num_ok = any(re.fullmatch(r"\d{1,2}", _cu.strip()) and _pl_name_key(_c) == "set#" + _cu.strip()
                      for _k, _tm, _cu, (_s, _f, _c) in _rules)
        _split_ok = any("-" in _cu and (_extra_of.get((_k, _tm)) or ("", []))[1] for _k, _tm, _cu, _ in _rules)
        _vc = df["play_call"].dropna().astype(str).map(_pl_name_key).value_counts()
        _known_calls = ({_pl_name_key(_c) for _k, _tm, _cu, (_s, _f, _c) in _rules if _c}
                        | {k for k, n in _vc.items() if n >= 3})
        for _ix in df.index[~_done]:
            _pc = df.at[_ix, "play_call"]
            if not isinstance(_pc, str) or not _pc.strip():
                continue
            _new, _acts2 = None, []
            if _num_ok and (re.fullmatch(r"\s*#\s*\d{1,2}\s*", _pc) or re.fullmatch(r"\s*\d\s*", _pc)):     # "#12" or a single digit
                _new = "Set #" + re.sub(r"\D", "", _pc)
            elif _split_ok and "-" in _pc:
                _pcs = [x.strip() for x in re.split(r"\s*-\s*", _pc) if x.strip()]
                # the first piece must be a CALL the coaches already use (a remap answer, or a call run 3+ times) and nothing
                # may carry a number ("BLOB 4-1 Motion" is a formation, not a call with actions)
                if len(_pcs) >= 2 and not any(re.search(r"\d", x) for x in _pcs) \
                        and _pl_name_key(_pcs[0]) in _known_calls:
                    _a2 = [_pt_action(x)[0] for x in _pcs[1:]]
                    if all(_a2) and not _pt_action(_pcs[0])[0]:
                        _new = _gen_call.get(_pl_name_key(_pcs[0])) or (_pcs[0][:1].upper() + _pcs[0][1:])
                        _new = _new.split(" - ")[0].strip()
                        _acts2 = _a2
            if not _new:
                continue
            df.at[_ix, "play_call_as_tagged"] = _pc
            for _c in ("play_call", "play_call_detail", "play_set", "play_call_base"):
                if _c in df.columns:
                    df.at[_ix, _c] = _new
            if _acts2 and "play_actions" in df.columns:
                _have = [a for a in re.split(r"\s*\|\s*", str(df.at[_ix, "play_actions"] or "")) if a.strip() and a.lower() != "nan"]
                df.at[_ix, "play_actions"] = " | ".join(dict.fromkeys(_have + _acts2))
                if "primary_action" in df.columns and not (isinstance(df.at[_ix, "primary_action"], str) and df.at[_ix, "primary_action"].strip()
                                                           and df.at[_ix, "primary_action"].lower() != "nan"):
                    df.at[_ix, "primary_action"] = _acts2[0]
            _pk = f"{_pc} -> {_new}" + (f" + {', '.join(_acts2)}" if _acts2 else "")
            _pat_n[_pk] = _pat_n.get(_pk, 0) + 1
    if _pat_n:
        print("  Play-call remap, learned patterns (calls with no row of their own): "
              + "; ".join(f"{k} ({v})" for k, v in list(_pat_n.items())[:10]), flush=True)
    if _hit_n:
        print(f"  Play-call remap (play_call_remap.csv): {_hit_n} clip(s) in {len(_by)} of {len(_rules)} listed call(s) now carry the "
              f"Situation / Formation / Play Call the coaches gave; the tagged call is kept in play_call_as_tagged", flush=True)
    _unused = [c for (_, _, c, _) in _rules if c not in _by]
    if _unused:
        print(f"  (remap: no clips use {len(_unused)} listed call(s): {', '.join(_unused[:8])}{' ...' if len(_unused) > 8 else ''})", flush=True)
    return df


play_calls = _pl_apply_remap(play_calls)
# (12/2) the Play Call Subcategory makes the detail level: "Twins" + "Left" -> play_call_detail "Twins Left", so the brief's and
# the app's play-call-detail tables split a call by its subcategory while the play-call level keeps them together
if "play_call_sub" in play_calls.columns and "play_call" in play_calls.columns:
    _psub = play_calls["play_call_sub"].map(lambda v: str(v).strip() if isinstance(v, str) and v.strip() and v.lower() != "nan" else None)
    _pm = _psub.notna() & play_calls["play_call"].notna()
    if _pm.any():
        play_calls.loc[_pm, "play_call_detail"] = play_calls.loc[_pm, "play_call"].astype(str) + " " + _psub[_pm]
        print(f"  Play Call Subcategory: {int(_pm.sum())} clip(s) -- "
              + ", ".join(f"{k} ({v})" for k, v in play_calls.loc[_pm, "play_call_detail"].value_counts().head(8).items()), flush=True)
play_calls["exhibition"] = _pl_exhibition_mask(play_calls)
if play_calls["exhibition"].any():
    print(f"  Exhibition film left out of every play-call table: {int(play_calls['exhibition'].sum())} clip(s) from "
          + ", ".join(sorted(play_calls.loc[play_calls["exhibition"], "game_code"].astype(str).unique()))
          + " (kept for Film Tagging)", flush=True)
_pc_all_seasons = play_calls
play_calls = season_play_calls(play_calls)
if len(play_calls) != len(_pc_all_seasons):
    print(f"  This season only ({globals().get('SEASON_NOW')}): {len(play_calls)} of {len(_pc_all_seasons)} clip(s) go into the "
          f"brief's and the app's play-call tables (last season's {len(_pc_all_seasons) - len(play_calls)} stay for Film "
          f"Tagging / tracking -- BRIEF_THIS_SEASON_ONLY = False uses them too)", flush=True)

# ---- Team baselines: every "overall" in the brief ---------------------------------------------------------
# CONFIRMED CHANGE (12/6, items 17-22 of the Alma review: Alma's "overall" was 0.77, 0.80, 0.88, 0.89 or 0.92 depending on
# the section -- each counted a different pool). One table, this season, ALL FILM (tagged or not), uww_is_possession:
#   end = offense (the team with the ball) / defense (what the team allows); pool = all / half court / transition.
# team_baseline(team, end, pool) is what every key, card and table compares against.
def _pl_team_baselines(df):
    rows = []
    if df is None or df.empty or not {"offense_team", "defense_team", "points"} <= set(df.columns):
        return pd.DataFrame(columns=["team", "end", "pool", "poss", "ppp", "games"])
    d = df[uww_is_possession(df)].copy()
    if "skipped" in d.columns:
        d = d[d["skipped"].astype(str).str.lower() != "true"]
    d["_pts"] = pd.to_numeric(d["points"], errors="coerce")
    d["_tr"] = uww_is_transition(d)
    teams = sorted(set(d["offense_team"].dropna().astype(str)) | set(d["defense_team"].dropna().astype(str)))
    for t in teams:
        for end, col in (("offense", "offense_team"), ("defense", "defense_team")):
            x = d[d[col].astype(str) == t]
            for pool, m in (("all", pd.Series(True, index=x.index)), ("half court", ~x["_tr"]), ("transition", x["_tr"])):
                y = x[m]
                if len(y):
                    rows.append({"team": t, "end": end, "pool": pool, "poss": len(y), "ppp": round(float(y["_pts"].mean()), 3),
                                 "games": int(y["game_date"].nunique()) if "game_date" in y.columns else None})
    return pd.DataFrame(rows, columns=["team", "end", "pool", "poss", "ppp", "games"])


team_baselines = _pl_team_baselines(play_calls)


def team_baseline(team, end="offense", pool="all", n=False):
    """The team's all-film PPP (and possessions with n=True). team matches on its first word ("Alma" = "Alma Scots")."""
    tb = globals().get("team_baselines")
    if not isinstance(tb, pd.DataFrame) or tb.empty:
        return (None, 0) if n else None
    w = str(team or "").split()[0].lower() if str(team or "").strip() else ""
    m = tb[(tb["end"] == end) & (tb["pool"] == pool) & tb["team"].astype(str).str.lower().str.startswith(w)] if w else tb.iloc[0:0]
    if m.empty:
        return (None, 0) if n else None
    r = m.sort_values("poss", ascending=False).iloc[0]
    return (float(r["ppp"]), int(r["poss"])) if n else float(r["ppp"])


try:
    team_baselines.to_csv(os.path.join(globals().get("APP_DATA_DIR") or OUTPUT_DIR, "uww_team_baselines.csv"), index=False)
    _tb_show = team_baselines[team_baselines["pool"] == "all"]
    print("  Team baselines (all film, this season): " + "; ".join(
        f"{r.team} {r.end} {r.ppp:.2f} ({r.poss} poss)" for r in _tb_show.itertuples()
        if "whitewater" in r.team.lower() or str(upcoming_opponent_short).split()[0].lower() in r.team.lower()), flush=True)
except Exception as _tbe:
    print(f"  (team baselines not written: {_tbe})", flush=True)

# ---- Summaries: one row per (side, level, name) --------------------------------------------------------
# Built here so the brief and the app read the same numbers. A clip flagged Rewatch/TBD or with no call is
# counted in the totals but never ranked as a set.
_PL_LEVELS = [("play_call", "Play call"), ("play_call_detail", "Play call detail"), ("play_series", "Series"), ("primary_action", "Primary action"),
              ("play_situation", "Situation"), ("play_location", "Location"), ("synergy_play_type", "Finish type"),
              # Which 5-man unit was on the floor, from the play-by-play's own lineup reconstruction (see
              # "On-court 5-man lineups" / the upcoming-opponent lineup cell) -- not decoded from the clip,
              # pulled from the matched pbp event, so this level only has rows for MATCHED clips.
              ("on_court_lineup", "Personnel grouping"),
              # Grouped by personnel TYPE (two bigs / base five / small-ball) rather than the literal five
              # names -- see _pg_grouping_type above. This is what Personnel Grouping Tendencies reads.
              ("personnel_grouping_type", "Personnel grouping type"),
              # Leading/trailing by 10+, or clutch (same clutch definition as the "Clutch-time event log"
              # cell elsewhere in this notebook: last 5 min of the 2nd half or OT, margin <= 8) -- only
              # populated for matched clips, and only for one of these three situations; a comfortable
              # middle possession gets no game_situation value and isn't part of this breakdown.
              ("game_situation", "Game situation"),
              # Estimated shot-clock bucket (see estimate_shot_clock above) -- also only populated for
              # matched clips, since the estimate needs an actual pbp moment to read the game clock from.
              ("shot_clock_situation", "Shot clock"),
              # NEW: the defense faced, decoded straight from the Title (see decode_defense_tag) -- unlike
              # the levels above this doesn't need a matched pbp event, so a clip tagged only "M2M" with no
              # named play still counts here even though it has no "Play call" row. Fills the real data
              # behind what used to be the DEFENSE TYPE BY SITUATION / BALL SCREEN COVERAGE sample tables.
              # Faced vs played, kept separate (see _pl_possession_side) -- "Defense faced" is what this
              # team's OFFENSE saw, "Defense played" is what its own defense was in. The raw defense_type
              # level is deliberately NOT summarized any more: on a mixed offense/defense file it would
              # average the two together into a number that means nothing.
              ("defense_faced", "Defense faced"), ("coverage_faced", "Ball screen coverage faced"),
              ("defense_played", "Defense played"), ("coverage_played", "Ball screen coverage played")]


def _pl_summarize(df, side, base=None):
    rows = []
    # clips with no tag yet have no play call / situation -- the play-call summaries are about tagged clips
    if not df.empty and "decode_quality" in df.columns:
        df = df[df["decode_quality"] != "Untagged"]
    if df.empty:
        return rows
    df = df.copy()
    df["_pts"] = pd.to_numeric(df["points"], errors="coerce")
    res = df["result"].astype(str).str.lower()
    df["_fga"] = res.str.startswith(("make", "miss")) & res.str.contains("2|3", regex=True)
    df["_fgm"] = res.str.startswith("make") & res.str.contains("2|3", regex=True)
    df["_3pa"] = res.str.contains("3 pts")
    df["_3pm"] = res.str.startswith("make 3")
    df["_to"] = res.str.contains("turnover|violation|kicked", regex=True)
    df["_fd"] = res.str.contains("foul")
    df = df[df["decode_quality"] != "Needs review"]
    # (12/6) uses / PPP / shooting count possessions only (uww_is_possession -- the same rule as the brief's tables and keys);
    # fouls drawn still count every clip, since a non-shooting foul is not a possession but is something they drew
    df["_poss"] = uww_is_possession(df)
    _all_clips = df
    df = df[df["_poss"]]
    total_known = df["_pts"].notna().sum()
    # the yardstick every row is read against is the team's ALL-FILM average (team_baselines), not the tagged clips' --
    # half the film is untagged and the coaches need the tendency, not the tagging coverage
    team_ppp = base if base is not None else ((df["_pts"].sum() / total_known) if total_known else None)
    for col, level in _PL_LEVELS:
        g = df[df[col].notna() & (df[col].astype(str).str.strip() != "")]
        for name, grp in g.groupby(col):
            known = grp["_pts"].notna().sum()
            ppp = grp["_pts"].sum() / known if known else None
            fga = int(grp["_fga"].sum())
            top = grp["player"].value_counts()
            rows.append({
                "side": side, "scouted_opponent": upcoming_opponent_short, "level": level, "name": name,
                "uses": len(grp), "games": grp["game_date"].nunique(), "poss_with_points": int(known),
                "points": float(grp["_pts"].sum()), "ppp": round(ppp, 2) if ppp is not None else None,
                "team_ppp": round(team_ppp, 2) if team_ppp is not None else None,
                "fgm": int(grp["_fgm"].sum()), "fga": fga,
                "fg_pct": round(100 * grp["_fgm"].sum() / fga, 1) if fga else None,
                "fg3m": int(grp["_3pm"].sum()), "fg3a": int(grp["_3pa"].sum()),
                "turnovers": int(grp["_to"].sum()),
                "fouls_drawn": int(_all_clips.loc[_all_clips[col].astype(str) == str(name), "_fd"].sum()),
                "top_player": top.index[0] if len(top) else None,
                "top_player_uses": int(top.iloc[0]) if len(top) else 0,
                # Which series this set belongs to (mode) -- lets the brief nest sets under their series
                # without re-deriving the mapping from the clips.
                "series": (grp["play_series"].dropna().value_counts().index[0]
                           if col != "play_series" and grp["play_series"].notna().any() else
                           (name if col == "play_series" else None)),
                "top_action": (grp["primary_action"].dropna().value_counts().index[0]
                               if col != "primary_action" and grp["primary_action"].notna().any() else None),
                "top_location": (grp["play_location"].dropna().value_counts().index[0]
                                 if col != "play_location" and grp["play_location"].notna().any() else None),
                # How many times that spot came up -- the brief shows "Right Side (x4)" rather than implying
                # every use of the set started there.
                "top_location_uses": (int(grp["play_location"].dropna().value_counts().iloc[0])
                                      if col != "play_location" and grp["play_location"].notna().any() else 0),
                "situation": ((grp["play_situation"].value_counts().index[0] if grp["play_situation"].notna().any() else None)
                          if col != "play_situation" else name),
                # Same mode-attachment pattern as "situation" above, for the three other splits (requested):
                # lets a "Play call" or "Series" row also be grouped under whichever personnel/shot-clock/
                # game-situation bucket it most often ran in, so those splits can nest sets the same way
                # Half court / BLOB / SLOB / ATO already do, instead of a flat one-row-per-bucket summary.
                "personnel_grouping_mode": (
                    grp["personnel_grouping_type"].dropna().value_counts().index[0]
                    if col != "personnel_grouping_type" and "personnel_grouping_type" in grp.columns
                    and grp["personnel_grouping_type"].notna().any()
                    else (name if col == "personnel_grouping_type" else None)),
                "shot_clock_mode": (
                    grp["shot_clock_situation"].dropna().value_counts().index[0]
                    if col != "shot_clock_situation" and "shot_clock_situation" in grp.columns
                    and grp["shot_clock_situation"].notna().any()
                    else (name if col == "shot_clock_situation" else None)),
                "game_situation_mode": (
                    grp["game_situation"].dropna().value_counts().index[0]
                    if col != "game_situation" and "game_situation" in grp.columns
                    and grp["game_situation"].notna().any()
                    else (name if col == "game_situation" else None)),
                # Same pattern once more, for the defense the offense faced (requested) -- lets "Best against
                # each defense" on HOW WE RUN OFFENSE use the exact same tier-h + series/set pivot as every
                # other split on that card, instead of a bespoke summary table.
                # defense_FACED, not the raw ambiguous defense_type -- this rides on "Best against each
                # defense" in HOW WE RUN OFFENSE, which is about what our offense saw.
                "defense_type_mode": (
                    grp["defense_faced"].dropna().value_counts().index[0]
                    if col != "defense_faced" and "defense_faced" in grp.columns
                    and grp["defense_faced"].notna().any()
                    else (name if col == "defense_faced" else None)),
                "example_titles": " | ".join(grp["play_title"].astype(str).value_counts().index[:3]),
                "game_codes": " ".join(sorted(grp["game_code"].dropna().astype(str).unique())),
            })
    return rows


_pl_sum_rows = []
if not play_calls.empty:
    # Summarized SEPARATELY for offensive and defensive possessions, and every row is stamped with which
    # it came from.
    #
    # CONFIRMED BUG (fixed here): once defensive possessions started appearing in uww_plays.csv,
    # side == "UWW" stopped meaning "our offense" -- it means "a clip from our file", which now includes
    # possessions where the opponent had the ball. Summarizing them together put opposing players in our
    # own offensive tables: a SLOB credited to CJ Brown, a Ripon player, showed up under our sets. The
    # play_call / series levels are only meaningful for the side that had the ball, so they are built per
    # possession_side, and consumers filter on it.
    def _pl_sum_side(df, side_label):
        rows = []
        if df.empty:
            return rows
        _ps = df.get("possession_side")
        for _poss in ("Offense", "Defense"):
            _part = df[_ps.astype(str) == _poss] if _ps is not None else (df if _poss == "Offense" else df.iloc[0:0])
            if _part.empty:
                continue
            # (12/6) the side's own offense is read against that team's all-film offense; its defensive rows (the other
            # team's offense) against what that defense allows on all film
            _bt = None
            try:
                _team_ = (upcoming_opponent_short if side_label == "Opponent" else "UW-Whitewater")
                _bt = team_baseline(_team_, "offense" if _poss == "Offense" else "defense")
            except Exception:
                _bt = None
            for _r in _pl_summarize(_part, side_label, base=_bt):
                _r["possession_side"] = _poss
                rows.append(_r)
        return rows

    # CONFIRMED BUG (fixed 11/19; Corey: "Ripon Motion #1 is still showing as one of UWW plays in the Play
    # Table"). Not the routing this time -- the data. Two clips of the 11/14 Ripon game (88 and 95, both
    # "Non Shooting Foul") have UWW's five on offense, Ripon's five on defense, and a coach's
    # coach_play_call of "Ripon Motion #1". A call naming a team OTHER than the one with the ball is a
    # contradiction: either the call or the possession is wrong, and printing it as one of our plays is
    # wrong either way. The clip keeps the coach's answer -- saved answers are never rewritten here -- and is
    # flagged and left out of the play tables, with the clips named so someone can look.
    def _pl_team_word(t):
        for _w in re.split(r"[^A-Za-z]+", str(t or "")):
            if len(_w) > 3 and _w.lower() not in ("college", "university", "state", "saint"):
                return _w.lower()
        return ""

    def _pl_foreign_call(df):
        """Mask: this row's play call names a team that is not the team on offense."""
        if df.empty or "play_call" not in df.columns:
            return pd.Series(False, index=df.index)
        _teams = {_pl_team_word(x) for x in df.get("opponent", pd.Series(dtype=object)).dropna().unique()}
        _teams |= {_pl_team_word(x) for x in df.get("offense_team", pd.Series(dtype=object)).dropna().unique()}
        _teams.discard("")

        def _bad(r):
            _call = str(r.get("play_call") or "").strip()
            _first = _pl_team_word(_call.split()[0]) if _call else ""
            if not _first or _first not in _teams:
                return False
            return _first not in re.sub(r"[^a-z]", " ", str(r.get("offense_team") or "").lower())

        return df.apply(_bad, axis=1)

    play_calls["call_names_other_team"] = _pl_foreign_call(play_calls)
    _pl_flag = play_calls["call_names_other_team"].fillna(False).astype(bool)
    for _gc, _g in play_calls[_pl_flag].groupby(play_calls.loc[_pl_flag, "game_code"].astype(str)):
        _clips = ", ".join(str(x) for x in _g.get("clip_number", pd.Series(dtype=object)).dropna().astype(str)[:8])
        _calls = ", ".join(sorted({str(x) for x in _g["play_call"].dropna()})[:4])
        _own = ", ".join(sorted({str(x) for x in _g["offense_team"].dropna()})[:2])
        print(f"  !! {_gc}: {len(_g)} clip(s) tagged with a call that names the other team ({_calls}) while "
              f"{_own} had the ball -- left out of the play tables; re-check clip(s) {_clips}", flush=True)
    _pl_clean = play_calls[~_pl_flag]

    _pl_sum_rows += _pl_sum_side(_pl_clean[_pl_clean["side"] == "UWW"], "UWW")
    # For the opponent, an OFFENSIVE possession is one where they had the ball; their defensive clips keep
    # their own team label, so filter on possession_side rather than on offense_team alone.
    _opp_clips = _pl_clean[_pl_clean["side"] == "Opponent"]
    if "possession_side" in _opp_clips.columns:
        _opp_clips = _opp_clips[((_opp_clips["possession_side"].astype(str) == "Offense")
                                 & (_opp_clips["offense_team"] == upcoming_opponent_short))
                                | (_opp_clips["possession_side"].astype(str) == "Defense")]
    else:
        _opp_clips = _opp_clips[_opp_clips["offense_team"] == upcoming_opponent_short]
    _pl_sum_rows += _pl_sum_side(_opp_clips, "Opponent")
play_call_summary = pd.DataFrame(_pl_sum_rows)
if not play_call_summary.empty and "possession_side" in play_call_summary.columns:
    print(f"  play_call_summary: {int((play_call_summary['possession_side'] == 'Offense').sum())} offensive "
          f"row(s), {int((play_call_summary['possession_side'] == 'Defense').sum())} defensive.")

# ---- Screen coverage: how each defense guards each screen, and who --------------------------------------
# CONFIRMED CHANGE (requested): a scouting-report section built from the structured tags' defensive details.
# One row per (clip, coverage) pair in uww_screen_coverage.csv, then uww_screen_coverage_summary.csv with two
# levels the brief and the app both render (the app only renders -- nothing is computed there):
#   "Screen x coverage"            share of each coverage within each screen type ("Down Screen: Top Lock 60%")
#   "Defender x screen x coverage" the same, per defender jersey/name
# perspective says WHOSE defense it is, so the four combinations can never be mixed up:
#   Opponent defense           upcoming opponent defending (opponent_plays.csv, their defensive possessions)
#   Defenses opponent faced    whoever the upcoming opponent played, defending THEM
#   UWW defense                our defense (uww_plays.csv, our defensive possessions)
#   Defenses UWW faced         opponents defending us
# PPP on a coverage row is the points on the POSSESSIONS where that coverage was used -- it's what happened
# after, not proof the coverage caused it. Every row carries its count; thin rows are flagged, never hidden.
_SCV_PERSPECTIVE = {("Opponent", "Defense"): "Opponent defense", ("Opponent", "Offense"): "Defenses opponent faced",
                    ("UWW", "Defense"): "UWW defense", ("UWW", "Offense"): "Defenses UWW faced"}
_SCV_PIECE = re.compile(r"^\s*(?P<screen>[^:]+?)\s*:\s*(?P<cov>.+?)\s*"
                        r"(?:\(def #(?P<j>\d{1,2})(?:\s+(?P<name>[^)]+))?\))?\s*$")


def _scv_pairs(clips):
    rows = []
    if clips.empty or "coverage_detail" not in clips.columns:
        return pd.DataFrame(columns=SCREEN_COVERAGE_COLS)
    for _, c in clips.iterrows():
        src = c.get("coverage_defenders") if isinstance(c.get("coverage_defenders"), str) else c.get("coverage_detail")
        if not isinstance(src, str) or not src.strip():
            continue
        for piece in src.split(" | "):
            m = _SCV_PIECE.match(piece)
            if not m:
                continue
            screen = m.group("screen").strip()
            rows.append({
                **{k: c.get(k) for k in ("side", "scouted_opponent", "possession_side", "offense_team", "defense_team",
                                         "game_date", "game_code", "period", "player", "play_call", "play_title",
                                         "result", "points", "decode_quality")},
                "perspective": _SCV_PERSPECTIVE.get((c.get("side"), c.get("possession_side")), "Unknown"),
                "screen_type": screen,
                "screen_family": "Ball screen" if screen in _PT_BALL_SCREENS else "Off-ball screen",
                "coverage": m.group("cov").strip(),
                "defender_jersey": m.group("j"),
                "defender_name": (m.group("name") or "").strip() or None,
            })
    return pd.DataFrame(rows, columns=SCREEN_COVERAGE_COLS)


def _scv_summarize(pairs):
    out = []
    if pairs.empty:
        return pd.DataFrame()
    p = pairs[pairs["decode_quality"] != "Needs review"].copy()
    p["_pts"] = pd.to_numeric(p["points"], errors="coerce")
    res = p["result"].astype(str).str.lower()
    p["_fga"] = res.str.startswith(("make", "miss")) & res.str.contains("2|3", regex=True)
    p["_fgm"] = res.str.startswith("make") & res.str.contains("2|3", regex=True)
    p["_to"] = res.str.contains("turnover|violation|kicked", regex=True)
    p["defender"] = p.apply(lambda r: (f"#{r['defender_jersey']} {r['defender_name']}" if r["defender_name"]
                                       else f"#{r['defender_jersey']}") if r["defender_jersey"] else "(no jersey)",
                            axis=1)

    def _stats(g):
        known = int(g["_pts"].notna().sum())
        fga = int(g["_fga"].sum())
        return {"uses": len(g), "games": g["game_date"].nunique(), "poss_with_points": known,
                "ppp": round(g["_pts"].sum() / known, 2) if known else None,
                "fg_pct": round(100 * g["_fgm"].sum() / fga, 1) if fga else None, "fga": fga,
                "turnovers": int(g["_to"].sum()),
                "example_titles": " | ".join(g["play_title"].astype(str).value_counts().index[:2])}

    base = ["side", "scouted_opponent", "perspective", "screen_family", "screen_type"]
    for keys, g in p.groupby(base, dropna=False):
        total = len(g)
        for cov, gc in g.groupby("coverage"):
            top = gc["defender"].value_counts()
            out.append({**dict(zip(base, keys)), "level": "Screen x coverage", "defender": None, "coverage": cov,
                        "screens_of_type": total, "share_pct": round(100 * len(gc) / total),
                        "thin_sample": total < SCREEN_COVERAGE_RULES["thin_screens"],
                        "top_defender": top.index[0] if len(top) else None, **_stats(gc)})
    for keys, g in p.groupby(base + ["defender"], dropna=False):
        total = len(g)
        for cov, gc in g.groupby("coverage"):
            out.append({**dict(zip(base + ["defender"], keys)), "level": "Defender x screen x coverage",
                        "coverage": cov, "screens_of_type": total, "share_pct": round(100 * len(gc) / total),
                        "thin_sample": total < SCREEN_COVERAGE_RULES["thin_screens"], "top_defender": None,
                        **_stats(gc)})
    return pd.DataFrame(out).sort_values(["perspective", "level", "screen_family", "screen_type", "uses"],
                                         ascending=[True, True, True, True, False]).reset_index(drop=True)


def _scv_one_spelling(pairs):
    """CONFIRMED BUG (fixed 12/29): "Switch" and "switch", "Flat Hedge" and "Flat hedge" were separate rows in the brief's
    "How we have guarded screens" table, their possessions split. Coverages that differ only by capitals, spaces or
    punctuation are one coverage, under the spelling the coaches use most. Different words stay apart ("hh" is not guessed)."""
    if pairs.empty or "coverage" not in pairs.columns:
        return pairs
    key = pairs["coverage"].map(lambda v: re.sub(r"[^a-z0-9]+", "", str(v).lower()) if pd.notna(v) else "")
    best = {k: g.value_counts().index[0] for k, g in pairs["coverage"].groupby(key) if k and g.notna().any()}
    return pairs.assign(coverage=[best.get(k, v) for k, v in zip(key, pairs["coverage"])])


screen_coverage = _scv_one_spelling(_scv_pairs(play_calls))
screen_coverage_summary = _scv_summarize(screen_coverage)
if screen_coverage.empty:
    print("  screen_coverage: no clips with defensive coverage details yet (needs the structured tags, "
          "e.g. \"...: m2m (5tl,12drop)\").")
else:
    print(f"  screen_coverage: {len(screen_coverage)} tagged screen coverage(s) -- "
          + ", ".join(f"{k}: {v}" for k, v in screen_coverage["perspective"].value_counts().items()))


# ---- Ball-screen (and off-ball) defense BY DEFENDER, and the offense's reads -- from the coaches' tags ------------------
# CONFIRMED CHANGE (requested, from the film-tracking review): two coach-tagged views the brief and the app didn't have.
#   uww_screen_defenders  one row per defender per screen family: screens he defended, the coverages he played (share),
#                         points per possession allowed, FG and turnovers -- for their defenders (who to attack) and ours
#                         (self-scout). From uww_screen_coverage, i.e. tags that name the defender ("12drop" in a Title,
#                         or the Screen defender in Film Tagging); screens with no defender named aren't in it.
#   uww_action_reads      one row per player per read: each offensive player's read of each action (ball handler /
#                         trigger: Use / Reject / Split the ball screen, Cobra, Fox, ...; screener: Roll, Pop, Slip, ...;
#                         cutters, shooters ...) and each DEFENDER's reaction (guarding the screener: Drop, Hedge,
#                         Switch ...), with uses and points per possession. From Film Tagging's Players table
#                         (action_players; older saves: trigger_actions / screener_actions). A play's points are
#                         credited to every action in it.
SCREEN_DEFENDER_MIN = int(globals().get("SCREEN_DEFENDER_MIN", 2))      # screens before a defender gets a row


def _pl_case(t):
    """One spelling for typed labels: 'BALL SCREEN' / 'ball screen' -> 'Ball Screen'; short codes stay (PC5, DHO)."""
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    if not t or (t != t.upper() and t != t.lower()):
        return t[:1].upper() + t[1:]
    codes = {"DHO", "ISO", "BS", "DS", "PNR", "ATO", "BLOB", "SLOB", "RJ", "UCLA", "IVO", "PC"}
    return " ".join(w.upper() if (w.upper() in codes or any(ch.isdigit() for ch in w)) else w.capitalize()
                    for w in t.split(" "))


def _pl_person(n):
    """Roster names arrive in capitals: 'KELTON MCEWEN' -> 'Kelton McEwen', 'JR LUKENBILL' -> 'JR Lukenbill'."""
    n = re.sub(r"\s+", " ", str(n or "")).strip()
    if n != n.upper():
        return n
    out = []
    for w in n.split(" "):
        if len(w) <= 2 and w.isalpha() and w not in ("JO",):
            out.append(w)                                  # initials: JR, CJ, AJ
        else:
            w2 = w.capitalize()
            out.append(re.sub(r"^Mc([a-z])", lambda m: "Mc" + m.group(1).upper(), w2))
    return " ".join(out)


def _scv_by_defender(cov):
    if cov is None or cov.empty or "defender_jersey" not in cov.columns:
        return pd.DataFrame()
    p = cov[pd.to_numeric(cov["defender_jersey"], errors="coerce").notna()].copy()
    if p.empty:
        return pd.DataFrame()
    p["_j"] = pd.to_numeric(p["defender_jersey"], errors="coerce").astype(int)
    p["defender"] = p.apply(lambda r: f"#{r['_j']} {_pl_person(r['defender_name'])}"
                            if isinstance(r.get("defender_name"), str) and r["defender_name"].strip() else f"#{r['_j']}", axis=1)
    p["_pts"] = pd.to_numeric(p["points"], errors="coerce")
    res = p["result"].astype(str)
    p["_fga"] = res.str.contains(r"Make|Miss", case=False).astype(int)
    p["_fgm"] = res.str.contains(r"Make", case=False).astype(int)
    p["_to"] = res.str.contains(r"Turnover", case=False).astype(int)
    rows = []
    for (side, persp, team, who, fam), g in p.groupby(["side", "perspective", "defense_team", "defender", "screen_family"],
                                                       dropna=False):
        if len(g) < SCREEN_DEFENDER_MIN:
            continue
        vc = g["coverage"].astype(str).value_counts()
        known = int(g["_pts"].notna().sum())
        fga = int(g["_fga"].sum())
        rows.append({"side": side, "scouted_opponent": upcoming_opponent_short, "perspective": persp, "defense_team": team,
                     "defender": who, "screen_family": fam, "screens": len(g), "games": g["game_date"].nunique(),
                     "coverages": " · ".join(f"{c} {round(100 * n / len(g))}% ({n})" for c, n in vc.items()),
                     "main_coverage": vc.index[0], "ppp_allowed": round(g["_pts"].sum() / known, 2) if known else None,
                     "fg_pct_allowed": round(100 * g["_fgm"].sum() / fga) if fga else None, "turnovers": int(g["_to"].sum())})
    return pd.DataFrame(rows).sort_values(["perspective", "defense_team", "screens"], ascending=[True, True, False]) \
        if rows else pd.DataFrame()


def _pl_reads(clips):
    """One row per (team, side of the ball, role, player, action, read). CONFIRMED CHANGE (requested: Film Tagging's Players
    table): from each clip's action_players -- every matchup row: the offensive player's read ("Ball handler / trigger":
    Use / Reject the ball screen, Cobra ...; "Screener": Roll, Pop ...; cutters, shooters ...) AND the defender's reaction
    (role "Guarding the screener": Drop, Hedge, Switch ...; "Guarding the ball handler / trigger": Over, Under ...; "Guarding
    the weak side": Tag, Stunt, Rotate ...). Clips without it fall back to trigger_actions / screener_actions (offense only).
    `team` = the player's team; offense_team = the team on offense in the play (both kept, so older readers still work)."""
    if clips is None or clips.empty:
        return pd.DataFrame()
    book = _pl_jersey_book()

    def _name(team, j):
        for key, names in book.items():
            if key == team or _pl_team_label(key, {team}) == team or _pl_team_label(team, {key}) == key:
                if j in names:
                    return f"#{j} " + _pl_person(names[j])
        return f"#{j}"

    def _who(team, j, nm):
        if j:
            return _name(team, str(j))
        return _pl_person(nm) if isinstance(nm, str) and nm.strip() else "(no number)"
    recs = []
    for _, r in clips.iterrows():
        team, dteam = r.get("offense_team"), r.get("defense_team")
        pts = pd.to_numeric(r.get("points"), errors="coerce")
        base = {"side": r.get("side"), "offense_team": team, "_pts": pts, "game_date": r.get("game_date")}
        ap = r.get("action_players")
        rows = None
        if isinstance(ap, str) and ap.strip().startswith("["):
            try:
                rows = json.loads(ap)
            except Exception:
                rows = None
        if rows:
            for x in rows:
                action = _pl_case(x.get("action") or "Action")
                role = str(x.get("role") or "Player").strip()
                if re.search(r"trigger|ball ?handler", role, re.I):
                    role = "Ball handler (trigger)"         # one name (saves from the first days said "Ball handler / trigger")
                for one in [_pl_case(v) for v in str(x.get("offense_did") or "").split(" / ") if v.strip()]:
                    recs.append({**base, "team": team, "side_of_ball": "Offense", "role": role, "action": action,
                                 "player": _who(team, x.get("offense_jersey"), x.get("offense")), "read": one})
                for one in [_pl_case(v) for v in str(x.get("defender_did") or "").split(" / ") if v.strip()]:
                    recs.append({**base, "team": dteam, "side_of_ball": "Defense",
                                 # requested (Film Tagging's Defense table): On-Ball / Off-Ball defender
                                 "role": ("On-ball defender" if re.search(r"trigger|ball ?handler", role, re.I) else
                                          "Off-ball defender" if re.match(r"\s*screener\b", role, re.I) else
                                          "Guarding the " + re.sub(r"\s*\(.*\)\s*$", "", role).lower()), "action": action,
                                 "player": _who(dteam, x.get("defender_jersey"), x.get("defender")), "read": one})
            continue
        for col, role in (("trigger_actions", "Ball handler (trigger)"), ("screener_actions", "Screener")):
            v = r.get(col)
            if not isinstance(v, str) or not v.strip():
                continue
            for part in v.split(" | "):
                m = re.match(r"^\s*(.*?)\s*(?:\(#(\d{1,2})\))?\s*:\s*(.+?)\s*$", part)
                if not m:
                    continue
                action, j, read = _pl_case(m.group(1) or "Action"), m.group(2), m.group(3)
                for one in [_pl_case(x) for x in read.split(" / ") if x.strip()]:
                    recs.append({**base, "team": team, "side_of_ball": "Offense", "role": role, "action": action,
                                 "player": _name(team, j) if j else "(no number)", "read": one})
    if not recs:
        return pd.DataFrame()
    d = pd.DataFrame(recs)
    out = []
    for (side, oteam, team, sob, role, player, action, read), g in d.groupby(
            ["side", "offense_team", "team", "side_of_ball", "role", "player", "action", "read"], dropna=False):
        known = int(g["_pts"].notna().sum())
        out.append({"side": side, "scouted_opponent": upcoming_opponent_short, "offense_team": oteam, "team": team,
                    "side_of_ball": sob, "role": role, "player": player, "action": action, "read": read, "uses": len(g),
                    "games": g["game_date"].nunique(), "ppp": round(g["_pts"].sum() / known, 2) if known else None})
    o = pd.DataFrame(out)
    # each player's share of his reads, so "rejects 3 of 5" reads at a glance
    o["share_pct"] = (100 * o["uses"] / o.groupby(["team", "side_of_ball", "role", "player", "action"])["uses"]
                      .transform("sum")).round()
    return o.sort_values(["team", "side_of_ball", "role", "player", "uses"],
                         ascending=[True, False, True, True, False]).reset_index(drop=True)


def _scv_taggers(clips, pairs):
    """uww_screen_taggers -- who helps on the screens (Film Tagging's Tagger), one row per helper per screen family per
    team: how many screens he helped on, his share of that team's tagged screens of that family, the screen he helps on
    most, the coverages he was helping in, and the points / FG / turnovers on those possessions. A player counts once per
    possession per screen family."""
    if clips is None or clips.empty or "screen_taggers" not in clips.columns:
        return pd.DataFrame()
    book = _pl_jersey_book()

    def _who(team, j, nm):
        if j:
            for key, names in book.items():
                if key == team or _pl_team_label(key, {team}) == team or _pl_team_label(team, {key}) == key:
                    if str(j) in names:
                        return f"#{j} " + _pl_person(names[str(j)])
            return f"#{j}" + (f" {_pl_person(nm)}" if isinstance(nm, str) and nm.strip() else "")
        return _pl_person(nm) if isinstance(nm, str) and nm.strip() else "(no number)"
    recs = []
    for _, c in clips.iterrows():
        v = c.get("screen_taggers")
        if not isinstance(v, str) or not v.strip().startswith("["):
            continue
        try:
            items = json.loads(v)
        except Exception:
            continue
        seen = set()
        for it in items:
            scr = str(it.get("screen") or "Screen")
            fam = "Ball screen" if scr in _PT_BALL_SCREENS else "Off-ball screen"
            who = _who(c.get("defense_team"), it.get("jersey"), it.get("name"))
            if (who, fam) in seen:
                continue
            seen.add((who, fam))
            recs.append({"side": c.get("side"), "possession_side": c.get("possession_side"),
                         "perspective": _SCV_PERSPECTIVE.get((c.get("side"), c.get("possession_side")), "Unknown"),
                         "defense_team": c.get("defense_team"), "game_date": c.get("game_date"), "tagger": who,
                         "screen_family": fam, "screen_type": scr, "coverage": it.get("coverage"),
                         "points": c.get("points"), "result": c.get("result")})
    if not recs:
        return pd.DataFrame()
    d = pd.DataFrame(recs)
    d["_pts"] = pd.to_numeric(d["points"], errors="coerce")
    res = d["result"].astype(str)
    d["_fga"] = res.str.contains(r"Make|Miss", case=False).astype(int)
    d["_fgm"] = res.str.contains(r"Make", case=False).astype(int)
    d["_to"] = res.str.contains(r"Turnover", case=False).astype(int)
    rows = []
    for (side, persp, team, fam), g in d.groupby(["side", "perspective", "defense_team", "screen_family"], dropna=False):
        tagged = 0
        if pairs is not None and not pairs.empty and "screen_family" in pairs.columns:
            tagged = int(((pairs["side"] == side) & (pairs["perspective"] == persp) & (pairs["defense_team"] == team)
                          & (pairs["screen_family"] == fam)).sum())
        tot = max(tagged, len(g))
        for who, gw in g.groupby("tagger"):
            known = int(gw["_pts"].notna().sum())
            fga = int(gw["_fga"].sum())
            cov = gw["coverage"].dropna().astype(str).value_counts()
            rows.append({"side": side, "scouted_opponent": upcoming_opponent_short, "perspective": persp,
                         "defense_team": team, "tagger": who, "screen_family": fam, "helps": len(gw),
                         "games": gw["game_date"].nunique(), "team_screens": tot,
                         "share_pct": round(100 * len(gw) / tot) if tot else None,
                         "most_on": gw["screen_type"].value_counts().index[0],
                         "in_coverage": " · ".join(f"{k} ({n})" if n > 1 else k for k, n in cov.items()) or None,
                         "ppp_allowed": round(gw["_pts"].sum() / known, 2) if known else None,
                         "fg_pct_allowed": round(100 * gw["_fgm"].sum() / fga) if fga else None,
                         "turnovers": int(gw["_to"].sum())})
    return pd.DataFrame(rows).sort_values(["perspective", "defense_team", "screen_family", "helps"],
                                          ascending=[True, True, True, False]).reset_index(drop=True)


screen_defenders = _scv_by_defender(screen_coverage)
screen_taggers = _scv_taggers(play_calls[play_calls["side"] != "Other"] if "side" in play_calls.columns else play_calls,
                              screen_coverage)
_ar_src = play_calls
if not play_calls.empty and "possession_side" in play_calls.columns:
    _ar_src = play_calls[(play_calls["side"] != "Other")]
action_reads = _pl_reads(_ar_src)


# CONFIRMED CHANGE (requested: Motion in coordination with the play call -- recommendations 3 and 4). How each team runs
# its Motion (uww_motion_breakdown: one row per team x Motion family -- how often, PPP, its usual actions in order, who
# triggers it, who screens, how it ends) for the brief and the app; and the Motion plays a coach tagged with no action
# (uww_motion_needs_action) so they can be gone back to.
def _pl_motion_tables(pc):
    if pc is None or pc.empty or "play_call_family" not in pc.columns:
        return pd.DataFrame(), pd.DataFrame()
    m = pc[pc["play_call_family"].notna()].copy()
    if "possession_side" in m.columns:
        m = m[m["possession_side"].astype(str) != "Defense"]
    if m.empty:
        return pd.DataFrame(), pd.DataFrame()
    m["_pts"] = pd.to_numeric(m["points"], errors="coerce")

    def _who(v, role):
        try:
            ps = json.loads(v) if isinstance(v, str) and v.strip().startswith("[") else []
        except Exception:
            ps = []
        for p_ in ps:
            if isinstance(p_, dict) and str(p_.get("order")) in ("1", "1.0") and role in str(p_.get("role") or "").lower():
                nm_ = p_.get("offense")
                return nm_ if nm_ and "missing" not in str(nm_).lower() else None
        return None
    m["_trig"] = m["action_players"].map(lambda v: _who(v, "trigger")) if "action_players" in m.columns else None
    m["_scr"] = m["action_players"].map(lambda v: _who(v, "screener")) if "action_players" in m.columns else None
    top = lambda s_, k=2: " · ".join(f"{a} ({int(b)})" for a, b in s_.dropna().astype(str).value_counts().head(k).items())
    rows = []
    for (opp, side, team, fam), g in m.groupby(["scouted_opponent", "side", "offense_team", "play_call"], dropna=False):
        tot = int((m["offense_team"] == team).sum())
        known = g["_pts"].notna().sum()
        det = g["play_call_detail"].astype(str).str.split(": ", n=1).str[-1]
        rows.append({"scouted_opponent": opp, "side": side, "team": team, "motion_family": fam, "uses": len(g),
                     "share_pct": round(100 * len(g) / tot) if tot else None,
                     "ppp": round(g["_pts"].sum() / known, 2) if known else None,
                     "actions": top(det[~det.str.contains("no action|other", case=False)], 3),
                     "trigger": top(g["_trig"]), "screener": top(g["_scr"]),
                     "finish": top(g["synergy_play_type"]) if "synergy_play_type" in g.columns else None,
                     "games": g["game_date"].nunique()})
    br = pd.DataFrame(rows).sort_values(["scouted_opponent", "side", "team", "uses"], ascending=[True, True, True, False])
    na = m[m["play_call_family"] == "no action tagged"]
    keep = [c for c in ("scouted_opponent", "side", "offense_team", "game_date", "game_code", "clip_number", "period",
                        "time_remaining_seconds", "play_title", "synergy_string") if c in na.columns]
    return br.reset_index(drop=True), na[keep].sort_values(["game_date", "clip_number"]).reset_index(drop=True)


# CONFIRMED CHANGE (requested: the brief's "HOW <OPP> RUNS OFFENSE" opens with a table of every coach-tagged action and how
# often the team ran it). uww_action_frequency: per team on offense, the share of its coach-tagged possessions that include
# each action group (a possession can have several; misspellings like "Spilit" count), plus "No action tagged".
ACTION_GROUPS = globals().get("ACTION_GROUPS") or [
    ("Ball screen (any)", r"ball ?screen|drag|\bpc5\b|p&r|pnr"),
    ("DHO / handoff (incl. Zoom, Pistol, Give)", r"dho|zoom|pistol|hand ?off|\bgive\b"),
    ("Swing / ball reversal", r"swing|reversal"),
    ("Pinch post (throw / pass to the pinch)", r"pinch"),
    ("Down screen", r"down ?screen"),
    ("Isolation", r"\biso\b|isolation"),
    ("Post entry / throw to the 5", r"post entry|throw 5|pass 5|pass to 5|throw back 5|give 5|hi-lo"),
    ("Split action (incl. split scissors)", r"spi?l?i?t"),
    ("Over", r"\bover\b"),
    ("Cuts (backdoor, slot, shallow, flash)", r"cut|back ?door|flash"),
    ("Flare", r"flare|flair"),
    ("Stagger", r"stagger"),
    ("Cross / back screen", r"cross ?screen|back ?screen"),
    ("Scissors", r"scissors"),
    ("Pass to corner", r"corner"),
    ("Ghost", r"ghost"),
    ("Rifle", r"rifle"),
    ("Wide pin", r"wide ?pin"),
]


def _pl_action_frequency(pc):
    if pc is None or pc.empty or "offense_team" not in pc.columns:
        return pd.DataFrame()
    t = pc[pc["decode_quality"].astype(str) != "Untagged"] if "decode_quality" in pc.columns else pc
    if "possession_side" in t.columns:
        t = t[t["possession_side"].astype(str) != "Defense"]
    rows = []
    for (opp, side, team), g in t.groupby(["scouted_opponent", "side", "offense_team"], dropna=False):
        n = len(g)
        if not n:
            continue
        a = (g.get("play_actions", pd.Series("", index=g.index)).fillna("").astype(str) + " | "
             + g.get("primary_action", pd.Series("", index=g.index)).fillna("").astype(str)).str.lower()
        none = ~a.str.replace(r"[|\s]|nan", "", regex=True).astype(bool)
        rows.append({"scouted_opponent": opp, "side": side, "team": team, "action": "No action tagged",
                     "possessions": int(none.sum()), "pct": round(100 * none.sum() / n, 1), "tagged_possessions": n,
                     "games": g["game_date"].nunique(), "order": 0})
        for i, (lab, rx) in enumerate(ACTION_GROUPS, 1):
            m = a.str.contains(rx, regex=True)
            rows.append({"scouted_opponent": opp, "side": side, "team": team, "action": lab,
                         "possessions": int(m.sum()), "pct": round(100 * m.sum() / n, 1), "tagged_possessions": n,
                         "games": g["game_date"].nunique(), "order": i})
    return pd.DataFrame(rows)


action_frequency = _pl_action_frequency(play_calls)


# CONFIRMED CHANGE (requested: "the player roster [should] list offensive tendencies (ex. which of the actions is McNabb most
# aggressive or what types of cuts does this player do most frequently). Add other things that you think describes the
# player on offense"). uww_player_tendencies: per team and player, up to 6 plain-language lines built from the Synergy play
# strings of every clip (how he's used, ball screens, drives, cuts, post-ups, spot-ups, transition, who he creates for) and
# the coaches' Film Tagging (the actions he finishes most, his role in them). The brief's roster shows them under Offense.
_TD_PLAYER_RX = re.compile(r"^#?(\d{1,2})\s+(.+)$")
_TD_TYPES = {"P&R Ball Handler": "ball screen (handler)", "Spot-Up": "spot-up", "Transition": "transition",
             "Post-Up": "post-up", "Offensive Rebound": "putback", "Hand Off": "handoff", "ISO": "isolation",
             "Off Screen": "off a screen", "Cut": "cut", "P&R Roll Man": "roll / pop man"}


def _td_parse(s):
    """'4 Michael McNabb > P&R Ball Handler > ... > Ball Delivered > 10 Cai Joseph > Spot-Up > ...' ->
    [(name, play type, [details])] in order (the last one finished the possession)."""
    out = []
    for seg in [x.strip() for x in str(s or "").split(">")]:
        m = _TD_PLAYER_RX.match(seg)
        if m and not re.match(r"^\d+\s*(pts|pt)\b", seg, re.I):
            out.append([m.group(2).strip(), None, []])
        elif out:
            if out[-1][1] is None:
                out[-1][1] = seg
            else:
                out[-1][2].append(seg)
    return out


def _pl_player_tendencies(pc):
    if pc is None or pc.empty or "synergy_string" not in pc.columns:
        return pd.DataFrame()
    pc = pc[pc["offense_team"].notna()]
    if "possession_side" in pc.columns:
        pc = pc[pc["possession_side"].astype(str) != "Defense"]
    grp = ACTION_GROUPS if "ACTION_GROUPS" in globals() else []
    rows = []
    for (opp, side, team), g in pc.groupby(["scouted_opponent", "side", "offense_team"], dropna=False):
        P = {}
        for _, r in g.iterrows():
            seq = _td_parse(r.get("synergy_string"))
            if not seq:
                continue
            pts = pd.to_numeric(r.get("points"), errors="coerce")
            acts = (str(r.get("play_actions") or "") + " | " + str(r.get("primary_action") or "")).lower()
            for i, (nm, pt, det) in enumerate(seq):
                d = P.setdefault(nm, {"use": 0, "types": {}, "pts": {}, "det": [], "pass_from": {}, "acts": {}, "act_pts": {},
                                      "trig": {}, "scr": {}, "did": {}})
                fin = i == len(seq) - 1
                # CONFIRMED BUG (fixed 12/4; requested: "a post player's passing out of the double counts too ... anything similar
                # for non-post players"): every play he MADE -- his own shot or a pass out of it -- with its points, so a post-up
                # or a ball screen he passed out of is part of his post-up / ball-screen numbers instead of only a count.
                if pt not in ("Non Possession", "No Play Type", None):
                    d.setdefault("made", []).append((pt, det, float(pts) if pd.notna(pts) else None, not fin))
                if fin:
                    if pt in ("Non Possession", "No Play Type", None):
                        continue
                    d["use"] += 1
                    d["types"][pt] = d["types"].get(pt, 0) + 1
                    if pd.notna(pts):
                        d["pts"].setdefault(pt, []).append(float(pts))
                    d["det"].append((pt, det))
                    for lab, rx in grp:
                        if re.search(rx, acts):
                            d["acts"][lab] = d["acts"].get(lab, 0) + 1
                            if pd.notna(pts):
                                d["act_pts"].setdefault(lab, []).append(float(pts))
                elif pt:
                    d["pass_from"][pt] = d["pass_from"].get(pt, 0) + 1     # he made the play and passed out of it
            try:
                for p_ in json.loads(r.get("action_players")) if str(r.get("action_players") or "").startswith("[") else []:
                    nm = str(p_.get("offense") or "").strip()
                    if not nm or "missing" in nm.lower():
                        continue
                    d = P.setdefault(nm, {"use": 0, "types": {}, "pts": {}, "det": [], "pass_from": {}, "acts": {},
                                          "act_pts": {}, "trig": {}, "scr": {}, "did": {}})
                    a = str(p_.get("action") or "").strip().title() or "Action"
                    role = "scr" if "screen" in str(p_.get("role") or "").lower() else "trig"
                    d[role][a] = d[role].get(a, 0) + 1
                    if p_.get("offense_did"):
                        k = (role, str(p_["offense_did"]).strip().lower())
                        d["did"][k] = d["did"].get(k, 0) + 1
            except Exception:
                pass
        # CONFIRMED BUG (fixed; "Richie" and "Richie Warren", "Rashad Rodgers" and "Rashad Rogers" were counted as two
        # players): a name typed in Film Tagging is matched to the player Synergy names on this team -- same name, else the
        # one player with that first or last name, else a spelling within one or two letters -- and their counts merged.
        import difflib as _dl
        _nk = lambda x: re.sub(r"[^a-z ]", "", str(x).lower()).split()  # noqa: E731
        _canon = [nm for nm, d in P.items() if d["use"] or d["pass_from"]]

        def _match(nm):
            t = _nk(nm)
            if not t:
                return None
            for c in _canon:
                if _nk(c) == t:
                    return c
            if len(t) == 1:
                hits = [c for c in _canon if t[0] in _nk(c)]
                return hits[0] if len(hits) == 1 else None
            close = _dl.get_close_matches(" ".join(t), [" ".join(_nk(c)) for c in _canon], n=1, cutoff=0.85)
            if close:
                return next(c for c in _canon if " ".join(_nk(c)) == close[0])
            hits = [c for c in _canon if _nk(c)[-1:] == t[-1:]]
            return hits[0] if len(hits) == 1 else None
        for nm in [x for x in list(P) if x not in _canon]:
            tgt = _match(nm)
            if not tgt:
                continue
            src, dst = P.pop(nm), P[tgt]
            for k in ("trig", "scr", "did", "acts", "pass_from", "types"):
                for kk, vv in src[k].items():
                    dst[k][kk] = dst[k].get(kk, 0) + vv
            for k in ("pts", "act_pts"):
                for kk, vv in src[k].items():
                    dst[k].setdefault(kk, []).extend(vv)
            dst["det"] += src["det"]
            dst.setdefault("made", []).extend(src.get("made", []))
            dst["use"] += src["use"]
        _MIN = int(globals().get("TENDENCY_MIN_PLAYS", 3))     # (requested: a line needs 3+ plays)
        for nm, d in P.items():
            lines = []
            n = d["use"]
            ppp = lambda k: (sum(d["pts"].get(k, [])) / len(d["pts"][k])) if d["pts"].get(k) else None  # noqa: E731
            if n >= 3:
                top = sorted(d["types"].items(), key=lambda x: -x[1])[:3]
                lines.append("Used most: " + ", ".join(
                    f"{_TD_TYPES.get(k, k.lower())} {round(100 * v / n)}%" + (f" ({ppp(k):.2f} PPP)" if len(d["pts"].get(k, [])) >= 3 else "")
                    for k, v in top) + f" -- {n} possessions finished")
            # (ball movement isn't an action he attacks out of)
            ag = sorted([(k, v) for k, v in d["acts"].items() if not re.search(r"swing|corner|no action", k, re.I)],
                        key=lambda x: -x[1])
            ag = [(k, v) for k, v in ag if v >= _MIN][:2]
            if ag:
                lines.append("Most aggressive out of: " + " · ".join(
                    f"{k.split(' (')[0].lower()} ({v}" + (f", {sum(d['act_pts'][k]) / len(d['act_pts'][k]):.2f} PPP"
                                                       if len(d["act_pts"].get(k, [])) >= 3 else "") + ")" for k, v in ag))
            det = d["det"]
            pr = [x for t, x in det if t == "P&R Ball Handler"]
            if len(pr) >= 3:
                side_ = sum(1 for x in pr if any(s in ("Left P&R", "Right P&R") for s in x))
                rim = sum(1 for x in pr if "To Basket" in x)
                lines.append(f"Ball screens: side {side_} / high {len(pr) - side_}; gets to the rim on {rim} of {len(pr)}"
                             + (f"; rejects / goes away from the pick {sum(1 for x in pr if 'Go Away from Pick' in x)}"
                                if any("Go Away from Pick" in x for x in pr) else ""))
            dl = sum(1 for _t, x in det if "Drives Left" in x)
            dr = sum(1 for _t, x in det if "Drives Right" in x)
            if dl + dr >= 3:
                _hi = max(dl, dr)
                lines.append(f"Drives {'right' if dr >= dl else 'left'}: {_hi} of {dl + dr} drives ({round(100 * _hi / (dl + dr))}%)"
                             if _hi / (dl + dr) >= 0.6 else f"Drives both ways: right {dr}, left {dl}")
            cuts = [x[0] for t, x in det if t == "Cut" and x]
            if len(cuts) >= _MIN:
                cc = pd.Series(cuts).value_counts()
                lines.append("Cuts: " + ", ".join(f"{k.lower()} cut {v}" if k.lower() in ("basket", "flash") else f"{k.lower()} {v}"
                                                  for k, v in cc.items()))
            made = d.get("made", [])
            po_all = [(x, p, pas) for t, x, p, pas in made if t == "Post-Up"]     # (12/4) his post-ups, passes out included
            po = [x for x, _p, _pas in po_all]
            if len(po) >= 3:
                blk = pd.Series([y for x in po for y in x if "Block" in y or y in ("Flash Middle",)]).value_counts()
                sh = pd.Series([y for x in po for y in x if "Shoulder" in y or y == "Face-up"]).value_counts()
                _shp = []
                for _lb in ("Left Shoulder", "Right Shoulder", "Face-up"):
                    _g = [(p, pas) for x, p, pas in po_all if _lb in x]
                    if len(_g) >= 2:
                        _np = sum(1 for _p, pas in _g if pas)
                        _shp.append(f"{_lb.lower()} {len(_g)} ({sum(p for p, _ in _g if p is not None) / len(_g):.2f} PPP"
                                    + (f", passed out {_np}" if _np else "") + ")")
                lines.append(f"Post-ups: {len(po)}" + (f", mostly {blk.index[0].lower()}" if len(blk) else "")
                             + ((": " + ", ".join(_shp)) if _shp else
                                (f", {sh.index[0].lower()}" + (" turn" if "Shoulder" in sh.index[0] else "") if len(sh) else "")))
            su = [x for t, x in det if t == "Spot-Up"]
            if len(su) >= 3:
                cs = sum(1 for x in su if "No Dribble Jumper" in x)
                three = sum(1 for x in su if "Long/3pt" in x)
                # CONFIRMED BUG (fixed 12/15, the Cal Lutheran brief: Collins "Spot-ups: catch-and-shoot 12 of 16 (14 from 3)" read
                # as 12 makes in 16 tries, next to "Misses threes on the catch (3 of 12)"). These are counts of HOW he got his
                # spot-ups, not makes, and the line now says so.
                lines.append(f"Spot-ups: {len(su)} -- catch-and-shoot on {cs}, attacks the closeout on {len(su) - cs}"
                             + (f"; {three} of the {len(su)} were threes" if three else ""))
            tr = [x[0] for t, x in det if t == "Transition" and x]
            if len(tr) >= 3:
                tc = pd.Series(tr).value_counts().head(2)
                lines.append("Transition: " + ", ".join(f"{k.lower()} {v}" for k, v in tc.items()))
            pf = sum(d["pass_from"].values())
            _cr = []
            for k0, c0 in sorted(d["pass_from"].items(), key=lambda x: -x[1]):
                _own = [p for t, _x, p, pas in made if t == k0 and not pas and p is not None]
                _pas = [p for t, _x, p, pas in made if t == k0 and pas and p is not None]
                if len(_pas) >= _MIN:
                    _cr.append(f"{_TD_TYPES.get(k0, k0.lower())} {len(_own) + len(_pas)} -- shoots it {len(_own)}"
                               + (f" ({sum(_own) / len(_own):.2f} PPP)" if len(_own) >= 2 else "")
                               + f", passes out {len(_pas)} ({sum(_pas) / len(_pas):.2f} PPP)")
            if _cr:
                lines.append("Makes plays out of: " + " · ".join(_cr[:2]))
            elif pf >= _MIN:
                k0 = max(d["pass_from"], key=d["pass_from"].get)
                lines.append(f"Creates: passed out of {_TD_TYPES.get(k0, k0.lower())} {d['pass_from'][k0]}x"
                             + (f" ({pf} plays made for others)" if pf > d["pass_from"][k0] else ""))
            if sum(d["scr"].values()) >= _MIN:
                a0 = max(d["scr"], key=d["scr"].get)
                dd = {k[1]: v for k, v in d["did"].items() if k[0] == "scr"}
                lines.append(f"Screener in {sum(d['scr'].values())} tagged action(s), most in {a0.lower()}"
                             + (" -- " + ", ".join(f"{k} {v}" for k, v in sorted(dd.items(), key=lambda x: -x[1])) if dd else ""))
            # the numbers behind the lines -- the brief's "Struggles against" read uses them (requested: "what type of
            # defender will the player struggle against")
            _sh = lambda k: round(d["types"].get(k, 0) / n, 3) if n else 0.0  # noqa: E731
            _su = [x for t, x in det if t == "Spot-Up"]
            _po = po
            _blk = pd.Series([y for x in _po for y in x if "Block" in y]).value_counts()
            _shd = pd.Series([y for x in _po for y in x if "Shoulder" in y]).value_counts()
            _ppp_pr = ppp("P&R Ball Handler")
            metrics = {"share_pr": _sh("P&R Ball Handler"), "share_spot": _sh("Spot-Up"), "share_trans": _sh("Transition"),
                       "share_post": _sh("Post-Up"), "share_iso": _sh("ISO"), "share_putback": _sh("Offensive Rebound"),
                       "share_cut": _sh("Cut"), "pr_n": len(pr), "pr_rim": sum(1 for x in pr if "To Basket" in x),
                       "pr_ppp": round(_ppp_pr, 2) if _ppp_pr is not None and len(d["pts"].get("P&R Ball Handler", [])) >= 3 else None,
                       "drives_left": dl, "drives_right": dr, "spot_n": len(_su),
                       "spot_cs": sum(1 for x in _su if "No Dribble Jumper" in x),
                       "post_n": len(_po), "post_block": _blk.index[0] if len(_blk) else None,
                       "post_shoulder": _shd.index[0] if len(_shd) else None,
                       "rim_finishes": sum(1 for _t, x in det if "To Basket" in x)}
            _mk = [x for x in lines if x.startswith("Makes plays out of")]
            if _mk:                                      # (12/4) second, so the 6-line cut never drops it
                lines = lines[:1] + _mk + [x for x in lines[1:] if x not in _mk]
            if lines:
                rows.append({"scouted_opponent": opp, "side": side, "team": team, "player": nm, "possessions": n,
                             "tendencies": " | ".join(lines[:6]), **metrics})
    return pd.DataFrame(rows)


player_tendencies = _pl_player_tendencies(play_calls)


# CONFIRMED CHANGE (requested: one table for "which actions are being run out of situations and formations" -- the
# brief's HOW <OPP> RUNS OFFENSE opens with it). uww_offense_breakdown: per scouted team on offense, a row per situation
# (Half court, Transition, Offensive rebound, BLOB, SLOB, ATO, Opener) and, under half court / BLOB / SLOB, a row per
# formation used 3+ times: possessions, PPP, its top play calls, the top actions out of it (count and PPP), the
# ball-screen coverages defenses showed, and OUR defense in the same situation / formation (our games' defensive
# possessions).
_OB_SIT_ORDER = ["Half court", "Transition", "Offensive rebound", "BLOB", "SLOB", "ATO", "Opener"]


def _pl_offense_breakdown(pc):
    if pc is None or pc.empty or "offense_team" not in pc.columns:
        return pd.DataFrame()
    t = pc[pc["decode_quality"].astype(str) != "Untagged"].copy() if "decode_quality" in pc.columns else pc.copy()
    t = t[uww_is_possession(t)]                     # (12/6) the shared possession rule -- the table's counts = the cards' / keys'
    t["_P"] = pd.to_numeric(t["points"], errors="coerce")
    t["_SIT"] = t["play_situation"].fillna("(none tagged)").astype(str).str.replace(r"\s*\(ATO\)$", "", regex=True)
    t["_FORM"] = t["play_formation"].fillna("").astype(str).str.strip().str.title().replace({"": "(none tagged)"})
    t["_ACTS"] = (t.get("play_actions", pd.Series("", index=t.index)).fillna("").astype(str) + " | "
                  + t.get("primary_action", pd.Series("", index=t.index)).fillna("").astype(str)).str.lower()
    t["_COV"] = (t.get("coverage_faced", pd.Series("", index=t.index)).fillna("").astype(str)
                 .map(lambda v: _pl_answer_alias("ball_screen_coverage", v.split(" | ")[0]) or "") if "coverage_faced" in t.columns else "")
    # CONFIRMED CHANGE (requested: "Make the green side match"): our own ball-screen coverage on the same
    # situation / formation (coverage_played on our defensive possessions), with PPP allowed in each.
    t["_OCOV"] = (t["coverage_played"].fillna("").astype(str)
                  .map(lambda v: _pl_answer_alias("ball_screen_coverage", v.split(" | ")[0]) or "")
                  if "coverage_played" in t.columns else "")
    off = t[t["possession_side"].astype(str) != "Defense"] if "possession_side" in t.columns else t
    ours = t[(t["side"] == "UWW") & (t["possession_side"].astype(str) == "Defense")] if "possession_side" in t.columns else t.iloc[0:0]
    _lab = lambda l: re.sub(r"\s*\(.*\)$", "", l)  # noqa: E731
    ppp = lambda g: (g["_P"].sum() / g["_P"].notna().sum()) if g["_P"].notna().sum() else None  # noqa: E731

    def _acts(g):
        res = []
        for lab, rx in ACTION_GROUPS:
            x = g[g["_ACTS"].str.contains(rx, regex=True)]
            if len(x):
                res.append((len(x), _lab(lab), ppp(x)))
        res.sort(key=lambda z: -z[0])
        # CONFIRMED BUG (fixed; "the straight cut and ghost actions" missing from Motion's row): only the top 3 were listed
        return " · ".join(f"{l} {n}" + (f" ({p:.2f})" if p is not None else "") for n, l, p in res) \
            or "no action tagged"

    class _PCStr(str):
        counts = ""

    def _calls(g):
        # CONFIRMED CHANGE (requested: "add each play call's PPP the same way actions show it" and no 3-play minimum)
        pc = g["play_call"].astype(str)
        vc = g["play_call"].dropna().astype(str).value_counts().head(2)
        out = []
        for a, b in vc.items():
            p = ppp(g[pc == a])
            # CONFIRMED CHANGE (requested: drop the count -- "BLOB Set 5" read like a play name; Poss already has it)
            out.append(f"{a}" + (f" ({p:.2f})" if p is not None else ""))
        res = _PCStr(" · ".join(out))
        res.counts = ";".join(f"{a}={b}" for a, b in vc.items())   # play_calls_n (counts per play call, for the brief's flags)
        return res

    def _cov(g):
        vc = g.loc[g["_COV"].astype(str).str.strip() != "", "_COV"].value_counts().head(2)
        return " · ".join(f"{a} {b}" for a, b in vc.items())
    def _ocov(g):
        x = g[g["_OCOV"].astype(str).str.strip() != ""]
        res = sorted(((len(c), a, ppp(c)) for a, c in x.groupby("_OCOV")), key=lambda z: -z[0])[:3]
        return " · ".join(f"{a} {n}" + (f" ({p:.2f})" if p is not None else "") for n, a, p in res)
    # CONFIRMED CHANGE (requested: "if we ran something different it should just be on a different line within the
    # same situation/formation row"): one "coverage" line per ball-screen coverage under each situation / formation --
    # their possessions where defenses played it, and our own possessions where WE played it, side by side.
    def _cov_group(v):
        """CONFIRMED CHANGE (requested: "Under and under should be the same thing. All of the Hedges should be grouped
        together along with things that are similar like Show and Get Back"): coverage families for the brief table."""
        x = str(v).strip().lower()
        if not x:
            return ""
        if "hedge" in x or "hegde" in x or "show" in x or "blitz" in x or "trap" in x:
            return "Hedge / Show"
        if "switch" in x:
            return "Switch"
        if "drop" in x or "sag" in x:
            return "Drop"
        if "under" in x:
            return "Under"
        if "top lock" in x or "ice" in x or "push" in x:
            return "Top Lock / Ice"
        if "over" in x or "chase" in x:
            return "Over"
        return str(v).strip()[:1].upper() + str(v).strip()[1:]

    def _cov_split(g):
        """CONFIRMED CHANGE (requested: "separate the Coverages into Ball Screen and Off-Ball Screen Coverages"): one row
        per (possession, kind, coverage family) from coverage_detail ("Ball Screen: Switch (def #32) | Down Screen: Top
        Lock"). Ball Screen and DHO = ball screen; every other screen type = off-ball. Falls back to the plain coverage
        column as ball screen when a possession has no coverage_detail."""
        recs = []
        det = g["coverage_detail"] if "coverage_detail" in g.columns else pd.Series("", index=g.index)
        for i, d, fb in zip(g.index, det.fillna("").astype(str), g["_COV"].astype(str)):
            parts = [x.strip() for x in d.split(" | ") if x.strip()]
            if not parts and fb.strip():
                parts = ["Ball Screen: " + fb]
            seen = set()
            for x in parts:
                typ, _, cov = x.partition(":") if ":" in x else ("Ball Screen", "", x)
                cov = re.sub(r"\s*\(def[^)]*\)", "", cov).strip()
                fam = _cov_group(cov.split(" / ")[0] if "hedge" in cov.lower() and "/" in cov else cov)
                if not fam:
                    continue
                kind = "Ball screen" if re.search(r"ball\s*screen|dho|handoff", typ, re.I) else "Off-ball screen"
                if (kind, fam) not in seen:
                    seen.add((kind, fam))
                    recs.append((i, kind, fam))
        r = pd.DataFrame(recs, columns=["_i", "kind", "fam"])
        if r.empty:
            return r.assign(_P=pd.Series(dtype=float))
        return r.assign(_P=g.loc[r["_i"], "_P"].values)

    def _cov_rows(g, u, base, k):
        out = []
        cg, cu = _cov_split(g), _cov_split(u.assign(_COV=u["_OCOV"]))
        for kind in ("Ball screen", "Off-ball screen"):
            kg, ku = cg[cg["kind"] == kind], cu[cu["kind"] == kind]
            names = set(kg["fam"]) | set(ku["fam"])
            for c in sorted(names, key=lambda c: (-(kg["fam"] == c).sum(), -(ku["fam"] == c).sum(), c)):
                a, bb = kg[kg["fam"] == c], ku[ku["fam"] == c]
                k += 1
                out.append({**base, "order": k, "level": "coverage", "cov_kind": kind, "label": c, "possessions": len(a),
                            "share_pct": None, "ppp": round(ppp(a), 2) if len(a) and ppp(a) is not None else None,
                            # CONFIRMED CHANGE (requested: fold "What they called" into the coverage lines):
                            "play_calls": _calls(g.loc[a["_i"].unique()].assign(
                                play_call=lambda d: d["play_call"].where(~d["play_call"].astype(str).str.contains(
                                    "unspecified", case=False, na=False)))),
                            "actions": "", "coverage": c, "our_possessions": len(bb),
                            "our_ppp_allowed": round(ppp(bb), 2) if len(bb) and ppp(bb) is not None else None})
        # CONFIRMED CHANGE (requested: a "No coverage tagged" line so every possession is accounted for): their / our
        # possessions in this situation / formation with no ball-screen or off-ball coverage tagged at all.
        ng = g[~g.index.isin(set(cg["_i"]) if len(cg) else set())]
        nu = u[~u.index.isin(set(cu["_i"]) if len(cu) else set())]
        if len(ng) or len(nu):
            k += 1
            out.append({**base, "order": k, "level": "coverage", "cov_kind": "None", "label": "No coverage tagged",
                        "possessions": len(ng), "share_pct": None,
                        "ppp": round(ppp(ng), 2) if len(ng) and ppp(ng) is not None else None,
                        "play_calls": _calls(ng.assign(play_call=ng["play_call"].where(~ng["play_call"].astype(str).str.contains(
                            "unspecified", case=False, na=False)))) if len(ng) else "",
                        "actions": "", "coverage": "", "our_possessions": len(nu),
                        "our_ppp_allowed": round(ppp(nu), 2) if len(nu) and ppp(nu) is not None else None})
        return out, k
    # CONFIRMED CHANGE (requested: "All of the offensive tables within briefs needs to also include the 5 person lineup that
    # runs it most and any players that are best at scoring off of it"). On every situation / formation / play-call row:
    # top_lineup = the five on the floor most often (last names, its possessions and PPP); top_scorers = the players who
    # score most on it (the Synergy-named finisher on possessions that scored: points, and on how many possessions).
    _last = lambda nm: uww_surname(str(nm)) if str(nm).strip() else ""  # noqa: E731
    _short_last = lambda nm: uww_surname(nm)  # noqa: E731   (12/6: keeps "St." and "Jr.")

    def _top_lineup(g):
        if "offense_lineup" not in g.columns:
            return ""
        lu = g["offense_lineup"].dropna().astype(str)
        lu = lu[lu.str.count(",") >= 4]
        if lu.empty:
            return ""
        key = lu.map(lambda v: ", ".join(sorted(x.strip() for x in _trk_five(v)) if "_trk_five" in globals()
                                         else sorted(x.strip() for x in v.split(","))))
        top = key.value_counts()
        five, n = top.index[0], int(top.iloc[0])
        p_ = ppp(g.loc[key[key == five].index])
        return (", ".join(_short_last(x) for x in five.split(", ")) + f" ({n} poss"
                + (f", {p_:.2f}" if p_ is not None else "") + ")")

    def _top_scorers(g):
        if "player" not in g.columns:
            return ""
        x = g[(g["_P"] > 0) & g["player"].notna() & ~g["player"].astype(str).str.strip().str.lower().isin(["", "nan", "none"])]
        if x.empty:
            return ""
        agg = x.groupby(x["player"].astype(str).str.strip())["_P"].agg(["sum", "count"]).sort_values(["sum", "count"], ascending=False)
        return " · ".join(f"{_short_last(nm)} {int(r_['sum'])} pts ({int(r_['count'])})" for nm, r_ in agg.head(3).iterrows())

    # CONFIRMED CHANGE (requested: "Right above the table, I want you to summarize the table into a few bullet points that
    # explains what play calls and actions they run most out of each formation. I would include what they did the most and
    # what things they were most successful in doing. Include which lineup or players we need to be aware of, what defense
    # their opponents were doing and also if we should do something the same or different."). uww_offense_summary: a few
    # bullets per team (perspective as in the table), worked out here from the same possessions.
    _SMIN = int(globals().get("OB_SUMMARY_MIN_POSS", 2))      # a play call / coverage needs this many possessions to rate

    def _summary(g, opp, side, team):
        out = []
        name = "we" if side == "UWW" else str(team)
        hc = g[g["_SIT"] == "Half court"]
        hc = hc if len(hc) else g
        tp = ppp(g)
        _pc_ok = lambda x: x["play_call"].notna() & ~x["play_call"].astype(str).str.contains("unspecified", case=False, na=False) \
            & (x["play_call"].astype(str).str.strip() != "")  # noqa: E731
        add = lambda kind, text: out.append({"scouted_opponent": opp, "perspective": side, "team": team, "order": len(out) + 1,  # noqa: E731
                                             "kind": kind, "text": text})
        # 1. by formation (the three most used in the half court). CONFIRMED CHANGE (requested: written as sentences --
        # "When they are running I Form, be aware that they run Ripon Motion #1 the most (45%, 0.78 PPP). Opponents struggled
        # to stop Ripon Motion #1 with Switch 2 ball coverage (1.50 PPP). They were most successful running RIPON MOTION #3
        # (10%, 1.00 PPP).") -- % = share of that formation's possessions.
        _us_ = side == "UWW"

        def _block(gf, lab, kind, intro=None):
            pcs = gf[_pc_ok(gf)]
            vc = pcs["play_call"].astype(str).value_counts()
            pct = lambda n_: round(100 * n_ / max(len(gf), 1))  # noqa: E731
            if not len(vc):
                add(kind, (intro + ", no play call has been tagged yet.") if intro else
                    ((f"When we run {lab}" if _us_ else f"When they are running {lab}")
                     + f" ({len(gf)} possessions" + (f", {ppp(gf):.2f} PPP" if ppp(gf) is not None else "")
                     + "), no play call has been tagged yet."))
                return
            top_n = vc.index[0]
            gt = pcs[pcs["play_call"].astype(str) == top_n]
            pt = ppp(gt)
            txt = (((intro + f", {'we' if _us_ else 'they'} run {top_n} the most") if intro else
                    (f"When we run {lab}, we run {top_n} the most" if _us_ else
                     f"When they are running {lab}, be aware that they run {top_n} the most"))
                   + f" ({pct(len(gt))}%" + (f", {pt:.2f} PPP" if pt is not None else "") + ").")
            # the ball-screen coverage that did best / worst against that play call
            cgt = _cov_split(gt)
            cgt = cgt[cgt["kind"] == "Ball screen"] if len(cgt) else cgt
            covs = [(f_, len(x), ppp(x)) for f_, x in cgt.groupby("fam")] if len(cgt) else []
            covs = [z for z in covs if z[2] is not None]
            if covs:
                hi = max(covs, key=lambda z: (z[2], z[1]))
                lo = min(covs, key=lambda z: (z[2], -z[1]))
                # CONFIRMED CHANGE (requested wording: "Opponents struggled to stop it with ball-screen coverage of Switch
                # (2x, 1.50 PPP) but Drop slowed it down best (1x, 0.00 PPP).") -- one sentence
                _struggle = tp is not None and hi[2] > tp
                _slow = lo[0] != hi[0] or (tp is not None and lo[2] <= tp)
                if _struggle and _slow and lo[0] != hi[0]:
                    txt += (f" Opponents struggled to stop it with ball-screen coverage of {hi[0]} ({hi[1]}x, {hi[2]:.2f} PPP)"
                            f" but {lo[0]} slowed it down best ({lo[1]}x, {lo[2]:.2f} PPP).")
                elif _struggle:
                    txt += f" Opponents struggled to stop it with ball-screen coverage of {hi[0]} ({hi[1]}x, {hi[2]:.2f} PPP)."
                elif _slow:
                    txt += f" Ball-screen coverage of {lo[0]} slowed it down best ({lo[1]}x, {lo[2]:.2f} PPP)."
            best = None
            for pcn, gp in pcs.groupby(pcs["play_call"].astype(str)):
                pp_ = ppp(gp)
                if len(gp) >= _SMIN and pp_ is not None and (best is None or pp_ > best[1]):
                    best = (pcn, pp_, len(gp))
            if best and best[0] != top_n:
                txt += (f" {'We were' if _us_ else 'They were'} most successful running {best[0]} "
                        f"({pct(best[2])}%, {best[1]:.2f} PPP).")
            elif best:
                txt += f" It's also {'our' if _us_ else 'their'} most successful play call out of {lab}."
            add(kind, txt)

        for fm, gf in sorted(hc.groupby("_FORM"), key=lambda x: -len(x[1]))[:3]:
            _block(gf, "no formation" if fm == "(none tagged)" else fm, "formation")
        # CONFIRMED CHANGE (requested: "Also include one bullet point each for SLOB and BLOB formations")
        for _ob in ("BLOB", "SLOB"):
            go = g[g["_SIT"].astype(str).str.upper() == _ob]
            if len(go):
                _block(go, _ob, "oob", intro=(f"On {_ob} ({len(go)} possessions"
                                              + (f", {ppp(go):.2f} PPP" if ppp(go) is not None else "") + ")"))
        # 2. most successful (play calls and actions, SMIN+ possessions, above the team's average)
        good = []
        for pcn, gp in g[_pc_ok(g)].groupby(g.loc[_pc_ok(g), "play_call"].astype(str)):
            pp_ = ppp(gp)
            if len(gp) >= _SMIN and pp_ is not None and (tp is None or pp_ > tp):
                good.append((pp_, len(gp), pcn))
        acts_good = []
        for lab_a, rx in ACTION_GROUPS:
            x = g[g["_ACTS"].str.contains(rx, regex=True)]
            pp_ = ppp(x)
            if len(x) >= _SMIN and pp_ is not None and (tp is None or pp_ > tp):
                acts_good.append((pp_, len(x), _lab(lab_a)))
        # CONFIRMED CHANGE (requested: "Split the Most successful line into 2 ... one explaining the most successful play
        # calls overall and the most successful actions")
        _avg = f" (team average {tp:.2f} PPP)." if tp is not None else "."
        if good:
            add("success", ("Most successful play calls overall: " if side != "UWW" else "Our most successful play calls: ")
                + " · ".join(f"{n_} ({c_}x, {p_:.2f} PPP)" for p_, c_, n_ in sorted(good, reverse=True)[:3]) + _avg)
        if acts_good:
            add("success_actions", ("Most successful actions: " if side != "UWW" else "Our most successful actions: ")
                + " · ".join(f"{n_} ({c_}x, {p_:.2f} PPP)" for p_, c_, n_ in sorted(acts_good, reverse=True)[:3]) + _avg)
        # 3. who to be aware of
        # (CONFIRMED CHANGE, requested: the "Be aware of" five goes into the TOP LINEUPS table now -- only the top scorers
        # are kept here, printed under that table)
        sc = _top_scorers(g)
        if sc:
            add("scorers", ("Top scorers on tagged plays: " if side != "UWW" else "Our top scorers on tagged plays: ") + sc + ".")
        # 4. the defense their opponents played, and 5. same or different
        cg = _cov_split(g)
        cg = cg[cg["kind"] == "Ball screen"] if len(cg) else cg
        if len(cg):
            fams = [(f_, len(x), ppp(x)) for f_, x in cg.groupby("fam")]
            fams = sorted(fams, key=lambda z: -z[1])
            add("defense", ("Their opponents' ball-screen defense: " if side != "UWW" else "Opponents' ball-screen defense against us: ")
                + " · ".join(f"{f_} {n_}x" + (f" ({p_:.2f} PPP)" if p_ is not None else "") for f_, n_, p_ in fams[:4]) + ".")
            rated = [z for z in fams if z[1] >= _SMIN and z[2] is not None]
            if len(rated) >= 1:
                lo, hi = min(rated, key=lambda z: z[2]), max(rated, key=lambda z: z[2])
                if side != "UWW":
                    txt = f"Do the same: {lo[0]} held them to {lo[2]:.2f} PPP ({lo[1]}x)"
                    if hi[0] != lo[0]:
                        txt += f"; do differently than {hi[0]} -- they scored {hi[2]:.2f} PPP against it ({hi[1]}x)"
                else:
                    txt = f"Expect {lo[0]} -- it held us to {lo[2]:.2f} PPP ({lo[1]}x)"
                    if hi[0] != lo[0]:
                        txt += f"; we scored best against {hi[0]} ({hi[2]:.2f} PPP, {hi[1]}x)"
                add("advice", txt + ".")
        return out

    rows = []
    # CONFIRMED CHANGE (requested: "the opposite of HOW CARROLL (WI) RUNS OFFENSE for how we run offense and how they
    # might defend it"): the same rows for OUR offense (perspective "UWW"); its comparison side is the opponent's own
    # DEFENSIVE possessions in their games (same situation / formation), and their coverage_played.
    theirs_def = (t[(t["side"] == "Opponent") & (t["possession_side"].astype(str) == "Defense")]
                  if "possession_side" in t.columns else t.iloc[0:0])
    # CONFIRMED BUG (fixed; "Shouldn't there still be a Ripon offensive table because we have some of the film tagged"):
    # the opponent's offense in OUR game against them (e.g. 2025-11-07 WWW@RIP, tagged by the coaches) sits on the UWW
    # side as our defensive possessions, so it never reached their table. Those possessions now count as theirs too.
    if "possession_side" in t.columns and "offense_team" in t.columns:
        _h2h = t[(t["side"] == "UWW") & (t["possession_side"].astype(str) == "Defense")
                 & (t["offense_team"].astype(str).str.strip() == t["scouted_opponent"].astype(str).str.strip())]
        if len(_h2h):
            off = pd.concat([off, _h2h.assign(side="Opponent")])
    for (opp, side, team), g in off.groupby(["scouted_opponent", "side", "offense_team"], dropna=False):
        if side not in ("Opponent", "UWW"):
            continue
        _r0 = len(rows)
        n_all = len(g)
        uo = (ours if side == "Opponent" else theirs_def)
        uo = uo[uo["scouted_opponent"] == opp]
        _persp = side
        try:
            _OB_SUMMARY.extend(_summary(g, opp, side, team))
        except Exception as _se:
            print(f"  (offense summary for {team} not written: {type(_se).__name__}: {_se})", flush=True)
        sits = [x for x in _OB_SIT_ORDER if (g["_SIT"] == x).any()] + \
               [x for x in g["_SIT"].value_counts().index if x not in _OB_SIT_ORDER]
        k = 0
        for sit in sits:
            gs = g[g["_SIT"] == sit]
            us = uo[uo["_SIT"] == sit]
            k += 1
            rows.append({"scouted_opponent": opp, "team": team, "perspective": _persp, "order": k, "level": "situation", "situation": sit,
                         "label": sit, "possessions": len(gs), "share_pct": round(100 * len(gs) / n_all),
                         "ppp": round(ppp(gs), 2) if ppp(gs) is not None else None, "play_calls": _calls(gs),
                         "actions": _acts(gs), "coverage": _cov(gs), "our_possessions": len(us), "our_coverage": _ocov(us),
                         "our_ppp_allowed": round(ppp(us), 2) if len(us) and ppp(us) is not None else None,
                         "top_lineup": _top_lineup(gs), "top_scorers": _top_scorers(gs)})
            # CONFIRMED CHANGE: coverage lines only under formation rows (not the situation total).
            if sit in ("Half court", "BLOB", "SLOB"):
                for fm, gf in sorted(gs.groupby("_FORM"), key=lambda x: -len(x[1])):
                    # CONFIRMED CHANGE (requested: remove the 3-play minimum -- a filter will come later)
                    # CONFIRMED CHANGE: no "our defense" comparison for an untagged formation (it pooled every
                    # possession we never tagged a formation on, which told a coach nothing).
                    uf = us[us["_FORM"] == fm] if fm != "(none tagged)" else us.iloc[0:0]
                    k += 1
                    rows.append({"scouted_opponent": opp, "team": team, "perspective": _persp, "order": k, "level": "formation", "situation": sit,
                                 "label": fm, "possessions": len(gf), "share_pct": round(100 * len(gf) / n_all),
                                 "ppp": round(ppp(gf), 2) if ppp(gf) is not None else None, "play_calls": _calls(gf),
                                 "actions": _acts(gf), "coverage": _cov(gf), "our_possessions": len(uf), "our_coverage": _ocov(uf),
                                 "our_ppp_allowed": round(ppp(uf), 2) if len(uf) and ppp(uf) is not None else None,
                         "top_lineup": _top_lineup(gf), "top_scorers": _top_scorers(gf)})
                    # CONFIRMED CHANGE (requested: "put the Play Call into the table similar to Situation and Formation
                    # so that it makes new rows for each of them. Everything that doesn't have a play call should say
                    # 'No Play Call'"): one row per play call under each formation (most run first, No Play Call
                    # last), with its coverage lines under it. Our defense isn't matched to THEIR play calls, so the
                    # green side stays on the situation / formation rows.
                    _pcn = gf["play_call"].astype(str).where(
                        gf["play_call"].notna() & ~gf["play_call"].astype(str).str.contains("unspecified", case=False, na=False)
                        & (gf["play_call"].astype(str).str.strip() != ""), "No Play Call")
                    _ord = [x for x in _pcn.value_counts().index if x != "No Play Call"] + \
                           (["No Play Call"] if (_pcn == "No Play Call").any() else [])
                    # CONFIRMED CHANGE (requested: '"No Play Call" for UWW should be called "Flow"')
                    if "whitewater" in str(team).lower():
                        _pcn = _pcn.replace("No Play Call", "Flow")
                        _ord = ["Flow" if x == "No Play Call" else x for x in _ord]
                        _ord = list(dict.fromkeys(_ord))
                    for _pn in _ord:
                        gp = gf[_pcn == _pn]
                        k += 1
                        _cnt = _PCStr(_pn)
                        _cnt.counts = f"{_pn}={len(gp)}"
                        rows.append({"scouted_opponent": opp, "team": team, "perspective": _persp, "order": k, "level": "play_call",
                                     "situation": sit, "formation": fm, "label": _pn, "possessions": len(gp),
                                     "share_pct": round(100 * len(gp) / n_all),
                                     "ppp": round(ppp(gp), 2) if ppp(gp) is not None else None, "play_calls": _cnt,
                                     "actions": _acts(gp), "coverage": _cov(gp), "our_possessions": 0,
                                     "our_ppp_allowed": None,
                         "top_lineup": _top_lineup(gp), "top_scorers": _top_scorers(gp)})
                        _cr, k = _cov_rows(gp, uf.iloc[0:0], {"scouted_opponent": opp, "team": team, "perspective": _persp, "situation": sit}, k)
                        rows += _cr
                        # CONFIRMED CHANGE (requested: an Action column with a row per action under each play call, and
                        # "the Runs It, Scores, Ball Screen and Off-Ball Screen coverages should not be on the 'All' rows, but on
                        # the rows below it"): one "action" row per action group run out of this play call, with ITS OWN
                        # possessions, PPP, five that runs it, scorers and coverages (cov_ball / cov_offball, "Over 1 (2.00) · ...").
                        _ares = []
                        for _alab, _arx in ACTION_GROUPS:
                            ga = gp[gp["_ACTS"].str.contains(_arx, regex=True)]
                            if len(ga):
                                _ares.append((len(ga), _lab(_alab), ga))
                        for _an, _al, ga in sorted(_ares, key=lambda z: -z[0]):
                            _cs = _cov_split(ga)
                            _cvt = {}
                            for _kind in ("Ball screen", "Off-ball screen"):
                                _kk = _cs[_cs["kind"] == _kind] if len(_cs) else _cs
                                _bits = []
                                for _f in (_kk["fam"].value_counts().index if len(_kk) else []):
                                    _a = _kk[_kk["fam"] == _f]
                                    _pp = ppp(_a)
                                    _bits.append(f"{_f} {len(_a)}" + (f" ({_pp:.2f})" if _pp is not None else ""))
                                _cvt[_kind] = _bits
                            _ng = ga[~ga.index.isin(set(_cs["_i"]) if len(_cs) else set())]
                            if len(_ng):
                                _pp = ppp(_ng)
                                _cvt["Ball screen"].append(f"No coverage tagged {len(_ng)}" + (f" ({_pp:.2f})" if _pp is not None else ""))
                            k += 1
                            rows.append({"scouted_opponent": opp, "team": team, "perspective": _persp, "order": k,
                                         "level": "action", "situation": sit, "formation": fm, "play_call": _pn,
                                         "label": _al, "possessions": _an, "share_pct": None,
                                         "ppp": round(ppp(ga), 2) if ppp(ga) is not None else None, "play_calls": "",
                                         "actions": "", "coverage": "", "our_possessions": 0, "our_ppp_allowed": None,
                                         "cov_ball": " · ".join(_cvt["Ball screen"]),
                                         "cov_offball": " · ".join(_cvt["Off-ball screen"]),
                                         "top_lineup": _top_lineup(ga), "top_scorers": _top_scorers(ga)})
    for r in rows:
        r.setdefault("perspective", "Opponent")
        r.setdefault("top_lineup", "")
        r.setdefault("top_scorers", "")
        r["play_calls_n"] = getattr(r.get("play_calls"), "counts", "")
        r["play_calls"] = str(r.get("play_calls") or "")
    return pd.DataFrame(rows)


_OB_SUMMARY = []
offense_breakdown = _pl_offense_breakdown(play_calls)
offense_summary = pd.DataFrame(_OB_SUMMARY, columns=["scouted_opponent", "perspective", "team", "order", "kind", "text"])
motion_breakdown, motion_needs_action = _pl_motion_tables(play_calls)
print(f"  Motion breakdown: {len(motion_breakdown)} team x family row(s); {len(motion_needs_action)} Motion play(s) tagged "
      "with no action (uww_motion_needs_action -- Analytics > Film Tagging lists them)", flush=True)
for _nm, _df in (("uww_screen_defenders", screen_defenders), ("uww_action_reads", action_reads),
                 ("uww_screen_taggers", screen_taggers),
                 ("uww_motion_breakdown", motion_breakdown), ("uww_motion_needs_action", motion_needs_action),
                 ("uww_action_frequency", action_frequency), ("uww_player_tendencies", player_tendencies),
                 ("uww_offense_breakdown", offense_breakdown), ("uww_offense_summary", offense_summary)):
    try:
        _df.to_csv(os.path.join(globals().get("APP_DATA_DIR") or OUTPUT_DIR, f"{_nm}.csv"), index=False)
    except Exception as _e:
        print(f"  ({_nm} not written: {_e})")
print(f"  screen defense by defender: {len(screen_defenders)} row(s) (defenders with {SCREEN_DEFENDER_MIN}+ tagged screens); "
      f"action reads: {len(action_reads)} row(s) from Film Tagging's Actions / Players"
      + (f" -- {action_reads['team'].nunique()} team(s), {int((action_reads['side_of_ball'] == 'Defense').sum())} defender "
         f"reaction row(s)" if len(action_reads) else "")
      + (f"; screen help (Tagger): {int(screen_taggers['helps'].sum())} help(s) by {screen_taggers['tagger'].nunique()} "
         f"defender(s)" if len(screen_taggers) else ""), flush=True)


# One lineup -> grouping map, exported so the game-plan cell aggregates MINUTES on exactly this rule rather
# than classifying lineups a second time (which is how minutes and tagged clips once landed on different
# groupings). Every five-man unit either side has on film, whether or not any clip matched it.
_lg_rows = []
for _lg_df, _lg_side, _lg_team, _lg_bigs, _lg_col in (
        (pbp_events, "UWW", _PL_UWW, _pg_uww_bigs, "uww_lineup"),
        (globals().get("upcoming_lineup_season"), "Opponent", upcoming_opponent_short, _pg_opp_bigs, "lineup")):
    if _lg_df is None or getattr(_lg_df, "empty", True) or _lg_col not in getattr(_lg_df, "columns", []):
        continue
    for _lu in _lg_df[_lg_col].dropna().astype(str).unique():
        _lg_rows.append({"side": _lg_side, "team": _lg_team, "lineup": _lu,
                         "grouping": _pg_grouping_label(_lu, _lg_bigs),
                         "shape": _pg_shape_label(_lu), "scouted_opponent": upcoming_opponent_short})
lineup_grouping = pd.DataFrame(_lg_rows, columns=["side", "team", "lineup", "grouping", "shape",
                                                  "scouted_opponent"])

# ---- Feed UWW's clips into coach_notes, which the app's existing play-call analytics already read -------
if _pl_uww is not None and not _pl_uww.empty:
    _pl_cn = _pl_uww[_pl_uww["play_call"].notna()].copy()
    _pl_cn["coach_note"] = None
    _pl_cn["clip_side"] = "Offense"
    _pl_cn["team"] = _PL_UWW
    _cn_extra = ["game_date", "points", "play_series", "play_title", "play_actions", "play_location", "play_situation"]
    for _c in _cn_extra:
        if _c not in coach_notes.columns:
            coach_notes[_c] = None
    _pl_cn = _pl_cn[[c for c in coach_notes.columns if c in _pl_cn.columns]]
    # The old season play log is retired, so any previous play_call-only rows are superseded by this file.
    _old_log_rows = coach_notes["play_call"].notna() & coach_notes["coach_note"].isna()
    coach_notes = pd.concat([coach_notes[~_old_log_rows], _pl_cn], ignore_index=True)

# ---- Report ---------------------------------------------------------------------------------------------
for _label, _f in (("UWW games", _pl_uww), ("upcoming-opponent games", _pl_opp)):
    if _f is None or _f.empty:
        continue
    _q = _f["decode_quality"].value_counts().to_dict()
    _m = int(_f["event_index"].notna().sum())
    print(f"{_label}: {len(_f)} clip(s) across {_f['game_date'].nunique()} game(s); decoded {_q}; "
          f"matched to play-by-play {_m}/{len(_f)} "
          f"({_f['matched_by'].value_counts().to_dict()}).")
    _unm = _f[_f["event_index"].isna()]
    if not _unm.empty:
        print("  First unmatched clips (date, period, clock, player, result):")
        _show(_unm[["game_date", "period", "Clock", "player", "result"]], rows=6)
    _top = _f[_f["decode_quality"] != "Needs review"]["play_call"].value_counts().head(6)
    print(f"  Most-called: {_top.to_dict()}")
    _sc_cov = _f["shot_clock_used"].notna().sum()
    if _sc_cov:
        print(f"  Shot clock estimated for {_sc_cov}/{len(_f)} clip(s) (needs a matched pbp event).")
    _def_cov = _f["defense_type"].notna().sum()
    if _def_cov:
        print(f"  Defense tagged on {_def_cov}/{len(_f)} clip(s): "
              f"{_f['defense_type'].value_counts().to_dict()}; "
              f"press on {int(_f['defense_press'].sum())}, coverage called on "
              f"{int((_f['defense_coverage'].astype(str).str.len() > 0).sum())}.")
        # WHICH SIDE those tags landed on decides what every defense table downstream can say. A file
        # where every tag sits on an offensive possession can describe what this team FACED but can say
        # nothing about the defense they PLAY -- which is the difference between opp_defense filling in
        # and staying sample.
        if "possession_side" in _f.columns:
            _off_n = int((_f["possession_side"] == "Offense").sum())
            _def_n = int((_f["possession_side"] == "Defense").sum())
            _faced = int(_f["defense_faced"].notna().sum()) if "defense_faced" in _f.columns else 0
            _played = int(_f["defense_played"].notna().sum()) if "defense_played" in _f.columns else 0
            print(f"    Possessions: {_off_n} offensive, {_def_n} defensive "
                  f"-> {_faced} defense-faced tag(s), {_played} defense-played tag(s).")
            if _played == 0 and _faced:
                print("    NOTE: no defensive possessions in this file, so nothing here can describe the "
                      "defense this team PLAYS -- only what its offense faced. If you tagged their "
                      "defense, check whether the Team column names the team being scouted rather than "
                      "the team with the ball.")
if _pl_problems:
    print("Play-call problems:")
    for _p in _pl_problems:
        print(f"  - {_p}")



# --- Self-check: do the clips' video positions agree with the game clock? --------------------------------------------
# CONFIRMED CHANGE (after the capture bug: clip 1's frames showed clip 2). Within a half, a clip that starts LATER in the
# full-game video must have the same or LESS time on the game clock. A clip that breaks that order was captured at the
# wrong spot of the video; it is listed here so it can't go unnoticed again. (It catches clips grabbed at a badly wrong
# spot; it could NOT catch the original bug, which shifted every clip by one play and so kept them in order.)
def _clip_order_check(pc):
    need = {"video_start_s", "time_remaining_seconds", "period", "game_date"}
    if pc.empty or not need <= set(pc.columns):
        return pd.DataFrame()
    d = pc.dropna(subset=["video_start_s", "time_remaining_seconds"]).copy()
    if {"synergy_clock_s", "event_index"} <= set(d.columns):        # (a clock worked out from the clip's place in the game proves nothing here)
        d = d[d["synergy_clock_s"].notna() | d["event_index"].notna()]
    elif {"synergy_clock_s", "matched_event"} <= set(d.columns):
        d = d[d["synergy_clock_s"].notna() | d["matched_event"].astype(str).eq("True")]
    d["video_start_s"] = pd.to_numeric(d["video_start_s"], errors="coerce")
    d = d.dropna(subset=["video_start_s"])
    bad = []
    # CONFIRMED BUG (fixed): grouped by DATE and half only -- two games on the same day (Oshkosh @ Whitewater and Eau
    # Claire @ Stevens Point, both Jan 3) were put on one video timeline, so 25 clips looked out of order. By game now.
    gkey = [c for c in ("game_date", "game_code") if c in d.columns] + ["period"]
    for _gk, g in d.groupby(gkey, dropna=False):
        gd, per = _gk[0], _gk[-1]
        g = g.sort_values("video_start_s")
        clock = g["time_remaining_seconds"].astype(float).values
        for n in range(1, len(g)):
            # allow a few seconds: a clip starts before its event, and events can share a clock time
            if clock[n] > clock[:n].min() + 8:
                r = g.iloc[n]
                bad.append({"game_date": gd, "game_code": r.get("game_code"), "period": per, "clip_number": r.get("clip_number"),
                            "video_start_s": round(float(r["video_start_s"]), 1),
                            "clock": r["time_remaining_seconds"], "description": str(r.get("synergy_string"))[:70]})
    return pd.DataFrame(bad)


_order_bad = _clip_order_check(play_calls[play_calls["track_files"].notna()] if "track_files" in play_calls.columns else play_calls)
if "video_start_s" in play_calls.columns and play_calls["video_start_s"].notna().any():
    if _order_bad.empty:
        print("Clip order check: every tracked clip's spot in the game video agrees with the game clock.")
    else:
        print("  " + "!" * 100)
        print(f"  CLIP ORDER CHECK: {len(_order_bad)} clip(s) sit at a spot in the game video that doesn't match their game clock "
              f"(captured at the wrong place?):")
        _show(_order_bad, rows=15)
        print("  " + "!" * 100)

# (every season again for the sections after this one -- Film Tagging, tracking, the models; see "This season only")
play_calls = _pc_all_seasons
