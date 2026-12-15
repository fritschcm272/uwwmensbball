# 18_turn_raw_4_column_play_by_play_table_into.py -- code for the notebook section "e.g. "Start 1st Half" / "End 2nd Half" -- no team/player/score attached to these marker ro"
# Runs inside the notebook via run_section("18_turn_raw_4_column_play_by_play_table_into"); its settings are in that notebook cell.

def parse_time_to_seconds(time_raw):
    """'19:58 (H1)' -> ('H1', 1198)."""
    if pd.isna(time_raw):
        return None, None
    m = re.match(r"(\d+):(\d+)\s*\((\w+)\)", str(time_raw).strip())
    if not m:
        return None, None
    minutes, seconds, period = m.groups()
    return period, int(minutes) * 60 + int(seconds)


def build_pbp_events(raw_df, opponent, game_date, self_team="UW-Whitewater", self_column="uww_text"):
    """One row per event (or per period-start/end marker), carrying the running score after that event.
    `self_team` labels whichever column `self_column` points at. Defaults match UW-Whitewater's own game files,
    where the "uww_text" column is always UWW's own events. For an opponent's OWN schedule snapshot (e.g.
    scouting an opponent's games before they face Whitewater), FastScout puts the exporting team's own events in
    a FIXED column regardless of home/away -- but which raw column that is varies file-to-file depending on
    whose FastScout account captured it, so the caller must resolve `self_column` empirically (e.g. by matching
    known roster player names) rather than assume "uww_text"."""
    rows = []
    current_period = None
    for i, r in raw_df.iterrows():
        period, seconds = parse_time_to_seconds(r["time_raw"])
        if period:
            current_period = period
        score_raw = r["score_raw"]
        score_m = re.match(r"^(\d+)-(\d+)$", str(score_raw).strip()) if pd.notna(score_raw) else None
        if score_m is None:
            # e.g. "Start 1st Half" / "End 2nd Half" -- no team/player/score attached to these marker rows
            rows.append({
                "opponent": opponent, "game_date": game_date, "event_order": i, "period": current_period,
                "time_remaining": None, "time_remaining_seconds": None, "team": None,
                "event_type": "period_marker", "raw_text": str(score_raw).strip(),
                "uww_score": None, "opp_score": None,
            })
            continue
        uww_score, opp_score = int(score_m.group(1)), int(score_m.group(2))
        # CONFIRMED BUG (found 11/19 from the brief: Hope's late possessions against Franklin were labelled
        # "Trailing by 10+" when Hope were WINNING by 20). The score cell follows the TABLE'S COLUMN ORDER --
        # header "Time | <Team A> | Score | <Team B>" means "<A>-<B>" -- but these two names were assigned
        # positionally no matter which column `self_column` points at. For UWW's own files that is right
        # (36_ pre-swaps the columns AND reverses the score before calling), but an opponent's own file puts
        # their events in whichever column their FastScout account captured, and all four of Hope's prior
        # games put them SECOND. Everything that reads "uww_score" as the self_team's score was therefore
        # inverted on those games: the Leading/Trailing labels, and -- the costly one -- 45_'s opponent
        # lineup +/-, which feeds "their worst net-rating units" on the keys, the cards and the app. Hope's
        # stints summed to -6 and -20 in games they won by 6 and 20. The clutch filter uses abs(margin), so
        # it was never affected. Scores now follow self_column, as the events already do.
        if self_column != "uww_text":
            uww_score, opp_score = opp_score, uww_score
        opp_column = "opp_text" if self_column == "uww_text" else "uww_text"
        for team_label, text in [(self_team, r[self_column]), (opponent, r[opp_column])]:
            if pd.notna(text) and str(text).strip():
                rows.append({
                    "opponent": opponent, "game_date": game_date, "event_order": i, "period": current_period,
                    "time_remaining": r["time_raw"], "time_remaining_seconds": seconds, "team": team_label,
                    "raw_text": str(text).strip(), "uww_score": uww_score, "opp_score": opp_score,
                    **classify_event(str(text).strip()),
                })
    return ft_fill_trips(pd.DataFrame(rows))

# CONFIRMED CHANGE (requested 12/1: number the free throws that the home scorekeeper writes without "(1 of 2)").
# A trip is the same shooter, same team, same clock, on consecutive lines; substitutions, timeouts and team / deadball
# rebounds in between do not end it (a missed first shot is often followed by "<Team> Deadball Rebound"). Only trips
# where NO line already carries a number are filled, so files that write "(1 of 2)" are never touched.
_FT_TYPES = ("free_throw_made", "free_throw_missed")
_FT_CLOCK_SLACK = 3   # seconds the clock may move inside one trip
_FT_NEUTRAL = ("sub_in", "sub_out", "timeout", "team_deadball_rebound_offensive", "team_deadball_rebound_defensive")


def _ft_neutral(r):
    et = r.get("event_type")
    return et in _FT_NEUTRAL or (et == "unclassified" and "Deadball Rebound" in str(r.get("raw_text") or ""))


def ft_fill_trips(df):
    """Fill ft_num / ft_total on un-numbered free throws, and mark each filled trip in ft_trip_note:
    'and-one' (one shot after a made basket by the same player at the same clock), 'front end' (one missed shot with
    no basket -- the front end of a one-and-one), 'check' (one MADE shot with no basket: a line is probably missing
    from the source). Returns the frame; never raises on an unexpected shape."""
    if df is None or df.empty or "event_type" not in df.columns:
        return df
    for c in ("ft_num", "ft_total", "ft_trip_note"):
        if c not in df.columns:
            df[c] = None
    recs = df.to_dict("records")
    idx = list(df.index)
    i, n = 0, len(recs)
    while i < n:
        r = recs[i]
        if r.get("event_type") not in _FT_TYPES:
            i += 1
            continue
        trip, j = [i], i + 1
        while j < n:
            q = recs[j]
            # The scorekeeper's clock can tick between the two shots (Anderson @ Olivet 11/7: 1st at 4:31, 2nd at
            # 4:29), so a later shot by the same shooter within _FT_CLOCK_SLACK seconds still belongs to the trip.
            _dt = (abs(float(q.get("time_remaining_seconds")) - float(r.get("time_remaining_seconds")))
                   if pd.notna(q.get("time_remaining_seconds")) and pd.notna(r.get("time_remaining_seconds")) else 0.0)
            if q.get("period") != r.get("period") or _dt > _FT_CLOCK_SLACK:
                break
            if _dt and not (q.get("event_type") in _FT_TYPES and q.get("player") == r.get("player")) and not _ft_neutral(q):
                break
            if q.get("event_type") in _FT_TYPES:
                if q.get("player") == r.get("player") and q.get("team") == r.get("team"):
                    trip.append(j)
                    j += 1
                    continue
                break
            if _ft_neutral(q):
                j += 1
                continue
            break
        numbered = any(pd.notna(recs[k].get("ft_num")) and str(recs[k].get("ft_num")) not in ("", "None") for k in trip)
        if not numbered:
            note = None
            if len(trip) == 1:
                # ... and the basket can be logged a second before the foul (Franklin @ Olivet 11/6: made 2 at 4:23,
                # foul and free throw at 4:22).
                basket = any(recs[k].get("event_type") == "made_shot" and recs[k].get("player") == r.get("player")
                             and recs[k].get("period") == r.get("period")
                             and pd.notna(recs[k].get("time_remaining_seconds")) and pd.notna(r.get("time_remaining_seconds"))
                             and abs(float(recs[k]["time_remaining_seconds"]) - float(r["time_remaining_seconds"])) <= _FT_CLOCK_SLACK
                             for k in range(max(0, i - 8), i))
                if basket:
                    note = "and-one"
                elif r.get("event_type") == "free_throw_missed":
                    note = "front end"
                else:
                    note = "check"
            for m, k in enumerate(trip, start=1):
                df.at[idx[k], "ft_num"] = m
                df.at[idx[k], "ft_total"] = len(trip)
                df.at[idx[k], "ft_trip_note"] = note or "numbered"
        i = trip[-1] + 1
    return df


def pbp_points_check(events, self_team, self_final, other_final, label):
    """CONFIRMED CHANGE (requested 12/1): the rebuilt play-by-play has to add up to the real final score. Prints one
    '!!' line per team that does not, so the next scorekeeper format change is caught the run it happens."""
    try:
        if events is None or events.empty or pd.isna(self_final) or pd.isna(other_final):
            return
        pts = {"made_shot": None, "free_throw_made": 1}
        def _p(t):
            e = events[events["team"] == t] if t is not None else events[events["team"] != self_team]
            sh = e[e["event_type"] == "made_shot"]
            return int(pd.to_numeric(sh["shot_type"], errors="coerce").fillna(0).sum()) + int((e["event_type"] == "free_throw_made").sum())
        a, b = _p(self_team), _p(None)
        bad = [f"{self_team} {a} (real {int(self_final)})" if a != int(self_final) else "",
               f"opponent {b} (real {int(other_final)})" if b != int(other_final) else ""]
        bad = [x for x in bad if x]
        if bad:
            print(f"  !! play-by-play points don't match the final score in {label}: " + "; ".join(bad), flush=True)
    except Exception as _e:
        print(f"  (points check skipped for {label}: {type(_e).__name__}: {_e})", flush=True)


# CONFIRMED BUG (fixed 12/14, the Cal Lutheran brief review, item #1): FastScout's play-by-play can leave a player out
# ENTIRELY -- every make, miss, rebound and turnover of his -- while its score column still counts his points. Cade Collins
# (Cal Lutheran #9) is missing from five of their seven games, so their points read 67.4 a game against a real 74.0, and the
# expected score, the four factors, every per-game line, the runs key and "Recent form" were built on the short numbers.
# pbp_fill_missing() puts the missing scoring back, for any team, from two sources:
#   * the score column: every point it counts that no line of the team explains becomes a made shot / free throw at that
#     moment (a line that turns up a few seconds later at the same clock -- FastScout logs some baskets after the score
#     moves -- closes the gap and nothing is added);
#   * Synergy's own events for the game (inputs/_bank/<game id>_lineups.csv, read every run by 46 _syn_opp_possessions):
#     the scorer of each added basket is the Synergy make by that team within PBP_FILL_SYNERGY_SECONDS (25) of it, and a
#     player Synergy has but FastScout never names gets his missed shots and turnovers added too, so his shooting and the
#     team's possessions come out right. A basket nobody can be found for is added with no player (the team total is
#     right; no player gets it).
# Added rows carry reconstructed = "synergy" / "score" and raw_text says so. PBP_FILL_MISSING = False turns it off.
_PBP_PERIODS = {"H1": 1, "H2": 2, "OT": 3, "OT1": 3, "OT2": 4, "OT3": 5, "OT4": 6, "Q1": 1, "Q2": 2, "Q3": 3, "Q4": 4}


def _pbp_sq(x):
    return re.sub(r"[^a-z0-9]", "", str(x or "").lower())


def _pbp_syn_events(gid, self_team):
    """Synergy's events of one game for one team: [(period, clock_s, kind, pts, player)] -- kind make / miss / ft / to."""
    import os as _os
    gid = str(gid or "").strip()
    if not re.fullmatch(r"[0-9a-f]{24}", gid):
        return []
    p_ = _os.path.join(globals().get("INPUT_DIR") or ".", "_bank", f"{gid}_lineups.csv")
    if not _os.path.exists(p_):
        return []
    try:
        ev = pd.read_csv(p_, low_memory=False)
    except Exception:
        return []
    st = _pbp_sq(self_team)
    out = []
    for _, r in ev.iterrows():
        off = _pbp_sq(r.get("offense"))
        if not off or len(off) < 4 or not (off in st or st.startswith(off) or st in off):
            continue
        d = str(r.get("description") or "")
        segs = [s.strip() for s in d.split(">")]
        names = [m.group(1).strip() for s in segs for m in [re.match(r"^\d+\s+(.+)$", s)]
                 if m and not re.fullmatch(r"pts?", m.group(1).strip().lower())]       # ("1 Pts" is an and-one, not a player)
        if not names:
            continue
        per, clk = pd.to_numeric(r.get("period"), errors="coerce"), pd.to_numeric(r.get("clock_s"), errors="coerce")
        if pd.isna(per) or pd.isna(clk):
            continue
        fin = names[-1]
        if re.search(r"Make 3 Pts", d):
            out.append((int(per), float(clk), "make", 3, fin))
        elif re.search(r"Make 2 Pts", d):
            out.append((int(per), float(clk), "make", 2, fin))
        elif re.search(r"Miss 3 Pts", d):
            out.append((int(per), float(clk), "miss", 3, fin))
        elif re.search(r"Miss 2 Pts", d):
            out.append((int(per), float(clk), "miss", 2, fin))
        elif re.search(r"Non Possession > Free Throw", d):
            out.append((int(per), float(clk), "ft", 1, names[0]))
        elif segs and segs[-1] == "Turnover":
            out.append((int(per), float(clk), "to", 0, fin))
    return out


def pbp_fill_missing(events, self_team, label="", gid=None, score_col="uww_score"):
    """Put back the scoring (and a missing player's shots and turnovers) that FastScout's lines leave out. -> events."""
    if events is None or events.empty or not globals().get("PBP_FILL_MISSING", True):
        return events
    try:
        win = float(globals().get("PBP_FILL_SYNERGY_SECONDS", 25))
        ev = events.copy()
        ev["_eo"] = pd.to_numeric(ev["event_order"], errors="coerce")
        ev = ev.sort_values("_eo", kind="stable")
        syn = _pbp_syn_events(gid, self_team)
        used = set()
        mine = ev[ev["team"] == self_team]
        fs_names = {_pbp_sq(n) for n in mine["player"].dropna()}

        # (computed up front) a player Synergy has and FastScout never names: his misses and turnovers too -- only when FastScout and Synergy
        # agree on most of the team's other players (if they don't, the columns are crossed and nothing is added)
        syn_names = {_pbp_sq(s[4]) for s in syn}
        gone = {s[4] for s in syn if _pbp_sq(s[4]) not in fs_names}
        if len(syn_names & fs_names) < max(3, len(syn_names) // 2):
            gone = set()
        def _pts(e):
            if e["event_type"] == "made_shot":
                return int(pd.to_numeric(e.get("shot_type"), errors="coerce") or 0)
            return 1 if e["event_type"] == "free_throw_made" else 0

        def _row(base, kind, pts, player, how):
            txt = {"make": f"{player or 'A player'} Makes {pts}PT", "miss": f"{player or 'A player'} Misses {pts}PT",
                   "ft": f"{player or 'A player'} Makes Free Throw", "to": f"{player or 'A player'} Turnover",
                   "in": f"{player} Subs In", "out": f"{player} Subs Out"}[kind]
            et = {"make": "made_shot", "miss": "missed_shot", "ft": "free_throw_made", "to": "turnover",
                  "in": "sub_in", "out": "sub_out"}[kind]
            d = {c: base.get(c) for c in ("opponent", "game_date", "period", "time_remaining", "time_remaining_seconds",
                                          "uww_score", "opp_score")}
            d.update({"team": self_team, "event_type": et, "player": player, "shot_type": str(pts) if kind in ("make", "miss") else None,
                      "raw_text": f"{txt} (not in FastScout's play-by-play; added from {'Synergy' if how == 'synergy' else 'the score column'})",
                      "reconstructed": how})
            return d

        _fs_scores = [(_PBP_PERIODS.get(str(e.get("period")).upper()), pd.to_numeric(e.get("time_remaining_seconds"), errors="coerce"),
                       _pbp_sq(e.get("player"))) for e in mine.to_dict("records") if e.get("event_type") in ("made_shot", "free_throw_made")]

        def _near(per, clk, kinds, pts=None):
            """The Synergy make / free throw that names a missing basket: a player FastScout never names first; anyone else
            only if FastScout has no basket of his within 10 seconds (else it is his logged one, not the missing one)."""
            best = None
            for k, s in enumerate(syn):
                if k in used or s[0] != per or s[2] not in kinds or (pts is not None and s[3] != pts):
                    continue
                dt = abs(s[1] - clk)
                if dt > win:
                    continue
                if s[4] not in gone and any(p_ == per and pd.notna(c_) and abs(float(c_) - s[1]) <= 10 and n_ == _pbp_sq(s[4])
                                            for p_, c_, n_ in _fs_scores):
                    continue
                key = (s[4] not in gone, dt)
                if best is None or key < best[0]:
                    best = (key, k)
            return best[1] if best else None

        recs = ev.to_dict("records")
        add = []
        counted, n = 0, len(recs)
        i = 0
        while i < n:
            r = recs[i]
            per_s, clk = r.get("period"), r.get("time_remaining_seconds")
            j = i
            while j + 1 < n and recs[j + 1].get("period") == per_s and recs[j + 1].get("time_remaining_seconds") == clk:
                j += 1
            grp = recs[i:j + 1]
            counted += sum(_pts(e) for e in grp if e.get("team") == self_team)
            sc = [e.get(score_col) for e in grp if pd.notna(e.get(score_col))]
            if sc and pd.notna(clk):
                gap = int(sc[-1]) - counted
                if gap > 0:
                    # a basket logged a few seconds after the score moved closes the gap by itself
                    ahead = sum(_pts(e) for e in recs[j + 1: j + 12]
                                if e.get("team") == self_team and e.get("period") == per_s
                                and pd.notna(e.get("time_remaining_seconds"))
                                and abs(float(e["time_remaining_seconds"]) - float(clk)) <= 5)
                    if ahead < gap:
                        need = gap - ahead
                        per = _PBP_PERIODS.get(str(per_s).upper())
                        base = grp[-1]
                        while need > 0:
                            k = None
                            if per is not None:
                                for pts in ((3, 2) if need >= 3 else (2,) if need == 2 else ()):
                                    k = _near(per, float(clk), ("make",), pts)
                                    if k is not None:
                                        break
                                if k is None:                  # (two points at one clock with no basket: his free throws)
                                    k = _near(per, float(clk), ("ft",))
                            if k is not None:
                                used.add(k)
                                s = syn[k]
                                kind = "ft" if s[2] == "ft" else "make"
                                add.append((base["_eo"] + 0.5, _row(base, kind, s[3], s[4], "synergy")))
                                need -= s[3]
                            else:
                                pts = 3 if need == 3 or need >= 5 else 2 if need >= 2 else 1
                                add.append((base["_eo"] + 0.5, _row(base, "ft" if pts == 1 else "make", pts, None, "score")))
                                need -= pts
                        counted += gap - ahead
            i = j + 1
        for k, s in enumerate(syn):
            if k in used or s[4] not in gone or s[2] not in ("miss", "to"):
                continue
            inv = {v: kk for kk, v in _PBP_PERIODS.items() if kk in ("H1", "H2", "OT", "OT2", "OT3", "OT4")}
            per_s = inv.get(s[0])
            cand = ev[(ev["period"].astype(str) == str(per_s)) & (pd.to_numeric(ev["time_remaining_seconds"], errors="coerce") >= s[1])]
            if cand.empty:
                continue
            base = cand.iloc[-1].to_dict()
            add.append((base["_eo"] + 0.25, _row(dict(base, time_remaining_seconds=s[1]), s[2], s[3], s[4], "synergy")))
        # his substitutions: FastScout logs the teammate going out / coming in but not him, so at a moment where the team
        # has one more player going out than coming in (or the other way) the missing line is his. A player who has
        # events in a half that FastScout's own starters already fill (five of them) comes in just before his first one.
        # Without this he counts as a starter of every half he plays in and the five-man units come out with six players.
        def _base_at(per_s, eo):
            return ev[(ev["period"].astype(str) == str(per_s)) & (ev["_eo"] <= eo)].iloc[-1].to_dict()
        adds_by = {}
        for o, d in add:
            if d.get("player"):
                adds_by.setdefault(d["player"], []).append((o, d))
        team_ev = ev[(ev["team"] == self_team) & ev["player"].notna()
                     & ~ev["player"].astype(str).map(lambda p_: bool(_pbp_sq(p_)) and _pbp_sq(p_) in _pbp_sq(self_team))]
        # (a "player" that is the team's own name -- "Cal Lutheran Defensive Rebound" -- is not a player)
        if len(gone) == 1:
            g_ = next(iter(gone))
            for per_s in [p for p in ev["period"].dropna().astype(str).unique()]:
                pe = team_ev[team_ev["period"].astype(str) == per_s].sort_values("_eo")
                mine_p = sorted(o for o, d in adds_by.get(g_, []) if str(d.get("period")) == per_s)
                if pe.empty and not mine_p:
                    continue
                first = pe.groupby("player").first() if len(pe) else pd.DataFrame()
                n_start = int((first["event_type"] != "sub_in").sum()) if len(first) else 0
                on = n_start == 4                     # (FastScout has four starters: the fifth is him)
                subs = pe[pe["event_type"].isin(["sub_in", "sub_out"])]
                for (clk_), grp in subs.groupby("time_remaining_seconds", sort=False):
                    d_ = int((grp["event_type"] == "sub_out").sum()) - int((grp["event_type"] == "sub_in").sum())
                    eo_ = float(grp["_eo"].max())
                    if d_ == 1 and not on:
                        add.append((eo_ + 0.05, _row(_base_at(per_s, eo_), "in", 0, g_, "score")))
                        on = True
                    elif d_ == -1 and on:
                        add.append((eo_ + 0.05, _row(_base_at(per_s, eo_), "out", 0, g_, "score")))
                        on = False
                # still no way in before his first line of the half: bring him in just before it
                ins = sorted(o for o, d in add if d.get("player") == g_ and str(d.get("period")) == per_s
                             and d.get("event_type") == "sub_in")
                if mine_p and n_start >= 5 and not (ins and ins[0] < mine_p[0]):
                    add.append((mine_p[0] - 0.01, _row(_base_at(per_s, mine_p[0]), "in", 0, g_, "score")))
        if not add:
            return events
        extra = pd.DataFrame([dict(d, event_order=o) for o, d in add])
        out = pd.concat([ev.drop(columns=["_eo"]), extra], ignore_index=True)
        out = out.assign(_eo=pd.to_numeric(out["event_order"], errors="coerce")).sort_values("_eo", kind="stable").drop(columns="_eo")
        nm = extra[extra["event_type"].isin(["made_shot", "free_throw_made", "sub_in", "sub_out"])]
        nsub = int(extra["event_type"].isin(["sub_in", "sub_out"]).sum())
        nm, _nm_sub = nm[~nm["event_type"].isin(["sub_in", "sub_out"])], nsub
        npts = int(pd.to_numeric(nm["shot_type"], errors="coerce").fillna(1).sum())
        who = ", ".join(sorted({str(p) for p in extra["player"].dropna()}))
        print(f"  [pbp] {label}: {self_team} -- {npts} point(s), {_nm_sub} substitution(s) and {len(extra) - len(nm) - _nm_sub} "
              f"other line(s) missing from FastScout's "
              f"play-by-play, added back" + (f" (named from Synergy: {who})" if who else " (no Synergy events for this game, so "
              "no scorer named -- the team's total is right)"), flush=True)
        return out.reset_index(drop=True)
    except Exception as _e:
        print(f"  [pbp] {label}: missing points not filled ({type(_e).__name__}: {_e})", flush=True)
        return events


def pbp_synergy_gid(game_date, *teams):
    """Synergy's id for a game, from inputs/_synergy_ids.json (the cache 46 keeps): same date, a word of each team in it."""
    import os as _os
    import json as _json
    try:
        with open(_os.path.join(globals().get("INPUT_DIR") or ".", "_synergy_ids.json"), encoding="utf-8") as fh:
            games = (_json.load(fh) or {}).get("games") or {}
    except Exception:
        return None
    d = str(pd.Timestamp(game_date).date()) if game_date is not None and not pd.isna(game_date) else ""
    words = [[w for w in re.split(r"[^a-z]+", str(t).lower()) if len(w) > 3 and w not in ("university", "college", "state")]
             for t in teams if t]
    for gid, g in games.items():
        if str(g.get("date")) != d:
            continue
        blob = re.sub(r"[^a-z]", "", " ".join(str(g.get(k) or "") for k in ("name", "home", "away", "home_short", "away_short")).lower())
        if words and all(any(w in blob for w in ws) for ws in words if ws):
            return gid
    return None
