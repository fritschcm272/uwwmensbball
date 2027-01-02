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

# CONFIRMED BUG (fixed 12/19, the Coe brief: "their defense average is printed as 0.78, 0.81"). One team, two names: FastScout
# says "Coe Kohawks", Synergy's clips say "Coe College Kohawks". Filters written as == or "contains the full name" missed the
# film of the upcoming opponent, so the defense card, the offense section and the player cards read only part of their games,
# and uww_synergy_extra did not see that UWPlatteville@CoeCollege was already in the clips and counted it twice (190 + 172).
# uww_same_team: the school words of one name (3+ letters, generic words left out) are all in the other's.
# uww_canon_teams: offense_team / defense_team values that are the upcoming opponent are rewritten to its one name, at load.
# Defined (guarded) in 83 and 87; whichever runs first wins.
if "uww_same_team" not in globals():
    _UWW_TEAM_GENERIC = {"college", "university", "the", "of", "and", "univ", "wisconsin", "saint", "st"}

    def uww_same_team(a, b):
        if a is None or b is None:
            return False
        a_, b_ = str(a).strip().lower(), str(b).strip().lower()
        if not a_ or not b_ or a_ in ("nan", "none") or b_ in ("nan", "none"):
            return False
        if a_ == b_:
            return True
        wa = {w for w in re.split(r"[^a-z]+", a_) if len(w) >= 3} - _UWW_TEAM_GENERIC
        wb = {w for w in re.split(r"[^a-z]+", b_) if len(w) >= 3} - _UWW_TEAM_GENERIC
        if not wa or not wb:
            return False
        return wa <= wb or wb <= wa

    def uww_canon_teams(df, short):
        if df is None or len(df) == 0 or not short:
            return df
        df = df.copy()
        for c_ in ("offense_team", "defense_team"):
            if c_ in df.columns:
                _vals = {v for v in df[c_].dropna().astype(str).unique() if v != str(short) and uww_same_team(v, short)}
                if _vals:
                    df[c_] = df[c_].where(~df[c_].astype(str).isin(_vals), str(short))
        return df


# CONFIRMED CHANGE (requested 12/17: "Do exactly the same thing with their offense" -- after the CALTECH DEFENSE cards were made
# to agree with the keys). Their possessions in games only Synergy has (46 -> uww_opp_synergy_possessions), as rows shaped like
# uww_play_calls, so the keys (83 _ktv_mk_sides), the defense card's Points allowed, the offense section and the player cards all
# read ONE pool -- "every possession of theirs on file this season" -- instead of the Film Tagging games alone (Caltech: 171 clips
# from two games against 481 possessions in the offense section). Games already in the clips (same synergy_game_id) are left out,
# so nothing is counted twice; "Non Possession" lines (free throws) are left out and a possession ending in a shooting foul is
# credited two free throws at the shooting team's FT% (and-one: one) -- the offense section's own rule.
# Defined (guarded) in 83 and 87; whichever runs first wins.
if "uww_synergy_extra" not in globals():
    def uww_synergy_extra(pc, xs, box, team):
        cols = {"scouted_opponent", "synergy_game_id", "description", "opp_on_offense", "other_team", "game_date"}
        if xs is None or len(xs) == 0 or not cols <= set(xs.columns):
            return pd.DataFrame()
        x = xs[xs["scouted_opponent"].astype(str) == str(team)].copy()
        if x.empty:
            return pd.DataFrame()
        if pc is not None and len(pc) and "synergy_game_id" in pc.columns:
            _in = pd.Series(False, index=pc.index)
            for c_ in ("offense_team", "defense_team"):
                if c_ in pc.columns:
                    _in |= pc[c_].map(lambda v: uww_same_team(v, team))      # (12/19) "Coe College Kohawks" = "Coe Kohawks"
            x = x[~x["synergy_game_id"].astype(str).isin(set(pc.loc[_in, "synergy_game_id"].dropna().astype(str)))]
        x = x[~x["description"].astype(str).str.contains("non possession", case=False, na=False)]
        if x.empty:
            return pd.DataFrame()
        _ftp = 0.7
        try:
            if box is not None and len(box) and {"team", "FTA", "FTM"} <= set(box.columns):
                _b = box[box["team"].astype(str) == str(team)]
                _fa = float(pd.to_numeric(_b["FTA"], errors="coerce").fillna(0).sum())
                _ftp = float(pd.to_numeric(_b["FTM"], errors="coerce").fillna(0).sum()) / _fa if _fa else 0.7
        except Exception:
            _ftp = 0.7
        off = x["opp_on_offense"].astype(str).str.lower().eq("true")

        def _pts(t, ftp):
            t = str(t)
            v = float(sum(int(y) for y in re.findall(r"Make (\d) Pts", t)))
            if re.search(r">\s*Foul\s*$", t):
                v += 2 * ftp
            elif re.search(r"Make \d Pts Foul\s*$", t):
                v += ftp
            return v

        def _parts(t):
            return [y.strip() for y in str(t).split(">")]
        d = x["description"].astype(str)
        return pd.DataFrame({
            "side": "Synergy", "scouted_opponent": str(team),
            "offense_team": [str(team) if o else str(ot) for o, ot in zip(off, x["other_team"])],
            "defense_team": [str(ot) if o else str(team) for o, ot in zip(off, x["other_team"])],
            "possession_side": ["Offense" if o else "Defense" for o in off],
            "game_date": x["game_date"].astype(str).str[:10].values,
            "game_code": x.get("game_name", pd.Series("", index=x.index)).astype(str).values,
            "synergy_game_id": x["synergy_game_id"].astype(str).values,
            "period": x.get("period", pd.Series(None, index=x.index)).values,
            "synergy_string": d.values,
            "synergy_play_type": d.map(lambda t: (lambda p_: p_[1] if len(p_) > 1 and re.match(r"^\d+\s", p_[0]) else p_[0])(_parts(t))).values,
            "player": d.map(lambda t: (lambda m_: m_.group(1).strip() if m_ else "")(re.match(r"^\s*\d+\s+([^>]+?)\s*>", t))).values,
            "result": d.map(lambda t: _parts(t)[-1]).values,
            "points": [_pts(t, _ftp if o else 0.7) for t, o in zip(d, off)],
            "decode_quality": "Untagged",
        }, index=x.index)

# 83_assemble_every_key_to_victory_into_one.py -- code for the notebook section "Assemble every Key to Victory into ONE table ---------------------------------------------"
# Runs inside the notebook via run_section("83_assemble_every_key_to_victory_into_one"); its settings are in that notebook cell.

# --- Assemble every Key to Victory into ONE table -----------------------------------------------------------
# The keys on the app's Upcoming Game page used to be built in two places: the data-driven ones here, the
# rest inside streamlit_app.py at render time. Anything else that wanted the keys -- the HTML brief below, a
# printout, an email -- had to re-derive them and could quietly end up with a different list.
#
# This cell is now the single place keys are BUILT. It writes uww_ktv_keys.csv, one row per key in display
# order, and everything downstream just renders it.
#
# All seven generators are here:
#   Data-Driven      pbp_derived_keys; "Feature our best look"; "Attack their weakest look"; "What they go
#                    to most" (the last three from video-tagged shot data)
#   Keys to Victory  the staff's written keys from the scouting report
#   Team Strengths   the staff's read on the opponent, as "Opponent strength: ..." lines
#   Lineup Scouting  attack their worst 5-man unit; counter with ours; attack their worst 3-man combo;
#                    feature our best 3-man combo
#
# READS CSVs, not the in-memory frames above, even though those are right here. Two reasons. The CSVs are
# what the app reads, so the two can't diverge on what a column is called or how it was scoped. And it
# makes this cell re-runnable on its own, which matters while the ported logic is still being checked
# against the app's output.
#
# PORTING NOTES -- worth reading before validating this against the app:
#   * Thresholds are copied verbatim, not re-chosen: 3.0 min for opponent lineups, COMBO_RULES for our 3-man
#     combos, 2.0 in the counter match, 8 attempts for our own shot looks, 5 for the opponent's, 25 for
#     the PPA shrinkage. Each was set against real data in the app; changing one here would make the two
#     lists differ for a reason that looks like a bug.
#   * Play-call resolution is ported in full (catalog canonicalization plus the regex fallback for
#     free-text notes), since dropping the fallback would silently change which play a key names.
#   * (Historical) The app used to exclude opponent == "Aurora" from stints because that game's lineup
#     columns were swapped; that is now corrected at the source and neither side excludes it. This note
#     in both consumers.
#   * The app wraps each generator in try/except and moves on. Same here, but the failure is PRINTED
#     rather than swallowed: a key silently missing from a coach's brief is the worse outcome.

import json
from itertools import combinations as _ktv_combos


# CONFIRMED CHANGE (requested 12/4: a skip "was meant as 'don't make us tag this', not 'this didn't happen'" -- "That's correct
# for everything"). A clip a coach skipped in Film Tagging (one clip, or a whole game) is still a real possession: its Synergy
# play type, points, players and lineups count in every table and key. Skipping only keeps it out of Film Tagging (55c) and
# out of 46's "have the coaches finished this game" gate; it has no coach tags, so tag-based tables leave it out anyway.
# BRIEF_DROP_SKIPPED_CLIPS = True goes back to leaving skipped clips out of everything.
def _skip_drops():
    return bool(globals().get("BRIEF_DROP_SKIPPED_CLIPS", False))


_KTV_COLS = ["opponent", "game_date", "category", "key_number", "icon", "headline",
             "evidence", "reasoning", "source", "impact", "confidence", "brief_eligible", "staff_bonus", "priority_score",
             "reasoning_sources",
             # (12/6) THEIR unit behind an "Attack ... combo / lineup" key -- 87 builds that key's card from it
             "unit_players", "unit_pm", "unit_min", "unit_kind",
             # (12/6) a flag 87 adds to the key's card ("bs_coverage": their ball screens with no coverage tagged)
             "card_flag"]

# CONFIRMED CHANGE (requested 12/4: "I want to know where 'Olivet plays 2-3 Zone 99% of the time on defense and they are
# active.' and 'Get the ball inside before shooting threes against the zone' comes from as well as how they add to the overall
# score"). Every sentence of a key's reasoning carries where it came from. The helpers that write a sentence register it here
# with its source (_ktv_src); at the end each key's reasoning is split into sentences and every registered piece found in a
# sentence names its source -- so one sentence can have two ("... 99% of the time on defense" is Film Tagging, "and they are
# active" is the coaches' Team Strength). A sentence nobody registered gets a source from what it says (_ktv_src_guess).
# Written to uww_ktv_keys.reasoning_sources as JSON: [{"s": sentence, "src": [source, ...]}, ...]; the brief prints it.
_KTV_SRC_REG = []


def _ktv_src(text, label):
    t = str(text or "").strip().rstrip(".").strip()
    if t and label:
        _KTV_SRC_REG.append((t.lower(), str(label)))
    return text


_KTV_FILM_RX = (r"\bPPP\b|tagged|on film|play call|\bsets?\b|\blooks?\b|coverage|man-to-man|\bzone\b|\bpress|"
                r"hand ?off|\bdho\b|ball screen|pick|spot-?up|post-?up|\bcuts?\b|isolation|\biso\b|off screen|transition|\bdrives?\b|"
                r"\bshots? \(|shot mix|finish(es|ing)? it|\bruns? it|possessions?\b(?! a game)|\battempts\b|% FG|\bon it\b")


def _ktv_src_guess(sentence, source, strong=True):
    """Where a sentence nobody registered most likely came from. strong=False: only a sure call, else None."""
    s_ = str(sentence)
    if re.search(r"per 40|minutes together|in \d+ min|net[- ]rating|lineups? with real minutes", s_, re.I):
        return "Play-by-play: lineup minutes and margins"
    if re.search(r"fastest games|slowest games|\b\d+-\d+ and [+-]", s_, re.I):
        return "Box scores"
    if re.search(_KTV_FILM_RX, s_, re.I):
        return "Film: Synergy play types and Film Tagging"
    if re.search(r"a game|per game|averag|free throws?|rebounds?|\bfrom three\b|inside the arc|possessions a game", s_, re.I):
        return "Box scores"
    if not strong:
        return None
    if re.search(r"\d", s_):
        return "Box scores"
    if source in ("Keys to Victory", "Coach Notes", "Team Strengths"):
        return f"Coaches' scouting report ({source})"
    return "Parser data"


def _ktv_sentence_sources(reasoning, source):
    r_ = str(reasoning or "").strip()
    if not r_ or r_.lower() == "nan":
        return "[]"
    out = []
    for sn in re.split(r"(?<=[.!?])(?<!\bSt\.)(?<!\bJr\.)(?<!\bSr\.)(?<!\bMt\.)(?<!\bvs\.)\s+(?=[A-Z0-9])", r_):
        sn = sn.strip()
        if not sn:
            continue
        low = sn.lower()
        labs = []
        for frag, lab in _KTV_SRC_REG:
            if frag and frag in low and lab not in labs:
                labs.append(lab)
        if not labs and low.startswith("from the numbers:"):
            labs = ["Linked from another key on the same subject"]
        out.append({"s": sn, "src": labs or ([_ktv_src_guess(sn, source, strong=False)] if _ktv_src_guess(sn, source, strong=False) else [])})
    # a sentence with no sure source of its own (a bare number) continues the sentence before it
    for i_, x in enumerate(out):
        if not x["src"]:
            near = next((out[j]["src"][0] for j in list(range(i_ - 1, -1, -1)) + list(range(i_ + 1, len(out))) if out[j]["src"]), None)
            x["src"] = [near or _ktv_src_guess(x["s"], source)]
    return json.dumps(out)

# (_KTV_STINT_EXCLUDE removed: the swapped-lineup game is now corrected upstream, where lineups are attached
# to the play-by-play, so no opponent needs to be excluded here or in the app.)

# --- Sample-size floors for the Personnel keys ------------------------------------------------------------
# CONFIRMED BUG (fixed here): "Attack their worst lineup" fired on units with 3.0 minutes together and named a
# -5 in 3.0 min group as the headline -- two possessions of noise. It also picked the three LOWEST +/- units
# even when every qualifying unit was positive, so a +7/40 group could be printed under "attack". The floors
# are raised and a unit now has to actually be losing its minutes to be called a target.
#   NOTE FOR THE APP: the app used to compute these keys itself with the 3.0 floor. It should now render
#   uww_ktv_keys.csv only; if it still recomputes, the two lists will differ by design.
_KTV_OPP_LU_MIN_MINUTES = 8.0     # opponent 5-man unit
_KTV_OPP_3MAN_MIN_MINUTES = 12.0  # opponent 3-man combo

# ---- How "Feature the ... combo" picks OUR best 3-man combo -------------------------------------------
# Rebuilt (requested) after it proved unable to tell a good trio from a lucky one: it ranked by TOTAL +/-
# (rewarding minutes played while winning), counted blowout minutes the same as close ones, credited a trio
# for whoever else was on the floor, and needed only 10 minutes. The rules below replace that, and the
# key's reasoning text and the brief's Keys to Victory note are generated FROM them, so what coaches read
# is exactly what the code does.
COMBO_RULES = {
    "garbage_margin": 15,     # a stint starting with the margin at this or more...
    "garbage_from_period": 2, # ...in this period or later (the 2nd half, and OT) is garbage time: set aside
    "min_minutes": 40,        # competitive minutes together before a trio can be featured
    "min_games": 3,           # ...across at least this many games
    "shrink_minutes": 40,     # per-40 margin is shrunk toward 0 as if it had this many minutes of "0" added
    "min_on_off": 0.0,        # the team must do better with the trio ON than OFF (per 40) to feature it
}
_KTV_LOOK_LINEUP_MIN_ATTEMPTS = 5 # a lineup's attempts on a look before "gets it best" is claimed

# --- Categories -------------------------------------------------------------------------------------------
# Offense / Defense / Personnel. Where a key comes from a generator, the category is set explicitly by the
# generator, because the generator knows what the key is FOR -- "attack their weakest look" is an offensive
# instruction even though every number in it describes their defense, and keyword matching on the text gets
# that backwards.
#
# Only the staff's free-text keys have to be classified from words, and those fall back to "General" rather
# than being forced into one of the three. A misfiled key is worse than an unfiled one: a defensive
# instruction sitting in the offensive section is an instruction a coach reads at the wrong moment.
_KTV_CATEGORY_ORDER = ["Offense", "Defense", "Personnel", "Intangibles", "General"]
_KTV_CATEGORY_KEYWORDS = {
    # CONFIRMED CHANGE (requested 12/6: "Anything related to both offense and defense should be moved to intangibles. Tempo
    # would be a good example."). A staff key about both ends -- tempo, effort, toughness, the battles, the bonus -- is tested
    # first and filed under Intangibles.
    "Intangibles": (r"\btempo\b|\bpace\b|both ends|\bbattles?\b|\beffort\b|\benergy\b|tough(?:ness)?\b|\bphysical|\bcompete"
                    r"|communicat|hustle|loose balls?|50[/-]50|discipline|\bpoise|composure|momentum|\bbonus\b"),
    "Defense": (r"defen[sc]|guard|deny|contest|close ?out|help|rotate|box ?out|defensive (?:glass|rebound)"
                r"|take away|shut|stop|force|contain|transition d|get back|protect the (?:rim|paint)"
                r"|pack|switch|trap|press|steal|turnover(?:s)? (?:we|forced)|no (?:middle|baseline)"),
    "Offense": (r"attack|score|shoot|shot|three|3(?:'s|s)?|drive|finish|paint touch|ball movement|assist"
                r"|offensive (?:glass|rebound)|second chance|pace|push|run|execute|spacing|post up"
                r"|free ?throw|get to the line|feature|hunt"),
    "Personnel": (r"lineup|rotation|minutes|bench|foul trouble|matchup|substitut|combo|unit|starter"
                  r"|who(?:'s| is) on the floor"),
}


# CONFIRMED BUG (fixed 2027-01-01, Corey on the River Falls brief: "Yes, fix those that are in the wrong area of the brief").
# "Defensive pressure and communication" printed under Offense and "Ball Movement and Attacking Closeouts" under Defense. The
# first hit "communicat" (Intangibles) and then took the end of the computed key it was linked to (the turnover battle, Offense);
# the second hit "closeout" (Defense) although ATTACKING closeouts is our offense. A coaches' key that says which end it is about
# is filed there before any other rule; one naming both ends, or neither, goes through the keyword lists as before.
_KTV_END_RX = {
    "Defense": (r"defen[sc]|\bguard(?:ing)?\b|\b(?:on[- ])?ball pressure\b|build a wall|sprint back|\bget back\b|\bbox(?:ing)?[- ]?out"
                r"|(?<!attack )(?<!attacking )\bclose ?outs?\b(?! attack)"),
    "Offense": (r"ball movement|attack\w*|paint touch|offensively|inside[- ]out|extra pass|value the (?:basket)?ball|take care of the ball"
                r"|strong with the ball|offensive (?:glass|rebound)|\bv\.? (?:their |the )?(?:pressure|press|zone)\b"),
}


def _ktv_own_end(text):
    """"Offense" / "Defense" when the words name exactly one end of the floor, else ""."""
    low = str(text or "").lower()
    hit = [e_ for e_, rx_ in _KTV_END_RX.items() if re.search(rx_, low)]
    return hit[0] if len(hit) == 1 else ""


def _ktv_categorize(text):
    """Category for a free-text key, by word-boundary keyword match; "General" when nothing fits.

    Defense is tested first: a written key is usually phrased around what the opponent does, so "take away
    their transition threes" hits an offensive word ("threes") while plainly being a defensive
    instruction. Matching defense first stops the more specific reading losing to the more generic one.
    """
    low = str(text or "").lower()
    if _ktv_own_end(text) and not re.search(r"both ends|\bbattles?\b", low):      # (2027-01-01) see _ktv_own_end
        return _ktv_own_end(text)
    for category in ("Intangibles", "Defense", "Offense", "Personnel"):
        if re.search(_KTV_CATEGORY_KEYWORDS[category], low):
            return category
    return "General"


_ktv_rows = []
_ktv_problems = []
_KTV_ROT_NAMES = {}          # (2027-01-01) read again every run (_ktv_in_rotation)


def _ktv_load(name):
    """One exported table, or an empty frame. Missing tables are normal (early season, before_scout)."""
    try:
        _d = pd.read_csv(os.path.join(APP_DATA_DIR, f"{name}.csv"))
        if name == "uww_play_calls":                  # (12/19) one name for the upcoming opponent
            _d = uww_canon_teams(_d, globals().get("upcoming_opponent_short"))
        return _d
    except Exception:
        return pd.DataFrame()


def uww_set_shared_names(data_dir, short):
    """CONFIRMED BUG (fixed 12/29; the UW-River Falls key "foul Cleary and Tengblad; don't foul Tengblad": Drew and Reid
    Tengblad). Full names (lower case) of players on ONE team, 3+ games each, who share a surname, for uww_surname()."""
    out = set()
    for f_, m_ in (("uww_opponent_prior_games_box_score", lambda t: t.astype(str) == str(short)),
                   ("uww_pbp_box_score", lambda t: t.astype(str).str.contains("Whitewater", case=False, na=False))):
        try:
            b_ = pd.read_csv(os.path.join(data_dir, f_ + ".csv"), usecols=["team", "player", "game_date"])
            g_ = b_[m_(b_["team"])].groupby("player")["game_date"].nunique()
            by_ = {}
            for n_ in g_[g_ >= 3].index:
                w_ = str(n_).replace(",", " ").split()
                w_ = w_[:-1] if len(w_) > 2 and re.fullmatch(r"(?i)(jr|sr|ii|iii|iv|v)\.?", w_[-1]) else w_
                if len(w_) >= 2:
                    by_.setdefault(w_[-1].lower(), []).append(" ".join(str(n_).replace(",", " ").split()).lower())
            out |= {x for v in by_.values() if len(v) > 1 for x in v}
        except Exception:
            continue
    globals()["_UWW_SHARED_NAMES"] = out
    return out


uww_set_shared_names(APP_DATA_DIR, globals().get("upcoming_opponent_short"))


def _ktv_pool_plus(d):
    """(12/17) this season's clips plus the upcoming opponent's possessions in games only Synergy has (uww_synergy_extra) --
    the pool the offense section reads, so a key and the card under it count the same possessions."""
    try:
        x = uww_synergy_extra(d, _ktv_load("uww_opp_synergy_possessions"), _ktv_load("uww_opponent_prior_games_box_score"),
                              _ktv_short)
        if len(x):
            x = _ktv_this_season(x)
            if len(x):
                return pd.concat([d, x], ignore_index=True)
    except Exception as _pe:
        _ktv_problems.append(f"Synergy-only possessions not added: {type(_pe).__name__}: {_pe}")
    return d


def _ktv_rotation_box(ours=False):
    """CONFIRMED BUG (fixed 12/17, the Caltech brief: Ryan Rodrigue -- two games in November, none since -- led their "Who closes
    it down" card). Per-game steals and blocks for the team's CURRENT rotation: READ_MIN_GAMES (3)+ games this season and on
    the floor in at least one of its last BRIEF_ROTATION_LAST (3) games -- the same rule as the brief's defense card (87
    _sb_rotation). DataFrame indexed by player with gp / stl / blk; empty when the box scores can't say."""
    try:
        b = _ktv_load("uww_pbp_box_score" if ours else "uww_opponent_prior_games_box_score")
        if b.empty or not {"team", "player", "game_date"} <= set(b.columns):
            return pd.DataFrame()
        b = b[b["team"].astype(str).str.contains("Whitewater", case=False, na=False) if ours
              else (b["team"].astype(str) == str(_ktv_short))].copy()
        if "MIN" in b.columns:
            mn_ = pd.to_numeric(b["MIN"], errors="coerce")
            b = b[mn_.isna() | (mn_ > 0)]
        if b.empty:
            return pd.DataFrame()
        for c_ in ("STL", "BLK"):
            b[c_] = pd.to_numeric(b.get(c_), errors="coerce").fillna(0)
        last = sorted(b["game_date"].astype(str).unique())[-int(globals().get("BRIEF_ROTATION_LAST", 3)):]
        rec = set(b[b["game_date"].astype(str).isin(last)]["player"].astype(str))
        g = b.groupby(b["player"].astype(str)).agg(gp=("game_date", "nunique"), STL=("STL", "sum"), BLK=("BLK", "sum"))
        g = g[(g["gp"] >= int(globals().get("READ_MIN_GAMES", 3) or 3)) & g.index.isin(rec)]
        return g.assign(stl=g["STL"] / g["gp"], blk=g["BLK"] / g["gp"])[["gp", "stl", "blk"]]
    except Exception:
        return pd.DataFrame()


def _ktv_in_rotation(player):
    """CONFIRMED BUG (fixed 2027-01-01, Corey: "Yes, let's do all of these" -- "Get to the free-throw line: go at Cleary early", three
    games after he last played). False for an opponent the box scores show is out of their current rotation (_ktv_rotation_box);
    True when they can't say."""
    try:
        k_ = str(globals().get("_ktv_short"))
        c_ = globals().setdefault("_KTV_ROT_NAMES", {})
        if k_ not in c_:
            c_[k_] = {re.sub(r"[^a-z]", "", str(n_).lower()) for n_ in _ktv_rotation_box(False).index}
        return not c_[k_] or re.sub(r"[^a-z]", "", str(player).lower()) in c_[k_]
    except Exception:
        return True


def _ktv_vs_others(b):
    """'against 0.75 for other teams' -- the comparison every play-type key uses."""
    return f"against {b:.2f} for other teams"


def _ktv_shooters3():
    """(12/29) Their real three-point shooters: 36%+ on 15+ attempts this season, most attempts first (full names, max 3)."""
    try:
        b = _ktv_load("uww_opponent_prior_games_box_score")
        b = b[b["team"].astype(str) == str(_ktv_short)]
        g = b.assign(**{c: pd.to_numeric(b[c], errors="coerce").fillna(0) for c in ("FG3M", "FG3A")}).groupby("player")[["FG3M", "FG3A"]].sum()
        g = g[(g["FG3A"] >= int(globals().get("KTV_SHOOTER_MIN_3PA", 15))) & (g["FG3M"] / g["FG3A"].clip(lower=1) >= 0.36)]
        return list(g.sort_values("FG3A", ascending=False).index[:3])
    except Exception:
        return []


def _ktv_team_3p():
    """(3P%, attempts, makes) for the upcoming opponent from their box scores this season; (None, 0, 0) when unknown."""
    try:
        b = _ktv_load("uww_opponent_prior_games_box_score")
        b = b[b["team"].astype(str) == str(_ktv_short)]
        a_ = int(pd.to_numeric(b["FG3A"], errors="coerce").fillna(0).sum())
        m_ = int(pd.to_numeric(b["FG3M"], errors="coerce").fillna(0).sum())
        return ((100.0 * m_ / a_) if a_ else None), a_, m_
    except Exception:
        return None, 0, 0


def _ktv_add(icon, headline, evidence, reasoning, source, category,
             impact=None, confidence=None, brief_eligible=True):
    # impact (0-1): how big this key's edge is, set by the generator from its own numbers.
    # confidence (0-1): how much data stands behind it. Either left as None gets the model's default.
    # brief_eligible=False: a placeholder ("no data yet") -- stays on the app, never on the brief.
    _clip = lambda v: None if v is None or pd.isna(v) else max(0.0, min(1.0, float(v)))
    _ktv_rows.append({
        "impact": _clip(impact),
        "confidence": _clip(confidence),
        "brief_eligible": bool(brief_eligible),
        "opponent": upcoming_opponent_short,
        "category": category,
        "icon": icon,
        "headline": str(headline or "").strip(),
        "evidence": "" if evidence is None else str(evidence).strip(),
        "reasoning": "" if reasoning is None else str(reasoning).strip(),
        "source": source,
    })


def _ktv_and(items):
    items = [str(x) for x in items if str(x)]
    return items[0] if len(items) == 1 else (", ".join(items[:-1]) + " and " + items[-1]) if items else ""


def _ktv_last_names(lineup_str):
    """'First Last, First Last, ...' -> 'Last, Last, ...'.

    A lineup field can hold TWO units joined by " / " (a substitution mid-run), so split on that first
    and de-duplicate -- the naive comma split rendered nine names with four repeated.
    """
    names = []
    for unit in str(lineup_str or "").split(" / "):
        for full in unit.split(","):
            full = full.strip()
            if full and full not in names:
                names.append(full)
    return ", ".join(uww_surname(n) if n.split() else n for n in names)


# --- shot-look tagging (ported from the app's extract_shot_mechanic / extract_contest) ------------------
_KTV_UNCLASSIFIED_MECHANIC = "Unclassified (no mechanic tag)"
_KTV_NO_CONTEST_TAG = "Not tagged (contest recorded only on catch-and-shoot)"
_KTV_SHRINKAGE_ATTEMPTS = 25


def _ktv_mechanic(description):
    """Which kind of shot this was, from the tagger's own chained description. The three origin tests run
    AFTER the mechanic tests on purpose: they describe how a shot was created rather than how it was
    released, so a post-up finishing as a jumper still counts as a jumper."""
    if pd.isna(description):
        return None
    d = str(description)
    if "No Dribble Jumper" in d:
        return "Catch-and-shoot"
    if "Dribble Jumper" in d:
        return "Pull-up off the dribble"
    if "To Basket" in d:
        return "Drive to the basket"
    if "Offensive Rebound" in d:
        return "Putback off the offensive glass"
    if "Cut" in d:
        return "Cut to the basket"
    if "Post-Up" in d:
        return "Post-up"
    return _KTV_UNCLASSIFIED_MECHANIC


def _ktv_contest(description):
    """Defender contest, which the tagger records ONLY on catch-and-shoot jumpers -- so a missing tag means
    the dimension doesn't apply to this shot type, not that the shot was a drive."""
    if pd.isna(description):
        return None
    d = str(description)
    if "Guarded" in d:
        return "Guarded"
    if "Open" in d:
        return "Open"
    return _KTV_NO_CONTEST_TAG


def _ktv_shot_looks(shots, min_attempts=8):
    """Per mechanic-by-contest look: volume, FG%, eFG%, points per attempt, and a shrunk PPA to rank on.

    Ranked on points per attempt rather than FG% (a 34% three is worth more than a 44% two), and shrunk
    toward the overall rate by attempts so a lucky 5-of-8 bucket can't top a 30-of-70 that is genuinely
    better. Returns an empty frame when nothing clears min_attempts.
    """
    if shots.empty:
        return pd.DataFrame()
    work = shots[shots["_mechanic"].notna() & shots["_contest"].notna()].copy()
    if work.empty:
        return pd.DataFrame()

    if "shot_type" in work.columns:
        value = pd.to_numeric(work["shot_type"], errors="coerce")
        work["_value"] = value.where(value.isin([2, 3]), 2)
    else:
        work["_value"] = 2
    work["_points"] = work["_value"] * work["_make"].astype(int)
    work["_is_three"] = work["_value"] == 3
    work["_three_make"] = (work["_is_three"] & work["_make"].astype(bool)).astype(int)

    grouped = work.groupby(["_mechanic", "_contest"]).agg(
        Attempts=("_make", "count"), Makes=("_make", "sum"),
        Points=("_points", "sum"), Threes=("_is_three", "sum"), ThreeMakes=("_three_make", "sum"),
    ).reset_index()
    grouped = grouped[grouped["Attempts"] >= min_attempts]
    if grouped.empty:
        return pd.DataFrame()

    total_attempts = float(work["_make"].count())
    baseline_ppa = float(work["_points"].sum()) / total_attempts if total_attempts else 0.0
    grouped["FG%"] = 100 * grouped["Makes"] / grouped["Attempts"]
    grouped["eFG%"] = 100 * (grouped["Makes"] + 0.5 * grouped["ThreeMakes"]) / grouped["Attempts"]
    grouped["PPA"] = grouped["Points"] / grouped["Attempts"]
    grouped["Share"] = 100 * grouped["Attempts"] / total_attempts if total_attempts else 0.0
    grouped["ThreeRate"] = 100 * grouped["Threes"] / grouped["Attempts"]
    credibility = grouped["Attempts"] / (grouped["Attempts"] + _KTV_SHRINKAGE_ATTEMPTS)
    grouped["PPA_adj"] = grouped["PPA"] * credibility + baseline_ppa * (1 - credibility)
    grouped.attrs["baseline_ppa"] = baseline_ppa
    return grouped.sort_values("PPA_adj", ascending=False).reset_index(drop=True)


def _ktv_shot_stat_line(row, baseline_ppa=None):
    parts = [
        f"{int(row['Makes'])}/{int(row['Attempts'])} \u00b7 {row['FG%']:.0f}% FG \u00b7 {row['eFG%']:.0f}% eFG",
        f"{row['PPA']:.2f} pts/attempt",
    ]
    if baseline_ppa:
        parts.append(f"{row['PPA'] - baseline_ppa:+.2f} vs all looks")
    parts.append(f"{row['Share']:.0f}% of attempts")
    # CONFIRMED BUG (fixed here): printed "100% from three", which reads as a make rate and sat next to
    # "50% FG" on the same line. ThreeRate is the SHARE of these attempts that are threes.
    if row.get("ThreeRate", 0) >= 99.5:
        parts.append("all threes")
    elif row.get("ThreeRate", 0) >= 1:
        parts.append(f"{row['ThreeRate']:.0f}% of them threes")
    return " \u00b7 ".join(parts)


def _ktv_describe_look(mechanic, contest=None):
    """Plain-language name for a shot type. The contest dimension only exists for catch-and-shoot, so for
    every other shot the honest rendering is to say nothing about it rather than paste on a caveat about
    the tagging system as if it described the shot."""
    if mechanic is None or (isinstance(mechanic, float) and mechanic != mechanic):
        return "untagged shots"
    m = str(mechanic)
    if m == _KTV_UNCLASSIFIED_MECHANIC:
        m = "shots with no mechanic tag"
    if contest in ("Guarded", "Open"):
        return f"{m} ({str(contest).lower()})"
    return m


def _ktv_tag_shots(events, team=None, exclude_team=None):
    """Shot events with _mechanic/_contest/_make attached, filtered to tagged video only."""
    if events.empty or "event_type" not in events.columns:
        return pd.DataFrame()
    shots = events[events["event_type"].isin(["made_shot", "missed_shot"])].copy()
    if team is not None:
        shots = shots[shots["team"] == team]
    if exclude_team is not None:
        shots = shots[shots["team"].notna() & (shots["team"] != exclude_team)]
    if shots.empty or "video_description" not in shots.columns:
        return pd.DataFrame()
    shots = shots[shots["video_description"].notna()]
    if shots.empty:
        return shots
    shots["_mechanic"] = shots["video_description"].apply(_ktv_mechanic)
    shots["_contest"] = shots["video_description"].apply(_ktv_contest)
    shots["_make"] = shots["event_type"] == "made_shot"
    return shots


# --- play-call resolution (ported in full) --------------------------------------------------------------
_KTV_NON_PLAY_CALL_PATTERNS = (
    r"^end\s+of\b",
    r"^(half|halftime|game|period|quarter|ot\d*|overtime)$",
    r"^(time\s*out|timeout|to)$",
    r"^(dead\s*ball|jump\s*ball|tip\s*off|tipoff)$",
    r"^(shot\s*clock|clock)\b",
    r"^(free\s*throws?|ft)$",
    r"^(n/?a|none|unknown|tbd|misc|other|untagged)$",
)
_KTV_QUALIFIER_WORDS = {
    "good", "bad", "great", "ok", "okay", "nice", "poor",
    "make", "made", "makes", "miss", "missed", "misses", "score", "scored", "bucket",
    "and1", "and-1", "foul", "fouled", "to", "turnover", "tov", "execution", "exec",
}
_KTV_PLAY_ACRONYMS = {"ELOB", "SLOB", "BLOB", "ATO", "DHO", "ISO", "PNR", "OB", "UCLA", "STS"}


def _ktv_play_norm(text):
    return re.sub(r"[^A-Z0-9]", "", str(text).upper())


_ktv_play_catalog = {}
_ktv_cat = _ktv_load("uww_plays_catalog")
if not _ktv_cat.empty and "play_name" in _ktv_cat.columns:
    for _, _cr in _ktv_cat.iterrows():
        _ks = [k for k in str(_cr.get("match_keys", "")).split("|") if k] or [_ktv_play_norm(_cr["play_name"])]
        for _k in _ks:
            _ktv_play_catalog.setdefault(_k, str(_cr["play_name"]))


def _ktv_is_non_play(name):
    t = re.sub(r"\s+", " ", str(name or "")).strip().lower()
    return True if not t else any(re.search(p, t) for p in _KTV_NON_PLAY_CALL_PATTERNS)


def _ktv_strip_qualifiers(name):
    """Only whole trailing tokens from a known list, only from the END -- a 'longest prefix that matches
    the catalog' rule would turn the real play 'Twins Swirl' into the different real play 'Twins'."""
    toks = str(name or "").strip().split()
    while len(toks) > 1 and toks[-1].strip("().,+-\"'").lower() in _KTV_QUALIFIER_WORDS:
        toks.pop()
    return " ".join(toks)


def _ktv_title_case(name):
    """Consistent spelling for a call the catalog doesn't list, so 'TWINS SWIRL' and 'Twins Swirl' don't
    group as two plays. Short or digit-bearing tokens stay as typed so DHO and P-4 survive."""
    out = []
    for tok in re.split(r"(\s+)", str(name).strip()):
        if not tok or tok.isspace():
            out.append(tok)
        elif tok.upper().strip("()\"'") in _KTV_PLAY_ACRONYMS:
            out.append(tok.upper())
        elif len(tok) <= 3 or any(ch.isdigit() for ch in tok):
            out.append(tok.upper() if tok.isupper() else tok)
        else:
            out.append(tok[:1].upper() + tok[1:].lower())
    return "".join(out)


def _ktv_canonical_play(name):
    if name is None or (isinstance(name, float) and name != name):
        return name
    hit = _ktv_play_catalog.get(_ktv_play_norm(name))
    if hit:
        return hit
    stripped = _ktv_strip_qualifiers(name)
    if stripped and _ktv_play_norm(stripped) != _ktv_play_norm(name):
        hit = _ktv_play_catalog.get(_ktv_play_norm(stripped))
        if hit:
            return hit
    if _ktv_is_non_play(stripped or name):
        return None
    return _ktv_title_case(stripped or name)


def _ktv_extract_play_call(note):
    """A short, mostly-uppercase leading phrase before the word EXECUTION -- the one consistent signal in
    this staff's notation. Anything else returns None rather than guessing a name."""
    if pd.isna(note):
        return None
    m = re.match(r"^([A-Z][A-Z0-9\-&' ]{1,24}?)\s+EXECUTION\b", str(note).strip())
    return m.group(1).strip() if m else None


def _ktv_resolve_play_calls(df):
    """Prefer the parser's structured play_call column; fall back to the regex on free-text coach notes for
    rows the play log doesn't cover; canonicalize both against the catalog so one play has one name."""
    if "coach_note" in df.columns and _KTV_USE_COACH_NOTE_PLAY_CALLS:
        regex_fallback = df["coach_note"].apply(_ktv_extract_play_call)
    else:
        regex_fallback = pd.Series([None] * len(df), index=df.index)
    if "play_call" not in df.columns:
        return regex_fallback.apply(_ktv_canonical_play)
    has_real = df["play_call"].notna() & (df["play_call"].astype(str).str.strip() != "")
    return df["play_call"].where(has_real, regex_fallback).apply(_ktv_canonical_play)


# "Usually" is a claim about a pattern, so it needs enough repetitions to be one. Without these floors a
# single tagged possession produced "Usually comes off Twins Right Swirl (1x this season)" -- a sentence a
# coach would reasonably act on, resting on one clip. The share floor covers the other half of the problem:
# 3 of 40 is a real count and still not what they usually do.
_KTV_MIN_PLAY_CALLS = 3
_KTV_MIN_PLAY_SHARE = 0.25

# The play log is the reliable source. The regex fallback reads a play name out of free-text coach notes
# ("TWINS RIGHT SWIRL EXECUTION = ..."), which is how a name can still appear after the structured
# play_call data has been cleared out. Set this False to use the play log only.
_KTV_USE_COACH_NOTE_PLAY_CALLS = True


def _ktv_top_play_name(rows):
    """The play call these possessions usually come out of (same floors as _ktv_top_play_text), or None."""
    if rows.empty or not ({"coach_note", "play_call"} & set(rows.columns)):
        return None
    calls = _ktv_resolve_play_calls(rows).dropna()
    if calls.empty:
        return None
    counts = calls.value_counts()
    top, n = counts.index[0], int(counts.iloc[0])
    return None if n < _KTV_MIN_PLAY_CALLS or (n / len(calls)) < _KTV_MIN_PLAY_SHARE else str(top)


def _ktv_top_play_text(rows, suffix=""):
    if rows.empty or not ({"coach_note", "play_call"} & set(rows.columns)):
        return None
    calls = _ktv_resolve_play_calls(rows).dropna()
    if calls.empty:
        return None
    counts = calls.value_counts()
    top, n = counts.index[0], int(counts.iloc[0])
    if n < _KTV_MIN_PLAY_CALLS or (n / len(calls)) < _KTV_MIN_PLAY_SHARE:
        return None
    return f"Usually comes off {top}{suffix}"


# --- lineup profile matching (ported from lineup_profile / profile_distance / counter_lineups) ----------
_KTV_STYLE_TAGS = ("three_point_shooter", "slasher_driver", "post_scorer", "playmaker",
                   "rebounder", "catch_and_shoot")
_KTV_POSITION_SLOTS = ("Guard", "Wing", "Forward/Post")
_KTV_PROFILE_WEIGHTS = {**{f"pos_{p}": 1.0 for p in _KTV_POSITION_SLOTS},
                        "starters": 0.5,
                        **{f"tag_{t}": 0.5 for t in _KTV_STYLE_TAGS}}


def _ktv_safe_float(val):
    # CONFIRMED BUG (fixed; Wheaton (IL) run of 2026-10-22: "Lineup Scouting (counter lineup): cannot convert float NaN to
    # integer"). A blank height came back as float NaN, which is truthy, so it was averaged in as a real height; the lineup's
    # average height became NaN and int(NaN // 12) failed while describing it -- the whole counter-lineup key was lost.
    # A blank (NaN / infinite) value is now None, like any other unreadable one.
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    return f if f == f and f not in (float("inf"), float("-inf")) else None


_ktv_player_lookup = {}
_ktv_prof = _ktv_load("uww_player_profiles")
if not _ktv_prof.empty and "name" in _ktv_prof.columns:
    for _, _pr in _ktv_prof.iterrows():
        _nm = str(_pr.get("name", "")).strip()
        if not _nm:
            continue
        _tags = str(_pr.get("notes_tags_display", "") or "")
        _ktv_player_lookup[(str(_pr.get("opponent", "")).strip(), _nm.casefold())] = {
            "position_group": str(_pr.get("position_group", "") or "Unknown"),
            "role": str(_pr.get("role", "") or ""),
            "height_inches": _ktv_safe_float(_pr.get("height_inches")),
            "tags": {t.strip() for t in _tags.split(",") if t.strip()},
        }


def _ktv_lineup_profile(opponent, lineup_str):
    """None when fewer than three of the five players resolve -- a profile built from two known players
    describes the gaps in the scouting data more than it describes the lineup."""
    names = [n.strip() for n in str(lineup_str).split(",") if n.strip()]
    known = [p for p in (_ktv_player_lookup.get((str(opponent).strip(), n.casefold())) for n in names) if p]
    if len(known) < 3:
        return None
    profile = {f"pos_{slot}": 0.0 for slot in _KTV_POSITION_SLOTS}
    for player in known:
        key = f"pos_{player['position_group']}"
        if key in profile:
            profile[key] += 1.0
    heights = [p["height_inches"] for p in known if p["height_inches"]]
    profile["height"] = (sum(heights) / len(heights)) if heights else None
    profile["starters"] = float(sum(1 for p in known if p["role"] == "Starter"))
    for tag in _KTV_STYLE_TAGS:
        profile[f"tag_{tag}"] = float(sum(1 for p in known if tag in p["tags"]))
    return profile


def _ktv_profile_distance(a, b):
    """Height compared in 3-inch units so a three-inch difference counts about the same as one position
    slot differing; in raw inches it would swamp every other feature."""
    if not a or not b:
        return float("inf")
    total = sum(w * (a.get(k, 0.0) - b.get(k, 0.0)) ** 2 for k, w in _KTV_PROFILE_WEIGHTS.items())
    if a.get("height") and b.get("height"):
        total += ((a["height"] - b["height"]) / 3.0) ** 2
    return total ** 0.5


def _ktv_describe_profile(profile):
    if not profile:
        return ""
    bits = []
    mix = [f"{int(profile['pos_' + slot])} {slot.split('/')[0].lower()}"
           for slot in _KTV_POSITION_SLOTS if profile.get(f"pos_{slot}")]
    if mix:
        bits.append(", ".join(mix))
    if profile.get("height"):
        inches = profile["height"]
        bits.append(f"avg {int(inches // 12)}'{int(round(inches % 12))}\"")
    traits = [t.replace("_", " ") for t in _KTV_STYLE_TAGS if profile.get(f"tag_{t}", 0) >= 2]
    if traits:
        bits.append(" / ".join(traits))
    return " \u00b7 ".join(bits)


def _ktv_counter_lineups(short, target_lineup, stints_df, min_matched_minutes=40.0, min_lineup_minutes=2.0):
    """Our 5-man units by net margin against opponent lineups that RESEMBLE target_lineup.

    Walks outward from the most similar unit we've faced until enough floor time is gathered, so the
    sample adapts to how much comparable basketball has been played rather than using a fixed cutoff.
    Returns (table, matched_minutes, n_similar, target_description); table is None whenever the match
    can't be made, so the caller says so rather than showing a season-wide ranking under a
    matchup-specific heading.
    """
    target = _ktv_lineup_profile(short, target_lineup)
    needed = {"opponent", "opp_lineup", "uww_lineup", "stint_minutes", "uww_margin_change"}
    if target is None or stints_df is None or stints_df.empty or not needed <= set(stints_df.columns):
        return None, 0.0, 0, _ktv_describe_profile(target)

    faced = stints_df[["opponent", "opp_lineup"]].dropna().drop_duplicates()
    scored = []
    for opp, lineup in faced.itertuples(index=False):
        distance = _ktv_profile_distance(target, _ktv_lineup_profile(opp, lineup))
        if distance != float("inf"):
            scored.append((distance, opp, lineup))
    if not scored:
        return None, 0.0, 0, _ktv_describe_profile(target)
    scored.sort(key=lambda row: row[0])

    minutes_by_unit = stints_df.groupby(["opponent", "opp_lineup"])["stint_minutes"].sum()
    keep, matched_minutes = set(), 0.0
    for _, opp, lineup in scored:
        keep.add((opp, lineup))
        matched_minutes += float(minutes_by_unit.get((opp, lineup), 0.0))
        if matched_minutes >= min_matched_minutes:
            break
    if matched_minutes <= 0:
        return None, 0.0, 0, _ktv_describe_profile(target)

    matched = stints_df[[(o, l) in keep for o, l in zip(stints_df["opponent"], stints_df["opp_lineup"])]]
    agg = (matched.groupby("uww_lineup")
                  .agg(MIN=("stint_minutes", "sum"), net=("uww_margin_change", "sum")).reset_index())
    # CONFIRMED CHANGE (12/1): "+96.0 points per 40" came from a five that had played 2 minutes against those units.
    # Our five needs KTV_COUNTER_MIN_LINEUP_MINUTES (default 8) minutes against them before its rate is a key.
    agg = agg[agg["MIN"] >= max(min_lineup_minutes, float(globals().get("KTV_COUNTER_MIN_LINEUP_MINUTES", 8)))]
    if agg.empty:
        return None, matched_minutes, len(keep), _ktv_describe_profile(target)
    agg["rate"] = agg["net"] / agg["MIN"]
    return agg.sort_values("rate", ascending=False), matched_minutes, len(keep), _ktv_describe_profile(target)


# ========================================================================================================
# Build the keys
# ========================================================================================================
_ktv_game_date = None
try:
    _ktv_game_date = game_date_for(upcoming_opponent_short)
except Exception:
    pass

_ktv_short = upcoming_opponent_short
# CONFIRMED CHANGE (12/1): keys read "Olivet Comets's" -- the name a coach says is the school, not the mascot.
_KTV_TWO_WORD = ("saint", "st.", "north", "south", "east", "west", "new", "mount", "lake", "concordia", "wisconsin")
_ktv_nm = (" ".join(str(_ktv_short).split()[:2]) if str(_ktv_short).split() and str(_ktv_short).split()[0].lower() in _KTV_TWO_WORD
           else (str(_ktv_short).split() or [""])[0])


# CONFIRMED BUG (fixed 12/4: the River Falls analysis read "UW-River gives up 0.61"). The school is the name minus its mascot:
# the last word, or the last two when the mascot is two words ("Blue Devils", "Flying Dutchmen", "Red Hawks"); a
# bracketed state is dropped ("Carroll (WI) Pioneers" -> "Carroll"). Any team, no list of schools.
def _ktv_school(name):
    # a name that is the start of a longer team name on file ("UW-River Falls" / "UW-River Falls Falcons") has no mascot
    try:
        _sch = _ktv_load("uww_schedule")
        _known = set(_sch.get("opponent", pd.Series(dtype=object)).dropna().astype(str)) | set(_sch.get("team", pd.Series(dtype=object)).dropna().astype(str))
        if any(k.startswith(str(name).strip() + " ") for k in _known):
            return re.sub(r"\s*\([^)]*\)", "", str(name)).strip()
    except Exception:
        pass
    w = [x for x in re.sub(r"\s*\([^)]*\)", "", str(name or "")).split() if x]
    if len(w) <= 1:
        return " ".join(w) or str(name or "")
    _two = {"red", "blue", "golden", "flying", "green", "yellow", "fighting", "purple", "black", "big", "sea", "war", "lady",
            "mountain", "night", "silver", "scarlet", "crimson"}
    cut = 2 if len(w) >= 3 and w[-2].lower() in _two else 1
    return " ".join(w[:-cut]) or w[0]


_ktv_nm = _ktv_school(_ktv_short) or _ktv_nm

# CONFIRMED CHANGE (requested 12/1: "do something similar for all keys to victory that are created through data ... This
# should be factored into the calculation for ranking"). A data key is about THIS matchup, so it is measured against
# OUR OWN normal: their number is compared with what we usually get / allow, and the key's impact (the "edge size" in
# its priority score) comes from that gap, not from the opponent's number alone. Olivet allowing 37% offensive boards
# is no edge when we get 36% against everyone.
_KTV_MATCHUP_GAP = 5.0          # points of FG% / rebound % / turnover % before a gap is called real


# CONFIRMED CHANGE (12/1, "Do you really think this should be valued where it is?" -- 'Be ready for their after-timeout
# plays' scored 73 off 10 possessions at 1.60 PPP). Before a gap is measured, a small sample is pulled toward that team's own
# normal: _KTV_MU_SHRINK possessions (or attempts) at the team's overall rate are added to it. 10 possessions at 1.60 vs 0.80
# count as 1.20, not 1.60; 100 possessions are hardly moved. The reasoning still prints the raw numbers.
_KTV_MU_SHRINK = int(globals().get("KTV_MU_SHRINK", 0))
# CONFIRMED CHANGE (12/1, reversed the same evening: "NO. 1.60 PPP on 10 possessions against their 0.80 average is a HUGE gap
# and needs to be HIGHER on the ranking"). Small samples are NOT pulled toward normal any more (0 = off); a big gap counts as
# the big gap it is. KTV_MU_SHRINK = 15 in parser_nb brings the pull back.


def _ktv_shr(v, n, base, k=None):
    k = _KTV_MU_SHRINK if k is None else k
    if v is None or base is None or not n or not k:
        return v
    return (v * n + base * k) / (n + k)


def _ktv_clip(x):
    try:
        return max(0.0, min(1.0, float(x)))
    except (TypeError, ValueError):
        return 0.0


def _ktv_chain_type(desc):
    """The play type right after the last player in a Synergy chain ('23 Nathan Richardson > Spot-Up > ...' -> 'Spot-Up')."""
    sg = [x.strip() for x in str(desc).split(" > ")]
    pi = [i for i, x in enumerate(sg) if re.match(r"^\d+\s+\S", x) and not x.startswith(("Make", "Miss"))]
    return sg[pi[-1] + 1] if pi and pi[-1] + 1 < len(sg) else None


_KTV_VS_US = {}


def _ktv_vs_us():
    """How opponents have done AGAINST US this season, by play type: {type: dict(att, made, to, uses)} plus "_all"."""
    if _KTV_VS_US:
        return _KTV_VS_US
    try:
        ev = _ktv_load("uww_pbp_events")
        ev = ev[~ev["team"].astype(str).str.contains("Whitewater", case=False, na=False)
                & ev["event_type"].isin(["made_shot", "missed_shot", "turnover"]) & ev["video_description"].notna()]
        tot = {"att": 0, "made": 0, "to": 0, "uses": 0}
        for d, et in zip(ev["video_description"].astype(str), ev["event_type"]):
            t = _ktv_chain_type(d)
            for key in ([t] if t else []) + ["_all"]:
                r = _KTV_VS_US.setdefault(key, {"att": 0, "made": 0, "to": 0, "uses": 0})
                r["uses"] += 1
                if et == "turnover":
                    r["to"] += 1
                else:
                    r["att"] += 1
                    r["made"] += int(et == "made_shot")
    except Exception:
        pass
    return _KTV_VS_US



# CONFIRMED CHANGE (requested 12/2: "When a play call is listed in the keys to victory, you should be able to click on the
# bullet point and open the synergy edit that shows those plays"). Every sentence a key builds from a known set of plays
# registers those plays here (_ktv_link); the run writes them to uww_ktv_clip_links.csv (sentence -> Synergy play ids) and
# the brief turns each matching bullet into a link that opens Synergy's video player on exactly those plays. A sentence is
# registered from the SAME rows its number was computed from, so the link always shows the plays behind the number.
_KTV_CLIP_LINKS = {}
_KTV_SEASON_CLIPS = {}


def _ktv_link_key(sentence):
    """How a sentence is matched between 83 and the brief: no trailing punctuation, single spaces, lower case."""
    return re.sub(r"\s+", " ", str(sentence or "")).strip().rstrip(".!?;:").strip().lower()


_KTV_SHOT_CLIPS = {}


def _ktv_shot_clips(events):
    """CONFIRMED CHANGE (requested 12/2: "The Keys to Victory for this also needs Synergy plays attached" -- "Attack their
    weakest look": "Teams have shot 48% on it against Olivet"). Play-by-play rows (shots) -> the tagged clips 47 matched them
    to (same game date, the clip's pbp_event_order = the event's event_order, the shooting team on offense), so a sentence
    built from play-by-play shots opens the same plays in Synergy."""
    if "d" not in _KTV_SHOT_CLIPS:
        c = _ktv_this_season(_ktv_load("uww_play_calls"))
        if not c.empty and {"game_date", "pbp_event_order", "synergy_iid", "offense_team"} <= set(c.columns):
            c = c[c["synergy_iid"].notna() & c["pbp_event_order"].notna()].copy()
            c["_gd"] = pd.to_datetime(c["game_date"], errors="coerce").dt.strftime("%Y-%m-%d")
            c["_eo"] = pd.to_numeric(c["pbp_event_order"], errors="coerce")
        else:
            c = pd.DataFrame()
        _KTV_SHOT_CLIPS["d"] = c
    c = _KTV_SHOT_CLIPS["d"]
    if c.empty or events is None or events.empty or not {"game_date", "event_order"} <= set(events.columns):
        return pd.DataFrame()
    e = events.assign(_gd=pd.to_datetime(events["game_date"], errors="coerce").dt.strftime("%Y-%m-%d"),
                      _eo=pd.to_numeric(events["event_order"], errors="coerce"))
    m = e[["_gd", "_eo"] + (["team"] if "team" in e.columns else [])].merge(c, on=["_gd", "_eo"], how="inner")
    if "team" in m.columns:
        # two games on one date can share an event number: the shooting team must be the clip's offense
        _w = m["team"].astype(str).str.lower().map(lambda t: max(re.findall(r"[a-z]+", t) or [""], key=len))
        m = m[[w in o for w, o in zip(_w, m["offense_team"].astype(str).str.lower())]]
    return m


def _ktv_iids(d):
    if d is None or not isinstance(d, pd.DataFrame) or d.empty:
        return []
    if "synergy_iid" not in d.columns:
        d = _ktv_shot_clips(d)            # (12/2) play-by-play rows: through the clips they were matched to
        if d.empty:
            return []
    v = pd.to_numeric(d["synergy_iid"], errors="coerce").dropna().astype("int64").drop_duplicates()
    return [str(x) for x in v]


def _ktv_this_season(d):
    """Rule C1: tables built from tagged clips use this season only (uww_play_calls keeps every season). CONFIRMED BUG
    (fixed 12/2): the "Attack the 2-3 Zone with Flow" key rested on 3 possessions from 11/15/2025 -- last season."""
    try:
        if d is None or d.empty or "game_date" not in d.columns:
            return d
        if "exhibition" in d.columns:      # (12/2) exhibition film never counts (rule C4)
            d = d[~d["exhibition"].astype(str).str.lower().isin(["true", "1"])]
        _gd = pd.to_datetime(d["game_date"], errors="coerce")
        _sy = re.match(r"(\d{4})", str(globals().get("SEASON") or globals().get("SEASON_NOW") or ""))
        _sy = int(_sy.group(1)) if _sy else (int(_gd.max().year) - (0 if _gd.max().month >= 8 else 1) if _gd.notna().any() else None)
        return d[_gd >= pd.Timestamp(f"{_sy}-08-01")] if _sy else d
    except Exception:
        return d


def _ktv_season_clips():
    """This season's offensive possessions (both teams), coaches' play calls -- cached."""
    if "d" in _KTV_SEASON_CLIPS:
        return _KTV_SEASON_CLIPS["d"]
    d = _ktv_load("uww_play_calls")
    try:
        if not d.empty:
            if "possession_side" in d.columns:
                d = d[d["possession_side"].astype(str) != "Defense"]
            if "skipped" in d.columns and _skip_drops():
                d = d[d["skipped"].astype(str).str.lower() != "true"]
            if "call_names_other_team" in d.columns:
                d = d[d["call_names_other_team"].isna()]
            _gd = pd.to_datetime(d["game_date"], errors="coerce")
            _sy = re.match(r"(\d{4})", str(globals().get("SEASON") or globals().get("SEASON_NOW") or ""))
            _sy = int(_sy.group(1)) if _sy else (int(_gd.max().year) - (0 if _gd.max().month >= 8 else 1) if _gd.notna().any() else None)
            if _sy:
                d = d[_gd >= pd.Timestamp(f"{_sy}-08-01")]
    except Exception:
        pass
    _KTV_SEASON_CLIPS["d"] = d
    return d


# CONFIRMED CHANGE (requested 12/4: '"Attack their weakest look" and "Take away their go-to play call" should both be
# related to the Play Calls, Play Call Subcategories, Actions and Players that are in the table below ... We also can't have
# just "Motion", it needs to be combined with something else because that is not something that can be planned for').
# A possession's LOOK = its play call with the coaches' subcategory ("Twins Left"); a call that only says how a team plays
# without a set (KTV_GENERIC_CALLS: Motion, Flow, No Play Call) is joined to its subcategory, else its main action
# ("Motion - Spread", "Motion - Ball Screen"), and with neither it is no look at all -- a bare "Motion" is never named.
def _ktv_nk(x):
    return re.sub(r"[^a-z0-9#]+", "", re.sub(r"\([^)]*\)", " ", str(x).lower()))


def _ktv_txt(v):
    return "" if v is None or (not isinstance(v, str) and pd.isna(v)) or str(v).strip().lower() in ("", "nan", "none", "--") \
        else str(v).strip()


def _ktv_is_generic(call):
    return _ktv_nk(call) in {_ktv_nk(x) for x in (globals().get("KTV_GENERIC_CALLS") or ["Motion", "Flow", "No Play Call"])}


def _ktv_look(r):
    call, sub, act = _ktv_txt(r.get("play_call")), _ktv_txt(r.get("play_call_sub")), _ktv_txt(r.get("primary_action"))
    if not call or _ktv_is_generic(call):
        q = sub or act
        if not q or _ktv_nk(q) in ("offensiverebound", "putback"):
            return None
        return f"{call or 'No play call'} \u2013 {q}"
    if sub and _ktv_nk(sub) not in _ktv_nk(call):
        return f"{call} {sub}"
    return call


def _ktv_looks(d):
    if d is None or not isinstance(d, pd.DataFrame) or d.empty:
        return pd.Series(dtype=object)
    return d.apply(_ktv_look, axis=1)


def _ktv_call_clips(call, ours=True):
    """One play call's possessions this season, ours or the scouted opponent's, matched ignoring case, spacing and
    punctuation (47 merges spellings the same way)."""
    d = _ktv_season_clips()
    if d.empty or "play_call" not in d.columns or "offense_team" not in d.columns:
        return d.iloc[0:0] if isinstance(d, pd.DataFrame) else pd.DataFrame()
    _ot = d["offense_team"].astype(str)
    d = d[_ot.str.contains("Whitewater", case=False, na=False)] if ours else d[_ot == str(_ktv_short)]
    _nk = lambda x: re.sub(r"[^a-z0-9#]+", "", re.sub(r"\([^)]*\)", " ", str(x).lower()))  # noqa: E731
    _m = d["play_call"].map(_nk) == _nk(call)
    if not _m.any() or _ktv_is_generic(call):           # (12/4) a LOOK ("Motion - Spread", "Twins Left")
        _m = _ktv_looks(d).map(lambda v: _nk(v) if v else "") == _nk(call)
    return d[_m]


def _ktv_link_at(sentence, anchor, clips, title=None):
    """(12/7) An arrow INSIDE a sentence, right after `anchor` ("45 shots"): the brief draws it there (87 _ktv_bullet)."""
    ids = _ktv_iids(clips)
    if ids:
        n = int(len(clips)) if isinstance(clips, pd.DataFrame) else len(ids)
        _KTV_CLIP_LINKS[(_ktv_link_key(sentence), str(anchor))] = {
            "sentence": str(sentence).strip(), "iids": " ".join(ids), "plays": len(ids), "possessions": n,
            "title": str(title or sentence)[:80], "anchor": str(anchor)}
    return sentence


_KTV_ACT_NOUN = {"cut": "on cuts", "hand off": "on handoffs", "handoff": "on handoffs", "p&r roll man": "as the roll man",
                 "p&r ball handler": "coming off ball screens", "offensive rebound": "on putbacks", "transition": "in transition",
                 "spot-up": "on spot-ups", "isolation": "in isolation", "iso": "in isolation", "post-up": "on post-ups",
                 "off screen": "coming off screens"}


_KTV_TAKE_HEAD = {"cut": ("Stay attached to {w} on his cuts", "Stay attached to their cutters"),
                  "off screen": ("Chase {w} off screens", "Chase their shooters off screens"),
                  "hand off": ("Stay attached to {w} on handoffs", "Take away their handoffs"),
                  "handoff": ("Stay attached to {w} on handoffs", "Take away their handoffs"),
                  "spot-up": ("Close out on {w} on the catch", "Close out on their spot-up shooters"),
                  "post-up": ("Take away {w}'s post-ups", "Take away their post-ups"),
                  "p&r ball handler": ("Take away {w} coming off ball screens", "Take away their ball-screen handler"),
                  "p&r roll man": ("Take away {w} on the roll", "Take away their roll man"),
                  "isolation": ("Wall up {w} in isolation", "Wall up their isolations"),
                  "iso": ("Wall up {w} in isolation", "Wall up their isolations"),
                  "offensive rebound": ("Box out {w}", "Keep them off the offensive glass"),
                  "putback": ("Box out {w}", "Keep them off the offensive glass")}


def _ktv_takeaway_head(action, pc, nn, d):
    """(12/10) the headline of one take-away action key: the man who takes a third or more of those shots and makes them at the
    action's rate (5 points of slack) is named, else the action is."""
    a = str(action).strip().lower()
    named, plain = _KTV_TAKE_HEAD.get(a, ("Take away {w} on the " + a, "Take away their " + a))
    try:
        pl = (d[4] or {}) if d else {}
        if pl:
            p0, (a0, m0) = max(pl.items(), key=lambda kv: kv[1][0])
            if a0 >= int(nn) / 3.0 and 100 * m0 / max(a0, 1) >= float(pc) - 5:
                return named.format(w=uww_surname(str(p0)))
    except Exception:
        pass
    return plain


def _ktv_dir(v, b, nd=2):
    """CONFIRMED CHANGE (requested 12/12: "I like all of those changes" -- the Cal Lutheran Intangibles review)
    'above' / 'below', or 'the same as' when the two agree to the shown precision (Cal Lutheran's "0.79, above their 0.79")."""
    try:
        if round(float(v), nd) == round(float(b), nd):
            return "the same as"
        return "above" if float(v) > float(b) else "below"
    except (TypeError, ValueError):
        return ""


def _ktv_vs(v, b, who="their"):
    """(12/7) 'well above their 0.95 average' / 'below our 0.86 average' -- the newer keys' comparison."""
    try:
        d = float(v) - float(b)
    except (TypeError, ValueError):
        return ""
    if round(float(v), 2) == round(float(b), 2):
        return f"the same as {who} {float(b):.2f} average"
    return f"{'well ' if abs(d) >= 0.25 else ''}{'above' if d >= 0 else 'below'} {who} {float(b):.2f} average"


# CONFIRMED CHANGE (requested 12/19: "Yes, make all those changes" -- the Coe before/after: rate first, one thing per sentence, "against" in place of "above their X average")
# CONFIRMED BUG (fixed 12/23, the St. Norbert brief: "Stuckey makes 50% of his threes (13 of 26), against St. Four or five of
# their players ... Norbert's 41% as a team.") -- every sentence split in this file now skips "St." / "Mt." / "Jr." / "Sr." / "vs."
def _ktv_share(c, n):
    """'a third of them (45 of 137)' when the share is a round one, else '(45 of 137)'. Keeps the '(c of n' link anchor."""
    try:
        r = float(c) / float(n)
    except (TypeError, ValueError, ZeroDivisionError):
        return f" ({c} of {n})"
    for v, w in ((1.0, "all"), (0.5, "half"), (1 / 3, "a third"), (0.25, "a quarter"), (2 / 3, "two thirds"), (0.75, "three quarters")):
        if abs(r - v) <= 0.03:
            return f": {w} of them ({c} of {n})"
    return f" ({c} of {n})"         # (12/23: "Cox finishes the most: (18 of 101)" read as a stray bracket -- the colon only with a share word)


def _ktv_against(v, b, who="their", tail=""):
    """'against their 1.02 average on shots' -- the rate comes first and the comparison second, with no direction word to
    disagree with the numbers. 87b's one-average rule reads 'against' too."""
    try:
        return f"against {who} {float(b):.2f} average{tail}"
    except (TypeError, ValueError):
        return ""


def _ktv_uww_card(level, name_rx):
    """CONFIRMED CHANGE (requested 12/23: "Yes do all of those" -- the UWW offense cards and their keys printed two numbers for
    one thing: Clutch 0.96 PPP (49) v "Late and close" 1.00 (53); Tempo 1.05 (83) v "Run after our stops" 1.06 (106)).
    Our OWN side of such a key prints the number the card prints: uww_play_call_summary, side UWW, our offense, this opponent's
    brief, the level / name given -> (ppp, uses), or None when the card has no such row."""
    try:
        t = _ktv_load("uww_play_call_summary")
        if t is None or t.empty:
            return None
        t = t[(t["side"].astype(str) == "UWW") & (t["level"].astype(str) == level)]
        if "possession_side" in t.columns:
            t = t[t["possession_side"].astype(str) != "Defense"]
        if "scouted_opponent" in t.columns and _ktv_short:
            t = t[t["scouted_opponent"].astype(str) == str(_ktv_short)]
        t = t[t["name"].astype(str).str.contains(name_rx, regex=True, case=False, na=False)]
        if t.empty:
            return None
        r = t.sort_values("uses", ascending=False).iloc[0]
        u, p = int(pd.to_numeric(r["uses"], errors="coerce") or 0), pd.to_numeric(r["ppp"], errors="coerce")
        return (float(p), u) if u and pd.notna(p) else None
    except Exception:
        return None


def _ktv_links_at(sentence, pairs, title=None):
    """CONFIRMED CHANGE (requested 12/7: "Include those other arrows throughout our current keys to victory"). Several arrows
    inside one sentence, one per item it lists: pairs = [(anchor, rows), ...]; an anchor is the text the arrow follows
    ("Dugener 11 shots (6 made", "Set #1 (4x"). `sentence` can be a fragment of the final sentence -- the brief matches it
    inside the bullet. Returns the sentence unchanged."""
    for a, rows in pairs:
        if a and rows is not None and len(rows):
            _ktv_link_at(sentence, a, rows, (f"{title} - " if title else "") + str(a).strip("( "))
    return sentence


def _ktv_link(sentence, clips=None, title=None):
    """Register the plays behind one bullet. Returns the sentence unchanged, so it can wrap any sentence in place."""
    ids = _ktv_iids(clips)
    if ids:
        k = _ktv_link_key(sentence)
        n = int(len(clips)) if isinstance(clips, pd.DataFrame) else len(ids)
        _KTV_CLIP_LINKS[k] = {"sentence": str(sentence).strip(), "iids": " ".join(ids), "plays": len(ids),
                              "possessions": n, "title": str(title or sentence)[:80]}
    return sentence


# CONFIRMED CHANGE (requested 12/2: "All of these and other offensive keys to victory need to include if there are certain
# related play calls, actions or players that are statistically better than others"). For the slice of OUR offense a key is
# about (cuts, against the zone, early in the clock, after timeouts...), the play calls, actions and finishers that score
# clearly better than that slice's own average. "Clearly": _KTV_WITHIN_MIN uses and _KTV_WITHIN_MARGIN above the slice.
_KTV_WITHIN_MIN = 3
_KTV_WITHIN_MARGIN_PPP = 0.15
_KTV_WITHIN_MARGIN_FG = 10.0
_KTV_OUR_CLIPS = {}


def _ktv_our_clips():
    """Our offensive clips this season with points (_pts) -- cached."""
    if "d" in _KTV_OUR_CLIPS:
        return _KTV_OUR_CLIPS["d"]
    d = pd.DataFrame()
    try:
        d = _ktv_this_season(_ktv_load("uww_play_calls"))      # (12/2) also drops exhibition film
        d = d[d["offense_team"].astype(str).str.contains("Whitewater", case=False, na=False)].copy()
        d["_pts"] = pd.to_numeric(d["points"], errors="coerce")
        d = d[d["_pts"].notna()]
        if "skipped" in d.columns and _skip_drops():
            d = d[d["skipped"].astype(str).str.lower() != "true"]
        _gd = pd.to_datetime(d["game_date"], errors="coerce")
        _sy = re.match(r"(\d{4})", str(globals().get("SEASON") or globals().get("SEASON_NOW") or ""))
        _sy = int(_sy.group(1)) if _sy else (int(_gd.max().year) - (0 if _gd.max().month >= 8 else 1) if _gd.notna().any() else None)
        if _sy:
            d = d[_gd >= pd.Timestamp(f"{_sy}-08-01")]
    except Exception:
        d = pd.DataFrame()
    _KTV_OUR_CLIPS["d"] = d
    return d


_KTV_WITHIN_SKIP = {"", "nan", "none", "no play call", "unknown", "--", "no action", "no action tagged"}


def _ktv_best_within(d, what="here", top=4, min_n=None, show_n=False):
    """Sentences, one per name, best first: the play calls / actions / finishers that beat this slice's own PPP.
    CONFIRMED CHANGE (requested 12/2): worded "Madson scores 0.36 PPP more (1.24) than our average early in the shot clock."
    -- the gap first, then the number -- not a list against a team figure."""
    if d is None or len(d) < 2 * _KTV_WITHIN_MIN:
        return []
    base = float(d["_pts"].mean())
    _oob = "inbounds" in str(what).lower()
    cand = []
    _seen_sets = set()          # (12/5) a call and its action on the very same possessions are one finding, not two
    for col in ("play_call", "primary_action", "player"):
        if col not in d.columns:
            continue
        x = d
        if col == "play_call":                           # (12/4) the look, never a bare Motion
            x = d.assign(play_call=_ktv_looks(d))
            x = x[x["play_call"].notna()]
        x = x[~x[col].astype(str).str.strip().str.lower().isin(_KTV_WITHIN_SKIP)]
        # an inbounds call is not a half-court call, and a putback is not an action anyone calls
        if col == "play_call" and not _oob:
            x = x[~x[col].astype(str).str.strip().str.lower().str.match(r"^(blob|slob|elob)\b")]
        if col == "primary_action":
            x = x[~x[col].astype(str).str.strip().str.lower().isin({"offensive rebound", "putback", "put back"})]
        g = x.groupby(x[col].astype(str).str.strip())["_pts"].agg(["mean", "count"])
        g = g[(g["count"] >= (min_n or _KTV_WITHIN_MIN)) & (g["mean"] >= base + _KTV_WITHIN_MARGIN_PPP)].sort_values("mean", ascending=False).head(2)
        for i, r in g.iterrows():
            _set = frozenset(x[x[col].astype(str).str.strip() == str(i)].index)
            if _set in _seen_sets:
                continue
            _seen_sets.add(_set)
            nm = uww_surname(str(i)) if col == "player" else str(i)
            if col == "player" and "offense_lineup" in d.columns:
                # (12/2) "Mcewen" in the clip's player cell, "McEwen" on the roster: the lineup spelling wins
                _mx = re.search(r"\b(" + re.escape(nm) + r")\b", " ".join(d["offense_lineup"].dropna().astype(str).unique()[:50]), re.I)
                nm = _mx.group(1) if _mx else nm
            if col == "play_call":       # our Synergy-style titles: "Motion - Zoom" / "Motion-ds-rhino" -> "Motion (Zoom)" / "Motion (ds, rhino)"
                _mm = re.match(r"(?i)^motion\s*-\s*(.+)$", nm)
                if _mm:
                    nm = "Motion (" + ", ".join(p.strip() for p in re.split(r"\s*-\s*", _mm.group(1)) if p.strip()) + ")"
            if col == "primary_action":
                nm = f"the {nm}"
            _txt = (f"{nm} scores {float(r['mean']) - base:.2f} PPP more ({r['mean']:.2f}"
                    + (f", {int(r['count'])} Poss" if show_n else "") + f") than our average {what}")
            _txt = _txt[:1].upper() + _txt[1:]
            # (12/2) the plays behind this sentence, for the brief's link to Synergy
            _ktv_link(_txt, x[x[col].astype(str).str.strip() == str(i)], f"{nm} {what}")
            cand.append((float(r["mean"]) - base, _txt))
    return [t for _, t in sorted(cand, key=lambda z: -z[0])[:top]]


def _ktv_tr_hurt(d, base, theirs):
    """(2027-01-01) [(player, PPP, possessions, rows)] -- up to two who score best on the break: KTV_TR_MIN_TRIPS (8)+ trips at the
    team's own transition rate or better, most points first; an opponent out of their rotation is never named."""
    if d is None or not len(d) or "player" not in d.columns or base is None:
        return []
    v = d["player"].fillna("").astype(str).str.strip()
    out = []
    for n_, x in d[~v.str.lower().isin(_KTV_WITHIN_SKIP | {"", "nan", "none"})].groupby(v):
        if len(x) >= int(globals().get("KTV_TR_MIN_TRIPS", 8)) and x["_pts"].mean() >= base and (not theirs or _ktv_in_rotation(n_)):
            out.append((n_, float(x["_pts"].mean()), len(x), x))
    return sorted(out, key=lambda z: -z[1] * z[2])[:2]


def _ktv_best_list(d, min_n=5, top=3):
    """(12/7) [(name, PPP, possessions, rows)] -- the looks, actions and finishers in this slice of OUR possessions that score
    _KTV_WITHIN_MARGIN_PPP (0.15)+ over the slice, ranked pulled toward it (5 possessions at its average added)."""
    min_n = max(int(min_n), int(globals().get("KTV_BEST_MIN_POSS", 8)))   # (12/12) "Lukenbill (1.40 PPP, 5 Poss)" next to 19
    if d is None or len(d) < 2 * min_n or "_pts" not in d.columns:
        return []
    base = float(d["_pts"].mean())
    out = []
    for col in ("play_call", "primary_action", "player"):
        if col not in d.columns:
            continue
        x = d.assign(play_call=_ktv_looks(d)) if col == "play_call" else d
        v = x[col].astype(str).str.strip()
        ok = ~v.str.lower().isin(_KTV_WITHIN_SKIP | {"none", "nan"})
        if col == "play_call":
            ok &= ~v.str.lower().str.contains(r"^(?:no play call|blob|slob|elob)\b", regex=True)
        if col == "primary_action":
            ok &= ~v.str.lower().isin({"offensive rebound", "putback", "put back"})
        g = x[ok].groupby(v[ok])["_pts"].agg(["mean", "count"])
        g = g[(g["count"] >= min_n) & (g["mean"] >= base + _KTV_WITHIN_MARGIN_PPP)]
        for nm_, r in g.iterrows():
            lab = uww_surname(nm_) if col == "player" else (f"the {nm_}" if col == "primary_action" else nm_)
            out.append((lab, float(r["mean"]), int(r["count"]), d.loc[v[ok][v[ok] == nm_].index]))
    out.sort(key=lambda z: -(z[1] * z[2] + base * 5) / (z[2] + 5))
    _seen, _keep = set(), []
    for z in out:                       # (12/7) "Motion - Rhino" and "the Rhino" were the same 3 possessions, listed twice
        _ix = frozenset(z[3].index)
        if _ix in _seen:
            continue
        _seen.add(_ix)
        _keep.append(z)
    return _keep[:top]


def _ktv_best_line(lead, items, title):
    """'Our best early in the clock: Secondary (1.33 PPP, 6 Poss▶), Castillo (...)' -- one arrow per item."""
    if not items:
        return ""
    sx = lead + ": " + _ktv_and([f"{n} ({p:.2f} PPP, {k} Poss)" for n, p, k, _r in items])
    _ktv_links_at(sx, [(f"{n} ({p:.2f} PPP, {k} Poss", r_) for n, p, k, r_ in items], title)
    return sx + "."


def _ktv_best_shots(s, what="on it", top=3):
    """The same for a set of our SHOTS from the play-by-play (needs _make): "Madson shoots 11% better (75%) than our average on it"."""
    if s is None or len(s) < 2 * _KTV_WITHIN_MIN or "_make" not in s.columns:
        return []
    base = 100 * float(s["_make"].mean())
    cand = []
    for col in ("player", "play_call", "primary_action"):
        if col not in s.columns:
            continue
        x = s
        if col == "play_call":                           # (12/4) the look, never a bare Motion
            x = s.assign(play_call=_ktv_looks(s))
            x = x[x["play_call"].notna()]
        x = x[~x[col].astype(str).str.strip().str.lower().isin(_KTV_WITHIN_SKIP)]
        g = x.groupby(x[col].astype(str).str.strip())["_make"].agg(["mean", "count"])
        g = g[(g["count"] >= _KTV_WITHIN_MIN) & (100 * g["mean"] >= base + _KTV_WITHIN_MARGIN_FG)].sort_values("mean", ascending=False).head(2)
        for i, r in g.iterrows():
            nm = uww_surname(str(i)) if col == "player" else str(i)
            verb = "shoots" if col == "player" else "has shot"
            _txt = (f"{nm} {verb} {100 * r['mean'] - base:.0f}% better ({100 * r['mean']:.0f}%) "
                    f"than our average {what}")
            _sub = x[x[col].astype(str).str.strip() == str(i)]
            if col == "play_call" and "synergy_iid" not in _sub.columns:
                _sub = _ktv_call_clips(i, ours=True)          # the shots have no Synergy id: the call's plays do
            _ktv_link(_txt, _sub, f"{nm} {what}")
            cand.append((100 * r["mean"] - base, _ktv_src(_txt, "Film: our tagged shots")))
    return [t for _, t in sorted(cand, key=lambda z: -z[0])[:top]]


# CONFIRMED CHANGE (requested 12/2: "make sure that you are generalizing all of the things we are talking about instead of
# hard coding them specifically to the examples I'm giving"). One way to state the opponent's base defense, used by every
# key that rests on it, for any defense (zone, man, press-into-zone ...), and one way to fold a staff strength into a
# key's first sentence, for any strength on any topic.
def _ktv_base_defense():
    """(defense name, percent of the time) from uww_opp_defense, either text format; (None, None) when not tagged."""
    try:
        od = _ktv_load("uww_opp_defense")
        od = od[(od["opponent"].astype(str) == str(_ktv_short))
                & (~od["is_sample"].astype(str).str.lower().isin(["true", "1"]))] if not od.empty else od
        b = str(od[od["item"].astype(str).str.contains("Base", case=False)]["what_they_do"].iloc[0]) if len(od) else ""
    except Exception:
        b = ""
    m = re.match(r"\s*(\d+)% of the time,\s*([^;(]+?)\s*(?:\(|;|$)", b) or None
    if m:
        return m.group(2).strip(), int(m.group(1))
    m = re.match(r"\s*([^;]+?)\s+on\s+(\d+)%", b)
    return (m.group(1).strip(), int(m.group(2))) if m else (None, None)


def _ktv_base_def_sentence():
    """'Olivet plays 2-3 Zone 92% of the time on defense' (rule D6) -- '' when their defense is not tagged."""
    nm, pct = _ktv_base_defense()
    if not (nm and pct is not None):
        return ""
    _n = None
    try:
        od = _ktv_load("uww_opp_defense")
        od = od[(od["opponent"].astype(str) == str(_ktv_short)) & od["item"].astype(str).str.contains("Base", case=False)]
        _mn = re.search(r"\((\d+)\s*Poss", str(od["what_they_do"].iloc[0])) if len(od) else None
        _n = int(_mn.group(1)) if _mn else None
    except Exception:
        pass
    # (12/29, River Falls: "plays Man-to-Man 100% of the time" with 286 of 575 defensive possessions untagged) the share is of the
    # TAGGED possessions, and says so when under KTV_BASE_DEF_MIN_TAGGED (75%) of them are tagged
    try:
        _dp = _ktv_all_poss()
        _all_n = int((_dp["defense_team"].astype(str) == str(_ktv_short)).sum())
    except Exception:
        _all_n = 0
    if _n and _all_n and _n < float(globals().get("KTV_BASE_DEF_MIN_TAGGED", 0.75)) * _all_n:
        return _ktv_src(f"{_ktv_nm} plays {nm} on {pct}% of the defensive possessions tagged so far ({_n} tagged, {_all_n - _n} not)",
                        f"Film Tagging: the defense coaches tagged on {_ktv_nm}'s defensive possessions")
    return _ktv_src(f"{_ktv_nm} plays {nm} {pct}% of the time on defense",
                    "Film Tagging: the defense coaches tagged on " + (f"{_n} of " if _n else "") + f"{_ktv_nm}'s defensive possessions")


def _ktv_def_family():
    """'zone' / 'man' / None for their base defense."""
    nm, _ = _ktv_base_defense()
    low = str(nm or "").lower()
    return "zone" if "zone" in low else ("man" if "man" in low else None)


_KTV_STRENGTH_FILLER = {"opponent", "strength", "defense", "defence", "offense", "offence", "offensive", "defensive", "team",
                        "their", "the", "and", "very", "good", "great", "strong", "with", "of", "in", "on", "a", "an"}
# the words each topic is ABOUT, so a strength that names the topic ("TRANSITION!!!") is not read as a description
_KTV_TOPIC_WORDS = {"tempo": ("tempo", "pace", "transition", "fast", "break", "push"), "zone": ("zone",),
                    "perimeter": ("three", "threes", "3-point", "three-point", "shooting", "shooters", "perimeter"),
                    "rebounding": ("rebound", "rebounding", "rebounds", "glass", "boards"), "paint": ("paint", "drive", "drives", "rim"),
                    "free-throws": ("free", "throw", "throws", "line"), "pressure": ("pressure", "press", "turnovers", "trap"),
                    "ball-movement": ("ball", "movement", "passing", "unselfish", "assists"), "timeouts": ("timeout", "timeouts"),
                    "inbounds": ("inbounds", "blob", "slob"), "shot-clock": ("clock",)}


def _ktv_strength_clause(strength, first_sentence, topic_words=(), whole=""):
    """What a staff strength adds to a key's first sentence, in plain words, and nothing it already says.
    The words of the strength that are not about the topic ("Active" in "Active 2-3 Zone Defense") become "and they are
    active"; a strength that only names the topic ("TRANSITION!!!") becomes "and the coaches list transition as a strength".
    Exclamation marks in the staff's note read as emphasis: "very"."""
    t = re.sub(r"(?i)^opponent strength:\s*", "", str(strength or "")).strip()
    if not t:
        return ""
    emph = "!" in t
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z\-]*", t)]
    # everything the key already says (headline and all its sentences) counts as said, so a strength word that is the
    # key's own subject ("transition") is never turned into an adjective
    have = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z\-]*", str(first_sentence) + " " + str(whole))} | {w.lower() for w in topic_words}
    new = [w for w in words if w.lower() not in have and w.lower() not in _KTV_STRENGTH_FILLER and not re.match(r"\d", w)]
    # one describing word left ("Active", "Aggressive", "Physical") reads as "and they are (very) active"; anything longer
    # is quoted whole as a strength, which is grammatical for any phrase ("deep, physical rotation")
    if len(new) == 1:
        return f" and they are {'very ' if emph else ''}{new[0].lower()}"
    if not new:
        core = re.sub(r"[!.]+", "", t).strip().lower()
        if core and core not in str(first_sentence).lower():
            return _ktv_strength_phrase(core)
        return ""
    return _ktv_strength_phrase(re.sub(r'[!.]+', '', t).strip().lower())


def _ktv_strength_phrase(core):
    """(12/10) "the coaches' report lists them as a good rebounding team on both ends" -- a strength that describes the team
    reads as what they are; anything else is quoted as a strength. (It was "the coaches list good rebounding team ...")."""
    core = str(core).strip()
    core = re.sub(r"\b(ft|fts|ppp|ato|blob|slob|dho|pnr)\b", lambda m_: m_.group(1).upper().replace("FTS", "FTs"), core)   # (12/12) "FT line", not "ft line"
    if re.search(r"\bteam\b", core):
        return f" and the coaches' report lists them as {'an' if core[:1] in 'aeiou' else 'a'} {core}"
    return f" and the coaches' report lists {core} as a strength"


# CONFIRMED CHANGE (requested 12/2: "These need additional information as bullet points as to how to best exploit their lineups
# and why we should use our lineups"). The lineup keys (attack their combo, counter with our five, feature our trio, the
# late-game foul list) get the tagged-film numbers with those players on the floor: what the unit scores and allows against its
# team's own average, what has scored best against / with it, and -- for the late-game list -- how often those players are on
# the floor in the last five minutes of close games. Only numbers that point the key's way are printed (rule A15); every PPP
# sentence opens its plays in Synergy (rule A14).
_KTV_ALL_POSS = {}
_KTV_LU_MIN_POSS = int(globals().get("KTV_LINEUP_MIN_POSS", 5))
_KTV_LU_MIN_GAP = float(globals().get("KTV_LINEUP_MIN_GAP_PPP", 0.05))   # "0.77 against 0.80" is not a difference worth a bullet


def _ktv_all_poss():
    """Every tagged possession this season with points (both teams, both ends) -- cached."""
    if "d" in _KTV_ALL_POSS:
        return _KTV_ALL_POSS["d"]
    d = _ktv_pool_plus(_ktv_this_season(_ktv_load("uww_play_calls")))           # (12/17) + their Synergy-only games
    try:
        d = d[uww_is_possession(d)].copy()           # (12/6) the shared possession rule -- "overall" = team_baselines
        d["_pts"] = pd.to_numeric(d["points"], errors="coerce")
        if "skipped" in d.columns and _skip_drops():
            d = d[d["skipped"].astype(str).str.lower() != "true"]
    except Exception:
        d = pd.DataFrame()
    _KTV_ALL_POSS["d"] = d
    # (12/29) the four averages every key uses, for the brief's offense cards ("our offense average is printed as 0.85, 0.87")
    try:
        _w = lambda c_: d[c_].astype(str).str.contains("Whitewater", case=False, na=False)            # noqa: E731
        _t = lambda c_: d[c_].astype(str) == str(_ktv_short)                                          # noqa: E731
        globals()["_KTV_AVG"] = {"short": str(_ktv_short), "UWW": float(d[_w("offense_team")]["_pts"].mean()),
                                 "Opponent": float(d[_t("offense_team")]["_pts"].mean())}
    except Exception:
        globals()["_KTV_AVG"] = {}
    return d


def _ktv_on_floor(players, end="off", us=True):
    """(possessions with every one of `players` on the floor, all of that team's possessions on that end)."""
    d = _ktv_all_poss()
    tc, lc = ("offense_team", "offense_lineup") if end == "off" else ("defense_team", "defense_lineup")
    if d.empty or tc not in d.columns or lc not in d.columns:
        return d.iloc[0:0] if isinstance(d, pd.DataFrame) else pd.DataFrame(), d
    t = d[tc].astype(str)
    d = d[t.str.contains("Whitewater", case=False, na=False)] if us else d[t == str(_ktv_short)]
    lu = d[lc].astype(str).str.lower()
    m = pd.Series(True, index=d.index)
    for p in players:
        m &= lu.str.contains(re.escape(str(p).strip().lower()), regex=True)
    return d[m], d


def _ktv_lineup_bullets(players, us=True, label=None):
    """The sentences that say what a unit does on the floor. us=True: OUR unit, printed where it is better than our average
    (why to use it). us=False: THEIR unit, printed where it is worse than their average (how to exploit it)."""
    out = []
    nm_us, nm_them = "we", _ktv_nm
    lab = label or ("this five" if len(players) >= 5 else "all three")
    lab_c = lab[:1].upper() + lab[1:]
    tail_best = []
    for end in ("off", "def"):
        on, allp = _ktv_on_floor(players, end, us)
        if len(on) < _KTV_LU_MIN_POSS or not len(allp):
            continue
        v, v0 = float(on["_pts"].mean()), float(allp["_pts"].mean())
        if us and end == "off":
            # what scores best with OUR unit on the floor -- worth knowing whatever its overall rate (12/7: one line, with samples)
            out_best = [x_ for x_ in [_ktv_best_line(f"Our best with {lab} on the floor", _ktv_best_list(on, min_n=_KTV_WITHIN_MIN), lab_c)] if x_]
        else:
            out_best = []
        good_for_us = (v > v0) if (end == "off") == us else (v < v0)
        if not good_for_us or abs(v - v0) < _KTV_LU_MIN_GAP:
            tail_best += out_best
            continue
        # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
        if us:
            verb = "we score" if end == "off" else "we give up"
            snt = f"With {lab} on the floor {verb} {v:.2f} PPP ({len(on)} Poss), {_ktv_vs(v, v0, 'our')}."
        else:
            verb = "score" if end == "off" else "give up"
            snt = f"With {lab} on the floor, {nm_them} {verb} {v:.2f} PPP ({len(on)} Poss), {_ktv_vs(v, v0)}."
        out.append(_ktv_links_at(snt, [(f"({len(on)} Poss", on)], f"{lab_c} on the floor"))
        if not us and end == "def":
            # what has scored best against their unit: actions only (other teams' play calls and players mean nothing here)
            x = on[~on.get("primary_action", pd.Series("", index=on.index)).astype(str).str.strip().str.lower()
                   .isin(_KTV_WITHIN_SKIP | {"offensive rebound", "putback", "put back"})] if "primary_action" in on.columns else on.iloc[0:0]
            if len(x):
                g = x.groupby(x["primary_action"].astype(str).str.strip())["_pts"].agg(["mean", "count"])
                g = g[(g["count"] >= _KTV_WITHIN_MIN) & (g["mean"] >= v + _KTV_WITHIN_MARGIN_PPP)].sort_values("mean", ascending=False).head(2)
                for a_, r_ in g.iterrows():
                    t_ = (f"Teams score {r_['mean']:.2f} PPP on the {a_} against {lab} ({int(r_['count'])} Poss), "
                          f"above the {v:.2f} they give up on everything else.")
                    out.append(_ktv_links_at(t_, [(f"({int(r_['count'])} Poss", x[x["primary_action"].astype(str).str.strip() == a_])], f"{a_} against {lab}"))
        tail_best += out_best
    return out + tail_best            # (12/7) the unit's own numbers first, then what scores best with it


# CONFIRMED CHANGE (12/6, requested: "When we are recommending attacking a combo, we need to talk about what they have been bad at
# and how we can actually attack them"). For one of THEIR units (a 3-man combo or a five), from every possession on film with all
# of them on the floor, for any opponent:
#   bad at, defense   what they allow against their own defense's average; the play types teams score best on against them
#                     (KTV_UNIT_MIN (3)+ possessions, 0.15+ PPP over that average); turnovers they don't force (5+ points under)
#   bad at, offense   what they score against their own offense's average; their turnover rate (5+ points over); their worst
#                     play types; the defense family that has hurt them most
#   how to attack     each weak play type paired with what WE score on that play type and who finishes it for us; the defense
#                     that hurt them, when it is one we play; pressure when they turn it over
# Returns (sentences, short "how" phrases for the headline).
_KTV_UNIT_MIN = int(globals().get("KTV_UNIT_MIN", 8))     # (12/10) was 3: a unit's "teams score 2.33 on the ball screen (3 Poss)"
                                                          # was the whole case for "go at the ball screen"


# CONFIRMED CHANGE (requested 12/10: "Yes, do those changes" -- personnel keys weighed by how much of the game they touch)
# A lineup or combo key's size of the edge is scaled by how many minutes a game the unit plays: KTV_UNIT_FULL_MPG (10)+
# minutes a game counts in full, less in proportion (never under 0.15). Alma's worst five (-15 in 14 minutes over 8
# games, under 2 a game) had scored 98 -- second on the whole list -- on a unit we would see for a couple of minutes.
def _ktv_team_games(ours):
    try:
        if ours:
            b = _ktv_load("uww_pbp_box_score")
            b = b[b["team"].astype(str).str.contains("Whitewater", case=False, na=False)]
        else:
            b = _ktv_load("uww_opponent_prior_games_box_score")
            b = b[b["team"].astype(str) == str(_ktv_short)]
        return max(1, int(b["game_date"].nunique())) if len(b) else 1
    except Exception:
        return 1


def _ktv_unit_w(minutes, ours):
    """(weight 0.15-1, minutes a game, games) for a unit with `minutes` together this season."""
    g = _ktv_team_games(ours)
    mpg = float(minutes or 0) / g
    return max(0.15, min(1.0, mpg / float(globals().get("KTV_UNIT_FULL_MPG", 10)))), mpg, g


def _ktv_unit_ev(w, mpg, g):
    return f"\nPlaying time: {mpg:.1f} minutes a game together over {g} games -- the size of the edge counts {w:.2f} of it"


def _ktv_lu_pick(units, kind):
    """CONFIRMED CHANGE (12/16, requested: "Build all of it" -- the lineup review: "a lineup key needs about 8 or more minutes a
    game. When the most-used unit qualifies with a clear margin, it leads."). Their units that play KTV_LU_MIN_MPG (8)+ minutes a
    game together; the most-used of them leads when its margin per 40 is KTV_LU_CLEAR_PER40 (8)+ either way, otherwise the worst
    margin among them does. Returns (rows, how) -- rows best first, how = "most-used bad" / "most-used good" / "worst" -- or
    (empty, "")."""
    if units is None or units.empty or not {"MIN", "+/-"} <= set(units.columns):
        return units.iloc[0:0] if units is not None else pd.DataFrame(), ""
    g = _ktv_team_games(False)
    u = units[units["MIN"] >= float(globals().get("KTV_LU_MIN_MPG", 8.0)) * g].copy()
    if u.empty:
        return u, ""
    u["_p40"] = u["+/-"] * 40.0 / u["MIN"].replace(0, float("nan"))
    clear = float(globals().get("KTV_LU_CLEAR_PER40", 8.0))
    top = u.sort_values("MIN", ascending=False).iloc[0]
    if top["_p40"] <= -clear:
        return pd.concat([u.loc[[top.name]], u.drop(index=top.name)[u.drop(index=top.name)["+/-"] < 0].nsmallest(2, "+/-")]), "most-used bad"
    if top["_p40"] >= clear:
        return u.loc[[top.name]], "most-used good"
    w = u[u["+/-"] < 0].nsmallest(3, "+/-")
    return w, ("worst" if len(w) else "")


def _ktv_lu_why(r, kind, how):
    """The key's first sentence for the unit _ktv_lu_pick chose."""
    g = _ktv_team_games(False)
    unit = "five" if kind == "five" else "trio"
    share = 100 * float(r["MIN"]) / (40.0 * g) if g else 0
    if how.startswith("most-used"):
        return (f"This is their most-used {unit}: {float(r['MIN']) / g:.1f} minutes a game together ({share:.0f}% of their floor "
                f"time), and they are {float(r['+/-']):+.0f} in {float(r['MIN']):.0f} minutes.")
    return (f"This is their worst {unit} by margin among those that play {float(globals().get('KTV_LU_MIN_MPG', 8.0)):.0f}+ "
            f"minutes a game together ({float(r['+/-']):+.0f} in {float(r['MIN']):.0f} minutes).")
_KTV_PT_SAY = {"p&r roll man": "the roll man", "p&r ball handler": "the ball screen", "spot-up": "spot-ups", "post-up": "post-ups",
               "cut": "cuts", "transition": "transition", "iso": "isolation", "isolation": "isolation", "hand off": "handoffs",
               "off screen": "off-ball screens", "offensive rebound": "the offensive glass", "putback": "the offensive glass"}


_KTV_FAM_SAY = {"press": "a press", "zone": "a zone", "man-to-man": "man-to-man"}


def _ktv_ptype(sy):
    p_ = [x.strip() for x in str(sy).split(">")]
    v_ = p_[1] if len(p_) > 1 and re.match(r"^\d+\s", p_[0]) else p_[0]
    return "" if re.search(r"non possession|no play type|^nan$|^$", v_, re.I) else v_


def _ktv_attack_unit(players, label):
    out, how = [], []
    lab_c = label[:1].upper() + label[1:]
    _isT = lambda s: s.astype(str).str.strip().str.lower().isin(["true", "1", "1.0", "yes"])  # noqa: E731
    _res = lambda d: d["result"].astype(str).str.lower() if "result" in d.columns else pd.Series("", index=d.index)  # noqa: E731
    # --- their defense with the unit on ---
    on_d, all_d = _ktv_on_floor(players, "def", us=False)
    weak_pt = []
    if len(on_d) >= _KTV_LU_MIN_POSS and len(all_d):
        v, v0 = float(on_d["_pts"].mean()), float(all_d["_pts"].mean())
        # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
        out.append(_ktv_links_at(f"With {label} on the floor, {_ktv_nm} give up {v:.2f} PPP ({len(on_d)} Poss), {_ktv_vs(v, v0)}.",
                                 [(f"({len(on_d)} Poss", on_d)], f"{lab_c} on defense"))
        if "synergy_string" in on_d.columns and v >= v0 + 0.05:    # (12/6) only a unit that is worse on defense has a spot to attack
            _pt = on_d["synergy_string"].map(_ktv_ptype)
            g = on_d.assign(_pt=_pt)[_pt != ""].groupby("_pt")["_pts"].agg(["mean", "count"])
            g = g[(g["count"] >= _KTV_UNIT_MIN) & (g["mean"] >= v0 + 0.15)].sort_values(["mean", "count"], ascending=False).head(2)
            for k, r in g.iterrows():
                weak_pt.append(k)
                out.append(_ktv_links_at(f"Teams score {r['mean']:.2f} PPP on {_KTV_PT_SAY.get(k.lower(), k)} against them ({int(r['count'])} Poss).",
                                         [(f"({int(r['count'])} Poss", on_d[_pt == k])], f"{k} against {label}"))
        _tf, _ta = 100 * _res(on_d).str.contains("turnover").mean(), 100 * _res(all_d).str.contains("turnover").mean()
        if _ta - _tf >= 5:
            out.append(f"They force turnovers on only {_tf:.0f}% of possessions together, against {_ta:.0f}% for their defense overall.")
    # --- their offense with the unit on ---
    on_o, all_o = _ktv_on_floor(players, "off", us=False)
    fam_bad, to_bad = None, False
    if len(on_o) >= _KTV_LU_MIN_POSS and len(all_o):
        v, v0 = float(on_o["_pts"].mean()), float(all_o["_pts"].mean())
        out.append(_ktv_links_at(f"On offense they score {v:.2f} PPP ({len(on_o)} Poss), {_ktv_vs(v, v0)}.",
                                 [(f"({len(on_o)} Poss", on_o)], f"{lab_c} on offense"))
        _tf, _ta = 100 * _res(on_o).str.contains("turnover").mean(), 100 * _res(all_o).str.contains("turnover").mean()
        if _tf - _ta >= 5:
            to_bad = True
            out.append(f"They turn it over on {_tf:.0f}% of possessions together, against {_ta:.0f}% for {_ktv_nm} overall.")
        if "synergy_string" in on_o.columns:
            _pt = on_o["synergy_string"].map(_ktv_ptype)
            g = on_o.assign(_pt=_pt)[_pt != ""].groupby("_pt")["_pts"].agg(["mean", "count"])
            g = g[(g["count"] >= _KTV_UNIT_MIN) & (g["mean"] <= v0 - 0.15)].sort_values(["mean", "count"]).head(2)
            if len(g):
                _ws = "Where they struggle: " + ", ".join(f"{_KTV_PT_SAY.get(k.lower(), k)} {r['mean']:.2f} PPP ({int(r['count'])} Poss)"
                                                          for k, r in g.iterrows()) + "."
                out.append(_ktv_links_at(_ws, [(f"{_KTV_PT_SAY.get(k.lower(), k)} {r['mean']:.2f} PPP ({int(r['count'])} Poss", on_o[_pt == k])
                                               for k, r in g.iterrows()], f"{lab_c}"))
        if "defense_faced" in on_o.columns:
            _fam = on_o.apply(lambda r: "press" if _isT(pd.Series([r.get("press_faced")])).iloc[0] else
                              ("zone" if "zone" in str(r.get("defense_faced")).lower() else
                               ("man-to-man" if "man" in str(r.get("defense_faced")).lower() else "")), axis=1)
            g = on_o.assign(_f=_fam)[_fam != ""].groupby("_f")["_pts"].agg(["mean", "count"])
            g = g[(g["count"] >= _KTV_UNIT_MIN) & (g["mean"] <= v0 - 0.15)].sort_values("mean").head(1)
            if len(g):
                fam_bad = (g.index[0], float(g.iloc[0]["mean"]), int(g.iloc[0]["count"]))
                out.append(_ktv_link(f"Against {_KTV_FAM_SAY.get(fam_bad[0], fam_bad[0])} they score {fam_bad[1]:.2f} PPP ({fam_bad[2]} Poss).",
                                     on_o[_fam == fam_bad[0]], f"{lab_c} against {fam_bad[0]}"))
    # --- how we attack them ---
    our = _ktv_all_poss()
    our = our[our["offense_team"].astype(str).str.contains("Whitewater", case=False, na=False)] if len(our) and "offense_team" in our.columns else our.iloc[0:0]
    if len(our) and "synergy_string" in our.columns:
        _opt = our["synergy_string"].map(_ktv_ptype)
        _o0 = float(our["_pts"].mean())
        for k in weak_pt:
            x = our[_opt.str.lower() == k.lower()]
            say = _KTV_PT_SAY.get(k.lower(), k.lower())
            if len(x) >= 5 and float(x["_pts"].mean()) < _o0:
                continue          # (12/7) a spot we are below our own average on is not one to go at
            if len(x) >= 5:
                fw = x["player"].dropna().astype(str).str.strip().value_counts() if "player" in x.columns else pd.Series(dtype=int)
                fw = fw[~fw.index.str.lower().isin(_KTV_WITHIN_SKIP)]
                _sa = (f"We score {x['_pts'].mean():.2f} PPP on {say} ({len(x)} Poss), {_ktv_vs(x['_pts'].mean(), _o0, 'our')}"
                       + (f", with {uww_surname(fw.index[0])} finishing the most ({int(fw.iloc[0])})" if len(fw) else "") + ".")
                out.append(_ktv_links_at(_sa, [(f"({len(x)} Poss", x)]
                                         + ([(f"finishing the most ({int(fw.iloc[0])}", x[x["player"].astype(str).str.strip() == fw.index[0]])] if len(fw) else []),
                                         f"Our {k}"))
            how.append(f"go at {say}")
    if fam_bad:
        _ud = _ktv_all_poss()
        _ud = _ud[_ud["defense_team"].astype(str).str.contains("Whitewater", case=False, na=False)] if len(_ud) and "defense_team" in _ud.columns else _ud.iloc[0:0]
        _plays = False
        if len(_ud):
            if fam_bad[0] == "press":
                _plays = any(_isT(_ud[c]).mean() >= 0.05 for c in ("press_played", "defense_press") if c in _ud.columns)
            else:
                _dcol = next((c for c in ("defense_played", "defense_type") if c in _ud.columns), None)
                _plays = bool(_dcol) and _ud[_dcol].astype(str).str.lower().str.contains("zone" if fam_bad[0] == "zone" else "man").mean() >= 0.05
        if _plays:
            # (12/6, requested: "telling coaches to play man-to-man is not detailed enough") no "play <defense>" advice --
            # the card (87 _ktv_unit_card) says what teams did against the unit's weak spot instead
            pass
    if to_bad:
        how.append("pressure the ball")
    return out, how[:2]


# --- A. Data-driven keys already built above from play-by-play -----------------------------------------
try:
    _dk = _ktv_load("uww_pbp_derived_keys")
    if not _dk.empty and "opponent" in _dk.columns and _ktv_short:
        _dk = _dk[_dk["opponent"].astype(str) == str(_ktv_short)]
        if "key_number" in _dk.columns:
            _dk = _dk.sort_values("key_number")
        # CONFIRMED CHANGE (11/30): see below
        # CONFIRMED CHANGE (requested 11/30: "This key to victory does not allow for coaches to game plan anything
        # and doesn't really explain what <opp> does well."): the efficient / inefficient action keys now say
        # WHO runs each action, HOW it finishes (rim / three / mid), who feeds it, and the defensive call.
        def _act_detail(_action):
            try:
                _ev = _ktv_load("uww_opponent_prior_games_pbp")
                _ev = _ev[(_ev["team"].astype(str) == str(_ktv_short)) &
                          _ev["event_type"].isin(["made_shot", "missed_shot"]) & _ev["video_description"].notna()]
                _rows = []
                _ix = []                       # (12/7) the event rows behind each line, for the arrows
                for _ri, _d, _et in zip(_ev.index, _ev["video_description"].astype(str), _ev["event_type"]):
                    _sg = [x.strip() for x in _d.split(" > ")]
                    _pi = [i for i, x in enumerate(_sg) if re.match(r"^\d+\s+\S", x) and not x.startswith(("Make", "Miss"))]
                    if not _pi or _pi[-1] + 1 >= len(_sg):
                        continue
                    _i = _pi[-1]
                    if _sg[_i + 1].lower() != _action.lower():
                        continue
                    _ix.append(_ri)
                    _rows.append((re.sub(r"^\d+\s+", "", _sg[_i]), _et == "made_shot",
                                  re.sub(r"^\d+\s+", "", _sg[_pi[-2]]) if len(_pi) > 1 else None,
                                  "3pt" if "Long/3pt" in _d else ("rim" if ("Basket" in _d) else "mid")))
                if not _rows:
                    return None
                _n = len(_rows)
                _pl = {}
                for _p, _m, _fd, _k2 in _rows:
                    _a = _pl.setdefault(_p, [0, 0]); _a[0] += 1; _a[1] += int(_m)
                _top = sorted(_pl.items(), key=lambda kv: -kv[1][0])[:3]
                _who = ", ".join(f"{uww_surname(p)} {a} shots ({m} made)"
                                 for p, (a, m) in _top)
                _mix = {}
                for _r in _rows:
                    _mix[_r[3]] = _mix.get(_r[3], 0) + 1
                _mixs = ", ".join(f"{100*v/_n:.0f}% {k}" for k, v in sorted(_mix.items(), key=lambda kv: -kv[1]))
                _fed = {}
                for _r in _rows:
                    if _r[2]:
                        _fed[_r[2]] = _fed.get(_r[2], 0) + 1
                _fs = ""
                if _fed:
                    _fp, _fc = max(_fed.items(), key=lambda kv: kv[1])
                    _fs = f" {sum(_fed.values())} of the {_n} shots were set up by a pass, most often from {uww_surname(_fp)} ({_fc})."
                _evx = _ev.loc[_ix].assign(_who=[r_[0] for r_ in _rows])
                return _n, _who, _mixs, _fs, _pl, _evx, _top
            except Exception:
                return None

        _ACT_VS_ROWS = {}

        def _act_vs_us(_action):
            """(attempts, makes) by our opponents on this play type against UW-Whitewater this season (rule A9: show how
            WE have done, not advice)."""
            try:
                _ev = _ktv_load("uww_pbp_events")
                _ev = _ev[(~_ev["team"].astype(str).str.contains("Whitewater", case=False, na=False)) &
                          _ev["event_type"].isin(["made_shot", "missed_shot"]) & _ev["video_description"].notna()]
                _a = _m = 0
                _ix = []
                for _ri, _d, _et in zip(_ev.index, _ev["video_description"].astype(str), _ev["event_type"]):
                    _sg = [x.strip() for x in _d.split(" > ")]
                    _pi = [i for i, x in enumerate(_sg) if re.match(r"^\d+\s+\S", x) and not x.startswith(("Make", "Miss"))]
                    if _pi and _pi[-1] + 1 < len(_sg) and _sg[_pi[-1] + 1].lower() == _action.lower():
                        _a += 1
                        _m += int(_et == "made_shot")
                        _ix.append(_ri)
                _ACT_VS_ROWS[_action] = _ev.loc[_ix]           # (12/7) for the arrow on "Against us this season"
                return _a, _m
            except Exception:
                return 0, 0

        def _act_key(_k):
            _stats = str(_k.get("supporting_stats") or "")
            _items = re.findall(r"([^;:]+):\s*([\d.]+)%\s+on\s+(\d+)\s+attempts", _stats)
            if not _items:
                return None
            _calls = {}
            for _part in re.split(r"(?<=\.)\s+", str(_k.get("recommendation") or "")):
                for _a, _pc, _nn in _items:
                    if str(_a).strip().lower() in _part.lower() and ":" in _part:
                        _calls[_a.strip()] = _part.split(":", 1)[1].strip().rstrip(".")
            _good = str(_k.get("title")).startswith("Take away")
            _gaps = []        # per action: how far OUR defense on it sits from our own normal (positive = this matchup is worse for us / better to funnel into)
            _opp1 = str(_ktv_short).split()[0]
            _out = []
            _ev_lines = []
            _kept, _kept_out = [], []
            for _a, _pc, _nn in _items:
                _a = _a.strip()
                _d = _act_detail(_a)
                _line = f"{_a}: {_pc}% on {_nn} attempts" + (" (small sample)" if int(_nn) < 15 else "")
                _ev_lines.append(_line)
                # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
                # one sentence per action with both teams in it, then who takes those shots (not on a funnel key, whose first
                # line already names them); no shot mix, no "set up by a pass", no "Each is 5+ points ..." line
                _noun = _KTV_ACT_NOUN.get(_a.strip().lower(), "on " + _a.strip().lower())
                _mk = int(round(float(_pc) * int(_nn) / 100))
                _ov0 = re.search(r"their ([\d.]+)% overall", str(_k.get("recommendation") or ""))
                _txt = (f"They make {float(_pc):.0f}% {_noun} ({_mk} of {_nn})"
                        + (f", {'above' if float(_pc) >= float(_ov0.group(1)) else 'below'} their {float(_ov0.group(1)):.0f}% on everything" if _ov0 else ""))
                _links = [(f"({_mk} of {_nn}", _d[5] if _d else None)]
                _txt_who = ""
                if _d and not _k.get("_funnel"):
                    # CONFIRMED CHANGE (requested 12/10: "Yes, and make sure these are generalized to all scouting briefs and all similar keys to victory")
                    # only the players who make them: 2+ made and at or above their team's shooting on everything
                    # ("Malpass makes 1 of 4" told a coach nothing to guard)
                    _bar = float(_ov0.group(1)) if _ov0 else float(_pc) - 10
                    _wl = sorted([(p_, a_, m_) for p_, (a_, m_) in (_d[4] or {}).items() if m_ >= 2 and 100 * m_ / max(a_, 1) >= _bar],
                                 key=lambda z: (-z[1], -z[2]))[:3]
                    if _wl:
                        _txt_who = (f"{uww_surname(_wl[0][0])} takes the most and makes {_wl[0][2]} of {_wl[0][1]}"
                                    + ("; " + _ktv_and([f"{uww_surname(p_)} makes {m_} of {a_}" for p_, a_, m_ in _wl[1:3]]) if len(_wl) > 1 else "") + ".")
                        _ktv_links_at(_txt_who, [(f"makes {m_} of {a_}",
                                                  _d[5][_d[5]["_who"] == p_]) for i_, (p_, a_, m_) in enumerate(_wl[:3])], f"{_a} - {_ktv_nm}")
                # CONFIRMED CHANGE (requested 12/1: "I don't want to make recommendations to the coaches unless we have put
                # stuff into the BRIEF RULES"): no "Plan:" line; instead how teams have done on this action against US.
                _va, _vm = _act_vs_us(_a)
                _all = _ktv_vs_us().get("_all", {})
                _us_all = 100 * _all["made"] / _all["att"] if _all.get("att") else None
                if _va >= 5:
                    if _us_all is not None:
                        _sv = _ktv_shr(100 * _vm / _va, _va, _us_all)
                        _g1 = (_sv - _us_all) if _good else (_us_all - _sv)
                        # CONFIRMED CHANGE (requested 12/2: "The top 2 bullet points are in conflict"): an action where our
                        # own defense points the other way is left out of the key (it stays in the evidence, marked).
                        if _g1 < 0:
                            _ev_lines[-1] += f" -- left out: against us {100 * _vm / _va:.0f}% on {_va} (we allow {_us_all:.0f}%)"
                            _kept_out.append(_a)
                            continue
                        _gaps.append(_g1)
                    _txt += (f", and teams make {100 * _vm / _va:.0f}% against us {_noun} ({_vm} of {_va})"
                             + (f", {'above' if 100 * _vm / _va >= _us_all else 'below'} our {_us_all:.0f}%" if _us_all is not None else ""))
                    _links.append((f"({_vm} of {_va}", _ACT_VS_ROWS.get(_a)))
                _txt += "."
                _ktv_links_at(_txt, [l_ for l_ in _links if l_[1] is not None], f"{_a} - {_ktv_nm}")
                _kept.append((_a, _pc, _nn))
                _out.append(_txt + (" " + _txt_who if _txt_who else ""))
            _m0 = re.search(r"(Each is \d+\+ points (?:above|below) their [\d.]+% overall clip(?: on \d+\+ attempts)?)",
                            str(_k.get("recommendation") or ""))
            _lead = (_m0.group(1).replace("overall clip", "overall shooting") + ". ") if _m0 else ""
            # matchup impact: half their own gap (5+ points by construction), half how we defend those actions vs our normal
            _ov = re.search(r"their ([\d.]+)% overall", _lead)
            if not _kept:
                return "SKIP"           # every action in it goes the other way against us
            _them_gap = (sum(abs(float(_pc) - float(_ov.group(1))) for _a, _pc, _nn in _kept) / len(_kept)) if _ov else 5.0
            _us_gap = (sum(_gaps) / len(_gaps)) if _gaps else 0.0
            _imp = _ktv_clip(0.15 + (_them_gap + _us_gap) / 40)
            return "; ".join(_ev_lines) + (f"; {_lead.strip()}" if _lead else ""), " ".join(_out), _imp

        # CONFIRMED CHANGE (requested 12/5, Alma: "How are we actually supposed to make the opponent run these things?" ->
        # "Yes, build that"). "Funnel them into their worst high-volume looks" became one key PER LOOK, each a coverage call
        # with the players named -- the ones who miss on it (2+ shots, at or under the look's rate + 5) and the exception who
        # makes it (4+ shots, 5+ points over their overall shooting):
        #   roll man   "Live with the roll man: hedge or trap the ball and let Guerrazzi finish (2 of 7)"
        #   handoff    "Switch or go under their handoffs -- except Dugener (6 of 11): stay attached to him"
        #   ball handler / spot-up / isolation / post-up / off screen / cut: drop and make him shoot, help off him, no help,
        #   play behind with no double, go under the screens, stay home on the cutter.
        # The numbers (who, shot mix, who feeds it, against us this season) stay under it, as before.
        _KTV_FUNNEL = {"p&r roll man": ("Live with the roll man", "Live with the roll man: hedge or trap the ball, let {w} finish on the roll"),
                       "p&r ball handler": ("Go under their ball screens", "Go under their ball screens: make {w} shoot it"),
                       "spot-up": ("Help off their spot-up shooters", "Help off their spot-up shooters {w}"),
                       "hand off": ("Switch or go under their handoffs", "Switch or go under handoffs to {w}"),
                       "handoff": ("Switch or go under their handoffs", "Switch or go under handoffs to {w}"),
                       "isolation": ("Let them go one-on-one", "No help when {w} goes one-on-one"),
                       "iso": ("Let them go one-on-one", "No help when {w} goes one-on-one"),
                       "post-up": ("Play behind their post-ups", "Play behind {w} in the post, no double"),
                       "off screen": ("Go under their off-ball screens", "Go under off-ball screens for {w}"),
                       "cut": ("Stay home on their cutters", "Stay home on cutters {w}")}

        def _funnel_head(_a, _pc, _det, _overall):
            _call = _KTV_FUNNEL.get(str(_a).strip().lower())
            _pl = (_det[4] if _det and len(_det) > 4 else {}) or {}
            # CONFIRMED BUG (fixed 12/29, the UW-River Falls brief: "Go under off-ball screens for Tengblad" on 0 of 2 -- Drew
            # Tengblad, 41% from three). A man is named on KTV_FUNNEL_NAME_MIN (5)+ of these shots, and a real shooter (36%+ on 15+
            # threes) is never the one to go under / help off: he is the exception in the headline.
            _guns = _ktv_shooters3() if str(_a).strip().lower() in ("p&r ball handler", "hand off", "handoff", "off screen", "spot-up") else []
            _gun_l = {str(g_).strip().lower() for g_ in _guns}
            _weak = sorted([(p, a_, m_) for p, (a_, m_) in _pl.items() if a_ >= int(globals().get("KTV_FUNNEL_NAME_MIN", 5))
                            and m_ / a_ <= float(_pc) / 100 + 0.05 and str(p).strip().lower() not in _gun_l],
                           key=lambda x: -x[1])[:2]
            _strong = sorted([(p, a_, m_) for p, (a_, m_) in _pl.items()
                              if a_ >= 4 and _overall is not None and 100 * m_ / a_ >= _overall + 5], key=lambda x: -x[1])[:1]
            # CONFIRMED CHANGE (requested 12/7: "I think we should remove any of the statistics from the headlines. Keep those as the first bullet points.")
            # The names stay in the headline, their makes move to the first bullet.
            _wn = " and ".join(uww_surname(p) for p, a_, m_ in _weak)
            if not _call:
                _h = f"Live with their {str(_a).strip().lower()}"
            elif _wn:
                _h = _call[1].format(w=_wn)
            else:
                _h = _call[0]
            _st = _ktv_and([f"{uww_surname(p)} makes {m_} of {a_}" for p, a_, m_ in _weak])
            _noun = {"p&r roll man": "finishing as the roll man", "hand off": "on handoffs", "handoff": "on handoffs",
                     "p&r ball handler": "coming off ball screens", "spot-up": "on spot-ups", "isolation": "in isolation",
                     "iso": "in isolation", "post-up": "on post-ups", "off screen": "off screens", "cut": "on cuts"}.get(
                str(_a).strip().lower(), "on " + str(_a).strip().lower())
            if _strong:
                p, a_, m_ = _strong[0]
                _h += f" -- except {uww_surname(p)}: stay attached to him"
                _st += (" -- but " if _st else "") + f"{uww_surname(p)} makes {m_} of {a_}"
            elif _guns and re.search(r"(?i)go under|help off", _h):
                _h += " -- but not for " + (lambda q_: q_[0] if len(q_) == 1 else ", ".join(q_[:-1]) + " or " + q_[-1])([uww_surname(g_) for g_ in _guns])
            return _h, (f"{_noun[0].upper() + _noun[1:]}, {_st}." if _st else "")

        for _, _k in _dk.iterrows():
            # Both derived keys are instructions about what to take away, i.e. defensive.
            _t = str(_k.get("title"))
            if _t.startswith("Funnel them into") and globals().get("KTV_FUNNEL_PER_LOOK", True):
                _ovm = re.search(r"their ([\d.]+)% overall", str(_k.get("recommendation") or ""))
                _overall = float(_ovm.group(1)) if _ovm else None
                _items = re.findall(r"([^;:]+):\s*([\d.]+)%\s+on\s+(\d+)\s+attempts", str(_k.get("supporting_stats") or ""))
                for _a, _pc, _nn in _items:
                    _sub = dict(_k)
                    _sub["supporting_stats"] = f"{_a.strip()}: {_pc}% on {_nn} attempts"
                    _sub["_funnel"] = True
                    _r1 = _act_key(_sub)
                    if not _r1 or _r1 == "SKIP":
                        print(f"  (key not built -- the two sides disagree: funnel into {_a.strip()})", flush=True)
                        continue
                    _h, _hs = _funnel_head(_a.strip(), _pc, _act_detail(_a.strip()), _overall)
                    if _hs:
                        _d_ = _act_detail(_a.strip())
                        if _d_:
                            _ktv_links_at(_hs, [(f"{uww_surname(p_)} makes {m_} of {a_}", _d_[5][_d_[5]["_who"] == p_]) for p_, (a_, m_) in _d_[4].items()],
                                          f"{_a.strip()} - {_ktv_nm}")
                    _ktv_add("\U0001f4ca", _h, _r1[0], ((_hs + " ") if _hs else "") + _r1[1], "Data-Driven", "Defense", impact=_r1[2])
                continue
            # CONFIRMED CHANGE (requested 12/10: "Yes, and make sure these are generalized to all scouting briefs and all similar keys to victory")
            # one key per action, headline naming it -- and the man who takes most of them when he does ("Stay attached to
            # Guerrazzi on his cuts"). Transition is left out: it is the tempo key's subject (two keys had given two numbers).
            if _t.startswith("Take away their most efficient") and globals().get("KTV_TAKEAWAY_PER_ACTION", True):
                _items = re.findall(r"([^;:]+):\s*([\d.]+)%\s+on\s+(\d+)\s+attempts", str(_k.get("supporting_stats") or ""))
                for _a, _pc, _nn in _items:
                    _a = _a.strip()
                    if _a.lower() == "transition":
                        print("  (take-away key: transition left to the transition key)", flush=True)
                        continue
                    _sub = dict(_k)
                    _sub["supporting_stats"] = f"{_a}: {_pc}% on {_nn} attempts"
                    _r1 = _act_key(_sub)
                    if not _r1 or _r1 == "SKIP":
                        print(f"  (key not built -- the two sides disagree: take away {_a})", flush=True)
                        continue
                    _ktv_add("\U0001f4ca", _ktv_takeaway_head(_a, _pc, _nn, _act_detail(_a)), _r1[0], _r1[1], "Data-Driven", "Defense",
                             impact=_r1[2])
                continue
            _rich = _act_key(_k) if _t.startswith(("Take away their most efficient", "Funnel them into")) else None
            if _rich == "SKIP":
                print(f"  (key not built -- the two sides disagree: {_t})", flush=True)
                continue
            if _rich:
                _ktv_add("\U0001f4ca", _k.get("title"), _rich[0], _rich[1], "Data-Driven", "Defense", impact=_rich[2])
            else:
                # (12/1, rule A9) the reasoning is the numbers; section 30's advice sentence stays out of the brief
                _rs_to, _imp_to = str(_k.get("supporting_stats") or "").replace("; ", ". "), None
                if _t.startswith("Pressure the actions"):
                    _vu, _gl = _ktv_vs_us(), []
                    _all = _vu.get("_all", {})
                    _us_to = 100 * _all["to"] / _all["uses"] if _all.get("uses") else None
                    _bits, _keep_s = [], []
                    for _m_ in re.finditer(r"([^;:.]+?): \d+ TO in \d+ uses \(([\d.]+)% vs ([\d.]+)%[^.;]*", _rs_to):
                        _a, _rate, _ovr = _m_.group(1).strip(), _m_.group(2), _m_.group(3)
                        _r = _vu.get(_a)
                        if _r and _r["uses"] >= 5 and _us_to is not None:
                            # (12/2) an action we force FEWER turnovers on than usual points the other way: left out
                            if 100 * _r["to"] / _r["uses"] < _us_to:
                                continue
                            _bits.append(f"{_a} against us: {100 * _r['to'] / _r['uses']:.0f}% turnovers on {_r['uses']} uses")
                            _gl.append(100 * _r["to"] / _r["uses"] - _us_to)
                        _gl.append(float(_rate) - float(_ovr))
                        _keep_s.append(_m_.group(0).strip())
                    if not _keep_s:
                        print(f"  (key not built -- the two sides disagree: {_t})", flush=True)
                        continue
                    # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
                    _sent = []
                    # CONFIRMED CHANGE (requested 12/17: "build all of these" -- the Caltech review). The rates come from the keys'
                    # one pool (_ktv_pool_plus: the clips plus their Synergy-only games) when it has more of that play type than
                    # section 30's film count, and the first one names who gives it away most (current rotation, 8+ trips, a rate
                    # KTV_TO_GIVER_GAP (10) points over the team's on it): "Balami turns it over on 10 of his 21 transition trips (48%)".
                    _tpool = pd.DataFrame()
                    try:
                        _tpool = _ktv_pool_plus(_ktv_this_season(_ktv_load("uww_play_calls")))
                        _tpool = _tpool[uww_is_possession(_tpool) & (_tpool["offense_team"].astype(str) == str(_ktv_short))].copy()
                        _tpool["_ptl"] = _tpool["synergy_string"].astype(str).map(
                            lambda t_: (lambda p_: p_[1] if len(p_) > 1 and re.match(r"^\d+\s", p_[0]) else p_[0])(
                                [y.strip() for y in t_.split(">")]).lower())
                        _tpool["_to"] = _tpool["synergy_string"].astype(str).str.contains(r"\bTurnover\b", regex=True, na=False)
                    except Exception:
                        _tpool = pd.DataFrame()
                    _giver = None
                    _gl2 = []          # (12/22) the gaps as PRINTED (pooled rates), for the key's impact -- see below
                    for _m_ in re.finditer(r"([^;:.]+?): (\d+) TO in (\d+) uses \(([\d.]+)% vs ([\d.]+)%[^.;]*", ". ".join(_keep_s)):
                        _a, _t_, _u_, _rate, _ovr = (_m_.group(1).strip(), int(_m_.group(2)), int(_m_.group(3)), float(_m_.group(4)),
                                                     float(_m_.group(5)))
                        try:
                            if len(_tpool):
                                _pa = _tpool[_tpool["_ptl"] == _a.lower()]
                                if len(_pa) > _u_:
                                    _t_, _u_ = int(_pa["_to"].sum()), len(_pa)
                                    _rate, _ovr = 100.0 * _t_ / _u_, 100.0 * float(_tpool["_to"].mean())
                                if _giver is None and len(_pa):
                                    _rb_ = _ktv_rotation_box(False)
                                    _gv = _pa[_pa["player"].astype(str).isin(set(_rb_.index) if not _rb_.empty else set())] \
                                        .groupby(_pa["player"].astype(str))["_to"].agg(["sum", "count"])
                                    _gv = _gv[(_gv["count"] >= 8)
                                              & (100 * _gv["sum"] / _gv["count"] >= _rate + float(globals().get("KTV_TO_GIVER_GAP", 10)))]
                                    if len(_gv):
                                        _g1 = _gv.assign(r=_gv["sum"] / _gv["count"]).sort_values(["r", "count"], ascending=False).iloc[0]
                                        _say_g = {"transition": "transition trips", "p&r ball handler": "ball screens", "post-up": "post-ups",
                                                  "isolation": "isolations", "hand off": "handoffs"}.get(_a.lower(), _a.lower() + " plays")
                                        _giver = (f"{uww_surname(str(_g1.name))} turns it over on {int(_g1['sum'])} of his {int(_g1['count'])} "
                                                  f"{_say_g} ({100 * _g1['r']:.0f}%).")
                        except Exception as _gve:
                            _ktv_problems.append(f"turnover giver: {type(_gve).__name__}: {_gve}")
                        _r = _vu.get(_a)
                        _say = {"p&r ball handler": "ball screens", "p&r roll man": "rolls to the rim", "hand off": "handoffs", "handoff": "handoffs",
                                "spot-up": "spot-ups", "post-up": "post-ups", "cut": "cuts", "isolation": "isolations", "off screen": "plays off screens",
                                "transition": "transition plays"}.get(_a.lower(), _a.lower() + " plays")
                        _sx = (f"They turn it over on {_rate:.0f}% of their {_say} ({_t_} of {_u_}), against {_ovr:.0f}% on everything")
                        # (12/19, the brief check's new "one finding per sentence" rule) our side is its own sentence, after
                        # theirs and the man who gives it away
                        _ours_ = ""
                        if _r and _r["uses"] >= 5 and _us_to is not None:
                            _ours_ = (f"We force turnovers on {100 * _r['to'] / _r['uses']:.0f}% of them ({_r['to']} of {_r['uses']}), "
                                      f"against our {_us_to:.0f}%.")
                        # (12/17) with the pool's numbers an action may no longer be one they turn it over on more: left out
                        if float(_rate) <= float(_ovr):
                            continue
                        # the man who gives it away rides in the same bullet, so a four-line card still shows him
                        if _giver and not _sent:
                            _sx += "; " + _giver.rstrip(".")
                        _sent.append(_sx + "." + (" " + _ours_ if _ours_ else ""))
                        _gl2.append(float(_rate) - float(_ovr))
                        if _r and _r["uses"] >= 5 and _us_to is not None:
                            _gl2.append(100 * _r["to"] / _r["uses"] - _us_to)
                    _rs_to = " ".join(_sent) or _rs_to
                    # CONFIRMED BUG (fixed 12/22, the Coe KTV review: "Pressure the actions they turn it over on" scored 73 on
                    # "16% of their ball screens against 14% on everything"). The impact came from section 30's film-only gaps
                    # (ISO 30% v 13%, ball screens 23% v 13%) while the card printed the pooled rates, where ISO dropped out and
                    # the ball-screen gap was 2 points. It now comes from the gaps the card shows.
                    _gl_use = _gl2 if _sent else _gl
                    _imp_to = _ktv_clip(0.15 + (sum(_gl_use) / len(_gl_use)) / 20) if _gl_use else None
                _ktv_add("\U0001f4ca", _k.get("title"), _k.get("supporting_stats"),
                         _rs_to, "Data-Driven", "Defense", impact=_imp_to)
except Exception as _e:
    _ktv_problems.append(f"Data-Driven (pbp_derived_keys): {_e}")

# --- B/C. The staff's written report --------------------------------------------------------------------
# Both topics store their items as one "|"-joined string with "1. " numbering baked in.
try:
    _gp = _ktv_load("uww_opponent_game_plans")
    if not _gp.empty and {"opponent", "topic", "notes"}.issubset(_gp.columns) and _ktv_short:
        _plan = _gp[_gp["opponent"].astype(str) == str(_ktv_short)]
        # Team Strengths are classified as Defense outright rather than by keywords: an opponent strength
        # is by definition a thing we have to take away, whatever words the staff used to describe it.
        # That also dodges a real false positive -- "two playmaking guards" matched the defensive keyword
        # "guard" by accident, and "second-chance points" matched nothing at all.
        for _topic, _icon, _source, _prefix, _fixed_cat in (
            ("KEYS TO VICTORY", "\U0001f4cb", "Keys to Victory", "", None),
            ("TEAM STRENGTHS", "\u26a0\ufe0f", "Team Strengths", "Opponent strength: ", "Defense"),
        ):
            _rows = _plan[_plan["topic"].astype(str).str.strip().str.upper() == _topic]
            if _rows.empty:
                continue
            for _item in str(_rows.iloc[0]["notes"]).split("|"):
                _item = re.sub(r"^\d+\.\s*", "", _item.strip())
                if _item and _item.lower() != "nan":
                    # The staff's written Keys to Victory are the only ones read off the text.
                    # CONFIRMED CHANGE (requested 12/10: "Yes" -- after "tell me if you think all Keys to Victory are grouped correctly")
                    # a Team Strength about their DEFENSE ("Capable of switching 1-5", "Active 2-3 zone") is something our OFFENSE
                    # has to beat: Offense; one about both ends is Intangibles; every other strength stays Defense
                    if _source == "Team Strengths":
                        _il = _item.lower()
                        if re.search(r"both ends", _il):
                            _fixed_cat = "Intangibles"
                        elif re.search(r"forc\w* (turnovers|tos)\b|turn (you|teams|people) over|\bsteals?\b|deflect|off the (ft|free[- ]throw) line|"
                                       r"keep\w* teams off|"
                                       r"\bswitch|\bzone\b|\bpress\b|\bpressure d|defen[cs]|\bdefend|man[- ]to[- ]man|\bblock|rim protect|"
                                       # (2027-01-01) "Pack the paint and make it difficult" is their DEFENSE too
                                       r"\bpack\w* (?:the |it )?(?:paint|lane|line|in)\b|\bclog|"
                                       r"\btrap|\bdeny|\bhelp side|\bhelp defense|\b1-3-1\b|\b2-3\b|\b3-2\b", _il):
                            _fixed_cat = "Offense"
                        else:
                            _fixed_cat = "Defense"
                    _ktv_add(_icon, f"{_prefix}{_item}", None, None, _source,
                             _fixed_cat or _ktv_categorize(_item))
except Exception as _e:
    _ktv_problems.append(f"Keys to Victory / Team Strengths (game plans): {_e}")

# --- lineup data, shared by the four Lineup Scouting keys ------------------------------------------------
_ktv_stints = _ktv_load("uww_lineup_stints")
_ktv_uww_lu = None
if not _ktv_stints.empty:
    # No opponent is excluded any more: the one game with swapped lineup columns (vs Aurora) is corrected at
    # the source, where lineups are attached to the play-by-play. Excluding the opponent threw away every
    # game against them -- including, with Aurora up next, the most relevant one.
    _ktv_stints = _ktv_stints.copy()
    if {"end_uww_score", "start_prev_uww_score"}.issubset(_ktv_stints.columns):
        _ktv_stints["uww_pts"] = _ktv_stints["end_uww_score"] - _ktv_stints["start_prev_uww_score"]
    if {"uww_lineup", "stint_minutes", "uww_margin_change"}.issubset(_ktv_stints.columns):
        _ktv_uww_lu = _ktv_stints.groupby("uww_lineup").agg(
            MIN=("stint_minutes", "sum"),
            PTS=("uww_pts", "sum") if "uww_pts" in _ktv_stints.columns else ("stint_minutes", "size"),
            plus_minus=("uww_margin_change", "sum"),
            GP=("game_date", "nunique"),
        ).reset_index().rename(columns={"uww_lineup": "lineup", "plus_minus": "+/-"})

# The opponent lineup table carries no opponent column, so validate it actually belongs to THIS opponent
# by checking its player names against their roster. Without this, a stale table left from the previous
# opponent gets scouted as if it were theirs.
_ktv_opp_lu = _ktv_load("uww_opp_lineup_season_box")
if _ktv_opp_lu.empty or "MIN" not in _ktv_opp_lu.columns:
    _ktv_opp_lu = None
else:
    _names = set()
    for _tbl in ("uww_player_profiles", "uww_opponent_rosters"):
        _t = _ktv_load(_tbl)
        if not _t.empty and "opponent" in _t.columns and _ktv_short:
            _names = set(_t[_t["opponent"].astype(str) == str(_ktv_short)]["name"].dropna())
        if _names:
            break
    if _names and "lineup" in _ktv_opp_lu.columns:
        _lu_players = set()
        for _lu in _ktv_opp_lu["lineup"].dropna():
            _lu_players.update(p.strip() for p in str(_lu).split(","))
        if not (_lu_players & _names):
            _ktv_opp_lu = None
    if _ktv_opp_lu is not None:
        for _c in ("MIN", "PTS", "+/-", "GP"):
            if _c in _ktv_opp_lu.columns:
                _ktv_opp_lu[_c] = pd.to_numeric(_ktv_opp_lu[_c], errors="coerce").fillna(0)

# --- D. Attack their worst 5-man unit --------------------------------------------------------------------
try:
    if _ktv_opp_lu is not None and not _ktv_opp_lu.empty:
        _vl = _ktv_opp_lu.copy()
        _vl["_pm_fg"] = pd.to_numeric(_vl["FG%"], errors="coerce").fillna(0) if "FG%" in _vl.columns else 0
        if "TO" in _vl.columns:
            _vl["_to_rate"] = (_vl["TO"] / _vl["MIN"].replace(0, float("nan")) * 40).round(1)
        _vl_qual = _vl[_vl["MIN"] >= _KTV_OPP_LU_MIN_MINUTES]
        _worst, _how5 = _ktv_lu_pick(_vl, "five")       # (12/16) 8+ minutes a game; their most-used five leads when it is clear
        if _how5 == "most-used good":
            _r5 = _worst.iloc[0]
            _ktv_add("\U0001f441", f"Know their main five ({_ktv_last_names(_r5['lineup'])})",
                     f"{_r5['+/-']:+.1f} in {_r5['MIN']:.1f} min -- {_ktv_last_names(_r5['lineup'])}",
                     _ktv_lu_why(_r5, "five", _how5) + " Have our best defensive five out when they are.",
                     "Lineup Scouting", "Personnel", impact=_ktv_clip(_r5["_p40"] / 20) * _ktv_unit_w(_r5["MIN"], False)[0],
                     confidence=_r5["MIN"] / 40)
            _worst = _worst.iloc[0:0]
        if not _worst.empty:
            _lines = ["Worst +/- lineups:"]
            for _, _r in _worst.iterrows():
                _fg = f", {_r['_pm_fg']:.0f}% FG" if _r.get("_pm_fg", 0) > 0 else ""
                _lines.append(f"{_r['+/-']:+.1f} in {_r['MIN']:.1f} min{_fg} \u2014 {_ktv_last_names(_r['lineup'])}")
            if "_to_rate" in _vl_qual.columns:
                _high_to = _vl_qual.nlargest(2, "_to_rate")
                if not _high_to.empty:
                    _lines.append("Highest TO rate (per 40 min):")
                    for _, _r in _high_to.iterrows():
                        _lines.append(f"{_r['_to_rate']:.1f} TO/40 \u2014 {_ktv_last_names(_r['lineup'])}")
            # (12/6, requested) what this five has been bad at and how we attack it (_ktv_attack_unit)
            _au5, _hw5 = _ktv_attack_unit([p.strip() for p in str(_worst.iloc[0]["lineup"]).split(",")], "this five")
            _ktv_add("\U0001f512",
                     # CONFIRMED CHANGE (requested wording): "Attack lineup of Smith, McNabb, McKenna -- their worst
                     # net-rating lineups with real minutes this season"
                     (f"Attack their main five ({_ktv_last_names(_worst.iloc[0]['lineup'])})" if _how5.startswith("most-used") else
                      f"Attack lineup of {_ktv_last_names(_worst.iloc[0]['lineup'])}") + (": " + ", ".join(_hw5) if _hw5 else ""),
                     "\n".join(_lines),
                     _ktv_lu_why(_worst.iloc[0], "five", _how5)
                     + "".join(" " + x for x in _au5),
                     "Lineup Scouting", "Personnel",
                     impact=_ktv_clip(-_worst.iloc[0]['+/-'] / max(_worst.iloc[0]['MIN'], 1) * 40 / 20) * _ktv_unit_w(_worst.iloc[0]['MIN'], False)[0],
                     confidence=_worst.iloc[0]['MIN'] / 40)
            _ktv_rows[-1]["evidence"] = str(_ktv_rows[-1].get("evidence") or "") + _ktv_unit_ev(*_ktv_unit_w(_worst.iloc[0]['MIN'], False))
            _ktv_rows[-1].update({"unit_players": "; ".join(p.strip() for p in str(_worst.iloc[0]["lineup"]).split(",")),
                                  "unit_pm": float(_worst.iloc[0]["+/-"]), "unit_min": float(_worst.iloc[0]["MIN"]), "unit_kind": "five"})
except Exception as _e:
    _ktv_problems.append(f"Lineup Scouting (attack worst 5-man): {_e}")

# --- E. Counter with our best unit -----------------------------------------------------------------------
# Two modes, and the key always says which: MATCHED is our net margin against opponent lineups that
# resemble the one being prepared for -- a genuine counter. FALLBACK is our best units season-wide, which
# is useful but NOT opponent-specific and is labelled as such rather than dressed up as a matchup call.
try:
    _target = None
    if _ktv_opp_lu is not None and not _ktv_opp_lu.empty:
        _top = _ktv_opp_lu.nlargest(1, "MIN")
        if not _top.empty:
            _target = _top.iloc[0]["lineup"]

    _matched, _matched_min, _n_similar, _target_desc = (None, 0.0, 0, "")
    if _target is not None:
        _matched, _matched_min, _n_similar, _target_desc = _ktv_counter_lineups(
            _ktv_short, _target, _ktv_stints)

    # CONFIRMED CHANGE (12/1): "+96.0 points per 40" came from a few minutes. The matched counter needs
    # KTV_COUNTER_MIN_MINUTES (default 20) minutes against comparable units, else the season-wide fallback below is used.
    if _matched is not None and not _matched.empty and float(_matched_min or 0) < float(globals().get("KTV_COUNTER_MIN_MINUTES", 20)):
        print(f"  counter-lineup key: only {float(_matched_min or 0):.0f} min against comparable units -- using the season-wide best units instead")
        _matched = None
    # CONFIRMED BUG (fixed 12/6, item 25: "Counter with Madson, Robinson, McEwen, Rogers, Teague-Johnson: +14.1 per 40" while that
    # five's own card said -2 and 0.81 PPP). A five is only offered as the counter when it is also even or better season-wide
    # (its +/- in _ktv_uww_lu), and the key says both numbers.
    _lu_key = lambda l_: tuple(sorted(re.sub(r"[^a-z]", "", p_.lower()) for p_ in str(l_).split(",") if p_.strip()))   # noqa: E731
    _season = {}
    if _ktv_uww_lu is not None and not _ktv_uww_lu.empty and "lineup" in _ktv_uww_lu.columns:
        _season = {_lu_key(r_["lineup"]): (float(r_["+/-"]), float(r_["MIN"])) for _, r_ in _ktv_uww_lu.iterrows()}
    if _matched is not None and not _matched.empty:
        _ok_m = _matched[[(_season.get(_lu_key(l_), (0.0, 0.0))[0] >= 0) for l_ in _matched["uww_lineup"]]]
        if _ok_m.empty:
            print("  counter-lineup key: every five that does well against units like theirs is behind season-wide -- not offered")
        _matched = _ok_m
    if _matched is not None and not _matched.empty:
        _rows = list(_matched.head(3).iterrows())
        _caption = "\n".join(
            f"{_r['rate']:+.2f}/min \u2014 {_ktv_last_names(_r['uww_lineup'])}"
            for _, _r in _rows)
        # CONFIRMED CHANGE (requested 11/25: "I'm not sure all of this information is necessary and correct to the headline"):
        # the reasoning is the ONE sentence that supports the headline's five -- how that five does against units like their
        # most-used lineup, in points per 40 minutes. The target profile and "measured across N comparable units, M min"
        # are method and sample, so they move to the EVIDENCE (the app shows it when the key is opened).
        _r0 = _rows[0][1]
        _sw = _season.get(_lu_key(_r0["uww_lineup"]))
        _reason = [f"This five is {float(_r0['rate']) * 40:+.1f} points per 40 minutes (in {float(_r0['MIN']):.0f} minutes) against opponent units like "
                   f"{_ktv_nm}'s most-used lineup ({_ktv_last_names(_target)})"
                   + (f", and {_sw[0]:+.0f} in {_sw[1]:.0f} minutes season-wide." if _sw else ".")]
        _reason += _ktv_lineup_bullets([p.strip() for p in str(_r0["uww_lineup"]).split(",")], us=True)   # (12/2)
        _ev_more = []
        if _target_desc:
            _ev_more.append(f"Target profile: {_target_desc}.")
        _ev_more.append(f"Measured across {_n_similar} comparable opponent unit(s), {_matched_min:.0f} min this season.")
        _caption = _caption + "\n" + " ".join(_ev_more)
        _ktv_add("\U0001f512", f"Counter with {_ktv_last_names(_rows[0][1]['uww_lineup'])}",
                 _caption, " ".join(_reason), "Lineup Scouting", "Personnel",
                 impact=_rows[0][1]['rate'] * 2, confidence=_matched_min / 60)
    elif _ktv_uww_lu is not None and not _ktv_uww_lu.empty:
        _fb = _ktv_uww_lu[_ktv_uww_lu["MIN"] >= _KTV_OPP_LU_MIN_MINUTES].nlargest(3, "+/-")
        if not _fb.empty:
            _rows = list(_fb.iterrows())
            _caption = "\n".join(
                f"{_r['+/-']:+.1f} total ({(_r['+/-'] / _r['MIN'] if _r['MIN'] > 0 else 0.0):+.2f}/min in "
                f"{_r['MIN']:.1f} min) \u2014 {_ktv_last_names(_r['lineup'])}" for _, _r in _rows)
            _why = ("no comparable opponent lineups on record yet" if _target is not None
                    else "no opponent lineup data yet")
            _ktv_add("\U0001f512", f"Counter with {_ktv_last_names(_rows[0][1]['lineup'])}", _caption,
                     f"Our best five by margin this season ({_rows[0][1]['+/-']:+.0f} in {_rows[0][1]['MIN']:.0f} minutes), "
                     f"chosen without their lineups since there are {_why}." + "".join(" " + x for x in _ktv_lineup_bullets(
                         [p.strip() for p in str(_rows[0][1]["lineup"]).split(",")], us=True)), "Lineup Scouting", "Personnel",
                     impact=0.3 * _ktv_unit_w(_rows[0][1]['MIN'], True)[0], confidence=0.3)
            _ktv_rows[-1]["evidence"] = str(_ktv_rows[-1].get("evidence") or "") + _ktv_unit_ev(*_ktv_unit_w(_rows[0][1]['MIN'], True))
except Exception as _e:
    _ktv_problems.append(f"Lineup Scouting (counter lineup): {_e}")

# --- F. 3-man combinations -------------------------------------------------------------------------------
# Same idea as the 5-man keys but for the smaller units. The 3-man aggregates only carry MIN/PTS/+/-/GP
# (no FG%/TO), so this is scoped to net margin rather than shooting or turnovers.
# Both reset BEFORE the try: if the first half raised on a re-run, the second frame would otherwise keep its
# value from the previous run and be exported below as if it were current.
_uww_3man = None
_opp_3man = None
try:
    _uww_3man = None
    if _ktv_stints is not None and not _ktv_stints.empty and "uww_lineup" in _ktv_stints.columns:
        # Garbage time: a stint that STARTS in the 2nd half (or later) with the game already decided.
        _CR = COMBO_RULES
        _st_all = _ktv_stints.copy()
        _st_all["_min"] = pd.to_numeric(_st_all["stint_minutes"], errors="coerce").fillna(0)
        _st_all["_mc"] = pd.to_numeric(_st_all["uww_margin_change"], errors="coerce").fillna(0)
        _garbage_excludable = {"start_prev_uww_score", "start_prev_opp_score", "start_period"}.issubset(_st_all.columns)
        if _garbage_excludable:
            _start_margin = (pd.to_numeric(_st_all["start_prev_uww_score"], errors="coerce")
                             - pd.to_numeric(_st_all["start_prev_opp_score"], errors="coerce")).abs()
            _st_all["_garbage"] = ((pd.to_numeric(_st_all["start_period"], errors="coerce") >= _CR["garbage_from_period"])
                                   & (_start_margin >= _CR["garbage_margin"])).fillna(False)
        else:
            # Older stint export, from before start position was added to lineup_stints -- nothing CAN be set
            # aside, so every trio's "competitive minutes" below silently includes any blowout stretches too.
            # This degrades the whole point of the rule, so it is stated on the key itself (not just printed
            # to the notebook run) -- a coach reading "Feature the ... combo" with no caveat has no way to
            # know the safeguard didn't actually run.
            _st_all["_garbage"] = False
            _ktv_problems.append("3-man combos: stints have no start period -- garbage time could not be excluded; "
                                 "re-run from the lineup-stint cell.")
        _clean = _st_all[~_st_all["_garbage"]]
        _clean_min_total = float(_clean["_min"].sum())
        _clean_mc_total = float(_clean["_mc"].sum())

        _recs = []
        for _, _st in _st_all.iterrows():
            _players = sorted(p.strip() for p in str(_st["uww_lineup"]).split(","))
            for _combo in _ktv_combos(_players, 3):
                _recs.append({"lineup": ", ".join(_combo), "stint_minutes": _st["_min"],
                              "uww_pts": _st.get("uww_pts", 0),
                              "uww_margin_change": _st["_mc"], "garbage": bool(_st["_garbage"]),
                              "game_date": _st.get("game_date")})
        if _recs:
            _r3 = pd.DataFrame(_recs)
            # Totals over EVERY minute -- what the brief's "Top 3-man combos" table shows (ranked by minutes).
            _uww_3man = _r3.groupby("lineup").agg(
                MIN=("stint_minutes", "sum"), PTS=("uww_pts", "sum"),
                plus_minus=("uww_margin_change", "sum"), GP=("game_date", "nunique"),
            ).reset_index().rename(columns={"plus_minus": "+/-"})
            # Competitive minutes only -- what the "Feature the ... combo" key is chosen from.
            _c3 = _r3[~_r3["garbage"]].groupby("lineup").agg(
                clean_min=("stint_minutes", "sum"), clean_pm=("uww_margin_change", "sum"),
                clean_gp=("game_date", "nunique")).reset_index()
            _g3 = _r3[_r3["garbage"]].groupby("lineup")["stint_minutes"].sum().rename("garbage_min").reset_index()
            _uww_3man = _uww_3man.merge(_c3, on="lineup", how="left").merge(_g3, on="lineup", how="left")
            _uww_3man[["clean_min", "clean_pm", "clean_gp", "garbage_min"]] = \
                _uww_3man[["clean_min", "clean_pm", "clean_gp", "garbage_min"]].fillna(0)
            _cm = _uww_3man["clean_min"]
            _uww_3man["per40"] = (_uww_3man["clean_pm"] / _cm * 40).where(_cm > 0)
            # Shrunk toward zero: a trio with few minutes can't post an extreme rate just by luck.
            _uww_3man["shrunk_per40"] = _uww_3man["clean_pm"] / (_cm + _CR["shrink_minutes"]) * 40
            # ON vs OFF: our per-40 margin in competitive minutes WITH the trio minus WITHOUT it. This is
            # what separates the trio from whoever else happened to be on the floor with them.
            _off_min = _clean_min_total - _cm
            _uww_3man["off_per40"] = ((_clean_mc_total - _uww_3man["clean_pm"]) / _off_min * 40).where(_off_min > 0)
            _uww_3man["on_off"] = _uww_3man["per40"] - _uww_3man["off_per40"]

    _opp_3man = None
    if _ktv_opp_lu is not None and not _ktv_opp_lu.empty:
        _recs = []
        for _, _r in _ktv_opp_lu.iterrows():
            _players = sorted(p.strip() for p in str(_r["lineup"]).split(","))
            if len(_players) >= 3:
                for _combo in _ktv_combos(_players, 3):
                    _recs.append({"lineup": ", ".join(_combo),
                                  "MIN": float(_r["MIN"]) if pd.notna(_r["MIN"]) else 0,
                                  "PTS": float(_r["PTS"]) if pd.notna(_r.get("PTS")) else 0,
                                  "+/-": float(_r["+/-"]) if pd.notna(_r.get("+/-")) else 0,
                                  "GP": float(_r["GP"]) if pd.notna(_r.get("GP")) else 1})
        if _recs:
            _opp_3man = pd.DataFrame(_recs).groupby("lineup").agg(
                MIN=("MIN", "sum"), PTS=("PTS", "sum"), plus_minus=("+/-", "sum"), GP=("GP", "max"),
            ).reset_index().rename(columns={"plus_minus": "+/-"})

    if _opp_3man is not None and not _opp_3man.empty:
        _worst3, _how3 = _ktv_lu_pick(_opp_3man[_opp_3man["MIN"] >= _KTV_OPP_3MAN_MIN_MINUTES], "trio")   # (12/16)
        if _how3 == "most-used good":
            _r3 = _worst3.iloc[0]
            _ktv_add("\U0001f441", f"Know their main trio ({_ktv_last_names(_r3['lineup'])})",
                     f"{_r3['+/-']:+.1f} in {_r3['MIN']:.1f} min -- {_ktv_last_names(_r3['lineup'])}",
                     _ktv_lu_why(_r3, "trio", _how3) + " Match our best defenders to them.",
                     "Lineup Scouting", "Personnel", impact=_ktv_clip(_r3["_p40"] / 20) * _ktv_unit_w(_r3["MIN"], False)[0],
                     confidence=_r3["MIN"] / 40)
            _worst3 = _worst3.iloc[0:0]
        if not _worst3.empty:
            _lines = ["Worst +/- 3-man combos:"] + [
                f"{_r['+/-']:+.1f} in {_r['MIN']:.1f} min \u2014 {_ktv_last_names(_r['lineup'])}"
                for _, _r in _worst3.iterrows()]
            _au3, _hw3 = _ktv_attack_unit([p.strip() for p in str(_worst3.iloc[0]["lineup"]).split(",")], "all three")
            _ktv_add("\U0001f512",
                     (f"Attack their main trio ({_ktv_last_names(_worst3.iloc[0]['lineup'])})" if _how3.startswith("most-used") else
                      f"Attack {_ktv_nm}'s {_ktv_last_names(_worst3.iloc[0]['lineup'])} combo") + (": " + ", ".join(_hw3) if _hw3 else ""),
                     "\n".join(_lines),
                     # (12/2) the trio's own numbers, then where it gives up points (rule A16: why it is the one to attack)
                     _ktv_lu_why(_worst3.iloc[0], "trio", _how3)
                     # (12/6, requested: what they have been bad at and how we attack them) -- replaces _ktv_lineup_bullets here
                     + "".join(" " + x for x in _au3),
                     "Lineup Scouting", "Personnel",
                     impact=_ktv_clip(-_worst3.iloc[0]['+/-'] / max(_worst3.iloc[0]['MIN'], 1) * 40 / 20) * _ktv_unit_w(_worst3.iloc[0]['MIN'], False)[0],
                     confidence=_worst3.iloc[0]['MIN'] / 40)
            _ktv_rows[-1]["evidence"] = str(_ktv_rows[-1].get("evidence") or "") + _ktv_unit_ev(*_ktv_unit_w(_worst3.iloc[0]['MIN'], False))
            _ktv_rows[-1].update({"unit_players": "; ".join(p.strip() for p in str(_worst3.iloc[0]["lineup"]).split(",")),
                                  "unit_pm": float(_worst3.iloc[0]["+/-"]), "unit_min": float(_worst3.iloc[0]["MIN"]), "unit_kind": "combo"})

    if _uww_3man is not None and not _uww_3man.empty and "shrunk_per40" in _uww_3man.columns:
        _CR = COMBO_RULES
        _elig = _uww_3man[(_uww_3man["clean_min"] >= _CR["min_minutes"])
                          & (_uww_3man["clean_gp"] >= _CR["min_games"])
                          & (_uww_3man["shrunk_per40"] > 0)
                          & (_uww_3man["on_off"] > _CR["min_on_off"])]
        # Trios drawn from the same five-man unit that always played together have IDENTICAL numbers; listing
        # three of them says the same thing three times. Collapse each identical group to its first trio and
        # say how many others shared it -- that is itself useful (it's really one unit, not three combos).
        _ranked = _elig.sort_values("shrunk_per40", ascending=False).copy()
        _ranked["_sig"] = _ranked["clean_min"].round(2).astype(str) + "|" + _ranked["clean_pm"].round(2).astype(str)
        _dupes = _ranked.groupby("_sig")["lineup"].transform("count") - 1
        _ranked["_same_as"] = _dupes
        _best3 = _ranked.drop_duplicates("_sig").head(3)
        _n_short = int(((_uww_3man["clean_min"] > 0) & ((_uww_3man["clean_min"] < _CR["min_minutes"])
                                                         | (_uww_3man["clean_gp"] < _CR["min_games"]))).sum())
        if not _best3.empty:
            _lines = [
                f"{_ktv_last_names(_r['lineup'])}: {_r['shrunk_per40']:+.1f} per 40 after shrinkage "
                f"\u00b7 on/off {_r['on_off']:+.1f} \u00b7 {_r['clean_min']:.0f} competitive "
                f"min in {int(_r['clean_gp'])} games"
                + ("" if _garbage_excludable or _r["garbage_min"] >= 1 else
                   " \u26a0\ufe0f GARBAGE TIME NOT EXCLUDED -- stints have no start position; these minutes "
                   "may include blowout stretches")
                + (f"; {int(_r['_same_as'])} other trio(s) have identical numbers -- they only ever played "
                   "together as one unit" if _r["_same_as"] > 0 else "")
                for _, _r in _best3.iterrows()]
            # If the top trio is one of several with identical numbers, no single trio can be singled out --
            # the finding is the unit they all come from, so the headline names every player in it.
            _top = _best3.iloc[0]
            _twins = _ranked[_ranked["_sig"] == _top["_sig"]]["lineup"]
            _unit = sorted({p.strip() for l in _twins for p in str(l).split(",")})
            _headline = (f"Feature the {_ktv_last_names(', '.join(_unit))} unit" if len(_twins) > 1
                         else f"Feature the {_ktv_last_names(_top['lineup'])} combo")
            _ktv_add("", _headline,
                     "\n".join(_lines + [f"On/off: {_top['on_off']:+.1f} per 40 minutes (better with them on the floor)"]),
                     f"Our best trio: {_top['shrunk_per40']:+.1f} points per 40 minutes together, "
                     f"{_top['on_off']:+.1f} better with them on the floor than off it."
                     + "".join(" " + x for x in _ktv_lineup_bullets(
                         [p.strip() for p in str(_top["lineup"]).split(",")], us=True, label="all three"))
                     + ("" if _garbage_excludable else
                        " (Caution: garbage time couldn't be left out of these minutes on this run -- see the app.)"),
                     "Lineup Scouting", "Personnel",
                     impact=_ktv_clip(_top['shrunk_per40'] / 12) * _ktv_unit_w(_top['clean_min'], True)[0],
                     confidence=_top['clean_min'] / 120 * (1 if _garbage_excludable else 0.5))
            _ktv_rows[-1]["evidence"] = str(_ktv_rows[-1].get("evidence") or "") + _ktv_unit_ev(*_ktv_unit_w(_top['clean_min'], True))
        else:
            _ktv_problems.append(
                f"3-man combos: no trio qualified to feature ({_CR['min_minutes']}+ competitive min, "
                f"{_CR['min_games']}+ games, positive shrunk margin and on/off) -- {_n_short} trio(s) are "
                "still short of the minutes or games. No key rather than a weak one.")
except Exception as _e:
    _ktv_problems.append(f"Lineup Scouting (3-man combos): {_e}")

# Export the 3-man tables (requested: show the top three in the brief, like the five-man units). These are
# the SAME frames the "Attack their ... combo" / "Feature the ... combo" keys above are built from, written
# out rather than recomputed elsewhere, so a combo named in a key and the combo table can never disagree.
# GP is only exact for our side: ours is counted from stints; theirs is assembled from five-man season rows
# with no game dates, where max() over the units is a floor, not a count -- so it is exported as a floor.
_three_man_frames = []
if "_uww_3man" in globals() and _uww_3man is not None and not _uww_3man.empty:
    _three_man_frames.append(_uww_3man.assign(side="UWW", scouted_opponent=_ktv_short, gp_exact=True))
if "_opp_3man" in globals() and _opp_3man is not None and not _opp_3man.empty:
    _three_man_frames.append(_opp_3man.assign(side="Opponent", scouted_opponent=_ktv_short, gp_exact=False))
three_man_combos = (pd.concat(_three_man_frames, ignore_index=True) if _three_man_frames
                    else pd.DataFrame(columns=["lineup", "MIN", "PTS", "+/-", "GP", "side",
                                               "scouted_opponent", "gp_exact"]))
three_man_combos.to_csv(os.path.join(APP_DATA_DIR, "uww_three_man_combos.csv"), index=False)
print(f"  3-man combos: {int((three_man_combos['side'] == 'UWW').sum())} ours, "
      f"{int((three_man_combos['side'] == 'Opponent').sum())} {_ktv_short} -> uww_three_man_combos.csv")

# ========================================================================================================
# REBOUNDING (Data-Driven) -- every miss in their play-by-play paired with the rebound that follows it.
# Defined HERE (and reused by the game-plan cell's REBOUND TENDENCIES table) so the key, the brief's Bottom
# Line and roster reads, and the app's full table all come from one pairing -- not two copies that can drift.
#
# The brief no longer has a rebounding section (requested). Rebounding only reaches it when it's lopsided
# enough to change the plan; these are the thresholds, and the brief's Bottom Line note prints them.
# ========================================================================================================
REBOUND_RULES = {
    "min_paired": 20,     # paired misses before any team-level rate is trusted
    "crash_rate": 35,     # THEIR offensive-rebound % on their own misses at/above this -> box-out key
    "soft_rate": 65,      # THEIR defensive-rebound % on opponent misses at/below this -> crash-the-glass key
    "player_share": 35,   # one player with this % of their offensive rebounds after misses -> roster read
    "player_min": 5,      # ...and at least this many of them
}
_REB_SKIP_STOP = {"made_shot", "missed_shot", "turnover", "free_throw_made", "free_throw_missed", "jump_ball",
                  "period_end", "period_start"}
_REB_OFF_EV = {"rebound_offensive", "team_deadball_rebound_offensive"}
_REB_DEF_EV = {"rebound_defensive", "team_deadball_rebound_defensive"}


def _reb_shot_kind(ev):
    """What kind of miss -- the crash rate after a missed layup is a different number from after a three."""
    if ev["event_type"] == "free_throw_missed":
        return "Missed free throw"
    # CONFIRMED BUG (fixed 12/1): shot_type arrives as 3.0 from the CSV, so str() == "3" never matched and every missed
    # three was counted as a two-point jumper (the same fault 85 had on 11/17).
    if pd.to_numeric(ev.get("shot_type"), errors="coerce") == 3:
        return "Missed three"
    _t = str(ev.get("raw_text") or "").lower()
    if any(w in _t for w in ("layup", "lay-up", "dunk", "tip", "hook", "putback", "put back", "jam")):
        return "Missed layup / dunk"
    return "Missed two-point jumper"


def rebound_pairs(pbp, team, extra=()):
    """One row per miss: who missed, what kind, and the rebound that followed (or None). Walks forward from
    each miss inside the same game and period and stops at the first rebound; a make, another miss, a
    turnover or a period change first leaves the miss unpaired rather than crediting the wrong board.
    is_them marks misses by `team` -- offensive=True on those is THEIR offensive rebound."""
    # extra: columns of the MISS event to carry on each row (e.g. uww_lineup, play_call, player) -- added 12/1 for the
    # rebounding keys' "how have we done" lines; the default () gives exactly the old frame.
    extra = tuple(c for c in (extra or ()) if pbp is not None and c in getattr(pbp, "columns", []))
    cols = ["shooter_team", "kind", "reb_team", "reb_player", "offensive"] + [f"miss_{c}" for c in extra] + ["is_them"]
    if pbp is None or pbp.empty or not {"event_type", "team", "game_date", "event_order"}.issubset(pbp.columns):
        return pd.DataFrame(columns=cols)
    rp = pbp.copy()
    rp["event_type"] = rp["event_type"].astype(str)
    rp["_ord"] = pd.to_numeric(rp["event_order"], errors="coerce")
    gkey = ["game_date", "opponent"] if "opponent" in rp.columns else ["game_date"]
    out = []
    _reversed_games = 0
    for _, gm in rp.sort_values(gkey + ["_ord"]).groupby(gkey, dropna=False):
        # DIRECTION CHECK. The walk below goes forward from a miss to the rebound after it, which assumes
        # event_order runs OLDEST-first. Nothing guarantees that: event_order is just the row number in the
        # exported file, and a newest-first export puts every rebound BEFORE its miss -- the walk then finds
        # nothing, every miss comes back unpaired, and the table silently stays sample. The game clock settles
        # it: within a period, time remaining must go DOWN as play goes on. If it mostly goes up with
        # event_order, this game's file is newest-first and is walked in reverse.
        if "time_remaining_seconds" in gm.columns and "period" in gm.columns:
            _t = gm[["period", "_ord"]].assign(
                _sec=pd.to_numeric(gm["time_remaining_seconds"], errors="coerce")).dropna()
            _up = _down = 0
            for _, _pg in _t.groupby("period"):
                _d = _pg.sort_values("_ord")["_sec"].diff().dropna()
                _up += int((_d > 0).sum())
                _down += int((_d < 0).sum())
            if _up > _down:
                gm = gm.iloc[::-1]
                _reversed_games += 1
        evs = gm.to_dict("records")
        for i, e in enumerate(evs):
            if e["event_type"] not in ("missed_shot", "free_throw_missed"):
                continue
            # CONFIRMED BUG (fixed 12/6: "Their missed free throw: 50% offensive rebound"). A miss on the first of two free
            # throws is followed by FastScout's dead-ball team rebound for the shooting team, not a live board, so it
            # counted as an offensive rebound. Only the last free throw of a trip can be rebounded.
            if e["event_type"] == "free_throw_missed":
                _fn, _ft = pd.to_numeric(e.get("ft_num"), errors="coerce"), pd.to_numeric(e.get("ft_total"), errors="coerce")
                if pd.notna(_fn) and pd.notna(_ft) and _fn < _ft:
                    continue
            reb = None
            for nx in evs[i + 1:i + 6]:
                if nx.get("period") != e.get("period"):
                    break
                if nx["event_type"] in _REB_OFF_EV or nx["event_type"] in _REB_DEF_EV:
                    reb = nx
                    break
            # CONFIRMED CHANGE (12/6, item 26: Alma's offensive rebounding read 41%, 33% and 38% in one key). A dead-ball team
            # rebound (out of bounds, a held ball) is not a board anyone won, so the miss is left unpaired: the rate is then the
            # player-credited one, which matches the box-score ORB% (33.5 v 33.0 for Alma) that the four factors use.
            if reb is not None and str(reb.get("event_type", "")).startswith("team_deadball"):
                reb = None
                if nx["event_type"] in _REB_SKIP_STOP:
                    break
            out.append({"shooter_team": str(e.get("team")), "kind": _reb_shot_kind(e),
                        "reb_team": None if reb is None else str(reb.get("team")),
                        "reb_player": None if reb is None else reb.get("player"),
                        "offensive": None if reb is None else reb["event_type"] in _REB_OFF_EV,
                        **{f"miss_{c}": e.get(c) for c in extra}})
    df = pd.DataFrame(out, columns=cols[:-1])
    if df.empty:
        return pd.DataFrame(columns=cols)
    # CONFIRMED BUG (fixed here): a "team rebound" -- no player recorded, the raw play-by-play just credits
    # the rebound to the team itself -- doesn't always come through as event_type team_deadball_rebound_*
    # with player=None; some exports put the TEAM'S OWN NAME in the player field of an ordinary rebound
    # event instead ("Wis.-Stevens Point" as reb_player). Every consumer downstream only excluded the
    # literal word "TEAM", so a team-attributed board was counted as a "player" and could even come out on
    # top of a crasher list. Any reb_player that matches its own reb_team (case/whitespace-insensitive) is
    # a team rebound by definition, regardless of how the source text spelled it, so it's nulled out HERE,
    # once, rather than re-filtered (and potentially missed) at every place that reads reb_player.
    _rp_norm = df["reb_player"].astype(str).str.strip().str.lower()
    _rt_norm = df["reb_team"].astype(str).str.strip().str.lower()
    df.loc[df["reb_player"].notna() & (_rp_norm == _rt_norm), "reb_player"] = None
    # CONFIRMED BUG (fixed 11/25, Gustavus Adolphus brief: "find Gustavus Adolphus on every shot", "Gustavus Adolphus the
    # most (11)"): the play-by-play credited team boards to the SHORT school name ("Gustavus Adolphus") while the team
    # column says "Gustavus Adolphus Golden Gusties", so the exact match above missed them. A rebounder whose whole name
    # sits inside his own team's name (or the scouted team's name) is the team, not a player.
    _pl_n = df["reb_player"].astype(str).str.strip().str.lower()
    _tm_all = str(team).strip().lower()
    _inside = [bool(p) and p not in ("nan", "none") and len(p) >= 4 and (p in t or (bool(_tm_all) and p in _tm_all))
               for p, t in zip(_pl_n, _rt_norm)]
    df.loc[df["reb_player"].notna() & pd.Series(_inside, index=df.index), "reb_player"] = None
    df["is_them"] = df["shooter_team"] == str(team)
    if not df["is_them"].any() and str(team).strip():   # names can carry a mascot in the pbp
        df["is_them"] = df["shooter_team"].str.lower().str.contains(str(team).lower().split()[0], na=False)
    df.attrs["reversed_games"] = _reversed_games
    df.attrs["games"] = int(rp.groupby(gkey, dropna=False).ngroups)
    return df


def _ktv_box_orb():
    """{their_orb, their_allowed, our_orb, our_allowed}: offensive-rebound % from the box scores (OREB / (OREB + the other team's
    DREB)), this season's games -- the four-factor definition. {} when a box score is missing."""
    out = {}
    try:
        def _orb(box, mine):
            b = box.copy()
            for c_ in ("OREB", "DREB"):
                b[c_] = pd.to_numeric(b[c_], errors="coerce").fillna(0)
            m, o = b[mine], b[~mine]
            a_, d_ = float(m["OREB"].sum()), float(o["DREB"].sum())
            a2, d2 = float(o["OREB"].sum()), float(m["DREB"].sum())
            return (100 * a_ / (a_ + d_) if (a_ + d_) else None), (100 * a2 / (a2 + d2) if (a2 + d2) else None)
        ob, ub = _ktv_load("uww_opponent_prior_games_box_score"), _ktv_load("uww_pbp_box_score")
        if not ob.empty and {"team", "OREB", "DREB"} <= set(ob.columns):
            out["their_orb"], out["their_allowed"] = _orb(ob, ob["team"].astype(str).str.strip() == str(_ktv_short).strip())
        if not ub.empty and {"team", "OREB", "DREB"} <= set(ub.columns):
            out["our_orb"], out["our_allowed"] = _orb(ub, ub["team"].astype(str).str.contains("Whitewater", case=False, na=False))
    except Exception:
        return {}
    return out


def _ktv_glass_lines(pairs, ours_shooting, min_lineup=12, min_call=6):
    """CONFIRMED CHANGE (requested 12/1: "I don't want to make recommendations to the coaches unless we have put stuff into
    the BRIEF RULES. Instead ... more bullet points related to the data that we have available related to how we have done
    previously in this aspect ... do we crash the offensive glass well in general, with certain lineups, certain play
    calls, etc?"). Sentences of OUR OWN record on one end of the glass, from our play-by-play this season.
    ours_shooting=True: our misses (offensive glass); False: opponents' misses (defensive glass)."""
    out = []
    if pairs is None or pairs.empty:
        return out
    p = pairs[pairs["offensive"].notna()].copy()
    p["offensive"] = p["offensive"].astype(bool)
    p = p[p["is_them"]] if ours_shooting else p[~p["is_them"]]
    if len(p) < 20:
        return out
    got = p["offensive"] if ours_shooting else ~p["offensive"]          # True = the board went our way
    verb = "get back" if ours_shooting else "secure"
    what = "our own misses" if ours_shooting else "opponents' misses"
    out.append(f"This season we {verb} {100 * got.mean():.0f}% of {what} ({int(got.sum())} of {len(p)})")
    k = p.assign(_g=got).groupby("kind")["_g"].agg(["mean", "count"])
    k = k[(k["count"] >= 15) & (k.index != "Missed free throw")]
    if len(k) >= 2:
        # (fixed 12/6) the line now says whose rate it is -- it read as the opponent's next to their numbers
        out.append(f"By the kind of miss, we {verb} " + ", ".join(f"{100 * r['mean']:.0f}% after a {i.replace('Missed ', 'missed ').lower()}"
                                           for i, r in k.sort_values("mean", ascending=False).iterrows()))
    if "miss_uww_lineup" in p.columns:
        lu = p.assign(_g=got)[p["miss_uww_lineup"].notna()]
        lu = lu.groupby(lu["miss_uww_lineup"].astype(str))["_g"].agg(["mean", "count"])
        lu = lu[lu["count"] >= min_lineup].sort_values("mean", ascending=False)
        _ln = lambda s: " / ".join(uww_surname(x) for x in re.split(r"[,|/]", s) if x.strip())   # noqa: E731
        if len(lu) >= 2:
            out.append(f"Best five: {_ln(lu.index[0])} {100 * lu.iloc[0]['mean']:.0f}% ({int(lu.iloc[0]['count'])} misses); "
                       f"lowest: {_ln(lu.index[-1])} {100 * lu.iloc[-1]['mean']:.0f}% ({int(lu.iloc[-1]['count'])} misses)")
    if ours_shooting and "miss_play_call" in p.columns:
        pc = p.assign(_g=got)[p["miss_play_call"].notna() & (p["miss_play_call"].astype(str).str.strip() != "")]
        pc = pc.groupby(pc["miss_play_call"].astype(str))["_g"].agg(["mean", "count"])
        pc = pc[pc["count"] >= min_call].sort_values("mean", ascending=False)
        if len(pc):
            out.append("By play call: " + ", ".join(f"{i} {100 * r['mean']:.0f}% ({int(r['count'])} misses)"
                                                    for i, r in pc.head(3).iterrows()))
    rb = p[got]["reb_player"].dropna().astype(str)
    rb = rb[~rb.str.upper().isin(["TEAM", "NAN", ""]) & ~rb.str.contains("Whitewater", case=False)].value_counts()
    if len(rb):
        out.append(("Our offensive rebounders: " if ours_shooting else "Our defensive rebounders: ")
                   + ", ".join(f"{uww_surname(n)} {int(c)}" for n, c in rb.head(3).items()))
    return out


# The ACTION of every possession this season, for G and H: the coaches' main action, else Synergy's play type said in our
# words (P&R handler / roll man = Ball Screen, Hand Off = DHO, Off Screen = Off-Ball Screen, Cut, Spot-up, Post-up, ISO =
# Isolation). Synergy's own wording is never printed. (12/4)
_KTV_SYN2ACT = {"prballhandler": "Ball Screen", "prrollman": "Ball Screen", "pickandroll": "Ball Screen", "handoff": "DHO",
                "offscreen": "Off-Ball Screen", "cut": "Cut", "spotup": "Spot-up", "postup": "Post-up", "iso": "Isolation"}
_KTV_BAD_ACT = {"offensiverebound", "putback", "transition", "noaction", "noactiontagged", "isolation"}
_KTV_ACT_CLIPS = {}


def _ktv_act_clips():
    if "d" in _KTV_ACT_CLIPS:
        return _KTV_ACT_CLIPS["d"]
    d = _ktv_pool_plus(_ktv_this_season(_ktv_load("uww_play_calls")))      # (12/17) + their Synergy-only games: one average
    try:
        d = d[~d["decode_quality"].isin(["Needs review"])].copy()
        if "skipped" in d.columns and _skip_drops():
            d = d[d["skipped"].astype(str).str.lower() != "true"]
        d["_pts"] = pd.to_numeric(d["points"], errors="coerce")
        d = d[uww_is_possession(d)]                       # (12/6) the shared possession rule
        _sy = d["synergy_play_type"].map(lambda v: _KTV_SYN2ACT.get(_ktv_nk(v), "")) if "synergy_play_type" in d.columns \
            else pd.Series("", index=d.index)
        d["_act"] = d["primary_action"].map(_ktv_txt) if "primary_action" in d.columns else ""
        d.loc[d["_act"] == "", "_act"] = _sy[d["_act"] == ""]
    except Exception:
        d = pd.DataFrame()
    _KTV_ACT_CLIPS["d"] = d
    return d


# --- G. Feature our best look ----------------------------------------------------------------------------
# CONFIRMED CHANGE (requested 12/4, River Falls analysis: "Feature our best look: BLOB ... usually out of Motion -- This
# doesn't make sense. BLOB can't be out of Motion and BLOBs are not a Play Call or Play Call Subcategory"). It matched our
# "series" names (BLOB, Motion ...) against the same names run against them, which mixes a situation, a play call and
# another team's vocabulary. Now: OUR half-court LOOKS (play call + subcategory, see _ktv_look; never an inbounds play or a
# bare Motion) that score at or above our average on KTV_BEST_LOOK_MIN_USES+ possessions, matched to them through the
# look's main ACTION -- what every team has scored against them on that action (KTV_LOOK_MIN_POSS+). The look whose
# action they defend worst is the one to feature. The older series version is below, switched off
# (KTV_BEST_LOOK_BY_SERIES = True brings it back).
_KTV_BEST_LOOK_MIN_USES = int(globals().get("KTV_BEST_LOOK_MIN_USES", 8))     # (12/12) was 5
try:
    _gc = _ktv_act_clips()
    if _gc.empty or not {"offense_team", "defense_team"} <= set(_gc.columns):
        raise ValueError("no tagged possessions yet")
    _sitg = _gc["play_situation"].astype(str).str.replace(r"\s*\(ATO\)$", "", regex=True).str.strip().str.lower() \
        if "play_situation" in _gc.columns else pd.Series("half court", index=_gc.index)
    _ourg = _gc[_gc["offense_team"].astype(str).str.contains("Whitewater", case=False, na=False)
                & (_gc["possession_side"].astype(str) != "Defense" if "possession_side" in _gc.columns else True)]
    _ourg_avg = float(_ourg["_pts"].mean()) if len(_ourg) else None
    _ourh = _ourg[(_sitg.reindex(_ourg.index) == "half court")
                  & ~_ourg["decode_quality"].isin(["Untagged"])]
    _ourh = _ourh.assign(_look=_ktv_looks(_ourh))
    _ourh = _ourh[_ourh["_look"].notna() & ~_ourh["_look"].astype(str).str.match(r"(?i)^(blob|slob|elob)\b")]
    _vsg = _gc[_gc["defense_team"].astype(str) == str(_ktv_short)]
    _vsg_all = float(_vsg["_pts"].mean()) if len(_vsg) else None
    _vsa = _vsg[(_vsg["_act"] != "") & ~_vsg["_act"].map(_ktv_nk).isin(_KTV_BAD_ACT)].groupby("_act")["_pts"].agg(["mean", "count"])
    _vsa = _vsa[_vsa["count"] >= int(globals().get("KTV_LOOK_MIN_POSS", 6))]
    if _ourh.empty or _vsa.empty or _ourg_avg is None or _vsg_all is None:
        raise ValueError("not enough tagged possessions of ours, or run against them, to compare")
    # CONFIRMED BUG (fixed 12/5, Alma: "Is this really our best play call?" -- "Feature our best look: Twins Left", 0.82 PPP
    # against our 0.80). Looks were ranked by what THEY allow on the look's action, and every look built on the Ball Screen tied
    # (1.19), so the tie went to the look with the most possessions -- Twins Left (11) over Zona (1.29 on 7) and Isolation
    # (1.13 on 8). Now each look is ranked on BOTH edges, each pulled toward even by its sample (KTV_LOOK_SHRINK, 6
    # possessions): ours (its PPP against our average) + theirs (what they allow on its action against their average; 0 when
    # they have no KTV_LOOK_MIN_POSS possessions on it -- untested is not weak). A look must beat our average after the pull.
    _shk = float(globals().get("KTV_LOOK_SHRINK", 6))
    _cands = []
    for _lk_, _g in _ourh.groupby("_look"):
        if len(_g) < _KTV_BEST_LOOK_MIN_USES:
            continue
        _us_e = (float(_g["_pts"].sum()) + _ourg_avg * _shk) / (len(_g) + _shk) - _ourg_avg
        if _us_e <= 0:
            continue
        _ac = _g["_act"][_g["_act"] != ""].value_counts()
        _ac = [a for a in _ac.index if a in _vsa.index]
        _a = _ac[0] if _ac else (_g["_act"][_g["_act"] != ""].value_counts().index[0] if (_g["_act"] != "").any() else "")
        if _a in _vsa.index:
            _n_a = int(_vsa.loc[_a, "count"])
            _th_v = float(_vsa.loc[_a, "mean"])
            _th_e = (_th_v * _n_a + _vsg_all * _shk) / (_n_a + _shk) - _vsg_all
        else:
            _th_v, _th_e = float("nan"), 0.0
        if _th_e < 0:
            continue                       # built on an action they defend better than their average
        _cands.append((_th_v, _lk_, _a, _g, _us_e + _th_e, _us_e, _th_e))
    if not _cands:
        raise ValueError("none of our better looks runs an action they defend worse than their average")
    _cands.sort(key=lambda c: -c[4])
    _them, _lk_, _a, _g = _cands[0][:4]
    _pl = _g["player"].map(_ktv_txt)
    _pl = _pl[_pl != ""].value_counts()
    _who = _pl.index[0] if len(_pl) and int(_pl.iloc[0]) >= 2 else None
    _ka = (f" ({_a})" if _a and _ktv_nk(_a) not in _ktv_nk(_lk_) else "")
    _ktv_add("\U0001f3c0", f"Feature our best look: {_lk_}{_ka}",
             "\n".join([f"Us: {_lk_} {_g['_pts'].mean():.2f} PPP ({len(_g)} Poss) vs our {_ourg_avg:.2f} average",
                         (f"Them: every team scores {_them:.2f} PPP against {_ktv_nm} on the {_a} "
                          f"({int(_vsa.loc[_a, 'count'])} Poss) vs {_vsg_all:.2f} overall" if _a in _vsa.index else
                          f"Them: too few possessions against {_ktv_nm} on the {_a or 'look'} to say")]
                        + [f"Also: {c[1]} -- {c[3]['_pts'].mean():.2f} PPP ({len(c[3])} Poss)"
                           + (f", they allow {c[0]:.2f} on the {c[2]}" if c[0] == c[0] else "") for c in _cands[1:3]]),
             # (12/6, item 18) the look is counted in the HALF COURT (that is how it was picked) -- said so, since the play's own
             # row in the tables counts every possession it was run (Zona: 1.29 on 7 here, 1.12 on 8 with an ATO)
             # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
             _ktv_links_at(f"We score {_g['_pts'].mean():.2f} PPP on {_lk_} in the half court ({len(_g)} Poss), {_ktv_vs(_g['_pts'].mean(), _ourg_avg, 'our')}"
                           + (f", and it is built on the {_a}, where {_ktv_nm} give up {_them:.2f} ({int(_vsa.loc[_a, 'count'])} Poss), "
                              f"{_ktv_vs(_them, _vsg_all)}" if _a in _vsa.index else "") + ".",
                           [(f"in the half court ({len(_g)} Poss", _g)]
                           + ([(f"give up {_them:.2f} ({int(_vsa.loc[_a, 'count'])} Poss", _vsg[_vsg["_act"] == _a])] if _a in _vsa.index else []),
                           f"{_lk_}")
             + (" " + _ktv_links_at(f"{uww_surname(str(_who))} finishes it most ({int(_pl.iloc[0])} of {len(_g)}).",
                                    [(f"({int(_pl.iloc[0])} of {len(_g)}", _g[_g["player"].map(_ktv_txt) == _who])], f"{_lk_}") if _who else "")
             + ("".join(" " + _ktv_links_at(f"Next best: {c[1]} ({c[3]['_pts'].mean():.2f} PPP, {len(c[3])} Poss).",
                                            [(f"({c[3]['_pts'].mean():.2f} PPP, {len(c[3])} Poss", c[3])], f"{c[1]}") for c in _cands[1:2])),
             "Data-Driven", "Offense",
             impact=_ktv_clip(0.3 + _cands[0][5] / 0.5 + _cands[0][6] / 0.6),
             confidence=min(len(_g), int(_vsa.loc[_a, "count"]) if _a in _vsa.index else len(_g)) / 20)
except Exception as _e:
    _ktv_problems.append(f"Data-Driven (feature our best look): {_e}")

# --- G (old). Feature our best look, by series -- off unless KTV_BEST_LOOK_BY_SERIES ------------------------------
# Redesigned (requested): this used to rank our own shot MECHANICS in isolation (catch-and-shoot vs drive vs
# putback etc., from the Synergy-style chain tags) and crown whichever had the best points-per-attempt, with
# no check on whether the opponent is actually bad at stopping it, and no floor on real opportunity -- a hot
# few putbacks could top the list with no real rebounding edge behind it (a "Putback" mechanic and offensive
# rebounding volume are two different things; PPA on the rare putbacks we get says nothing about whether we
# generate enough of them to matter -- see REBOUND_RULES / the rebounding key for that check). It now looks
# at named SERIES (the same vocabulary as HOW WE RUN OFFENSE / WHAT TO PLAY THEM IN) and requires BOTH
# halves of the matchup: a series we're genuinely good at, that this opponent has ALSO been bad at defending
# against whoever else has run it against them this season -- not just something we happen to run well.
_G_MIN_OUR_USES = 6       # our own tagged possessions in a series before its PPP is trusted
_G_MIN_THEIR_ALLOWED = 5  # possessions run against them (by anyone) before their allowed-PPP is trusted

try:
    if not globals().get("KTV_BEST_LOOK_BY_SERIES", False):
        raise StopIteration                                # (12/4) replaced by the look-based G above
    _pcs = _ktv_load("uww_play_call_summary")
    if not _pcs.empty and "possession_side" in _pcs.columns:
        _pcs = _pcs[_pcs["possession_side"].astype(str) != "Defense"]   # OUR offense only (see _ktv_offense_only)
    _our_series = pd.DataFrame()
    _our_avg_ppp = None
    if not _pcs.empty and {"side", "level", "name", "uses", "ppp"}.issubset(_pcs.columns):
        _os = _pcs[(_pcs["side"] == "UWW") & (_pcs["level"] == "Series")]
        if "team_ppp" in _os.columns and _os["team_ppp"].notna().any():
            _our_avg_ppp = float(pd.to_numeric(_os["team_ppp"], errors="coerce").dropna().iloc[0])
        _our_series = _os[(pd.to_numeric(_os["uses"], errors="coerce") >= _G_MIN_OUR_USES)
                          & pd.to_numeric(_os["ppp"], errors="coerce").notna()
                          & ~_os["name"].map(_ktv_is_generic)]          # (12/4) "Feature our best look: Motion" says nothing

    _clips = _ktv_this_season(_ktv_load("uww_play_calls"))      # (12/2) rule C1
    _their_def_series = pd.DataFrame()
    if not _clips.empty and {"side", "possession_side", "play_series", "points",
                             "decode_quality"}.issubset(_clips.columns):
        # Possessions where THEY were defending (someone else had the ball) -- the offense's series is what
        # was run AGAINST their defense, so its PPP here is how well THEY defend that series.
        _d = _clips[(_clips["side"] == "Opponent") & (_clips["possession_side"] == "Defense")
                    & (~_clips["decode_quality"].isin(["Needs review", "Untagged"])) & _clips["play_series"].notna()].copy()
        if not _d.empty:
            _d["_pts"] = pd.to_numeric(_d["points"], errors="coerce")
            _agg = _d.groupby("play_series").agg(
                uses=("play_series", "size"), pts=("_pts", "sum"),
                known=("_pts", lambda s: s.notna().sum())).reset_index()
            _agg["ppp"] = _agg["pts"] / _agg["known"].replace(0, pd.NA)
            _their_def_series = _agg[(_agg["uses"] >= _G_MIN_THEIR_ALLOWED) & _agg["ppp"].notna()]

    if _our_series.empty or _their_def_series.empty:
        _ktv_problems.append(
            "Data-Driven (feature our best look): not enough tagged data yet on both sides -- our own "
            f"series usage ({_G_MIN_OUR_USES}+ needed) and what's been run against this opponent by anyone "
            f"({_G_MIN_THEIR_ALLOWED}+ needed) -- to cross-reference a matchup-specific best look.")
    else:
        _merged = _our_series.merge(_their_def_series, left_on="name", right_on="play_series",
                                    suffixes=("_us", "_them"))
        # Both sides have to clear a real bar, not just whichever series happens to overlap: our own PPP
        # has to be at or above our season average (one of our BETTER series, not just an eligible one), and
        # theirs has to be a real number (their allowed-PPP, already required to be non-null above).
        if _our_avg_ppp is not None:
            _merged = _merged[_merged["ppp_us"] >= _our_avg_ppp]
        if _merged.empty:
            _ktv_problems.append(
                "Data-Driven (feature our best look): no series is both above our own season average AND "
                "has enough tagged possessions run against this opponent to compare -- nothing to feature "
                "yet that's specific to this matchup.")
        else:
            # Ranked by how much THEY give up on it -- among series we're already good at, the one that
            # hurts their defense the most is the one to call.
            _best = _merged.sort_values("ppp_them", ascending=False).iloc[0]
            _lineup_txt = None
            _best_clips = _clips[(_clips["side"] == "UWW") & (_clips.get("possession_side") != "Defense")
                                 & (_clips["play_series"].astype(str) == str(_best["name"]))] \
                if not _clips.empty else pd.DataFrame()
            if not _best_clips.empty and "on_court_lineup" in _best_clips.columns:
                _lu_rows = _best_clips[_best_clips["on_court_lineup"].notna()]
                if not _lu_rows.empty:
                    _lu_vc = _lu_rows["on_court_lineup"].astype(str).value_counts()
                    if len(_lu_vc):
                        _lineup_txt = f"Runs it most: {_ktv_last_names(_lu_vc.index[0])}"
            _play_txt = _ktv_top_play_text(_best_clips) if not _best_clips.empty else None
            _play_name = _ktv_top_play_name(_best_clips) if not _best_clips.empty else None
            # CONFIRMED CHANGE (coach: keys must read as a plain sentence). The brief prints HEADLINE -- REASONING;
            # the reasoning is now one coaching sentence, and the lineup / play-call detail sits in the evidence.
            _how_in = (f", usually out of {_play_name}" if _play_name and _play_name.lower() != str(_best["name"]).lower() else "")
            _ktv_add("\U0001f3c0", f"Feature our best look: {_best['name']}",
                     "\n".join(p for p in (
                         f"Us: {_best['ppp_us']:.2f} PPP ({int(_best['uses_us'])} Poss) this season "
                         f"vs our {_our_avg_ppp:.2f} average",
                         f"Them: opponents scored {_best['ppp_them']:.2f} PPP running this against {_ktv_nm} on "
                         f"({int(_best['uses_them'])} Poss)", _lineup_txt, _play_txt) if p),
                     f"We score {_best['ppp_us']:.2f} a possession on it and {_ktv_nm} gives up "
                     f"{_best['ppp_them']:.2f} defending it -- go to it early{_how_in}.",
                     "Data-Driven", "Offense",
                     impact=(0.3 + (_best['ppp_us'] - _our_avg_ppp) / 0.5) if _our_avg_ppp else 0.5, confidence=min(_best['uses_us'], _best['uses_them']) / 20)
except StopIteration:
    pass
except Exception as _e:
    _ktv_problems.append(f"Data-Driven (feature our best look): {_e}")

# --- H. Attack their weakest look ------------------------------------------------------------------------
# CONFIRMED CHANGE (requested 12/4: "Attack their weakest look ... should be related to the Play Calls, Play Call
# Subcategories, Actions and Players that are in the table below. I do not know where the 'Cut to the basket' comes from,
# I think that's from Synergy wording"). It used to rank Synergy's own shot types ("Cut to the basket") from the
# play-by-play. Now: every tagged possession run AGAINST them this season, by its main ACTION as the coaches tagged it
# (another team's play-call names mean nothing to us, the actions do); the action they defend worst (KTV_LOOK_MIN_POSS+
# possessions, at least KTV_LOOK_MIN_GAP_PPP above what they allow overall). Then OUR side of it: the looks (play call +
# subcategory) we run it out of, and the player who finishes it best -- the same names as the Play call summary table.
# Not enough tagged film -> no key (never Synergy's wording instead).
_KTV_LOOK_MIN_POSS = int(globals().get("KTV_LOOK_MIN_POSS", 8))     # (12/12) was 6
_KTV_LOOK_MIN_GAP = float(globals().get("KTV_LOOK_MIN_GAP_PPP", 0.10))
try:
    _hc = _ktv_this_season(_ktv_load("uww_play_calls"))
    _need = {"defense_team", "offense_team", "primary_action", "points", "decode_quality"}
    if _hc.empty or not _need <= set(_hc.columns):
        raise ValueError("no tagged possessions with a main action yet")
    _hc = _hc[~_hc["decode_quality"].isin(["Needs review"])].copy()
    if "skipped" in _hc.columns and _skip_drops():
        _hc = _hc[_hc["skipped"].astype(str).str.lower() != "true"]
    _hc["_pts"] = pd.to_numeric(_hc["points"], errors="coerce")
    _hc = _hc[uww_is_possession(_hc)]                  # (12/6) the shared possession rule
    # the action: the coaches' main action; where they tagged none, Synergy's play type said in our words (a P&R ball
    # handler = Ball Screen, a hand off = DHO, ...) -- most possessions against an opponent are other teams', which carry
    # few coach actions. Synergy's own wording ("Cut to the basket") is never printed.
    _SYN2ACT = {"prballhandler": "Ball Screen", "prrollman": "Ball Screen", "pickandroll": "Ball Screen", "handoff": "DHO",
                "offscreen": "Off-Ball Screen", "cut": "Cut", "spotup": "Spot-up", "postup": "Post-up", "iso": "Isolation"}
    _syn_a = _hc["synergy_play_type"].map(lambda v: _SYN2ACT.get(_ktv_nk(v), "")) if "synergy_play_type" in _hc.columns \
        else pd.Series("", index=_hc.index)
    _hc["_act"] = _hc["primary_action"].map(_ktv_txt)
    _hc.loc[_hc["_act"] == "", "_act"] = _syn_a[_hc["_act"] == ""]
    _bad_act = {"offensiverebound", "putback", "transition", "noaction", "noactiontagged", "isolation"}
    _vs = _hc[(_hc["defense_team"].astype(str) == str(_ktv_short)) & (_hc["_act"] != "")]
    _vs_all = _hc[_hc["defense_team"].astype(str) == str(_ktv_short)]
    _vs = _vs[~_vs["_act"].map(_ktv_nk).isin(_bad_act)]
    if len(_vs_all) < 2 * _KTV_LOOK_MIN_POSS or _vs.empty:
        raise ValueError(f"only {len(_vs_all)} tagged possession(s) against them so far")
    # (12/6, item 17) "overall" = the all-film average every key uses (_ktv_all_poss = team_baselines), not this frame's
    _ap = _ktv_all_poss()
    _apv = _ap[_ap["defense_team"].astype(str) == str(_ktv_short)]["_pts"] if not _ap.empty and "defense_team" in _ap.columns else pd.Series(dtype=float)
    _v0 = float(_apv.mean()) if len(_apv) else float(_vs_all["_pts"].mean())
    _ga = _vs.groupby("_act")["_pts"].agg(["mean", "count"])
    _ga = _ga[_ga["count"] >= _KTV_LOOK_MIN_POSS]
    _ga = _ga.assign(_adj=(_ga["mean"] * _ga["count"] + _v0 * 8) / (_ga["count"] + 8))     # pulled toward their normal
    _ga = _ga[_ga["mean"] >= _v0 + _KTV_LOOK_MIN_GAP].sort_values("_adj", ascending=False)
    if _ga.empty:
        raise ValueError(f"no action scores {_KTV_LOOK_MIN_GAP:.2f}+ PPP above what they allow overall on "
                         f"{_KTV_LOOK_MIN_POSS}+ tagged possessions")
    _wa = _ga.index[0]
    _wr = _ga.iloc[0]
    _wa_clips = _vs[_vs["_act"] == _wa]
    # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
    _bul = [_ktv_links_at(f"They give up {_wr['mean']:.2f} PPP on the {_wa} ({int(_wr['count'])} Poss), {_ktv_vs(_wr['mean'], _v0)}.",
                          [(f"on the {_wa} ({int(_wr['count'])} Poss", _wa_clips)], f"{_wa} against {_ktv_nm}")]
    # OUR side: the same action in our own offense (main action, or any action of the play)
    _us = _hc[_hc["offense_team"].astype(str).str.contains("Whitewater", case=False, na=False)]
    if "possession_side" in _us.columns:
        _us = _us[_us["possession_side"].astype(str) != "Defense"]
    _wk = _ktv_nk(_wa)
    _ua = _us["play_actions"].astype(str).map(lambda v: any(_ktv_nk(a) == _wk for a in v.split("|"))) \
        if "play_actions" in _us.columns else pd.Series(False, index=_us.index)
    _um = _us[(_us["_act"].map(_ktv_nk) == _wk) | _ua]
    _hd_look = None
    if len(_um) >= _KTV_WITHIN_MIN:
        _apu = _ap[_ap["offense_team"].astype(str).str.contains("Whitewater", case=False, na=False)]["_pts"] \
            if not _ap.empty and "offense_team" in _ap.columns else pd.Series(dtype=float)
        _u0 = float(_apu.mean()) if len(_apu) else float(_us["_pts"].mean())
        _lk = _um.assign(_look=_ktv_looks(_um))
        _lk = _lk[_lk["_look"].notna()]
        _lg = _lk.groupby("_look")["_pts"].agg(["mean", "count"]).sort_values(["count", "mean"], ascending=False)
        _lg = _lg[_lg["count"] >= 2].head(2)
        if len(_lg):
            _hd_look = _lg.index[0]
            _names = _ktv_and([f"{i} ({r['mean']:.2f} PPP, {int(r['count'])} Poss)" for i, r in _lg.iterrows()])
            _bul[0] = _bul[0].rstrip(".") + f", and we score {_um['_pts'].mean():.2f} on ours ({len(_um)} Poss), {_ktv_vs(_um['_pts'].mean(), _u0, 'our')}."
            _ktv_links_at(_bul[0], [(f"on the {_wa} ({int(_wr['count'])} Poss", _wa_clips), (f"on ours ({len(_um)} Poss", _um)], f"{_wa}")
            _bul.append(_ktv_links_at(f"We run it most out of {_names}.", [(f"{i} ({r['mean']:.2f} PPP, {int(r['count'])} Poss", _lk[_lk["_look"] == i])
                                                                          for i, r in _lg.iterrows()], f"{_wa} - UW-Whitewater"))
        _pg = _um.assign(_pl=_um["player"].map(_ktv_txt))
        _pg = _pg[_pg["_pl"] != ""].groupby("_pl")["_pts"].agg(["mean", "count"])
        _pg = _pg[_pg["count"] >= _KTV_WITHIN_MIN].sort_values(["mean", "count"], ascending=False)
        if len(_pg) and float(_pg.iloc[0]["mean"]) > float(_um["_pts"].mean()):
            _pn = _pg.index[0]
            _bul.append(_ktv_links_at(f"{uww_surname(str(_pn))} finishes ours best ({_pg.iloc[0]['mean']:.2f} PPP, {int(_pg.iloc[0]['count'])} Poss).",
                                      [(f"({_pg.iloc[0]['mean']:.2f} PPP, {int(_pg.iloc[0]['count'])} Poss", _um[_um["player"].map(_ktv_txt) == _pn])],
                                      f"{_pn} on the {_wa}"))
    else:
        _bul.append(f"We have only {len(_um)} tagged {_wa} possession{'s' if len(_um) != 1 else ''} of our own so far.")
    _ev_h = "\n".join([f"Against {_ktv_nm} (every team, tagged): {_wa} {_wr['mean']:.2f} PPP on {int(_wr['count'])} "
                        f"possessions vs {_v0:.2f} on {len(_vs_all)} overall"]
                       + [f"{i}: {r['mean']:.2f} PPP on {int(r['count'])}" for i, r in _ga.iloc[1:4].iterrows()])
    _ktv_add("\U0001f3af", f"Attack their weakest look: the {_wa}" + (f" ({_hd_look})" if _hd_look else ""),
             _ev_h, " ".join(_bul), "Data-Driven", "Offense",
             impact=_ktv_clip(0.15 + (float(_wr["_adj"]) - _v0) / 0.6), confidence=float(_wr["count"]) / 25)
except Exception as _e:
    _ktv_problems.append(f"Data-Driven (attack their weakest look): {_e}")

# --- I. What their offense goes to most ------------------------------------------------------------------
# The complement to H: by VOLUME rather than efficiency, for defensive prep rather than offensive attack.
try:
    _own = _ktv_tag_shots(_ktv_load("uww_opponent_prior_games_pbp"), team=_ktv_short)
    if not _own.empty:
        _g = _own[_own["_mechanic"].notna() & _own["_contest"].notna()].groupby(
            ["_mechanic", "_contest"]).agg(Attempts=("_make", "count"), Makes=("_make", "sum")).reset_index()
        _g = _g[_g["Attempts"] >= 5]
        if not _g.empty:
            _g["FG%"] = 100 * _g["Makes"] / _g["Attempts"]
            _top = _g.nlargest(1, "Attempts").iloc[0]
            _hd_i = f"What {_ktv_nm} goes to most: {_ktv_describe_look(_top['_mechanic'], _top['_contest'])}"
            _ev_i = f"{int(_top['Attempts'])} attempts, {_top['FG%']:.0f}% -- across their games before UWW"
            _rs_i = ("What their offense goes to most often, regardless of how well it's worked -- worth a "
                     "specific defensive scheme item to take away.")
            # CONFIRMED CHANGE (requested 11/30: "This key needs to be worded differently. Something closer to 'Don't allow them to
            # drive to the basket'. Again, it should have additional information about which player on <opponent> will attempt to
            # drive the most. Which player on our team gives up the most drive attempts, etc."). Only when the most-used look IS the
            # drive to the basket; any other look keeps the old wording. Everything says how many attempts it rests on.
            if str(_top["_mechanic"]) == "Drive to the basket":
                try:
                    _SM = 15                                     # under this many attempts a number is called a small sample
                    _lastn = lambda nm: uww_surname(str(nm)) if str(nm).strip() else str(nm)
                    _dm = _own[_own["_mechanic"] == "Drive to the basket"]
                    _by = _dm.groupby("player").agg(att=("_make", "count"), mk=("_make", "sum")).sort_values("att", ascending=False)
                    _tot = int(_by["att"].sum())
                    _pl_txt = []
                    for _pn_, _r_ in _by.head(3).iterrows():
                        _pl_txt.append(f"{_pn_} {int(_r_['att'])} ({100 * _r_['mk'] / _r_['att']:.0f}% FG)")
                    _hd_i = f"Don't allow {_ktv_nm} to drive to the basket"     # (12/12) was the first word: "Don't allow Cal to drive"
                    # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
                    _rs = [f"Driving is their most-used shot: they make {_top['FG%']:.0f}% ({int(_top['Makes'])} of {int(_top['Attempts'])})"
                           + (f", {'above' if _top['FG%'] >= 100 * _own['_make'].mean() else 'below'} their {100 * _own['_make'].mean():.0f}% on everything"
                              if len(_own) else "") + "."]
                    _ktv_links_at(_rs[0], [(f"({int(_top['Makes'])} of {int(_top['Attempts'])}", _dm)], f"{_ktv_nm} drives")
                    if len(_by):
                        # CONFIRMED CHANGE (requested 12/10: "Yes, and make sure these are generalized to all scouting briefs and all similar keys to victory")
                        # each driver with how many and how often he makes them, then where the drives start
                        # CONFIRMED CHANGE (requested 12/12: "Yes, build those." -- the Cal Lutheran Defense review)
                        # the drivers with real volume (5+ drives, the top four by drives), listed by how often they make them; one who
                        # makes them 5+ points better than the team does on drives, on 8+, is named in the headline
                        _bv = _by[_by["att"] >= 5].head(4).assign(_fg=lambda b_: 100 * b_["mk"] / b_["att"]).sort_values(["_fg", "att"], ascending=False)
                        if _bv.empty:
                            _bv = _by.head(3).assign(_fg=lambda b_: 100 * b_["mk"] / b_["att"])
                        _bv = _bv.head(3)
                        _tfg = 100 * float(_by["mk"].sum()) / max(float(_by["att"].sum()), 1)
                        _fr = [(f"{_lastn(i)} makes {r_['_fg']:.0f}% of his drives ({int(r_['mk'])} of {int(r_['att'])}" if j_ == 0 else
                                f"{_lastn(i)} {r_['_fg']:.0f}% ({int(r_['mk'])} of {int(r_['att'])}", i) for j_, (i, r_) in enumerate(_bv.iterrows())]
                        _sx = _fr[0][0] + ")" + (", " + _ktv_and([f + ")" for f, _i in _fr[1:]]) if len(_fr) > 1 else "") + "."
                        if len(_bv) and float(_bv.iloc[0]["_fg"]) >= _tfg + 5 and int(_bv.iloc[0]["att"]) >= 8:
                            _hd_i = f"Don't allow {_ktv_nm} to drive to the basket, {_lastn(_bv.index[0])} most of all"
                        _rs.append(_ktv_links_at(_sx, [(f, _dm[_dm["player"] == i]) for f, i in _fr], f"{_ktv_nm} drives"))
                        if "video_description" in _dm.columns:
                            _ORG = {"p&r ball handler": "off a ball screen", "spot-up": "attacking a closeout", "transition": "in transition",
                                    "isolation": "in isolation", "hand off": "off a handoff", "off screen": "coming off a screen",
                                    "cut": "on a cut", "post-up": "from the post", "offensive rebound": "off an offensive rebound"}
                            _og = _dm["video_description"].astype(str).map(lambda d_: (lambda p_: (p_[1] if len(p_) > 1 and re.match(r"^\d+\s", p_[0]) else p_[0]))(
                                [z.strip() for z in d_.split(">")]).strip().lower())
                            _ogc = _og[_og.isin(list(_ORG))].value_counts()
                            _ogc = _ogc[_ogc >= 5].head(3)
                            if len(_ogc):
                                _of = [(f"{_ORG[k_]} ({int(v_)}", _dm[_og == k_]) for k_, v_ in _ogc.items()]
                                _so = "Most start " + _of[0][0] + ")" + (", then " + _ktv_and([f + ")" for f, _r in _of[1:]]) if len(_of) > 1 else "") + "."
                                # (12/12) when transition is the biggest share, say how big ("Half of them start in transition")
                                if _ogc.index[0] == "transition":
                                    _shr = int(_ogc.iloc[0]) / max(len(_dm), 1)
                                    _lead_w = ("Half" if 0.45 <= _shr <= 0.55 else "Most" if _shr > 0.55 else "A third" if 0.3 <= _shr < 0.45 else "Many")
                                    _of[0] = (f"in transition ({int(_ogc.iloc[0])} of {len(_dm)}", _of[0][1])
                                    _so = (f"{_lead_w} of them start " + _of[0][0] + ")"
                                           + (", the rest mostly " + _ktv_and([f + ")" for f, _r in _of[1:]]) if len(_of) > 1 else "") + ".")
                                _rs.append(_ktv_links_at(_so, _of, f"{_ktv_nm} drives"))
                    _ev_lines = [f"{int(_top['Attempts'])} drive attempts, {_top['FG%']:.0f}% -- across their games before UWW"
                                 + (" (small sample)" if int(_top["Attempts"]) < _SM else ""),
                                 "Who drives it (attempts, FG%): " + "; ".join(_pl_txt) if _pl_txt else ""]
                    # OUR side: opponents' drive attempts against us. The play-by-play has no defender, so this is who was ON THE FLOOR
                    # when each one was taken, per 40 minutes, against the team's own rate -- a pointer, not proof who got beat.
                    _ours_ev = _ktv_tag_shots(_ktv_load("uww_pbp_events"), exclude_team="UW-Whitewater")
                    _bx = _ktv_load("uww_pbp_box_score")
                    if not _ours_ev.empty and not _bx.empty and "uww_lineup" in _ours_ev.columns:
                        _od = _ours_ev[(_ours_ev["_mechanic"] == "Drive to the basket") & _ours_ev["uww_lineup"].notna()]
                        _bx = _bx[_bx["team"].astype(str).str.contains("Whitewater", case=False, na=False)]
                        _mins = pd.to_numeric(_bx["MIN"], errors="coerce").groupby(_bx["player"]).sum()
                        _team_min = float(_mins.sum()) / 5.0
                        if len(_od) and _team_min > 0:
                            _team_rate = 40.0 * len(_od) / _team_min
                            _rows = []
                            for _pl in _mins.index:
                                if _mins[_pl] < 40:
                                    continue
                                _n_on = int(_od["uww_lineup"].astype(str).str.contains(re.escape(str(_pl)), regex=True).sum())
                                _rows.append((_pl, _n_on, 40.0 * _n_on / _mins[_pl]))
                            _rows.sort(key=lambda x: (-x[2], -x[1]))
                            if _rows:
                                _top3 = _rows[:3]
                                # CONFIRMED CHANGE (requested 11/30: "Because it is a small gap between our listed defender and the team
                                # rate, it should say that instead of listing a player"): when even the highest on-floor rate is under
                                # 115% of the team rate, no player is named in the reasoning -- it says the gap is small. The
                                # per-player numbers stay in the evidence.
                                _small_n = len(_od) < _SM * 2
                                if _top3[0][2] < 1.15 * _team_rate:
                                    pass                 # (12/7) nothing points at one player -- the line is left out
                                else:
                                    _rs.append("On our side, " + ", ".join(f"{_lastn(p)} ({r:.1f} per 40)" for p, n, r in _top3)
                                               + f" were on the floor for the most drive attempts against us (team {_team_rate:.1f} per 40; "
                                               f"based on who was on the floor -- the play-by-play doesn't say who guarded the ball).")
                                _ev_lines.append(f"Drive attempts against us ({len(_od)}), on-floor per 40 min vs team {_team_rate:.1f}: "
                                                 + "; ".join(f"{p} {n} ({r:.1f})" for p, n, r in _rows[:5]))
                    _ev_i = "\n".join(x for x in _ev_lines if x)
                    _rs_i = " ".join(_rs)
                except Exception as _de:
                    _ktv_problems.append(f"Data-Driven (drive key detail): {_de}")
            # (12/1) matchup: their FG% on this look vs their FG% overall, and what we allow on it vs what we allow overall
            _i_all = 100 * _own["_make"].mean() if len(_own) else None
            _i_us = _ktv_tag_shots(_ktv_load("uww_pbp_events"), exclude_team="UW-Whitewater")
            _i_us = _i_us[~_i_us["team"].astype(str).str.contains("Whitewater", case=False, na=False)] if not _i_us.empty else _i_us
            _i_m = _i_us[_i_us["_mechanic"] == _top["_mechanic"]] if not _i_us.empty else _i_us
            _i_gap = ((_ktv_shr(_top["FG%"], float(_top["Attempts"]), _i_all) - _i_all) if _i_all is not None else 0.0)
            if len(_i_m) >= 8:
                _i_gap += _ktv_shr(100 * _i_m["_make"].mean(), len(_i_m), 100 * _i_us["_make"].mean()) - 100 * _i_us["_make"].mean()
                _sx_i = (f"Teams make {100 * _i_m['_make'].mean():.0f}% of their drives against us ({int(_i_m['_make'].sum())} of {len(_i_m)}), "
                         f"{'above' if _i_m['_make'].mean() >= _i_us['_make'].mean() else 'below'} our {100 * _i_us['_make'].mean():.0f}% on everything.")
                _ktv_links_at(_sx_i, [(f"({int(_i_m['_make'].sum())} of {len(_i_m)}", _i_m)], "Drives against us")
                _rs_i = _rs_i.rstrip() + " " + _sx_i
            _ktv_add("\U0001f6e1\ufe0f", _hd_i, _ev_i, _rs_i, "Data-Driven", "Defense",
                     impact=_ktv_clip(0.2 + _i_gap / 40), confidence=_top['Attempts'] / 30)
except Exception as _e:
    _ktv_problems.append(f"Data-Driven (what they go to most): {_e}")

# --- J/K. Play calls (uww_plays.csv / opponent_plays.csv, decoded by the "Play calls" cell) -------------
# J names the opponent's go-to set and what it produces; K names our most productive set with real volume.
# Both read uww_play_call_summary.csv, which excludes Rewatch/TBD clips from every ranking.
_KTV_PLAY_MIN_USES = 4


def _ktv_offense_only(df):
    """Summary rows for the side's OWN offense. CONFIRMED BUG (fixed here): "Take away their go-to set: 5 Out
    Motion -- Marvin Haslett finishes it" was MARIAN's offense: the coaches tagged 20 of Marian's possessions
    against MSOE (MSOE on defense) in the app's Film Tagging, and side == "Opponent" only says which file a clip
    came from. possession_side says who had the ball; rows from before it existed are offense."""
    if df.empty or "possession_side" not in df.columns:
        return df
    return df[df["possession_side"].astype(str) != "Defense"]


try:
    _pcs = _ktv_offense_only(_ktv_load("uww_play_call_summary"))
    if not _pcs.empty and {"side", "level", "name", "uses"}.issubset(_pcs.columns) and _ktv_short:
        _pcs = _pcs[_pcs["scouted_opponent"].astype(str) == str(_ktv_short)]
        # Rank "best set" on PPP shrunk toward the side's own average by _KTV_PLAY_SHRINK possessions, so a
        # 4-for-4 week can't outrank a set that has worked across twenty trips.
        _KTV_PLAY_SHRINK = 8
        _pcs = _pcs.assign(_ppp_adj=(pd.to_numeric(_pcs["points"], errors="coerce")
                                     + pd.to_numeric(_pcs["team_ppp"], errors="coerce") * _KTV_PLAY_SHRINK)
                           / (pd.to_numeric(_pcs["poss_with_points"], errors="coerce") + _KTV_PLAY_SHRINK))
        _calls = _pcs[(_pcs["level"] == "Play call")
                      & ~_pcs["name"].astype(str).str.contains("unspecified", na=False)
                      & (_pcs["uses"] >= _KTV_PLAY_MIN_USES)]
        # CONFIRMED CHANGE (requested 11/30: "Similar to the Play Calls card in the Offensive section, SLOB can't be in the keys to
        # victory card. These should match the offensive section."): the brief's Play Call Summary / PLAY CALLS card leave out
        # every BLOB / SLOB possession (they have their own summary), so the keys do too -- by situation (with "(ATO)" stripped)
        # and by a name that is a BLOB / SLOB / ELOB call. The busiest inbounds set is still named in their go-to key's evidence.
        _calls_all = _calls
        _oob_sit = _calls["situation"].astype(str).str.replace(r"\(ATO\)", "", regex=True).str.strip().str.upper().isin(["BLOB", "SLOB", "ELOB"])
        _oob_nm = _calls["name"].astype(str).str.strip().str.match(r"(?i)^(blob|slob|elob)\b")
        _calls = _calls[~(_oob_sit | _oob_nm)]

        _theirs = _calls[_calls["side"] == "Opponent"].sort_values(["uses", "ppp"], ascending=[False, False])
        # (12/4) their go-to / best play call by LOOK, from their own tagged possessions -- the call with its subcategory,
        # a Motion / Flow joined to its subcategory or main action, never a bare "Motion"
        def _ktv_look_table(_cl, _team_mask):
            _x = _cl[_team_mask].copy()
            if _x.empty:
                return pd.DataFrame()
            if "possession_side" in _x.columns:
                _x = _x[_x["possession_side"].astype(str) != "Defense"]
            _x = _x[~_x["decode_quality"].isin(["Needs review", "Untagged"])] if "decode_quality" in _x.columns else _x
            if "skipped" in _x.columns and _skip_drops():
                _x = _x[_x["skipped"].astype(str).str.lower() != "true"]
            _x["_pts"] = pd.to_numeric(_x["points"], errors="coerce")
            _tp = float(_x["_pts"].mean()) if _x["_pts"].notna().any() else None
            _sit = _x["play_situation"].astype(str).str.replace(r"\s*\(ATO\)$", "", regex=True).str.strip() \
                if "play_situation" in _x.columns else pd.Series("Half court", index=_x.index)
            _x = _x[_sit.str.lower() == "half court"]
            _x = _x.assign(_look=_ktv_looks(_x))
            _x = _x[_x["_look"].notna()]
            _res = _x["result"].astype(str).str.lower() if "result" in _x.columns else pd.Series("", index=_x.index)
            _x = _x.assign(_fga=_res.str.contains(r"make|miss") & ~_res.str.contains("free throw"),
                           _fgm=_res.str.contains("make") & ~_res.str.contains("free throw"),
                           _to=_res.str.contains("turnover"))
            _rows = []
            for _lk_, _g in _x.groupby("_look"):
                _pl = _g["player"].map(_ktv_txt) if "player" in _g.columns else pd.Series("", index=_g.index)
                _pl = _pl[_pl != ""].value_counts()
                _ac = _g["primary_action"].map(_ktv_txt) if "primary_action" in _g.columns else pd.Series("", index=_g.index)
                _ac = _ac[_ac != ""].value_counts()
                _npts = int(_g["_pts"].notna().sum())
                _rows.append({"name": _lk_, "uses": len(_g), "games": _g["game_code"].nunique() if "game_code" in _g.columns else 1,
                              "ppp": (_g["_pts"].mean() if _npts else None), "team_ppp": _tp,
                              "points": float(_g["_pts"].sum()), "poss_with_points": _npts,
                              "fga": int(_g["_fga"].sum()), "fgm": int(_g["_fgm"].sum()), "turnovers": int(_g["_to"].sum()),
                              "top_player": _pl.index[0] if len(_pl) else None, "top_player_uses": int(_pl.iloc[0]) if len(_pl) else 0,
                              "top_action": (_ac.index[0] if len(_ac) and _ktv_nk(_ac.index[0]) not in _ktv_nk(_lk_) else None),
                              "top_location": None, "example_titles": None, "situation": "Half court"})
            _t_ = pd.DataFrame(_rows)
            if _t_.empty:
                return _t_
            _t_ = _t_[_t_["uses"] >= _KTV_PLAY_MIN_USES]
            _t_ = _t_.assign(_ppp_adj=(_t_["points"] + _t_["team_ppp"] * _KTV_PLAY_SHRINK) / (_t_["poss_with_points"] + _KTV_PLAY_SHRINK))
            return _t_.sort_values(["uses", "ppp"], ascending=[False, False])
        try:
            _lkc = _ktv_this_season(_ktv_load("uww_play_calls"))
            if not _lkc.empty and {"offense_team", "play_call"} <= set(_lkc.columns):
                _lt = _ktv_look_table(_lkc, _lkc["offense_team"].astype(str) == str(_ktv_short))
                if not _lt.empty:
                    _theirs = _lt.assign(side="Opponent")
                _lu_ = _ktv_look_table(_lkc, _lkc["offense_team"].astype(str).str.contains("Whitewater", case=False, na=False))
                if not _lu_.empty:
                    _calls = pd.concat([_calls[_calls["side"] != "UWW"], _lu_.assign(side="UWW")], ignore_index=True)
        except Exception as _lte:
            _ktv_problems.append(f"Data-Driven (play-call looks): {_lte}")
        # "Go-to set" means half court: an inbounds set can top the count just because every game has a dozen
        # baseline out-of-bounds trips. The busiest inbounds set is named in the reasoning instead.
        _theirs_half = _theirs[_theirs["situation"].astype(str) == "Half court"]
        _theirs_oob = _calls_all[(_calls_all["side"] == "Opponent")
                                 & _calls_all["situation"].astype(str).str.match(r"^(BLOB|SLOB)")].sort_values("uses", ascending=False)
        # CONFIRMED CHANGE (coach: "too much information and not easy to read as a sentence"). The brief prints a key as
        # HEADLINE -- REASONING, so the reasoning is now ONE plain coaching sentence (what the set is, who finishes it,
        # what to take away). Every supporting number -- uses, PPP, FG, turnovers, the next set, the busiest
        # inbounds set, example tags -- moves to the EVIDENCE, which the app shows when the key is opened.
        def _ktv_set_finisher(r):
            return (r["top_player"] if isinstance(r.get("top_player"), str) and int(r.get("top_player_uses") or 0) >= 2
                    else None)

        def _ktv_set_action(r):
            a_ = r.get("top_action")
            return str(a_).strip().lower() if isinstance(a_, str) and a_.strip() else None

        if not _theirs_half.empty:
            _t = _theirs_half.iloc[0]
            _who, _act = _ktv_set_finisher(_t), _ktv_set_action(_t)
            # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
            # (12/7, the 87b "[numbers] ... printed as 0.77, 0.91" warning) "their average" is the all-film one every key uses
            _apo = _ktv_all_poss()
            _apo = _apo[_apo["offense_team"].astype(str) == str(_ktv_short)]["_pts"] if not _apo.empty and "offense_team" in _apo.columns else pd.Series(dtype=float)
            if len(_apo):
                _t = _t.copy()
                _t["team_ppp"] = float(_apo.mean())
            _lead = (f"{_t['name']} is their most-run half-court play call ({int(_t['uses'])} Poss) and scores {_t['ppp']:.2f} PPP, "
                     f"{_ktv_vs(_t['ppp'], _t['team_ppp'])}." if pd.notna(_t.get("ppp")) and pd.notna(_t.get("team_ppp"))
                     else f"{_t['name']} is their most-run half-court play call ({int(_t['uses'])} Poss).")
            # (12/1, rule A9) what the data says about the call, no instruction
            if _who and _act:
                _do = f"{_who} finishes it most, usually off the {_act}."
            elif _who:
                _do = f"{_who} finishes it most."
            elif _act:
                _do = f"It's built on the {_act}."
            else:
                _do = ""
            _tus = int(_t.get("top_player_uses") or 0)
            if _who and _tus:
                _do = _do.replace(" finishes it most", f" finishes it most ({_tus} of {int(_t['uses'])})", 1)
            _reason = f"{_lead} {_do}"
            # (12/2) every sentence of this key is about the one call: each opens its plays in Synergy
            _tcl = _ktv_call_clips(_t["name"], ours=False)
            for _sx in re.split(r"(?<=[.!?])(?<!\bSt\.)(?<!\bJr\.)(?<!\bSr\.)(?<!\bMt\.)(?<!\bvs\.)\s+", _reason.strip()):
                # CONFIRMED CHANGE (requested 12/6: "These 3 should have separate synergy edits, or only 2 separate ones on the
                # first 2 and not one on the third"). The finisher's sentence opens only HIS possessions of the call; the
                # brief drops a link that repeats an earlier bullet's plays (87 _ktv_bullet), so the PPP line has none.
                if _who and _sx.startswith(str(_who)) and "player" in _tcl.columns:
                    _ktv_link(_sx, _tcl[_tcl["player"].astype(str).str.strip() == str(_who).strip()],
                              f"{_t['name']} - {uww_surname(str(_who))} - {_ktv_nm}")
                else:
                    _ktv_link(_sx, _tcl, f"{_t['name']} - {_ktv_nm}")
            _second = _theirs_half.iloc[1] if len(_theirs_half) > 1 else None
            _ev_lines = [
                f"{int(_t['uses'])} uses in {int(_t['games'])} games"
                + (f" · {_t['ppp']:.2f} PPP vs their {_t['team_ppp']:.2f} overall" if pd.notna(_t.get("ppp")) and pd.notna(_t.get("team_ppp")) else "")
                + (f" · {int(_t['fgm'])}/{int(_t['fga'])} FG" if int(_t.get("fga") or 0) else "")
                + (f" · {int(_t['turnovers'])} TO" if int(_t.get("turnovers") or 0) else ""),
                f"Finished most by {_t['top_player']}" if _who else "",
                f"Built on: {_t['top_action']}" if _act else "",
                f"Usually run to the {_t['top_location'].lower()}" if isinstance(_t.get("top_location"), str) else "",
                f"Next most-called: {_second['name']}" if _second is not None else "",
                (f"Busiest inbounds set: {_theirs_oob.iloc[0]['name']}"
                 + (f" \u00b7 {_theirs_oob.iloc[0]['ppp']:.2f} PPP" if pd.notna(_theirs_oob.iloc[0].get('ppp')) else "")
                 if not _theirs_oob.empty else ""),
                f"Tagged as: {_t['example_titles']}" if isinstance(_t.get("example_titles"), str) else ""]
            _ev = "\n".join(x for x in _ev_lines if x)
            _ktv_add("\U0001f4cb", f"Take away their go-to play call: {_t['name']}", _ev, _reason,
                     "Data-Driven", "Defense",
                     # (12/10) its edge is how often it is run -- now full at KTV_GOTO_FULL_PG (8) a game, on the same footing as the
                     # volume weighting every other key gets (it had been full at 4 a game, which put a 4-a-game set at 90)
                     impact=_t['uses'] / _ktv_team_games(False) / float(globals().get("KTV_GOTO_FULL_PG", 8)), confidence=_t['uses'] / 20)
            # (12/10) per game over THEIR games on film -- the summary's own "games" is the games the call was tagged in (1 for Alma)
            # Their most productive set with volume, when it isn't the same one.
            if pd.notna(_t.get("ppp")) and pd.notna(_t.get("team_ppp")) and int(_t["uses"]) >= 10 and \
                    _t["ppp"] <= _t["team_ppp"] - float(globals().get("KTV_GOTO_LIVE_GAP", 0.10)):
                _live_row = _ktv_rows[-1]          # renamed below when no better call takes this key over (12/29)
            else:
                _live_row = None
            _eff = _theirs[_theirs["_ppp_adj"].notna()].sort_values("_ppp_adj", ascending=False)
            # CONFIRMED CHANGE (12/6, item 38: "Horns #1 key: 77 on 4 possessions"): "their best play call" needs
            # KTV_BEST_CALL_MIN_USES (6) uses -- their most-run call (above) keeps the 4-use floor
            _eff = _eff[_eff["uses"] >= int(globals().get("KTV_BEST_CALL_MIN_USES", 6))]
            if len(_apo):                                  # (12/10) the all-film average, as for their go-to call
                _eff = _eff.assign(team_ppp=float(_apo.mean()))
            if not _eff.empty and _eff.iloc[0]["name"] != _t["name"] and pd.notna(_eff.iloc[0].get("team_ppp")) \
                    and _eff.iloc[0]["ppp"] >= _eff.iloc[0]["team_ppp"] + 0.15:
                _e = _eff.iloc[0]
                _ew = _ktv_set_finisher(_e)
                _ktv_add("\U0001f4cb", f"Know their best play call: {_e['name']}",
                         f"{_e['ppp']:.2f} PPP on {int(_e['uses'])} uses vs {_e['team_ppp']:.2f} overall"
                         + (f"\nFinished most by {_e['top_player']}" if _ew else ""),
                         # CONFIRMED CHANGE (requested 12/10: "Yes" -- Defense / Offense keys weighed by how often they happen)
                         _ktv_links_at(f"{_e['name']} is their most productive play call: {_e['ppp']:.2f} PPP ({int(_e['uses'])} Poss), "
                                       f"{_ktv_vs(_e['ppp'], _e['team_ppp'])}.",
                                       [(f"({int(_e['uses'])} Poss", _ktv_call_clips(_e["name"], ours=False))], f"{_e['name']} - {_ktv_nm}")
                         + (" " + _ktv_link(f"{uww_surname(str(_ew))} finishes it most"
                                            + (f" ({int(_e.get('top_player_uses') or 0)} of {int(_e['uses'])})" if int(_e.get('top_player_uses') or 0) else "") + ".", (lambda c_: c_[c_["player"].astype(str).str.strip() == str(_ew).strip()]
                                                                             if "player" in c_.columns else c_)(_ktv_call_clips(_e["name"], ours=False)),
                                            f"{_e['name']} - {uww_surname(str(_ew))} - {_ktv_nm}") if _ew else ""),
                         "Data-Driven", "Defense",
                         impact=(_e['ppp'] - _e['team_ppp']) / 0.5, confidence=_e['uses'] / 20)
                # CONFIRMED CHANGE (requested 12/10: "combine 'Take away their go-to play call:' and 'Know their best play call' keys so
                # that they are a higher value"). With both built they are ONE key: "Take away their go-to play calls: Set #1 and Set
                # #2", both calls' sentences, and an edge of how often the two are run together (per game, full at
                # KTV_GOTO_FULL_PG) plus a quarter of the better call's PPP edge. KTV_MERGE_SET_KEYS = False keeps them apart.
                if globals().get("KTV_MERGE_SET_KEYS", True):
                    _k2 = _ktv_rows[-1]
                    _k1 = next((r_ for r_ in reversed(_ktv_rows[:-1]) if str(r_.get("headline")).startswith("Take away their go-to play call:")), None)
                    if _k1 is not None and str(_k2.get("headline")).startswith("Know their best play call:"):
                        _ktv_rows.pop()
                        # CONFIRMED BUG (fixed 12/29, the UW-River Falls brief: "Take away their go-to play calls: DHO and Snap" --
                        # DHO scores 0.61 PPP). A go-to call KTV_GOTO_LIVE_GAP (0.10)+ under their average is one to live with:
                        # the key is about the call that scores, sized by that call alone.
                        _live = pd.notna(_t.get("ppp")) and pd.notna(_t.get("team_ppp")) and \
                            _t["ppp"] <= _t["team_ppp"] - float(globals().get("KTV_GOTO_LIVE_GAP", 0.10))
                        if _live:
                            _k1["headline"] = f"Take away their best play call: {_e['name']} -- live with {_t['name']}"
                            _k1["reasoning"] = (str(_k2.get("reasoning") or "").strip() + " " + str(_k1.get("reasoning") or "").strip()).strip()
                            _k1["evidence"] = (f"Best play call: {_e['name']}, " + str(_k2.get("evidence") or "").strip() + "\n"
                                               + f"Most-run play call: {_t['name']}, " + str(_k1.get("evidence") or "").strip()).strip()
                            _k1["impact"], _k1["confidence"] = _k2.get("impact"), _k2.get("confidence")
                        else:
                            _k1["headline"] = f"Take away their go-to play calls: {_t['name']} and {_e['name']}"
                            _k1["reasoning"] = (str(_k1.get("reasoning") or "").strip() + " " + str(_k2.get("reasoning") or "").strip()).strip()
                            _k1["evidence"] = (str(_k1.get("evidence") or "").strip() + f"\nBest play call: {_e['name']}, " + str(_k2.get("evidence") or "").strip()).strip()
                            _edg = max(0.0, min(1.0, max((_t['ppp'] - _t['team_ppp']) / 0.5 if pd.notna(_t.get('ppp')) else 0.0,
                                                         (_e['ppp'] - _e['team_ppp']) / 0.5)))
                            _k1["impact"] = _ktv_clip((int(_t['uses']) + int(_e['uses'])) / _ktv_team_games(False)
                                                      / float(globals().get("KTV_GOTO_FULL_PG", 8)) + 0.25 * _edg)
                            _k1["confidence"] = _ktv_clip((int(_t['uses']) + int(_e['uses'])) / 20)

            if _live_row is not None and str(_live_row["headline"]).startswith("Take away their go-to play call:"):
                _live_row["headline"] = f"Live with their go-to play call: {_t['name']}"
                _live_row["impact"] = _ktv_clip(0.5 * float(_live_row.get("impact") or 0))

        _ours = _calls[(_calls["side"] == "UWW") & _calls["_ppp_adj"].notna()].sort_values(["_ppp_adj", "uses"], ascending=False)
        _ours = _ours[pd.to_numeric(_ours["uses"], errors="coerce") >= int(globals().get("KTV_OUR_CALL_MIN_USES", 8))]   # (12/12)
        if not _ours.empty and pd.notna(_ours.iloc[0].get("team_ppp")) and _ours.iloc[0]["_ppp_adj"] > _ours.iloc[0]["team_ppp"]:
            _o = _ours.iloc[0].copy()
            # (12/7) "our average" is the all-film one every key uses, not the play-call summary's own
            _apu7 = _ktv_all_poss()
            _apu7 = _apu7[_apu7["offense_team"].astype(str).str.contains("Whitewater", case=False, na=False)]["_pts"] \
                if not _apu7.empty and "offense_team" in _apu7.columns else pd.Series(dtype=float)
            if len(_apu7):
                _o["team_ppp"] = float(_apu7.mean())
            _ow = _ktv_set_finisher(_o)
            # CONFIRMED CHANGE (requested 11/30): "it should have additional information about why this play call will work
            # specifically against <opponent> (they run man or zone, they defend ball screens a certain way that has worked on this
            # play...)" and "note everything if you think the sample size is small". Real tagged data only: the opponent's base
            # defense from uww_opp_defense (is_sample rows are template text and are skipped), how THIS play call has done against
            # that defense in our own clips, and their ball-screen coverage when one is tagged for them. Every number says how many
            # possessions it rests on, and anything under _SMALL possessions is labelled a small sample.
            _SMALL = 15
            _why, _why_ev = [], []
            _vs_pick, _vs_def, _vs_bname = None, None, None
            _al_bd = pd.DataFrame(columns=["play_call"])
            try:
                _od = _ktv_load("uww_opp_defense")
                if not _od.empty and "is_sample" in _od.columns:
                    _od = _od[(_od["opponent"].astype(str) == str(_ktv_short)) & (~_od["is_sample"].astype(str).str.lower().isin(["true", "1"]))]
                _base = str(_od[_od["item"].astype(str).str.contains("Base", case=False)]["what_they_do"].iloc[0]) if (
                    not _od.empty and _od["item"].astype(str).str.contains("Base", case=False).any()) else ""
                _cl = _ktv_this_season(_ktv_load("uww_play_calls"))      # (12/2) rule C1
                _nk = lambda x: re.sub(r"[^a-z0-9]+", "", re.sub(r"\([^)]*\)", " ", str(x).lower()))
                _mine = _ktv_call_clips(_o["name"], ours=True)       # (12/4) a call or a look
                _kind = lambda v: ("zone" if "zone" in str(v).lower() else ("man" if "man" in str(v).lower() else None))
                if len(_mine) and "defense_faced" in _mine.columns:
                    _mine = _mine.assign(_dk=_mine["defense_faced"].map(_kind), _pts=pd.to_numeric(_mine["points"], errors="coerce"))
                else:
                    _mine = pd.DataFrame(columns=["_dk", "_pts"])
                _pp = lambda d: (d["_pts"].mean(), int(d["_pts"].notna().sum()))
                _nm = lambda n: f"{n} Poss"                    # (12/7) the newer keys' "(6 Poss)"
                _smallnote = lambda n: f" (small sample: {_nm(n)})" if n < _SMALL else f" ({_nm(n)})"
                _bm = re.search(r"(\d+)% of the time", _base) or re.search(r"(\d+)% of (\d+) tagged", _base)
                _bname = (re.match(r"\s*\d+% of the time,\s*([^;(]+?)\s*(?:\(|;|$)", _base).group(1) if re.match(r"\s*\d+% of the time,", _base) else _base.split(" on ")[0].strip())
                if _base:
                    # CONFIRMED CHANGE (requested 12/1): "83% of the time, Olivet plays 2-3 Zone."
                    _why.append(_ktv_base_def_sentence() or f"{_ktv_nm} mostly plays {_bname}")   # (12/2) one wording (D6)
                    _why_ev.append(f"Their base defense: {_base}")
                _bd = _kind(_base)
                for _k, _lab in (("zone", "zone"), ("man", "man-to-man")):
                    _d = _mine[_mine["_dk"] == _k]
                    if len(_d) and _d["_pts"].notna().any():
                        _m, _n = _pp(_d)
                        _why_ev.append(f"{_o['name']} vs {_lab}: {_m:.2f} PPP{_smallnote(_n)}")
                        if _k == _bd:
                            _why.append(_ktv_link(f"{_o['name']} has scored {_m:.2f} PPP against {_lab} ({_nm(_n)})", _d,
                                                  f"{_o['name']} vs {_lab}"))
                if _bd and not (_mine["_dk"] == _bd).any():
                    _why.append(f"we have no tagged {_o['name']} possessions against {_bd} yet")
                # CONFIRMED CHANGE (requested 12/1: "Another bullet point would be what has been successful for us against the
                # 2-3 zone since that's what they play."): what we have scored, by play call, against their base defense. Inbounds
                # sets are left out (same rule as the key itself); no "small sample" wording in the sentence (requested).
                if _bd:
                    _al = _cl[(_cl["side"].astype(str) == "UWW") & (_cl["possession_side"].astype(str) != "Defense")]
                    if "defense_faced" in _al.columns:
                        _al = _al.assign(_dk=_al["defense_faced"].map(_kind), _pts=pd.to_numeric(_al["points"], errors="coerce"))
                        # (12/6, item 22) the "we have scored" figure is EVERY possession against that defense -- the same
                        # number as the brief's "against Man" card; the best-with list below is still by half-court look
                        _al_tot = _al[(_al["_dk"] == _bd) & uww_is_possession(_al)]
                        _al = _al[(_al["_dk"] == _bd) & _al["_pts"].notna()
                                  & ~_al["play_call"].astype(str).str.strip().str.lower().str.match(r"^(blob|slob|elob)\b")
                                  & ~_al["play_situation"].astype(str).str.upper().str.contains(r"BLOB|SLOB|ELOB")]
                        _al = _al.assign(play_call=_ktv_looks(_al))           # (12/4) by look, never a bare Motion
                        _al = _al[_al["play_call"].notna()]
                        _al_bd = _al
                        if len(_al):
                            _g = _al.groupby("play_call")["_pts"].agg(["mean", "count"]).reset_index()
                            # (12/6, item 38: "Motion - RHINO: 2.19 on 2 possessions") a call is named only with _KTV_WITHIN_MIN (3)+
                            _g2 = _g[_g["count"] >= _KTV_WITHIN_MIN]
                            _g2 = _g2.sort_values(["mean", "count"], ascending=False).head(3)
                            _g2 = _g2[_g2["play_call"].astype(str) != str(_o["name"])]       # (12/7) the key's own call is said already
                            _bits = _ktv_and([f"{r['play_call']} ({r['mean']:.2f} PPP, {int(r['count'])} Poss)" for _, r in _g2.iterrows()])
                            _why.append(f"against {_bd} we score {(_al_tot if len(_al_tot) else _al)['_pts'].mean():.2f} PPP"
                                        + (f"; our other best: {_bits}" if _bits else ""))
                            if _bits:
                                _ktv_links_at(f"our other best: {_bits}", [(f"{r['play_call']} ({r['mean']:.2f} PPP, {int(r['count'])} Poss",
                                                                      _al[_al["play_call"] == r["play_call"]]) for _, r in _g2.iterrows()],
                                              f"Against {_bd}")
                            # CONFIRMED CHANGE (12/1, review of the Olivet brief): when our best call has never been run against
                            # the defense they play, the key leads with the call that HAS worked against it.
                            if not (_mine["_dk"] == _bd).any() and len(_g2) and float(_g2.iloc[0]["mean"]) > float(_o["team_ppp"]):
                                _vs_pick, _vs_def, _vs_bname = _g2.iloc[0], _bd, _bname
                            _why_ev.append(f"Our {_bd} possessions this season: {_nm(len(_al))}, {_al['_pts'].mean():.2f} PPP; " + _bits)
                _scv = _ktv_load("uww_ball_screen_coverage")
                _scv = _scv[(_scv["opponent"].astype(str) == str(_ktv_short)) & (~_scv["is_sample"].astype(str).str.lower().isin(["true", "1"]))] if not _scv.empty else _scv
                if _scv.empty:
                    _why_ev.append("No ball-screen coverage is tagged for them yet, so how they guard it is unknown")
                else:
                    _top = _scv.sort_values("freq_pct", ascending=False).iloc[0]
                    _why.append(f"their main ball-screen coverage is {str(_top['coverage']).lower()} ({_top['freq_pct']}% of them)")
            except Exception as _we:
                _ktv_problems.append(f"Data-Driven (best play call, why): {_we}")
            _smalluses = int(_o["uses"]) < _SMALL
            if _vs_pick is not None:
                _bds = _ktv_base_def_sentence()
                _ktv_add("\U0001f4cb", f"Attack the {_vs_bname or _vs_def} with {_vs_pick['play_call']}",
                         f"{_vs_pick['play_call']} vs {_vs_def}: {_vs_pick['mean']:.2f} PPP ({int(_vs_pick['count'])} Poss)"
                         + "".join("\n" + x for x in _why_ev)
                         + f"\nOur best call overall: {_o['name']} {_o['ppp']:.2f} PPP ({int(_o['uses'])} Poss), not yet run against {_vs_def}",
                         (_bds + ". " if _bds else "")
                         # (12/2: "These should be 2 different bullet points") one fact per sentence, each opening its plays
                         + _ktv_link(f"{_vs_pick['play_call']} has scored {_vs_pick['mean']:.2f} PPP against {_vs_def}.",
                                     _al_bd[_al_bd["play_call"].astype(str) == str(_vs_pick["play_call"])],
                                     f"{_vs_pick['play_call']} vs {_vs_def}")
                         + " " + _ktv_link(f"{_o['name']}, our best call overall, hasn't been run against it yet.",
                                           _ktv_call_clips(_o["name"], ours=True), f"{_o['name']} - UW-Whitewater")
                         # (12/2) the actions / finishers that score best against that defense
                         + "".join(" " + _x + "." for _x in _ktv_best_within(
                             _ktv_our_clips()[_ktv_our_clips()["defense_faced"].map(_kind) == _vs_def]
                             if "defense_faced" in _ktv_our_clips().columns else None, f"against {_vs_def}")
                             if not _x.lower().startswith(str(_vs_pick["play_call"]).lower() + " ")),   # (12/2) said already
                         "Data-Driven", "Offense",
                         impact=(_o['_ppp_adj'] - _o['team_ppp']) / 0.5, confidence=_o['uses'] / 20)
            else:
              # CONFIRMED CHANGE (requested 12/23: "Go through the UWW Offensive Cards and make sure that all of these show up in
              # Keys to Victory"). The key ranks LOOKS ("Motion - Zoom"); the brief's Play calls / What we're good at cards rank
              # named sets ("Hawkeye 1.40 PPP (10 Poss)"). When the best named set is another one, the key says so too.
              try:
                  _pcs = _ktv_load("uww_play_call_summary")
                  _pcs = _pcs[(_pcs["side"].astype(str) == "UWW") & (_pcs["level"].astype(str) == "Play call")
                              & (_pcs.get("possession_side", pd.Series("Offense", index=_pcs.index)).astype(str) != "Defense")]
                  _pcs = _pcs[(pd.to_numeric(_pcs["uses"], errors="coerce") >= int(globals().get("KTV_BEST_SET_MIN", 8)))
                              & ~_pcs["name"].astype(str).str.contains(r"(?i)\b(motion|flow|blob|slob|elob|transition|none)\b")]
                  if len(_pcs):
                      _bs_ = _pcs.assign(_p=pd.to_numeric(_pcs["ppp"], errors="coerce")).sort_values("_p", ascending=False).iloc[0]
                      if (float(_bs_["_p"]) > float(_o["team_ppp"]) and str(_bs_["name"]).lower() not in str(_o["name"]).lower()
                              and not re.search(r"\b" + re.escape(str(_bs_["name"])) + r"\b", " ".join(_why), re.I)):
                          _why.append(_ktv_links_at(f"our best named set is {_bs_['name']} ({float(_bs_['_p']):.2f} PPP, "
                                                    f"{int(_bs_['uses'])} Poss)",
                                                    [(f"({float(_bs_['_p']):.2f} PPP, {int(_bs_['uses'])} Poss",
                                                      _ktv_call_clips(str(_bs_["name"]), ours=True))], str(_bs_["name"])))
              except Exception as _bse:
                  _ktv_problems.append(f"best named set: {type(_bse).__name__}: {_bse}")
              _ktv_add("\U0001f4cb", f"Go to our best play call: {_o['name']}",
                     f"{_o['ppp']:.2f} PPP on {int(_o['uses'])} uses vs our {_o['team_ppp']:.2f} overall"
                     + (f" · {int(_o['fgm'])}/{int(_o['fga'])} FG" if int(_o.get("fga") or 0) else "")
                     + (f"\nFinished most by {_o['top_player']}" if _ow else "")
                     + ("\nSmall sample: only %d uses this season" % int(_o["uses"]) if _smalluses else "")
                     + "".join("\n" + x for x in _why_ev),
                     _ktv_links_at(f"{_o['name']} is our most productive play call ({_o['ppp']:.2f} PPP, {int(_o['uses'])} Poss), "
                                   f"{_ktv_vs(_o['ppp'], _o['team_ppp'], 'our')}" + (f", with {uww_surname(str(_ow))} finishing it most" if _ow else "") + ".",
                                   [(f"({_o['ppp']:.2f} PPP, {int(_o['uses'])} Poss", _ktv_call_clips(_o["name"], ours=True))], f"{_o['name']}")
                     + " " + (" ".join(x[:1].upper() + x[1:] + "." for x in _why) if _why else ""),
                     "Data-Driven", "Offense",
                     impact=(_o['_ppp_adj'] - _o['team_ppp']) / 0.5, confidence=_o['uses'] / 20)
except Exception as _e:
    _ktv_problems.append(f"Data-Driven (play calls): {_e}")

# CONFIRMED CHANGE (requested 12/23: "Yes do all of those" -- after the UWW offense cards showed DHO 0.60 PPP (20 Poss) and BLOB
# 1.15 PPP (35 Poss) with no key behind them). Keys from OUR OWN offense cards (uww_play_call_summary, side UWW, our offense):
#   * an action we run a lot that does not work -- a primary action with KTV_OUR_WEAK_MIN (15)+ uses and KTV_OUR_WEAK_GAP (0.20)+
#     under our average: "Limit our <action>s", who runs it most, and how teams have done on it against this opponent
#   * an inbounds / after-timeout situation that does work -- BLOB / SLOB / ATO with KTV_OUR_SIT_MIN (20)+ uses and 0.20+ over
#     our average: "Lean on our <situation> sets", its most-run play call, and how this opponent defends that situation
# The numbers are the cards' own, so a key and its card never disagree.
try:
    _pcs_o = _ktv_load("uww_play_call_summary")
    if not _pcs_o.empty and {"side", "level", "name", "uses", "ppp"} <= set(_pcs_o.columns):
        _pcs_o = _pcs_o[(_pcs_o["side"].astype(str) == "UWW")
                        & (_pcs_o.get("possession_side", pd.Series("Offense", index=_pcs_o.index)).astype(str) != "Defense")]
        if "scouted_opponent" in _pcs_o.columns and _ktv_short:
            _pcs_o = _pcs_o[_pcs_o["scouted_opponent"].astype(str) == str(_ktv_short)]
        _pcs_o = _pcs_o.assign(_u=pd.to_numeric(_pcs_o["uses"], errors="coerce").fillna(0),
                               _p=pd.to_numeric(_pcs_o["ppp"], errors="coerce"),
                               _t=pd.to_numeric(_pcs_o.get("team_ppp"), errors="coerce"))
        _avg_o = float(_pcs_o["_t"].dropna().iloc[0]) if _pcs_o["_t"].notna().any() else None
        # their defense on a kind of possession, from this season's film (other teams' offense against them)
        _cl_o = _ktv_this_season(_ktv_load("uww_play_calls"))
        if not _cl_o.empty:
            _cl_o = _cl_o[uww_is_possession(_cl_o)]
            _cl_o = _cl_o[_cl_o["defense_team"].astype(str).map(lambda t: uww_same_team(t, _ktv_short))]

        def _their_d(mask_fn, what):
            try:
                if _cl_o.empty:
                    return ""
                x = _cl_o[mask_fn(_cl_o)]
                if len(x) < 5:
                    return ""
                p = float(pd.to_numeric(x["points"], errors="coerce").fillna(0).mean())
                return f" Teams score {p:.2f} PPP against {_ktv_nm} on {what} ({len(x)} Poss)."
            except Exception:
                return ""
        if _avg_o is not None:
            _say_a = {"dho": "handoffs", "handoff": "handoffs", "ball screen": "ball screens", "down screen": "down screens",
                      "flare": "flare screens", "cross screen": "cross screens", "iso": "isolations"}
            _syn_a = {"dho": r"Hand Off", "handoff": r"Hand Off", "ball screen": r"P&R", "iso": r"ISO", "down screen": r"Off Screen"}
            _wk = _pcs_o[(_pcs_o["level"].astype(str) == "Primary action")
                         & (_pcs_o["_u"] >= int(globals().get("KTV_OUR_WEAK_MIN", 15)))
                         & (_pcs_o["_p"] <= _avg_o - float(globals().get("KTV_OUR_WEAK_GAP", 0.20)))]
            for _, r in _wk.sort_values("_p").head(1).iterrows():
                _a = str(r["name"]).strip()
                _al = _say_a.get(_a.lower(), _a.lower() + ("s" if not _a.lower().endswith("s") else ""))
                _who = (f" {uww_surname(str(r['top_player']))} runs the most of them ({int(r['top_player_uses'])})."
                        if str(r.get("top_player") or "").strip() not in ("", "nan") and pd.notna(r.get("top_player_uses")) else "")
                _rx = _syn_a.get(_a.lower())
                _td = _their_d(lambda d: d["synergy_play_type"].astype(str).str.contains(_rx, regex=True, na=False), _al) if _rx else ""
                _ktv_add("\U0001f6ab", f"Limit our {_al}",
                         f"Our offense cards, this season: {_a} {r['_p']:.2f} PPP on {int(r['_u'])} uses v our {_avg_o:.2f}",
                         f"Our {_al} score {r['_p']:.2f} PPP ({int(r['_u'])} Poss), against our {_avg_o:.2f} average." + _who + _td,
                         "Data-Driven", "Offense",
                         impact=_ktv_clip((_avg_o - float(r["_p"])) / 0.6), confidence=_ktv_clip(float(r["_u"]) / 40))
            _st = _pcs_o[(_pcs_o["level"].astype(str) == "Situation")
                         & _pcs_o["name"].astype(str).str.upper().isin(["BLOB", "SLOB", "ATO"])
                         & (_pcs_o["_u"] >= int(globals().get("KTV_OUR_SIT_MIN", 20)))
                         & (_pcs_o["_p"] >= _avg_o + float(globals().get("KTV_OUR_SIT_GAP", 0.20)))]
            for _, r in _st.sort_values("_p", ascending=False).head(1).iterrows():
                _sn = str(r["name"]).upper()
                _pl = ""
                try:
                    _uo = _ktv_this_season(_ktv_load("uww_play_calls"))
                    _uo = _uo[uww_is_possession(_uo) & _uo["offense_team"].astype(str).str.contains("whitewater", case=False, na=False)
                              & _uo["play_situation"].astype(str).str.upper().str.startswith(_sn)]
                    _pc_ = _uo["play_call"].astype(str).str.strip()
                    _pc_ = _pc_[~_pc_.str.lower().isin(["", "nan", "none", "no play call"])]
                    if len(_pc_):
                        _top_ = _pc_.value_counts().index[0]
                        _tp_ = pd.to_numeric(_uo.loc[_pc_[_pc_ == _top_].index, "points"], errors="coerce").fillna(0)
                        _pl = f" Our most-run {_sn}: {_top_} ({len(_tp_)} Poss, {float(_tp_.mean()):.2f} PPP)."
                except Exception:
                    _pl = ""
                _td = _their_d(lambda d: d["play_situation"].astype(str).str.upper().str.startswith(_sn), f"{_sn} plays")
                _ktv_add("\U0001f4e5", f"Lean on our {_sn} sets",
                         f"Our offense cards, this season: {_sn} {r['_p']:.2f} PPP on {int(r['_u'])} uses v our {_avg_o:.2f}",
                         f"Our {_sn} plays score {r['_p']:.2f} PPP ({int(r['_u'])} Poss), against our {_avg_o:.2f} average." + _pl + _td,
                         "Data-Driven", "Offense",
                         impact=_ktv_clip((float(r["_p"]) - _avg_o) / 0.8), confidence=_ktv_clip(float(r["_u"]) / 40))
except Exception as _oce:
    _ktv_problems.append(f"our offense card keys: {type(_oce).__name__}: {_oce}")




_KTV_MISS_SAY = {"missed three": "missed threes", "missed layup / dunk": "missed layups and dunks",
                 "missed two-point jumper": "missed two-point jumpers"}


def _ktv_kind_pair(off_pairs, def_pairs, theirs, min_n=15):
    """CONFIRMED CHANGE (requested 12/10: "Yes, and make sure these are generalized to all scouting briefs and all similar keys to victory")
    The kind of miss where the offense gets the most of its own misses back, set beside how the other side does on that kind.
    theirs=True: off_pairs = the scouted team's misses (offensive = they got it), def_pairs = opponents' misses against US
    (offensive = they got it, so we secured the rest) -> "They get back 39% of their missed threes (N of M), and we secure 67%
    of opponents' missed threes -- our lowest". theirs=False: our misses, and the misses against them."""
    try:
        a = off_pairs[off_pairs["kind"].astype(str) != "Missed free throw"].groupby("kind")["offensive"].agg(["mean", "count", "sum"])
        a = a[a["count"] >= min_n]
        b = def_pairs[def_pairs["kind"].astype(str) != "Missed free throw"].groupby("kind")["offensive"].agg(["mean", "count"])
        b = b[b["count"] >= min_n]
        k = [i for i in a.sort_values("mean", ascending=False).index if i in b.index]
        if not k:
            return ""
        i = k[0]
        say = _KTV_MISS_SAY.get(str(i).lower(), str(i).lower() + "s")
        r, n, m = 100 * a.loc[i, "mean"], int(a.loc[i, "sum"]), int(a.loc[i, "count"])
        if theirs:
            sec = 100 - 100 * b["mean"]
            low = " -- our lowest" if sec.idxmin() == i and len(sec) > 1 else ""
            return (f"They get back {r:.0f}% of their {say} ({n} of {m}), and we secure {sec.loc[i]:.0f}% of opponents' {say}{low}.")
        return (f"We get back {r:.0f}% of our {say} ({n} of {m}), and teams get back {100 * b.loc[i, 'mean']:.0f}% of theirs against "
                f"{_ktv_nm}.")
    except Exception:
        return ""


_reb_summary_rows = []
try:
    _rpairs = rebound_pairs(_ktv_load("uww_opponent_prior_games_pbp"), _ktv_short)
    if not _rpairs.empty:
        _R = REBOUND_RULES
        _paired = _rpairs[_rpairs["offensive"].notna()].copy()
        _paired["offensive"] = _paired["offensive"].astype(bool)
        _their = _paired[_paired["is_them"]]
        _opp = _paired[~_paired["is_them"]]
        # OUR OWN baseline (requested: "is 38% a lot?" needed something to compare it to). From every
        # opponent WE'VE faced this season, not just this one -- the rate teams generally get their own
        # miss back against OUR defense, and the rate WE generally get ours back on offense. Same
        # rebound_pairs() function, run against our own play-by-play instead of the scouted opponent's, so
        # it can never disagree with how "their" rate above was computed.
        _our_oreb_base = _our_dreb_allowed_base = None
        _our_pairs = None
        try:
            _our_pairs = rebound_pairs(_ktv_load("uww_pbp_events"), "UW-Whitewater",
                                       extra=("uww_lineup", "play_call", "player"))
            if not _our_pairs.empty:
                _our_paired = _our_pairs[_our_pairs["offensive"].notna()].copy()
                _our_paired["offensive"] = _our_paired["offensive"].astype(bool)
                _our_off = _our_paired[_our_paired["is_them"]]        # our own misses
                _our_def = _our_paired[~_our_paired["is_them"]]       # opponents' misses against us
                if len(_our_off) >= _R["min_paired"]:
                    _our_oreb_base = 100 * _our_off["offensive"].mean()
                if len(_our_def) >= _R["min_paired"]:
                    _our_dreb_allowed_base = 100 * _our_def["offensive"].mean()
        except Exception:
            pass  # baseline is a nice-to-have; the rest of this key still stands without it
        # Extra safety net alongside the reb_player==reb_team null-out in rebound_pairs() above: that catches
        # a team rebound when the two fields agree, but some exports set reb_team to a generic "TEAM" while
        # still putting the opponent's own display name in reb_player, so the two never match each other.
        # Excluding the opponent's own short name here directly closes that gap, so a team board can never
        # outrank an actual player in the crasher list or the Rebounding key.
        _team_name_variants = {"TEAM", "", "NAN", str(_ktv_short).strip().upper()}
        # CONFIRMED BUG (fixed): the play-by-play credits team rebounds to the school as "Wis.-Stevens Point" while
        # the short name is "UW-Stevens Point", so the TEAM topped the crasher list and the key said "put a body on
        # Wis.-Stevens Point". Any spelling of the school (UW- / Wis. / Wisconsin prefixes ignored) is not a player.
        _core = lambda x: re.sub(r"^(uw|wis|wisc|wisconsin)", "", re.sub(r"[^a-z]", "", str(x).lower()))
        _team_core = _core(_ktv_short)
        _crashers = (_their[_their["offensive"]]["reb_player"].dropna().astype(str)
                     .loc[lambda s: ~s.str.strip().str.upper().isin(_team_name_variants)]
                     .loc[lambda s: ~s.map(lambda n: bool(_team_core) and _team_core in _core(n))]
                     .value_counts())
        _oreb_n = int(_their["offensive"].sum())
        # (12/6, item 26) the TEAM rates in these keys are the box-score ORB% -- the number in the four factors and the Team
        # Comparison -- so the brief says one number; the paired misses still name who gets them and split them by kind
        _bx = _ktv_box_orb()
        if _bx.get("our_allowed") is not None:
            _our_dreb_allowed_base = _bx["our_allowed"]
        if _bx.get("our_orb") is not None:
            _our_oreb_base = _bx["our_orb"]
        if len(_their):
            _oreb_pct = _bx["their_orb"] if _bx.get("their_orb") is not None else 100 * _oreb_n / len(_their)
            _reb_summary_rows.append({"metric": "their_oreb_pct", "value": round(_oreb_pct, 1),
                                      "paired": len(_their), "player": None, "count": _oreb_n})
            if _our_dreb_allowed_base is not None:
                _reb_summary_rows.append({"metric": "our_dreb_allowed_base", "value": round(_our_dreb_allowed_base, 1),
                                          "paired": len(_our_def), "player": None, "count": None})
            for _pl, _c in _crashers.head(3).items():
                _reb_summary_rows.append({"metric": "their_oreb_player", "value": round(100 * _c / _oreb_n, 1)
                                          if _oreb_n else None, "paired": len(_their), "player": _pl,
                                          "count": int(_c)})
            _box_gap = (_oreb_pct - _our_dreb_allowed_base) if _our_dreb_allowed_base is not None else None
            # (12/10) also when they crash KTV_REB_GAP (4)+ points more than teams usually do against us -- Alma's 33% against our
            # 27% had no key because the bar was a fixed 35%
            if len(_their) >= _R["min_paired"] and (_oreb_pct >= _R["crash_rate"] or
                                                    (_box_gap is not None and _box_gap >= float(globals().get("KTV_REB_GAP", 4)))):
                _who = ", ".join(str(p) for p in _crashers.head(2).index)
                _vs_us = (f" -- we usually allow {_our_dreb_allowed_base:.0f}%, so this is "
                          f"{'well above' if _oreb_pct - _our_dreb_allowed_base >= 8 else 'above'} our norm"
                          if _our_dreb_allowed_base is not None else "")
                # CONFIRMED CHANGE (requested 12/10: "Yes, and make sure these are generalized to all scouting briefs and all similar keys to victory")
                # the man who gets a quarter or more of their offensive rebounds is named in the headline; the reasoning is
                # their rate against what teams get on us, then the kind of miss where the two meet (no lineup / rebounder lists)
                _c0 = (uww_surname(str(_crashers.index[0])) if len(_crashers) and _oreb_n and _crashers.iloc[0] / _oreb_n >= 0.25 else None)
                _orb_rows = None
                try:
                    _apb = _ktv_all_poss()
                    if len(_crashers) and not _apb.empty and {"offense_team", "player", "synergy_string"} <= set(_apb.columns):
                        _orb_rows = _apb[(_apb["offense_team"].astype(str) == str(_ktv_short))
                                         & (_apb["player"].astype(str).str.strip() == str(_crashers.index[0]).strip())
                                         & _apb["synergy_string"].astype(str).str.contains(r"Offensive Rebound|Put ?back", case=False, na=False)]
                except Exception:
                    _orb_rows = None
                _s_box = (f"{_ktv_nm} get back {_oreb_pct:.0f}% of their own misses, "
                          + (f"{'well ' if _box_gap >= 8 else ''}{'above' if _box_gap >= 0 else 'below'} the {_our_dreb_allowed_base:.0f}% teams "
                             f"get against us" if _box_gap is not None else "")
                          + (f", and {uww_surname(str(_crashers.index[0]))} gets the most ({int(_crashers.iloc[0])} of {_oreb_n})" if len(_crashers) else "")
                          + ".")
                if _orb_rows is not None and len(_orb_rows) and len(_crashers):
                    _ktv_links_at(_s_box, [(f"({int(_crashers.iloc[0])} of {_oreb_n}", _orb_rows)], f"{_ktv_nm} offensive rebounds")
                _kp = _ktv_kind_pair(_their, _our_def, True) if _our_pairs is not None and not _our_pairs.empty else ""
                _ktv_add("", f"Box out {_c0} on every shot" if _c0 else "Finish every defensive possession with a box-out",
                         f"They grab {_oreb_pct:.0f}% of their own misses{_vs_us}" + (f"; most by {_who}." if _who else "."),
                         # (12/1, rule A9) data only: their rate and crashers, then how WE have done on the defensive glass
                         # CONFIRMED CHANGE (requested 12/10: "Yes" -- Defense / Offense keys weighed by how often they happen)
                         _s_box + (" " + _kp if _kp else ""),
                         "Data-Driven", "Defense",
                         # (12/1) edge = how much more they crash than the teams we usually face
                         impact=(_ktv_clip(_box_gap / 20) if _box_gap is not None else 0.4 + (_oreb_pct - _R['crash_rate']) / 15),
                         confidence=len(_their) / 150)
        if len(_opp):
            _dreb_pct = (100 - _bx["their_allowed"]) if _bx.get("their_allowed") is not None else 100 * (~_opp["offensive"]).sum() / len(_opp)
            _reb_summary_rows.append({"metric": "their_dreb_pct", "value": round(_dreb_pct, 1),
                                      "paired": len(_opp), "player": None, "count": int((~_opp["offensive"]).sum())})
            if _our_oreb_base is not None:
                _reb_summary_rows.append({"metric": "our_oreb_base", "value": round(_our_oreb_base, 1),
                                          "paired": len(_our_off), "player": None, "count": None})
            _crash_gap = ((100 - _dreb_pct) - _our_oreb_base) if _our_oreb_base is not None else None
            if len(_opp) >= _R["min_paired"] and _dreb_pct <= _R["soft_rate"]:
                _vs_us2 = (f" -- we usually get {_our_oreb_base:.0f}% ourselves, so this is a real opening"
                          if _our_oreb_base is not None and (100 - _dreb_pct) - _our_oreb_base >= 8 else "")
                _ktv_add("", "Crash the offensive glass",
                         f"Opponents rebound {100 - _dreb_pct:.0f}% of their own misses against them{_vs_us2}.",
                         # (12/1, rule A9: "stop putting in things like this second bullet point") data only: their rate,
                         # then how WE have done on the offensive glass -- overall, by shot, by five, by play call, by player
                         # CONFIRMED CHANGE (requested 12/10: "Yes, and make sure these are generalized to all scouting briefs and all similar keys to victory")
                         (f"Teams get back {100 - _dreb_pct:.0f}% of their misses against {_ktv_nm}, and we get back "
                          f"{_our_oreb_base:.0f}% of ours" + (" -- about the same" if abs(_crash_gap) < _KTV_MATCHUP_GAP else "") + "."
                          if _crash_gap is not None else f"They secure only {_dreb_pct:.0f}% of defensive boards.")
                         + ((" " + _ktv_kind_pair(_our_off, _opp, False)) if _our_pairs is not None and not _our_pairs.empty
                            and _ktv_kind_pair(_our_off, _opp, False) else ""),
                         "Data-Driven", "Offense",
                         # (12/1, requested: "I would expect Crash the Offensive Glass to be much lower") edge = how much
                         # more they give up than we normally get; 37% against our 36% is about none
                         impact=(_ktv_clip(_crash_gap / 20) if _crash_gap is not None else 0.4 + (_R['soft_rate'] - _dreb_pct) / 15),
                         confidence=len(_opp) / 150)
except Exception as _e:
    _ktv_problems.append(f"Data-Driven (rebounding): {_e}")

# ========================================================================================================
# --- L. Matchup keys (requested 12/1: "Build all 7 of these keys and any additional ones that could show up higher
# after tagging more film or for another opponent. I will work on grouping these after there are lot of them built
# out.") Every one follows rules A9 / A10: the headline is the instruction, the reasoning is only numbers -- theirs
# next to ours -- and the impact is the size of the matchup gap (their number vs their normal, plus ours vs ours).
# A key is only written when BOTH sides point the same way and each side has its sample floor; anything thinner
# simply isn't built. All of them work for any opponent; which ones appear depends on that opponent's data.
# ========================================================================================================
_KTV_MU_MIN_CLIPS = 5        # tagged possessions on each side before a situation (ATO, BLOB, clock...) is compared
_KTV_MU_MIN_GAMES = 2        # box-score games on each side
# (12/1) A team gets only a few after-timeout or inbounds possessions a game, so 10 of them is a full sample for a situation,
# not a third of one: situation keys reach full confidence at this many possessions (other keys at 30).
_KTV_MU_SITUATION_FULL = 10
# CONFIRMED CHANGE (requested 12/2: "the delta between 0.43 PPP Allowed in late shot clock situations and the .71 PPP Allowed
# Overall is still a very big deal. But it should be more related to how good they are at locking down the opponents when the
# opponent uses the full shot clock"). When their own gap is at least this big (points: PPP x 50, so 0.20 PPP), the key is
# about THEM even if our number points the other way: it is written on their number alone, and our side is shown as how
# often we end up in that spot -- never as a sentence that argues against the headline (rule A15).
_KTV_MU_THEIR_STRONG = float(globals().get("KTV_MU_THEIR_STRONG", 10.0))


_KTV_PPP_ROWS = {}     # ("1.60", 10) -> the possessions behind "1.60 PPP (10 Poss)"; False when two sets share the label


def _ktv_link_ppp(text, title=""):
    """CONFIRMED CHANGE (requested 12/2: "These should also allow for opening them up in Synergy" -- "Olivet scores 1.60 PPP
    (10 Poss) after timeouts"). Every sentence of a film matchup key that quotes "X.XX PPP (N Poss)" registers the
    possessions behind that number, so the brief's play icon opens exactly them. A label two different sets share is
    left unlinked rather than guessed."""
    for _snt in re.split(r"(?<=[.!?])(?<!\bSt\.)(?<!\bJr\.)(?<!\bSr\.)(?<!\bMt\.)(?<!\bvs\.)\s+(?=[A-Z0-9])", str(text or "")):
        m = re.search(r"(\d+\.\d{2}) PPP \((\d+) Poss\)", _snt)
        if m:
            d = _KTV_PPP_ROWS.get((m.group(1), int(m.group(2))))
            if isinstance(d, pd.DataFrame):
                _ktv_link(_snt, d, title or _snt)


def _ktv_def_key(fam, premise, items, us_off):
    """(12/5) "Against their man-to-man: run Twins Right, get Grunewald shots" -- their base defense and what of ours beats it
    (the _ktv_best_within sentences against that defense). A play call is "run X", an action "use the X", a player "get X shots"."""
    lab = {"zone": "zone", "man": "man-to-man"}.get(fam, fam)
    try:
        _sur = {uww_surname(str(p)).lower() for p in us_off.get("player", pd.Series(dtype=object)).dropna().astype(str)}
    except Exception:
        _sur = set()
    verbs, best, n_ = [], 0.0, 0
    for t in items:
        mm = re.match(r"(.+?) scores ([\d.]+) PPP more", t)
        if not mm:
            continue
        nm, best = mm.group(1).strip(), max(best, float(mm.group(2)))
        if nm.lower().startswith("the "):
            verbs.append(f"use {nm[0].lower() + nm[1:]}")
        elif nm.lower() in _sur:
            verbs.append(f"get {nm} shots")
        else:
            verbs.append(f"run {nm}")
    if not verbs:
        return
    try:
        n_ = int(us_off["defense_faced"].astype(str).str.contains(fam, case=False, na=False).sum())
    except Exception:
        n_ = 0
    # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
    _rs = premise
    _no_edge = False
    try:
        _sl = us_off[us_off["defense_faced"].astype(str).str.contains(fam, case=False, na=False)]
        if len(_sl) and "_pts" in _sl.columns:
            _v, _v0 = float(_sl["_pts"].mean()), float(us_off["_pts"].mean())
            _s = f"Against {lab} we score {_v:.2f} PPP ({len(_sl)} Poss), {_ktv_vs(_v, _v0, 'our')}."
            # CONFIRMED CHANGE (12/23, the St. Norbert review: "Against their man-to-man: run Motion - Zoom" ranked 83, 2nd of 36,
            # on "we score 0.87 against man-to-man, below our 0.88 average" -- a team that plays man 100% of the time makes this
            # key our best plays, full stop). When we are not better against that defense, the key's impact is halved.
            _no_edge = _v <= _v0 + 0.03
            _ktv_links_at(_s, [(f"({len(_sl)} Poss", _sl)], f"Us against {lab}")
            _bli = _ktv_best_list(_sl, min_n=_KTV_WITHIN_MIN, top=4)
            _bl = _ktv_best_line("Our best against it", _bli, f"Against {lab}")
            _rs = premise + _s + (" " + _bl if _bl else "")
            if _bli:              # the headline names what the reasoning lists
                _sur2 = _sur | {uww_surname(str(p)).lower() for p in us_off.get("player", pd.Series(dtype=object)).dropna().astype(str)}
                verbs = [(f"use {n_}" if n_.lower().startswith("the ") else (f"get {n_} shots" if n_.lower() in _sur2 else f"run {n_}"))
                         for n_, _p, _k, _r in _bli]
        else:
            _rs = premise + "".join(x + ". " for x in items)
    except Exception:
        _rs = premise + "".join(x + ". " for x in items)
    # the headline: the best play (or action) and the best player against it, when there is one of each
    _pl = [v for v in verbs if v.startswith(("run ", "use "))]
    _pp = [v for v in verbs if v.startswith("get ")]
    _hv = (_pl[:1] + _pp[:1]) if (_pl and _pp) else verbs[:2]
    if len(_hv) == 2 and _hv[0].split(" ")[0] == _hv[1].split(" ")[0] == "run":     # (12/7) "run A and B", not "run A, run B"
        _hv = [f"{_hv[0]} and {_hv[1][4:]}"]
    _ktv_add("\U0001f9ee", f"Against their {lab}: " + ", ".join(_hv), f"Our tagged possessions against {lab}: {n_}",
             _rs.strip(), "Data-Driven", "Offense", impact=_ktv_clip((0.15 + best / 2.0) * (0.5 if _no_edge else 1.0)),
             confidence=_ktv_clip(n_ / 60.0))


def _ktv_mu_add(headline, reasoning, evidence, category, them_gap, us_gap, n, scale=40.0, full_n=30.0, alone=None, n_them=None, links=True):
    """One matchup key. them_gap / us_gap in points (FG% points, or PPP x 50). Both sides must favour the key.
    CONFIRMED CHANGE (requested 12/2: "The top 2 bullet points are in conflict" -- "Get a shot up before late in the shot
    clock" with "Olivet allows 0.43 PPP late ... against 0.71 overall" and "We score 0.85 PPP late ... against 0.77
    overall"). Our side used to be allowed to point slightly the other way (it only lowered the score); now a key whose
    two sides disagree is not written at all. Our side below its own floor is passed as 0 and does not block it."""
    # CONFIRMED CHANGE (requested 12/12: "I like all of those changes" -- the Cal Lutheran Intangibles review)
    # their side must clear KTV_MU_MIN_THEM_GAP (1.0 point, i.e. 0.02 PPP x 50) -- Cal Lutheran's 0.79 early against a 0.79
    # average had built "Keep them out of early offense" on our side alone
    if them_gap is None or us_gap is None or them_gap < float(globals().get("KTV_MU_MIN_THEM_GAP", 1.0)):
        return
    if us_gap < 0:
        # (12/2) their number alone is big enough to stand on: the key is about them, built from `alone`
        if alone and them_gap >= _KTV_MU_THEIR_STRONG:
            reasoning, us_gap = alone, 0.0
            evidence = str(evidence) + "\nOur own number points the other way, so this key rests on theirs alone"
            n = n_them if n_them is not None else n
        else:
            print(f"  (key not built -- the two sides disagree: {headline})", flush=True)
            return
    if links:                    # (12/7) keys in the newer wording register their own arrows (_ktv_links_at)
        _ktv_link_ppp(reasoning, headline)
    _ktv_add("\U0001f9ee", headline, evidence, reasoning, "Data-Driven", category,
             impact=_ktv_clip(0.15 + (them_gap + us_gap) / scale), confidence=_ktv_clip(n / float(full_n)))


try:
    # ---- tagged clips, this season only (play_calls keeps every season) ----
    _mc = _ktv_pool_plus(_ktv_this_season(_ktv_load("uww_play_calls")))      # (12/2) also drops exhibition film; (12/17) + Synergy-only games
    if not _mc.empty:
        _mc = _mc[uww_is_possession(_mc)].copy()          # (12/6) the shared possession rule (47 / 83 / 87)
        _mc["_pts"] = pd.to_numeric(_mc["points"], errors="coerce")
        if "skipped" in _mc.columns and _skip_drops():
            _mc = _mc[_mc["skipped"].astype(str).str.lower() != "true"]
        _gd = pd.to_datetime(_mc["game_date"], errors="coerce")
        _sy = re.match(r"(\d{4})", str(globals().get("SEASON") or globals().get("SEASON_NOW") or ""))
        _sy = int(_sy.group(1)) if _sy else (int(_gd.max().year) - (0 if _gd.max().month >= 8 else 1) if _gd.notna().any() else None)
        if _sy:
            _mc = _mc[_gd >= pd.Timestamp(f"{_sy}-08-01")]
    _w = lambda col: _mc[col].astype(str).str.contains("Whitewater", case=False, na=False) if not _mc.empty else pd.Series(dtype=bool)  # noqa: E731
    _t1 = str(_ktv_short).split()[0]
    _th = lambda col: _mc[col].astype(str).str.contains(re.escape(_t1), case=False, na=False) if not _mc.empty else pd.Series(dtype=bool)  # noqa: E731
    _usO = _mc[_w("offense_team")] if not _mc.empty else _mc
    _usD = _mc[_w("defense_team")] if not _mc.empty else _mc
    _thO = _mc[_th("offense_team")] if not _mc.empty else _mc
    _thD = _mc[_th("defense_team")] if not _mc.empty else _mc
    def _ppp(d):
        """(PPP, possessions) of a set of tagged possessions -- and the set is remembered, so the sentence that quotes it
        can open those plays in Synergy (_ktv_link_ppp)."""
        if not len(d):
            return (None, 0)
        v = float(d["_pts"].mean())
        _k = (f"{v:.2f}", len(d))
        _ids = frozenset(d.index)
        _old = _KTV_PPP_ROWS.get(_k)
        _KTV_PPP_ROWS[_k] = d if _old is None or (_old is not False and frozenset(_old.index) == _ids) else False
        return (v, len(d))
    # (12/6, item 19) transition is either tag -- the coaches' situation or Synergy's play type -- so a transition number here
    # is the same possessions as the brief's Tempo card and 47's team_baselines (uww_is_transition)
    _sit = lambda d, pat: (d[uww_is_transition(d)] if "transition" in pat.lower() else  # noqa: E731
                           d[d["play_situation"].astype(str).str.contains(pat, case=False, na=False, regex=True)]) if len(d) else d
    _fmt = lambda v, n: f"{v:.2f} PPP ({n} Poss)"                                   # noqa: E731
    _share = lambda n, d: f"{100 * n / len(d):.0f}%" if len(d) else "0%"           # noqa: E731
    # CONFIRMED CHANGE (requested 12/2: '"We get to the late clock on 25% of our possessions." is the opposite of the
    # headline because we are trying to stay out of the late clock. So shouldn't we talk about how often we stay out of the
    # late clock and compare that to Olivet's previous opponents?'). The "how often we end up there" line of an alone= key
    # is said in the direction the headline asks for, and set beside the same rate for the other side's opponents.
    _keep = lambda n, d: f"{100 - 100 * n / len(d):.0f}%" if len(d) else "100%"     # noqa: E731

    def _mu_situation(label, pat, off_head, def_head, cat_off="Offense", cat_def="Defense"):
        """A play situation (ATO, BLOB, SLOB, Transition) on both ends."""
        # our offense in it vs their defense in it
        a, na_ = _ppp(_sit(_usO, pat)); a0, _ = _ppp(_usO)
        b, nb = _ppp(_sit(_thD, pat)); b0, _ = _ppp(_thD)
        # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
        # one both-teams sentence per end, the sample in brackets with its arrow, then our best looks in that situation
        if None not in (b, b0, a0) and nb >= _KTV_MU_MIN_CLIPS and off_head:
            _ours_ok = a is not None and na_ >= _KTV_MU_MIN_CLIPS
            _s1 = (f"{_ktv_nm} give up {b:.2f} PPP {label} ({nb} Poss), {_ktv_vs(b, b0)}, and "
                   + (f"we score {a:.2f} there ({na_} Poss), {_ktv_vs(a, a0, 'our')}." if _ours_ok else
                      f"we have only {na_} tagged possession{'s' if na_ != 1 else ''} {label} on offense so far."))
            _ktv_links_at(_s1, [(f"{label} ({nb} Poss", _sit(_thD, pat)), (f"there ({na_} Poss", _sit(_usO, pat))], label)
            _bl = _ktv_best_line(f"Our best {label}", _ktv_best_list(_sit(_usO, pat), min_n=_KTV_WITHIN_MIN), label)
            # CONFIRMED CHANGE (12/15, the Cal Lutheran brief review: "After timeouts: get a good look" said "... and 2% of our
            # possessions come after timeouts"). How often we are in a situation is no reason to attack it; how we score
            # there is -- and when our number points the other way (0.50 after timeouts), that is exactly why the key says
            # to get a good look. The key's score still rests on their number alone; the sentence now says both.
            _s2 = (f"{_ktv_nm} give up {b:.2f} PPP {label} ({nb} Poss), {_ktv_vs(b, b0)}, and "
                   + (f"we have scored {'only ' if a < a0 else ''}{a:.2f} there ({na_} Poss), {_ktv_vs(a, a0, 'our')}." if _ours_ok else
                      f"we have only {na_} tagged possession{'s' if na_ != 1 else ''} {label} on offense so far."))
            _ktv_links_at(_s2, [(f"{label} ({nb} Poss", _sit(_thD, pat)), (f"there ({na_} Poss", _sit(_usO, pat))], label)
            _ktv_mu_add(off_head, _s1 + (" " + _bl if _bl else ""),
                        f"Tagged film, this season. Their defense {label}: {b:.2f} on {nb}; ours on offense: "
                        + (f"{a:.2f} on {na_}" if a is not None else "none tagged"),
                        cat_off, (_ktv_shr(b, nb, b0) - b0) * 50, ((_ktv_shr(a, na_, a0) - a0) * 50) if _ours_ok else 0.0,
                        nb if not _ours_ok else min(na_, nb), full_n=_KTV_MU_SITUATION_FULL,
                        alone=_s2 + (" " + _bl if _bl else ""), n_them=nb, links=False)
        # their offense in it vs our defense in it
        c_, nc = _ppp(_sit(_thO, pat)); c0, _ = _ppp(_thO)
        d_, nd = _ppp(_sit(_usD, pat)); d0, _ = _ppp(_usD)
        if None not in (c_, c0, d0) and nc >= _KTV_MU_MIN_CLIPS and def_head:
            # our side counts only with its own floor; below it, it is shown but adds nothing to the score
            _ours_ok = d_ is not None and nd >= _KTV_MU_MIN_CLIPS
            _s1 = (f"{_ktv_nm} score {c_:.2f} PPP {label} ({nc} Poss), {_ktv_vs(c_, c0)}, and "
                   + (f"we give up {d_:.2f} there ({nd} Poss), {_ktv_vs(d_, d0, 'our')}." if _ours_ok else
                      f"we have only {nd} tagged possession{'s' if nd != 1 else ''} {label} on defense so far."))
            _ktv_links_at(_s1, [(f"{label} ({nc} Poss", _sit(_thO, pat)), (f"there ({nd} Poss", _sit(_usD, pat))], label)
            _s2 = (f"{_ktv_nm} score {c_:.2f} PPP {label} ({nc} Poss), {_ktv_vs(c_, c0)}, and {_share(nc, _thO)} of their "
                   f"possessions come {label}.")
            _ktv_links_at(_s2, [(f"{label} ({nc} Poss", _sit(_thO, pat))], label)
            _ktv_mu_add(def_head, _s1,
                        f"Tagged film, this season. Their offense {label}: {c_:.2f} on {nc}; our defense: "
                        + (f"{d_:.2f} on {nd}" if d_ is not None else "none tagged"),
                        cat_def, (_ktv_shr(c_, nc, c0) - c0) * 50, ((_ktv_shr(d_, nd, d0) - d0) * 50) if _ours_ok else 0.0,
                        nc if not _ours_ok else min(nc, nd), full_n=_KTV_MU_SITUATION_FULL,
                        alone=_s2, n_them=nc, links=False)

    if not _mc.empty and "play_situation" in _mc.columns:
        # 2 (and its mirror). After timeouts
        _mu_situation("after timeouts", r"\(ATO\)|^ATO$", "Get a good look out of our timeouts",
                      "Be ready for their after-timeout plays")
        # 7. Inbounds (BLOB / SLOB, both ends)
        _mu_situation("on baseline inbounds", r"^BLOB", "Score out of baseline inbounds", "Defend their baseline inbounds plays")
        _mu_situation("on sideline inbounds", r"^SLOB", "Score out of sideline inbounds", "Defend their sideline inbounds plays")
        # transition on offense (the defensive side is the tempo key below)
        # (12/6, item 20) no separate "Push the ball in transition" key -- it contradicted "Slow the game down"; the one tempo
        # key below weighs both ends
        pass

    # ---- 5. Shot clock: the part of the clock to avoid, or to use, on each end ----
    # CONFIRMED CHANGE (requested 12/6: "Anything related to both offense and defense should be moved to intangibles. Tempo
    # would be a good example."). The shot clock is tempo: every shot-clock key is filed under Intangibles.
    _KTV_TEMPO_CAT = "Intangibles"
    # CONFIRMED CHANGE (requested 12/12: '"Get a shot up early in the shot clock" is an offense only Key, so it shouldn't be in
    # Intangibles. "Keep them out of early offense" is a defense only Key'). Each shot-clock key is filed under its own end --
    # our offense against their defense, their offense against ours; Intangibles is for keys about both ends.
    # CONFIRMED CHANGE (requested 12/10: "Yes, build all of these." -- the Intangibles review)
    # The shot clock is measured on HALF-COURT possessions: "early in the clock" had counted every transition possession, so it
    # repeated the transition key (and "Keep them out of early offense" was mostly transition). Each side's average is its
    # half-court average.
    _hcut = lambda d: d[~uww_is_transition(d)] if len(d) else d      # noqa: E731
    _usOh, _thDh, _thOh, _usDh = _hcut(_usO), _hcut(_thD), _hcut(_thO), _hcut(_usD)
    if not _mc.empty and "shot_clock_situation" in _mc.columns:
        def _clk(d, b):
            return _ppp(d[d["shot_clock_situation"].astype(str).str.startswith(b)]) if len(d) else (None, 0)
        _B = {"Early": ("early in the shot clock", "Get a shot up early in the shot clock", "Keep them out of early offense"),
              "Late": ("late in the shot clock", "Get a shot up before late in the shot clock", "Defend the end of the shot clock")}
        # (12/2) how each part of the clock is said when it is the opponent's defense, and how often we get there
        _THEIR_D = {"Early": "early in the shot clock", "Late": "when they use the full shot clock"}
        _OUR_GET = {"Early": "We shoot early in the shot clock on {p} of our possessions, against {q} for {nm}'s opponents.",
                    "Late": "We get a shot up before the late clock on {p} of our possessions, against {q} for {nm}'s opponents."}
        _THEY_GET = {"Early": "{nm} shoots early in the shot clock on {q} of their possessions, against {p} for our opponents.",
                     "Late": "{nm} gets to the late clock on {q} of their possessions, against {p} for our opponents."}
        for _b, (_lab, _oh, _dh) in _B.items():
            a, na_ = _clk(_usOh, _b); a0, _ = _ppp(_usOh)
            b, nb = _clk(_thDh, _b); b0, _ = _ppp(_thDh)
            if None not in (a, a0, b, b0) and min(na_, nb) >= _KTV_MU_MIN_CLIPS:
                if _b == "Late":
                    # their defense is BETTER late and we are no better late: the edge is getting the shot up earlier
                    _bw = "".join(" " + _x + "." for _x in _ktv_best_within(
                        _usOh[~_usOh["shot_clock_situation"].astype(str).str.startswith("Late")], "before the late clock"))
                    _ktv_mu_add(_oh, f"{_ktv_nm} holds teams to {_fmt(b, nb)} {_THEIR_D[_b]}, against {b0:.2f} overall. "
                                     f"We score {_fmt(a, na_)} {_lab} against {a0:.2f} overall."
                                     # (12/2) late: what scores best BEFORE the late clock
                                     + _bw,
                                f"Tagged film, this season", "Offense", (b0 - _ktv_shr(b, nb, b0)) * 50, (a0 - _ktv_shr(a, na_, a0)) * 50, min(na_, nb),
                                alone=(f"{_ktv_nm} holds teams to {_fmt(b, nb)} {_THEIR_D[_b]}, against {b0:.2f} overall. "
                                       + _OUR_GET[_b].format(p=_keep(na_, _usOh), q=_keep(nb, _thDh), nm=_ktv_nm) + _bw), n_them=nb)
                else:
                    _bw = "".join(" " + _x + "." for _x in _ktv_best_within(
                        _usOh[_usOh["shot_clock_situation"].astype(str).str.startswith(_b)], _lab))
                    _ktv_mu_add(_oh, f"{_ktv_nm} allows {_fmt(b, nb)} {_lab} against {b0:.2f} overall. "
                                     f"We score {_fmt(a, na_)} {_lab} against {a0:.2f} overall." + _bw,
                                f"Tagged film, this season", "Offense", (_ktv_shr(b, nb, b0) - b0) * 50, (_ktv_shr(a, na_, a0) - a0) * 50, min(na_, nb),
                                alone=(f"{_ktv_nm} allows {_fmt(b, nb)} {_lab} against {b0:.2f} overall. "
                                       + _OUR_GET[_b].format(p=_share(na_, _usOh), q=_share(nb, _thDh), nm=_ktv_nm) + _bw), n_them=nb)
            c_, nc = _clk(_thOh, _b); c0, _ = _ppp(_thOh)
            d_, nd = _clk(_usDh, _b); d0, _ = _ppp(_usDh)
            if None not in (c_, c0, d_, d0) and min(nc, nd) >= _KTV_MU_MIN_CLIPS:
                _ktv_mu_add(_dh, f"{_ktv_nm} scores {_fmt(c_, nc)} {_lab} against {c0:.2f} overall. "
                                 f"We allow {_fmt(d_, nd)} {_lab} against {d0:.2f} overall.",
                            f"Tagged film, this season", "Defense", (_ktv_shr(c_, nc, c0) - c0) * 50, (_ktv_shr(d_, nd, d0) - d0) * 50, min(nc, nd),
                            alone=(f"{_ktv_nm} scores {_fmt(c_, nc)} {_lab} against {c0:.2f} overall. "
                                   + _THEY_GET[_b].format(p=_share(nd, _usDh), q=_share(nc, _thOh), nm=_ktv_nm)), n_them=nc)

        # CONFIRMED CHANGE (requested 12/7: "Also check these 3" -- Transition decides it, Get a shot up early in the shot clock, End
# of halves -- after "I need this to read closer to what we've been building lately" and "remove any of the statistics from the
# headlines. Keep those as the first bullet points.")
        # The early-clock and late-clock keys of one end are one key, read like the newer keys: one sentence per part of the
        # clock with both teams in it, then our best looks / players there (5+ possessions each, with arrows).
        _ab = lambda v, b: _ktv_dir(v, b)                                     # (12/12) "the same as" on a tie   # noqa: E731
        _clkr = lambda d_, b_: d_[d_["shot_clock_situation"].astype(str).str.startswith(b_)] if len(d_) else d_  # noqa: E731
        for _heads, _off in ((("Get a shot up early in the shot clock", "Get a shot up before late in the shot clock"), True),
                             (("Keep them out of early offense", "Defend the end of the shot clock"), False)):
            _rows_ = [r for r in _ktv_rows if r.get("headline") in _heads]
            if not _rows_:
                continue
            _have = {r["headline"] for r in _rows_}
            _bl = []
            for _b, _hh in (("Early", _heads[0]), ("Late", _heads[1])):
                if _hh not in _have:
                    continue
                _A, _T = (_usOh, _thDh) if _off else (_thOh, _usDh)
                a, na_ = _ppp(_clkr(_A, _b)); a0, _ = _ppp(_A)
                t, nt = _ppp(_clkr(_T, _b)); t0, _ = _ppp(_T)
                if None in (a, a0, t, t0):
                    continue
                _when = "early in the half-court clock" if _b == "Early" else "late in the half-court clock"
                if _off:
                    _sx = (f"{_ktv_nm} {'give up' if _b == 'Early' else 'hold teams to'} {t:.2f} PPP {_when} ({nt} Poss), {_ab(t, t0)} their "
                           f"{t0:.2f} half-court average, and we score {a:.2f} there ({na_} Poss), {_ab(a, a0)} our {a0:.2f} half-court average.")
                    _lk_ = [(f"{_when} ({nt} Poss", _clkr(_T, _b)), (f"there ({na_} Poss", _clkr(_A, _b))]
                else:
                    _sx = (f"{_ktv_nm} score {a:.2f} PPP {_when} ({na_} Poss), {_ab(a, a0)} their {a0:.2f} half-court average, and we give up "
                           f"{t:.2f} there ({nt} Poss), {_ab(t, t0)} our {t0:.2f} half-court average.")
                    _lk_ = [(f"{_when} ({na_} Poss", _clkr(_A, _b)), (f"there ({nt} Poss", _clkr(_T, _b))]
                _ktv_links_at(_sx, _lk_, _when)
                _bl.append(_sx)
            if _off:
                _early = _heads[0] in _have
                _sl = _clkr(_usOh, "Early") if _early else _usOh[~_usOh["shot_clock_situation"].astype(str).str.startswith("Late")]
                _bx = _ktv_best_line("Our best early in the half-court clock" if _early else "Our best before the late clock",
                                     _ktv_best_list(_sl, min_n=5), "Shot clock")
                if _bx:
                    _bl.append(_bx)
            if not _bl:
                continue
            _keep = max(_rows_, key=lambda r: (r.get("impact") or 0))
            _keep["headline"] = _heads[0] if _heads[0] in _have else _heads[1]
            _keep["reasoning"] = " ".join(_bl)
            _keep["impact"] = max((r.get("impact") or 0) for r in _rows_)
            _ktv_rows[:] = [r for r in _ktv_rows if r is _keep or r.get("headline") not in _heads]

    # ---- 8. Pressure: how they handle a press, and how we handle theirs ----
    if not _mc.empty and "press_faced" in _mc.columns:
        _pr = lambda d: d[d["press_faced"].astype(str).str.lower() == "true"] if len(d) else d   # noqa: E731
        c_, nc = _ppp(_pr(_thO)); c0, _ = _ppp(_thO)
        d_, nd = _ppp(_pr(_usD)); d0, _ = _ppp(_usD)
        if None not in (c_, c0, d_, d0) and min(nc, nd) >= _KTV_MU_MIN_CLIPS:
            _ktv_mu_add("Pressure them full court",
                        f"{_ktv_nm} scores {_fmt(c_, nc)} against a press, {c0:.2f} overall. "
                        f"When we press we allow {_fmt(d_, nd)}, {d0:.2f} overall.",
                        "Tagged film, this season", "Defense", (c0 - _ktv_shr(c_, nc, c0)) * 50, (d0 - _ktv_shr(d_, nd, d0)) * 50, min(nc, nd),
                        alone=(f"{_ktv_nm} scores {_fmt(c_, nc)} against a press, {c0:.2f} overall. "
                               f"We press on {_share(nd, _usD)} of the possessions we defend, against {_share(nc, _thO)} for {_ktv_nm}'s opponents."), n_them=nc)
        a, na_ = _ppp(_pr(_usO)); a0, _ = _ppp(_usO)
        b, nb = _ppp(_pr(_thD)); b0, _ = _ppp(_thD)
        if None not in (a, a0, b, b0) and min(na_, nb) >= _KTV_MU_MIN_CLIPS:
            _ktv_mu_add("Handle their press",
                        f"{_ktv_nm}'s press allows {_fmt(b, nb)}, {b0:.2f} for their defense overall. "
                        f"Against a press we score {_fmt(a, na_)}, {a0:.2f} overall."
                        + "".join(" " + _x + "." for _x in _ktv_best_within(_pr(_usO), "against a press")),
                        "Tagged film, this season", "Offense", (b0 - _ktv_shr(b, nb, b0)) * 50, (a0 - _ktv_shr(a, na_, a0)) * 50, min(na_, nb),
                        alone=(f"{_ktv_nm}'s press allows {_fmt(b, nb)}, {b0:.2f} for their defense overall. "
                               f"{_ktv_nm} presses on {_share(nb, _thD)} of the possessions they defend, against {_share(na_, _usO)} for our opponents."
                               + "".join(" " + _x + "." for _x in _ktv_best_within(_pr(_usO), "against a press"))), n_them=nb)
except Exception as _e:
    _ktv_problems.append(f"Data-Driven (matchup keys, film): {_e}")

# CONFIRMED CHANGE (12/6, items 45, 46, 47, 50 and 52 of the Alma review -- "What's missing that would help most ... we already
# have the data for these"). Five keys, each written only when its own data clears its own bar, for any opponent:
#   45 Break their press          they press on KTV_PRESS_KEY_MIN_SHARE (25%)+ of the possessions they defend (20+ on film):
#                                 the press types, our turnover rate pressed v not, and who has held on to it best when pressed
#   46 Beat their ball screen D   one coverage is KTV_COV_KEY_MIN_SHARE (30%)+ of the ball screens they guard (8+ tagged): what it
#                                 gives up, the big who plays it most, how we have done against it, and what beats that coverage
#   47 When their scorer sits     their leading scorer on and off the floor, 15+ possessions each way, 0.10+ PPP apart
#   50 End of halves              the 2-for-1 plan (86b, uww_two_for_one_plan) with KTV_EOH_MIN_CHANCES (4)+ chances on file
#   52 Go at their bigs early     a big (a big defensive role, or listed C / F) at KTV_BIG_FOUL_MIN (5.0)+ fouls per 40 in
#                                 10+ minutes a game, with what our post-ups and roll man have done
_KTV_COV_ANSWER = ((r"high hedge|hard hedge|\bshow\b|blitz|trap", "slip it, short-roll into the gap, hit the pocket pass behind it"),
                   (r"\bdrop\b|\bcontain\b", "pull up in the gap, or pop the screener"),
                   (r"\bswitch", "slip before the switch, then post the smaller man"),
                   (r"\bice\b|\bdown\b|\bblue\b", "reject it or slip it, and snake back to the middle"),
                   (r"flat hedge|soft hedge|\bhedge\b", "turn the corner and roll hard -- the hedge gives the roller a step"),
                   (r"\bunder\b", "pull up behind the screen"),
                   (r"\bover\b", "turn the corner downhill and find the roller"),
                   (r"\bjam\b|\bhigh\b", "re-screen or slip -- the big is up on the ball"))
try:
    _xk = lambda n: re.sub(r"[^a-z]", "", str(n).lower())  # noqa: E731
    _isT = lambda s: s.astype(str).str.strip().str.lower().isin(["true", "1", "1.0", "yes"])  # noqa: E731

    def _k45_pressed(d):
        m = pd.Series(False, index=d.index)
        for c in ("press_faced", "defense_press"):
            if c in d.columns:
                m = m | _isT(d[c])
        return m

    def _k45_col(d, cols):
        s = pd.Series("", index=d.index, dtype=object)
        for c in cols:
            if c in d.columns:
                v = d[c].fillna("").astype(str).str.strip()
                s = s.where(s != "", v.where(~v.str.lower().isin(["nan", "none"]), ""))
        return s

    _k45_box = _ktv_load("uww_opponent_prior_games_box_score")
    _k45_box = _k45_box[_k45_box["team"].astype(str) == str(_ktv_short)] if not _k45_box.empty and "team" in _k45_box.columns else pd.DataFrame()
    _k45_roles = _ktv_load("uww_defensive_roles")
    _k45_lr = _ktv_load("uww_live_rosters")
    _bigs = set()
    if not _k45_roles.empty and {"team", "player", "defensive_role"} <= set(_k45_roles.columns):
        _rr = _k45_roles[_k45_roles["team"].astype(str).str.contains(re.escape(str(_ktv_short).split()[0]), case=False, na=False)]
        _bigs |= {_xk(p) for p, r in zip(_rr["player"], _rr["defensive_role"]) if "big" in str(r).lower()}
    if not _k45_lr.empty and {"team", "name", "position"} <= set(_k45_lr.columns):
        _lr_ = _k45_lr[_k45_lr["team"].astype(str) == str(_ktv_short)]
        _bigs |= {_xk(n) for n, p in zip(_lr_["name"], _lr_["position"]) if re.search(r"\bC\b|^F|/F|F/", str(p))}

    # ---- 45. their press ----
    # CONFIRMED CHANGE (requested 12/7, after "Please analyze this key to victory" on "Break their press: bring it up with McEwen and
    # Madson": "Yes, build all of this. The only thing that I want to highlight more is when the press really does hurt. A good key
    # to victory for Alma would be 'Be prepared for when they run a Run & Jump press (0.43 PPP, 11 Poss)' with a bullet point that
    # shows each press type and a bullet point on how we've handled Run & Jump."). Their pressed possessions are judged against
    # their own UN-pressed ones (both with the press field tagged), press type by type:
    #   a type HURTS with KTV_PRESS_TYPE_MIN_POSS (8)+ possessions and KTV_PRESS_HURT_PPP (0.20) less PPP or KTV_PRESS_HURT_TO (5) more
    #     turnover points than their un-pressed defense -> "Be prepared for when they run a <type> press (0.43 PPP, 11 Poss)":
    #     every press type (PPP, turnovers, possessions), then how WE have done against that type (and every press when that's thin)
    #   else, pressing on KTV_PRESS_KEY_MIN_SHARE (25%)+ of 20+ tagged possessions: "Break their press" when the press as a whole
    #     costs teams (0.10 PPP or 5 turnover points), "Attack their press" when teams do BETTER against it, nothing in between
    # "bring it up with X" is gone (the clip's player ended the possession; nobody tagged who brought the ball up); a finisher is
    # named only with 8+ pressed possessions, and every "scores more" line shows its sample (5+ possessions).
    if len(_thD) >= 20 and len(_usO) and "result" in _usO.columns:
        _isTO = lambda d_: d_["result"].astype(str).str.contains("turnover", case=False, na=False)          # noqa: E731
        _known_of = lambda d_: pd.concat([d_[c].astype(str).str.strip().str.lower().isin(                 # noqa: E731
            ["true", "false", "1", "0", "1.0", "0.0", "yes", "no"]) for c in ("press_faced", "defense_press") if c in d_.columns]
            + [pd.Series(False, index=d_.index)], axis=1).any(axis=1)
        _kn = _thD[_known_of(_thD)]
        _tpm = _k45_pressed(_kn)
        _P, _N = _kn[_tpm], _kn[~_tpm]
        _fmc = ("defense_press_formation", "press_formation_faced", "press_formation_played")
        _ptype = _k45_col(_P, _fmc).replace("", "Untyped press")
        _st = lambda d_: (float(d_["_pts"].mean()), 100 * float(_isTO(d_).mean()), len(d_)) if len(d_) else (None, None, 0)  # noqa: E731
        _np, _nto, _nn = _st(_N)
        _min_t = int(globals().get("KTV_PRESS_TYPE_MIN_POSS", 8))
        _hp, _ht = float(globals().get("KTV_PRESS_HURT_PPP", 0.20)), float(globals().get("KTV_PRESS_HURT_TO", 5.0))
        _types = []
        for _t, _x in _P.groupby(_ptype):
            _pp, _to, _n = _st(_x)
            _types.append((_t, _pp, _to, _n, _x))
        _types.sort(key=lambda z: -z[3])
        _pnm = lambda t: t if re.search(r"press$", str(t), re.I) else f"{t} press"                          # noqa: E731
        _art = lambda t: "an" if re.match(r"(?i)[aeiou]", str(t)) else "a"                                    # noqa: E731
        _hurt = [z for z in _types if _np is not None and z[3] >= _min_t and z[0] != "Untyped press"
                 and (z[1] <= _np - _hp or z[2] >= _nto + _ht)]
        _hurt.sort(key=lambda z: z[1])
        if _hurt:                       # the press that hurts is named first
            _types = [z for z in _types if z[0] == _hurt[0][0]] + [z for z in _types if z[0] != _hurt[0][0]]
        # bullet: every press type, against their un-pressed defense
        _tl = "; ".join(f"{_pnm(t)} {pp:.2f} PPP, {to:.0f}% turnovers ({n} Poss)" for t, pp, to, n, _x in _types)
        _types_txt = (f"{_ktv_nm}'s presses: {_tl} -- {_np:.2f} PPP and {_nto:.0f}% turnovers when they don't press ({_nn} Poss)."
                      if _types and _np is not None else "")
        if _types_txt:
            _ktv_links_at(_types_txt, [(f"{_pnm(t)} {pp:.2f} PPP, {to:.0f}% turnovers ({n} Poss", _x) for t, pp, to, n, _x in _types]
                          + [(f"when they don't press ({_nn} Poss", _N)], f"{_ktv_nm} press")
        # our side
        _uk = _usO[_known_of(_usO)]
        _uop = _k45_pressed(_uk)
        _UP, _UN = _uk[_uop], _uk[~_uop]
        _utype = _k45_col(_UP, _fmc)
        _up_, _uto, _un = _st(_UP)
        _unp, _unto, _unn = _st(_UN)
        _shp = len(_P) / max(1, len(_kn))
        _ktv_rows[:] = [r for r in _ktv_rows if str(r.get("headline")) != "Handle their press"]   # this key replaces it
        if _hurt:
            # CONFIRMED CHANGE (requested 12/7, "Same with this one" -- read like "Contest every three": a short headline, then one
            # plain sentence per point). The press that hurts and how much; their other presses in one line; how we have done.
            _t, _pp, _to, _n, _x = _hurt[0]
            _nk = lambda v: re.sub(r"[^a-z0-9]", "", str(v).lower())                                          # noqa: E731
            _ux = _UP[_utype.map(_nk) == _nk(_t)]
            _upp, _uto2, _uxn = _st(_ux)
            _b1 = (f"Their {_t} holds teams to {_pp:.2f} PPP with {_to:.0f}% turnovers ({_n} Poss), "
                   f"{'far ' if _np - _pp >= 0.25 else ''}below the {_np:.2f} they allow when they don't press ({_nn} Poss)")
            _ktv_links_at(_b1, [(f"turnovers ({_n} Poss", _x), (f"when they don't press ({_nn} Poss", _N)], f"{_ktv_nm} {_t}")
            _oth = [z for z in _types if z[0] != _t]
            _b2 = ""
            if _oth:
                _soft = all(z[1] >= _np for z in _oth)
                _b2 = (("Their other presses don't hurt: " if _soft else "Their other presses: ")
                       + _ktv_and([f"{_pnm(t)} {pp:.2f} PPP ({n} Poss)" for t, pp, to, n, _xx in _oth]))
                _ktv_links_at(_b2, [(f"{_pnm(t)} {pp:.2f} PPP ({n} Poss", _xx) for t, pp, to, n, _xx in _oth], f"{_ktv_nm} press")
            if _uxn >= 5:
                _us_txt = f"We have scored {_upp:.2f} PPP against it with {_uto2:.0f}% turnovers ({_uxn} Poss)"
            elif _uxn:
                _us_txt = (f"We have seen it only {_uxn} time{'s' if _uxn != 1 else ''} ({_upp:.2f} PPP, {_uxn} Poss)"
                           + (f"; against every press we score {_up_:.2f} PPP with {_uto:.0f}% turnovers ({_un} Poss)" if _un else ""))
            else:
                _us_txt = (f"We have not faced {_art(_t)} {_pnm(_t)} on film yet"
                           + (f"; against every press we score {_up_:.2f} PPP with {_uto:.0f}% turnovers ({_un} Poss)" if _un else ""))
            _ktv_links_at(_us_txt, [(f"{_upp:.2f} PPP, {_uxn} Poss", _ux), (f"turnovers ({_uxn} Poss", _ux), (f"turnovers ({_un} Poss", _UP)],
                          "Us against a press")
            _ktv_add("\U0001f3c0", f"Be ready for their {_pnm(_t)}",
                     f"Tagged film, this season: {len(_P)} of their {len(_kn)} press-tagged defensive possessions pressed; {_t}: "
                     f"{_pp:.2f} PPP, {_to:.0f}% turnovers on {_n}, against {_np:.2f} and {_nto:.0f}% un-pressed; ours pressed {_un}",
                     " ".join(x_ + "." for x_ in (_b1, _b2, _us_txt) if x_), "Data-Driven", "Offense",
                     # (12/7, "highlight more ... when the press really does hurt") weighted up: 0.30 PPP worse is a full-size edge
                     impact=min(1.0, 0.4 + 2 * max(_np - _pp, (_to - _nto) / 25)), confidence=min(1.0, _n / 12))
        elif len(_kn) >= 20 and _shp >= float(globals().get("KTV_PRESS_KEY_MIN_SHARE", 0.25)) and _np is not None:
            _ap, _ato, _an = _st(_P)
            _wg = float(globals().get("KTV_PRESS_WHOLE_GAP", 0.10))
            _costs = _ap <= _np - _wg or _ato >= _nto + 5
            _helps = _ap >= _np + _wg and _ato <= _nto
            if _costs or _helps:
                _hd = (f"Break their press: teams score {_ap:.2f} PPP against it, {_np:.2f} when they don't press" if _costs else
                       f"Attack their press: teams score {_ap:.2f} PPP against it, {_np:.2f} when they don't press")
                _bits = [_types_txt] if _types_txt else []
                if _un >= _KTV_MU_MIN_CLIPS and _unn:
                    _gap = _uto - _unto
                    _bits.append(_ktv_links_at(f"Against a press we score {_up_:.2f} PPP ({_un} Poss), {_unp:.2f} otherwise"
                                               + (f", and turn it over on {_uto:.0f}% against {_unto:.0f}%" if abs(_gap) >= 2 and _un >= 15 else "") + ".",
                                               [(f"({_un} Poss", _UP)], "Us against a press"))
                    _g = _UP.groupby(_UP["player"].astype(str).str.strip())["_pts"].agg(["mean", "count"]) if "player" in _UP.columns else pd.DataFrame()
                    _g = _g[(_g["count"] >= 8) & ~_g.index.str.lower().isin(_KTV_WITHIN_SKIP)].sort_values("mean", ascending=False) if len(_g) else _g
                    if len(_g):
                        _pw = _g.index[0]
                        _bits.append(_ktv_links_at(f"{uww_surname(_pw)} finished {int(_g.iloc[0]['count'])} of our pressed possessions, "
                                                   f"{_g.iloc[0]['mean']:.2f} PPP.", [(f"finished {int(_g.iloc[0]['count'])} of our pressed possessions",
                                                                                      _UP[_UP["player"].astype(str).str.strip() == _pw])], "Pressed"))
                    _named = [uww_surname(_g.index[0])] if len(_g) else []
                    _bits += [x + "." for x in _ktv_best_within(_UP, "against a press", min_n=5, show_n=True)
                              if not any(x.startswith(nm_ + " ") for nm_ in _named)]
                _ktv_add("\U0001f3c0", _hd,
                         f"Tagged film, this season: {len(_P)} of their {len(_kn)} press-tagged defensive possessions pressed "
                         f"({len(_thD) - len(_kn)} with no press tag); ours pressed {_un}",
                         " ".join(_bits), "Data-Driven", "Offense",
                         impact=min(1.0, 0.25 + _shp / 2 + abs(_ap - _np)), confidence=min(1.0, len(_kn) / 60))

    # ---- 46. their main ball-screen coverage ----
    _cv = _k45_col(_thD, ("coach_ball_screen_coverage", "defense_coverage", "coverage_played")) if len(_thD) else pd.Series(dtype=object)
    _cvn = _cv[_cv != ""] if len(_cv) else _cv
    if len(_cvn) >= 8:
        _vc = _cvn.value_counts()
        _main, _msh = str(_vc.index[0]), float(_vc.iloc[0]) / len(_cvn)
        if _msh >= float(globals().get("KTV_COV_KEY_MIN_SHARE", 0.30)):
            _mr = _thD.loc[_cvn.index[_cvn == _main]]
            # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
            _bits = [_ktv_links_at(f"{_ktv_nm} play {_main.lower()} on {round(100 * _msh)}% of the ball screens they guard ({len(_mr)} of {len(_cvn)}) "
                                   f"and give up {_mr['_pts'].mean():.2f} PPP against it, {_ktv_vs(_mr['_pts'].mean(), _thD['_pts'].mean())}.",
                                   [(f"({len(_mr)} of {len(_cvn)}", _mr)], f"{_ktv_nm} {_main}")]
            if "defense_lineup" in _mr.columns and _bigs:
                _cnt = {}
                for _l in _mr["defense_lineup"].dropna().astype(str):
                    for _p in _l.split(","):
                        if _xk(_p) in _bigs:
                            _cnt[_p.strip()] = _cnt.get(_p.strip(), 0) + 1
                if _cnt:
                    _bg = max(_cnt, key=_cnt.get)
                    _bits.append(_ktv_links_at(f"{uww_surname(_bg)} is the big on the floor for most of them ({_cnt[_bg]} of {len(_mr)}).",
                                               [(f"({_cnt[_bg]} of {len(_mr)}", _mr[_mr["defense_lineup"].astype(str).str.contains(re.escape(_bg), na=False)])],
                                               f"{_ktv_nm} {_main}"))
            # every coverage field on the clip, read together ("Over | High Hedge" counts as a high hedge)
            _uc = (_usO.reindex(columns=["coach_ball_screen_coverage", "coverage_faced", "defense_coverage"]).fillna("").astype(str)
                   .agg(" | ".join, axis=1)) if len(_usO) else pd.Series(dtype=object)
            _um = _usO.loc[_uc.index[_uc.str.contains(re.escape(_main), case=False, na=False)]] if len(_uc) else _usO.iloc[0:0]
            if len(_um) >= _KTV_MU_MIN_CLIPS:
                _bits.append(_ktv_links_at(f"We score {_um['_pts'].mean():.2f} PPP against {_main.lower()} ({len(_um)} Poss), "
                                           f"{_ktv_vs(_um['_pts'].mean(), _usO['_pts'].mean(), 'our')}.", [(f"({len(_um)} Poss", _um)], f"Us against {_main}"))
            elif len(_um):
                _bits.append(f"We have only {len(_um)} tagged possession{'s' if len(_um) != 1 else ''} against {_main} so far.")
            if "screener_actions" in _usO.columns and len(_um):
                _rd, _rdi = {}, {}
                for _ri, _sa, _pt in zip(_um.index, _um["screener_actions"].astype(str), _um["_pts"]):
                    for _x in re.findall(r"Ball Screen[^:|]*:\s*([^|]+)", _sa):
                        _rd.setdefault(_x.strip().title(), []).append(_pt)
                        _rdi.setdefault(_x.strip().title(), []).append(_ri)
                _rd = sorted(((k, len(v), sum(v) / len(v)) for k, v in _rd.items() if len(v) >= 3), key=lambda x: -x[2])
                if _rd:
                    _bits.append(_ktv_links_at("Our screener against it: " + ", ".join(f"{k} {p:.2f} PPP ({n} Poss)" for k, n, p in _rd[:3]) + ".",
                                               [(f"{k} {p:.2f} PPP ({n} Poss", _um.loc[sorted(set(_rdi[k]))]) for k, n, p in _rd[:3]], "Our screener"))
            _ans = next((a for rx, a in _KTV_COV_ANSWER if re.search(rx, _main, re.I)), "")
            if _ans:
                _ktv_add("\U0001f9f1", f"Beat their {_main.lower()}: {_ans}",
                         f"Tagged film, this season: {len(_mr)} {_main} of {len(_cvn)} ball screens they guarded; ours against it {len(_um)}",
                         " ".join(_bits), "Data-Driven", "Offense",
                         impact=min(1.0, 0.25 + _msh), confidence=min(1.0, len(_cvn) / 30))

    # ---- (12/6) how teams have defended THEIR ball screens -- the whole team, every lineup ----
    # CONFIRMED CHANGE (requested 12/6: "that is related to how the entire Alma team handles ball screen coverages, not just when
    # these 3 man-combo is on the court. Instead, that should be it's own key"). Their ball screens on film (P&R ball handler /
    # roll man / handoff, 20+): what a second defender to the ball (Synergy's "Defense Commits") did against staying home, 8+ each
    # side and 0.15+ PPP apart, and every coverage the coaches tagged on them. 87 adds a red "untagged coverages" flag to its card.
    if len(_thO) and "synergy_string" in _thO.columns:
        _bsx = _thO[_thO["synergy_string"].map(_ktv_ptype).str.lower().str.contains(r"^p&r|hand ?off", na=False)]
        if len(_bsx) >= 20:
            _cm = _bsx["synergy_string"].astype(str).str.contains("Defense Commits", na=False)
            _mc_n = int(globals().get("KTV_BS_DEF_MIN_POSS", 8))
            if _cm.sum() >= _mc_n and (~_cm).sum() >= _mc_n:
                _pc_, _ps_ = float(_bsx[_cm]["_pts"].mean()), float(_bsx[~_cm]["_pts"].mean())
                if abs(_pc_ - _ps_) >= 0.15:
                    _send = _pc_ < _ps_
                    _cv = (_bsx.reindex(columns=["coach_ball_screen_coverage", "coverage_faced", "defense_coverage"]).fillna("").astype(str)
                           .apply(lambda r: next((c for c in r if c.strip() and c.strip().lower() not in ("nan", "none")), ""), axis=1))
                    _cg = _bsx.assign(_c=_cv)[_cv != ""].groupby("_c")["_pts"].agg(["mean", "count"]).sort_values(["mean", "count"], ascending=[True, False])
                    _bits = [_ktv_links_at(f"Teams that sent a second defender to the ball held {_ktv_nm} to {_pc_:.2f} PPP ({int(_cm.sum())} Poss); "
                                           f"teams that stayed home allowed {_ps_:.2f} ({int((~_cm).sum())} Poss).",
                                           [(f"({int(_cm.sum())} Poss", _bsx[_cm]), (f"({int((~_cm).sum())} Poss", _bsx[~_cm])], f"{_ktv_nm} ball screens")]
                    if len(_cg):
                        _bits.append(_ktv_links_at("Coverages tagged on them: " + ", ".join(f"{c} {r['mean']:.2f} PPP ({int(r['count'])} Poss)"
                                                                                       for c, r in _cg.head(4).iterrows()) + ".",
                                                   [(f"{c} {r['mean']:.2f} PPP ({int(r['count'])} Poss", _bsx[_cv == c]) for c, r in _cg.head(4).iterrows()],
                                                   f"{_ktv_nm} ball screens"))
                    _fin = _bsx["player"].dropna().astype(str).value_counts() if "player" in _bsx.columns else pd.Series(dtype=int)
                    _fin = _fin[~_fin.index.str.strip().str.lower().isin(_KTV_WITHIN_SKIP)]
                    if len(_fin):
                        _bits.append(_ktv_links_at(f"{uww_surname(_fin.index[0])} finishes the most{_ktv_share(int(_fin.iloc[0]), len(_bsx))}.",
                                                   [(f"({int(_fin.iloc[0])} of {len(_bsx)}", _bsx[_bsx["player"].astype(str) == _fin.index[0]])],
                                                   f"{_ktv_nm} ball screens"))
                    _ktv_add("\U0001f6e1", ("Send a second defender at their ball screens" if _send else "Stay home on their ball screens"),
                             f"Synergy, this season: {len(_bsx)} of their ball-screen possessions, {int(_cm.sum())} with the defense committing",
                             " ".join(_bits), "Data-Driven", "Defense",
                             impact=min(1.0, abs(_pc_ - _ps_) / 0.5), confidence=min(1.0, min(_cm.sum(), (~_cm).sum()) / 20))
                    _ktv_rows[-1]["card_flag"] = "bs_coverage"

    # ---- 47. their leading scorer on and off the floor ----
    if not _k45_box.empty and {"player", "PTS", "game_date"} <= set(_k45_box.columns) and len(_thO) and "offense_lineup" in _thO.columns:
        _ppg = _k45_box.assign(_p=pd.to_numeric(_k45_box["PTS"], errors="coerce")).groupby("player")["_p"].sum() \
            / _k45_box.groupby("player")["game_date"].nunique()
        _star = str(_ppg.sort_values(ascending=False).index[0])
        _lu = _thO[_thO["offense_lineup"].astype(str).str.count(",") >= 4]
        _on = _lu["offense_lineup"].astype(str).map(lambda l: any(_xk(x) == _xk(_star) for x in l.split(",")))
        _mn = int(globals().get("KTV_STAR_SITS_MIN_POSS", 15))
        if _on.sum() >= _mn and (~_on).sum() >= _mn:
            _p_on, _p_off = float(_lu[_on]["_pts"].mean()), float(_lu[~_on]["_pts"].mean())
            if _p_on - _p_off >= float(globals().get("KTV_STAR_SITS_MIN_GAP", 0.10)):
                _who = ""
                if "player" in _lu.columns:
                    _wc = _lu[~_on]["player"].dropna().astype(str).str.strip().value_counts()
                    _wc = _wc[~_wc.index.str.lower().isin(_KTV_WITHIN_SKIP)]
                    _who = f" Without him their possessions end most with {uww_surname(_wc.index[0])} ({int(_wc.iloc[0])} of {int((~_on).sum())})." if len(_wc) else ""
                _sur = uww_surname(_star)
                _ktv_add("⏱", f"When {_sur} sits, go after them: {_p_off:.2f} PPP without him, {_p_on:.2f} with him",
                         f"Tagged film, this season: {int(_on.sum())} possessions with {_star} on, {int((~_on).sum())} without",
                         f"{_ktv_nm} score {_p_off:.2f} PPP ({int((~_on).sum())} Poss) with {_star} on the bench and {_p_on:.2f} "
                         f"({int(_on.sum())} Poss) with him on -- {_ppg[_star]:.1f} points a game, their leader.{_who} "
                         "Those minutes are the time to press up, push the pace and attack.", "Data-Driven", "Personnel",
                         impact=min(1.0, (_p_on - _p_off) / 0.4), confidence=min(1.0, min(_on.sum(), (~_on).sum()) / 40))

    # ---- 50. end of halves: only when a team is really good at 2-for-1 possessions ----
    # CONFIRMED CHANGE (12/6, requested: "This should probably only be included if one of the teams is really good at 2 for 1
    # possessions. If one team is, list out what play calls and actions they have used during these situations"). A team is
    # really good at them with KTV_2FOR1_MIN_CHANCES (4)+ chances on film and a net of KTV_2FOR1_GOOD_NET (+1.0)+ points a chance
    # (its points minus the other team's from that possession to the horn; 86b uww_two_for_one_summary). For each such team the
    # key lists the play calls, actions and Synergy play types it used in those possessions (uww_two_for_one_calls, every moment:
    # the quick shot, the last shot, answering one), with uses, points and who finished most. No good team, no key.
    _tfs = _ktv_load("uww_two_for_one_summary")
    _tfc = _ktv_load("uww_two_for_one_calls")
    _tclips = _ktv_this_season(_ktv_load("uww_play_calls"))

    def _ktv_2f1_clips(p_):
        """(12/7) the tagged clips of these end-of-half possessions (86b), matched by game, half, offense and clock."""
        try:
            if p_ is None or p_.empty or _tclips.empty or "time_remaining_seconds" not in _tclips.columns:
                return None
            c_ = _tclips[_tclips["time_remaining_seconds"].notna()]
            _gd = pd.to_datetime(c_["game_date"], errors="coerce").dt.strftime("%Y-%m-%d")
            _ts = pd.to_numeric(c_["time_remaining_seconds"], errors="coerce")
            out = [c_[(_gd == str(r_["game_date"])[:10]) & (c_["period"].astype(str) == str(r_["period"]))
                      & c_["offense_team"].astype(str).str.contains(re.escape(str(r_["team"]).split()[0]), case=False, na=False)
                      & (_ts <= float(r_["start_s"]) + 1) & (_ts >= float(r_["end_s"]) - 1)] for _, r_ in p_.iterrows()]
            return pd.concat(out) if out else None
        except Exception:
            return None
    if not _tfs.empty and {"opponent", "team", "chances", "net_per_chance"} <= set(_tfs.columns):
        _tfs = _tfs[_tfs["opponent"].astype(str) == str(_ktv_short)]
        _good = _tfs[(pd.to_numeric(_tfs["chances"], errors="coerce") >= int(globals().get("KTV_2FOR1_MIN_CHANCES", 6)))   # (12/10) was 4
                     & (pd.to_numeric(_tfs["net_per_chance"], errors="coerce") >= float(globals().get("KTV_2FOR1_GOOD_NET", 1.0)))]
        _hl, _rs = [], []
        for _, _r in _good.iterrows():
            _us = str(_r["team"]) == "UWW"
            _who_nm = "We" if _us else _ktv_nm
            # CONFIRMED CHANGE (requested 12/10: "Yes, build all of these." -- the Intangibles review)
            _nt = float(_r["net_per_chance"])
            _rs.append(f"{_who_nm} went for the 2-for-1 in {int(_r['went'])} of {int(_r['chances'])} chances, got two shots to one in "
                       f"{int(_r['got'])}, and {'have gained' if _nt >= 0 else 'have lost'} {abs(_nt):.1f} points each time.")
            _hl.append("go for the 2-for-1" if _us else "be ready for their 2-for-1")     # (12/7) no numbers in a headline
            # every possession of theirs in those sequences (86b uww_two_for_one_possessions), every play call / action / play type
            # used -- one use is enough here, the situation is rare -- and how many have none tagged
            _tpo = _ktv_load("uww_two_for_one_possessions")
            if not _tpo.empty and {"team", "seq_role", "points"} <= set(_tpo.columns):
                if "scouted_opponent" in _tpo.columns:
                    _tpo = _tpo[_tpo["scouted_opponent"].astype(str) == str(_ktv_short)]
                _own = _tpo["team"].astype(str).str.contains("Whitewater", case=False, na=False) if _us else (_tpo["team"].astype(str) == str(_ktv_short))
                _c = _tpo[_own & _tpo["seq_role"].notna()]
                # CONFIRMED CHANGE (requested 12/7: "Also check these 3" -- Transition decides it, Get a shot up early in the shot clock, End
# of halves -- after "I need this to read closer to what we've been building lately" and "remove any of the statistics from the
# headlines. Keep those as the first bullet points.")
                # What they run is ONE bullet: their play calls when half or more are tagged, else Synergy's play types with the
                # few tagged calls named -- each item opens its possessions.
                _items, _calls_txt = [], ""
                _pt_ = lambda x_: _KTV_PT_SAY.get(str(x_).strip().lower(), str(x_).strip().lower())   # (12/10) plain words   # noqa: E731
                for _col in ("play_call", "play_type"):
                    if _col not in _c.columns or _c.empty:
                        continue
                    _v = _c[_col].fillna("").astype(str).str.strip()
                    _x = _c[_v != ""]
                    if _x.empty:
                        continue
                    _g = _x.assign(_p=pd.to_numeric(_x["points"], errors="coerce").fillna(0)).groupby(_col).agg(
                        u=("_p", "size"), p=("_p", "sum"), who=("finisher", lambda s_: s_.dropna().astype(str).value_counts().index[0] if s_.notna().any() else ""))
                    _g = _g.sort_values(["u", "p"], ascending=False)
                    _lst = [(n, f"{_pt_(n) if _col == 'play_type' else n} ({int(r['u'])}" + (f", {uww_surname(str(r['who']))}" if str(r["who"]).strip() else "") + ")",
                             _ktv_2f1_clips(_x[_x[_col].astype(str).str.strip() == n])) for n, r in _g.head(3).iterrows()]
                    if _col == "play_call" and len(_x) >= 0.5 * len(_c):
                        _items = _lst
                        break
                    if _col == "play_call":
                        _calls_txt = f" -- only {len(_x)} of {len(_c)} has a play call tagged ({', '.join(n for n, *_ in _lst)})"
                    else:
                        _items = _lst
                if _items:
                    _sx = (f"What {'we' if _us else 'they'} run: " + _ktv_and([t_ for _n, t_, _r in _items]) + _calls_txt + ".")
                    _ktv_links_at(_sx, [(t_[:-1], r_) for _n, t_, r_ in _items], "End of halves")
                    _rs.append(_sx)
        # (12/10) our side too, when only theirs earned the key
        if _hl and not (_good["team"].astype(str) == "UWW").any():
            _ur = _tfs[_tfs["team"].astype(str) == "UWW"]
            if len(_ur) and int(pd.to_numeric(_ur.iloc[0].get("chances"), errors="coerce") or 0) >= 1:
                _u0 = _ur.iloc[0]
                _un = float(pd.to_numeric(_u0.get("net_per_chance"), errors="coerce") or 0)
                _rs.append(f"We went for it in {int(_u0['went'])} of {int(_u0['chances'])} chances and "
                           f"{'have gained' if _un >= 0 else 'have lost'} {abs(_un):.1f} points each time.")
        if _hl:
            _ktv_add("⌛", "End of halves: " + "; ".join(_hl), "Two-for-one summary and calls (uww_two_for_one_summary, uww_two_for_one_calls)",
                     " ".join(_rs), "Data-Driven", "Intangibles",
                     impact=min(1.0, float(pd.to_numeric(_good["net_per_chance"], errors="coerce").max()) / 2.0),
                     confidence=min(1.0, float(pd.to_numeric(_good["chances"], errors="coerce").sum()) / 15))

    # ---- 52. their bigs in foul trouble ----
    if not _k45_box.empty and {"player", "PF", "MIN", "game_date"} <= set(_k45_box.columns) and _bigs:
        _bx = _k45_box.assign(_pf=pd.to_numeric(_k45_box["PF"], errors="coerce").fillna(0),
                              _mi=pd.to_numeric(_k45_box["MIN"], errors="coerce").fillna(0))
        _a = _bx.groupby("player").agg(pf=("_pf", "sum"), mi=("_mi", "sum"), g=("game_date", "nunique"))
        _a = _a[(_a["mi"] / _a["g"] >= 10) & _a.index.map(lambda p: _xk(p) in _bigs) & _a.index.map(_ktv_in_rotation)]
        _a = _a.assign(r=40 * _a["pf"] / _a["mi"].clip(lower=1))
        _a = _a[_a["r"] >= float(globals().get("KTV_BIG_FOUL_MIN", 4.5))].sort_values("r", ascending=False).head(2)
        if len(_a):
            _nm2 = " and ".join(uww_surname(p) for p in _a.index)
            # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
            _bits = [_ktv_and([f"{uww_surname(p)} commits {r['r']:.1f} fouls per 40 minutes ({r['mi'] / r['g']:.0f} minutes a game)"
                               for p, r in _a.iterrows()]) + "."]
            if len(_usO) and "synergy_string" in _usO.columns:
                _pt = _usO["synergy_string"].map(lambda sy: (lambda p_: (p_[1] if len(p_) > 1 and re.match(r"^\d+\s", p_[0]) else p_[0]))(
                    [x.strip() for x in str(sy).split(">")]))
                for _lab, _rx in (("post-ups", r"^post-up"), ("the roll man", r"^p&r roll man")):
                    _x = _usO[_pt.str.lower().str.contains(_rx, na=False)]
                    if len(_x) >= _KTV_MU_MIN_CLIPS:
                        _fw = _x["player"].dropna().astype(str).value_counts() if "player" in _x.columns else pd.Series(dtype=int)
                        _bits.append(_ktv_links_at(f"We score {_x['_pts'].mean():.2f} PPP on {_lab} ({len(_x)} Poss), {_ktv_vs(_x['_pts'].mean(), _usO['_pts'].mean(), 'our')}"
                                     + (f", with {uww_surname(_fw.index[0])} finishing the most ({int(_fw.iloc[0])})" if len(_fw) else "") + ".",
                                     [(f"on {_lab} ({len(_x)} Poss", _x)]
                                     + ([(f"finishing the most ({int(_fw.iloc[0])}", _x[_x["player"].astype(str) == _fw.index[0]])] if len(_fw) else []),
                                     f"Our {_lab}"))
            _bits.append("Two early fouls change how a big guards the ball screen and the post.")
            _ktv_add("\U0001f6a8", f"Go at their bigs early: {_nm2}", "Box scores: season fouls and minutes; our post-ups and roll man on film",
                     " ".join(_bits), "Data-Driven", "Offense",
                     impact=min(1.0, (float(_a["r"].max()) - 3.0) / 4), confidence=min(1.0, float(_a["mi"].sum()) / 200))
except Exception as _k45e:
    _ktv_problems.append(f"Data-Driven (press / coverage / scorer / end of halves / bigs keys): {type(_k45e).__name__}: {_k45e}")

try:
    # ---- box scores, per game: ours from our play-by-play, theirs from their prior games ----
    _ub, _ob = _ktv_load("uww_pbp_box_score"), _ktv_load("uww_opponent_prior_games_box_score")
    _num = ["PTS", "FGM", "FGA", "FG3M", "FG3A", "FTM", "FTA", "OREB", "TO"]

    def _per_game(df, mask):
        d = df[mask]
        if d.empty or "game_date" not in d.columns:
            return None, 0
        g = d.groupby("game_date")[[c for c in _num if c in d.columns]].apply(lambda x: x.apply(pd.to_numeric, errors="coerce").sum())
        return g.sum(), len(g)

    def _rates(t, games):
        if t is None or not games or not t.get("FGA"):
            return None
        poss = t["FGA"] - t["OREB"] + t["TO"] + 0.475 * t["FTA"]
        two_a = t["FGA"] - t["FG3A"]
        return {"pace": poss / games, "p3": 100 * t["FG3M"] / t["FG3A"] if t["FG3A"] else None,
                "p3r": 100 * t["FG3A"] / t["FGA"], "v3": 3 * t["FG3M"] / t["FG3A"] if t["FG3A"] else None,
                "v2": 2 * (t["FGM"] - t["FG3M"]) / two_a if two_a else None, "p2": 100 * (t["FGM"] - t["FG3M"]) / two_a if two_a else None,
                "ftr": 100 * t["FTA"] / t["FGA"], "tov": 100 * t["TO"] / poss if poss else None,
                "ft": 100 * t["FTM"] / t["FTA"] if t["FTA"] else None, "fg3a": t["FG3A"], "fga": t["FGA"], "fta": t["FTA"],
                "games": games}
    _uw = _ub["team"].astype(str).str.contains("Whitewater", case=False, na=False) if not _ub.empty else None
    _ot = (_ob["team"].astype(str) == str(_ktv_short)) if not _ob.empty else None
    US = _rates(*_per_game(_ub, _uw)) if _uw is not None else None
    US_A = _rates(*_per_game(_ub, ~_uw)) if _uw is not None else None
    TH = _rates(*_per_game(_ob, _ot)) if _ot is not None else None
    TH_A = _rates(*_per_game(_ob, ~_ot)) if _ot is not None else None
    _ok = all(x is not None and x["games"] >= _KTV_MU_MIN_GAMES for x in (US, US_A, TH, TH_A))

    if _ok:
        # 1. Tempo + our transition defense
        _tD, _ntD = _ppp(_sit(_usD, r"^Transition")) if not _mc.empty else (None, 0)
        _aD, _ = _ppp(_usD) if not _mc.empty else (None, 0)
        if _tD is not None and _aD is not None and _ntD >= _KTV_MU_MIN_CLIPS:
            # CONFIRMED CHANGE (requested 12/2: "This first bullet point doesn't state why it would be beneficial to play at a
            # lower possession game"). The reasons, from the data: how the faster team has done in its own faster vs slower
            # games, how it scores in transition, and how we defend transition. Each is printed only when it points the
            # same way as the headline (rule A15); the pace sentence is one comparison, not two statements (rule D8).
            def _pace_games(box, me):
                """[(possessions, margin)] per game for the team `me` marks, from its box score."""
                out = []
                try:
                    b = box.copy()
                    for c in ("PTS", "FGA", "OREB", "TO", "FTA"):
                        b[c] = pd.to_numeric(b[c], errors="coerce")
                    b["_me"] = me.values
                    for _gd, g in b.groupby("game_date"):
                        m, o = g[g["_me"]], g[~g["_me"]]
                        if m.empty or o.empty:
                            continue
                        _p = m["FGA"].sum() - m["OREB"].sum() + m["TO"].sum() + 0.475 * m["FTA"].sum()
                        out.append((float(_p), float(m["PTS"].sum() - o["PTS"].sum())))
                except Exception:
                    return []
                return sorted(out)

            def _pace_split(games):
                """(slow half, fast half) as (n, avg possessions, avg margin, wins, losses); None under 4 games."""
                if len(games) < 4:
                    return None
                h = len(games) // 2
                f_ = lambda L: (len(L), sum(p for p, _ in L) / len(L), sum(m for _, m in L) / len(L),    # noqa: E731
                                sum(1 for _, m in L if m > 0), sum(1 for _, m in L if m < 0))
                return f_(games[:h]), f_(games[-h:])

            _wl = lambda w, l: f"{w}-{l}"          # noqa: E731
            _mg = lambda m: f"{m:+.1f}"            # noqa: E731
            _why_pace = []
            _ts = _pace_split(_pace_games(_ob, _ot)) if _ot is not None else None
            if _ts and _ts[1][2] > _ts[0][2]:
                (_ns, _ps, _ms, _ws, _ls), (_nf, _pf, _mf, _wf, _lf) = _ts
                _why_pace.append(f"{_ktv_nm} is {_wl(_wf, _lf)} and {_mg(_mf)} a game in their {_nf} fastest games ({_pf:.0f} "
                                 f"possessions), against {_wl(_ws, _ls)} and {_mg(_ms)} in their {_ns} slowest ({_ps:.0f})")
            _us_s = _pace_split(_pace_games(_ub, _uw)) if _uw is not None else None
            if _us_s and _us_s[0][2] > _us_s[1][2]:
                (_ns, _ps, _ms, _ws, _ls), (_nf, _pf, _mf, _wf, _lf) = _us_s
                _why_pace.append(f"We are {_wl(_ws, _ls)} and {_mg(_ms)} a game in our {_ns} slowest games ({_ps:.0f} possessions), "
                                 f"against {_wl(_wf, _lf)} and {_mg(_mf)} in our {_nf} fastest ({_pf:.0f})")
            _tO, _ntO = _ppp(_sit(_thO, r"^Transition")) if not _mc.empty else (None, 0)
            _aO, _ = _ppp(_thO) if not _mc.empty else (None, 0)
            if _tO is not None and _aO is not None and _ntO >= _KTV_MU_MIN_CLIPS and _tO > _aO:
                _why_pace.append(f"{_ktv_nm} scores {_fmt(_tO, _ntO)} in transition against {_aO:.2f} overall")
            # CONFIRMED CHANGE (12/6, item 20 of the Alma review: "Push the ball in transition" and "Slow the game down" were
            # both on the brief). ONE tempo key from both ends: how much better transition is than the half court for us
            # (our transition offense, their transition defense) and for them (their transition offense, our transition
            # defense), each pulled toward the team's average for small samples. Both gain -> run after our stops, sprint back
            # after our misses; only us -> push it; only them -> slow it down and get back. The pace reasons only ride with
            # the "slow it down" headline they support.
            _tU, _ntU = _ppp(_sit(_usO, r"^Transition")); _aU, _ = _ppp(_usO)
            _cc_ = _ktv_uww_card("Situation", r"^Transition$")      # (12/23) the Tempo card's own number
            if _cc_ and _cc_[1] >= _KTV_MU_MIN_CLIPS:
                _tU, _ntU = _cc_
            _tTD, _ntTD = _ppp(_sit(_thD, r"^Transition")); _aTD, _ = _ppp(_thD)
            _gain = lambda v, n, b: ((_ktv_shr(v, n, b) - b) if (v is not None and b is not None and n >= _KTV_MU_MIN_CLIPS)   # noqa: E731
                                     else None)
            _e_us = [x for x in (_gain(_tU, _ntU, _aU), _gain(_tTD, _ntTD, _aTD)) if x is not None]
            _e_th = [x for x in (_gain(_tO, _ntO, _aO), _gain(_tD, _ntD, _aD)) if x is not None]
            _g_us = sum(_e_us) / len(_e_us) if _e_us else 0.0
            _g_th = sum(_e_th) / len(_e_th) if _e_th else 0.0
            # CONFIRMED CHANGE (requested 12/29, the UW-River Falls review: "Run after our stops" at 0.92 allowed, "above their 0.86
            # average", when other teams allow 1.1). Transition beats the half court for everyone, so running is an edge only when
            # THEY don't get back better than other teams (KTV_GET_BACK_GAP 0.15). Getting back stays measured against their own
            # half court (a stop there turns a transition trip into a half-court one), plus half of what they add over others.
            _trb = {}
            try:
                _tap = _ktv_all_poss()
                _tap = _tap[uww_is_transition(_tap)]
                for _e_, _c_ in (("D", "defense_team"), ("O", "offense_team")):
                    _tx_ = _tap[_tap[_c_].astype(str) != str(_ktv_short)]["_pts"].dropna()
                    _trb[_e_] = float(_tx_.mean()) if len(_tx_) >= int(globals().get("KTV_OTHERS_MIN", 40)) else None
            except Exception as _tbe:
                _ktv_problems.append(f"Transition v other teams: {type(_tbe).__name__}: {_tbe}")
            _get_back = bool(_trb.get("D") is not None and _tTD is not None and _ntTD >= 30
                             and _tTD <= _trb["D"] - float(globals().get("KTV_GET_BACK_GAP", 0.15)))
            if _get_back:
                _g_us = 0.0
            if _trb.get("O") is not None and _tO is not None and _ntO >= 30:
                _g_th += 0.5 * (_tO - _trb["O"])
            globals()["_KTV_THEY_GET_BACK"] = _get_back
            _thr = float(globals().get("KTV_TEMPO_MIN_GAIN", 0.05))
            _tempo_head = ("Transition decides it: run after our stops, sprint back after our misses" if _g_us > _thr and _g_th > _thr
                           else "Push the ball in transition" if _g_us > _thr
                           else "Slow the game down and get back in transition" if _g_th > _thr else None)
            if _tempo_head:
                # CONFIRMED CHANGE (requested 12/7: "Also check these 3" -- Transition decides it, Get a shot up early in the shot clock, End
# of halves -- after "I need this to read closer to what we've been building lately" and "remove any of the statistics from the
# headlines. Keep those as the first bullet points.")
                # Two sentences, one per end, each with both teams in it; then who finishes theirs.
                _ab = lambda v, b: _ktv_dir(v, b)                             # (12/12) "the same as" on a tie   # noqa: E731
                _tl = []
                if _tU is not None and _ntU >= _KTV_MU_MIN_CLIPS and _tTD is not None and _ntTD >= _KTV_MU_MIN_CLIPS:
                    _sx = (f"We score {_tU:.2f} PPP in transition ({_ntU} Poss), {_ktv_against(_tU, _aU, 'our')}. "
                           f"{_ktv_nm} give up {_tTD:.2f} in transition ({_ntTD} Poss), {_ktv_against(_tTD, _aTD, 'their')}.")   # (12/19)
                    _ktv_links_at(_sx, [(f"in transition ({_ntU} Poss", _sit(_usO, "Transition")),
                                        (f"in transition ({_ntTD} Poss", _sit(_thD, "Transition"))], "Transition")
                    _tl.append(_sx)
                if _tO is not None and _ntO >= _KTV_MU_MIN_CLIPS and _tD is not None and _ntD >= _KTV_MU_MIN_CLIPS:
                    _oot = f" and {_trb['O']:.2f} for other teams" if _trb.get("O") is not None else ""
                    _sx = (f"{_ktv_nm} score {_tO:.2f} PPP in transition ({_ntO} Poss), {_ktv_against(_tO, _aO, 'their')}{_oot}. "
                           f"We give up {_tD:.2f} in transition ({_ntD} Poss), {_ktv_against(_tD, _aD, 'our')}.")   # (12/19)
                    _ktv_links_at(_sx, [(f"in transition ({_ntO} Poss", _sit(_thO, "Transition")),
                                        (f"in transition ({_ntD} Poss", _sit(_usD, "Transition"))], "Transition")
                    _tl.append(_sx)
                    _tx = _sit(_thO, "Transition")
                    _fw = _tx["player"].dropna().astype(str).value_counts() if "player" in _tx.columns else pd.Series(dtype=int)
                    _fw = _fw[~_fw.index.str.strip().str.lower().isin(_KTV_WITHIN_SKIP)]
                    # CONFIRMED CHANGE (2027-01-01, Corey: "Yes, let's do all of these"). "Bayramlar finishes the most -- find him
                    # first" went by count alone: he scored 0.73 PPP on the break, Havlik 1.53 and Thompson 1.67. The men to find are
                    # the ones who score on it: KTV_TR_MIN_TRIPS (8)+ trips at their team's transition rate or better, most points first.
                    _th2 = _ktv_tr_hurt(_tx, _tO, True)
                    if _th2:
                        _sf = (_ktv_and([f"{uww_surname(n_)} ({p_:.2f} PPP, {k_} Poss)" for n_, p_, k_, _ in _th2])
                               + f" {'hurts' if len(_th2) == 1 else 'hurt'} teams most on the break -- find {'him' if len(_th2) == 1 else 'them'} first.")
                        _ktv_links_at(_sf, [(f"{uww_surname(n_)} ({p_:.2f} PPP, {k_} Poss", d_) for n_, p_, k_, d_ in _th2], "Transition")
                        _tl.append(_sf)
                    elif len(_fw) and _fw.iloc[0] >= 3:
                        _sf = f"{uww_surname(_fw.index[0])} finishes the most{_ktv_share(int(_fw.iloc[0]), _ntO)} -- find him first."   # "<Sur> finishes the most" is matched by 87's coverage check   # (12/19)
                        _ktv_links_at(_sf, [(f"({int(_fw.iloc[0])} of {_ntO}", _tx[_tx["player"].astype(str) == _fw.index[0]])], "Transition")
                        _tl.append(_sf)
                    # CONFIRMED CHANGE (requested 12/29: the key named only Bayramlar, not Havlik, who gets to the rim on half of his)
                    try:
                        _fn1 = _fw.index[0] if len(_fw) else None
                        _rimx = re.compile(r"(?i)to basket|at rim|layup|dunk|putback|drop step|hook")
                        _rm = _tx.assign(_rim=_tx["synergy_string"].astype(str).map(
                            lambda d_: bool(_rimx.search(re.split(r"\s*>\s*(?=\d+ [A-Z][^>]*>)", d_)[-1]))))
                        _rm = _rm.groupby(_rm["player"].astype(str))["_rim"].agg(["sum", "count"])
                        _rm = _rm[(_rm["count"] >= 10) & (_rm["sum"] >= 0.5 * _rm["count"]) & (_rm.index != str(_fn1))
                                  & ~_rm.index.str.strip().str.lower().isin(_KTV_WITHIN_SKIP)].sort_values("sum", ascending=False).head(2)
                        if len(_rm):
                            _rp = [f"{uww_surname(n_)} ({int(r_['sum'])} of {int(r_['count'])} trips)" for n_, r_ in _rm.iterrows()]
                            _sr2 = f"{_ktv_and(_rp)} {'gets' if len(_rp) == 1 else 'get'} to the rim on the break: stop the ball early."
                            _ktv_links_at(_sr2, [(x_.rstrip(")"), _tx[_tx["player"].astype(str) == n_]) for x_, n_ in zip(_rp, _rm.index)], "Transition")
                            _tl.append(_sr2)
                    except Exception as _rme:
                        _ktv_problems.append(f"Transition rim runner: {type(_rme).__name__}: {_rme}")
                # (12/17, the Caltech review: "Push the ball in transition" carried "Caltech score 0.58 PPP in transition ... we
                # give up 1.04" -- the other end's sentence) a one-end tempo key keeps its own end's sentences
                if _tempo_head.startswith("Push"):
                    _tl = [x for x in _tl if x.startswith("We score")] or _tl
                if _tempo_head.startswith("Slow"):
                    _tl = [x for x in _tl if not x.startswith("We score")] or _tl
                if _tempo_head.startswith("Slow"):
                    _tl = [f"{_ktv_nm} plays at {TH['pace']:.0f} possessions a game, against {US['pace']:.0f} for us."] \
                        + [x + "." for x in _why_pace if "in transition" not in x] + _tl
                _tr_txt = " ".join(_tl)
                # CONFIRMED CHANGE (12/16, requested: "Build all of them" -- the Cal Lutheran KTV review: "Transition is on the wrong
                # card ... it's the first key on the Defense card. The run-after-stops half belongs on the Offense card."). When both
                # ends gain, the one tempo key becomes two, one per end, each on its own card: "Run after our stops" (Offense: our
                # transition offense against theirs) and "Sprint back after our misses" (Defense: their transition offense against
                # our transition defense, and who finishes theirs), each scored on its own end's gain. They can't contradict each
                # other the way "Push the ball" and "Slow it down" did (12/6). KTV_TEMPO_ONE_KEY = True keeps the single key.
                if _get_back and _tempo_head.startswith("Slow the game down"):
                    _tl2 = [x for x in _tl if not x.startswith("We score") and ("in transition" in x or " finishes the most" in x or " most on the break" in x or " to the rim on the break" in x)]
                    _ktv_add("\U0001f3c3", "Sprint back after our misses: stop their transition",
                             f"Transition from film, this season (all film, both tags): theirs {_g_th:+.2f} PPP",
                             " ".join(_tl2), "Data-Driven", "Defense", impact=_ktv_clip(0.15 + max(_g_th, 0) / 0.2),
                             confidence=_ktv_clip(min([n for n in (_ntO, _ntD) if n] or [0]) / 30.0))
                    _gbs = f"{_ktv_nm} give up {_tTD:.2f} PPP in transition ({_ntTD} Poss), {_ktv_vs_others(_trb['D'])}"
                    _ktv_links_at(_gbs, [(f"({_ntTD} Poss", _sit(_thD, "Transition"))], "Transition")
                    _ktv_add("\U0001f3c3", "Don't count on transition points: they get back", f"Transition from film, this season: "
                             f"{_tTD - _trb['D']:+.2f} PPP v what other teams allow on {_ntTD}",
                             _gbs + "." + (f" We score {_tU:.2f} on ours ({_ntU} Poss), so run when it is there, off turnovers most of all."
                                           if _tU is not None else ""), "Data-Driven", "Offense",
                             impact=_ktv_clip(0.10 + (_trb["D"] - _tTD)), confidence=_ktv_clip(_ntTD / 30.0))
                    _tempo_head = None
                _split = (bool(_tempo_head) and _tempo_head.startswith("Transition decides it") and len(_tl) >= 2
                          and not globals().get("KTV_TEMPO_ONE_KEY", False))
                if _split:
                    _off_l = [x for x in _tl if x.startswith("We score")]
                    # (2027-01-01) who to run through, and what to look for when the break isn't there (the coaches' "get a shot early")
                    try:
                        _tb2 = _ktv_tr_hurt(_sit(_usO, "Transition"), _tU, False)
                        if _tb2:
                            _sb2 = "Get it to " + _ktv_and([f"{uww_surname(n_)} ({p_:.2f} PPP, {k_} Poss)" for n_, p_, k_, _ in _tb2]) + " on the break."
                            _ktv_links_at(_sb2, [(f"{uww_surname(n_)} ({p_:.2f} PPP, {k_} Poss", d_) for n_, p_, k_, d_ in _tb2], "Our transition")
                            _off_l.append(_sb2)
                        _he = _usO[~uww_is_transition(_usO)]
                        _ee = _he[_he["shot_clock_situation"].astype(str).str.startswith("Early")] if "shot_clock_situation" in _he.columns else _he.iloc[0:0]
                        _eb = [z for z in _ktv_best_list(_ee, min_n=10, top=6) if z[0] in {uww_surname(str(p_)) for p_ in _ee["player"].dropna().unique()}][:1]
                        if _eb:
                            _se2 = f"If it isn't there, get {_eb[0][0]} an early look ({_eb[0][1]:.2f} PPP early in the half court, {_eb[0][2]} Poss)."
                            _ktv_links_at(_se2, [(f"{_eb[0][2]} Poss", _eb[0][3])], "Early in the half-court clock")
                            _off_l.append(_se2)
                    except Exception as _ofe:
                        _ktv_problems.append(f"Run after our stops, who: {type(_ofe).__name__}: {_ofe}")
                    _def_l = [x for x in _tl if not x.startswith("We score")]
                    _ev = (f"Transition from film, this season (all film, both tags): our gain {_g_us:+.2f} PPP, theirs {_g_th:+.2f}; "
                           f"pace from box scores ({TH['games']} of their games, {US['games']} of ours)")
                    _ktv_add("\U0001f3c3", "Run after our stops", _ev, " ".join(_off_l), "Data-Driven", "Offense",
                             impact=_ktv_clip(0.15 + max(_g_us, 0) / 0.2),
                             confidence=_ktv_clip(min([n for n in (_ntU, _ntTD) if n] or [0]) / 30.0))
                    _ktv_add("\U0001f3c3", "Sprint back after our misses: stop their transition", _ev, " ".join(_def_l),
                             "Data-Driven", "Defense",
                             impact=_ktv_clip(0.15 + max(_g_th, 0) / 0.2),
                             confidence=_ktv_clip(min([n for n in (_ntO, _ntD) if n] or [0]) / 30.0))
                    _tempo_head = None
                if _tempo_head:
                    _ktv_add("\U0001f3c3", _tempo_head,
                             f"Transition from film, this season (all film, both tags): our gain {_g_us:+.2f} PPP, theirs {_g_th:+.2f}; "
                             f"pace from box scores ({TH['games']} of their games, {US['games']} of ours)",
                             _tr_txt, "Data-Driven", ("Offense" if _tempo_head.startswith("Push") else
                                                      "Defense" if _tempo_head.startswith("Slow") else "Intangibles"),
                             impact=_ktv_clip(0.15 + (max(_g_us, 0) + max(_g_th, 0)) / 0.4),
                             confidence=_ktv_clip(min([n for n in (_ntU, _ntTD, _ntO, _ntD) if n] or [0]) / 30.0))
        # 4. Inside vs outside: what a two and a three are worth, for us and against them
        if None not in (US["v2"], US["v3"], TH_A["v2"], TH_A["v3"]):
            _g_them = (TH_A["v2"] - TH_A["v3"]) * 100
            _g_us = (US["v2"] - US["v3"]) * 100
            # (12/2, generalized) the headline names their base defense family, and its premise (the first bullet) is the
            # shared base-defense sentence -- for a zone or man-to-man team alike
            _fam = _ktv_def_family()
            _zone = {"zone": " against the zone", "man": " against man-to-man"}.get(_fam, "")
            _p3r_diff = abs(TH_A["p3r"] - US["p3r"]) >= _KTV_MATCHUP_GAP     # (12/2, rule A13) share of threes only when it differs
            _premise = (_ktv_base_def_sentence() + ". ") if _zone and _ktv_base_def_sentence() else ""
            _ktv_src(f"Teams shoot {TH_A['p3']:.1f}% from three and {TH_A['p2']:.1f}% inside the arc against {_ktv_nm}",
                     f"Box scores: {TH_A['games']} games of opponents against {_ktv_nm}")
            _ktv_src(f"We shoot {US['p3']:.1f}% from three and {US['p2']:.1f}% inside", f"Box scores: our {US['games']} games")
            _rs = (_premise + f"Teams shoot {TH_A['p3']:.1f}% from three and {TH_A['p2']:.1f}% inside the arc against {_ktv_nm}"
                   + (f" ({TH_A['p3r']:.0f}% of their shots are threes)" if _p3r_diff else "")
                   + f". We shoot {US['p3']:.1f}% from three and {US['p2']:.1f}% inside"
                   + (f" ({US['p3r']:.0f}% of our shots are threes)" if _p3r_diff else "") + ".")
            # (12/2) who and what scores best inside / against their defense
            _in, _in_def = [], []
            try:
                _ubp = _ub[_uw].copy()
                for _c in ("FGM", "FGA", "FG3M", "FG3A"):
                    _ubp[_c] = pd.to_numeric(_ubp[_c], errors="coerce")
                _pp = _ubp.groupby("player")[["FGM", "FGA", "FG3M", "FG3A"]].sum()
                _pp["a2"], _pp["m2"] = _pp["FGA"] - _pp["FG3A"], _pp["FGM"] - _pp["FG3M"]
                _pp = _pp[_pp["a2"] >= 15]
                _pp["p2"] = 100 * _pp["m2"] / _pp["a2"]
                _pp = _pp[_pp["p2"] >= US["p2"] + 5].sort_values("p2", ascending=False).head(3)
                for i, r in _pp.iterrows():
                    _in.append(_ktv_src(f"{uww_surname(str(i))} shoots {r['p2'] - US['p2']:.0f}% better ({r['p2']:.0f}%) than our "
                                        "team average inside the arc", f"Box scores: our {US['games']} games"))
                if _fam and not _mc.empty and "defense_faced" in _usO.columns:
                    _in_def = _ktv_best_within(_usO[_usO["defense_faced"].astype(str).str.contains(_fam, case=False, na=False)],
                                               {"zone": "against a zone", "man": "against man-to-man"}[_fam])
                    _in += _in_def
            except Exception:
                pass
            _rs = _rs + "".join(" " + _x + "." for _x in _in)
            # CONFIRMED CHANGE (requested 12/5, Alma: "I don't think that the header and bullet points 2,3 and 4 are actually
            # important because I'm not sure that we do anything different than what their previous opponents have done. And I'm
            # not sure that we are much better inside than outside. Alma plays Man-to-Man 99% of the time on defense, Twins Right
            # and Grunewald are the important bullet points here"). "Get the ball inside" now needs BOTH sides to be clearly
            # better inside -- KTV_INSIDE_MIN_GAP (10) points per 100 shots, for us AND against them (Alma: 15 against them, 10
            # for us -> 9.7, not written). When it is not written, the key is their base defense and what beats it:
            # "Against their man-to-man: run Twins Right, get Grunewald shots", premise + the best-within bullets only.
            _ig = float(globals().get("KTV_INSIDE_MIN_GAP", 10))
            if _g_them >= _ig and _g_us >= _ig:
                _ktv_mu_add(f"Get the ball inside before shooting threes{_zone}", _rs,
                            f"eFG% -- us: {50 * US['v2']:.0f}% on twos, {50 * US['v3']:.0f}% on threes; teams vs {_ktv_nm}: "
                            f"{50 * TH_A['v2']:.0f}% on twos, {50 * TH_A['v3']:.0f}% on threes", "Offense", _g_them, _g_us,
                            min(US["fg3a"], TH_A["fg3a"]))
            elif _g_them <= -_ig and _g_us <= -_ig:
                _ktv_mu_add(f"Let it fly from three{_zone}", _rs, "eFG%, twos vs threes, both sides"   # (12/6, item 33) one unit: a shot is eFG%, "Offense",
                            -_g_them, -_g_us, min(US["fg3a"], TH_A["fg3a"]))
            elif _zone and _in_def:
                _ktv_def_key(_fam, _premise, _in_def, _usO)
        # 10. Free throws, both ends (against our own normal, like the rebounding keys)
        _ftp = []
        try:
            _ubf = _ub[_uw].copy()
            for _c in ("FTA", "FGA"):
                _ubf[_c] = pd.to_numeric(_ubf[_c], errors="coerce")
            _pf = _ubf.groupby("player")[["FTA", "FGA"]].sum()
            _pf = _pf[_pf["FGA"] >= 20]
            _pf["r"] = 100 * _pf["FTA"] / _pf["FGA"]
            _pf = _pf[_pf["r"] >= US["ftr"] + 10].sort_values("r", ascending=False).head(3)
            _ftp = [f"{uww_surname(str(i))} gets {r['r'] - US['ftr']:.0f} more free throws per 100 shots ({r['r']:.0f}) than our "
                    "team average" for i, r in _pf.iterrows()]
        except Exception:
            pass
        # CONFIRMED CHANGE (12/6, item 40: '"Keep them off the line" (32 vs 30) ... the same "specific or nothing" rule'): a
        # free-throw key needs a real gap, KTV_FT_MIN_GAP (5) free throws per 100 shots, or names someone who gets there
        _ftg = float(globals().get("KTV_FT_MIN_GAP", 5))
        if abs(TH_A["ftr"] - US["ftr"]) >= _ftg or _ftp:
          _ktv_mu_add("Get to the free-throw line",
                    f"Teams get {TH_A['ftr']:.0f} free throws per 100 shots against {_ktv_nm}; we get {US['ftr']:.0f} against everyone."
                    + "".join(" " + _x + "." for _x in _ftp),
                    "Free-throw rate (FTA per 100 FGA), box scores", "Offense",
                    TH_A["ftr"] - US["ftr"], 0.0, TH["games"] * 10)
        if abs(TH["ftr"] - US_A["ftr"]) >= _ftg:
          _ktv_mu_add("Keep them off the free-throw line",
                    f"{_ktv_nm} gets {TH['ftr']:.0f} free throws per 100 shots; teams get {US_A['ftr']:.0f} against us.",
                    "Free-throw rate (FTA per 100 FGA), box scores", "Defense",
                    TH["ftr"] - US_A["ftr"], 0.0, TH["games"] * 10)
        # 11. Turnovers, both ends
        if None not in (TH["tov"], US_A["tov"], TH_A["tov"], US["tov"]) and \
                abs(TH["tov"] - US_A["tov"]) >= float(globals().get("KTV_TOV_MIN_GAP", 2.0)):   # (12/6, item 40) a real gap
            _ktv_mu_add("Force turnovers",
                        f"{_ktv_nm} turns it over on {TH['tov']:.1f}% of possessions; teams turn it over on {US_A['tov']:.1f}% against us.",
                        "Turnover rate, box scores", "Defense", TH["tov"] - US_A["tov"], 0.0, TH["games"] * 10)
            _tcb = []
            try:
                if not _mc.empty and "result" in _usO.columns:
                    _to = _usO.assign(_t=_usO["result"].astype(str).str.contains("turnover", case=False, na=False))
                    _base_to = 100 * _to["_t"].mean()
                    for _col, _lab in (("play_call", "Play calls"), ("player", "Players")):
                        _x = _to[~_to[_col].astype(str).str.strip().str.lower().isin(_KTV_WITHIN_SKIP)]
                        _gg = _x.groupby(_x[_col].astype(str))["_t"].agg(["mean", "count"])
                        _gg = _gg[(_gg["count"] >= 8) & (100 * _gg["mean"] <= _base_to - 5)].sort_values(["mean", "count"], ascending=[True, False]).head(2)
                        for i, r in _gg.iterrows():
                            _nm = uww_surname(str(i)) if _col == "player" else str(i)
                            _tcb.append(f"{_nm} turns it over {_base_to - 100 * r['mean']:.0f}% less ({100 * r['mean']:.0f}%) "
                                        "than our average")
            except Exception:
                pass
            _ktv_mu_add("Take care of the ball",
                        f"Teams turn it over on {TH_A['tov']:.1f}% of possessions against {_ktv_nm}; we turn it over on {US['tov']:.1f}%."
                        + "".join(" " + _x + "." for _x in _tcb),
                        "Turnover rate, box scores", "Offense", TH_A["tov"] - US["tov"], 0.0, TH["games"] * 10)

        # 3. Three-point shooters to close out on
        _obp = _ob[_ot].copy()
        for _c in ("FG3M", "FG3A"):
            _obp[_c] = pd.to_numeric(_obp[_c], errors="coerce")
        _sh = _obp.groupby("player")[["FG3M", "FG3A"]].sum()
        _sh = _sh[_sh["FG3A"] >= 10]
        _sh["pct"] = 100 * _sh["FG3M"] / _sh["FG3A"]
        _hot = _sh[_sh["pct"] >= (TH["p3"] or 0) + 8].sort_values("FG3A", ascending=False).head(3)
        if len(_hot) and TH["p3"] is not None and US_A["p3"] is not None:
            _names = [uww_surname(str(n)) for n in _hot.index]
            # CONFIRMED CHANGE (requested 12/5, "These need synergy edits"): both sentences open their plays in Synergy -- the
            # shooters' threes on film, and every three taken against us
            try:
                # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
                _s1 = (_ktv_and([f"{uww_surname(str(n))} makes {r['pct']:.0f}% of his threes ({int(round(r['pct'] * r['FG3A'] / 100))} of {int(r['FG3A'])})"
                                 for n, r in _hot.iterrows()]) + f", against {_ktv_nm}'s {TH['p3']:.0f}% as a team.")
                _s2 = f"Teams shoot {US_A['p3']:.1f}% from three against us."
                if not _mc.empty and "synergy_string" in _mc.columns:
                    _last = _mc["synergy_string"].astype(str).map(lambda d_: re.split(r"\s*>\s*(?=\d+ [A-Z][^>]*>)", d_)[-1])
                    _is3 = _last.str.contains("Long/3pt", na=False)
                    _who3 = _last.str.extract(r"^\s*\d+\s+([^>]+?)\s*>", expand=False).fillna("").map(_ktv_txt)
                    _hn = {_ktv_txt(n) for n in _hot.index}
                    _ktv_link(_s1, _mc[_is3 & _who3.isin(_hn) & _mc.index.isin(_thO.index)], f"Threes: {', '.join(_names)}")
                    _ktv_link(_s2, _mc[_is3 & _mc.index.isin(_usD.index)], "Threes against UW-Whitewater")
            except Exception as _l3e:
                _ktv_problems.append(f"Close-out key links: {type(_l3e).__name__}: {_l3e}")
            _ktv_mu_add(f"Close out on {' and '.join(_names) if len(_names) <= 2 else ', '.join(_names[:-1]) + ' and ' + _names[-1]} "
                        "at the three-point line",
                        _ktv_and([f"{uww_surname(str(n))} makes {r['pct']:.0f}% of his threes ({int(round(r['pct'] * r['FG3A'] / 100))} of {int(r['FG3A'])})"
                                  for n, r in _hot.iterrows()]) + f", against {_ktv_nm}'s {TH['p3']:.0f}% as a team.",
                        # (12/6, item 35: "The Dugener close-out key ends with our own 3P% versus theirs") how teams shoot threes
                        # against US is about our whole defense, not about him: it is in the key's evidence and its impact, not its
                        # reasoning
                        f"Season three-point lines from their box scores; teams shoot {US_A['p3']:.1f}% from three against us",
                        "Defense",
                        float((_hot["pct"].map(lambda v: v) - TH["p3"]).mean()),   # raw gap (12/1: no small-sample pull)
                        max(0.0, US_A["p3"] - TH["p3"]), float(_hot["FG3A"].sum()))
except Exception as _e:
    _ktv_problems.append(f"Data-Driven (matchup keys, box scores): {_e}")

try:
    # 6. Late-game fouling: who to foul and who not to, against their own free-throw shooting
    _lf = _ktv_load("uww_late_game_foul_list")
    if not _lf.empty and "opponent" in _lf.columns:
        _lf = _lf[(_lf["opponent"].astype(str) == str(_ktv_short)) & (~_lf.get("is_sample", pd.Series(False, index=_lf.index)).astype(str).str.lower().isin(["true", "1"]))]
        _lf = _lf.assign(_ft=pd.to_numeric(_lf["ft_pct"], errors="coerce"), _a=pd.to_numeric(_lf["fta"], errors="coerce"),
                         _m=pd.to_numeric(_lf["ftm"], errors="coerce"))
        _team_ft = 100 * _lf["_m"].sum() / _lf["_a"].sum() if _lf["_a"].sum() else None
        _lf = _lf[_lf["player"].map(_ktv_in_rotation)]              # (2027-01-01) never a man who isn't playing
        _foul = _lf[_lf["call"].astype(str).str.lower().str.startswith("foul")]
        _no = _lf[_lf["call"].astype(str).str.lower().str.startswith("do not")]
        if _team_ft is not None and (len(_foul) or len(_no)):
            # CONFIRMED CHANGE (12/6, requested: "When this is a Key To Victory, do not include any of those bullet points in the
            # card. Instead, just put their FT% after their names in the header"): "Late in games: foul St. Martin (25%), Dudas (44%)
            # and Guerrazzi (52%); don't foul Malpass (90%)". The card shows the header alone (87); the reasoning stays in the
            # All-keys table and the app.
            _lst = lambda d, j: (lambda xs: (", ".join(xs[:-1]) + f" {j} " + xs[-1]) if len(xs) > 1 else (xs[0] if xs else ""))(  # noqa: E731
                [uww_surname(str(r['player'])) for _, r in d.iterrows()])
            # CONFIRMED CHANGE (requested 12/7: "remove any of the statistics from the headlines. Keep those as the first bullet
            # points."). The FT% moved out of the header into the key's first line, which is all the card shows (87).
            # (12/19) one list per call: "Foul: Bryte 54% (27 of 50), ... · Don't foul: Rhoden 78% (29 of 37) · Team: 64%."
            _ftx = lambda d: ", ".join(f"{uww_surname(str(r['player']))} {r['_ft']:.0f}% ({int(r['_m'])} of {int(r['_a'])})"  # noqa: E731
                                       for _, r in d.iterrows())
            _ftl = " \u00b7 ".join(x for x in (("Foul: " + _ftx(_foul)) if len(_foul) else "",
                                               ("Don't foul: " + _ftx(_no)) if len(_no) else "",
                                               f"Team: {_team_ft:.0f}%") if x) + "."
            _h = "Late in games: " + "; ".join(x for x in (
                ("foul " + _lst(_foul, "and")) if len(_foul) else "",
                ("don't foul " + _lst(_no, "or")) if len(_no) else "") if x)
            _sel = pd.concat([_foul, _no])
            # (12/2) who is on the floor late and who ends their possessions then, from tagged film of close games
            _late = []
            try:
                _cl_on, _cl_all = _ktv_on_floor([], "off", us=False)
                if "game_situation" in _cl_all.columns:
                    _cl_all = _cl_all[_cl_all["game_situation"].astype(str).str.startswith("Clutch")]
                if len(_cl_all) >= _KTV_LU_MIN_POSS:
                    _lu_ = _cl_all["offense_lineup"].astype(str).str.lower()
                    # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
                    # one sentence for everyone on the list, most minutes late first, each name opening his possessions
                    _onl = []
                    for _, r in _sel.iterrows():
                        _on_ = _cl_all[_lu_.str.contains(re.escape(str(r["player"]).strip().lower()), regex=True)]
                        _onl.append((uww_surname(str(r["player"])), 100 * len(_on_) / len(_cl_all), _on_))
                    _onl.sort(key=lambda z: -z[1])
                    if _onl:
                        _frs = [f"{n} is on the floor {v:.0f}% of the time" if i_ == 0 else f"{n} {v:.0f}%" for i_, (n, v, _r) in enumerate(_onl)]
                        _sx = f"Late in close games ({len(_cl_all)} Poss), " + _ktv_and(_frs) + "."
                        _ktv_links_at(_sx, [(f_, z[2]) for f_, z in zip(_frs, _onl)], "Late in close games")
                        _late.append(_sx)
                    # CONFIRMED CHANGE (12/16, requested: "Build all of it" -- "who closes games for them" belongs in the late-game
                    # key). The five on the floor for most of their late, close possessions, when it is the same five on
                    # KTV_CLOSE_MIN_SHARE (25%)+ of them and at least 3: "They close with A, B, C, D and E (9 of 22)".
                    _fives = _cl_all["offense_lineup"].dropna().astype(str).map(
                        lambda l: tuple(sorted(x.strip() for x in l.split(",") if x.strip())))
                    _fives = _fives[_fives.map(len) == 5]
                    if len(_fives):
                        _fc = _fives.value_counts()
                        if int(_fc.iloc[0]) >= 3 and _fc.iloc[0] / len(_cl_all) >= float(globals().get("KTV_CLOSE_MIN_SHARE", 0.25)):
                            _cf5 = list(_fc.index[0])
                            _late.insert(0, _ktv_link(f"They close with {_ktv_and([uww_surname(x) for x in _cf5])} "
                                                      f"(on the floor together for {int(_fc.iloc[0])} of {len(_cl_all)}).",
                                                      _cl_all.loc[_fives[_fives == _fc.index[0]].index], "Their closing five"))
                    _fin = _cl_all["player"].dropna().astype(str).value_counts() if "player" in _cl_all.columns else pd.Series(dtype=int)
                    if len(_fin) and int(_fin.iloc[0]) >= 3:
                        _late.append(_ktv_link(f"Their late possessions end most with {uww_surname(_fin.index[0])} "
                                               f"({int(_fin.iloc[0])} of {len(_cl_all)}).",
                                               _cl_all[_cl_all["player"].astype(str) == _fin.index[0]],
                                               f"{uww_surname(_fin.index[0])} late in close games"))
            except Exception as _le:
                _ktv_problems.append(f"Late-game foul list (late lineups): {_le}")
            # (12/7) the free throws are in _ftl already -- the per-player free-throw sentences repeated them
            _ktv_mu_add(_h, _ftl + "".join(" " + x for x in _late),
                        "Late-game foul list (season free throws, shrunk toward the team for small samples)", "Personnel",
                        float((_sel["_ft"] - _team_ft).abs().mean()),   # raw gap (12/1: no small-sample pull)
                        0.0, float(_sel["_a"].sum()))
    # 17. End of halves: the defenders to attack in the 2-for-1 window
    _tf = _ktv_load("uww_two_for_one_attack")
    if not _tf.empty and "opponent" in _tf.columns:
        _tf = _tf[(_tf["opponent"].astype(str) == str(_ktv_short)) & (_tf["verdict"].astype(str) == "Attack")]
        _all_f = _ktv_load("uww_two_for_one_attack")
        _all_f = pd.to_numeric(_all_f[_all_f["opponent"].astype(str) == str(_ktv_short)]["fouls_per_40"], errors="coerce").mean()
        _tf = _tf.assign(_f=pd.to_numeric(_tf["fouls_per_40"], errors="coerce"),
                         _s=pd.to_numeric(_tf["late_share_pct"], errors="coerce"))
        # (12/6, item 42) a real edge: TWO_FOR_ONE_ATTACK_MIN_GAP (1.0) more fouls per 40 than their rotation (3.2 v 3.0 is none)
        _tf = _tf[_tf["_f"] >= (_all_f if pd.notna(_all_f) else 0) + float(globals().get("TWO_FOR_ONE_ATTACK_MIN_GAP", 1.0))
                  ].sort_values("_s", ascending=False).head(2)
        if len(_tf):
            _ktv_mu_add("End of halves: attack " + " and ".join(uww_surname(str(n)) for n in _tf["player"]),
                        "; ".join(f"{uww_surname(str(r['player']))} {r['_f']:.1f} fouls per 40, on the floor for {r['_s']:.0f}% of "
                                  "their end-of-half defense" for _, r in _tf.iterrows())
                        + (f", against {_all_f:.1f} fouls per 40 for their rotation." if pd.notna(_all_f) else "."),
                        "Two-for-one table (uww_two_for_one_attack)", "Personnel",
                        float((_tf["_f"] - (_all_f if pd.notna(_all_f) else 0)).mean()) * 4, 0.0, 12)
except Exception as _e:
    _ktv_problems.append(f"Data-Driven (matchup keys, late game): {_e}")


rebound_summary = pd.DataFrame(_reb_summary_rows, columns=["metric", "value", "paired", "player", "count"])
rebound_summary.insert(0, "opponent", _ktv_short)
rebound_summary.to_csv(os.path.join(APP_DATA_DIR, "uww_rebound_summary.csv"), index=False)

# ========================================================================================================
# KEY PRIORITY MODEL -- which keys make the printed brief (requested: "only the most important KTV").
# Every key still goes to uww_ktv_keys.csv and the app; this only decides what the brief prints.
#
#   priority_score (0-100) = source points      (0-30)  who says so: staff > computed > context
#                          + 40 x impact        (0-40)  how big the edge is, from the generator's numbers
#                          + 15 x confidence    (0-15)  how much data backs it
#                          + action points      (0-15)  an instruction beats a description
#
# The brief shows keys scoring min_score or more, best first, up to max_keys; if fewer than min_keys
# clear the bar it fills up to min_keys with the next best, so the brief is never empty. Only one key
# per topic (e.g. one rebounding key), and placeholders ("no data yet") are never shown.
# CONFIRMED CHANGE (requested: "Allow the most important 7 keys to victory on the scouting briefs"): max_keys 6 -> 7
KTV_BRIEF_RULES = {
    "min_score": 55,
    "max_keys": 7,
    "min_keys": 3,
    "source_points": {"Keys to Victory": 30, "Coach Notes": 26, "Data-Driven": 20, "Lineup Scouting": 18,
                      "Game Plan": 16, "Team Strengths": 14,
                      # (12/6, item 36) a player's Key tendency on the KTV list: computed from film, like Data-Driven
                      "Player Tendencies": 20},
    "default_impact": 0.5,
    "default_confidence": 0.5,
    "staff_sources": ("Keys to Victory", "Coach Notes"),   # written by the staff for THIS game
}

_KTV_ACTION_VERBS = ("feature", "attack", "take away", "call", "counter", "finish", "send", "box", "crash",
                     "limit", "stop", "deny", "force", "push", "slow", "run", "keep", "get", "make", "focus",
                     "monitor", "pressure", "control", "win", "contain", "protect", "defend", "switch", "trap",
                     "help", "close", "contest", "execute", "value", "take care", "rebound", "play",
                     "be ready", "late in games", "end of halves", "let it fly", "score", "handle", "don't allow",
                     "sprint", "stick with", "lean on", "neutralize", "go to", "funnel", "know")


def _ktv_num(v, default):
    try:
        v = float(v)
        return default if pd.isna(v) else max(0.0, min(1.0, v))
    except (TypeError, ValueError):
        return default


# CONFIRMED CHANGE (requested 12/4: "I would argue that these two do not actually 'Tell us what to do'. I believe that those need
# to be held for when there is a specific play call, action, player to use, etc. instead of just telling us something like 'take
# better shots'."). The +15 "tells us what to do" part of a key's score now needs an instruction that NAMES something to use or
# stop: a player, a play call / look, an action (ball screen, handoff, post-up, cut, drive ...), a lineup or combo, or a specific
# situation or scheme (inbounds, after timeouts, their zone or press). Found in the key's headline and reasoning. An instruction
# that names nothing ("Close the shot-quality gap", "Win the turnover battle", "Slow the game down") is a general instruction and
# scores like a description (+8). Staff keys follow the same rule. 87's score breakdown reads the same function.
# CONFIRMED CHANGE (2027-01-01, Corey: "Yes, let's do all of these" -- the coaches' own top keys scored under others). "Sprint back
# after our misses", "Run after our stops", "Get a shot up early in the shot clock" and "Stick with our ball-screen coverage" each name
# the situation to use: transition, the shot clock and a coverage now count, and "sprint" / "stick with" are instructions.
_KTV_SPEC_RX = re.compile(
    r"ball[- ]screens?|pick[- ]and[- ](roll|pop)|\bp&r\b|\bdho\b|hand ?offs?|post-?ups?|\bcuts?\b|\bcutters?\b|\bdrives?\b|drive to|"
    r"spot-?ups?|isolation|\biso\b|off[- ]ball screens?|off screens?|down screens?|stagger|flare|back ?screens?|roll man|"
    r"\bblob\b|\bslob\b|inbounds|after[- ]timeouts?|out of (our )?timeouts|\bpress(es)?\b|\btraps?\b|\bzones?\b|2-3|1-3-1|"
    r"\btransition\b|after our (?:stops|misses)|shot clock|\bcoverage\b|man-to-man|\bhedge\b|\bswitch(es)?\b|lineups?|\bcombos?\b|\btrios?\b|\bthis five\b|counter with|play calls?:|\blook:", re.I)
_KTV_SPEC_NAMES = {}


def _ktv_spec_names():
    """Players' surnames and full names (both teams) and the play calls on film, matched with their capitals."""
    if _KTV_SPEC_NAMES:
        return _KTV_SPEC_NAMES
    names, calls = set(), set()
    for t_, c_ in (("uww_live_rosters", "name"), ("uww_opponent_rosters", "name"), ("uww_pbp_box_score", "player"),
                   ("uww_opponent_prior_games_box_score", "player")):
        try:
            d_ = _ktv_load(t_)
            if not d_.empty and c_ in d_.columns:
                for n_ in d_[c_].dropna().astype(str):
                    n_ = re.sub(r"\s+", " ", n_).strip()
                    if not n_ or n_.upper() in ("TEAM", "NAN") or "whitewater" in n_.lower():
                        continue
                    parts = [p for p in re.split(r"[ ,]+", n_) if p]
                    names.add(n_.title() if n_.isupper() else n_)
                    if len(parts) >= 2:
                        sur = parts[-1] if parts[-1].lower().rstrip(".") not in ("jr", "sr", "ii", "iii", "iv") else parts[-2]
                        if len(sur) >= 3:
                            names.add(sur.title() if sur.isupper() else sur)
        except Exception:
            pass
    try:
        pc = _ktv_load("uww_play_calls")
        if not pc.empty and "play_call" in pc.columns:
            vc = pc["play_call"].dropna().astype(str).str.strip().value_counts()
            calls = {c for c, n in vc.items() if n >= 2 and len(c) >= 3 and not _ktv_is_generic(c)}
    except Exception:
        pass
    _KTV_SPEC_NAMES["names"] = names
    _KTV_SPEC_NAMES["calls"] = calls
    return _KTV_SPEC_NAMES


def ktv_names_something(row):
    """What specific thing the key names ('' when nothing): a player, a play call, or an action / situation / lineup."""
    txt = f"{row.get('headline') or ''} {row.get('reasoning') or ''}"
    txt = "" if txt.strip().lower() in ("nan", "nan nan") else txt
    txt = re.sub(r"From the numbers:[^.]*\.?", "", txt)     # (12/10) a pointer to another key is not this key naming it
    m = _KTV_SPEC_RX.search(txt)
    if m:
        return m.group(0).strip()
    sn = _ktv_spec_names()
    for c in sorted(sn.get("calls", ()), key=len, reverse=True):
        if re.search(r"(?<![A-Za-z])" + re.escape(c) + r"(?![A-Za-z])", txt):
            return c
    for n_ in sorted(sn.get("names", ()), key=len, reverse=True):
        if re.search(r"(?<![A-Za-z])" + re.escape(n_) + r"(?![A-Za-z])", txt):
            return n_
    return ""


# CONFIRMED CHANGE (2027-01-01, same request): "Win the turnover battle" / "Close the offensive-rebounding gap" are results, not
# plans -- they took the top two Offense spots over "Run after our stops". Such a computed key gets no action points and the
# coaches' bonus only once.
_KTV_RESULT_RX = re.compile(r"^(?:win|close) the .*\b(?:battle|gap)\b", re.I)


def ktv_action_points(row):
    """(points, how it is said) for the 'what it tells us' part of a key's score."""
    source = str(row.get("source") or "")
    headline = str(row.get("headline") or "").strip().lower()
    staff = source in KTV_BRIEF_RULES["staff_sources"]
    if not staff and _KTV_RESULT_RX.search(headline):
        return 0, "A result to win, not something to do"
    if staff or headline.startswith(_KTV_ACTION_VERBS):
        what = ktv_names_something(row)
        if what:
            return 15, f"It tells us what to do, and names it ({what})"
        return 8, "A general instruction -- no player, play call or action named"
    return 8, "It describes them"


def ktv_priority(row):
    """0-100 importance score for one key (a dict or DataFrame row)."""
    R = KTV_BRIEF_RULES
    source = str(row.get("source") or "")
    headline = str(row.get("headline") or "").strip().lower()
    staff = source in R["staff_sources"]
    src_pts = R["source_points"].get(source, 12)
    impact = _ktv_num(row.get("impact"), R["default_impact"])
    confidence = _ktv_num(row.get("confidence"), 1.0 if staff else R["default_confidence"])
    action = ktv_action_points(row)[0]          # (12/4) +15 only when it names a player, play call or action
    _sb = pd.to_numeric(row.get("staff_bonus"), errors="coerce")
    _sb = 0.0 if pd.isna(_sb) else float(_sb)
    return round(min(100.0, src_pts + 40 * impact + 15 * confidence + action + _sb), 1)


def ktv_topic(headline):
    """Keys on the same subject compete for one spot on the brief. CONFIRMED CHANGE (12/1, "You do your best at grouping
    them"): the same topics 87 merges on, plus the side (our offense / our defense), so an offense key and a defense key on
    one subject ("Get the ball inside before shooting threes" / "Close out at the three-point line") never knock each
    other off the brief."""
    h = str(headline or "").lower().strip()
    t = None
    # (12/4) a headline that names the zone is about the zone first: "BALL MOVEMENT & PAINT TOUCHES v. ZONE" is how to attack
    # their zone, not a paint key -- it had given the coaches' bonus to "Don't allow Olivet to drive to the basket"
    # (12/6) the seven situation keys are their own subjects, with their side where it has one
    for pat, name in ((r"^late and close:", "clutch"), (r"^after timeouts:", "timeouts"), (r"^(baseline|sideline) inbounds:", "inbounds"),
                      (r"^late and close, (take|be ready|.* get better)", "clutch|def"), (r"^late and close, go to", "clutch|off"),
                      (r"^be ready for their .*press$", "their-press|off"),
                      (r"^jump on them early: .* start|^weather their start|^start (games|halves|the second half) faster", "starts"),
                      (r"^answer their runs|give up runs$", "runs"),
                      (r"fall behind|get up (by )?\d", "margin"), (r"\bbonus\b", "bonus"),
                      (r"^rest edge|^manage our legs|long layoff|shake off the layoff", "rest"),
                      (r"^defend their inbounds", "inbounds|def"), (r"^score out of inbounds", "inbounds|off")):
        if re.search(pat, h):
            return name
    for pat, name in ((r"better shots against|take worse shots", "shot-selection"),    # (12/5) their own subject
                      (r"\bzone\b|shooting threes|let it fly", "zone"),
                      (r"shot-quality|shot quality|field-goal|\befg", "shooting"),
                      (r"drive to the (basket|rim)|\bpaint\b|\bblocks?\b|rim protection", "paint"), (r"rebound|box[- ]?out|\bglass\b|crash", "rebounding"),
                      (r"free[- ]throw|\bfts?\b", "free-throws"),
                      (r"close out|three-point|3-point|\bthrees?\b", "perimeter"), (r"shot clock|early offense", "shot-clock"),
                      (r"after-timeout|our timeouts|\bato\b", "timeouts"), (r"slow the game|\btempo\b|\bpace\b|transition", "tempo"),
                      (r"inbounds", "inbounds"), (r"high-volume (actions|looks)", "their-actions"),
                      (r"ball movement|unselfish|passing|\bassists?\b|extra pass", "ball-movement"),
                      (r"pressure|turnover|turn it over|take care of the ball|\bpress\b|\bsteals?\b", "pressure")):
        if re.search(pat, h):
            t = name
            break
    if t is None:
        if h.startswith("feature the"):
            return "our-trio"
        if h.startswith("counter with"):
            return "our-five"
        if h.startswith("attack") and ("lineup" in h or "combo" in h):
            return "their-lineups"
        return None
    off = re.search(r"attack the|attack their|get a shot up|our timeouts|take care of the ball|handle their press|break their press|be prepared for when they run|be ready for their [a-z&\s-]*press|beat their|go at their bigs|better shots against|"
                    r"get to the free|push the ball|score out of|get the ball inside|let it fly|crash the|feature our|call our", h)
    dfn = re.search(r"defend |keep them|be ready for their|slow the game|force turnovers|pressure them|close out|take worse shots|"
                    r"don.t allow|take away|funnel|box[- ]?out|late in games", h)
    return t + ("|off" if off and not dfn else "|def" if dfn and not off else "")


def ktv_select_for_brief(keys):
    """The keys the printed brief shows, best first, with brief_rank 1..N."""
    R = KTV_BRIEF_RULES
    if keys is None or keys.empty:
        return keys
    k = keys.copy()
    k["priority_score"] = k.apply(ktv_priority, axis=1)
    if "brief_eligible" in k.columns:
        k = k[~k["brief_eligible"].astype(str).str.strip().str.lower().isin({"false", "0", "no"})]
    k = k.sort_values("priority_score", ascending=False, kind="stable")
    k["_topic"] = k["headline"].apply(ktv_topic)
    k = pd.concat([k[k["_topic"].isna()], k[k["_topic"].notna()].drop_duplicates("_topic")])
    k = k.sort_values("priority_score", ascending=False, kind="stable")
    shown = k[k["priority_score"] >= R["min_score"]].head(R["max_keys"])
    if len(shown) < R["min_keys"]:
        shown = k.head(R["min_keys"])
    shown = shown.drop(columns="_topic")
    shown["brief_rank"] = range(1, len(shown) + 1)
    # CONFIRMED CHANGE (requested 11/14: "Keys to Victory that connect"). A staff key tied to a data key (see "Linked data
    # key" below) that is ALSO printed on the brief points at it ("see key 1: ...") instead of repeating its sentence.
    if "evidence" in shown.columns:
        _rank_of = {str(h): int(r) for h, r in zip(shown["headline"], shown["brief_rank"])}
        for _i, _r in shown.iterrows():
            _m = re.match(r"Linked data key: (.+)$", str(_r.get("evidence") or "").strip())
            if _m and _m.group(1) in _rank_of:
                shown.at[_i, "reasoning"] = f"see key {_rank_of[_m.group(1)]}: {_m.group(1)}"
    return shown


# ========================================================================================================
# CONFIRMED CHANGE (requested 11/14: "Sample-size honesty" and "Keys to Victory that connect ... each key could carry
# its 'how' from the tagged data"). Three passes over the keys built above, before they are scored:
#
#   1. SAMPLE. Key 2 of the Ripon brief read "Measured across 19 comparable opponent unit(s), 40 min this season" --
#      that was ONE game (every unit Carroll played), and "their worst net-rating units with real minutes this season"
#      was Ripon's one game. A computed key (Data-Driven / Lineup Scouting) built on fewer than READ_MIN_GAMES games
#      (the same number section 85 uses for player reads) now ends with "Small sample: 1 game." and its confidence is
#      scaled by games / READ_MIN_GAMES, so it drops in the order. Whose games: ours for "Counter with / Feature the /
#      Call our best set", the opponent's for the rest; for a set key, the games with tagged film.
#   2. HOW. "Take away their go-to set" said what to take away but not what has worked. The offense table already has
#      every coverage played against each play call with its PPP (uww_offense_breakdown, level "coverage"); the set
#      keys now end with it: "On film, Switch on the ball screen held it to 0.50 PPP (4 trips); Drop gave up 1.50 (2)."
#      A coverage needs KTV_HOW_MIN_POSS trips to be named; every coverage goes in the key's evidence for the app.
#   3. STAFF KEYS. The staff's keys ("DOMINATE THE GLASS") print with no reason. When a computed key is about the same
#      thing (rebounding, the paint, transition, threes, screens, turnovers, fouls), the staff key carries it: "From the
#      numbers: ...". Its evidence says which key ("Linked data key: ..."). The staff's headline is never changed.
KTV_HOW_MIN_POSS = int(globals().get("KTV_HOW_MIN_POSS", 2) or 2)
_KTV_MIN_GAMES = int(globals().get("READ_MIN_GAMES", 3) or 3)
_KTV_OURS = ("counter with", "feature the", "call our best set", "go to our best play call")
_KTV_SET_KEYS = ("take away their go-to set:", "know their best set:", "call our best set:",
                  "take away their go-to play call:", "take away their go-to play calls:", "know their best play call:",
                  "take away their best play call:", "live with their go-to play call:",
                  "go to our best play call:")
_KTV_LINK_TOPICS = (
    ("rebounding", r"rebound|\bglass\b|box[- ]?out|second[- ]chance|\bcrash"),
    ("paint", r"\bpaint\b|\bbasket\b|\brim\b|\bdrives?\b|\binside\b|\btouches\b"),
    ("zone", r"\bzones?\b|2-3|1-3-1|3-2"),
    ("transition", r"transition|\btempo\b|\bpace\b|fast ?break|sprint back|get back\b|run after"),   # (12/16) "SPRINT BACK & COMMUNICATE!!!"
    ("threes", r"\bthrees?\b|\b3'?s\b|3-point|perimeter|c&s|close ?outs?"),
    ("screens", r"screen|\bdho\b|hand-?offs?"),
    ("turnovers", r"turnover|take care of|(?<!keep the )\bpressure\b|\bpress\b|deflection|value the (?:basket)?ball|protect the ball|ball security"),   # (12/17) "VALUE THE BASKETBALL"     # (12/10) any "pressure" ("DEFENSIVE PRESSURE & ...")
    ("fouls", r"free throws?|\bfouls?\b|\bft line\b|\bfts?\b"),
)


def _ktv_team_box(ours):
    """(12/10) per-game team numbers from the box scores, this season: {fta, fta_a, to, to_f, p3, p3_a} -- ours from our box
    scores, theirs from their games; "_a" / "_f" is what the other team did in those games."""
    try:
        b = _ktv_load("uww_pbp_box_score" if ours else "uww_opponent_prior_games_box_score")
        if b.empty or not {"team", "game_date"} <= set(b.columns):
            return {}
        mine = b["team"].astype(str).str.contains("Whitewater", case=False, na=False) if ours else (b["team"].astype(str) == str(_ktv_short))
        b = b.assign(_m=mine)
        for c_ in ("FTA", "FGA", "TO", "FG3M", "FG3A"):
            b[c_] = pd.to_numeric(b.get(c_), errors="coerce").fillna(0)
        g = b[b["game_date"].isin(b[b["_m"]]["game_date"])].groupby(["game_date", "_m"])[["FTA", "TO", "FG3M", "FG3A"]].sum()
        if g.empty:
            return {}
        m_, o_ = g.xs(True, level="_m"), g.xs(False, level="_m")
        return {"fta": m_["FTA"].mean(), "fta_a": o_["FTA"].mean(), "to": m_["TO"].mean(), "to_f": o_["TO"].mean(),
                "p3": 100 * m_["FG3M"].sum() / max(m_["FG3A"].sum(), 1), "p3_a": 100 * o_["FG3M"].sum() / max(o_["FG3A"].sum(), 1)}
    except Exception:
        return {}


_KTV_RIM_RX = r"\bto basket\b|\bat basket\b|>\s*basket\b|\bat rim\b|layup|dunk|putback|put back|drop step|\bhook\b"


def _ktv_rim_line(category):
    """CONFIRMED CHANGE (12/15, the Cal Lutheran brief review: "Attack them INSIDE" printed as a bare headline). A coaches' key
    about the paint with no reason of its own and no computed key on its end gets one line of rim shooting, both teams, from
    the Synergy strings of every clip on file this season: on an Offense key how teams finish at the rim against them and how
    we do; on a Defense key how they finish and how teams do against us. "" when either side has under 20 rim attempts."""
    try:
        d = _ktv_pool_plus(_ktv_this_season(_ktv_load("uww_play_calls")))        # (12/17) + their Synergy-only games
        if d.empty or not {"synergy_string", "offense_team", "defense_team"} <= set(d.columns):
            return ""
        if "scouted_opponent" in d.columns:
            d = d[d["scouted_opponent"].astype(str) == str(_ktv_short)]
        if "skipped" in d.columns and _skip_drops():
            d = d[d["skipped"].astype(str).str.lower() != "true"]
        sy = d["synergy_string"].astype(str)
        last = sy.map(lambda s_: re.split(r"\s*>\s*(?=\d+ [A-Z][^>]*>)", s_)[-1].lower())
        rim = last.str.contains(_KTV_RIM_RX, regex=True, na=False)
        mk, ms = last.str.contains(r"\bmake \d", regex=True, na=False), last.str.contains(r"\bmiss \d", regex=True, na=False)
        d = d.assign(_rim=rim & (mk | ms), _mk=mk)
        ww = lambda c: d[c].astype(str).str.contains("Whitewater", case=False, na=False)   # noqa: E731
        th = lambda c: d[c].astype(str) == str(_ktv_short)                                    # noqa: E731
        def _r(m):
            x = d[m & d["_rim"]]
            return (int(x["_mk"].sum()), len(x))
        if str(category) == "Defense":
            a_, b_ = _r(th("offense_team")), _r(ww("defense_team"))
            s1, s2 = f"{_ktv_nm} make", "teams make"
            tail = " against us"
        else:
            a_, b_ = _r(th("defense_team")), _r(ww("offense_team"))
            s1, s2 = f"teams make", "we make"
            tail = ""
        if a_[1] < 20 or b_[1] < 20:
            return ""
        # (12/16) only when it shows an edge: their number at the rim at least KTV_RIM_EDGE_PTS (4) points off every team's
        # rate in this file ("teams make 55% against Cal Lutheran, and we make 54%" supported nothing)
        _all = d[d["_rim"]]
        _base = 100 * _all["_mk"].mean() if len(_all) else None
        if _base is None or 100 * a_[0] / a_[1] - _base < float(globals().get("KTV_RIM_EDGE_PTS", 4.0)):
            return ""
        first = (f"{s1} {100 * a_[0] / a_[1]:.0f}% against {_ktv_nm} ({a_[0]} of {a_[1]})" if str(category) != "Defense"
                 else f"{s1} {100 * a_[0] / a_[1]:.0f}% ({a_[0]} of {a_[1]})")
        return f"At the rim: {first}, and {s2} {100 * b_[0] / b_[1]:.0f}%{tail} ({b_[0]} of {b_[1]})."
    except Exception as e:
        _ktv_problems.append(f"rim line: {e}")
        return ""


def _ktv_closeout_line():
    """(2027-01-01, Corey: "Yes, let's do all of these") What our drives off the catch -- Synergy "Spot-Up > Drives ..." -- have
    scored, who is best at it, and what the opponent gives up there, for a coaches' key about attacking closeouts."""
    try:
        S = _ktv_mk_sides()
        rx = r"Spot-Up\s*>\s*Drives"
        f = lambda d: d[d["synergy_string"].astype(str).str.contains(rx, regex=True, na=False)]      # noqa: E731
        u, t = f(S["ourO"]), f(S["theyD"])
        if len(u) < 15:
            return ""
        v = u["player"].fillna("").astype(str).str.strip()
        g = u.groupby(v)["_pts"].agg(["mean", "count"])
        g = g[(g["count"] >= 8) & (g["mean"] >= u["_pts"].mean() + 0.10)].sort_values("mean", ascending=False).head(1)
        s = f"Driving a closeout we score {u['_pts'].mean():.2f} PPP ({len(u)} Poss)"
        pr = [(f"({len(u)} Poss", u)]
        o = f((globals().get("_KTV_MK_OTH") or {}).get("ourO", S["ourO"].iloc[0:0]))
        if len(o) >= int(globals().get("KTV_OTHERS_MIN", 40)):
            s += f", {_ktv_vs_others(float(o['_pts'].mean()))}"
        if len(t) >= 15:
            s += f"; {_ktv_nm} give up {t['_pts'].mean():.2f} ({len(t)} Poss)"
            pr.append((f"({len(t)} Poss", t))
        if len(g):
            s += f"; {uww_surname(g.index[0])} is our best at it ({g['mean'].iloc[0]:.2f} PPP, {int(g['count'].iloc[0])} Poss)"
            pr.append((f"PPP, {int(g['count'].iloc[0])} Poss", u[v == g.index[0]]))
        _ktv_links_at(s, pr, "Driving a closeout")
        return s + "."
    except Exception as _cle:
        _ktv_problems.append(f"closeout line: {type(_cle).__name__}: {_cle}")
        return ""


def _ktv_staff_numbers(headline, category=""):
    """CONFIRMED CHANGE (requested 12/10: "Yes, build all of these." -- the Intangibles review)
    A coaches' key written with no reason ("WIN: REBOUNDS, FTs, & TURNOVERS!!") gets one line of team numbers per subject it
    names, both teams, in the order it names them -- instead of borrowing a whole computed key that is printed elsewhere."""
    h = str(headline or "")
    us, th, orb = _ktv_team_box(True), _ktv_team_box(False), _ktv_box_orb()
    out = []
    for name, rx in _KTV_LINK_TOPICS:
        m_ = re.search(rx, h.lower())
        if not m_:
            continue
        s = ""
        if name == "threes" and re.search(r"attack\w*.*close ?outs?|close ?outs? attack", h.lower()):
            s = _ktv_closeout_line()               # (2027-01-01) attacking a closeout is a drive off the catch, not our 3P%
            if s:
                out.append((m_.start(), s))
                continue
        if name == "rebounding" and orb.get("their_orb") is not None and orb.get("our_orb") is not None:
            s = (f"Rebounding: {_ktv_nm} get back {orb['their_orb']:.0f}% of their misses (teams get {orb['their_allowed']:.0f}% against "
                 f"them), and we get back {orb['our_orb']:.0f}% of ours ({orb['our_allowed']:.0f}% against us).")
        elif name == "fouls" and us and th:
            s = (f"Free throws: we take {us['fta']:.1f} a game and give up {us['fta_a']:.1f}; {_ktv_nm} take {th['fta']:.1f} and "
                 f"give up {th['fta_a']:.1f}.")
        elif name == "turnovers" and us and th:
            s = (f"Turnovers: we turn it over {us['to']:.1f} times a game and force {us['to_f']:.1f}; {_ktv_nm} turn it over "
                 f"{th['to']:.1f} and force {th['to_f']:.1f}.")
        elif name == "paint":
            s = _ktv_rim_line(category)
            # (12/16, the Cal Lutheran KTV review) attacking the paint on offense is how we get to the line: the four-factor
            # free-throw edge, both teams, when it is ours
            _ff = (globals().get("_KTV_FF") or {}).get("FTR") if isinstance(globals().get("_KTV_FF"), dict) else None
            if str(category) != "Defense" and _ff and _ff.get("net", 0) > 0:
                _raw = (globals().get("_KTV_FF") or {}).get("_raw")
                _ftl = (f"Getting inside gets us to the line: we take {_raw[0]['FTR']:.0f} free throws per 100 shots and "
                        f"{_ktv_nm} allow {_raw[3]['FTR']:.0f}; {_ktv_nm} take {_raw[2]['FTR']:.0f} and we allow {_raw[1]['FTR']:.0f}."
                        if _raw else f"Getting inside gets us to the line: {_ff['cu']:.0f} v {_ff['ct']:.0f} free throws expected here.")
                s = (s + " " + _ftl).strip() if s else _ftl
        elif name == "threes" and us and th:
            s = (f"Threes: we shoot {us['p3']:.0f}% and allow {us['p3_a']:.0f}%; {_ktv_nm} shoot {th['p3']:.0f}% and allow "
                 f"{th['p3_a']:.0f}%.")
        if s:
            out.append((m_.start(), s))
    return [s for _p, s in sorted(out)]


def _ktv_link_topics(text):
    t = str(text or "").lower()
    return {name for name, rx in _KTV_LINK_TOPICS if re.search(rx, t)}


def _ktv_sample_games():
    """Games behind the computed keys: {"uww", "opp", "uww_film", "opp_film"} -> a count, or None when unknown."""
    g = {"uww": None, "opp": None, "uww_film": None, "opp_film": None}
    try:
        if _ktv_stints is not None and not _ktv_stints.empty and "game_date" in _ktv_stints.columns:
            g["uww"] = int(_ktv_stints["game_date"].nunique())
        bx = _ktv_load("uww_opponent_prior_games_box_score")
        if not bx.empty and {"team", "game_date"} <= set(bx.columns) and _ktv_short:
            n = int(bx[bx["team"].astype(str) == str(_ktv_short)]["game_date"].nunique())
            g["opp"] = n or None
        if g["opp"] is None and _ktv_opp_lu is not None and "GP" in _ktv_opp_lu.columns and not _ktv_opp_lu.empty:
            g["opp"] = int(_ktv_opp_lu["GP"].max()) or None
        pc = _ktv_load("uww_play_call_summary")
        if not pc.empty and {"side", "games", "scouted_opponent"} <= set(pc.columns) and _ktv_short:
            pc = pc[pc["scouted_opponent"].astype(str) == str(_ktv_short)]
            for side, key in (("UWW", "uww_film"), ("Opponent", "opp_film")):
                v = pd.to_numeric(pc[pc["side"] == side]["games"], errors="coerce").max()
                g[key] = int(v) if pd.notna(v) and v > 0 else None
    except Exception as e:
        _ktv_problems.append(f"sample games: {e}")
    return g


def _ktv_set_coverages(name, ours):
    """Every coverage played against one play call, from the offense table: [(kind, coverage, possessions, ppp)]."""
    ob = _ktv_load("uww_offense_breakdown")
    need = {"team", "perspective", "level", "label", "possessions", "ppp", "order"}
    if ob.empty or not need <= set(ob.columns) or not _ktv_short:
        return []
    if "scouted_opponent" in ob.columns:
        ob = ob[ob["scouted_opponent"].astype(str) == str(_ktv_short)]
    ob = ob[ob["perspective"].astype(str) == ("UWW" if ours else "Opponent")].sort_values("order")
    key = lambda s: re.sub(r"[^a-z0-9#]+", "", str(s).lower())      # noqa: E731
    agg, cur = {}, False
    for _, r in ob.iterrows():
        lvl = str(r["level"])
        if lvl == "play_call":
            cur = key(r["label"]) == key(name)
        elif lvl in ("situation", "formation"):
            cur = False
        elif lvl == "coverage" and cur:
            lab = str(r["label"]).strip()
            n, p = pd.to_numeric(r["possessions"], errors="coerce"), pd.to_numeric(r["ppp"], errors="coerce")
            if lab.lower().startswith("no coverage") or pd.isna(n) or pd.isna(p) or n <= 0:
                continue
            k = ("" if pd.isna(r.get("cov_kind")) else str(r.get("cov_kind")), lab)
            a = agg.setdefault(k, [0.0, 0.0])
            a[0] += float(n)
            a[1] += float(n) * float(p)
    return [(k[0], k[1], v[0], v[1] / v[0]) for k, v in agg.items()]


def _ktv_set_how(name, ours):
    """(sentence for the key, line for its evidence) on what has worked against a play call."""
    cov = _ktv_set_coverages(name, ours)
    lab = lambda c: c[1] + (" on the ball screen" if c[0].lower().startswith("ball") else   # noqa: E731
                            " off the ball" if c[0].lower().startswith("off") else "")
    ev = ("Coverages against it: " + " \u00b7 ".join(f"{lab(c)} {int(c[2])} ({c[3]:.2f})"
                                                     for c in sorted(cov, key=lambda c: -c[2]))
          if cov else "No coverage tagged against it yet")
    ok = [c for c in cov if c[2] >= KTV_HOW_MIN_POSS]
    if not ok:
        return "", ev
    best, worst = min(ok, key=lambda c: c[3]), max(ok, key=lambda c: c[3])
    two = worst is not best and worst[3] - best[3] >= 0.25
    trips = lambda c: f"{int(c[2])} trip{'s' if int(c[2]) != 1 else ''}"      # noqa: E731
    if ours:
        s = (f"Defenses have slowed it most with {lab(best)} ({best[3]:.2f} PPP, {trips(best)}); it has scored best "
             f"against {lab(worst)} ({worst[3]:.2f}, {int(worst[2])})" if two else
             f"Against {lab(best)} it has scored {best[3]:.2f} PPP ({trips(best)})")
    else:
        # with one coverage to go on there is nothing to compare it with: it "allowed", it did not "hold"
        s = (f"On film, {lab(best)} held it to {best[3]:.2f} PPP ({trips(best)}); {lab(worst)} gave up "
             f"{worst[3]:.2f} ({int(worst[2])})" if two else
             f"On film, {lab(best)} allowed {best[3]:.2f} PPP against it ({trips(best)})")
    return s + ".", ev


# CONFIRMED CHANGE (requested 12/4: "Each of the FOUR FACTORS should be part of the keys to victory whether they are a main key or
# included in the 'Also Covers' part of a different key to victory. The score for each of the four different factors should be
# related to how big of a PPG difference it has."). One key per factor, from the SAME model as the brief's Four Factors table
# (87 _wm_what_matters -- 87 checks the two agree and says so when they don't): each team gets the midpoint of its own rate and
# the other team's matching defensive rate, at the average of the two paces; points come through the possession identity, and
# a factor is worth what we lose by playing it at their rate, everything else held. The key's size of the edge (impact) is
# |PPG difference| / KTV_FF_FULL_PPG (6.0 points a game = the full edge), its data behind it is full (box scores of every game
# on file), so its score rises with the PPG difference. Its headline names the factor, so 87 folds it into a key on the same
# subject (turnovers -> pressure, offensive boards -> rebounding, free-throw rate -> free throws) or prints it on its own.
_KTV_FF = {}

# CONFIRMED CHANGE (requested 12/5: "It can be a key if there are specific things you can tell coaches about how to take better
# quality shots against their defense or to make them take less quality shots when they're on offense. That's the main goal of
# this whole scouting report."). The shot-quality (eFG%) four factor is no longer a bare "Close the shot-quality gap" key. From
# the Synergy string of every shot on file it builds up to two keys, each written only when it has something specific to say:
#   Offense  "Better shots against <their> defense: <get to the rim>, <attack the ball screen>" -- the kinds of shot (where,
#            open / guarded, catch-and-shoot / off the dribble, the play it came from) that every team's shots against them
#            score best on, in points per shot, against their overall; with our own number on that shot when we have one;
#   Defense  "Make <them> take worse shots: <take away X>, <give them Y>" -- their own best and worst kinds of shot.
# A kind needs KTV_SQ_MIN_SHOTS (10) shots and KTV_SQ_GAP (0.15) points per shot either way, ranked by gap x shots (12/6).
_KTV_SQ_LAB = {"rim": ("at the rim", "get to the rim", "wall up at the rim"),
               "short": ("short jumpers (inside 17 feet)", "get to the short jumper", "keep them off the short jumper"),
               "mid": ("mid-range jumpers", "take the mid-range jumper", "close out on the mid-range jumper"),
               "three": ("threes", "shoot threes", "run them off the line"),
               "open three": ("open threes", "move it for open threes", "close out on every three"),
               "guarded three": ("guarded threes", "shoot through a hand", "make them shoot over a hand"),
               "catch-and-shoot": ("catch-and-shoot jumpers", "catch and shoot", "no help off shooters"),
               "pull-up": ("pull-up jumpers", "pull up", "pressure the pull-up"),
               "pt:transition": ("transition", "push in transition", "get back in transition"),
               "pt:p&r ball handler": ("the ball-screen handler", "attack the ball screen", "take away the ball screen"),
               "pt:p&r roll man": ("the roll man", "find the roller", "tag the roll"),
               "pt:post-up": ("post-ups", "post up", "front the post"),
               "pt:cut": ("cuts", "cut", "see man and ball on cuts"),
               "pt:spot-up": ("spot-ups", "spot up", "close out on spot-ups"),
               "pt:off screen": ("shots off screens", "run them off screens", "chase off screens"),
               "pt:hand off": ("handoffs", "use handoffs", "switch handoffs"),
               "pt:iso": ("isolation", "go one-on-one", "load up on isolations"),
               "pt:offensive rebound": ("putbacks", "crash for putbacks", "box out")}


def _ktv_shot_kinds(desc):
    """the kinds of one shot, from its Synergy string: zone, open / guarded three, catch-and-shoot / pull-up, the play type."""
    segs = re.split(r"\s*>\s*(?=\d+ [A-Z][^>]*>)", str(desc))
    last = segs[-1] if segs else ""
    t = last.lower()
    pt = (t.split(" > ")[1].strip() if " > " in t else "")
    out = []
    if "long/3pt" in t:
        out.append("three")
        out.append("open three" if re.search(r"\bopen\b", t) else "guarded three" if "guarded" in t else "")
    elif re.search(r"to basket|at rim|layup|dunk|putback|drop step|hook", t):
        out.append("rim")
    elif "short to" in t:
        out.append("short")
    elif "medium" in t:
        out.append("mid")
    if "no dribble jumper" in t:
        out.append("catch-and-shoot")
    elif "dribble jumper" in t:
        out.append("pull-up")
    if pt:
        out.append("pt:" + ("iso" if pt in ("isolation", "iso") else pt))
    return [x for x in out if x]


def _ktv_shot_table(ev, team, against=False):
    """{kind: [shots, points]} plus "_all", for one team's shots (against=True: every OTHER team's shots in those games)."""
    if ev is None or ev.empty or "video_description" not in ev.columns:
        return {}
    e = ev[ev["event_type"].isin(["made_shot", "missed_shot"]) & ev["video_description"].notna()]
    m = e["team"].astype(str).str.contains(re.escape(str(team)), case=False, na=False)
    e = e[~m] if against else e[m]
    out = {"_all": [0, 0.0]}
    for d, et in zip(e["video_description"].astype(str), e["event_type"]):
        three = "long/3pt" in d.lower()
        pts = (3 if three else 2) if et == "made_shot" else 0
        out["_all"][0] += 1
        out["_all"][1] += pts
        for k in _ktv_shot_kinds(d):
            a = out.setdefault(k, [0, 0.0])
            a[0] += 1
            a[1] += pts
    return out


def _ktv_shot_edges(tab, better=True):
    """[(kind, shots, pps, overall)] -- the kinds that score KTV_SQ_GAP better (or worse) than the overall, best first."""
    if not tab or not tab.get("_all") or not tab["_all"][0]:
        return []
    ov = tab["_all"][1] / tab["_all"][0]
    mn, gap = int(globals().get("KTV_SQ_MIN_SHOTS", 10)), float(globals().get("KTV_SQ_GAP", 0.15))
    out = []
    for k, (n, p) in tab.items():
        if k == "_all" or k not in _KTV_SQ_LAB or n < mn:
            continue
        d = p / n - ov
        if (better and d >= gap) or (not better and d <= -gap):
            # CONFIRMED CHANGE (12/6, item 35: "'Make Alma take worse shots' names 'give them shots off screens' (11 shots) in the
            # headline but leaves out guarded threes (0.76 on 63)"). Ranked by gap x shots -- the points the difference is worth over
            # the sample -- so a big pool with a real gap outranks a tiny pool with a huge one (it was gap x sqrt(shots)).
            out.append((k, n, p / n, ov, abs(d) * n))
    # a zone and the same shots by play type can say the same thing -- keep the stronger, then the next of a DIFFERENT family
    out.sort(key=lambda x: -x[4])
    keep, fam = [], set()
    for x in out:
        f_ = "pt" if x[0].startswith("pt:") else ("three" if "three" in x[0] else x[0])
        if f_ in fam and f_ != "pt":
            continue
        fam.add(f_)
        keep.append(x)
    return [x[:4] for x in keep[:3]]




def _ktv_shot_events(ev, team, own=False):
    """Every OTHER team's shots in this team's games (own=True: the team's own), with their kinds (_kinds), for the arrows on a
    shot-quality sentence."""
    if ev is None or ev.empty or "video_description" not in ev.columns:
        return pd.DataFrame(columns=["_kinds"])
    e = _ktv_this_season(ev)
    _m = e["team"].astype(str).str.contains(re.escape(str(team)), case=False, na=False)
    e = e[e["event_type"].isin(["made_shot", "missed_shot"]) & e["video_description"].notna() & (_m if own else ~_m)].copy()
    e["_kinds"] = e["video_description"].astype(str).map(_ktv_shot_kinds)
    return e


def _ktv_shot_table_others(opp_ev, our_ev):
    """{kind: [shots, points]}: every shot on file against a defense that is NOT the scouted team -- their opponents' defenses in
    their games (their own shots), and both defenses in ours (a game against them this season left out)."""
    out = {"_all": [0, 0.0]}
    for ev, team in ((opp_ev, _ktv_short), (our_ev, None)):
        if ev is None or ev.empty or "video_description" not in ev.columns:
            continue
        e = ev
        if team is not None:            # their games: only their own shots (made against someone else's defense)
            e = e[e["team"].astype(str).str.contains(re.escape(str(team)), case=False, na=False)]
        elif "opponent" in e.columns:   # our games: leave out a game against them
            e = e[~e["opponent"].astype(str).str.contains(re.escape(str(_ktv_nm)), case=False, na=False)]
        e = _ktv_this_season(e)
        for k, v in _ktv_shot_table(e, "", against=False).items():
            a = out.setdefault(k, [0, 0.0])
            a[0] += v[0]
            a[1] += v[1]
    return out


def _ktv_sq_our_plays(kinds, noun=None):
    """Our own possessions that ended in these Synergy play types: PPP against our average, the looks that score best with
    it, and who finishes it best -- each sentence opening its plays in Synergy."""
    try:
        d = _ktv_this_season(_ktv_load("uww_play_calls"))
        if d.empty or "synergy_string" not in d.columns:
            return []
        d = d[uww_is_possession(d) & d["offense_team"].astype(str).str.contains("Whitewater", case=False, na=False)].copy()
        if "skipped" in d.columns and _skip_drops():
            d = d[d["skipped"].astype(str).str.lower() != "true"]
        d["_pts"] = pd.to_numeric(d["points"], errors="coerce")
        d = d[d["_pts"].notna()]
        if d.empty:
            return []
        m = d["synergy_string"].astype(str).map(lambda s_: any(k in _ktv_shot_kinds(s_) for k in kinds))
        x = d[m]
        mn = int(globals().get("KTV_SQ_PLAYS_MIN", 5))       # (12/29) was 3: "Run our ball screens in Hawkeye (1.67 PPP, 3 Poss)"
        if len(x) < 2 * mn:
            return []
        p, p0 = float(x["_pts"].mean()), float(d["_pts"].mean())
        what = "ball screens" if any("p&r" in k for k in kinds) else _KTV_SQ_LAB[kinds[0]][0]
        # (12/7, "Remove the second bullet point") our overall number on these plays is no longer printed
        out = []
        lk = _ktv_looks(x).astype(str).str.strip()
        # a look a coach can call: not "no play call", not an inbounds set, not an isolation
        lk = lk[~lk.str.lower().isin(_KTV_WITHIN_SKIP | {"none", "nan"})
                & ~lk.str.lower().str.contains(r"^(?:no play call|blob|slob|elob)\b|isolation", regex=True)]
        _shr = lambda r_: (r_["mean"] * r_["count"] + p * 5) / (r_["count"] + 5)       # noqa: E731  ranked toward our average
        g = x.loc[lk.index].groupby(lk)["_pts"].agg(["mean", "count"])
        _top = g.sort_values("count", ascending=False)
        g = g[(g["count"] >= mn) & (g["mean"] >= p)]
        g = g.assign(_r=g.apply(_shr, axis=1)).sort_values("_r", ascending=False).head(3)
        if len(g):
            _items = [f"{nm} ({r['mean']:.2f} PPP, {int(r['count'])} Poss)" for nm, r in g.iterrows()]
            out.append(_ktv_links_at((f"Run our {noun} in " if noun else "Run them in ") + _ktv_and(_items), [(f"{nm} ({r['mean']:.2f} PPP, {int(r['count'])} Poss", x.loc[lk[lk == nm].index])
                                                                   for nm, r in g.iterrows()], f"Our {what}"))
        if len(_top) and _top.index[0] not in g.index and _top["count"].iloc[0] >= 2 * mn and _top["mean"].iloc[0] <= p - 0.15:
            _nm0 = _top.index[0]
            out.append(_ktv_link(f"Our most-used one, {_nm0}, scores only {_top['mean'].iloc[0]:.2f} PPP ({int(_top['count'].iloc[0])} Poss)",
                                 x.loc[lk[lk == _nm0].index], f"Our {what} - {_nm0}"))
        pl = x["player"].dropna().astype(str)
        gp = x.loc[pl.index].groupby(pl)["_pts"].agg(["mean", "count"])
        gp = gp[(gp["count"] >= int(globals().get("KTV_SQ_PLAYERS_MIN", 5))) & (gp["mean"] >= p)]
        gp = gp.assign(_r=gp.apply(_shr, axis=1)).sort_values("_r", ascending=False).head(2)
        if len(gp) == 1 and noun:           # (12/7) "Madson finishes our cuts best (1.86 PPP, 10 Poss)"
            nm, r = gp.index[0], gp.iloc[0]
            out.append(_ktv_links_at(f"{uww_surname(nm)} finishes our {noun} best ({r['mean']:.2f} PPP, {int(r['count'])} Poss)",
                                     [(f"({r['mean']:.2f} PPP, {int(r['count'])} Poss", x[x["player"].astype(str) == nm])], f"Our {what}"))
        elif len(gp):
            out.append(_ktv_links_at(_ktv_and([f"{uww_surname(nm)} ({r['mean']:.2f} PPP, {int(r['count'])} Poss)" for nm, r in gp.iterrows()])
                                     + ((f" finish our {noun} best" if noun else " finish them best") if len(gp) > 1 else " finishes them best"),
                                     [(f"{uww_surname(nm)} ({r['mean']:.2f} PPP, {int(r['count'])} Poss", x[x["player"].astype(str) == nm])
                                                             for nm, r in gp.iterrows()], f"Our {what}"))
        return out
    except Exception as e_:
        _ktv_problems.append(f"Better shots: our plays for {kinds}: {e_}")
        return []


def _ktv_shot_events_others_off(opp_ev, our_ev):
    """Every shot on file NOT taken by the scouted team: their opponents' in their games, both teams' in ours (a game against
    them left out) -- with _kinds."""
    parts = []
    e1 = _ktv_shot_events(opp_ev, _ktv_short, own=False)
    if len(e1):
        parts.append(e1)
    if our_ev is not None and not our_ev.empty and "video_description" in our_ev.columns:
        e = our_ev[~our_ev["opponent"].astype(str).str.contains(re.escape(str(_ktv_nm)), case=False, na=False)] if "opponent" in our_ev.columns else our_ev
        e = _ktv_this_season(e)
        e = e[e["event_type"].isin(["made_shot", "missed_shot"]) & e["video_description"].notna()].copy()
        e["_kinds"] = e["video_description"].astype(str).map(_ktv_shot_kinds)
        parts.append(e)
    return pd.concat(parts) if parts else pd.DataFrame(columns=["_kinds", "event_type"])


_KTV_O3_SAY = {"transition": "in transition", "spot-up": "off ball movement", "p&r ball handler": "off a ball screen",
               "p&r roll man": "on a pick-and-pop", "off screen": "coming off a screen", "hand off": "off a handoff",
               "post-up": "off a post-up", "isolation": "off a drive", "iso": "off a drive", "cut": "off a cut",
               "offensive rebound": "off an offensive rebound"}


# (12/7) what a kind of shot is called in "They make 12 of 32 <noun>"
_KTV_SQ_NOUN = {"rim": "shots at the rim", "short": "short jumpers", "mid": "mid-range jumpers", "three": "threes",
                "open three": "open threes", "guarded three": "guarded threes", "catch-and-shoot": "catch-and-shoot jumpers",
                "pull-up": "pull-up jumpers", "pt:transition": "shots in transition", "pt:p&r ball handler": "shots by the ball-screen handler",
                "pt:p&r roll man": "shots by the roll man", "pt:post-up": "post-up shots", "pt:cut": "shots on cuts",
                "pt:spot-up": "spot-up shots", "pt:off screen": "shots off screens", "pt:hand off": "shots off handoffs",
                "pt:iso": "isolation shots", "pt:offensive rebound": "putbacks"}


def _ktv_open3_source(desc, we=False):
    """How an open three started, in coach words, from its Synergy string: in transition / when we help on a ball screen (the
    defense committed and the ball was kicked out) / off ball movement (a catch-and-shoot with nothing before it) / ..."""
    sg = [x.strip() for x in str(desc).split(" > ")]
    first = next((sg[i + 1] for i, x in enumerate(sg) if re.match(r"^\d+\s+\S", x) and i + 1 < len(sg)), "")
    f = first.lower()
    if f == "transition":
        return "in transition"
    if "defense commits" in str(desc).lower():
        return ("when we help " if we else "when the defense helps ") + _KTV_O3_SAY.get(f, "on a drive").replace("off a ", "on a ").replace("off ", "on ")
    return _KTV_O3_SAY.get(f, "off " + (f or "an untyped play"))


# CONFIRMED CHANGE (requested 12/7: "You do what you think is best for these comparisons. We are trying to find tendencies that we
# are offensively good at and they are bad at, so that we can take advantage of them. We are also trying to find things that they
# are good at defending, but we do often. We are also trying to find out what they are good at offensively and we are bad at
# defensively. All of these things matter."). One engine over every kind of play / shot on Synergy's tags, by POSSESSION (points a
# possession counts turnovers and free throws, which a shot's eFG misses), each team measured against ITS OWN average -- a play
# type against all that team's possessions, a kind of shot against all its possessions that ended in a shot:
#   1 ATTACK   we are good at it (KTV_MK_GOOD 0.10+ PPP over our average) and they defend it badly (0.10+ over theirs)
#              -> Offense "Attack them with <X>": their weak spot, our strength, the looks we run it in and who finishes it
#   2 COUNTER  they defend it well (KTV_MK_TAKES 0.15+ PPP under their average) and it is KTV_MK_OFTEN (10%)+ of our offense
#              -> Offense "They take away <X> -- have a counter ready"
#   3 STOP     they are good at it (0.10+ over their average) and we defend it badly (0.10+ over our average allowed)
#              -> Defense "Take away their <X>": theirs, ours, who finishes it for them
# KTV_MK_MIN (15)+ possessions on each side of every comparison. KTV_MATCHUP_KINDS = False brings the old keys back.
_KTV_MATCHUP_KINDS = bool(globals().get("KTV_MATCHUP_KINDS", True))
_KTV_MK_SHOTS = ("rim", "short", "mid", "three", "open three", "guarded three", "catch-and-shoot", "pull-up")
_KTV_MK_NOUN = {"pt:cut": "cuts", "pt:transition": "transition", "pt:p&r ball handler": "ball screens", "pt:p&r roll man": "the roll man",
                "pt:spot-up": "spot-ups", "pt:post-up": "post-ups", "pt:iso": "isolation", "pt:hand off": "handoffs",
                "pt:p&r": "ball screens", "pt:off screen": "off-ball screens", "pt:offensive rebound": "putbacks", "rim": "shots at the rim", "three": "threes",
                "open three": "open threes", "guarded three": "guarded threes", "catch-and-shoot": "catch-and-shoot jumpers",
                "pull-up": "pull-ups", "short": "short jumpers", "mid": "mid-range jumpers"}


def _ktv_mk_sides():
    d = _ktv_pool_plus(_ktv_this_season(_ktv_load("uww_play_calls")))            # (12/17) + their Synergy-only games
    if d.empty or "synergy_string" not in d.columns:
        return None
    d = d[uww_is_possession(d)].copy()
    if "skipped" in d.columns and _skip_drops():
        d = d[d["skipped"].astype(str).str.lower() != "true"]
    if "call_names_other_team" in d.columns:
        d = d[d["call_names_other_team"].isna()]
    d["_pts"] = pd.to_numeric(d["points"], errors="coerce")
    d = d[d["_pts"].notna() & d["synergy_string"].notna()]
    d["_k"] = d["synergy_string"].astype(str).map(_ktv_shot_kinds)
    # (12/29) a ball screen is one play whoever finishes it: the ball handler's and the roll man's possessions together
    d["_k"] = d["_k"].map(lambda ks: ks + ["pt:p&r"] if any(k.startswith("pt:p&r") for k in ks) else ks)
    d["_shot"] = d["_k"].map(lambda ks: any(k in ("rim", "short", "mid", "three") for k in ks))
    w = lambda c: d[c].astype(str).str.contains("Whitewater", case=False, na=False)                       # noqa: E731
    t = lambda c: d[c].astype(str).str.contains(re.escape(str(_ktv_nm)), case=False, na=False)            # noqa: E731
    # CONFIRMED CHANGE (requested 12/29: "Yes, build all of that" -- the UW-River Falls review: "Attack them with spot-ups and
    # cuts" scored a full edge although River Falls defends both as well as anyone). Spot-ups, cuts and transition beat a team's
    # OWN average for nearly every team on file, so that comparison called them an edge in every brief. Each kind is now set
    # against the same kind for every OTHER team on our film, on the same end (_ktv_mk_stat).
    globals()["_KTV_MK_OTH"] = {"ourO": d[~w("offense_team")], "ourD": d[~w("defense_team")],
                                "theyO": d[~t("offense_team")], "theyD": d[~t("defense_team")]}
    return {"ourO": d[w("offense_team")], "ourD": d[w("defense_team")], "theyO": d[t("offense_team")], "theyD": d[t("defense_team")]}


def _ktv_mk_others(s_, k):
    """(PPP, possessions) of kind k for every other team on that end; (None, n) under KTV_OTHERS_MIN (40) possessions."""
    o = (globals().get("_KTV_MK_OTH") or {}).get(s_)
    if o is None or not len(o):
        return None, 0
    x = o[o["_k"].map(lambda ks: k in ks)]
    return (float(x["_pts"].mean()) if len(x) >= int(globals().get("KTV_OTHERS_MIN", 40)) else None), len(x)




def _ktv_mk_stat(side, k):
    """(rows, PPP, possessions, base PPP, share of the side's possessions) for one kind."""
    x = side[side["_k"].map(lambda ks: k in ks)]
    base = side[side["_shot"]] if k in _KTV_MK_SHOTS else side
    if not len(x) or not len(base):
        return x, None, 0, None, 0.0
    return x, float(x["_pts"].mean()), len(x), float(base["_pts"].mean()), 100.0 * len(x) / len(side)


def _ktv_matchup_kind_keys(net, full):
    S = _ktv_mk_sides()
    if not S or min(len(v) for v in S.values()) < 50:
        return False
    mn, good, takes, often = (int(globals().get("KTV_MK_MIN", 15)), float(globals().get("KTV_MK_GOOD", 0.10)),
                              float(globals().get("KTV_MK_TAKES", 0.15)), float(globals().get("KTV_MK_OFTEN", 10)))
    # open / guarded is how the defense played the shot, not something either team chooses ("Contest every three" covers it)
    # (12/7) transition is the tempo key's ("Transition decides it" covers both ends) -- two keys on it merged into one card
    kinds = [k for k in _KTV_MK_NOUN if k not in ("open three", "guarded three", "pt:transition", "pt:p&r ball handler", "pt:p&r roll man")]
    st = {k: {s_: _ktv_mk_stat(S[s_], k) for s_ in S} for k in kinds}
    _oth = {}                 # (12/29) kind -> True when all four sides are set against other teams, not their own average
    for k in kinds:
        _ob = {s_: _ktv_mk_others(s_, k)[0] for s_ in S}
        _oth[k] = all(v is not None for v in _ob.values()) and bool(globals().get("KTV_VS_OTHER_TEAMS", True))
        if _oth[k]:
            st[k] = {s_: (v[0], v[1], v[2], _ob[s_], v[4]) for s_, v in st[k].items()}
    _each, _both = float(globals().get("KTV_MK_EACH", 0.05)), float(globals().get("KTV_MK_BOTH", 0.15))

    def _edge(k, a_, b_):
        """Both halves point the same way: 0.05+ each and 0.15+ together against other teams (0.10+ each against own averages)."""
        return (dl(k, a_) >= _each and dl(k, b_) >= _each and dl(k, a_) + dl(k, b_) >= _both) if _oth[k] else \
            (dl(k, a_) >= good and dl(k, b_) >= good)

    def _vs_(k, v, b, who, tail=""):
        return _ktv_vs_others(b) if _oth[k] else _ktv_against(v, b, who, tail)

    def _size(v, k):
        # an edge over other teams is smaller than one over a team's own average (0.20 is a lot): counted double
        return _ktv_clip(0.25 + v * (2.0 if _oth[k] else 1.0))
    # (12/29) against other teams the edges are finer, so each side needs KTV_MK_MIN_OTH (25)+ possessions of it
    ok = lambda k, s_: st[k][s_][2] >= (int(globals().get("KTV_MK_MIN_OTH", 25)) if _oth.get(k) else mn) and st[k][s_][1] is not None                                    # noqa: E731
    dl = lambda k, s_: st[k][s_][1] - st[k][s_][3]                                                          # noqa: E731
    nm = _ktv_nm
    wrote = False

    def _fam(k):
        return "pr" if k.startswith("pt:p&r") else ("three" if "three" in k or k == "catch-and-shoot" else k)

    def _pick(cands, n=2):
        out, fams = [], set()
        for c in sorted(cands, key=lambda z: -z[0]):
            if _fam(c[1]) in fams:
                continue
            fams.add(_fam(c[1]))
            out.append(c)
        return out[:n]

    def _line(lead, s_, k, who):
        x, pp, n, base, sh = st[k][s_]
        sx = f"{lead} {pp:.2f} PPP on {_KTV_MK_NOUN[k]}{who} ({n} Poss), {base:.2f} on everything else"
        _ktv_links_at(sx, [(f"({n} Poss", x)], f"{_KTV_MK_NOUN[k]}")
        return sx + "."

    # CONFIRMED CHANGE (requested 12/7, on "Attack them with cuts and drives to the rim": "I need this to read closer to what we've
    # been building lately"). One sentence per kind that says both halves of the matchup, the way "Contest every three" and the
    # Run & Jump key read -- "They give up 1.48 PPP on cuts (28 Poss ▶), well above their 0.95, and we score 1.20 on ours
    # (44 Poss ▶)" -- then our plays and who finishes them.
    _on = {"pt:transition": "in transition", "rim": "at the rim"}
    _onk = lambda k: _on.get(k, "on " + _KTV_MK_NOUN[k])                                                    # noqa: E731

    def _pair(k, a_, b_, lead_a, mid_b, tail=""):
        (xa, pa, na, ba, sa), (xb, pb, nb, bb, sb) = st[k][a_], st[k][b_]
        # CONFIRMED CHANGE (requested 12/12: "Yes." -- the Cal Lutheran Offense review)
        # our half is set against our own average too ("we score 1.07 on ours (134 Poss)" had nothing beside it)
        # a kind of SHOT is set against the average on shots (0.96), a play type against the average on everything (0.85) -- say which
        _sh_ = "" if k.startswith("pt:") else " on shots"
        # (12/19) two sentences, one per team, rate first: "They give up 0.88 PPP on spot-ups (181 Poss), against their 0.78
        # average. We score 1.06 on ours (154 Poss), against our 0.87 average."
        sx = (f"{lead_a} {pa:.2f} PPP {_onk(k)} ({na} Poss), {_vs_(k, pa, ba, 'their', _sh_)}{tail}. "
              f"{mid_b[:1].upper() + mid_b[1:]} {pb:.2f} {'on ours' if b_ == 'ourO' else _onk(k)} ({nb} Poss), "
              f"{_vs_(k, pb, bb, 'our', _sh_)}")
        _ktv_links_at(sx, [(f"{_onk(k)} ({na} Poss", xa), (f"({nb} Poss", xb)], f"{_KTV_MK_NOUN[k]}")
        return sx + "."

    # 1 ATTACK
    att = _pick([((dl(k, "ourO") + dl(k, "theyD")) * min(st[k]["ourO"][2], st[k]["theyD"][2]) ** 0.5, k) for k in kinds
                 if ok(k, "ourO") and ok(k, "theyD") and _edge(k, "ourO", "theyD")])
    if att:
        ks = [k for _, k in att]
        # (12/29) ball screens: the roller is named when he is the better half of it for us and against them
        def _rollx(s_):
            x_ = S[s_][S[s_]["_k"].map(lambda ks: "pt:p&r roll man" in ks)]
            return x_, (float(x_["_pts"].mean()) if len(x_) >= 10 else None), _ktv_mk_others(s_, "pt:p&r roll man")[0]
        _ru, _rt = _rollx("ourO"), _rollx("theyD")
        _roller = all(v is not None for v in (_ru[1], _rt[1], _ru[2], _rt[2])) and _ru[1] > _ru[2] and _rt[1] > _rt[2]
        _with = {"pt:p&r": "ball screens" + (", hit the roller" if _roller else ""),
                 "pt:transition": "the push in transition", "rim": "drives to the rim", "pt:offensive rebound": "the offensive glass"}
        hd = "Attack them with " + _ktv_and([_with.get(k, _KTV_MK_NOUN[k]) for k in ks])
        if ", hit the roller" in hd:
            hd = hd.replace(", hit the roller", "") + (": hit the roller" if len(ks) == 1 else " -- hit the roller")
        bits, more = [], []
        for k in ks:
            # CONFIRMED CHANGE (requested 12/29: "Make those changes" -- the card led with a call on 3 possessions, never said who
            # rolls, and left "our most-used one scores only 0.63" off). A card shows four lines, so both teams share the first.
            if k == "pt:p&r" and _oth[k] and _roller:
                (_xa, _pa, _na, _ba, _sa), (_xb, _pb, _nb, _bb, _sb) = st[k]["theyD"], st[k]["ourO"]
                _s1_ = (f"They give up {_pa:.2f} PPP on ball screens ({_na} Poss), {_ktv_vs_others(_ba)}; we score {_pb:.2f} ({_nb} Poss), "
                        f"against {_bb:.2f}")
                _ktv_links_at(_s1_, [(f"({_na} Poss", _xa), (f"({_nb} Poss", _xb)], "Ball screens")
                bits.append(_s1_ + ".")
                _sr_ = f"The roller: they give up {_rt[1]:.2f} PPP ({len(_rt[0])} Poss), {_ktv_vs_others(_rt[2])}"
                _ktv_links_at(_sr_, [(f"PPP ({len(_rt[0])} Poss", _rt[0])], "Roll man")
                bits.append(_sr_ + ".")
                _rg = _ru[0].groupby(_ru[0]["player"].astype(str).str.strip())["_pts"].agg(["mean", "count"])
                _rg = _rg[(_rg["count"] >= 5) & ~_rg.index.str.lower().isin(_KTV_WITHIN_SKIP)].sort_values("mean", ascending=False).head(2)
                _so_ = f"Our roller scores {_ru[1]:.2f} ({len(_ru[0])} Poss), against {_ru[2]:.2f} for other teams"
                _lk_o = [(f"({len(_ru[0])} Poss", _ru[0])]
                if len(_rg):
                    _wh = [f"{uww_surname(n_)} {r_['mean']:.2f} ({int(r_['count'])})" for n_, r_ in _rg.iterrows()]
                    _so_ += ": " + _ktv_and(_wh)
                    _lk_o += [(w_.rstrip(")"), _ru[0][_ru[0]["player"].astype(str).str.strip() == n_]) for w_, n_ in zip(_wh, _rg.index)]
                _ktv_links_at(_so_, _lk_o, "Our roll man")
                bits.append(_so_ + ".")
            else:
                bits.append(_pair(k, "theyD", "ourO", "They give up", "we score"))
            _mo = []
            if k.startswith("pt:"):
                _mo = [b_.rstrip(".") + "." for b_ in _ktv_sq_our_plays(
                    (k,) if not k.startswith("pt:p&r") else ("pt:p&r ball handler", "pt:p&r roll man"), noun=_KTV_MK_NOUN[k])]
                _mo.sort(key=lambda b_: not b_.startswith("Our most-used one"))      # (12/29) the warning first: it is on the card
            if not _mo:
                # (12/12) who finishes ours, when there is nothing else to say about our side (shots at the rim)
                _xo = st[k]["ourO"][0]
                _fw = _xo["player"].dropna().astype(str) if "player" in _xo.columns else pd.Series(dtype=object)
                _fw = _fw[~_fw.str.strip().str.lower().isin(_KTV_WITHIN_SKIP)].value_counts()
                if len(_fw) and int(_fw.iloc[0]) >= 3:
                    _sf = f"{uww_surname(_fw.index[0])} finishes the most of ours{_ktv_share(int(_fw.iloc[0]), len(_xo))}"   # (12/19)
                    _ktv_links_at(_sf, [(f"({int(_fw.iloc[0])} of {len(_xo)}", _xo[_xo["player"].astype(str) == _fw.index[0]])],
                                  f"Our {_KTV_MK_NOUN[k]}")
                    _mo = [_sf + "."]
            more.extend(_mo)
        bits += more
        _ktv_add("\U0001f3af", hd, "Synergy tags, tagged film this season: " + "; ".join(
                     f"{_KTV_MK_NOUN[k]}: ours {dl(k, 'ourO'):+.2f} PPP v {'other teams' if _oth[k] else 'our average'} on {st[k]['ourO'][2]}, "
                     f"theirs allowed {dl(k, 'theyD'):+.2f} v {'other teams' if _oth[k] else 'their average'} on {st[k]['theyD'][2]}" for k in ks),
                 " ".join(bits), "Data-Driven", "Offense",
                 impact=max(_size(dl(k, "ourO") + dl(k, "theyD"), k) for k in ks),
                 confidence=_ktv_clip(min(min(st[k]["ourO"][2], st[k]["theyD"][2]) for k in ks) / 40))
        wrote = True
    # 2 COUNTER
    ctr = _pick([(-dl(k, "theyD") * st[k]["ourO"][4], k) for k in kinds
                 if ok(k, "ourO") and ok(k, "theyD") and dl(k, "theyD") <= -takes and st[k]["ourO"][4] >= often], 1)
    if ctr:
        k = ctr[0][1]
        x, pp, n, base, sh = st[k]["ourO"]
        xa, pa, na, ba, sa = st[k]["theyD"]
        # (12/17, the brief check's one-average rule: "below their 1.05 average" next to "their 0.89" -- a shot kind is measured
        # against their average ON SHOTS, and now says so)
        _osh = "" if k.startswith("pt:") or k not in _KTV_MK_SHOTS else " on shots"
        sx = (f"They hold teams to {pa:.2f} PPP {_onk(k)} ({na} Poss), {_vs_(k, pa, ba, 'their', _osh)}. It is {sh:.0f}% of "
              f"our offense ({pp:.2f} PPP, {n} Poss)")     # (12/19) one thing per sentence
        _ktv_links_at(sx, [(f"{_onk(k)} ({na} Poss", xa), (f"{pp:.2f} PPP, {n} Poss", x)], f"{_KTV_MK_NOUN[k]}")
        bits = [sx + "."]
        # CONFIRMED CHANGE (requested 12/12: "Yes." -- the Cal Lutheran Offense review)
        # who on our team the counter is about (it had said "Lean on shots at the rim instead", repeating the key above it)
        _fw = x["player"].dropna().astype(str) if "player" in x.columns else pd.Series(dtype=object)
        _fw = _fw[~_fw.str.strip().str.lower().isin(_KTV_WITHIN_SKIP)].value_counts()
        _fw = _fw[_fw >= 3].head(3)
        if len(_fw):
            _sw = f"Ours come most from " + _ktv_and([f"{uww_surname(p_)} ({int(v_)})" for p_, v_ in _fw.items()])
            _ktv_links_at(_sw, [(f"{uww_surname(p_)} ({int(v_)}", x[x["player"].astype(str) == p_]) for p_, v_ in _fw.items()],
                          f"Our {_KTV_MK_NOUN[k]}")
            bits.append(_sw + ".")
        _ktv_add("\U0001f6a7", f"They take away {_KTV_MK_NOUN[k]} -- have a counter ready",
                 f"Synergy tags, tagged film this season: {_KTV_MK_NOUN[k]} {dl(k, 'theyD'):+.2f} PPP v {'what other teams allow' if _oth[k] else 'their average allowed'} on "
                 f"{st[k]['theyD'][2]}; {sh:.0f}% of our possessions", " ".join(bits), "Data-Driven", "Offense",
                 impact=_ktv_clip(0.2 - dl(k, "theyD") + sh / 100), confidence=_ktv_clip(min(n, st[k]["theyD"][2]) / 40))
        wrote = True
    # 3 STOP
    # CONFIRMED CHANGE (12/16, requested: "Build them" -- the Caltech KTV review: "Take away their spot-ups and threes" said they
    # score 1.10 PPP on threes while their box scores say 27%). Film can be a few games; a three-point kind is a STOP only when
    # their season three-point shooting agrees: KTV_STOP3_MIN_PCT (31)%+ from three in their box scores. Below it the threes key
    # ("Contest threes without flying by", "live with their threes") speaks for them.
    try:
        _bx3s = _ktv_load("uww_opponent_prior_games_box_score")
        _bx3s = _bx3s[_bx3s["team"].astype(str) == str(_ktv_short)]
        _a3s = float(pd.to_numeric(_bx3s["FG3A"], errors="coerce").fillna(0).sum())
        _th3 = 100 * float(pd.to_numeric(_bx3s["FG3M"], errors="coerce").fillna(0).sum()) / _a3s if _a3s >= 40 else None
    except Exception:
        _th3 = None
    _is3 = lambda k: k in ("three", "open three", "guarded three", "catch-and-shoot")  # noqa: E731
    _cold3 = _th3 is not None and _th3 < float(globals().get("KTV_STOP3_MIN_PCT", 31))
    stp = _pick([((dl(k, "theyO") + dl(k, "ourD")) * min(st[k]["theyO"][2], st[k]["ourD"][2]) ** 0.5, k) for k in kinds
                 if ok(k, "theyO") and ok(k, "ourD") and _edge(k, "theyO", "ourD")
                 and not (_cold3 and _is3(k))])
    if stp:
        ks = [k for _, k in stp]
        bits = []
        for k in ks:
            x, pp, n, base, sh = st[k]["theyO"]
            xb, pb, nb, bb, sb = st[k]["ourD"]
            _osh = "" if k.startswith("pt:") or k not in _KTV_MK_SHOTS else " on shots"     # (12/17) see the counter key
            # (12/19) "They score 1.13 PPP on threes (137 Poss), against their 1.02 average on shots. We give up 1.08 on threes
            # (150 Poss), against our 0.96 average on shots." -- the share of their offense is in the key's evidence and the app
            sx = (f"They score {pp:.2f} PPP {_onk(k)} ({n} Poss), {_vs_(k, pp, base, 'their', _osh)}. "
                  f"We give up {pb:.2f} {_onk(k)} ({nb} Poss), {_vs_(k, pb, bb, 'our', _osh)}")   # (12/12; 12/19 our side says "on shots" too)
            _ktv_links_at(sx, [(f"{_onk(k)} ({n} Poss", x), (f"({nb} Poss", xb)], f"{nm} {_KTV_MK_NOUN[k]}")
            bits.append(sx + ".")
            fw = x["player"].dropna().astype(str) if "player" in x.columns else pd.Series(dtype=object)
            fw = fw[~fw.str.strip().str.lower().isin(_KTV_WITHIN_SKIP)].value_counts()
            if len(fw) and fw.iloc[0] >= 3:
                sf = f"{uww_surname(fw.index[0])} finishes the most{_ktv_share(int(fw.iloc[0]), n)}"   # (12/19)
                _ktv_links_at(sf, [(f"({int(fw.iloc[0])} of {n}", x[x["player"].astype(str) == fw.index[0]])], f"{nm} {_KTV_MK_NOUN[k]}")
                bits.append(sf + ".")
        _ktv_add("\U0001f6e1", "Take away their " + _ktv_and([_KTV_MK_NOUN[k] for k in ks]),
                 "Synergy tags, tagged film this season: " + "; ".join(
                     f"{_KTV_MK_NOUN[k]}: theirs {dl(k, 'theyO'):+.2f} PPP v {'other teams' if _oth[k] else 'their average'} on {st[k]['theyO'][2]}, "
                     f"ours allowed {dl(k, 'ourD'):+.2f} v {'other teams' if _oth[k] else 'our average'} on {st[k]['ourD'][2]}" for k in ks),
                 " ".join(bits), "Data-Driven", "Defense",
                 impact=max(_size(dl(k, "theyO") + dl(k, "ourD"), k) for k in ks),
                 confidence=_ktv_clip(min(min(st[k]["theyO"][2], st[k]["ourD"][2]) for k in ks) / 40))
        wrote = True
    # CONFIRMED CHANGE (requested 12/29: "Yes, build all of that" -- the UW-River Falls review). Three keys the engine had no
    # place for:
    #   4 BALL SCREENS   the action they use most, good at it (0.05+ over other teams), and we defend it well (0.05+ better
    #                    than other teams): strength against strength -- keep doing what we do
    #   5 THEIR SCORER   a main scorer's inside / one-on-one game, better than other teams' players on the same play, where our
    #                    defense gives up more than other defenses -- with "box him out" when he is their offensive rebounder
    #   6 OUR SHOOTERS   what our own players do much better than other teams' players on the same play
    for _new in (_ktv_mk_ball_screens, _ktv_mk_scorer, _ktv_mk_our_best):
        try:
            wrote = bool(_new(S, st, _oth, [k for _, k in stp], [k for _, k in att])) or wrote
        except Exception as _ne:
            _ktv_problems.append(f"{_new.__name__}: {type(_ne).__name__}: {_ne}")
    return wrote


def _ktv_mk_ball_screens(S, st, oth, stopped, attacked):
    k = "pt:p&r"
    if k in stopped or not oth.get(k):
        return False
    (x, pp, n, b, _s1), (xb, pb, nb, bb, _s2) = st[k]["theyO"], st[k]["ourD"]
    if min(n, nb) < 30 or pp - b < 0.05 or bb - pb < 0.05:
        return False
    hc = S["theyO"][~uww_is_transition(S["theyO"])]
    used = hc[hc["synergy_string"].astype(str).str.contains("P&R", na=False)]
    share = 100.0 * len(used) / len(hc) if len(hc) else 0.0
    if share < float(globals().get("KTV_BS_MIN_SHARE", 25)):
        return False
    # CONFIRMED CHANGE (2027-01-01, Corey: "Yes, let's do all of these"). "Keep guarding it the way we have" never said what that is.
    # The key now says what we do, from Synergy's own clips: how often a second defender goes to the ball ("Defense Commits"), where it
    # leaks (the kick-out to a spot-up), and which of their handlers passes out of it. The tagged coverage is named once
    # KTV_OUR_COV_MIN (10)+ of ours carry one and one coverage is half of them; asking for the tags is WHAT TO TAG NEXT's job (87).
    s1 = (f"They use a ball screen on {share:.0f}% of their half-court possessions ({len(used)} of {len(hc)}), and the ball handler and "
          f"roller score {pp:.2f} PPP ({n} Poss), {_ktv_vs_others(b)}")
    _ktv_links_at(s1, [(f"({len(used)} of {len(hc)}", used), (f"({n} Poss", x)], f"{_ktv_nm} ball screens")
    s3 = f"We give up only {pb:.2f} PPP ({nb} Poss), {_ktv_vs_others(bb)}"
    _ktv_links_at(s3, [(f"({nb} Poss", xb)], "Ball screens against us")
    bits = [s1 + ".", s3 + "."]
    try:
        _od = S["ourD"][~uww_is_transition(S["ourD"])]
        _od = _od[_od["synergy_string"].astype(str).str.contains("P&R", na=False)]
        _cm = _od[_od["synergy_string"].astype(str).str.contains("Defense Commits", na=False)]
        _ko = _od[_od["synergy_string"].astype(str).str.contains(r"Ball Delivered.*Spot-Up", regex=True, na=False)]
        _sx = ""
        if "defense_coverage" in _od.columns:
            _cv = _od["defense_coverage"].fillna("").astype(str).str.strip().str.title()
            _cv = _cv[~_cv.isin(["", "Nan", "None", "Press"])]
            if len(_cv) >= int(globals().get("KTV_OUR_COV_MIN", 10)) and _cv.value_counts().iloc[0] >= 0.5 * len(_cv):
                _c0 = _cv.value_counts().index[0]
                _sx = f"Our coverage is mostly {_c0} ({int((_cv == _c0).sum())} of {len(_cv)} tagged)"
        if not _sx and len(_od) >= 30:
            _sx = f"We send a second defender to the ball on {100 * len(_cm) / len(_od):.0f}% of them ({len(_cm)} of {len(_od)})"
            _ktv_links_at(_sx, [(f"({len(_cm)} of {len(_od)}", _cm)], "Second defender to the ball")
        if len(_ko) >= 15 and _ko["_pts"].mean() >= _od["_pts"].mean() + 0.20:
            _kx = f"it leaks on the kick-out to a spot-up shooter ({_ko['_pts'].mean():.2f} PPP, {len(_ko)} Poss)"
            _ktv_links_at(_kx, [(f"{len(_ko)} Poss", _ko)], "Kick-outs off ball screens against us")
            _sx = (_sx + "; " + _kx) if _sx else _kx[:1].upper() + _kx[1:]
        if _sx:
            bits.append(_sx + ".")
    except Exception as _bse:
        _ktv_problems.append(f"Ball-screen coverage line: {type(_bse).__name__}: {_bse}")
    h_ = x[x["_k"].map(lambda ks: "pt:p&r ball handler" in ks)]
    v_ = h_["player"].dropna().astype(str).value_counts() if len(h_) else pd.Series(dtype=int)
    if len(v_) and int(v_.iloc[0]) >= 5:
        s4 = f"{uww_surname(v_.index[0])} finishes the most as the ball handler ({int(v_.iloc[0])} of {len(h_)})"
        _ktv_links_at(s4, [(f"({int(v_.iloc[0])} of {len(h_)}", h_[h_["player"].astype(str) == v_.index[0]])], f"{_ktv_nm} ball handlers")
        # (2027-01-01) the handler who mostly passes out of it, when he is in their rotation
        _ua = S["theyO"][S["theyO"]["synergy_string"].astype(str).str.contains("P&R", na=False)]     # his card counts all of them too
        _h1 = _ua["synergy_string"].astype(str).str.extract(r"^\s*\d+\s+([^>]+?)\s*>\s*P&R Ball Handler", expand=False)
        _po = _ua["synergy_string"].astype(str).str.contains("Ball Delivered", na=False)
        _pg = pd.DataFrame({"h": _h1, "o": _po}).dropna(subset=["h"]).groupby("h")["o"].agg(["sum", "count"])
        _pg = _pg[(_pg["count"] >= 20) & (_pg["sum"] >= 0.5 * _pg["count"]) & _pg.index.map(_ktv_in_rotation)].sort_values("sum", ascending=False)
        if len(_pg):
            _pn_ = _pg.index[0]
            _s5 = f"{uww_surname(_pn_)} passes out of {int(_pg['sum'].iloc[0])} of his {int(_pg['count'].iloc[0])}: stay home on the shooters"
            _ktv_links_at(_s5, [(f"his {int(_pg['count'].iloc[0])}", _ua[(_h1 == _pn_) & _po])], f"{_ktv_nm} passes out of ball screens")
            s4 += "; " + _s5
        bits.append(s4 + ".")
    _ktv_add("\U0001f6e1", "Stick with our ball-screen coverage",
             f"Synergy tags, tagged film this season: ball screens: theirs {pp - b:+.2f} PPP v other teams on {n}, ours allowed "
             f"{pb - bb:+.2f} v other teams on {nb}", " ".join(bits), "Data-Driven", "Defense",
             # (2027-01-01) both ends of the edge: how much better they are at it AND how much better we are at stopping it (it had counted
             # River Falls' +0.07 and not our own 0.33)
             impact=_ktv_clip(0.25 + min(0.35, (pp - b) + (bb - pb))), confidence=_ktv_clip(min(n, nb) / 40))
    return True


def _ktv_mk_scorer(S, st, oth, stopped, attacked):
    bx = _ktv_load("uww_opponent_prior_games_box_score")
    bx = bx[bx["team"].astype(str) == str(_ktv_short)]
    if bx.empty:
        return False
    t = bx.assign(**{c_: pd.to_numeric(bx[c_], errors="coerce").fillna(0) for c_ in ("PTS", "OREB")}).groupby("player").agg(
        pts=("PTS", "sum"), orb=("OREB", "sum"), g=("game_date", "nunique"))
    t["share"] = t["pts"] / max(float(t["pts"].sum()), 1.0)
    rot = set(_ktv_rotation_box(False).index)
    t = t[(t["share"] >= float(globals().get("KTV_SCORER_MIN_SHARE", 0.14))) & (t.index.isin(rot) if rot else True)] \
        .sort_values("pts", ascending=False).head(2)
    # his own finishes -- his roster card's number also counts his passes out of the play, so the wording says which this is
    say = {"pt:post-up": ("post-ups", "finishing his own post-ups"), "pt:iso": ("one-on-ones", "finishing his own isolations"),
           "pt:cut": ("cuts", "on cuts"), "pt:p&r ball handler": ("ball screens", "finishing his own ball screens")}
    wrote = False
    for p, r in t.iterrows():
        mine = S["theyO"][S["theyO"]["player"].astype(str).str.strip().str.lower() == str(p).strip().lower()]
        best = None
        for k, (noun, how) in say.items():
            if k in stopped:
                continue
            x, d_ = mine[mine["_k"].map(lambda ks: k in ks)], S["ourD"][S["ourD"]["_k"].map(lambda ks: k in ks)]
            b, bd = _ktv_mk_others("theyO", k)[0], _ktv_mk_others("ourD", k)[0]
            if len(x) < 20 or len(x) < 0.20 * len(mine) or len(d_) < 15 or b is None or bd is None:
                continue
            a, g = float(x["_pts"].mean()), float(d_["_pts"].mean())
            if a - b < 0.05 or g - bd < 0.05:
                continue
            if best is None or (a - b) + (g - bd) > best[0]:
                best = ((a - b) + (g - bd), noun, how, x, d_, a, b, g, bd)
        if best is None:
            continue
        e, noun, how, x, d_, a, b, g, bd = best
        sur = uww_surname(str(p))
        glass = r["orb"] >= 0.25 * float(pd.to_numeric(bx["OREB"], errors="coerce").fillna(0).sum()) and r["orb"] / r["g"] >= 2.0
        s1 = f"{sur} scores {a:.2f} PPP {how} ({len(x)} Poss), {_ktv_vs_others(b)}; we give up {g:.2f} on {noun} ({len(d_)} Poss), against {bd:.2f}"
        _ktv_links_at(s1, [(f"({len(x)} Poss", x), (f"({len(d_)} Poss", d_)], f"{sur} {noun}")
        # (requested 12/29) how to guard him: the block he works from on 55%+ of them, and the brief's standing post answer
        s2 = ""
        if noun == "post-ups":
            _all_p = mine[mine["synergy_string"].astype(str).str.contains(re.escape(str(p)) + r" > Post-Up", na=False)]
            _bl = _all_p["synergy_string"].astype(str).str.extract(r"Post-Up > (Left|Right) Block", expand=False).dropna()
            s2 = "Front him and bring help from the baseline"
            if len(_bl) >= 10 and _bl.value_counts().iloc[0] / len(_bl) >= 0.55:
                _bs = _bl.value_counts().index[0]
                s2 += f": he works from the {_bs.lower()} block most ({int((_bl == _bs).sum())} of {len(_bl)})"
                _ktv_links_at(s2, [(f"({int((_bl == _bs).sum())} of {len(_bl)}", _all_p.loc[_bl.index[_bl == _bs]])], f"{sur} {_bs.lower()} block")
            _ktv_src(s2, "Film: Synergy play types and Film Tagging")
        s3 = f"He leads them with {r['pts'] / r['g']:.1f} points a game" if p == t.index[0] else f"He scores {r['pts'] / r['g']:.1f} points a game"
        bits = [s1 + "."] + ([s2 + "."] if s2 else [])
        if glass:
            _all_o = int(pd.to_numeric(bx["OREB"], errors="coerce").fillna(0).sum())
            bits.append(_ktv_src(f"He has {int(r['orb'])} of their {_all_o} offensive rebounds: find him on every shot", "Box scores, this season") + ".")
        bits.append(_ktv_src(s3, "Box scores, this season") + ".")
        _ktv_add("\U0001f6e1", f"Take away {sur}'s {noun}" + (" and box him out" if glass else ""),
                 f"Synergy tags, tagged film this season: his {noun} {a - b:+.2f} PPP v other teams' on {len(x)}; ours allowed {g - bd:+.2f} on {len(d_)}",
                 " ".join(bits), "Data-Driven", "Defense", impact=_ktv_clip(0.25 + 2 * e), confidence=_ktv_clip(min(len(x), len(d_)) / 40))
        wrote = True
    return wrote


def _ktv_mk_our_best(S, st, oth, stopped, attacked):
    mn = int(globals().get("KTV_OUR_BEST_MIN", 10))
    noun = {"pt:spot-up": ("spot-ups", "on spot-ups"), "pt:cut": ("cuts", "on cuts"), "pt:post-up": ("post-ups", "posting up"),
            "pt:off screen": ("off-ball screens", "coming off screens"), "pt:iso": ("one-on-ones", "in isolation"),
            "pt:p&r ball handler": ("ball screens", "handling the ball screen"), "pt:hand off": ("handoffs", "on handoffs")}
    rot = {str(x).strip().lower() for x in _ktv_rotation_box(True).index}
    c = []
    for k, (nn, how) in noun.items():
        b = _ktv_mk_others("ourO", k)[0]
        if b is None:
            continue
        x = S["ourO"][S["ourO"]["_k"].map(lambda ks: k in ks)]
        for p, g in x.groupby(x["player"].astype(str).str.strip()):
            if len(g) >= mn and float(g["_pts"].mean()) - b >= 0.20 and (not rot or p.lower() in rot) and p.lower() not in _KTV_WITHIN_SKIP:
                c.append(((float(g["_pts"].mean()) - b) * len(g) ** 0.5, p, nn, how, g, b))
    c.sort(key=lambda z: -z[0])
    pick, seen = [], set()
    for z in c:
        if z[1] not in seen:
            seen.add(z[1])
            pick.append(z)
    pick = pick[:3]
    if not pick:
        return False
    bits = []
    for _e, p, nn, how, g, b in pick:
        sx = f"{uww_surname(p)} scores {g['_pts'].mean():.2f} PPP {how} ({len(g)} Poss), {_ktv_vs_others(b)}"
        lk = _ktv_looks(g).astype(str).str.strip()
        lk = lk[~lk.str.lower().isin(_KTV_WITHIN_SKIP | {"none", "nan"}) & ~lk.str.lower().str.contains(r"^(?:no play call|blob|slob|elob)\b|isolation", regex=True)]
        q = g.loc[lk.index].groupby(lk)["_pts"].agg(["mean", "count"])
        q = q[(q["count"] >= 2) & (q["mean"] >= g["_pts"].mean() - 0.25)].sort_values(["count", "mean"], ascending=False).head(2)
        _ktv_links_at(sx, [(f"({len(g)} Poss", g)], f"{uww_surname(p)} {nn}")
        bits.append(sx + (" -- most out of " + _ktv_and([str(i) for i in q.index]) if len(q) else "") + ".")
    _byn = {}
    for z in pick:
        _byn.setdefault(z[2], []).append(uww_surname(z[1]))
    _hp = [f"{_ktv_and(v_)} {n_}" for n_, v_ in _byn.items()]
    hd = "Get " + (_hp[0] if len(_hp) == 1 else ", ".join(_hp[:-1]) + (", and " if any(" and " in x_ for x_ in _hp) else " and ") + _hp[-1])
    _ktv_add("\U0001f3af", hd, "Synergy tags, tagged film this season: " + "; ".join(
                 f"{uww_surname(z[1])} {z[2]} {z[4]['_pts'].mean() - z[5]:+.2f} PPP v other teams on {len(z[4])}" for z in pick),
             " ".join(bits), "Data-Driven", "Offense", impact=_ktv_clip(0.25 + pick[0][4]["_pts"].mean() - pick[0][5]),
             confidence=_ktv_clip(sum(len(z[4]) for z in pick) / 40))
    return True


def ktv_shot_quality_keys(net, full):
    """the Offense / Defense shot-quality keys (see the CONFIRMED CHANGE above); True when at least one was written."""
    opp_ev, our_ev = _ktv_load("uww_opponent_prior_games_pbp"), _ktv_load("uww_pbp_events")
    vs_them = _ktv_shot_table(opp_ev, _ktv_short, against=True)       # every team's shots against them
    theirs = _ktv_shot_table(opp_ev, _ktv_short)                      # their own shots
    ours = _ktv_shot_table(our_ev, "Whitewater")                      # our own shots
    wrote = False
    att = _ktv_shot_edges(vs_them, better=True)
    # CONFIRMED CHANGE (requested 12/7: "This is really hard to understand as a coach. Can you tell me if it's actually important
    # information compared to other teams that Alma played? If we really are good at ball screens and finding the roller, then you
    # need to list the plays that we do that on."). Three rules, for any opponent:
    #  1. a kind of shot is a weakness only if their opponents beat BOTH Alma's own average AND what every OTHER defense on file
    #     allows on that kind (their opponents' defenses in Alma's games, ours and our opponents' in ours) by KTV_SQ_GAP_OTHERS
    #     (0.10 points a shot = 5 eFG points). Alma's cuts (56% v 59% elsewhere) drop out.
    #  2. the bullet says it in that order: what they allow, what other defenses allow, what they allow on everything.
    #  3. for a play type (ball screen, roll man, cuts, post-ups ...) our own possessions of it follow: PPP against our
    #     average, the looks we run it in that score best, and who finishes it best -- each opening its plays in Synergy.
    others = _ktv_shot_table_others(opp_ev, our_ev)
    _g2 = float(globals().get("KTV_SQ_GAP_OTHERS", 0.10))
    att = [x for x in att if others.get(x[0]) and others[x[0]][0] >= int(globals().get("KTV_SQ_MIN_SHOTS", 10))
           and x[2] - others[x[0]][1] / others[x[0]][0] >= _g2]
    if _KTV_MATCHUP_KINDS:
        att = []                         # (12/7) the matchup engine below writes the offense key instead
    if att:
        bits, fams = [], []
        _pr = [x for x in att if x[0] in ("pt:p&r ball handler", "pt:p&r roll man")]
        # CONFIRMED CHANGE (requested 12/7: 'Make the key header "Attack them with ball screens, looking for the roller". The first
        # bullet point should say "Their ball-screen defense is the weak spot. Possessions that end with the handler have 15% higher
        # eFG (45 shots ▶) and the roll man have 24% higher eFG (16 ▶), compared to Alma's average eFG allowed (45%)." Remove the
        # second bullet point.'). Said against THEIR average (the other-defenses test above still decides whether it is written);
        # one sentence (a colon, not a period, so the brief keeps it one bullet); an arrow after each shot count opens those shots.
        if _pr:
            _vs = _ktv_shot_events(opp_ev, _ktv_short)
            _pr = sorted(_pr, key=lambda x: x[0])                  # handler first, then roll man
            _ov = _pr[0][3]
            _who = {"pt:p&r ball handler": "the handler", "pt:p&r roll man": "the roll man"}
            _parts = []
            for i_, (k, n, pps, ov) in enumerate(_pr):
                _parts.append((f"{_who[k]} have {50 * (pps - ov):.0f}% higher eFG "
                               f"({n}{' shots' if i_ == 0 else ''})", f"({n}{' shots' if i_ == 0 else ''}", k))
            _sent = ("Their ball-screen defense is the weak spot: possessions that end with "
                     + " and ".join(p_[0] for p_ in _parts) + f", compared to {_ktv_nm}'s average eFG allowed ({50 * _ov:.0f}%)")
            bits.append(_ktv_src(_sent, f"Synergy shot tags: every team's shots against {_ktv_nm}; the other defenses on file allow "
                                 + " and ".join(f"{50 * others[k][1] / others[k][0]:.0f}% ({_who[k]})" for k, *_ in _pr)))
            for _txt, _anc, k in _parts:
                _ktv_link_at(_sent, _anc, _vs[_vs["_kinds"].map(lambda ks: k in ks)], f"{_KTV_SQ_LAB[k][0].capitalize()} against {_ktv_nm}")
            fams.append(tuple(k for k, *_ in _pr))
        for k, n, pps, ov in att:
            if k in ("pt:p&r ball handler", "pt:p&r roll man"):
                continue
            o = others[k][1] / others[k][0]
            bits.append(_ktv_src(f"On {_KTV_SQ_LAB[k][0]}, teams shoot {50 * pps:.0f}% eFG against {_ktv_nm} ({n} shots); the other "
                                 f"defenses on our film allow {50 * o:.0f}%, and {_ktv_nm} allow {50 * ov:.0f}% on everything",
                                 f"Synergy shot tags: every team's shots against {_ktv_nm} and against every other defense on file"))
            if k.startswith("pt:"):
                fams.append((k,))
        for fam in fams:
            bits.extend(_ktv_sq_our_plays(fam))
        _hd_sq = ("Attack them with ball screens" + (", looking for the roller" if any(k == "pt:p&r roll man" for k, *_ in _pr) else "")
                  if _pr else f"Better shots against {_ktv_nm}'s defense: " + ", ".join(_KTV_SQ_LAB[k][1] for k, *_ in att[:2]))
        _ktv_add("\U0001f3af", _hd_sq,
                 f"Four factors, shot quality (eFG%): PPG difference {net:+.1f}\nOther defenses on file: "
                 + "; ".join(f"{_KTV_SQ_LAB[k][0]} {50 * others[k][1] / others[k][0]:.0f}% on {others[k][0]} shots" for k, *_ in att),
                 " ".join(b.rstrip(".") + "." for b in bits), "Data-Driven", "Offense",
                 impact=min(1.0, 0.3 + abs(net) / full), confidence=min(1.0, vs_them["_all"][0] / 150))
        wrote = True
    # CONFIRMED CHANGE (requested 12/7, on "Make Alma take worse shots: give them guarded threes" -- "Analyze this key and tell me a
    # better way to explain this in clear language for coaches that don't fully understand technical metrics. Is the guarded 3's
    # information that different than their overall average?" -> "Build all of those", with his own wording for the three key:
    #   "Contest every three * They make 37% of open threes, but that drops to 29% when guarded * They get most of their open
    #    threes from XXX play calls * We currently give up XXX open threes per game and it happens most often when XXX.").
    # The guarded-three line compared a three's eFG with ALL their shots, and every team on our film makes 29% of guarded threes.
    # Rules, for any opponent:
    #   1. plain numbers -- "make 24 of 40 (60%)", no eFG on a single kind of shot
    #   2. like with like -- open threes against guarded threes; every other kind against the SAME kind by every other offense on
    #      our film (their opponents in their games, both teams in ours, a game against them left out)
    #   3. a kind is written only when this team is KTV_SQ_DEF_GAP (5) points better or worse than the other offenses on it,
    #   4. on KTV_SQ_DEF_MIN (20)+ shots
    #   5. "Contest every three" when their open threes beat their guarded ones by KTV_CONTEST_GAP (6)+ points (20+ each) and they
    #      make open threes at least as well as other teams do; it then owns the three-point kinds.
    # CONFIRMED CHANGE (requested 12/7, "Who are the other teams?" -> "These types of comparisons need to be upcoming opponent
    # (Alma) compared to what we have given up on defense this year."). The yardstick is OUR defense: every shot our opponents
    # took against us this season (a game against this opponent left out), not every other offense on file -- that pool was
    # more than a third our own shots.
    _own_sh = _ktv_shot_events(opp_ev, _ktv_short, own=True)
    _oth_sh = _ktv_shot_events(our_ev[~our_ev["opponent"].astype(str).str.contains(re.escape(str(_ktv_nm)), case=False, na=False)]
                               if our_ev is not None and not our_ev.empty and "opponent" in our_ev.columns else our_ev,
                               "Whitewater", own=False)
    _mn = int(globals().get("KTV_SQ_DEF_MIN", 20))
    _mn_us = int(globals().get("KTV_SQ_DEF_MIN_US", 10))       # shots against us on that kind
    _fg = lambda e_, k: (lambda x: (int(len(x)), int((x["event_type"] == "made_shot").sum())))(e_[e_["_kinds"].map(lambda ks: k in ks)]) \
        if len(e_) else (0, 0)                                                                                     # noqa: E731
    _pc = lambda t: 100.0 * t[1] / t[0] if t[0] else None                                                          # noqa: E731
    _rows_of = lambda e_, k: e_[e_["_kinds"].map(lambda ks: k in ks)]                                              # noqa: E731
    _o3, _g3 = _fg(_own_sh, "open three"), _fg(_own_sh, "guarded three")
    _xo3 = _fg(_oth_sh, "open three")
    # (12/7) the open-v-guarded gap is the finding; what we give up on open threes is the key's last bullet
    _contest = (_o3[0] >= _mn and _g3[0] >= _mn and _pc(_o3) - _pc(_g3) >= float(globals().get("KTV_CONTEST_GAP", 6)))
    if _contest:
        # CONFIRMED CHANGE (requested 12/12: "Yes, build those." -- the Cal Lutheran Defense review)
        _b1 = (f"They make {_pc(_o3):.0f}% of open threes ({_o3[1]} of {_o3[0]}), but that drops to {_pc(_g3):.0f}% when guarded "
               f"({_g3[1]} of {_g3[0]})")
        _ktv_links_at(_b1, [(f"({_o3[1]} of {_o3[0]}", _rows_of(_own_sh, "open three")),
                            (f"({_g3[1]} of {_g3[0]}", _rows_of(_own_sh, "guarded three"))], f"{_ktv_nm} threes")
        # a team that makes its open threes LESS than teams usually do against us: say so, score it lower, and the headline is about
        # not flying by -- the closeout that over-runs a poor shooter is how the drive starts (Cal Lutheran: 29% open, 55% on drives)
        _poor3 = _xo3[0] >= _mn and _pc(_o3) <= _pc(_xo3) - float(globals().get("KTV_CONTEST_POOR_GAP", 3))
        if _poor3:
            _b1 += (f"; their {_pc(_o3):.0f}% on open threes is below the {_pc(_xo3):.0f}% teams make against us, so a closeout that "
                    "flies by them costs more than the three")
        bits = [_b1 + "."]
        # where their open threes come from: the coaches' play calls when most are tagged, else Synergy's start of the play
        _op = _rows_of(_own_sh, "open three")
        _oc = _ktv_shot_clips(_op)
        _lk = _ktv_looks(_oc).dropna().astype(str).str.strip() if len(_oc) else pd.Series(dtype=object)
        _lk = _lk[~_lk.str.lower().isin(_KTV_WITHIN_SKIP | {"none", "nan"})]
        _lv = _lk.value_counts()
        _cr = _op["video_description"].map(_ktv_open3_source)
        _cv = _cr.value_counts()
        if len(_lv) and _lk.size >= 0.5 * len(_op):
            _b2 = "They get most of their open threes from " + _ktv_and([f"{k} ({v})" for k, v in _lv.head(3).items()])
            _ktv_links_at(_b2, [(f"{k} ({v}", _oc.loc[_lk.index[_lk == k]]) for k, v in _lv.head(3).items()], f"{_ktv_nm} open threes")
        else:
            _b2 = ("They get most of their open threes " + _ktv_and([f"{k} ({v} of {len(_op)})" for k, v in _cv.head(2).items()])
                   + (f"; only {_lk.size} have a play call tagged: " + ", ".join(f"{k} ({v})" for k, v in _lv.head(3).items())
                      if len(_lv) else ""))     # (12/16) "; none has a play call tagged yet" told a coach nothing -- the red flag says it
            _ktv_links_at(_b2, [(f"{k} ({v} of {len(_op)}", _op[_cr == k]) for k, v in _cv.head(2).items()]
                          + [(f"{k} ({v}", _oc.loc[_lk.index[_lk == k]]) for k, v in _lv.head(3).items()], f"{_ktv_nm} open threes")
        bits.append(_b2 + ".")
        # what we give up
        _us_sh = _ktv_shot_events(our_ev, "Whitewater", own=False)
        _ug = our_ev["game_date"].nunique() if our_ev is not None and not our_ev.empty and "game_date" in our_ev.columns else 0
        _uo = _rows_of(_us_sh, "open three")
        if _ug and len(_uo):
            _ucr = _uo["video_description"].map(lambda d_: _ktv_open3_source(d_, we=True))
            _ucv = _ucr.value_counts()
            _b3 = (f"We currently give up {len(_uo) / _ug:.1f} open threes per game and it happens most often "
                   + _ktv_and([f"{k} ({v} of {len(_uo)})" for k, v in _ucv.head(2).items()]))
            _ktv_links_at(_b3, [(f"{len(_uo) / _ug:.1f} open threes per game", _uo)]
                          + [(f"{k} ({v} of {len(_uo)}", _uo[_ucr == k]) for k, v in _ucv.head(2).items()], "Open threes against us")
            bits.append(_b3 + ".")
        # CONFIRMED CHANGE (12/16, requested: "Build all of them" -- "the shooter exception on the threes key"). A team that shoots
        # threes poorly still has its shooters: a player with KTV_SHOOTER_MIN_3PA (15)+ threes at 36%+ and 8+ points over his team
        # is named in the headline and gets the first line after the finding, so "live with their threes" never covers him. The
        # separate "Close out on <him>" key is then folded into this one (below, after every key is built).
        _shooters = []
        try:
            _bx3 = _ktv_load("uww_opponent_prior_games_box_score")
            _bx3 = _bx3[_bx3["team"].astype(str) == str(_ktv_short)]
            _p3 = _bx3.assign(**{c: pd.to_numeric(_bx3[c], errors="coerce").fillna(0) for c in ("FG3M", "FG3A")}) \
                .groupby("player")[["FG3M", "FG3A"]].sum()
            _tp3 = 100 * _p3["FG3M"].sum() / _p3["FG3A"].sum() if _p3["FG3A"].sum() else None
            _p3 = _p3[_p3["FG3A"] >= int(globals().get("KTV_SHOOTER_MIN_3PA", 15))]
            _p3 = _p3.assign(pct=100 * _p3["FG3M"] / _p3["FG3A"])
            if _tp3 is not None:
                # CONFIRMED CHANGE (requested 12/29, the UW-River Falls review: the key named Bayramlar only, not Drew Tengblad (15 of
                # 37) or Havlik (12 of 26), and never said Postel is 10 of 44). A team we contest: every shooter at 36%+ on 15+
                # is named, up to three, and a 15+ attempt player at 28% or worse is the one to help off.
                _alls3 = _p3.copy()
                _fine3 = _tp3 >= float(globals().get("KTV_STOP3_MIN_PCT", 31)) and not _poor3
                _p3 = _p3[(_p3["pct"] >= 36) & ((_p3["pct"] >= _tp3 + 8) | _fine3)].sort_values("FG3A", ascending=False).head(3 if _fine3 else 2)
                _leave3 = _alls3[(_alls3["pct"] <= float(globals().get("KTV_LEAVE3_MAX_PCT", 28)))].sort_values("FG3A", ascending=False).head(1) if _fine3 else _alls3.iloc[0:0]
                if len(_leave3):
                    _lvn = uww_surname(str(_leave3.index[0]))
                    globals()["_KTV_THREES_LEAVE"] = _lvn
                for _pn3, _r3 in _p3.iterrows():
                    _shooters.append(uww_surname(str(_pn3)))
                if len(_p3) and _fine3:
                    bits.insert(1, _ktv_src("Stay home on " + _ktv_and([f"{uww_surname(str(n_))} ({int(r_['FG3M'])} of {int(r_['FG3A'])}, {r_['pct']:.0f}%)"
                                                              for n_, r_ in _p3.iterrows()]) + ".", "Box scores, this season"))
                    if len(_leave3):
                        _l3r = _leave3.iloc[0]
                        bits.insert(2, _ktv_src(f"Help off {_lvn} ({int(_l3r['FG3M'])} of {int(_l3r['FG3A'])}, {_l3r['pct']:.0f}%).",
                                                "Box scores, this season"))
                elif len(_p3):
                    bits.insert(1, "Except " + _ktv_and([f"{uww_surname(str(n_))}: {r_['pct']:.0f}% from three ({int(r_['FG3M'])} of "
                                                         f"{int(r_['FG3A'])})" for n_, r_ in _p3.iterrows()])
                                + f", against {_tp3:.0f}% for the team -- close out on {'him' if len(_p3) == 1 else 'them'}.")
        except Exception as _s3e:
            _ktv_problems.append(f"threes key shooters: {type(_s3e).__name__}: {_s3e}")
        globals()["_KTV_THREES_EXCEPT"] = list(_shooters)
        _lv_name = globals().pop("_KTV_THREES_LEAVE", None)
        # CONFIRMED CHANGE (requested 12/17: "build all of these" -- the Caltech review: "Contest every three" told us to close out
        # hard on a team that makes 27% of its threes, against the Williamson / Geffen / Balami cards' "live with his threes").
        # A team under KTV_STOP3_MIN_PCT (31%) from three in the box scores (40+ attempts) gets "Live with their threes" -- the help
        # belongs in the paint -- with its shooters named as the exception; the "every closeout is a real one" lineup line is left
        # off (_KTV_THREES_COLD), and the key is scored like the poor-shooting one.
        _c3t = _ktv_team_3p()
        _cold3 = bool(_c3t[0] is not None and _c3t[1] >= 40 and _c3t[0] < float(globals().get("KTV_STOP3_MIN_PCT", 31)))
        globals()["_KTV_THREES_COLD"] = bool(_cold3)
        _h3 = ("Live with their threes" if _cold3 else "Contest threes without flying by" if _poor3 else "Contest every three")
        if _shooters and (_poor3 or _cold3):
            _h3 += ", except " + _ktv_and(_shooters) + ": close out"
        elif _lv_name and _h3 == "Contest every three":
            _h3 = f"Contest every three, except {_lv_name}: help off him"
        if _cold3:
            bits.insert(0, f"They make {_c3t[0]:.0f}% of their threes as a team ({_c3t[2]} of {_c3t[1]}), "
                           "so the three is the shot to give them -- the help goes to the paint.")
        _ktv_add("\U0001f6e1", _h3,
                 f"Synergy shot tags, this season: {_ktv_nm} open threes {_o3[1]}/{_o3[0]}, guarded {_g3[1]}/{_g3[0]}; open threes "
                 f"against our defense {_xo3[1]}/{_xo3[0]} ({_pc(_xo3) or 0:.0f}%)",
                 " ".join(bits), "Data-Driven", "Defense",
                 impact=min(1.0, 0.3 + (_pc(_o3) - _pc(_g3)) / 20) * (float(globals().get("KTV_CONTEST_POOR_W", 0.5)) if (_poor3 or _cold3) else 1.0),
                 confidence=min(1.0, min(_o3[0], _g3[0]) / 40))
        wrote = True
    # every other kind of shot, against the same kind by the other offenses on our film
    _gap = float(globals().get("KTV_SQ_DEF_GAP", 5))
    tk, gv = [], []
    if _KTV_MATCHUP_KINDS:               # (12/7) the matchup engine writes these keys instead
        return _ktv_matchup_kind_keys(net, full) or wrote
    _own_pct = 100.0 * float((_own_sh["event_type"] == "made_shot").mean()) if len(_own_sh) else 0.0
    for k in _KTV_SQ_LAB:
        # (12/7) with "Contest every three" written, no kind that is mostly threes may say "give them" -- it would contradict it
        if _contest and k in ("three", "open three", "guarded three", "catch-and-shoot", "pt:spot-up"):
            continue
        t_, x_ = _fg(_own_sh, k), _fg(_oth_sh, k)
        if t_[0] < _mn or x_[0] < _mn_us:
            continue
        d_ = _pc(t_) - _pc(x_)
        # (12/7) and on the same side of THEIR own average: "take away" a shot they make better than they usually do,
        # "give them" one they make worse -- Alma's transition (56%, we allow 64%) is never a shot to give them
        if d_ >= _gap and _pc(t_) > _own_pct:
            tk.append((k, t_, x_, d_))
        elif d_ <= -_gap and _pc(t_) < _own_pct:
            gv.append((k, t_, x_, d_))
    tk.sort(key=lambda z: -z[3] * z[1][0])
    gv.sort(key=lambda z: z[3] * z[1][0])
    if tk or gv:
        bits = []
        for k, t_, x_, d_ in tk[:2] + gv[:2]:
            _nn = _KTV_SQ_NOUN.get(k, _KTV_SQ_LAB[k][0])
            _sx = f"They make {t_[1]} of {t_[0]} {_nn} ({_pc(t_):.0f}%); we allow {_pc(x_):.0f}% on them ({x_[1]} of {x_[0]})"
            _ktv_links_at(_sx, [(f"{t_[1]} of {t_[0]} {_nn}", _rows_of(_own_sh, k))], f"{_ktv_nm} {_nn}")
            _ktv_links_at(_sx, [(f"({x_[1]} of {x_[0]}", _rows_of(_oth_sh, k))], f"{_nn} against us")
            bits.append(_ktv_src(_sx, f"Synergy shot tags: {_ktv_nm}'s own shots and our opponents' shots against us"))
        hv = [_KTV_SQ_LAB[k][2] for k, *_ in tk[:1]] + [f"give them {_KTV_SQ_LAB[k][0]}" for k, *_ in gv[:1]]
        _ktv_add("\U0001f6e1", f"Make {_ktv_nm} take worse shots: " + ", ".join(hv), f"Four factors, shot quality (eFG%): PPG difference {net:+.1f}",
                 ". ".join(bits) + ".", "Data-Driven", "Defense",
                 impact=min(1.0, 0.3 + abs(net) / full), confidence=min(1.0, theirs["_all"][0] / 150))
        wrote = True
    return wrote



def ktv_four_factors():
    """{factor: {"us", "them", "net", "real"}} plus "_games" / "_pace" -- {} when either team has no box score yet."""
    _ub, _ob = _ktv_load("uww_pbp_box_score"), _ktv_load("uww_opponent_prior_games_box_score")
    if _ub.empty or _ob.empty or "team" not in _ub.columns or "team" not in _ob.columns:
        return {}
    _us = _ub[_ub["team"].astype(str).str.contains("Whitewater", case=False, na=False)]
    _usa = _ub[~_ub.index.isin(_us.index)]
    _them = _ob[_ob["team"].astype(str).str.strip() == str(_ktv_short).strip()]
    if _them.empty and _ktv_nm:
        _them = _ob[_ob["team"].astype(str).str.contains(re.escape(str(_ktv_nm)), case=False, na=False)]
    _thema = _ob[~_ob.index.isin(_them.index)]
    if _us.empty or _them.empty or "game_date" not in _us.columns or "game_date" not in _them.columns:
        return {}
    _gu, _gt = _us["game_date"].nunique(), _them["game_date"].nunique()
    if not _gu or not _gt:
        return {}

    def _ff(tb, ob):
        _t = lambda d, c: float(pd.to_numeric(d[c], errors="coerce").sum()) if c in d.columns else 0.0  # noqa: E731
        fgm, fga, fg3m = _t(tb, "FGM"), _t(tb, "FGA"), _t(tb, "FG3M")
        to, fta, oreb, ftm = _t(tb, "TO"), _t(tb, "FTA"), _t(tb, "OREB"), _t(tb, "FTM")
        odreb = _t(ob, "DREB")
        p = fga - oreb + to + 0.475 * fta
        return {"eFG": (fgm + 0.5 * fg3m) / fga * 100 if fga else None, "TOV": to / p * 100 if p else None,
                "ORB": oreb / (oreb + odreb) * 100 if (oreb + odreb) else None, "FTR": fta / fga * 100 if fga else None,
                "FGpct": fgm / fga * 100 if fga else None, "FTpct": ftm / fta * 100 if fta else None, "poss": p}
    OUR, OURD, THR, THRD = _ff(_us, _usa), _ff(_usa, _us), _ff(_them, _thema), _ff(_thema, _them)
    if any(x[k] is None for x in (OUR, OURD, THR, THRD) for k in ("eFG", "TOV", "ORB", "FTR", "FGpct")):
        return {}
    EU = {k: (OUR[k] + THRD[k]) / 2 for k in ("eFG", "TOV", "ORB", "FTR", "FGpct")}
    ET = {k: (THR[k] + OURD[k]) / 2 for k in ("eFG", "TOV", "ORB", "FTR", "FGpct")}
    pos_g = (OUR["poss"] / _gu + THR["poss"] / _gt) / 2
    ftp = ((OUR["FTpct"] if OUR["FTpct"] is not None else 68.0) + (THR["FTpct"] if THR["FTpct"] is not None else 68.0)) / 2 / 100

    def _fga(f):
        return pos_g * (1 - f["TOV"] / 100) / (1 + 0.475 * f["FTR"] / 100 - f["ORB"] / 100 * (1 - f["FGpct"] / 100))

    def _pts(f):
        return 2 * f["eFG"] / 100 * _fga(f) + f["FTR"] / 100 * _fga(f) * ftp

    def _cnt(f):
        a = _fga(f)
        return {"eFG": 2 * f["eFG"] / 100 * a, "TOV": f["TOV"] / 100 * pos_g,
                "ORB": f["ORB"] / 100 * (1 - f["FGpct"] / 100) * a, "FTR": f["FTR"] / 100 * a}
    pu = _pts(EU)
    cu, ct = _cnt(EU), _cnt(ET)
    out = {"_games": (_gu, _gt), "_pace": pos_g, "_expected": (pu, _pts(ET)), "_raw": (OUR, OURD, THR, THRD)}
    for k in ("eFG", "TOV", "ORB", "FTR"):
        sw = dict(EU)
        sw[k] = ET[k]
        if k == "eFG":
            sw["FGpct"] = ET["FGpct"]
        out[k] = {"us": EU[k], "them": ET[k], "net": pu - _pts(sw), "cu": cu[k], "ct": ct[k]}
    return out


def _ktv_ff_size(net):
    """CONFIRMED CHANGE (12/16, requested: "Build all of them" -- "rank keys by what each four-factor edge is worth in points").
    The size of a four-factor edge on the 0-1 scale every key's score uses: its points a game over KTV_FF_FULL_PPG (3.0), so a
    +1.5 rebounding edge counts three times a -0.5 turnover edge, whichever key carries it."""
    try:
        return min(1.0, abs(float(net)) / float(globals().get("KTV_FF_FULL_PPG", 3.0)))
    except Exception:
        return 0.0


_KTV_FF = {}
try:
    _KTV_FF = ktv_four_factors()
    if _KTV_FF:
        _ffg = _KTV_FF["_games"]
        _ffsrc = f"Box scores: the four-factor model, our {_ffg[0]} games and {_ktv_nm}'s {_ffg[1]}"
        _FULL = float(globals().get("KTV_FF_FULL_PPG", 3.0))      # (12/16) was 6.0 -- see _ktv_ff_size
        _rank = sorted(("eFG", "TOV", "ORB", "FTR"), key=lambda k: -abs(_KTV_FF[k]["net"]))
        _FF_SAY = {
            "eFG": ("shot quality (eFG%)", "%", "points from the floor",
                    "Get the better shots: win the shot-quality battle (eFG%)", "Close the shot-quality gap (eFG%)"),
            "TOV": ("turnover rate (TOV%)", "%", "giveaways",
                    "Win the turnover battle (TOV%)", "Close the turnover gap (TOV%)"),
            "ORB": ("offensive rebounding (ORB%)", "%", "second shots",
                    "Win the offensive-rebounding battle (ORB%)", "Close the offensive-rebounding gap (ORB%)"),
            "FTR": ("free-throw rate", "", "free throws",
                    "Win the free-throw battle (free-throw rate)", "Close the free-throw gap (free-throw rate)"),
        }
        _ORD = {0: "the biggest", 1: "the second-biggest", 2: "the third", 3: "the smallest"}
        for _k in ("eFG", "TOV", "ORB", "FTR"):
            _f = _KTV_FF[_k]
            _nm_, _u_, _what, _h_up, _h_dn = _FF_SAY[_k]
            _net = _f["net"]
            _s1 = _ktv_src(f"Four factors, {_nm_}: we should be at {_f['us']:.1f}{_u_} here and {_ktv_nm} at {_f['them']:.1f}{_u_} "
                           f"-- {_f['cu']:.0f} v {_f['ct']:.0f} {_what}", _ffsrc)
            _s2 = _ktv_src(f"It is worth {_net:+.1f} points a game to us, {_ORD[_rank.index(_k)]} of the four", _ffsrc)
            # CONFIRMED CHANGE (requested 12/5, Alma's Intangibles card: "Close the shot-quality gap (eFG%)" and "Win the free-throw
            # battle" were filed under Intangibles). A four-factor gap is an offense or a defense number: the side that drives it
            # decides. With typical = the mean of the four rates (our offense, what we allow, their offense, what they allow), the
            # driver is our offense (how far ours sits from typical) or their offense (how far theirs does), in the direction of
            # the gap; the reasoning says both: "We shoot 47.0% eFG and Alma allow 45.4%; Alma shoot 55.0% and we allow 49.8%."
            _OUR, _OURD, _THR, _THRD = (x[_k] for x in _KTV_FF["_raw"])
            _sg = -1.0 if _k == "TOV" else 1.0
            # our side of the gap is our offense against their defense (EU), theirs is their offense against our defense (ET);
            # each is measured against a typical rate (KTV_FF_NORMS -- a matchup's own mean can't be used: it sits exactly
            # halfway between EU and ET, so both sides would always tie)
            _typ = float((globals().get("KTV_FF_NORMS") or {"eFG": 50.0, "TOV": 17.0, "ORB": 29.0, "FTR": 32.0})[_k])
            _EU, _ET = (_OUR + _THRD) / 2, (_THR + _OURD) / 2
            if _net < 0:
                _d_off, _d_def = (_typ - _EU) * _sg, (_ET - _typ) * _sg
            else:
                _d_off, _d_def = (_EU - _typ) * _sg, (_typ - _ET) * _sg
            _cat = "Defense" if _d_def > _d_off else "Offense"
            _vb = {"eFG": ("shoot", "% eFG"), "TOV": ("turn it over on", "% of possessions"),
                   "ORB": ("rebound", "% of misses on offense"), "FTR": ("get", " free throws per 100 shots")}[_k]
            _s3 = _ktv_src(f"We {_vb[0]} {_OUR:.1f}{_vb[1]} and {_ktv_nm} allow {_THRD:.1f}; {_ktv_nm} {_vb[0]} {_THR:.1f} and "
                           f"we allow {_OURD:.1f}", _ffsrc)
            if _k == "eFG" and globals().get("KTV_SHOT_QUALITY_KEYS", True):
                try:
                    if ktv_shot_quality_keys(_net, _FULL):
                        continue          # the specific keys replace the bare "Close the shot-quality gap"
                except Exception as _sqe:
                    _ktv_problems.append(f"Shot-quality keys: {type(_sqe).__name__}: {_sqe}")
                continue                  # nothing specific to say: not a key (Team Comparison still shows the gap)
            # (12/6, item 40: "ORB% (+0.1 a game)") a bare four-factor key needs KTV_FF_MIN_PPG (1.0) points a game behind it
            if abs(_net) < float(globals().get("KTV_FF_MIN_PPG", 1.0)):
                continue
            # CONFIRMED CHANGE (12/16, the Cal Lutheran KTV review): the headline says what to do on the end the edge comes from.
            # Cal Lutheran's +1.5 rebounding edge to us is THEIR missing offensive rebounding (they get 20.9% of their misses
            # back), not ours, so it is a Defense key -- "Win the offensive-rebounding battle" read as "crash the glass".
            _hd = _h_up if _net >= 0 else _h_dn
            if _k == "ORB":
                _hd = {("Offense", True): "Crash the offensive glass", ("Offense", False): "Close the offensive-rebounding gap",
                       ("Defense", True): "Finish every stop with the rebound: they rarely get their misses back",
                       ("Defense", False): "Box out: they get their misses back"}[(_cat, _net >= 0)]
            _ktv_add("\U0001f4ca", _hd, f"Team Comparison, Four Factors: PPG difference {_net:+.1f}",
                     _s1 + ". " + _s3 + ". " + _s2 + ".", "Data-Driven", _cat,
                     impact=_ktv_ff_size(_net), confidence=1.0)
except Exception as _ffe:
    _ktv_problems.append(f"Four-factor keys: {type(_ffe).__name__}: {_ffe}")


# CONFIRMED CHANGE (requested 12/4, on Team Comparison's "What we do better" / "What they do better" cards: "Do a similar thing
# with these two cards" -- i.e. what the four factors got). Every season average those two cards show (the biggest edge each way
# and the next two, KTV_TS_KEYS_PER_SIDE = 3) is a Key to Victory -- its own key, or folded into a key on the same subject. The
# averages are 87's strip (_sb_team_line: per game from the play-by-play box scores; points against from the other side of the
# same games) and the cards' ranking (gap relative to the larger number); 87 checks the two agree. The size of the edge is
# that relative gap / KTV_TS_FULL_REL (0.40 = the full edge), so a key's score rises with the gap.
_KTV_TS = []


def ktv_season_edges():
    """[{label, us, them, ours, gap}] -- the rows 87's strip ranks, same rule (both numbers, a real difference)."""
    _ub, _ob = _ktv_load("uww_pbp_box_score"), _ktv_load("uww_opponent_prior_games_box_score")

    def _line(box, team, invert=False):
        if box.empty or "team" not in box.columns:
            return {}
        m = box["team"].astype(str) == str(team)
        rows = box[~m] if invert else box[m]
        g = rows["game_date"].nunique() if "game_date" in rows.columns and not rows.empty else 0
        if not g:
            return {}
        t = {c: float(pd.to_numeric(rows[c], errors="coerce").sum()) if c in rows.columns else 0.0
             for c in ("PTS", "FGM", "FGA", "FG3M", "FG3A", "REB", "AST", "STL", "BLK", "TO")}
        pct = lambda a, b: round(100 * a / b, 1) if b else None  # noqa: E731
        return {"games": g, "PTS": t["PTS"] / g, "REB": t["REB"] / g, "AST": t["AST"] / g, "TO": t["TO"] / g,
                "STL": t["STL"] / g, "BLK": t["BLK"] / g, "FG%": pct(t["FGM"], t["FGA"]), "3P%": pct(t["FG3M"], t["FG3A"])}
    us, them = _line(_ub, "UW-Whitewater"), _line(_ob, _ktv_short)
    us_a, them_a = _line(_ub, "UW-Whitewater", True), _line(_ob, _ktv_short, True)
    if not us or not them:
        return []
    out = []
    for label, key, hib in (("Points", "PTS", True), ("Points Against", None, False), ("Field Goal %", "FG%", True),
                            ("3PT %", "3P%", True), ("Rebounds", "REB", True), ("Assists", "AST", True),
                            ("Turnovers", "TO", False), ("Steals", "STL", True), ("Blocks", "BLK", True)):
        a, b = (us_a.get("PTS"), them_a.get("PTS")) if key is None else (us.get(key), them.get(key))
        if a is None or b is None or abs(float(a) - float(b)) < 0.05:
            continue
        out.append({"label": label, "us": float(a), "them": float(b), "ours": (float(a) > float(b)) == hib,
                    "gap": abs(float(a) - float(b)) / (max(abs(float(a)), abs(float(b))) or 1.0),
                    "games": (us["games"], them["games"])})
    return out


try:
    _KTV_TS = ktv_season_edges()
    _TSN = int(globals().get("KTV_TS_KEYS_PER_SIDE", 3))
    _TSFULL = float(globals().get("KTV_TS_FULL_REL", 0.40))
    # what each average is called in a headline -- worded so 87 files it with the keys on the same subject
    _TS_WORDS = {"Points": "scoring", "Points Against": "points allowed (defense)",
                 "Field Goal %": "shot quality (field-goal %)", "3PT %": "three-point shooting",
                 "Rebounds": "rebounds", "Assists": "assists (ball movement)", "Turnovers": "turnovers",
                 "Steals": "steals (pressure)", "Blocks": "blocks (rim protection)"}
    _TS_ORD = ["the biggest", "the second-biggest", "the third-biggest", "the fourth-biggest", "the fifth-biggest"]
    # CONFIRMED CHANGE (12/6, items 29 / 40 of the Alma review: "Lean on our edge in steals" called 0.9 steals a game "the
    # biggest edge we have" ahead of 6.3 points allowed, and "Neutralize their edge in scoring" told a coach nothing to do).
    # Season averages stay in the Team Comparison table; they are no longer keys (nor folded into other keys).
    # KTV_SEASON_AVG_KEYS = True brings them back.
    for _mine in ((True, False) if bool(globals().get("KTV_SEASON_AVG_KEYS", False)) else ()):
        # CONFIRMED CHANGE (requested 12/4: "I think we are double counting when we use the Four Factors and the Season Averages
        # for statistics that are extremely similar. I would remove the Season Averages from being keys for these ones."): an
        # average a four-factor key already covers is not a key of its own -- field-goal % (shot quality, eFG%), turnovers
        # (TOV%), rebounds (ORB%). KTV_TS_FOUR_FACTOR_TWINS changes the list; the next average on that side takes its place.
        _twins = set(globals().get("KTV_TS_FOUR_FACTOR_TWINS", ("Field Goal %", "Turnovers", "Rebounds")))
        _side = sorted((r for r in _KTV_TS if r["ours"] is _mine and (not _KTV_FF or r["label"] not in _twins)),
                       key=lambda r: -r["gap"])[:_TSN]
        for _i, _r in enumerate(_side):
            _pct = "%" in _r["label"]
            _unit = " percentage points" if _pct else " a game"
            _diff = abs(_r["us"] - _r["them"])
            _fmt = lambda v: f"{v:.1f}" + ("%" if _pct else "")  # noqa: E731
            _src = f"Box scores: season averages, our {_r['games'][0]} games and {_ktv_nm}'s {_r['games'][1]}"
            _s1 = _ktv_src(f"Season averages, {_r['label'].lower()}: we are at {_fmt(_r['us'])} and {_ktv_nm} at "
                           f"{_fmt(_r['them'])} -- {'us' if _mine else 'them'} by {_diff:.1f}{_unit}", _src)
            _s2 = _ktv_src(f"It is {_TS_ORD[min(_i, 4)]} edge {'we have' if _mine else 'they have'} in the season averages "
                           "(Team Comparison)", _src)
            _hl = (f"Lean on our edge in {_TS_WORDS.get(_r['label'], _r['label'].lower())}" if _mine else
                   f"Neutralize their edge in {_TS_WORDS.get(_r['label'], _r['label'].lower())}")
            # which end of the floor it is about: our offense / our defense, from whose stat it is and which way it points
            # (12/4, "the first 2 and the 4th keys here are all very related to turnover battle"): turnovers, like rebounds,
            # are a battle at both ends, so General -- it folds in with every other turnover key, whichever end they are about
            _cat = {"Points": "Offense", "Field Goal %": "Offense", "3PT %": "Offense", "Assists": "Offense",
                    "Points Against": "Defense", "Steals": "Defense", "Blocks": "Defense"}.get(_r["label"], "General")
            if not _mine and _cat != "General":
                _cat = "Defense" if _cat == "Offense" else "Offense"     # their scoring / shooting = our defense, theirs blocks = our offense
            _ktv_add("\U0001f4ca", _hl, f"Team Comparison, season averages: {_r['label']} {_r['us']:.1f} v {_r['them']:.1f}",
                     _s1 + ". " + _s2 + ".", "Data-Driven", _cat,
                     impact=min(1.0, _r["gap"] / _TSFULL), confidence=1.0)
except Exception as _tse2:
    _ktv_problems.append(f"Season-average keys: {type(_tse2).__name__}: {_tse2}")


# =====================================================================================================================
# CONFIRMED CHANGE (requested 12/6: "Anything related to both offense and defense should be moved to intangibles. Tempo
# would be a good example. Add all 7 of these. #2, 3, 4, 5 and 7 should be Intangibles. #1 and 6 should be Offense if it's
# related to our Offense or Defense if it's related to their Defense."). Seven keys, each a general rule with its own bar --
# none is written for a team whose numbers don't clear it:
#   1 Late and close    tagged clutch possessions (47's clutch: 2nd half / OT, last 5:00, within 8). Their go-to finisher or
#                       look -> Defense; our best finisher or look -> Offense
#   2 Starts of halves  the margin in the first KTV_START_SECONDS (240) of each half, play-by-play       -> Intangibles
#   3 Runs              KTV_RUN_MIN_POINTS (8)+ unanswered points: how often made / given up, who scores
#                       them, and whether a timeout stopped them                                          -> Intangibles
#   4 Up or down 10+    what a team changes on offense and defense 10+ ahead or behind (tagged film, the
#                       team's own games)                                                                 -> Intangibles
#   5 Bonus             how long each team's fouls put the other in the bonus (7th team foul of a half)  -> Intangibles
#   6 Inbounds          BLOB + SLOB against the half-court offense, with the go-to set. Theirs -> Defense, ours -> Offense
#   7 Rest              days since the last game, games in the last 5 days, from the schedules; written
#                       only when one team's rest is unusual                                              -> Intangibles
# Exhibitions never count (rule C4): film through _ktv_this_season, play-by-play and schedules through _ktv_is_exh.
# =====================================================================================================================
import numpy as np
_KTV_INT = "Intangibles"
_KTV_PBP_CACHE = {}
_KTV_HALF_SECONDS = 1200


def _ktv_mmss(s):
    s = int(round(float(s)))
    return f"{s // 60}:{s % 60:02d}"


def _ktv_exh_list():
    if "exh" in _KTV_PBP_CACHE:
        return _KTV_PBP_CACHE["exh"]
    out = []
    try:
        _p = os.path.join(str(globals().get("INPUT_DIR") or ""), "_exhibition_games.csv")
        if os.path.exists(_p):
            for _, _r in pd.read_csv(_p).iterrows():
                out.append((str(_r["game_date"])[:10], str(_r["team"]), str(_r["opponent"])))
    except Exception:
        pass
    _KTV_PBP_CACHE["exh"] = out
    return out


def _ktv_is_exh(date, *teams):
    """An exhibition on inputs/_exhibition_games.csv (02): same date, and the non-D-III opponent's first distinctive word in
    one of the team names (the same match 47's _pl_exhibition_mask uses)."""
    _skip = {"university", "college", "state", "the", "of", "saint", "univ"}
    _txt = " ".join(str(t).lower() for t in teams)
    for _d, _t, _o in _ktv_exh_list():
        if _d != str(date)[:10]:
            continue
        _w = next((x for x in re.findall(r"[a-z]+", _o.lower()) if len(x) >= 4 and x not in _skip), None)
        if _w and _w in _txt:
            return True
    return False


def _ktv_pbp_games(ours):
    """This season's games for one side from the play-by-play, oldest first: [{date, foe, ev}]. ev has period, half (H1 / H2,
    an overtime counted with the second half -- team fouls carry over), secs (seconds left in the period), me (the side's own
    event), pts, et, raw, player. ours=True is UW-Whitewater (uww_pbp_events), False the scouted opponent's own games."""
    k = "us" if ours else "them"
    if k in _KTV_PBP_CACHE:
        return _KTV_PBP_CACHE[k]
    out = []
    try:
        ev = _ktv_this_season(_ktv_load("uww_pbp_events" if ours else "uww_opponent_prior_games_pbp"))
        if ev is not None and not ev.empty and {"game_date", "opponent", "team", "event_type", "period"} <= set(ev.columns):
            for (gd, foe), g in ev.groupby(["game_date", "opponent"], sort=True):
                g = g.sort_values("event_order") if "event_order" in g.columns else g
                tm = g["team"].astype(str)
                me = (tm.str.contains("Whitewater", case=False, na=False) if ours
                      else tm.str.contains(re.escape(str(_ktv_nm)), case=False, na=False))
                if not me.any() or _ktv_is_exh(gd, "UW-Whitewater" if ours else _ktv_short, foe):
                    continue
                per = g["period"].astype(str).str.strip()
                et = g["event_type"].astype(str)
                raw = g["raw_text"].astype(str) if "raw_text" in g.columns else pd.Series("", index=g.index)
                st = pd.to_numeric(g["shot_type"], errors="coerce") if "shot_type" in g.columns else pd.Series(np.nan, index=g.index)
                three = (st == 3) | raw.str.contains(r"\b3PT\b|three", case=False, na=False)
                pts = np.where(et == "made_shot", np.where(three, 3, 2), np.where(et == "free_throw_made", 1, 0))
                half = np.where(per == "H1", "H1", np.where(per.str.contains(r"H2|OT", case=False), "H2", None))
                x = pd.DataFrame({"period": per.values, "half": half, "me": me.values, "pts": pts, "et": et.values,
                                  "raw": raw.values, "team": tm.values,
                                  "player": g["player"].values if "player" in g.columns else None,
                                  "secs": pd.to_numeric(g["time_remaining_seconds"], errors="coerce").values
                                  if "time_remaining_seconds" in g.columns else np.nan})
                x = x[x["half"].notna()].reset_index(drop=True)
                if not x.empty:
                    out.append({"date": str(gd)[:10], "foe": str(foe), "ev": x})
    except Exception as e_:
        _ktv_problems.append(f"Play-by-play for the situation keys: {e_}")
    _KTV_PBP_CACHE[k] = out
    return out


def _ktv_team_timeout(e):
    return (e["et"] == "timeout") & ~e["raw"].str.contains(r"official|\btv\b|media", case=False, na=False)


def _ktv_who(counts, n=2, unit=""):
    """'Dugener (14) and Sykes (9)' from a Series of player -> count, biggest first; unit is added inside the brackets."""
    c = counts[counts.index.astype(str).str.strip().str.lower().isin({"", "nan", "none"}) == False]  # noqa: E712
    c = c.sort_values(ascending=False).head(n)
    return _ktv_and([f"{uww_surname(str(p))} ({v:g}{' ' + unit if unit else ''})" for p, v in c.items()]) if len(c) else ""


KTV_START_SECONDS = int(globals().get("KTV_START_SECONDS", 240))
KTV_SITUATION_MIN_GAMES = int(globals().get("KTV_SITUATION_MIN_GAMES", 4))
KTV_START_MIN_MARGIN = float(globals().get("KTV_START_MIN_MARGIN", 2.0))
KTV_RUN_MIN_POINTS = int(globals().get("KTV_RUN_MIN_POINTS", 8))
KTV_RUNS_PER_GAME = float(globals().get("KTV_RUNS_PER_GAME", 1.0))
KTV_RUNS_MIN_GAP = float(globals().get("KTV_RUNS_MIN_GAP", 0.5))
KTV_BONUS_FOUL = int(globals().get("KTV_BONUS_FOUL", 7))             # NCAA men: the 7th team foul of a half (1-and-1)
KTV_DOUBLE_BONUS_FOUL = int(globals().get("KTV_DOUBLE_BONUS_FOUL", 10))
KTV_BONUS_MIN_GAP = float(globals().get("KTV_BONUS_MIN_GAP", 2.0))  # minutes of bonus a half, this game's two teams apart
KTV_MARGIN_MIN_POSS = int(globals().get("KTV_MARGIN_MIN_POSS", 12))
KTV_MARGIN_MIN_SHIFT = float(globals().get("KTV_MARGIN_MIN_SHIFT", 15.0))
KTV_CLUTCH_MIN_POSS = int(globals().get("KTV_CLUTCH_MIN_POSS", 10))
KTV_CLUTCH_GO_TO_SHARE = float(globals().get("KTV_CLUTCH_GO_TO_SHARE", 0.30))
KTV_IB_MIN_POSS = int(globals().get("KTV_IB_MIN_POSS", 10))
KTV_IB_MIN_GAP = float(globals().get("KTV_IB_MIN_GAP", 0.10))
KTV_REST_TIRED_GAMES = int(globals().get("KTV_REST_TIRED_GAMES", 3))  # this game is their 3rd+ in 5 days
KTV_REST_LAYOFF_DAYS = int(globals().get("KTV_REST_LAYOFF_DAYS", 10))
_KTV_SIT_MIN = f"{KTV_START_SECONDS // 60} minutes"

def _ktv_situation_keys():
    """Keys 1-7 above. A function, so its working names never touch the module-level names other generators use."""
    # ---- 2. Starts of halves ---------------------------------------------------------------------------------------------
    try:
        def _ktv_starts(games):
            rows = []
            for gm in games:
                e = gm["ev"]
                for h in ("H1", "H2"):
                    if not (e["period"] == h).any():
                        continue
                    s = e[(e["period"] == h) & (e["secs"] >= _KTV_HALF_SECONDS - KTV_START_SECONDS)]
                    rows.append({"date": gm["date"], "half": h,
                                 "margin": int(s.loc[s["me"], "pts"].sum() - s.loc[~s["me"], "pts"].sum()),
                                 "sc": s[s["me"] & (s["pts"] > 0)][["player", "pts"]]})
            if not rows:
                return None
            df = pd.DataFrame([{k: r[k] for k in ("date", "half", "margin")} for r in rows])
            sc = pd.concat([r["sc"] for r in rows]) if rows else pd.DataFrame(columns=["player", "pts"])
            return {"games": int(df["date"].nunique()), "n": len(df), "avg": float(df["margin"].mean()),
                    "H1": float(df.loc[df["half"] == "H1", "margin"].mean()), "H2": float(df.loc[df["half"] == "H2", "margin"].mean()),
                    "won": int((df["margin"] > 0).sum()), "lost": int((df["margin"] < 0).sum()),
                    "scorers": sc.groupby("player")["pts"].sum() / max(1, df["date"].nunique())}

        def _ktv_start_story(S):
            """(value, phrase) of the stretch that stands out: every half, or one of them clearly more than the other."""
            if not S:
                return None
            c = []
            if abs(S["avg"]) >= KTV_START_MIN_MARGIN and (S["H1"] * S["H2"] >= 0 or abs(S["avg"]) >= 1.5 * KTV_START_MIN_MARGIN):
                c.append((S["avg"], "each half"))
            for h, ph in (("H1", "games"), ("H2", "the second half")):
                if pd.notna(S[h]) and abs(S[h]) >= 1.5 * KTV_START_MIN_MARGIN:
                    c.append((S[h], ph))
            return max(c, key=lambda t: abs(t[0])) if c else None

        _ST_T, _ST_U = _ktv_starts(_ktv_pbp_games(False)), _ktv_starts(_ktv_pbp_games(True))
        if _ST_T and _ST_U and min(_ST_T["games"], _ST_U["games"]) >= KTV_SITUATION_MIN_GAMES:
            _vt, _vu = _ktv_start_story(_ST_T), _ktv_start_story(_ST_U)
            _hd = None
            if _vt and _vt[0] < 0:
                _hd = f"Jump on them early: {_ktv_nm} start {'games' if _vt[1] == 'games' else 'the second half' if _vt[1] == 'the second half' else 'halves'} slowly"
                _v = abs(_vt[0]) + max(0.0, _ST_U["avg"])
            elif _vt and _vt[0] > 0:
                _hd = f"Weather their start: {_ktv_nm} start {'games' if _vt[1] == 'games' else 'the second half' if _vt[1] == 'the second half' else 'halves'} fast"
                _v = _vt[0] + max(0.0, -_ST_U["avg"])
            elif _vu and _vu[0] < 0:
                _hd = f"Start {'games' if _vu[1] == 'games' else 'the second half' if _vu[1] == 'the second half' else 'halves'} faster"
                _v = abs(_vu[0])
            if _hd:
                _bits = [f"In the first {_KTV_SIT_MIN} of a half, {_ktv_nm} are {_ST_T['avg']:+.1f} ({_ST_T['H1']:+.1f} to start games, "
                         f"{_ST_T['H2']:+.1f} out of halftime) and win {_ST_T['won']} of those {_ST_T['n']} stretches.",
                         f"We are {_ST_U['avg']:+.1f} ({_ST_U['H1']:+.1f} to start games, {_ST_U['H2']:+.1f} out of halftime) and win "
                         f"{_ST_U['won']} of {_ST_U['n']}."]
                _wt = _ktv_who(_ST_T["scorers"].round(1), unit="a game")
                if _wt and not (_vu and _hd.startswith("Start faster")):
                    _bits.append(f"Their early points come from {_wt}.")
                _ktv_add("⏱️", _hd, f"Play-by-play, first {KTV_START_SECONDS} seconds of each half: {_ktv_nm} "
                         f"{_ST_T['n']} halves in {_ST_T['games']} games, ours {_ST_U['n']} in {_ST_U['games']}",
                         " ".join(_bits), "Data-Driven", _KTV_INT,
                         impact=_ktv_clip(0.15 + _v / 8.0), confidence=_ktv_clip(min(_ST_T["n"], _ST_U["n"]) / 16.0))
    except Exception as _e:
        _ktv_problems.append(f"Starts of halves: {_e}")

    # ---- 3. Runs ----------------------------------------------------------------------------------------------------------
    try:
        def _ktv_runs(games):
            out = []
            for gm in games:
                e = gm["ev"]
                sc = e[e["pts"] > 0]
                segs, cur = [], None
                for i, r in sc.iterrows():
                    if cur is not None and cur["me"] == bool(r["me"]):
                        cur["pts"] += int(r["pts"])
                        cur["rows"].append(i)
                    else:
                        if cur is not None:
                            segs.append(cur)
                        cur = {"me": bool(r["me"]), "pts": int(r["pts"]), "rows": [i]}
                if cur is not None:
                    segs.append(cur)
                for j, s_ in enumerate(segs):
                    if s_["pts"] < KTV_RUN_MIN_POINTS:
                        continue
                    nxt = segs[j + 1] if j + 1 < len(segs) else None
                    stop = nxt["rows"][0] if nxt else len(e)
                    w = e.loc[s_["rows"][0]:stop - 1]
                    to = w[_ktv_team_timeout(w) & (w["me"] != s_["me"])]
                    after = sum(int(e.at[i, "pts"]) for i in s_["rows"] if len(to) and i > to.index[0])
                    out.append({"date": gm["date"], "me": s_["me"], "pts": s_["pts"],
                                "sc": e.loc[s_["rows"]].groupby("player")["pts"].sum(),
                                "to": len(to) > 0, "to_stopped": len(to) > 0 and after == 0,
                                "stopper": e.at[nxt["rows"][0], "player"] if nxt else None})
            return out

        _gt, _gu = _ktv_pbp_games(False), _ktv_pbp_games(True)
        if len(_gt) >= KTV_SITUATION_MIN_GAMES and len(_gu) >= KTV_SITUATION_MIN_GAMES:
            _rt, _ru = _ktv_runs(_gt), _ktv_runs(_gu)
            _tm = [r for r in _rt if r["me"]]
            _ta = [r for r in _rt if not r["me"]]
            _um, _ua = sum(r["me"] for r in _ru), sum(not r["me"] for r in _ru)
            _m_pg, _a_pg = len(_tm) / len(_gt), len(_ta) / len(_gt)
            _rn = f"{KTV_RUN_MIN_POINTS}+ unanswered points"
            _ours = (f"We have {_um} such run{'s' if _um != 1 else ''} and give up {_ua} in {len(_gu)} games "
                     f"({_um / len(_gu):.1f} and {_ua / len(_gu):.1f} a game).")
            _hd = _rs = None
            if _m_pg >= KTV_RUNS_PER_GAME and _m_pg - _a_pg >= KTV_RUNS_MIN_GAP:
                _sc = pd.concat([r["sc"] for r in _tm]).groupby(level=0).sum()
                _tos = [r for r in _tm if r["to"]]
                _hd = "Answer their runs"
                _rs = [f"{_ktv_nm} make {_m_pg:.1f} runs of {_rn} a game and give up {_a_pg:.1f}; the average run is "
                       f"{np.mean([r['pts'] for r in _tm]):.0f}-0.", _ours]
                if len(_sc):
                    _rs.append(f"Most of their run points come from {_ktv_who(_sc, unit='points')}.")
                if _tos:
                    _rs.append(f"Their opponents called timeout during {len(_tos)} of those runs, and it stopped the run there "
                               f"{sum(r['to_stopped'] for r in _tos)} time{'s' if sum(r['to_stopped'] for r in _tos) != 1 else ''}.")
                _v = _m_pg - _a_pg
            elif _a_pg >= KTV_RUNS_PER_GAME and _a_pg - _m_pg >= KTV_RUNS_MIN_GAP:
                _tos = [r for r in _ta if r["to"]]
                _st = pd.Series([r["stopper"] for r in _ta if isinstance(r["stopper"], str)]).value_counts()
                _hd = f"Keep the pressure on: {_ktv_nm} give up runs"
                _rs = [f"{_ktv_nm} give up {_a_pg:.1f} runs of {_rn} a game and make {_m_pg:.1f}; the average run against them is "
                       f"{np.mean([r['pts'] for r in _ta]):.0f}-0.", _ours]
                if _tos:
                    _rs.append(f"{_ktv_nm} called timeout during {len(_tos)} of those runs, and it stopped the run there "
                               f"{sum(r['to_stopped'] for r in _tos)} time{'s' if sum(r['to_stopped'] for r in _tos) != 1 else ''}.")
                if len(_st) and _st.iloc[0] >= 2:
                    _rs.append(f"The run usually ends with a score by {_ktv_who(_st)}.")
                _v = _a_pg - _m_pg
            if _hd:
                _ktv_add("\U0001f4c8", _hd, f"Play-by-play, runs of {KTV_RUN_MIN_POINTS}+ unanswered points: {_ktv_nm} {len(_gt)} games, "
                         f"ours {len(_gu)}", " ".join(_rs), "Data-Driven", _KTV_INT,
                         impact=_ktv_clip(0.15 + _v / 2.0), confidence=_ktv_clip(len(_gt) / 8.0))
    except Exception as _e:
        _ktv_problems.append(f"Runs: {_e}")

    # ---- 5. Bonus and team fouls ------------------------------------------------------------------------------------------
    try:
        def _ktv_bonus(games):
            """Per half and per fouling side: team fouls, and seconds left in the half when the 7th / 10th came (0 = never).
            Seconds left = how long the other team shoots bonus free throws. An overtime foul counts toward the second half's
            total but adds no time."""
            rows, fts = [], {True: [0, 0], False: [0, 0]}
            for gm in games:
                e = gm["ev"]
                for me_ in (True, False):
                    fts[me_][0] += int(((e["et"] == "free_throw_made") & (e["me"] == me_)).sum())
                    fts[me_][1] += int((e["et"].isin(["free_throw_made", "free_throw_missed"]) & (e["me"] == me_)).sum())
                f = e[(e["et"] == "foul") & ~e["raw"].str.contains(r"official|bench|coach|double", case=False, na=False)]
                for h in ("H1", "H2"):
                    if not (e["period"] == h).any():
                        continue
                    for me_ in (True, False):
                        ff = f[(f["half"] == h) & (f["me"] == me_)]
                        def _at(k):
                            if len(ff) < k:
                                return 0.0
                            r = ff.iloc[k - 1]
                            return float(r["secs"]) if r["period"] == h and pd.notna(r["secs"]) else 0.0
                        rows.append({"date": gm["date"], "half": h, "me": me_, "fouls": int((ff["period"] == h).sum()),
                                     "b": _at(KTV_BONUS_FOUL), "b2": _at(KTV_DOUBLE_BONUS_FOUL),
                                     "pl": ff.groupby("player").size()})
            if not rows:
                return None
            d = pd.DataFrame([{k: r[k] for k in ("date", "half", "me", "fouls", "b", "b2")} for r in rows])
            g = d["date"].nunique()
            def _side(me_):
                x = d[d["me"] == me_]
                reach = x[x["b"] > 0]
                return {"gives": x["b"].mean() / 60.0, "gives2": x["b2"].mean() / 60.0, "fph": x["fouls"].mean(),
                        "halves": len(x), "reach": len(reach), "reach2": int((x["b2"] > 0).sum()),
                        "at": reach["b"].mean() if len(reach) else None,
                        "ft": fts[me_],
                        "pl": pd.concat([r["pl"] for r in rows if r["me"] == me_] or [pd.Series(dtype=float)]).groupby(level=0).sum() / g}
            return {"games": g, "me": _side(True), "foe": _side(False)}

        _BT, _BU = _ktv_bonus(_ktv_pbp_games(False)), _ktv_bonus(_ktv_pbp_games(True))
        if _BT and _BU and min(_BT["games"], _BU["games"]) >= KTV_SITUATION_MIN_GAMES:
            # this game: our bonus time = what their fouling gives teams, met with what our opponents' fouling gives us
            _our_b = (_BT["me"]["gives"] + _BU["foe"]["gives"]) / 2.0
            _their_b = (_BU["me"]["gives"] + _BT["foe"]["gives"]) / 2.0
            _gap = _our_b - _their_b
            _ftp = lambda s: f"{100 * s['ft'][0] / s['ft'][1]:.0f}%" if s["ft"][1] else "n/a"   # noqa: E731
            def _line(nm, s, verb):
                return (f"{nm} commit {s['fph']:.1f} team fouls a half and reach {KTV_BONUS_FOUL} in {s['reach']} of {s['halves']} halves"
                        + (f", with {_ktv_mmss(s['at'])} left on average when they do" if s["at"] else "")
                        + f"; {KTV_DOUBLE_BONUS_FOUL} (double bonus) in {s['reach2']}. That {verb} {s['gives']:.1f} minutes of bonus free "
                        f"throws a half.")
            if abs(_gap) >= KTV_BONUS_MIN_GAP:
                if _gap > 0:
                    _hd = "Get into the bonus early"
                    _fp = _ktv_who(_BT["me"]["pl"].round(1), unit="a game")
                    _rs = [_line(_ktv_nm, _BT["me"], "gives their opponents"),
                           f"Our opponents give us {_BU['foe']['gives']:.1f} minutes a half, and we shoot {_ftp(_BU['me'])} from the line.",
                           f"We give teams {_BU['me']['gives']:.1f} minutes a half; {_ktv_nm}'s opponents give them {_BT['foe']['gives']:.1f}."]
                    if _fp:
                        _rs.append(f"Their most fouls a game: {_fp} -- attack them early in each half.")
                else:
                    _hd = "Stay out of the bonus"
                    _fp = _ktv_who(_BU["me"]["pl"].round(1), unit="a game")
                    _rs = [_line("We", _BU["me"], "gives our opponents").replace("We commit", "We commit"),
                           f"{_ktv_nm}'s opponents give them {_BT['foe']['gives']:.1f} minutes a half, and they shoot {_ftp(_BT['me'])} "
                           f"from the line.",
                           f"{_ktv_nm} give teams {_BT['me']['gives']:.1f} minutes a half."]
                    if _fp:
                        _rs.append(f"Our most fouls a game: {_fp}.")
                _ktv_add("\U0001f6a8", _hd, f"Play-by-play team fouls, bonus at the {KTV_BONUS_FOUL}th of a half: {_ktv_nm} "
                         f"{_BT['games']} games, ours {_BU['games']}. This game: us {_our_b:.1f} minutes a half in the bonus, "
                         f"{_ktv_nm} {_their_b:.1f}", " ".join(_rs), "Data-Driven", _KTV_INT,
                         impact=_ktv_clip(0.15 + abs(_gap) / 10.0), confidence=_ktv_clip(min(_BT["games"], _BU["games"]) / 8.0))
    except Exception as _e:
        _ktv_problems.append(f"Bonus: {_e}")

    # ---- 7. Rest -----------------------------------------------------------------------------------------------------------
    try:
        def _ktv_sched_dates(df, col, start_year):
            """'Sat, Nov 7' (no year) -> a date in this season: August on is the season's first year."""
            out = []
            for v in df[col].astype(str):
                d_ = pd.to_datetime(v, errors="coerce")
                if pd.isna(d_) or not re.search(r"\d{4}", v):
                    m = re.search(r"([A-Z][a-z]{2})\w*\.?\s+(\d{1,2})", v)
                    d_ = pd.NaT
                    if m:
                        for y in (start_year, start_year + 1):
                            c = pd.to_datetime(f"{m.group(1)} {m.group(2)} {y}", errors="coerce")
                            if pd.notna(c) and ((c.month >= 8) == (y == start_year)):
                                d_ = c
                                break
                out.append(d_)
            return pd.Series(out, index=df.index)

        _sy = re.match(r"(\d{4})", str(globals().get("SEASON") or globals().get("SEASON_NOW") or ""))
        _sch = _ktv_load("uww_schedule")
        _osch = _ktv_load("uww_opponent_schedules")
        if _sy and not _sch.empty and not _osch.empty:
            _sy = int(_sy.group(1))
            _us = _sch[_sch["team"].astype(str).str.contains("Whitewater", case=False, na=False)].copy() if "team" in _sch.columns else _sch.copy()
            _us["_d"] = _ktv_sched_dates(_us, "date", _sy)
            _up = _us[_us.get("Upcoming", pd.Series("", index=_us.index)).astype(str).str.lower() == "yes"]
            _upd = pd.to_datetime(_ktv_game_date, errors="coerce") if _ktv_game_date else pd.NaT
            if pd.isna(_upd) and len(_up):
                _upd = _up["_d"].iloc[0]
            _them = _osch[_osch["opponent"].astype(str) == str(_ktv_short)].copy()
            _them["_d"] = _ktv_sched_dates(_them, "game_date", _sy)
            if pd.notna(_upd) and len(_them):
                _us_loc = str(_up["location"].iloc[0]) if len(_up) and "location" in _up.columns else ""

                def _rest(df, opp_col, team_nm):
                    p = df[(df["_d"] < _upd) & df["_d"].notna()]
                    p = p[[not _ktv_is_exh(d_.strftime("%Y-%m-%d"), team_nm, o) for d_, o in zip(p["_d"], p[opp_col])]]
                    if p.empty:
                        return None
                    last = p.sort_values("_d").iloc[-1]
                    return {"days": int((_upd - last["_d"]).days), "n5": int((p["_d"] >= _upd - pd.Timedelta(days=4)).sum()) + 1,
                            "last": last}

                _RT = _rest(_them, "vs_opponent", _ktv_short)
                _RU = _rest(_us, "opponent", "UW-Whitewater")
                if _RT and _RU:
                    _ord = lambda n: f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"  # noqa: E731
                    def _tired(R):
                        return R["n5"] >= KTV_REST_TIRED_GAMES or R["days"] <= 1
                    def _say(R, nm, poss):
                        lst = R["last"]
                        _loc = str(lst.get("location") or "").strip().lower()
                        _where = "at home" if _loc == "home" else "on the road" if _loc == "away" else "on a neutral court" if "neutral" in _loc else ""
                        return (f"{nm} last played {R['days']} day{'s' if R['days'] != 1 else ''} before this game"
                                + (f", {_where}" if _where else "") + f"; this is {poss} {_ord(R['n5'])} game in 5 days.")
                    _hd = None
                    if _tired(_RT) and not _tired(_RU):
                        _hd = (f"Rest edge: {_ktv_nm} are on a back-to-back -- push the pace" if _RT["days"] <= 1
                               else f"Rest edge: this is {_ktv_nm}'s {_ord(_RT['n5'])} game in 5 days -- push the pace")
                        if globals().get("_KTV_THEY_GET_BACK"):      # (12/29) not "push the pace" at a team that gets back
                            _hd = _hd.replace(" -- push the pace", " -- make their starters work on both ends")
                    elif _tired(_RU) and not _tired(_RT):
                        _hd = ("Manage our legs: we are on a back-to-back" if _RU["days"] <= 1
                               else "Manage our legs: we are playing a lot of games")
                    elif _RT["days"] >= KTV_REST_LAYOFF_DAYS and _RU["days"] <= _RT["days"] - 4:
                        _hd = f"Jump on them early: {_ktv_nm} are coming off a long layoff"
                    elif _RU["days"] >= KTV_REST_LAYOFF_DAYS and _RT["days"] <= _RU["days"] - 4:
                        _hd = "Shake off the layoff"
                    if _hd:
                        _travel = ("" if not _us_loc else f" {_ktv_nm} travel to us for this one." if _us_loc.lower() == "home"
                                   else " We travel to them for this one." if _us_loc.lower() == "away" else " This one is on a neutral court.")
                        _ktv_add("\U0001f9f3", _hd, "Schedules (uww_schedule, uww_opponent_schedules); exhibitions left out",
                                 _say(_RT, _ktv_nm, "their") + " " + _say(_RU, "We", "our") + _travel, "Data-Driven", _KTV_INT,
                                 impact=0.35, confidence=0.8)
    except Exception as _e:
        _ktv_problems.append(f"Rest: {_e}")

    # ---- film: late and close (1), up or down 10+ (4), inbounds (6) ---------------------------------------------------------
    try:
        _fc = _ktv_pool_plus(_ktv_this_season(_ktv_load("uww_play_calls")))     # (12/17) + their Synergy-only games: one average
        if not _fc.empty:
            _fc = _fc[uww_is_possession(_fc)].copy()
            if "skipped" in _fc.columns and _skip_drops():
                _fc = _fc[_fc["skipped"].astype(str).str.lower() != "true"]
            if "call_names_other_team" in _fc.columns:
                _fc = _fc[_fc["call_names_other_team"].isna()]
            _fc["_pts"] = pd.to_numeric(_fc["points"], errors="coerce")
            _fc = _fc[_fc["_pts"].notna()]
        _isT = lambda s: s.astype(str).str.strip().str.lower().isin(["true", "1", "1.0", "yes"])   # noqa: E731
        _ourO = _fc[_fc["offense_team"].astype(str).str.contains("Whitewater", case=False, na=False)] if not _fc.empty else _fc
        _theyO = _fc[_fc["offense_team"].astype(str).str.contains(re.escape(str(_ktv_nm)), case=False, na=False)] if not _fc.empty else _fc
        _skipcall = _KTV_WITHIN_SKIP | {"motion", "flow", "no play call", "blob", "slob"}

        def _ktv_tops(d, col, n=3, look=False):
            """'Horns #1 (4x), Stagger (3x)' -- the column's most-used values, blanks and generic calls left out."""
            if d is None or d.empty or col not in d.columns:
                return pd.Series(dtype=int)
            v = (_ktv_looks(d) if look else d[col]).astype(str).str.strip()
            v = v[~v.str.lower().isin(_skipcall) & (v != "") & (v.str.lower() != "none")]
            return v.value_counts().head(n)

        def _kx_vc_txt(vc):
            return ", ".join(f"{k} ({int(c)}x)" for k, c in vc.items())

        # -- 1. Late and close --
        _cl = lambda d: d[d["game_situation"].astype(str).str.startswith("Clutch")] if len(d) and "game_situation" in d.columns else d.iloc[0:0]  # noqa: E731
        _tc, _uc = _cl(_theyO), _cl(_ourO)
        if len(_tc) >= KTV_CLUTCH_MIN_POSS and len(_theyO):
            _p, _p0 = float(_tc["_pts"].mean()), float(_theyO["_pts"].mean())
            _fin = _tc["player"].dropna().astype(str)
            _fin = _fin[_fin.str.strip() != ""].value_counts()
            _lk = _ktv_tops(_tc, "play_call", look=True)
            _hd = None
            if len(_fin) and _fin.iloc[0] >= 4 and _fin.iloc[0] / len(_tc) >= KTV_CLUTCH_GO_TO_SHARE:
                _who = _fin.index[0]
                _hd = f"Late and close, take {uww_surname(_who)} away"
            elif len(_lk) and _lk.iloc[0] >= 4 and _lk.iloc[0] / len(_tc) >= KTV_CLUTCH_GO_TO_SHARE:
                _hd = f"Late and close, be ready for {_lk.index[0]}"
            elif _p - _p0 >= 0.15:
                _hd = f"Late and close, {_ktv_nm} get better"
            if _hd:
                # CONFIRMED CHANGE (requested 12/7: "Yes, do it for all of them." -- every key in the newer wording)
                _s1 = _ktv_links_at(f"Late and close (the last 5 minutes, within 8), {_ktv_nm} score {_p:.2f} PPP ({len(_tc)} Poss), "
                                    f"{_ktv_vs(_p, _p0)}.", [(f"({len(_tc)} Poss", _tc)], "Their clutch possessions")
                _rs = [_s1]
                _fin_first = _hd.startswith("Late and close, take ")          # (12/7) the headline's numbers are the first bullet
                if len(_fin):
                    _w = _fin.index[0]
                    _rs.append(_ktv_links_at(f"{uww_surname(_w)} finishes {int(_fin.iloc[0])} of their {len(_tc)} clutch possessions "
                                             f"({float(_tc.loc[_tc['player'].astype(str) == _w, '_pts'].mean()):.2f} PPP)"
                                             + (f", then {_ktv_who(_fin.iloc[1:], 2)}" if len(_fin) > 1 else "") + ".",
                                             [(f"finishes {int(_fin.iloc[0])} of their {len(_tc)} clutch possessions", _tc[_tc["player"].astype(str) == _w])]
                                             + [(f"{uww_surname(p_)} ({int(v_)}", _tc[_tc["player"].astype(str) == p_]) for p_, v_ in _fin.iloc[1:3].items()],
                                             "Late and close"))
                    if _fin_first:
                        _rs = _rs[1:] + _rs[:1]
                # (12/7) one sentence: the play calls they go to and the action under them (no Looks / Actions / Play types lists)
                _lk2 = _ktv_tops(_tc, "play_call", look=True).head(2)
                _ac1 = _ktv_tops(_tc, "primary_action").head(1)
                _lv = _ktv_looks(_tc).astype(str).str.strip()
                _av = _tc["primary_action"].astype(str).str.strip() if "primary_action" in _tc.columns else pd.Series("", index=_tc.index)
                if len(_lk2) or len(_ac1):
                    _frs = [(f"{k_} ({int(c_)})", _tc[_lv == k_]) for k_, c_ in _lk2.items()]
                    _sx = ("They go to " + _ktv_and([f for f, _r in _frs]) if _frs else "They play")
                    if len(_ac1):
                        _a1, _n1 = _ac1.index[0], int(_ac1.iloc[0])
                        _sx += f", mostly off the {str(_a1).lower()} ({_n1} of {len(_tc)})"
                        _frs.append((f"({_n1} of {len(_tc)}", _tc[_av == _a1]))
                    _sx += "."
                    _rs.append(_ktv_links_at(_sx, [(f[:-1] if f.endswith(")") else f, r) for f, r in _frs], "Late and close"))
                _ktv_add("⌛", _hd, f"Tagged film, this season: {_ktv_nm}'s clutch possessions {len(_tc)}, all {len(_theyO)}",
                         " ".join(_rs), "Data-Driven", "Defense",
                         impact=_ktv_clip(0.25 + max(0.0, _p - _p0) + (_fin.iloc[0] / len(_tc) if len(_fin) else 0) / 2),
                         confidence=_ktv_clip(len(_tc) / 25.0))
        if len(_uc) >= KTV_CLUTCH_MIN_POSS and len(_ourO):
            _p, _p0 = float(_uc["_pts"].mean()), float(_ourO["_pts"].mean())
            _cc_ = _ktv_uww_card("Game situation", r"^Clutch")      # (12/23) the Clutch card's own number
            _p_s, _n_s = (_cc_ if _cc_ else (_p, len(_uc)))
            _best = None
            for _col, _look in (("player", False), ("play_call", True), ("primary_action", False)):
                if _col not in _uc.columns:
                    continue
                _v = (_ktv_looks(_uc) if _look else _uc[_col]).astype(str).str.strip()
                _ok = ~_v.str.lower().isin(_skipcall | {"offensive rebound", "putback"}) & (_v != "")
                _g = _uc[_ok].groupby(_v[_ok])["_pts"].agg(["mean", "count"])
                _g = _g[(_g["count"] >= int(globals().get("KTV_CLUTCH_BEST_MIN", 5))) & (_g["mean"] >= _p + 0.15)]
                if len(_g):
                    _r = _g.sort_values(["mean", "count"], ascending=False).iloc[0]
                    if _best is None or _r["mean"] * _r["count"] > _best[1] * _best[2]:
                        _best = (_g.sort_values(["mean", "count"], ascending=False).index[0], float(_r["mean"]), int(_r["count"]), _col)
            if _best:
                _nmb = uww_surname(_best[0]) if _best[3] == "player" else _best[0]
                _rows = _uc[(_ktv_looks(_uc) if _best[3] == "play_call" else _uc[_best[3]]).astype(str).str.strip() == _best[0]]
                _ktv_add("⌛", f"Late and close, go to {_nmb}",
                         f"Tagged film, this season: our clutch possessions {len(_uc)}, all {len(_ourO)}",
                         # CONFIRMED CHANGE (requested 12/12: "I like all of those changes") the newer wording: the sample in
                         # brackets with its arrow, our average beside it, then the best list (8+ possessions each)
                         " ".join([_ktv_links_at(f"Late and close (the last 5 minutes, within 8), we score {_p_s:.2f} PPP ({_n_s} Poss), "
                                                 f"{_ktv_vs(_p_s, _p0, 'our')}.", [(f"({_n_s} Poss", _uc)], "Our clutch possessions"),
                                   _ktv_links_at(f"{_nmb} scores {_best[1]:.2f} PPP on ours ({_best[2]} Poss).",
                                                 [(f"({_best[2]} Poss", _rows)], f"{_nmb} late and close")]
                                  + [x for x in [_ktv_best_line("Our other best late and close",
                                                                [b_ for b_ in _ktv_best_list(_uc) if _nmb not in b_[0]], "Late and close")] if x]),
                         "Data-Driven", "Offense",
                         impact=_ktv_clip(0.2 + (_best[1] - _p) / 2), confidence=_ktv_clip(len(_uc) / 25.0))

        # -- 4. Up or down 10+ (the team's own games: the margin is theirs) --
        _own = _fc[(_fc["side"].astype(str) != "UWW")] if not _fc.empty and "side" in _fc.columns else _fc
        if len(_own) and "game_situation" in _own.columns:
            _mine = lambda c: _own[c].astype(str).str.contains(re.escape(str(_ktv_nm)), case=False, na=False)   # noqa: E731
            _O, _D = _own[_mine("offense_team")], _own[_mine("defense_team")]
            _gs = lambda d: d["game_situation"].astype(str)   # noqa: E731
            _shots = lambda d: d[d["result"].astype(str).str.match(r"^(Make|Miss) [23] Pts")]   # noqa: E731
            _pct = lambda m, d: 100.0 * float(m.sum()) / len(d) if len(d) else None             # noqa: E731
            _MEAS = (  # (label up, label down, end, mask of the measure's possessions, mask of the measure)
                ("more threes", "fewer threes", "O", _shots, lambda d: d["result"].astype(str).str.contains(r"3 Pts")),
                # (12/6) each share is over the possessions where that field is TAGGED: Alma's 50 possessions up 10+ had no
                # action or defense tagged and read as "0% ball screens, 0% press"
                ("quicker shots", "longer possessions", "O", lambda d: d[d["shot_clock_situation"].notna()],
                 lambda d: d["shot_clock_situation"].astype(str).str.startswith("Early") | uww_is_transition(d)),
                ("more screens for the ball", "fewer screens for the ball", "O", lambda d: d[d["primary_action"].notna()],
                 lambda d: (d["primary_action"].astype(str) + " " + d.get("play_actions", pd.Series("", index=d.index)).astype(str))
                 .str.contains(r"ball[- ]?screen|pick", case=False, na=False)),
                ("more press", "less press", "D", lambda d: d[d["defense_type"].notna()],
                 lambda d: _isT(d["defense_press"]) if "defense_press" in d.columns else pd.Series(False, index=d.index)),
                ("more zone", "less zone", "D", lambda d: d[d["defense_type"].notna()],
                 lambda d: d["defense_type"].astype(str).str.contains(r"zone|\d-\d", case=False, na=False)))
            _WHAT = {"more threes": "take {a:.0f}% of their shots from three ({b:.0f}% otherwise)",
                     "fewer threes": "take {a:.0f}% of their shots from three ({b:.0f}% otherwise)",
                     "quicker shots": "shoot early in the clock or in transition on {a:.0f}% of possessions ({b:.0f}% otherwise)",
                     "longer possessions": "shoot early in the clock or in transition on only {a:.0f}% of possessions ({b:.0f}% otherwise)",
                     "more screens for the ball": "run a ball screen on {a:.0f}% of possessions ({b:.0f}% otherwise)",
                     "fewer screens for the ball": "run a ball screen on {a:.0f}% of possessions ({b:.0f}% otherwise)",
                     "more press": "press on {a:.0f}% of the possessions they defend ({b:.0f}% otherwise)",
                     "less press": "press on {a:.0f}% of the possessions they defend ({b:.0f}% otherwise)",
                     "more zone": "play zone on {a:.0f}% of the possessions they defend ({b:.0f}% otherwise)",
                     "less zone": "play zone on {a:.0f}% of the possessions they defend ({b:.0f}% otherwise)"}
            # CONFIRMED CHANGE (requested 12/10: "Yes, build all of these." -- the Intangibles review)
            # The headline is from our side ("If we get up 10+: expect more screens for the ball"); garbage time -- the second half or
            # later with KTV_GARBAGE_SECONDS (300) or less left -- is left out of the 10+ possessions; no "they allow ..." line
            # (giving up points is partly how a team falls behind).
            _gb = lambda d: d[~((pd.to_numeric(d.get("period"), errors="coerce") >= 2)                       # noqa: E731
                                & (pd.to_numeric(d.get("time_remaining_seconds"), errors="coerce")
                                   <= float(globals().get("KTV_GARBAGE_SECONDS", 300))))] if len(d) and "period" in d.columns else d
            for _state, _lead in (("Trailing by 10+", "If we get up 10+"), ("Leading by 10+", "If we fall behind 10+")):
                _So, _Bo = _gb(_O[_gs(_O) == _state]), _O[~_gs(_O).str.match(r"^(Leading|Trailing) by")]
                _Sd, _Bd = _gb(_D[_gs(_D) == _state]), _D[~_gs(_D).str.match(r"^(Leading|Trailing) by")]
                _ch = []
                for _up, _dn, _end, _base, _m in _MEAS:
                    _s, _b = (_So, _Bo) if _end == "O" else (_Sd, _Bd)
                    _s, _b = _base(_s), _base(_b)
                    if len(_s) < KTV_MARGIN_MIN_POSS or len(_b) < 2 * KTV_MARGIN_MIN_POSS:
                        continue
                    try:
                        _a, _bb = _pct(_m(_s), _s), _pct(_m(_b), _b)
                    except Exception:
                        continue
                    if _a is None or _bb is None or abs(_a - _bb) < KTV_MARGIN_MIN_SHIFT:
                        continue
                    _lab = _up if _a > _bb else _dn
                    _ch.append((abs(_a - _bb), _lab, _WHAT[_lab].format(a=_a, b=_bb)))
                if not _ch:
                    continue
                _ch.sort(key=lambda t: -t[0])
                _st = "down 10+" if _state.startswith("Trailing") else "up 10+"
                _rs = [f"{_st[0].upper() + _st[1:]}, {_ktv_nm} " + _ktv_and([c[2] for c in _ch[:3]]) + "."]
                if len(_So) >= KTV_MARGIN_MIN_POSS and len(_Bo):
                    _rs.append(f"They score {_So['_pts'].mean():.2f} PPP ({len(_So)} Poss) {_st}, against {_Bo['_pts'].mean():.2f} otherwise.")
                _ktv_add("⚖️", f"{_lead}: expect " + _ktv_and([c[1] for c in _ch[:2]]),
                         f"Tagged film from {_ktv_nm}'s own games, this season: {len(_So)} offensive and {len(_Sd)} defensive "
                         f"possessions {_st}", " ".join(_rs), "Data-Driven", _KTV_INT,
                         impact=_ktv_clip(0.15 + _ch[0][0] / 60.0), confidence=_ktv_clip(max(len(_So), len(_Sd)) / 30.0),
                         # (requested 12/29) what they do up or down 10+ is a note for the bench, not a key to winning: in the
                         # All-keys table and the app, not on a card. KTV_MARGIN_ON_BRIEF = True puts it back.
                         brief_eligible=bool(globals().get("KTV_MARGIN_ON_BRIEF", False)))

        # -- 6. Inbounds: BLOB + SLOB against the half-court offense --
        if not _fc.empty and "play_situation" in _fc.columns:
            _ib = lambda d: d[d["play_situation"].astype(str).str.match(r"^\s*(BLOB|SLOB)", case=False)]        # noqa: E731
            _hc = lambda d: d[d["play_situation"].astype(str).str.strip().str.lower() == "half court"]           # noqa: E731
            for _ours_ib, _O_ in ((False, _theyO), (True, _ourO)):
                _i, _h = _ib(_O_), _hc(_O_)
                if len(_i) < KTV_IB_MIN_POSS or len(_h) < KTV_IB_MIN_POSS:
                    continue
                _pi, _ph = float(_i["_pts"].mean()), float(_h["_pts"].mean())
                _who_ib = "We" if _ours_ib else _ktv_nm
                _go = _ktv_tops(_i, "play_call", n=3)
                _gos = _go[_go >= 3]
                _fin = _i["player"].dropna().astype(str).value_counts()
                _sents = [_ktv_link(f"{_who_ib} {'score' if _ours_ib else 'scores'} {_pi:.2f} PPP ({len(_i)} Poss) out of baseline and sideline inbounds, against "
                                    f"{_ph:.2f} in the half court.", _i, "Inbounds possessions")]
                _set = None
                if _ours_ib:
                    _g = _i[_i["play_call"].astype(str).str.strip().isin(_gos.index)].groupby(_i["play_call"].astype(str).str.strip())["_pts"] \
                        .agg(["mean", "count"])
                    _g = _g[(_g["count"] >= 3) & (_g["mean"] >= _pi + 0.15)].sort_values("mean", ascending=False)
                    if len(_g):
                        _set = _g.index[0]
                        _sents.append(_ktv_link(f"{_set} scores {_g['mean'].iloc[0]:.2f} PPP on {int(_g['count'].iloc[0])} of them.",
                                                _i[_i["play_call"].astype(str).str.strip() == _set], f"Our {_set}"))
                else:
                    if len(_gos) and _gos.iloc[0] / len(_i) >= 0.25:
                        _set = _gos.index[0]
                        _sx = _i[_i["play_call"].astype(str).str.strip() == _set]
                        _sents.append(_ktv_link(f"Their go-to is {_set}: {len(_sx)} of them, {_sx['_pts'].mean():.2f} PPP"
                                                + (f", finished most by {uww_surname(_sx['player'].dropna().astype(str).value_counts().index[0])}"
                                                   if _sx["player"].notna().any() else "") + ".", _sx, f"Their {_set}"))
                    if len(_go) > (1 if _set else 0):
                        _sents.append(f"Their inbounds calls: {_kx_vc_txt(_go)}.")
                if len(_fin):
                    _sents.append(f"Finished most by {_ktv_who(_fin)}.")
                _gap = _pi - _ph
                _hd = None
                if _ours_ib and _set:
                    _hd = f"Score out of inbounds: run {_set}"
                elif not _ours_ib and (_gap >= KTV_IB_MIN_GAP or (_set and _gap >= 0)):
                    _hd = (f"Defend their inbounds plays: watch {_set}" if _set
                           else f"Defend their inbounds plays: {_pi:.2f} PPP, {_ph:.2f} in the half court")
                if not _hd:
                    continue
                # an inbounds key the situation block above already wrote for this end takes the go-to set instead
                _pre = r"^(score out of (baseline|sideline) inbounds)" if _ours_ib else r"^(defend their (baseline|sideline) inbounds)"
                _old = [r for r in _ktv_rows if re.match(_pre, str(r.get("headline") or ""), re.I)]
                if _old:
                    for r in _old:
                        r["reasoning"] = (str(r.get("reasoning") or "").rstrip() + " " + " ".join(_sents[1:])).strip()
                    continue
                _ktv_add("\U0001f3c0", _hd, f"Tagged film, this season: {len(_i)} inbounds and {len(_h)} half-court possessions",
                         " ".join(_sents), "Data-Driven", "Offense" if _ours_ib else "Defense",
                         impact=_ktv_clip(0.15 + max(0.0, _gap) + (0.15 if _set else 0)), confidence=_ktv_clip(len(_i) / 25.0))
    except Exception as _e:
        import traceback as _tb_
        _ktv_problems.append(f"Late and close / up or down 10+ / inbounds: {_e} {_tb_.format_exc()[-300:]}")


_ktv_situation_keys()

try:
    _ktv_g = _ktv_sample_games()
    _ktv_computed = ("Data-Driven", "Lineup Scouting")
    for _row in _ktv_rows:
        if _row.get("source") not in _ktv_computed or not _row.get("brief_eligible", True):
            continue
        _h = str(_row.get("headline") or "").lower()
        _ours = _h.startswith(_KTV_OURS)
        _is_set = _h.startswith(_KTV_SET_KEYS)
        # 2. how (before the sample note, so the note stays last)
        if _is_set:
            # (12/10) a merged set key names two calls ("Set #1 and Set #2"): the "how" of each
            _hw = [_ktv_set_how(n_.strip(), _ours) for n_ in re.split(r"\s+and\s+(?=\S)", str(_row["headline"]).split(":", 1)[1].strip())] \
                if str(_row["headline"]).lower().startswith("take away their go-to play calls:") else [_ktv_set_how(re.split(r"\s+-- live with ", str(_row["headline"]).split(":", 1)[1])[0].strip(), _ours)]
            _how = " ".join(h_ for h_, _e_ in _hw if h_)
            _how_ev = "\n".join(e_ for _h_, e_ in _hw if e_)
            if _how:
                _row["reasoning"] = (str(_row.get("reasoning") or "").rstrip() + " " + _how).strip()
            _row["evidence"] = "\n".join(x for x in (str(_row.get("evidence") or "").strip(), _how_ev) if x)
        # 1. sample
        _g = _ktv_g[("uww" if _ours else "opp") + ("_film" if _is_set else "")]
        if _g is not None and _g < _KTV_MIN_GAMES:
            _c = _row.get("confidence")
            _c = KTV_BRIEF_RULES["default_confidence"] if _c is None or pd.isna(_c) else float(_c)
            _row["confidence"] = max(0.0, min(1.0, _c)) * _g / _KTV_MIN_GAMES
            # CONFIRMED CHANGE (12/1, rule A2 "never write small sample in a key's reasoning"): the games note moves to
            # the evidence; the lowered confidence above still keeps a thin key down the list.
            _e0 = str(_row.get("evidence") or "").rstrip()
            _row["evidence"] = (_e0 + "\n" if _e0 else "") + f"Built on {_g} game{'s' if _g != 1 else ''} of data."
    # 3. staff keys carry the computed key about the same thing
    _ktv_data = sorted((r for r in _ktv_rows if r.get("source") == "Data-Driven" and r.get("brief_eligible", True)
                        and str(r.get("reasoning") or "").strip()), key=ktv_priority, reverse=True)
    for _row in _ktv_rows:
        if _row.get("source") not in KTV_BRIEF_RULES["staff_sources"] or str(_row.get("reasoning") or "").strip():
            continue
        _tp = _ktv_link_topics(_row.get("headline"))
        # (12/4) a data key whose HEADLINE is on the same subject first, then the one sharing the most subjects, then the score --
        # "Ball movement & paint touches v. zone" took "Funnel them into their worst high-volume looks" because one word of
        # its reasoning matched, over "Get the ball inside before shooting threes against the zone"
        _cands = [(len(_tp & _ktv_link_topics(d["headline"])), len(_tp & _ktv_link_topics(str(d["headline"]) + " " + str(d["reasoning"]))),
                   ktv_priority(d), _j, d) for _j, d in enumerate(_ktv_data)] if _tp else []
        _cands = [c for c in _cands if c[1]]
        # CONFIRMED CHANGE (12/12, found checking the Cal Lutheran analysis with the new code)
        # a coaches' key with an end of its own picks its computed key on that end ("Attack them INSIDE" had picked "Don't allow
        # Cal Lutheran to drive" and then been dropped for being on the wrong end, so it showed alone above "Attack them with drives")
        # (12/17, the Caltech review: "VALUE THE BASKETBALL & DOMINATE FTs" linked to "Win the turnover battle" -- THEIR turnovers,
        # a Defense key -- and so printed as a bare headline) ball security is our offense whatever end the key is filed under
        _lcat = ("Offense" if re.search(r"value the (?:basket)?ball|protect the ball|take care of the ball|ball security",
                                         str(_row.get("headline") or ""), re.I) else str(_row.get("category")))
        if _lcat in ("Offense", "Defense"):
            _cands = [c for c in _cands if str(c[4].get("category")) == _lcat]
        _hit = max(_cands, key=lambda c: (c[0], c[1], c[2], -c[3]))[4] if _cands else None
        # CONFIRMED CHANGE (requested 12/10: "Yes, build all of these." -- the Intangibles review)
        # the team numbers on each subject it names, then a pointer to the computed key on the same subject -- never that key's
        # whole reasoning, which is printed on its own card already ("DOMINATE THEM INSIDE!!!" repeated "Attack them with cuts
        # and drives to the rim" word for word; "WIN: REBOUNDS, FTs, & TURNOVERS!!" carried the Run & Jump press key)
        # CONFIRMED CHANGE (requested 12/10: "I don't like this" -> option A). A coaches' key whose subject a computed key already
        # covers (on the same end) shows its headline only -- that key carries the numbers on its own card; otherwise it gets ONE
        # line of team numbers, the first subject it names. No pointer text, no copied reasoning, no wall of numbers.
        if _hit is not None and _lcat in ("Offense", "Defense") and str(_hit.get("category")) != _lcat:
            _hit = None
        if _hit is not None:
            _row["evidence"] = f"Linked data key: {_hit['headline']}"
            # CONFIRMED CHANGE (requested 12/10: "Yes" -- after "tell me if you think all Keys to Victory are grouped correctly")
            # a coaches' key about ONE subject with no end of its own ("DOMINATE THEM INSIDE!!!") takes its computed key's end, so
            # the brief can lead that key with it; one naming several subjects ("WIN: REBOUNDS, FTs, & TURNOVERS!!") stays general
            if str(_row.get("category")) in ("General", "Intangibles", "") and len(_ktv_link_topics(_row.get("headline"))) == 1 \
                    and str(_hit.get("category")) in ("Offense", "Defense"):
                _row["category"] = _hit.get("category")
        else:
            _nums = _ktv_staff_numbers(_row.get("headline"), _row.get("category"))[:1]
            for _sx in _nums:
                _ktv_src(_sx, "Box scores (team stats), this season")
            if _nums:
                _row["reasoning"] = _nums[0]
except Exception as _e:
    _ktv_problems.append(f"Sample / how / staff links: {_e}")


# CONFIRMED CHANGE (requested 12/10: "Yes" -- after "tell me if you think all Keys to Victory are grouped correctly")
# CONFIRMED CHANGE (requested 12/12: "Yes." -- the Cal Lutheran Offense review)
# "Take care of the ball" from the box scores, for a team whose defense isn't tagged on film: built when they force
# KTV_TO_FORCE_GAP (2.0)+ more turnovers a game than the average team on our box scores commits, and no film key already speaks
# to their pressure. Cal Lutheran force 16.1 a game against us turning it over 13.2 -- and none of their 310 defensive clips
# has a defense tagged, so no other key could see it.
try:
    if not any(re.search(r"take care of the ball|handle their press|their .*press", str(r.get("headline") or ""), re.I)
               and r.get("source") == "Data-Driven" for r in _ktv_rows):
        _thb, _usb = _ktv_team_box(False), _ktv_team_box(True)
        _bxa = pd.concat([_ktv_load("uww_pbp_box_score"), _ktv_load("uww_opponent_prior_games_box_score")], ignore_index=True)
        if _thb and _usb and not _bxa.empty and {"team", "game_date", "TO"} <= set(_bxa.columns):
            _bxa = _bxa[_bxa["player"].astype(str) != "TEAM"] if "player" in _bxa.columns else _bxa
            _tpg = pd.to_numeric(_bxa["TO"], errors="coerce").fillna(0).groupby([_bxa["team"], _bxa["game_date"]]).sum()
            _base = float(_tpg.mean()) if len(_tpg) else None
            # CONFIRMED CHANGE (12/16, requested: "Build all of them" -- the Cal Lutheran KTV review: "Cal Lutheran force 16.6
            # turnovers a game" was mostly their pace -- 81 possessions a game against our 68). Per POSSESSION: the turnover rate
            # of their opponents against the rate of every team on our box scores, and ours. The key needs KTV_TO_FORCE_GAP_PCT
            # (1.0) points of rate, and its size follows the four-factor turnover value (points a game) when there is one.
            _bp = _bxa.assign(**{c: pd.to_numeric(_bxa[c], errors="coerce").fillna(0) for c in ("FGA", "OREB", "TO", "FTA") if c in _bxa.columns})
            _tg = _bp.groupby(["team", "game_date"])[["FGA", "OREB", "TO", "FTA"]].sum()
            _tg["P"] = _tg["FGA"] - _tg["OREB"] + _tg["TO"] + 0.475 * _tg["FTA"]
            _rate = lambda x: (100 * x["TO"].sum() / x["P"].sum()) if len(x) and x["P"].sum() else None   # noqa: E731
            _tn = _tg.index.get_level_values("team").astype(str)
            _thg = set(_ob0["game_date"].astype(str)) if not (_ob0 := _ktv_load("uww_opponent_prior_games_box_score")).empty else set()
            _opp_of_them = _tg[(_tn != str(_ktv_short)) & ~_tn.str.contains("Whitewater", case=False)
                               & _tg.index.get_level_values("game_date").astype(str).isin(_thg)]
            _r_forced, _r_all = _rate(_opp_of_them), _rate(_tg)
            _r_us = _rate(_tg[_tn.str.contains("Whitewater", case=False)])
            _gap_pct = (_r_forced - _r_all) if None not in (_r_forced, _r_all) else None
            if _gap_pct is not None and _gap_pct >= float(globals().get("KTV_TO_FORCE_GAP_PCT", 1.0)):
                _s1 = (f"{_ktv_nm} force a turnover on {_r_forced:.1f}% of possessions, against {_r_all:.1f}% for the average team on "
                       f"our box scores, and we turn it over on {_r_us:.1f}% of ours.")
                _bits = [_s1]
                if _thb["to_f"] - _base >= 2.0:
                    _bits.append(f"Per game it looks bigger ({_thb['to_f']:.1f} forced, against {_base:.1f}) because they play fast.")
                try:
                    _rb = _ktv_rotation_box(False)          # (12/17) current rotation, each man's own games
                    _st = _rb["stl"] if not _rb.empty else pd.Series(dtype=float)
                    _st = _st[_st >= 1.0].sort_values(ascending=False).head(2)
                    if len(_st):
                        _bits.append("Their steals come most from " + _ktv_and([f"{uww_surname(str(p_))} ({v_:.1f} a game)" for p_, v_ in _st.items()]) + ".")
                except Exception:
                    pass
                _imp = _ktv_clip(0.25 + _gap_pct / 4.0)
                _ffn = (globals().get("_KTV_FF") or {}).get("TOV", {}).get("net") if isinstance(globals().get("_KTV_FF"), dict) else None
                if _ffn is not None:
                    _imp = min(_imp, _ktv_ff_size(_ffn))
                _ktv_add("\U0001f6e1", "Take care of the ball", "Box scores, this season: turnover rate forced (per possession), against the average team",
                         " ".join(_bits), "Data-Driven", "Offense",
                         impact=_imp, confidence=_ktv_clip(_ktv_team_games(False) / 8.0))
    # one call, one key: "Go to our best play call: X" and "Feature our best look: X" -- the look key's other lines join the call key
    _pc_ = next((r for r in _ktv_rows if str(r.get("headline") or "").startswith("Go to our best play call: ")), None)
    _lk_ = next((r for r in _ktv_rows if str(r.get("headline") or "").startswith("Feature our best look: ")), None)
    if _pc_ is not None and _lk_ is not None:
        _cn = str(_pc_["headline"]).split(": ", 1)[1].strip()
        if str(_lk_["headline"]).split(": ", 1)[1].strip().startswith(_cn):
            _rest = re.split(r"(?<=[.!?])(?<!\bSt\.)(?<!\bJr\.)(?<!\bSr\.)(?<!\bMt\.)(?<!\bvs\.)\s+", str(_lk_.get("reasoning") or "").strip(), maxsplit=1)
            if len(_rest) > 1:
                _pc_["reasoning"] = str(_pc_.get("reasoning") or "").strip() + " " + _rest[1]
            _ktv_rows[:] = [r for r in _ktv_rows if r is not _lk_]
except Exception as _tce:
    _ktv_problems.append(f"Take care of the ball / one call one key: {type(_tce).__name__}: {_tce}")

# CONFIRMED CHANGE (12/16, the Cal Lutheran KTV review): "Close out on <shooter>" is folded into the threes key that now names
# him ("Contest threes without flying by, except Collins: close out") -- one key on their three-point shooting, not two.
try:
    _x3 = [n_ for n_ in (globals().get("_KTV_THREES_EXCEPT") or []) if n_]
    _k3 = next((r for r in _ktv_rows if str(r.get("headline") or "").startswith(("Contest threes without flying by, except", "Contest every three",
                                                                                     "Live with their threes, except"))), None)
    if _x3 and _k3 is not None:
        for _r in list(_ktv_rows):
            _h = str(_r.get("headline") or "")
            if _r is not _k3 and _h.startswith("Close out on ") and any(re.search(r"\b" + re.escape(n_) + r"\b", _h) for n_ in _x3):
                _r["brief_eligible"] = False
                _r["evidence"] = (str(_r.get("evidence") or "").rstrip() + "\nFolded into: " + str(_k3["headline"])).strip()
except Exception as _x3e:
    _ktv_problems.append(f"threes key fold: {type(_x3e).__name__}: {_x3e}")

# CONFIRMED CHANGE (requested 12/17: "Make sure that any of this information that should be in the Keys to Victory or Player
# Tendencies, is in there" -- the defense section's "Who closes it down" card). Who takes the ball away is part of an Offense key
# about turnovers, and who blocks shots is part of an Offense key about the paint: their KTV_HANDS_STL (1.0)+ steals-a-game and
# KTV_HANDS_BLK (0.8)+ blocks-a-game players in the current rotation, the top two, added to each such key that has reasoning of
# its own (a coaches' key linked to a computed one prints its headline only). Nothing when no one clears the bar.
try:
    _rb = _ktv_rotation_box(False)
    if not _rb.empty:
        _hs = _rb["stl"][_rb["stl"] >= float(globals().get("KTV_HANDS_STL", 1.0))].sort_values(ascending=False).head(2)
        _hb = _rb["blk"][_rb["blk"] >= float(globals().get("KTV_HANDS_BLK", 0.8))].sort_values(ascending=False).head(2)
        _sx_s = ("Their steals come most from " + _ktv_and([f"{uww_surname(str(p_))} ({v_:.1f} a game)" for p_, v_ in _hs.items()])
                 + "." if len(_hs) else "")
        _sx_b = (f"Their shot {'blocker' if len(_hb) == 1 else 'blockers'}: "
                 + _ktv_and([f"{uww_surname(str(p_))} ({v_:.1f} a game)" for p_, v_ in _hb.items()]) + "." if len(_hb) else "")
        for _r in _ktv_rows:
            if _r.get("brief_eligible") is False or not str(_r.get("reasoning") or "").strip() or str(_r.get("reasoning")) == "nan":
                continue
            _tp = _ktv_link_topics(_r.get("headline"))
            _end = ("Offense" if re.search(r"value the (?:basket)?ball|protect the ball|take care of the ball|ball security",
                                           str(_r.get("headline") or ""), re.I) else str(_r.get("category")))
            if _end != "Offense":
                continue
            for _tpc, _sx in (("turnovers", _sx_s), ("paint", _sx_b)):
                if _sx and _tpc in _tp and _sx.split(":")[0].split(" come")[0] not in str(_r["reasoning"]):
                    _r["reasoning"] = str(_r["reasoning"]).rstrip() + " " + _ktv_src(_sx, "Box scores, this season")
except Exception as _hde:
    _ktv_problems.append(f"their hands / shot blockers: {type(_hde).__name__}: {_hde}")

# CONFIRMED CHANGE (12/16, requested: "Build all of it" -- "the shape of their main unit, when it changes how we defend ... a line
# under a defensive key, and only when it holds for their main units"). Over every five they have played, weighted by minutes:
#   - no true big (a position shape with no B) on KTV_SHAPE_MIN_SHARE (60%)+ of their floor time -> a line on the drives / paint
#     defense key (or their top Defense key): the help comes from a smaller man, and the rim is open to drives;
#   - four or five players who take KTV_SHAPE_SHOOTER_3PA (1.5)+ threes a game on 60%+ of their floor time -> a line on the threes
#     key (or the top Defense key): every closeout is a real one.
try:
    _lu5 = _ktv_opp_lu.copy() if _ktv_opp_lu is not None and not _ktv_opp_lu.empty else pd.DataFrame()
    _grp = _ktv_load("uww_lineup_grouping")
    if not _lu5.empty and not _grp.empty and {"lineup", "grouping"} <= set(_grp.columns):
        _gk = lambda l: tuple(sorted(x.strip().lower() for x in str(l).split(",")))   # noqa: E731
        _gm = {_gk(r["lineup"]): str(r["grouping"]) for _, r in _grp.iterrows()}
        _lu5 = _lu5.assign(_g=_lu5["lineup"].map(lambda l: _gm.get(_gk(l), "")), _m=pd.to_numeric(_lu5["MIN"], errors="coerce").fillna(0))
        _tot = float(_lu5["_m"].sum())
        _bx5 = _ktv_load("uww_opponent_prior_games_box_score")
        _bx5 = _bx5[_bx5["team"].astype(str) == str(_ktv_short)] if not _bx5.empty else _bx5
        _gpl = _bx5.groupby("player")["game_date"].nunique() if len(_bx5) else pd.Series(dtype=float)
        _3pg = (pd.to_numeric(_bx5["FG3A"], errors="coerce").fillna(0).groupby(_bx5["player"]).sum() / _gpl) if len(_bx5) else pd.Series(dtype=float)
        _shoot = {str(k).strip().lower() for k, v in _3pg.items() if v >= float(globals().get("KTV_SHAPE_SHOOTER_3PA", 1.5))}
        _need = float(globals().get("KTV_SHAPE_MIN_SHARE", 0.60))
        _lines = []
        if _tot > 0 and (_lu5["_g"] != "").any():
            _nobig = float(_lu5.loc[(_lu5["_g"] != "") & ~_lu5["_g"].str.contains("B"), "_m"].sum()) / _tot
            if _nobig >= _need:
                # (12/19, the Coe before/after) this is about THEIR help defense, so it goes on an Offense key that attacks the rim
                _lines.append(("paint", f"They play without a true big {100 * _nobig:.0f}% of the time (by their lineups' minutes), "
                                        "so their help at the rim comes from a smaller man."))
        if _tot > 0 and _shoot:
            _n_sh = _lu5["lineup"].map(lambda l: sum(1 for x in str(l).split(",") if x.strip().lower() in _shoot))
            _4s = float(_lu5.loc[_n_sh >= 4, "_m"].sum()) / _tot
            if _4s >= _need and not globals().get("_KTV_THREES_COLD"):     # (12/17) not on a team we let shoot
                _lines.append(("perimeter", f"Four or five of their players on the floor take threes {100 * _4s:.0f}% of the time, "
                                            "so every closeout is a real one."))
        for _tp_, _ln in _lines:
            _host = None
            _cat_ = "Offense" if _tp_ == "paint" else "Defense"     # (12/19) see the paint line above
            _cand = [r for r in _ktv_rows if str(r.get("category")) == _cat_ and r.get("source") == "Data-Driven"
                     and r.get("brief_eligible", True)
                     and (_tp_ != "paint" or re.search(r"rim|paint|drive|inside|post|roll", str(r.get("headline")), re.I))]
            _host = next((r for r in sorted(_cand, key=ktv_priority, reverse=True) if ktv_topic(r.get("headline")) and
                          str(ktv_topic(r.get("headline"))).split("|")[0] == _tp_), None) \
                or next(iter(sorted(_cand, key=ktv_priority, reverse=True)), None)
            if _host is not None:
                # second, right after the key's own finding, so the card (4 lines) shows it
                _ps_ = [x for x in re.split(r"(?<=[.!?])(?<!\bSt\.)(?<!\bJr\.)(?<!\bSr\.)(?<!\bMt\.)(?<!\bvs\.)\s+(?=[A-Z0-9])", str(_host.get("reasoning") or "").strip()) if x]
                _at = 1 + (1 if len(_ps_) > 1 and _ps_[1].startswith("Except ") else 0)   # after a shooter exception too
                if _tp_ == "paint":
                    _at = len(_ps_)    # (12/22, the Coe review) last on an offense key: it split "they give up ... / we score ..."
                _host["reasoning"] = " ".join(_ps_[:_at] + [_ln] + _ps_[_at:]).strip() if _ps_ else _ln
                _host["evidence"] = (str(_host.get("evidence") or "").rstrip() + "\nLineup shape: " + _ln).strip()
except Exception as _she:
    _ktv_problems.append(f"lineup shape lines: {type(_she).__name__}: {_she}")

# CONFIRMED CHANGE (12/17, the Caltech KTV review: "Attack their main trio (Williamson, Fancher, Geffen)" and "Attack their main
# five (Williamson, Fancher, Geffen, Balami, Florescu)" said the same thing). When a five-man key's players include a trio key's
# three, the five is folded into the trio -- one line on the trio key says who the trio plays with most and how that five has
# done -- and the five leaves the brief ("Folded into" in its evidence).
try:
    _u3 = [r for r in _ktv_rows if str(r.get("unit_kind")) == "combo" and str(r.get("unit_players") or "").strip()]
    _u5 = [r for r in _ktv_rows if str(r.get("unit_kind")) == "five" and str(r.get("unit_players") or "").strip()]
    for _r5 in _u5:
        _p5 = {x.strip() for x in str(_r5["unit_players"]).split(";") if x.strip()}
        _r3 = next((r for r in _u3 if {x.strip() for x in str(r["unit_players"]).split(";") if x.strip()} <= _p5), None)
        if _r3 is None:
            continue
        _extra = [uww_surname(x) for x in sorted(_p5 - {x.strip() for x in str(_r3["unit_players"]).split(";")})]
        _g5 = _ktv_team_games(False)
        _ln = (f"With {_ktv_and(_extra)} beside them (their most-used five, {float(_r5['unit_min']) / _g5:.1f} minutes a game) they "
               f"are {float(_r5['unit_pm']):+.0f} in {float(_r5['unit_min']):.0f} minutes." if str(_r5["headline"]).startswith("Attack their main")
               else f"With {_ktv_and(_extra)} beside them they are {float(_r5['unit_pm']):+.0f} in {float(_r5['unit_min']):.0f} minutes.")
        _ps3 = [x for x in re.split(r"(?<=[.!?])(?<!\bSt\.)(?<!\bJr\.)(?<!\bSr\.)(?<!\bMt\.)(?<!\bvs\.)\s+(?=[A-Z0-9])", str(_r3.get("reasoning") or "").strip()) if x]
        _r3["reasoning"] = " ".join(_ps3[:1] + [_ln] + _ps3[1:]).strip()
        _r5["brief_eligible"] = False
        _r5["evidence"] = (str(_r5.get("evidence") or "").rstrip() + "\nFolded into: " + str(_r3["headline"])).strip()
except Exception as _u35e:
    _ktv_problems.append(f"five into trio fold: {type(_u35e).__name__}: {_u35e}")

# CONFIRMED CHANGE (requested 12/17: "build all of these" -- the Caltech review: post-ups were 25% of their offense at 1.05 PPP,
# yet "Take away Florescu's post-ups" (55) and "Take away their cuts" (63) sat in the table while "Contest every three" led the
# Defense card, and the drives key named Florescu too). Defense keys about the INSIDE game -- post-ups, cuts, drives, rolls, the
# rim -- that name the same man (in the headline, or "<him> finishes / takes the most") are ONE key: "Take away <him> inside:
# post-ups and cuts". Each part's own finding first, then his lines; the drives key gives only its lines about him and the
# lineup-shape line. The merged key keeps the best impact and data of its parts; the parts leave the brief ("Folded into").
try:
    _IN_K = (("post", r"post-?ups?", "post-ups"), ("cut", r"\bcuts?\b", "cuts"), ("drive", r"\bdriv", "drives"),
             ("roll", r"\brolls?\b|roll man", "rolls"), ("rim", r"\bputbacks?\b|\bat the rim\b", "finishes at the rim"))
    _byp = {}
    for _r in _ktv_rows:
        if str(_r.get("category")) != "Defense" or _r.get("source") != "Data-Driven" or _r.get("brief_eligible") is False:
            continue
        _h = str(_r.get("headline") or "")
        _kd = next((k_ for k_, rx_, _n in _IN_K if re.search(rx_, _h, re.I)), None)
        if not _kd:
            continue
        _m = (re.match(r"Take away ([A-Z][\w'-]+)'s ", _h) or re.search(r", ([A-Z][\w'-]+) most of all$", _h)
              or re.search(r"(?:^|\.\s+)([A-Z][\w'-]+) (?:finishes|takes) the most", str(_r.get("reasoning") or "")))
        if _m:
            _byp.setdefault(_m.group(1), []).append((_kd, _r))
    for _sur, _parts in _byp.items():
        if len({k_ for k_, _ in _parts}) < 2:
            continue
        _parts.sort(key=lambda z: -ktv_priority(z[1]))
        _lead = _parts[0][1]
        _find, _his = [], []
        for _kd, _r in _parts:
            _ss = [x for x in re.split(r"(?<=[.!?])(?<!\bSt\.)(?<!\bJr\.)(?<!\bSr\.)(?<!\bMt\.)(?<!\bvs\.)\s+(?=[A-Z0-9])", str(_r.get("reasoning") or "").strip()) if x]
            if not _ss:
                continue
            if _kd != "drive":
                _find.append(_ss[0])
            # (12/29) a key about HIM ("Take away Thompson's post-ups") keeps every line of its own
            _his += [x for x in _ss[1:] if re.search(r"\b" + re.escape(_sur) + r"\b", x) or x.startswith("They play without a true big")
                     or str(_r.get("headline") or "").startswith(f"Take away {_sur}'s ")]
        _nouns = []
        for _kd, _ in _parts:
            _nn = next(n_ for k_, _rx, n_ in _IN_K if k_ == _kd)
            if _nn not in _nouns:
                _nouns.append(_nn)
        _old = [str(_r["headline"]) for _, _r in _parts]
        _lead["headline"] = f"Take away {_sur} inside: " + _ktv_and(_nouns) + (
            " -- and box him out" if any("box him out" in x_ for x_ in _old) else "")
        # (requested 12/29) a drives line folded in keeps only HIS part, and sits third on the card: the headline says "drives"
        _dr = [x for x in _his if re.match(re.escape(_sur) + r" makes \d+% of his drives \(\d+ of \d+\)", x)]
        for _d0 in _dr:
            _d1 = re.match(re.escape(_sur) + r" makes \d+% of his drives \(\d+ of \d+\)", _d0).group(0)
            for _kk_, _lv_ in list(_KTV_CLIP_LINKS.items()):
                if not isinstance(_kk_, tuple):          # a whole-sentence link: nothing to carry over
                    continue
                _sk_, _an_ = _kk_
                if _an_ and _an_ in _d1 and _ktv_link_key(_d0).startswith(_sk_[:40]):
                    _KTV_CLIP_LINKS[(_ktv_link_key(_d1), _an_)] = dict(_lv_, sentence=_d1)
            _his = [x for x in _his if x != _d0]
            _his.insert(min(1, len(_his)), _d1 + ".")
        _lead["reasoning"] = " ".join(dict.fromkeys(_find + _his))
        _lead["evidence"] = ("\n".join(str(_r.get("evidence") or "") for _, _r in _parts) + "\nCombined from: " + "; ".join(_old)).strip()
        _iv = [x_ for _, _r in _parts for x_ in (_r.get("impact"),) if x_ is not None and x_ == x_]
        _cv = [x_ for _, _r in _parts for x_ in (_r.get("confidence"),) if x_ is not None and x_ == x_]
        if _iv:
            _lead["impact"] = max(_iv)
        if _cv:
            _lead["confidence"] = max(_cv)
        for _kd, _r in _parts[1:]:
            _r["brief_eligible"] = False
            _r["evidence"] = (str(_r.get("evidence") or "").rstrip() + "\nFolded into: " + _lead["headline"]).strip()
except Exception as _ine:
    _ktv_problems.append(f"inside key merge: {type(_ine).__name__}: {_ine}")

# CONFIRMED CHANGE (requested 12/17: "build all of these" -- "Push the ball in transition" (61) sat under "They take away
# pull-ups" (63) although the biggest four factor was the turnovers we force). When the turnover factor is ours, the push key says
# so -- every turnover we force is a runout -- and is worth at least KTV_PUSH_TOV_W (0.6) of that factor's size.
try:
    _pk = next((r for r in _ktv_rows if str(r.get("headline") or "") in ("Push the ball in transition", "Run after our stops")), None)
    _tf = (globals().get("_KTV_FF") or {}).get("TOV") if isinstance(globals().get("_KTV_FF"), dict) else None
    if _pk is not None and _tf and float(_tf.get("net", 0)) > 0:
        _rw = (globals().get("_KTV_FF") or {}).get("_raw")
        _ln = (f"{_ktv_nm} turn it over on {_rw[2]['TOV']:.1f}% of possessions -- every turnover we force is a runout."
               if _rw else "Every turnover we force is a runout.")
        _pk["reasoning"] = (str(_pk.get("reasoning") or "").strip() + " " + _ktv_src(_ln, "Box scores: the four-factor model")).strip()
        _pk["impact"] = max(float(_pk.get("impact") or 0), float(globals().get("KTV_PUSH_TOV_W", 0.6)) * _ktv_ff_size(float(_tf["net"])))
except Exception as _pke:
    _ktv_problems.append(f"push / turnovers: {type(_pke).__name__}: {_pke}")

# (12/29) a "go at transition" on their combo / lineup key contradicts "Don't count on transition points: they get back"
if globals().get("_KTV_THEY_GET_BACK"):
    for _r in _ktv_rows:
        if str(_r.get("source")) == "Lineup Scouting" and "go at transition" in str(_r.get("headline")):
            _r["headline"] = re.sub(r",?\s*(?:and )?go at transition", "", str(_r["headline"])).rstrip(" :")
            _r["reasoning"] = " ".join(x for x in re.split(r"(?<=[.!?])(?<!\bSt\.)(?<!\bJr\.)(?<!\bSr\.)\s+(?=[A-Z0-9])", str(_r.get("reasoning") or ""))
                                       if "on transition" not in x)

# CONFIRMED CHANGE (requested 12/29, the UW-River Falls review: "Get to the line, and go at Cleary early"). When the free-throw
# factor is ours, the key about their foul-prone big says what it is worth and takes that factor's size when it is bigger.
try:
    _bk = next((r for r in _ktv_rows if str(r.get("headline") or "").startswith("Go at their bigs early: ")), None)
    _ffr = _KTV_FF.get("FTR") if isinstance(_KTV_FF, dict) else None
    if _bk is not None and _ffr and float(_ffr["net"]) >= 0.5:
        _who_b = str(_bk["headline"]).split(": ", 1)[1]
        _bk["headline"] = f"Get to the free-throw line: go at {_who_b} early"
        _ps_ = re.split(r"(?<=[.!?])\s+(?=[A-Z])", str(_bk["reasoning"]).strip(), maxsplit=1)
        _ln = _ktv_src(f"We should shoot {_ffr['cu']:.0f} free throws to their {_ffr['ct']:.0f}, worth {_ffr['net']:+.1f} points a game to us",
                       "Box scores: the four-factor model")
        _bk["reasoning"] = _ps_[0] + " " + _ln + "." + (" " + _ps_[1] if len(_ps_) > 1 else "")
        _bk["impact"] = max(float(_bk.get("impact") or 0), _ktv_ff_size(float(_ffr["net"])))
        _bk["confidence"] = max(float(_bk.get("confidence") or 0), 0.8)
        # one key on the line: the bare four-factor key folds in
        _ktv_rows[:] = [r for r in _ktv_rows if not str(r.get("headline") or "").startswith("Win the free-throw battle")]
except Exception as _bke:
    _ktv_problems.append(f"bigs / free throws: {type(_bke).__name__}: {_bke}")

# Both ends of one situation are one key, in Intangibles (the rule: anything about both offense and defense goes there):
# after timeouts, late and close, baseline / sideline inbounds. Each end keeps its own sentences, ours first.
try:
    _PAIRS = ((r"^Get a good look out of our timeouts$", r"^Be ready for their after-timeout plays$",
               lambda o_, d_: "After timeouts: get a good look, and be ready for theirs"),
              (r"^Late and close, go to ", r"^Late and close, (take|be ready for|.* get better)",
               lambda o_, d_: "Late and close: " + re.sub(r"^Late and close, ", "", o_) + "; " + re.sub(r"^Late and close, ", "", d_)),
              (r"^Score out of baseline inbounds$", r"^Defend their baseline inbounds plays$",
               lambda o_, d_: "Baseline inbounds: score out of ours, defend theirs"),
              (r"^Score out of sideline inbounds$", r"^Defend their sideline inbounds plays$",
               lambda o_, d_: "Sideline inbounds: score out of ours, defend theirs"))
    if globals().get("KTV_COMBINE_BOTH_ENDS", True):
        for _ro, _rd, _mk in _PAIRS:
            _o = next((r for r in _ktv_rows if r.get("source") == "Data-Driven" and re.search(_ro, str(r.get("headline") or ""))), None)
            _d = next((r for r in _ktv_rows if r.get("source") == "Data-Driven" and re.search(_rd, str(r.get("headline") or ""))), None)
            if _o is None or _d is None:
                continue
            _o["headline"] = _mk(str(_o["headline"]), str(_d["headline"]))
            _o["reasoning"] = (str(_o.get("reasoning") or "").strip() + " " + str(_d.get("reasoning") or "").strip()).strip()
            _o["evidence"] = (str(_o.get("evidence") or "").strip() + "\n" + str(_d.get("evidence") or "").strip()).strip()
            _o["category"] = "Intangibles"
            _o["impact"] = max(x_ for x_ in (_o.get("impact"), _d.get("impact"), 0.0) if x_ is not None and x_ == x_)
            _o["confidence"] = max(x_ for x_ in (_o.get("confidence"), _d.get("confidence"), 0.0) if x_ is not None and x_ == x_)
            _ktv_rows[:] = [r for r in _ktv_rows if r is not _d]
except Exception as _cbe:
    _ktv_problems.append(f"Both-ends keys: {type(_cbe).__name__}: {_cbe}")

ktv_keys = pd.DataFrame(_ktv_rows)
if ktv_keys.empty:
    ktv_keys = pd.DataFrame(columns=_KTV_COLS)
else:
    ktv_keys["game_date"] = _ktv_game_date
    # Grouped by category, generator order preserved inside each group, then numbered across the whole
    # sorted list -- so a coach can cite "key 7" and everyone is looking at the same key.
    ktv_keys["_cat_rank"] = ktv_keys["category"].apply(
        lambda c: _KTV_CATEGORY_ORDER.index(c) if c in _KTV_CATEGORY_ORDER else len(_KTV_CATEGORY_ORDER))
    ktv_keys = ktv_keys.sort_values("_cat_rank", kind="stable").drop(columns="_cat_rank")
    ktv_keys["key_number"] = range(1, len(ktv_keys) + 1)
    # CONFIRMED CHANGE (requested 12/2: "We need to add additional credit to the score when it is noted in the coach's team
    # strength or keys to victory"). A computed key on a topic the staff named in their report -- a Team Strength
    # ("TRANSITION!!!" -> tempo / transition keys, "Active 2-3 Zone Defense" -> the zone keys) or one of their Keys to Victory
    # -- gets KTV_STAFF_MATCH_BONUS points per kind of staff item that names it (Team Strengths, Keys to Victory), shown in
    # its evidence as "Noted by the coaches: ...". Topics are ktv_topic's, ignoring side.
    _SMB = float(globals().get("KTV_STAFF_MATCH_BONUS", 10))
    _staff_src = ("Keys to Victory", "Team Strengths", "Coach Notes")
    _tp = lambda h: (ktv_topic(h) or "").split("|")[0]                                   # noqa: E731
    _staff = ktv_keys[ktv_keys["source"].astype(str).isin(_staff_src)]
    _st_topics = {}
    # CONFIRMED CHANGE (requested 12/10: 'Instead of having a keys to victory like "Win: rebounds, FTs, & turnovers!!", I think this
    # should just give additional points to any keys that include those 3 things'). A coaches' Key to Victory naming two or more
    # subjects ("WIN: REBOUNDS, FTs, & TURNOVERS!!") is not printed as a key: each subject it names (split on commas, "&", "/",
    # "and") gives the coaches' bonus to the computed keys on it, and the key itself stays in the app only.
    _multi_staff = set()
    for _si, _sr in _staff.iterrows():
        _parts = [p_ for p_ in re.split(r",|&|/|\band\b|\+", str(_sr["headline"])) if p_.strip()]
        _pts = {_tp(p_) for p_ in _parts} - {""}
        _t = _tp(_sr["headline"])
        for _t2 in ({_t} | _pts) - {""}:
            _st_topics.setdefault(_t2, []).append((str(_sr["source"]), str(_sr["headline"])))
        if str(_sr["source"]) in ("Keys to Victory", "Coach Notes") and len(_pts) >= 2 and globals().get("KTV_STAFF_MULTI_AS_BONUS", True):
            _multi_staff.add(_si)
    for _si in _multi_staff:
        ktv_keys.at[_si, "brief_eligible"] = False
        _ev = str(ktv_keys.at[_si, "evidence"] or "")
        ktv_keys.at[_si, "evidence"] = ((_ev.rstrip() + "\n") if _ev and _ev.lower() != "nan" else "") + \
            "Not printed as a key: it gives the coaches' bonus to the keys on each thing it names"
    ktv_keys["staff_bonus"] = 0.0
    _ktv_quoted_strengths = set()
    _st_cat = {str(h_): str(c_) for h_, c_ in zip(_staff["headline"], _staff["category"])}
    for _i, _kr in ktv_keys.iterrows():
        if str(_kr["source"]) in _staff_src:
            continue
        # CONFIRMED CHANGE (requested 12/10: "Yes, do those changes"): a lineup / combo key is about the UNIT, and its topic only
        # comes from the verb tacked on its headline -- Alma's "Attack ... combo: pressure the ball" took +20 from the coaches'
        # "Defensive pressure & connectedness" and from Alma's own strength "Take care of the ball", which says the opposite
        if str(_kr["source"]) == "Lineup Scouting":
            continue
        _hits = _st_topics.get(_tp(_kr["headline"]), [])
        # (12/10) a Team Strength is the OPPONENT's strength: it backs a key that says they are good at it ("Box out ...",
        # "Take away ..."), not one that says they are weak at it -- "Pressure the actions they turn it over on" took +10 and
        # a "the coaches list take care of the ball ... as a strength" clause from Alma's "Take care of the ball"
        if re.match(r"(?i)\s*(attack|pressure|go at|exploit|beat|funnel|live with|switch or go under|go under|help off|make them)\b",
                    str(_kr["headline"])):
            _hits = [h_ for h_ in _hits if h_[0] != "Team Strengths"]
        # CONFIRMED BUG (fixed 2027-01-01, same request): a coaches' item about one end backed a key on the OTHER end. "Pack the
        # paint" (their defense) gave +10 and a "the coaches' report lists pack the paint ... as a strength" line to "Don't allow
        # UW-River Falls to drive", and "Very good defensive rebounding team" did the same for "Box out Thompson".
        _ke = str(_kr.get("category"))
        if _ke in ("Offense", "Defense"):
            _hits = [h_ for h_ in _hits if _st_cat.get(h_[1]) not in ("Offense", "Defense") or _st_cat.get(h_[1]) == _ke]
        if _hits:
            _kinds = {("Keys to Victory" if s_ == "Coach Notes" else s_) for s_, _ in _hits}
            ktv_keys.at[_i, "staff_bonus"] = _SMB * (1 if _KTV_RESULT_RX.search(str(_kr["headline"])) else len(_kinds))
            # (12/2) the staff's own description goes into the key's first sentence (rule D6), for any matched key
            _strs = [h_ for s_, h_ in _hits if s_ == "Team Strengths"]
            _rsn = str(_kr.get("reasoning") or "")
            if _strs and _rsn and _rsn.lower() != "nan":
                _p = re.split(r"(?<=[.!?])(?<!\bSt\.)(?<!\bJr\.)(?<!\bSr\.)(?<!\bMt\.)(?<!\bvs\.)\s+(?=[A-Z0-9])", _rsn, maxsplit=1)
                _cl = _ktv_strength_clause(_strs[0], _p[0], topic_words=_KTV_TOPIC_WORDS.get(_tp(_kr["headline"]), ()),
                                           whole=str(_kr["headline"]) + " " + (_p[1] if len(_p) > 1 else ""))
                if _cl:
                    _ktv_quoted_strengths.add(_strs[0])          # (12/10) folded into this key -- not printed again on its own
                    _st_nm = re.sub(r"(?i)^opponent strength:\s*", "", _strs[0]).strip()
                    _st_lab = "Coaches' scouting report (Team Strengths): \"" + _st_nm + "\""
                    _ktv_src(_cl.strip(), _st_lab)
                    _ktv_src(re.sub(r"^and\s+", "", _cl.strip()), _st_lab)
                    # a first sentence that is about them only takes the clause; one that also talks about us ("...; we play
                    # at 70") gets it as its own sentence right after, so it can't read as being about us
                    if re.search(r";|\bwe\b|\bour\b|\bus\b", _p[0], re.I):
                        _own = _cl.strip()
                        _own = (_own[4:] if _own.startswith("and ") else _own)
                        _own = _own[:1].upper() + _own[1:]
                        ktv_keys.at[_i, "reasoning"] = _p[0].rstrip(".!?") + ". " + _own + ". " + (_p[1] if len(_p) > 1 else "")
                    else:
                        ktv_keys.at[_i, "reasoning"] = _p[0].rstrip(".!?") + _cl + ". " + (_p[1] if len(_p) > 1 else "")
            _ev = str(_kr.get("evidence") or "").rstrip()
            ktv_keys.at[_i, "evidence"] = ((_ev + "\n") if _ev and _ev.lower() != "nan" else "") + \
                "Noted by the coaches: " + "; ".join(h_ for _, h_ in _hits)
    # CONFIRMED CHANGE (requested 12/10: "Yes" -- after "tell me if you think all Keys to Victory are grouped correctly")
    # A Team Strength whose words now sit inside a computed key ("The coaches' report lists them as a good rebounding team on
    # both ends" in the box-out key) is not printed again as a key of its own; it stays in the app.
    for _i, _kr in ktv_keys.iterrows():
        if str(_kr["source"]) == "Team Strengths" and str(_kr["headline"]) in _ktv_quoted_strengths:
            ktv_keys.at[_i, "brief_eligible"] = False
            _ev = str(_kr.get("evidence") or "")
            ktv_keys.at[_i, "evidence"] = ((_ev.rstrip() + "\n") if _ev and _ev.lower() != "nan" else "") + "Quoted inside a computed key on the same subject"
    # CONFIRMED CHANGE (requested 12/2: "the statistics that make up the Team Comparison cards should also be included in the
    # Keys to Victory. For example, the 'Assists 9.8 -- 15.8 (5.9)' is a good indicator that they have 'Opponent strength:
    # Offensive Ball Movement (unselfish)'"). The per-game team stats the brief's Team Comparison strip shows (same box scores,
    # same totals / games -- 87 _sb_team_line) are matched to keys by topic. A stat is added to a key only when it points the
    # way the key does (rule A15) and the two teams differ clearly (_KTV_TS_MIN_REL of the larger number). A key whose edge
    # was never measured (a staff Team Strength) gets the stat's gap as its measured edge.
    try:
        _KTV_TS_MIN_REL = float(globals().get("KTV_TEAM_STAT_MIN_REL", 0.10))

        def _ts_line(box, me):
            rows = box[me]
            g = rows["game_date"].nunique() if "game_date" in rows.columns else 0
            if not g:
                return None
            t = {c: pd.to_numeric(rows[c], errors="coerce").sum() for c in
                 ("FGM", "FGA", "FG3M", "FG3A", "REB", "AST", "TO", "STL", "BLK") if c in rows.columns}
            return {"games": g, "REB": t.get("REB", 0) / g, "AST": t.get("AST", 0) / g, "TO": t.get("TO", 0) / g,
                    "STL": t.get("STL", 0) / g, "BLK": t.get("BLK", 0) / g,
                    "3P%": 100 * t["FG3M"] / t["FG3A"] if t.get("FG3A") else None}

        _tsb_u, _tsb_o = _ktv_load("uww_pbp_box_score"), _ktv_load("uww_opponent_prior_games_box_score")
        _TS_US = _ts_line(_tsb_u, _tsb_u["team"].astype(str).str.contains("Whitewater", case=False, na=False)) \
            if not _tsb_u.empty and "team" in _tsb_u.columns else None
        _TS_TH = _ts_line(_tsb_o, _tsb_o["team"].astype(str) == str(_ktv_short)) \
            if not _tsb_o.empty and "team" in _tsb_o.columns else None
        # stat -> (higher is better, how it is said)
        _TS_SAY = {"AST": (True, "assists"), "REB": (True, "rebounds"), "STL": (True, "steals"), "BLK": (True, "blocks"),
                   "TO": (False, "turnovers"), "3P%": (True, None)}
        # (topic, side) -> [(stat, "better" | "worse")]: which team-stat gap backs a key on that topic. "better" = they are
        # better at it than we are, "worse" = they are worse. A staff Team Strength counts as side "def" (their strength).
        _TS_SPEC = {("ball-movement", "def"): [("AST", "better")],
                    ("rebounding", "def"): [("REB", "better")], ("rebounding", "off"): [("REB", "worse")],
                    ("perimeter", "def"): [("3P%", "better")],
                    ("pressure", "def"): [("TO", "worse")]}
        # CONFIRMED CHANGE (12/16, requested: "Build all of them" -- the Cal Lutheran KTV review: "Cal Lutheran averages 1.0 more
        # steals a game than we do" under "Take care of the ball", and "0.4 fewer blocks" under "Attack the paint"). On an
        # offense key these set THEIR defense beside OUR defense, which says nothing about our offense against them; the
        # ("pressure" / "paint" / "zone", "off") pairs are gone. The defense-side pairs compare like with like and stay.

        def _ts_sentence(stat):
            u, t = _TS_US.get(stat), _TS_TH.get(stat)
            gap = abs(t - u)
            if stat == "3P%":
                return f"{_ktv_nm} shoots {gap:.1f}% {'better' if t > u else 'worse'} from three ({t:.1f}%) than we do"
            if stat == "TO":
                return f"{_ktv_nm} turns it over {gap:.1f} {'more' if t > u else 'fewer'} times a game ({t:.1f}) than we do"
            return f"{_ktv_nm} averages {gap:.1f} {'more' if t > u else 'fewer'} {_TS_SAY[stat][1]} a game ({t:.1f}) than we do"

        if _TS_US and _TS_TH:
            for _i, _kr in ktv_keys.iterrows():
                _tsx = ktv_topic(_kr["headline"]) or ""
                _tpc = _tsx.split("|")[0]
                _side = "def" if str(_kr["source"]) == "Team Strengths" else (_tsx.split("|")[1] if "|" in _tsx else "")
                _add, _rel_best = [], 0.0
                for _st, _want in _TS_SPEC.get((_tpc, _side), []):
                    # (12/10) "Alma averages 8.0 more rebounds a game" mixes in how many shots each team misses -- not on a key
                    # that already gives the offensive-rebound rate
                    if _st == "REB" and re.search(r"own misses|their misses|offensive rebound", str(_kr.get("reasoning") or ""), re.I):
                        continue
                    u, t = _TS_US.get(_st), _TS_TH.get(_st)
                    if u is None or t is None:
                        continue
                    _rel = abs(t - u) / (max(abs(t), abs(u)) or 1.0)
                    _hib = _TS_SAY[_st][0]
                    _they_better = (t > u) == _hib
                    if _rel < _KTV_TS_MIN_REL or _they_better != (_want == "better"):
                        continue                      # too close, or it points the other way (rule A15)
                    _sx = _ktv_src(_ts_sentence(_st), f"Box scores (team stats): {_TS_TH['games']} of their games, {_TS_US['games']} of ours")
                    if _sx.lower() in str(_kr.get("reasoning") or "").lower():
                        continue
                    _add.append(_sx)
                    _rel_best = max(_rel_best, _rel)
                if not _add:
                    continue
                _rsn = str(_kr.get("reasoning") or "")
                _rsn = "" if _rsn.lower() == "nan" else _rsn.strip()
                _new = " ".join(x + "." for x in _add)
                if str(_kr["source"]) == "Team Strengths" or not _rsn:
                    ktv_keys.at[_i, "reasoning"] = (_new + (" " + _rsn if _rsn else "")).strip()   # the premise first (D6)
                else:
                    ktv_keys.at[_i, "reasoning"] = _rsn.rstrip() + ("" if _rsn.rstrip().endswith((".", "!", "?")) else ".") + " " + _new
                _ev = str(_kr.get("evidence") or "").rstrip()
                ktv_keys.at[_i, "evidence"] = ((_ev + "\n") if _ev and _ev.lower() != "nan" else "") + \
                    f"Team stats, per game ({_TS_TH['games']} of their games, {_TS_US['games']} of ours): " + "; ".join(_add)
                if pd.isna(pd.to_numeric(_kr.get("impact"), errors="coerce")):
                    ktv_keys.at[_i, "impact"] = _ktv_clip(0.15 + 1.5 * _rel_best)
                    ktv_keys.at[_i, "confidence"] = _ktv_clip(min(_TS_TH["games"], _TS_US["games"]) / 10.0)
    except Exception as _tse:
        _ktv_problems.append(f"Team stats on keys: {_tse}")
    # CONFIRMED CHANGE (requested 12/10: "Yes" -- Defense / Offense keys weighed by how often they happen)
    # A computed Offense / Defense / Intangibles key's size of the edge is multiplied by how often the thing it is about happens:
    # the largest count its reasoning quotes ("(181 ...", "(31 Poss", "(41 of their 181") per game, over KTV_VOLUME_FULL_PG
    # (12) a game, between KTV_VOLUME_MIN_W (0.25) and KTV_VOLUME_MAX_W (1.5). Alma's after-timeout key (11 possessions, about
    # 1.4 a game) had tied for second with "Contest every three", and "Don't allow Alma to drive" (181 drives, 23 a game) was
    # tenth. Keys with no count in their reasoning, staff keys, lineup and player keys are left alone, and so is "Take away
    # their go-to play call", whose edge is already how often it is run.
    try:
        _vg_th, _vg_us = _ktv_team_games(False), _ktv_team_games(True)
        _vfull = float(globals().get("KTV_VOLUME_FULL_PG", 12))
        _vlo, _vhi = float(globals().get("KTV_VOLUME_MIN_W", 0.25)), float(globals().get("KTV_VOLUME_MAX_W", 1.5))
        for _i, _kr in ktv_keys.iterrows():
            if str(_kr.get("source")) != "Data-Driven" or str(_kr.get("category")) not in ("Offense", "Defense", "Intangibles"):
                continue
            if str(_kr.get("headline")).lower().startswith("take away their go-to play call"):
                continue
            _imp0 = pd.to_numeric(_kr.get("impact"), errors="coerce")
            _rsn = str(_kr.get("reasoning") or "")
            # the subject's own count: the FIRST count in each of the first two sentences that quote one (a sentence's later
            # counts are usually the comparison -- "(21 Poss), far below the 0.81 they allow when they don't press (89 Poss)")
            # a key about two things in the same shape ("They make 60% on cuts (24 of 40) ... They make 56% in transition (49 of
            # 87)") counts both: sentences opening with the same two words as the first one add up
            _ns, _p0, _sum0 = [], None, 0
            for _sx in re.split(r"(?<=[.!?])(?<!\bSt\.)(?<!\bJr\.)(?<!\bSr\.)(?<!\bMt\.)(?<!\bvs\.)\s+", _rsn):
                _mm = re.search(r"\((\d+) Poss|\b\d+ of (?:their |our |the )?(\d+)\b|\bon (\d+) (?:attempts|shots|possessions)\b", _sx)
                if not _mm:
                    continue
                _c_ = int(next(g_ for g_ in _mm.groups() if g_))
                _pw = " ".join(_sx.split()[:2]).lower()
                if _p0 is None:
                    _p0, _sum0 = _pw, _c_
                elif _pw == _p0:
                    _sum0 += _c_
                elif len(_ns) < 1:
                    _ns.append(_c_)
            if _p0 is not None:
                _ns.append(_sum0)
            if pd.isna(_imp0) or not _ns:
                continue
            _gm = {"Defense": _vg_th, "Offense": _vg_us}.get(str(_kr.get("category")), (_vg_th + _vg_us) / 2.0)
            _pg = max(_ns) / max(_gm, 1)
            _w = max(_vlo, min(_vhi, _pg / _vfull))
            ktv_keys.at[_i, "impact"] = max(0.0, min(1.0, float(_imp0) * _w))
            _ev0 = str(_kr.get("evidence") or "")
            ktv_keys.at[_i, "evidence"] = ((_ev0.rstrip() + "\n") if _ev0 and _ev0.lower() != "nan" else "") + \
                f"How often: about {_pg:.1f} a game ({max(_ns)} over {_gm:g} games) -- the size of the edge counts {_w:.2f} of it"
    except Exception as _vwe:
        _ktv_problems.append(f"Volume weighting: {type(_vwe).__name__}: {_vwe}")
    ktv_keys["priority_score"] = ktv_keys.apply(ktv_priority, axis=1)
    ktv_keys["reasoning_sources"] = [_ktv_sentence_sources(r_, s_) for r_, s_ in zip(ktv_keys["reasoning"], ktv_keys["source"])]
    ktv_keys = ktv_keys.reindex(columns=_KTV_COLS)

ktv_keys.to_csv(os.path.join(APP_DATA_DIR, "uww_ktv_keys.csv"), index=False)
# (12/2) sentence -> the Synergy plays behind it, for the brief's clickable bullets
pd.DataFrame([dict(v, opponent=str(_ktv_short)) for v in _KTV_CLIP_LINKS.values()],
             columns=["opponent", "sentence", "iids", "plays", "possessions", "title", "anchor"]) \
    .to_csv(os.path.join(APP_DATA_DIR, "uww_ktv_clip_links.csv"), index=False)
print(f"  {len(_KTV_CLIP_LINKS)} key sentence(s) link to their plays in Synergy -> uww_ktv_clip_links.csv")
print(f"Wrote uww_ktv_keys.csv -- {len(ktv_keys)} key(s) for {_ktv_short or 'no opponent'}"
      + (f": {ktv_keys['category'].value_counts().to_dict()}" if not ktv_keys.empty else ""))
if not ktv_keys.empty:
    _brief_pick = ktv_select_for_brief(ktv_keys)
    print(f"  Brief will show {len(_brief_pick)} of {len(ktv_keys)} (score >= {KTV_BRIEF_RULES['min_score']}, "
          f"max {KTV_BRIEF_RULES['max_keys']}); Bottom Line keys are added and re-ranked in the brief cell:")
    for _, _r in ktv_keys.sort_values("priority_score", ascending=False).iterrows():
        _on = "*" if _r["key_number"] in set(_brief_pick["key_number"]) else " "
        print(f"   {_on} {_r['priority_score']:5.1f}  #{int(_r['key_number'])} {_r['headline'][:80]}")
if _ktv_problems:
    # Printed, not swallowed: a key quietly missing from a coach's brief is the worse failure.
    print("  Generators that FAILED (their keys are missing from the table above):")
    for _p in _ktv_problems:
        print(f"    - {_p}")
if ktv_keys.empty and not _ktv_problems:
    print("  (No keys built. Expected with before_scout=\"yes\" for the written ones; the rest need the "
          "opponent's tagged prior games and this season's lineup stints.)")
