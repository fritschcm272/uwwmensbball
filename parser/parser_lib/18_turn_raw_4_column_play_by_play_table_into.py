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
