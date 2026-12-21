# 85c_plays_like.py -- runs at the END of section 85 (run_section("85c_plays_like") on 85's last line, after 85b); it has
# no notebook cell of its own, so every job that writes the brief rebuilds it.
#
# CONFIRMED CHANGE (requested 12/18: 'I want you to look into the "Plays Like" models that we have built and make them much
# better using all the data we have available'). "Plays like" v2. The v1 model (player_comparison.py, section 32) matched a
# player on his listed position, height, the coaches' note tags and five per-game box numbers -- nothing about HOW he plays,
# because it runs before the play-type, role and Synergy data exist. This one runs late, once every one of those is built,
# and rewrites uww_player_comparisons.csv (same columns the app and the brief already read, plus new ones).
#
# For every player of the upcoming opponent, every player of the other teams on file this season (and, only when nobody
# this season is close, last season's) is compared on six families, each a 0-1 similarity with its own confidence:
#   style      (weight 4)  how his possessions end, by Synergy play type -- ball screens, spot-ups, post-ups, cuts,
#                          transition, isolation, off screens, handoffs, rolls, putbacks -- from every clip on file this
#                          season (Film Tagging and Synergy-only games, uww_synergy_extra); 1 - the total-variation distance
#                          between the two mixes; confidence = the smaller sample / PLAYS_LIKE_FULL_POSS (40)
#   shooting   (weight 2)  share of his shots that are threes and at the rim (Synergy strings), and his 3P% (box, shrunk)
#   production (weight 3)  per 40 minutes: points, rebounds, assists, steals + blocks, turnovers, free throws (season
#                          profiles), each z-scored over the pool and pulled toward average for small minutes
#   size       (weight 2)  height (6 inches apart = 0) and position group (guard / wing / big, from the listed position)
#   role       (weight 1.5) the offensive role (41b) -- same role 1, same family 0.5 -- and the defensive role (55d)
#   notes      (weight 1)  the coaches' scouting-report tags, rarity-weighted (v1's measure)
# score = 100 x the confidence-weighted average over the families both players have; evidence = the share of the total
# weight that was actually measured. A guard is never a big's match. Up to PLAYS_LIKE_TOP (3) matches per player are
# written (match_rank 1, 2, 3); the first is the one shown, and a player we have GUARDED on film (5+ possessions) is
# preferred when he is within PLAYS_LIKE_GUARDED_PREF (4) points of the best, because the line exists to say how that
# went. Every match carries a plain "why" built from its strongest families.
import math as _pl2_math

_PL2_W = {"style": 4.0, "shooting": 2.0, "production": 3.0, "size": 2.0, "role": 1.5, "notes": 1.0}
_PL2_PT = (("p&r ball handler", "ball screens"), ("spot-up", "spot-ups"), ("post-up", "post-ups"), ("cut", "cuts"),
           ("transition", "transition"), ("isolation", "isolation"), ("iso", "isolation"), ("off screen", "off screens"),
           ("hand off", "handoffs"), ("p&r roll man", "rolls"), ("offensive rebound", "putbacks"))
_PL2_ROLE_FAM = {"primary ball handler": "handler", "secondary ball handler": "handler", "stationary shooter": "shooter",
                 "movement shooter": "shooter", "off screen shooter": "shooter", "slasher": "driver",
                 "athletic finisher": "driver", "post scorer": "big", "roll & cut big": "big", "stretch big": "big",
                 "point of attack": "perimeter d", "wing stopper": "perimeter d", "helper": "perimeter d",
                 "anchor big": "big d", "mobile big": "big d", "low activity": "low"}


def _pl2_key(n):
    s = re.sub(r"[^a-z ]", "", str(n or "").lower()).split()
    return " ".join(w for w in s if w not in ("jr", "sr", "ii", "iii", "iv"))


def _pl2_team_words(t):
    return {w for w in re.split(r"[^a-z]+", str(t or "").lower()) if len(w) > 3
            and w not in ("college", "university", "wisconsin", "pioneers")}


def _pl2_same_team(a, b):
    a_, b_ = _pl2_team_words(a), _pl2_team_words(b)
    return bool(a_ & b_) or str(a).strip().lower() == str(b).strip().lower()


def _pl2_pos_group(pos, h):
    """G / W / B from the listed position ("GUARD/WING", "WING/CENT", "G/F", "C") and height; "" when unknown."""
    p = str(pos or "").upper()
    toks = set(re.split(r"[^A-Z]+", p)) - {""}
    g = bool(toks & {"G", "PG", "SG", "GUARD", "CG"})
    w = bool(toks & {"W", "WING", "F", "SF", "FORWARD", "GF"})
    b = bool(toks & {"C", "CENT", "CENTER", "PF", "POST", "FC"})
    if b or ("F" in toks and not g and h and h >= 79):
        return "B"
    if g and not w:
        return "G"
    if w or g:
        return "W"
    if h:
        return "G" if h <= 75 else ("B" if h >= 80 else "W")
    return ""


def _pl2_pt_of(sy):
    p_ = [y.strip() for y in str(sy).split(">")]
    t = (p_[1] if len(p_) > 1 and re.match(r"^\d+\s", p_[0]) else p_[0]).lower()
    return next((lab for k, lab in _PL2_PT if t == k or t.startswith(k)), "")


def _pl2_clips():
    """Every possession on file this season with a Synergy string and a finisher: (team, player, play type, three, rim)."""
    pc = globals().get("play_calls")
    if not isinstance(pc, pd.DataFrame) or pc.empty:
        try:
            pc = pd.read_csv(os.path.join(APP_DATA_DIR, "uww_play_calls.csv"), low_memory=False)
        except Exception:
            pc = pd.DataFrame()
    if pc.empty or "synergy_string" not in pc.columns:
        return pd.DataFrame()
    try:
        if callable(globals().get("uww_synergy_extra")):
            _xs = pd.read_csv(os.path.join(APP_DATA_DIR, "uww_opp_synergy_possessions.csv"))
            _bx = pd.read_csv(os.path.join(APP_DATA_DIR, "uww_opponent_prior_games_box_score.csv"))
            _x = uww_synergy_extra(pc, _xs, _bx, upcoming_opponent_short)
            if len(_x):
                pc = pd.concat([pc, _x], ignore_index=True)
    except Exception:
        pass
    _sfn = globals().get("season_play_calls")
    if callable(_sfn):
        pc = _sfn(pc)
    if "skipped" in pc.columns:
        pc = pc[pc["skipped"].astype(str).str.lower() != "true"]
    pc = pc[pc["synergy_string"].notna() & pc["player"].notna() & pc["offense_team"].notna()]
    sy = pc["synergy_string"].astype(str)
    pc = pc[~sy.str.contains("non possession", case=False, na=False)]
    sy = pc["synergy_string"].astype(str)
    last = sy.map(lambda s_: re.split(r"\s*>\s*(?=\d+ [A-Z][^>]*>)", s_)[-1].lower())
    shot = last.str.contains(r"\bmake \d|\bmiss \d", regex=True, na=False)
    return pd.DataFrame({"team": pc["offense_team"].astype(str).values, "k": pc["player"].map(_pl2_key).values,
                         "pt": sy.map(_pl2_pt_of).values, "shot": shot.values,
                         "three": (shot & last.str.contains("long/3pt|3pt|three", regex=True, na=False)).values,
                         "rim": (shot & last.str.contains(r"\bat rim\b|\bto basket\b|layup|dunk|put back|putback", regex=True, na=False)).values,
                         "pts": pd.to_numeric(pc["points"], errors="coerce").values})


def _pl2_build():
    tgt = str(upcoming_opponent_short)
    prof = globals().get("player_profiles")
    if not isinstance(prof, pd.DataFrame) or prof.empty:
        prof = pd.read_csv(os.path.join(APP_DATA_DIR, "uww_player_profiles.csv"), low_memory=False)
    prof = prof.copy()
    prof["_season"] = ""
    _ls = globals().get("LAST_SEASON_DATA_DIR")
    if _ls and os.path.exists(os.path.join(str(_ls), "uww_player_profiles.csv")):
        try:
            _lp = pd.read_csv(os.path.join(str(_ls), "uww_player_profiles.csv"), low_memory=False)
            _lp["_season"] = str(globals().get("LAST_SEASON") or "last season")
            prof = pd.concat([prof, _lp], ignore_index=True)
        except Exception:
            pass
    prof = prof[prof["name"].notna()]
    prof["_k"] = prof["name"].map(_pl2_key)
    prof = prof.drop_duplicates(["opponent", "_k", "_season"])
    clips = _pl2_clips()
    roles_o = _pl2_read("uww_offensive_roles")
    roles_d = _pl2_read("uww_defensive_roles")
    box = pd.concat([_pl2_read("uww_pbp_box_score"), _pl2_read("uww_opponent_prior_games_box_score")], ignore_index=True)
    if not box.empty and "player" in box.columns:
        box = box.drop_duplicates(["game_date", "team", "player"]) if "game_date" in box.columns else box
        box["_k"] = box["player"].map(_pl2_key)

    def _role(df, col, team, k):
        if df.empty:
            return ""
        r = df[df["player"].map(_pl2_key) == k]
        r = r[[_pl2_same_team(t, team) for t in r["team"]]] if len(r) else r
        return str(r.iloc[0][col]).strip() if len(r) and pd.notna(r.iloc[0][col]) else ""

    # ---- one feature row per player ----
    rows = []
    for _, p in prof.iterrows():
        team, k, ssn = str(p["opponent"]), p["_k"], p["_season"]
        h = pd.to_numeric(p.get("height_inches"), errors="coerce")
        h = None if pd.isna(h) else float(h)
        gp = pd.to_numeric(p.get("games_played"), errors="coerce")
        mn = pd.to_numeric(p.get("MIN"), errors="coerce")
        f = {"team": team, "name": p["name"], "k": k, "season": ssn, "pos": p.get("position"), "h": h,
             "grp": _pl2_pos_group(p.get("position"), h), "orole": (str(p.get("offensive_role") or "") if ssn else "")
             or _role(roles_o, "offensive_role", team, k), "drole": (str(p.get("defensive_role") or "") if ssn else "")
             or _role(roles_d, "defensive_role", team, k), "notes": p.get("notes_tags"), "gp": gp, "mpg": mn}
        # production per 40 (PTS, REB per game; AST / TO / STL / BLK are season totals in the profiles)
        if pd.notna(mn) and mn > 0 and pd.notna(gp) and gp > 0:
            pg = lambda c, tot=False: (pd.to_numeric(p.get(c), errors="coerce") / (gp if tot else 1))  # noqa: E731
            _ft = str(p.get("FTM-A") or "")
            _fta = float(_ft.split("-")[1]) / gp if re.match(r"^\d+-\d+$", _ft) else float("nan")
            for c_, v_ in (("pts40", pg("PTS")), ("reb40", pg("REB")), ("ast40", pg("AST", True)),
                           ("sb40", pg("STL", True) + pg("BLK", True)), ("to40", pg("TO", True)), ("fta40", _fta)):
                f[c_] = float(v_) * 40.0 / float(mn) if pd.notna(v_) else float("nan")
            f["minutes"] = float(mn) * float(gp)
        if "pts40" not in f and not ssn and not box.empty:
            # (no minutes in the profile -- most teams we have played: their profile is built from our games) per 40 from the
            # box scores on file, our games against them and their own games
            bb = box[box["_k"] == k]
            bb = bb[[_pl2_same_team(t_, team) for t_ in bb["team"]]] if len(bb) else bb
            m_ = float(pd.to_numeric(bb.get("MIN"), errors="coerce").fillna(0).sum()) if len(bb) else 0.0
            if m_ >= 10:
                s_ = lambda c: float(pd.to_numeric(bb.get(c), errors="coerce").fillna(0).sum())  # noqa: E731
                for c_, v_ in (("pts40", s_("PTS")), ("reb40", s_("REB")), ("ast40", s_("AST")),
                               ("sb40", s_("STL") + s_("BLK")), ("to40", s_("TO")), ("fta40", s_("FTA"))):
                    f[c_] = v_ * 40.0 / m_
                f["minutes"] = m_
                if not re.match(r"^\d+-\d+$", str(p.get("3PM-A") or "")):
                    f["p3m"], f["p3a"] = s_("FG3M"), s_("FG3A")
        _3 = str(p.get("3PM-A") or "")
        if re.match(r"^\d+-\d+$", _3):
            f["p3m"], f["p3a"] = float(_3.split("-")[0]), float(_3.split("-")[1])
        elif "p3a" not in f:
            f["p3m"], f["p3a"] = float("nan"), 0.0
        # style and shooting from the clips (this season only -- last season's players have none)
        if not ssn and not clips.empty:
            c = clips[(clips["k"] == k)]
            c = c[[_pl2_same_team(t, team) for t in c["team"]]] if len(c) else c
            ptc = c[c["pt"] != ""]["pt"].value_counts()
            f["n_poss"] = int(ptc.sum())
            f["mix"] = (ptc / ptc.sum()).to_dict() if ptc.sum() else {}
            ns = int(c["shot"].sum())
            f["n_shots"] = ns
            f["three_sh"] = float(c["three"].sum()) / ns if ns else float("nan")
            f["rim_sh"] = float(c["rim"].sum()) / ns if ns else float("nan")
        rows.append(f)
    F = pd.DataFrame(rows)
    if F.empty:
        return pd.DataFrame()
    # z-scores for production, shrunk toward the pool average by minutes
    _pc = ["pts40", "reb40", "ast40", "sb40", "to40", "fta40"]
    for c_ in _pc:
        if c_ not in F.columns:
            F[c_] = float("nan")
        v = pd.to_numeric(F[c_], errors="coerce")
        mu, sd = v.mean(), v.std()
        w = (pd.to_numeric(F.get("minutes"), errors="coerce").fillna(0) / (pd.to_numeric(F.get("minutes"), errors="coerce").fillna(0)
                                                                           + float(globals().get("PLAYS_LIKE_SHRINK_MIN", 60))))
        F["z_" + c_] = ((v - mu) / sd * w) if sd and sd == sd else 0.0
    # rarity weights for the notes tags (v1's measure)
    _tag = lambda x: (set(x) if isinstance(x, (set, list, tuple)) else  # noqa: E731
                      {t.strip(" '\"") for t in re.sub(r"[\[\]{}]|^set\(\)$", "", str(x).strip()).split(",")
                       if t.strip(" '\"") and str(x) != "nan"})
    F["tags"] = F["notes"].map(_tag)
    _cnt = {}
    for s_ in F["tags"]:
        for t_ in s_:
            _cnt[t_] = _cnt.get(t_, 0) + 1
    _imp = {t_: _pl2_math.log((len(F) + 1) / (n_ + 1)) + 1 for t_, n_ in _cnt.items()}
    return F.assign(_imp=[_imp] * len(F))


def _pl2_read(n):
    try:
        return pd.read_csv(os.path.join(APP_DATA_DIR, f"{n}.csv"), low_memory=False)
    except Exception:
        return pd.DataFrame()


def _pl2_pair(a, b):
    """{family: (similarity 0-1, confidence 0-1, why-text)} for one pair."""
    out = {}
    # a DataFrame row turns a missing value into NaN, which is truthy and poisons every "or 0" below
    _cl = lambda r: {k: (None if (isinstance(v, float) and v != v) else v) for k, v in dict(r).items()}  # noqa: E731
    a, b = _cl(a), _cl(b)
    if not isinstance(a.get("mix"), dict) or not isinstance(b.get("mix"), dict):
        a["mix"] = a["mix"] if isinstance(a.get("mix"), dict) else {}
        b["mix"] = b["mix"] if isinstance(b.get("mix"), dict) else {}
    full = float(globals().get("PLAYS_LIKE_FULL_POSS", 40))
    _sur = str(b.get("name") or "").split()[-1] if str(b.get("name") or "").split() else "his"
    na, nb = a.get("n_poss") or 0, b.get("n_poss") or 0
    if na >= 5 and nb >= 5 and a.get("mix") and b.get("mix"):
        keys = set(a["mix"]) | set(b["mix"])
        tv = 0.5 * sum(abs(a["mix"].get(k, 0) - b["mix"].get(k, 0)) for k in keys)
        top = max(keys, key=lambda k: min(a["mix"].get(k, 0), b["mix"].get(k, 0)))
        why = f"both {top}: {100 * a['mix'].get(top, 0):.0f}% of his possessions, {100 * b['mix'].get(top, 0):.0f}% of {_sur}'s"
        out["style"] = (1 - tv, min(1.0, min(na, nb) / full), why)
    sa, sb = a.get("n_shots") or 0, b.get("n_shots") or 0
    if sa >= 5 and sb >= 5:
        d3 = abs((a.get("three_sh") or 0) - (b.get("three_sh") or 0))
        dr = abs((a.get("rim_sh") or 0) - (b.get("rim_sh") or 0))
        sim = 1 - (d3 + dr) / 1.0
        p3a, p3b = a.get("p3a") or 0, b.get("p3a") or 0
        if p3a >= 10 and p3b >= 10 and a.get("p3m") is not None and b.get("p3m") is not None:
            _sh = lambda m, n: (m + 0.33 * 20) / (n + 20)  # noqa: E731
            sim = 0.75 * sim + 0.25 * (1 - min(1.0, abs(_sh(a["p3m"], p3a) - _sh(b["p3m"], p3b)) / 0.10))
        why = (f"threes are {100 * (a.get('three_sh') or 0):.0f}% of his shots, {100 * (b.get('three_sh') or 0):.0f}% of {_sur}'s")
        out["shooting"] = (max(0.0, sim), min(1.0, min(sa, sb) / 25.0), why)
    zc = [c for c in ("pts40", "reb40", "ast40", "sb40", "to40", "fta40")
          if a.get("z_" + c) is not None and b.get("z_" + c) is not None and a.get(c) is not None and b.get(c) is not None]
    _mn_min = float(globals().get("PLAYS_LIKE_MIN_MINUTES", 40))
    if len(zc) >= 4 and min(a.get("minutes") or 0, b.get("minutes") or 0) >= _mn_min:   # (12/19) "44 rebounds per 40" off 4 minutes
        d = sum(abs(a["z_" + c] - b["z_" + c]) for c in zc) / len(zc)
        mins = min(a.get("minutes") or 0, b.get("minutes") or 0)
        out["production"] = (max(0.0, 1 - d / 1.5), min(1.0, mins / 150.0),
                             f"{a['pts40']:.0f} points and {a['reb40']:.0f} rebounds per 40 minutes, {_sur} {b['pts40']:.0f} and {b['reb40']:.0f}")
    if a.get("h") and b.get("h"):
        hd = abs(a["h"] - b["h"])
        sim = max(0.0, 1 - hd / 6.0) * (1.0 if a["grp"] == b["grp"] else 0.6)
        out["size"] = (sim, 1.0, "the same height" if hd == 0 else f"within {int(hd)} in. in height")
    elif a.get("grp") and b.get("grp"):
        out["size"] = (1.0 if a["grp"] == b["grp"] else 0.4, 0.5, "the same position" if a["grp"] == b["grp"] else "")
    ra, rb = str(a.get("orole") or "").lower(), str(b.get("orole") or "").lower()
    if ra and rb:
        s_ = 1.0 if ra == rb else (0.5 if _PL2_ROLE_FAM.get(ra) and _PL2_ROLE_FAM.get(ra) == _PL2_ROLE_FAM.get(rb) else 0.0)
        da, db = str(a.get("drole") or "").lower(), str(b.get("drole") or "").lower()
        if da and db:
            s_ = 0.75 * s_ + 0.25 * (1.0 if da == db else (0.5 if _PL2_ROLE_FAM.get(da) == _PL2_ROLE_FAM.get(db) else 0.0))
        out["role"] = (s_, 1.0, f"both {ra}s" if ra == rb else f"{ra} / {rb}")
    if a.get("tags") and b.get("tags"):
        imp = a["_imp"]
        sh = a["tags"] & b["tags"]
        un = a["tags"] | b["tags"]
        s_ = sum(imp.get(t, 1) for t in sh) / sum(imp.get(t, 1) for t in un) if un else 0.0
        out["notes"] = (s_, 1.0, "the coaches' report: " + ", ".join(sorted(t.replace("_", " ") for t in sh)) if sh else "")
    return out


def _pl2_guarded(name, team):
    """(possessions, PPP) of OUR defensive possessions on film where he was the credited offensive player."""
    pc = globals().get("play_calls")
    if not isinstance(pc, pd.DataFrame) or pc.empty or not {"side", "possession_side", "player", "points"} <= set(pc.columns):
        return 0, None
    _sfn = globals().get("season_play_calls")
    d = pc[(pc["side"].astype(str) == "UWW") & (pc["possession_side"].astype(str) == "Defense")
           & (pc["player"].map(_pl2_key) == _pl2_key(name))]
    d = _sfn(d) if callable(_sfn) and len(d) else d
    if "skipped" in d.columns:
        d = d[d["skipped"].astype(str).str.lower() != "true"]
    if "offense_team" in d.columns and len(d):
        d = d[[_pl2_same_team(t, team) for t in d["offense_team"]]]
    if "result" in d.columns and len(d):
        d = d[~d["result"].astype(str).str.contains("non possession|non shooting foul|run offense|out of bounds", case=False, regex=True, na=False)]
    if len(d) == 0:
        return 0, None
    return len(d), float(pd.to_numeric(d["points"], errors="coerce").fillna(0).mean())


def plays_like():
    F = _pl2_build()
    tgt = str(upcoming_opponent_short)
    if F.empty:
        return pd.DataFrame()
    T = F[(F["season"] == "") & F["team"].map(lambda t: _pl2_same_team(t, tgt))]
    C = F[~((F["season"] == "") & F["team"].map(lambda t: _pl2_same_team(t, tgt)))]
    # (12/19, the Coe run: deep-bench men matched on "0 points and 0 rebounds per 40") a player needs something to compare:
    # PLAYS_LIKE_MIN_MINUTES (40) minutes or 5 possessions on film
    _enough = lambda r: (float(r.get("minutes") or 0) >= float(globals().get("PLAYS_LIKE_MIN_MINUTES", 40))  # noqa: E731
                         or float(r.get("n_poss") or 0) >= 5)
    if "minutes" not in F.columns:
        F["minutes"] = float("nan")
    T = T[[_enough({k: (None if (isinstance(v, float) and v != v) else v) for k, v in r.items()}) for _, r in T.iterrows()]]
    C = C[[_enough({k: (None if (isinstance(v, float) and v != v) else v) for k, v in r.items()}) or r["season"] != "" for _, r in C.iterrows()]]
    rows = []
    top_n = int(globals().get("PLAYS_LIKE_TOP", 3))
    tot_w = sum(_PL2_W.values())
    for _, a in T.iterrows():
        cand = []
        for _, b in C.iterrows():
            if a["grp"] and b["grp"] and {a["grp"], b["grp"]} == {"G", "B"}:
                continue                                         # a guard is never a big's match
            fam = _pl2_pair(a, b)
            if not fam:
                continue
            wsum = sum(_PL2_W[k] * c for k, (s, c, _w) in fam.items())
            if wsum <= 0:
                continue
            score = 100.0 * sum(_PL2_W[k] * c * s for k, (s, c, _w) in fam.items()) / wsum
            evid = wsum / tot_w
            if "style" not in fam and "production" not in fam:
                continue                                         # size and tags alone are not a match
            # a measured style that is clearly different rules a match out, whatever the size and role say (Florescu, 60% post-
            # ups, was "like" a big with a tenth of his play in the post) -- once both samples are real
            if "style" in fam and fam["style"][0] < 0.35 and fam["style"][1] >= 0.5:
                continue
            # a score resting on little evidence is pulled toward 50 -- the same idea as the keys' shrinkage
            score = 50 + (score - 50) * min(1.0, evid / float(globals().get("PLAYS_LIKE_FULL_EVIDENCE", 0.6)))
            cand.append((score, evid, b, fam))
        if not cand:
            continue
        cand.sort(key=lambda z: (-z[0], -z[1]))
        this = [z for z in cand if z[2]["season"] == ""]
        pool = this if this and this[0][0] >= float(globals().get("PLAYS_LIKE_MIN_SCORE", 60)) else cand
        picks = pool[:top_n]
        # prefer a man we have guarded on film, when he is close to the best
        _pref = float(globals().get("PLAYS_LIKE_GUARDED_PREF", 4))
        _g = [(z, _pl2_guarded(z[2]["name"], z[2]["team"])) for z in pool[:8]]
        _gb = next((z for z, (n_, _p) in _g if n_ >= 5 and z[0] >= picks[0][0] - _pref
                    and ("style" not in z[3] or z[3]["style"][0] >= 0.5)), None)
        if _gb is not None and _gb is not picks[0]:
            picks = [_gb] + [z for z in picks if z is not _gb][:top_n - 1]
        for rk, (score, evid, b, fam) in enumerate(picks, 1):
            n_g, ppp_g = _pl2_guarded(b["name"], b["team"])
            strong = sorted(((k, s, c, w) for k, (s, c, w) in fam.items() if w and s >= 0.6),
                            key=lambda z: -_PL2_W[z[0]] * z[1] * z[2])
            why = "; ".join(w for _k, _s, _c, w in strong[:3])
            rows.append({
                "target_player": a["name"], "target_position": a["pos"], "target_role": a["orole"],
                "target_opponent": tgt, "target_game_date": None,
                "compared_opponent": b["team"], "compared_game_date": None, "compared_season": b["season"],
                "compared_player": b["name"], "compared_position": b["pos"], "compared_role": b["orole"],
                "similarity_score": round(score, 1), "match_rank": rk, "why": why,
                "shared_notes_tags": (fam.get("notes", (0, 0, ""))[2].replace("the coaches' report: ", "")),
                "shared_keys_tags": "",
                "height_diff_in": (abs(a["h"] - b["h"]) if a["h"] and b["h"] else None),
                "stat_similarity": round(fam["production"][0], 3) if "production" in fam else None,
                "style_similarity": round(fam["style"][0], 3) if "style" in fam else None,
                "shooting_similarity": round(fam["shooting"][0], 3) if "shooting" in fam else None,
                "size_similarity": round(fam["size"][0], 3) if "size" in fam else None,
                "role_similarity": round(fam["role"][0], 3) if "role" in fam else None,
                "notes_similarity": round(fam["notes"][0], 3) if "notes" in fam else None,
                "evidence_coverage": round(evid, 3),
                "comparison_method": "compared on " + ", ".join(k for k in _PL2_W if k in fam),
                "target_has_scouting_report": bool(a.get("tags")),
                "we_guarded_poss": n_g, "we_allowed_ppp": None if ppp_g is None else round(ppp_g, 2),
                "target_PTS": None if pd.isna(a.get("pts40", float("nan"))) else round(a["pts40"], 1),
                "compared_PTS": None if pd.isna(b.get("pts40", float("nan"))) else round(b["pts40"], 1),
            })
    return pd.DataFrame(rows)


if globals().get("PLAYS_LIKE_V2", True):
    try:
        _pl2 = plays_like()
        if len(_pl2):
            # the app reads one row per player from uww_player_comparisons (the last row wins in one of its views), so that
            # file keeps the shown match only; every match goes to uww_player_comparisons_top for the brief's "Also like"
            _pl2[_pl2["match_rank"] == 1].to_csv(os.path.join(APP_DATA_DIR, "uww_player_comparisons.csv"), index=False)
            _pl2.to_csv(os.path.join(APP_DATA_DIR, "uww_player_comparisons_top.csv"), index=False)
            globals()["best_matches"] = _pl2[_pl2["match_rank"] == 1].reset_index(drop=True)
            _b1 = _pl2[_pl2["match_rank"] == 1]
            print(f"Plays like (v2): {len(_b1)} {upcoming_opponent_short} player(s) matched, {len(_pl2)} match(es) written; "
                  f"{int((_b1['we_guarded_poss'] >= 5).sum())} lead with a player we have guarded on film")
            for _, _r in _b1.iterrows():
                print(f"  {_r['target_player']}: {_r['compared_player']} ({_r['compared_opponent']}"
                      + (f", {_r['compared_season']}" if _r['compared_season'] else "") + f") {_r['similarity_score']:.0f} -- {_r['why']}")
        else:
            print("Plays like (v2): nothing to compare -- the v1 comparisons are kept")
    except Exception as _pl2e:
        print(f"  !! Plays like (v2) did not run ({type(_pl2e).__name__}: {_pl2e}) -- the v1 comparisons are kept", flush=True)
