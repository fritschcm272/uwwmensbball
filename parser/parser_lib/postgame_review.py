# postgame_review.py -- "compare the latest scouting report for each team and how we actually did against them"
# CONFIRMED CHANGE (requested 12/13: "I would like you to create another notebook that allows you to compare the latest
# scouting report for each team and how we actually did against them."). Run from parser/postgame_review.ipynb.
#
# For every team we have PLAYED this season that has a brief in <data>/scouting_briefs (scouting_brief_<team>.html, the
# latest one -- not the dated / no-seniors copies), it reads what the brief said BEFORE the game and lines it up with what
# happened in the game:
#   * the result against the brief's "Expected here" score (newer briefs only)
#   * the four factors the brief expected ("Us here" / "Them here") against the game's own
#   * the season averages strip (per game, before the matchup) against the game's numbers, both teams
#   * every printed Key to Victory: what it asked for, the number in this game that measures it, the baseline the brief
#     had, and a verdict (Done / Missed / Even / Not measurable). Keys are measured by what they are ABOUT (turnovers,
#     rebounding, free throws, threes, transition, inside scoring, tempo, a player, a lineup, a play call) and which end
#     they are on -- nothing is hard-coded to a team or a key.
#   * their projected starters against who started, and the players the brief had as their scorers against who scored
# Everything comes from files already in <data>: the briefs, uww_schedule, uww_pbp_box_score, uww_lineup_stints and
# uww_play_calls. Nothing in data/ is changed; Film Tagging is not touched. Output: one HTML report + two CSVs in OUT_DIR.
import os
import re
import html as _html
import pandas as pd

_POSS_FT = 0.475            # (the parser's possession coefficient -- Ken Pomeroy's college 0.475, as in the brief)


# ---------------------------------------------------------------------------------------------------------- helpers
def _tx(x):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", str(x)))).strip()


def _slug(team):
    return re.sub(r"[^A-Za-z0-9]+", "_", str(team)).strip("_")


def _sq(x):
    return re.sub(r"[^a-z0-9]", "", str(x).lower())


def _sur(name):
    p = [w for w in re.split(r"\s+", str(name).strip()) if w and w.lower().strip(".,") not in ("jr", "sr", "ii", "iii", "iv")]
    return p[-1] if p else str(name)


def _f(x):
    try:
        v = float(str(x).replace("%", "").replace("−", "-"))
        return v if v == v else None
    except Exception:
        return None


def _pct(a, b):
    return 100.0 * a / b if b else None


# ---------------------------------------------------------------------------------------------- reading the brief
def read_brief(path):
    """What the brief said before the game -- {generated, expected, ff, avgs, keys, players}."""
    s = open(path, encoding="utf-8").read()
    out = {"path": path, "short": None, "generated": None, "expected": None, "ff": {}, "avgs": {}, "keys": [], "players": {}, "starters": []}
    m = re.search(r"Generated (\w+ \d{1,2}, \d{4})(?: at (\d{1,2}:\d\d [AP]M))?", s)
    if m:
        out["generated"] = pd.to_datetime(f"{m.group(1)} {m.group(2) or ''}".strip(), errors="coerce")
    t = _tx(s)
    m = re.search(r"Expected here:?\s*UW-Whitewater (\d+)\s*(?:,|—|-|v)\s*.{2,45}? (\d+)\b", t)
    if m:
        out["expected"] = (int(m.group(1)), int(m.group(2)))
    # four factors the brief expected for this matchup (Us here / Them here)
    tb = re.search(r'<table class="wm-ff">(.*?)</table>', s, re.S)
    if tb:
        for r in re.findall(r"<tr[^>]*>(.*?)</tr>", tb.group(1), re.S)[1:]:
            c = [_tx(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
            if len(c) >= 5:
                k = ("efg" if "eFG" in c[0] else "orb" if "ORB" in c[0] else "tov" if "TOV" in c[0]
                     else "ftr" if "ree" in c[0] else None)
                if k:
                    out["ff"][k] = {"us": _f(c[1]), "them": _f(c[2]), "net": _f(c[-2] if len(c) >= 6 else c[-1]),
                                    "label": c[0]}
    # the season-averages strip: the first two values in each column are UWW and the opponent, this season
    hs = re.search(r'<div class="hstat">(.*?)<p class="mini">', s, re.S)
    if hs:
        _kc = re.search(r'<div class="hs-col hs-key">(.*?)</div></div>', hs.group(1), re.S)
        if _kc:
            _nm = [_tx(v) for v in re.findall(r'<div class="hs-v[^"]*">(.*?)</div>', _kc.group(1) + "</div>", re.S)]
            if len(_nm) >= 2 and _nm[1]:
                out["short"] = re.sub(r"\((\w+)\)", lambda m: "(" + m.group(1).upper() + ")", _nm[1].title())
        for col in re.findall(r'<div class="hs-col">(.*?)</div></div>', hs.group(1) + "</div>", re.S):
            col += "</div>"
            lab = re.search(r'<div class="hs-l">(.*?)</div>', col, re.S)
            vals = [_f(_tx(v)) for v in re.findall(r'<div class="hs-v[^"]*">(.*?)</div>', col, re.S)]
            if lab and len(vals) >= 2:
                out["avgs"][_tx(lab.group(1))] = (vals[0], vals[1])
    out["keys"] = _brief_keys(s)
    # player per-game lines ("4 GP 30.0 MIN 17.2 PTS 4.0 REB 2.2 AST 45.0 FG% 33.3 3P%") -- the name is matched later
    out["_text"] = t
    sf = re.findall(r'<div class="sf-n[^"]*"[^>]*>(.*?)</div>', s, re.S)
    out["starters"] = [_tx(x) for x in sf]
    return out


def _brief_keys(s):
    """The Keys to Victory as printed: [{group, headline, text}] -- the cards (11/18 on) or the older numbered sentences."""
    keys = []
    i = s.find('<div class="lcards ktv-cards">')
    if i >= 0:
        j = s.find('<details class="rosdet"><summary><span class="rd-open">All ', i)
        k2 = s.find('<div class="sect', i)
        end = min([x for x in (j, k2) if x > 0] or [i + 60000])
        for card in re.split(r'<div class="lc"', s[i:end])[1:]:
            card = re.split(r'<div class="ktv-unk"|<div class="ktv-staff"', card)[0]
            t = re.search(r'<div class="lc-t">(.*?)</div>', card, re.S)
            grp = _tx(t.group(1)) if t else ""
            grp = grp if re.match(r"(offense|defense|intangibles|personnel)", grp, re.I) else ""
            parts = re.split(r'<div class="lc-n"[^>]*>', card)[1:]
            for p in parts:
                hd = re.match(r"(.*?)</div>", p, re.S)
                head = _tx(hd.group(1)) if hd else _tx(p)[:120]
                bl_ = [_tx(re.sub(r'<span class="pc-flag[^"]*"[^>]*>.*?</span>', "", x, flags=re.S))
                       for x in re.findall(r"<li>(.*?)</li>", p, re.S)]
                bl_ = [x for x in bl_ if x]
                body = " ".join(bl_) or _tx(p[hd.end():] if hd else "")
                keys.append({"group": grp.split(",")[0].split()[0].title() if grp else "", "headline": head, "text": body,
                             "bullets": bl_ or ([body] if body else [])})
    if not keys:
        for m in re.finditer(r'<div class="ktv-sentence">(.*?)(?=<div class="ktv-sentence">|<div class="sect|</section)', s, re.S):
            t = _tx(m.group(1))
            t = re.sub(r"^\d+\.\s*", "", t)
            t = re.sub(r"\s+\d{2,3}\s+(Data-Driven|Lineup Scouting|Keys to Victory|Game Plan|Player Tendencies|Staff).*$", "", t)
            head, _, rest = t.partition(" — ")
            keys.append({"group": "", "headline": head.strip().rstrip("."), "text": rest.strip(),
                         "bullets": [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z])", rest.strip()) if x.strip()]})
    return keys


def player_lines(text, names):
    """{player: his per-game line in the brief} -- every "N GP x MIN y PTS ... z FG% w 3P%" is given to the nearest player
    name before it (the stats after PTS vary by brief version: REB, AST, STL, BLK, FG%, 3P%, FT% in any mix)."""
    out = {}
    for g in re.finditer(r"(\d+) GP ([\d.]+) MIN ([\d.]+) PTS((?: (?:[\d.]+|--) (?:REB|AST|STL|BLK|TO|FG%|3P%|FT%))*)", text):
        seg = text[max(0, g.start() - 160): g.start()]
        best, pos = None, -1
        for n in names:
            i = seg.rfind(n)
            if i > pos:
                best, pos = n, i
        if best and best not in out:
            rest = dict((lab, _f(v)) for v, lab in re.findall(r"([\d.]+|--) (REB|AST|STL|BLK|TO|FG%|3P%|FT%)", g.group(4)))
            out[best] = {"gp": int(g.group(1)), "min": _f(g.group(2)), "pts": _f(g.group(3)), "reb": rest.get("REB"),
                         "ast": rest.get("AST"), "fg": rest.get("FG%"), "fg3": rest.get("3P%"), "ft": rest.get("FT%")}
    return out


# ---------------------------------------------------------------------------------------------- the game itself
def _team_line(b):
    s = {c: float(pd.to_numeric(b[c], errors="coerce").fillna(0).sum()) for c in
         ("PTS", "FGM", "FGA", "FG3M", "FG3A", "FTM", "FTA", "OREB", "DREB", "AST", "STL", "BLK", "TO", "PF", "REB")}
    return s


def game_numbers(us, them):
    """Both teams' box-score numbers and four factors for one game."""
    out = {}
    for side, a, o in (("us", us, them), ("them", them, us)):
        poss = a["FGA"] - a["OREB"] + a["TO"] + _POSS_FT * a["FTA"]
        out[side] = dict(a, poss=poss,
                         efg=_pct(a["FGM"] + 0.5 * a["FG3M"], a["FGA"]),
                         tov=_pct(a["TO"], poss), orb=_pct(a["OREB"], a["OREB"] + o["DREB"]),
                         ftr=_pct(a["FTA"], a["FGA"]), fg=_pct(a["FGM"], a["FGA"]), fg3=_pct(a["FG3M"], a["FG3A"]),
                         fg2=_pct(a["FGM"] - a["FG3M"], a["FGA"] - a["FG3A"]), ft=_pct(a["FTM"], a["FTA"]))
    pace = (out["us"]["poss"] + out["them"]["poss"]) / 2
    out["pace"] = pace
    for side in ("us", "them"):
        out[side]["ppp"] = out[side]["PTS"] / pace if pace else None
    return out


# ---------------------------------------------------------------------------------------------- measuring the keys
_THEM_WORDS = r"\b(they|their|them|theirs|take away|stop|contain|contest|close ?out|box[- ]?out|deny|limit|keep them|" \
              r"force|pressure|don'?t foul|without fouling|guard|defend|defense|defensive|run them|sprint back|get back|wall up)\b"
_US_WORDS = r"\b(we|our|us|take care|get to the line|attack|feature|call|go to|crash|push|run our|share the ball|" \
            r"shoot|ball movement|paint touches|get a shot)\b"


def _side_of(key, opp_names):
    """'us' (our offense) or 'them' (our defense) for this key."""
    g = key["group"].lower()
    h = key["headline"].lower()
    if g.startswith("offense"):
        return "us"
    if g.startswith("defense"):
        return "them"
    th, us = len(re.findall(_THEM_WORDS, h)), len(re.findall(_US_WORDS, h))
    if th != us:
        return "them" if th > us else "us"
    return "them" if re.search(_THEM_WORDS, key["text"].lower()) and not re.search(_US_WORDS, key["text"].lower()) else "us"


def _verdict(actual, base, higher_good, tol):
    if actual is None or base is None:
        return "Not measurable"
    d = actual - base
    if abs(d) <= tol:
        return "Even"
    return "Done" if (d > 0) == higher_good else "Missed"


def _names_in(text, names):
    t = " " + re.sub(r"[^A-Za-z' -]", " ", str(text)) + " "
    out = []
    for n in names:
        sn = _sur(n)
        if len(sn) >= 3 and re.search(r"[\s]" + re.escape(sn) + r"[\s']", t):
            out.append(n)
    return out


def measure_key(key, ctx):
    """[{measure, actual, baseline, verdict, note}] for one key (an empty list = nothing to measure it with).
    The HEADLINE decides what a key is about; its bullets are only read when the headline names nothing measurable
    (bullets carry evidence about other things -- a zone key's bullets talk about threes)."""
    h = key["headline"]
    hl = h.lower()
    g, br = ctx["game"], ctx["brief"]
    side = _side_of(key, ctx["opp_players"])
    avg = br["avgs"]
    osn = ctx["opp_short"]
    res = []

    def add(measure, actual, base, higher_good, tol, fmt="{:.1f}", note="", n=None, nmin=0):
        v = _verdict(actual, base, higher_good, tol)
        if n is not None and n < nmin and v != "Not measurable":
            v, note = "Too few to judge", (note + "; " if note else "") + f"only {n}"
        res.append({"measure": measure, "actual": actual, "baseline": base, "verdict": v, "fmt": fmt, "note": note})

    def av(label, who):
        v = avg.get(label)
        return v[0 if who == "us" else 1] if v else None

    def nm(who):
        return "Our" if who == "us" else osn

    # 1. a lineup or combo ("Counter with A, B, C, D, E", "Feature the A, B, C combo", "Attack X's A, B, C combo")
    if re.search(r"\b(counter with|combo|lineup|unit|trio)\b", hl):
        named = [w for w in re.findall(r"[A-Z][A-Za-z'\-]+", re.split(r"\bwith\b|'s\b|\bthe\b", h)[-1])
                 if w.lower() not in ("combo", "lineup", "unit", "trio", "and")]
        _sur_of = lambda L: {_sur(n): n for n in L}                                   # noqa: E731
        ru, rt = _sur_of(ctx["us_roster"]), _sur_of(ctx["opp_roster"])
        ours = not re.search(r"\battack\b.*'s\b|\btheir\b", h) and sum(w in ru for w in named) >= sum(w in rt for w in named)
        col = "uww_lineup" if ours else "opp_lineup"
        bx = {_sur(n) for n in (ctx["box_us"] if ours else ctx["box_them"])}
        names = named
        absent = [w for w in named if w not in bx]
        if len(names) >= 2 and not ctx["stints"].empty:
            st = ctx["stints"]
            on = st[st[col].astype(str).apply(lambda L: all(n in L for n in names))] if not absent else st.iloc[0:0]
            mins = float(pd.to_numeric(on["stint_minutes"], errors="coerce").sum())
            pm = float(pd.to_numeric(on["uww_margin_change"], errors="coerce").sum())
            note = (f"{', '.join(absent)} did not play" if absent else
                    "never on the floor together" if mins < 0.05 else f"{mins:.1f} minutes together; our +/- while they were on")
            v = "Not measurable" if absent or mins < 0.05 else ("Too few to judge" if mins < 3 else _verdict(pm, 0.0, True, 0.5))
            res.append({"measure": f"{'Our' if ours else 'Their'} group on the floor ({len(names)} named)",
                        "actual": pm if not absent and mins >= 0.05 else None, "baseline": 0.0, "verdict": v,
                        "fmt": "{:+.0f}", "note": note})
            return res
    # 2. a player named in the headline
    _them_n = _names_in(h, ctx["opp_roster"])
    _us_n = _names_in(h, ctx["us_roster"])
    for n in _them_n[:2]:
        ln, pa = ctx["box_them"].get(n), ctx["lines"].get(n)
        if ln is None:
            res.append({"measure": n, "actual": None, "baseline": None, "verdict": "Not measurable", "fmt": "{}",
                        "note": "did not play"})
        elif re.search(r"box[- ]?out|glass|rebound|board", hl):
            add(f"{n}: rebounds ({int(ln['OREB'])} offensive)", ln["REB"], pa and pa["reb"], False, 0.5, "{:.0f}")
        elif re.search(r"\blate\b", hl) and re.search(r"\bfoul\b", hl) and not re.search(r"don'?t foul", hl):
            # (a late-game foul key: we foul him because he misses free throws -- did he?)
            add(f"{n}: FT% ({int(ln['FTM'])}-{int(ln['FTA'])})", _pct(ln["FTM"], ln["FTA"]), pa and pa.get("ft"), False, 5.0,
                "{:.0f}", "baseline = his FT% in the brief", n=int(ln["FTA"]), nmin=1)
        elif re.search(r"\bfoul (him|them)\b|\battack\b|\bgo at\b|\bhunt\b", hl) and not re.search(r"don'?t foul", hl):
            add(f"{n}: fouls", ln["PF"], 3.0, True, 0.5, "{:.0f}", "an attack-him key: 3+ fouls on him counts as done")
        elif re.search(r"three|3-point|\b3s\b|close ?out|shooter", hl):
            add(f"{n}: 3P% ({int(ln['FG3M'])}-{int(ln['FG3A'])})", _pct(ln["FG3M"], ln["FG3A"]), pa and pa["fg3"], False, 5.0,
                "{:.0f}", "baseline = his 3P% in the brief", n=int(ln["FG3A"]), nmin=1)
        else:
            add(f"{n}: points ({int(ln['FGM'])}-{int(ln['FGA'])} FG, {int(ln['FG3M'])}-{int(ln['FG3A'])} 3P)", ln["PTS"],
                pa and pa["pts"], False, 1.0, "{:.0f}", "baseline = his points a game in the brief" if pa else
                "no per-game line in the brief")
    for n in _us_n[:2]:
        ln, pa = ctx["box_us"].get(n), ctx["us_avg"].get(n)
        if ln is None:
            res.append({"measure": n, "actual": None, "baseline": None, "verdict": "Not measurable", "fmt": "{}",
                        "note": "did not play"})
        else:
            add(f"{n}: points ({int(ln['FGM'])}-{int(ln['FGA'])} FG)", ln["PTS"], pa and pa["pts"], True, 1.0, "{:.0f}",
                "baseline = his points a game before this one")
    if res:
        return res
    # 3. a play call or a look after a colon ("Take away their go-to set: Motion", "Attack their weakest look: Drive ...")
    topic_text = hl
    m = re.search(r"(?:sets?|play calls?|look|play):\s*(.+)$", h, re.I)
    if m:
        calls = [c.strip() for c in re.split(r",| and ", m.group(1)) if c.strip()]
        f = ctx["film"]
        who_team = ctx["us_team"] if side == "us" else ctx["opp_team"]
        # "Attack their weakest look" is a look of THEIR DEFENSE that we attack: our possessions
        if re.search(r"attack their|weakest look", hl):
            who_team, side = ctx["us_team"], "us"
        f = f[f["offense_team"].astype(str) == who_team] if not f.empty else f
        cols = [c for c in ("play_call", "play_set", "play_series", "play_situation", "primary_action") if c in f.columns]
        found = False
        for c in calls[:2]:
            hit = f[f[cols].astype(str).apply(lambda r_: any(_sq(v) == _sq(c) for v in r_), axis=1)] if len(f) and cols else f
            if len(hit):
                found = True
                pts = pd.to_numeric(hit["points"], errors="coerce")
                add(f"{c}: PPP when run ({len(hit)} time{'s' if len(hit) != 1 else ''})", float(pts.mean()),
                    ctx["team_ppp"][side], side == "us", 0.05, "{:.2f}",
                    "baseline = the team's PPP in the whole game", n=len(hit), nmin=3)
        if found:
            return res
        topic_text = m.group(1).lower()       # not a tagged call: measure what the look is about (drives, catch-and-shoot)
        if not _topics(topic_text):
            tagged = int((f["decode_quality"].astype(str) != "Untagged").sum()) if len(f) and "decode_quality" in f.columns else 0
            res.append({"measure": ", ".join(calls[:2]), "actual": None, "baseline": None, "verdict": "Not measurable",
                        "fmt": "{}", "note": (f"not seen on the {tagged} tagged possessions of this game" if tagged else
                                              "this game's possessions aren't tagged")})
            return res
    tops = _topics(topic_text) or _topics(key["text"].lower())[:1]
    for t in tops:
        if t == "turnovers":
            if re.search(r"\bwin\b.*turnover|turnover battle", hl):
                add("Turnovers, ours minus theirs", g["us"]["TO"] - g["them"]["TO"], 0.0, False, 0.5, "{:+.0f}",
                    f"{int(g['us']['TO'])} ours, {int(g['them']['TO'])} theirs")
            elif re.search(r"with the ball|take care|valu|protect|security|handle|careless|their pressure|v\.? ?pressure|"
                           r"against pressure|strong", hl) or (side == "us" and not re.search(r"force|disrupt|steal|deflect", hl)):
                add("Our turnovers", g["us"]["TO"], av("Turnovers", "us"), False, 1.0, "{:.0f}",
                    "baseline = our turnovers a game before this one")
            else:
                add(f"{osn} turnovers", g["them"]["TO"], av("Turnovers", "them"), True, 1.0, "{:.0f}",
                    f"baseline = {osn}'s turnovers a game")
        elif t == "rebounds":
            if re.search(r"\bwin\b|battle|dominate|own the", hl):
                add("Rebounds, ours minus theirs", g["us"]["REB"] - g["them"]["REB"], 0.0, True, 1.0, "{:+.0f}",
                    f"{int(g['us']['REB'])} ours, {int(g['them']['REB'])} theirs")
            elif re.search(r"box[- ]?out|defensive rebound|secure|finish", hl) or side == "them":
                add(f"{osn} offensive rebound %", g["them"]["orb"], br["ff"].get("orb", {}).get("them"), False, 2.0, "{:.1f}",
                    f"{int(g['them']['OREB'])} offensive rebounds; baseline = the brief's 'Them here'")
            else:
                add("Our offensive rebound %", g["us"]["orb"], br["ff"].get("orb", {}).get("us"), True, 2.0, "{:.1f}",
                    f"{int(g['us']['OREB'])} offensive rebounds; baseline = the brief's 'Us here'")
        elif t == "free throws":
            if re.search(r"\bwin\b", hl):
                add("Free throws made, ours minus theirs", g["us"]["FTM"] - g["them"]["FTM"], 0.0, True, 0.5, "{:+.0f}",
                    f"{int(g['us']['FTM'])}-{int(g['us']['FTA'])} ours, {int(g['them']['FTM'])}-{int(g['them']['FTA'])} theirs")
            elif re.search(r"don'?t foul|without fouling|keep them off|no fouls|discipline", hl) or (side == "them" and
                                                                                                  not re.search(r"get to|draw", hl)):
                add(f"{osn} free-throw rate (FTA/FGA)", g["them"]["ftr"], br["ff"].get("ftr", {}).get("them"), False, 3.0,
                    "{:.1f}", f"{int(g['them']['FTM'])}-{int(g['them']['FTA'])} at the line")
            else:
                add("Our free-throw rate (FTA/FGA)", g["us"]["ftr"], br["ff"].get("ftr", {}).get("us"), True, 3.0, "{:.1f}",
                    f"{int(g['us']['FTM'])}-{int(g['us']['FTA'])} at the line")
        elif t == "threes":
            w = "them" if side == "them" or re.search(r"contest|close ?out|run .* off", hl) else "us"
            add(f"{nm(w)} 3P%", g[w]["fg3"], av("3PT %", w), w == "us", 2.0, "{:.1f}",
                f"{int(g[w]['FG3M'])}-{int(g[w]['FG3A'])}; baseline = {'our' if w == 'us' else 'their'} 3P% before the game")
        elif t == "shot quality":
            gap = g["us"]["efg"] - g["them"]["efg"]
            ff = br["ff"].get("efg", {})
            add("eFG%, ours minus theirs", gap, (ff["us"] - ff["them"]) if ff.get("us") is not None and ff.get("them") is not None
                else None, True, 2.0, "{:+.1f}", f"{g['us']['efg']:.1f} v {g['them']['efg']:.1f}; baseline = the brief's expected gap")
        elif t == "transition":
            w = "them" if re.search(r"sprint back|get back|transition defense|keep them out|stop|defend", hl) else \
                "us" if re.search(r"push|run|early offense|our transition", hl) else side
            f = ctx["film"]
            if len(f) and "synergy_play_type" in f.columns:
                tr = f[(f["offense_team"].astype(str) == (ctx["us_team"] if w == "us" else ctx["opp_team"]))
                       & f["synergy_play_type"].astype(str).str.lower().eq("transition")]
                p = pd.to_numeric(tr["points"], errors="coerce")
                b_ = ctx["tr_base"].get(w)
                bn = f"{'our' if w == 'us' else 'their'} transition PPP on film before this game"
                if b_ is None and w == "them" and ctx["tr_base"].get("allowed") is not None:
                    b_, bn = ctx["tr_base"]["allowed"], "what we allowed in transition before this game"
                add(f"{nm(w)} transition PPP", float(p.mean()) if len(tr) else None, b_, w == "us", 0.08,
                    "{:.2f}", f"{len(tr)} trips, {int(p.sum())} points; baseline = {bn}", n=len(tr), nmin=5)
        elif t == "inside":
            w = "us" if re.search(r"attack|drive|paint touches|get .* inside|post (up|feed)", topic_text) or side == "us" else "them"
            add(f"{nm(w)} 2P%", g[w]["fg2"], ctx["fg2_base"].get(w), w == "us", 2.0, "{:.1f}",
                f"{int(g[w]['FGM'] - g[w]['FG3M'])}-{int(g[w]['FGA'] - g[w]['FG3A'])} inside the arc; baseline = "
                + ("our 2P% before this game" if w == "us" else "what we allowed inside before this game"))
        elif t == "shot clock":
            f = ctx["film"]
            if len(f) and "shot_clock_situation" in f.columns:
                w = "us" if side == "us" else "them"
                x = f[f["offense_team"].astype(str) == (ctx["us_team"] if w == "us" else ctx["opp_team"])]
                x = x[x["shot_clock_situation"].astype(str).str.strip().replace("nan", "").ne("")]
                late = x["shot_clock_situation"].astype(str).str.lower().str.contains("late")
                b = ctx["late_base"].get(w)
                add(f"{nm(w)} shots before the late clock (% of possessions)", _pct(int((~late).sum()), len(x)) if len(x) else None,
                    b, w == "us", 3.0, "{:.0f}", f"{len(x)} possessions with a shot-clock tag; baseline = film before this game")
        elif t == "pace":
            p = avg.get("Pace (poss/g)")
            if p and p[0] and p[1]:
                add("Possessions", g["pace"], (p[0] + p[1]) / 2, bool(re.search(r"speed|push|fast|run", hl)), 2.0, "{:.1f}",
                    "baseline = the average of the two teams' pace")
        elif t in ("assists", "blocks", "steals"):
            lab, c = {"assists": ("Assists", "AST"), "blocks": ("Blocks", "BLK"), "steals": ("Steals", "STL")}[t]
            w = "them" if re.search(r"their edge|their|neutralize|limit", hl) else side
            add(f"{nm(w)} {t}", g[w][c], av(lab, w), w == "us", 0.5, "{:.0f}",
                f"baseline = {'our' if w == 'us' else 'their'} {t} a game before this one")
    return res


_TOPICS = (("turnovers", r"turn ?overs?|take care|ball security|valu|with the ball|pressure|disrupt|careless|giveaway"),
           ("rebounds", r"rebound|glass|box[- ]?out|boards?\b|crash|second[- ]chance|second shot"),
           ("free throws", r"free throw|\bfts?\b|the line|\bfoul"),
           ("threes", r"three|\b3s\b|3pt|3-point|perimeter|shooters?|close ?out|contest|catch[- ]and[- ]shoot"),
           ("shot quality", r"shot[- ]quality|efg"),
           ("transition", r"transition|early offense|fast ?break|sprint back|get back|in the open"),
           ("inside", r"inside|paint|the rim|\bpost\b|drives?\b|attack the basket|downhill|lane"),
           ("shot clock", r"shot clock"),
           ("pace", r"tempo|\bpace\b|slow (it|them)|speed (it|the game) up"),
           ("assists", r"assist|ball movement|share the ball|extra pass"),
           ("blocks", r"blocks?\b|rim protection"),
           ("steals", r"steals?\b|deflect"))


def _topics(text):
    t = str(text).lower()
    out = [n for n, rx in _TOPICS if re.search(rx, t)]
    if "shot clock" in out:              # ("late in the shot clock" is not a turnover / pressure key)
        out = [x for x in out if x not in ("turnovers",)]
    if "assists" in out and "inside" in out and re.search(r"ball movement", t):
        out = [x for x in out if x != "assists"]       # ("ball movement & paint touches" is about getting it inside)
    return out


# ---------------------------------------------------------------------------------------------- the key's bullets
# CONFIRMED CHANGE (requested 12/14: "The analysis for this should evaluate more of the bullet points that were from the
# scouting report."). Every bullet under a key is read for the claims it makes, and each claim is checked against the game:
#   * a shooting percentage -- from three, catch-and-shoot threes, off the dribble, on drives, at the rim, inside the arc,
#     from the line, from the field -- for the player named just before it, else the bullet's / key's player or team
#   * points per possession on a kind of play (spot-up, P&R, roll man, post-up, cut, transition, off screen, hand off,
#     isolation, putbacks, catch-and-shoot jumpers, at the rim, early / late in the shot clock)
#   * offensive rebounding ("get back 33% of their own misses"), a season average quoted for both teams, a scoring average
#   * play calls named with their record ("when they run Horns #1 (1/1)", "Motion - Zoom (1.50 PPP, 6 Poss)")
#   * the screener's side of a ball screen, a lineup's offense / defense, and the share of a defense ("plays zone 99%")
# Whose number it is: "they give up / hold teams to / teams ... against <them>" is OUR offense; "teams ... against us" is
# theirs. A bullet nothing can check is still listed, so every bullet of the brief shows up in the review.
_PT_WORDS = (("p&r roll man", r"roll man|rolls? to the basket|\bscreener\b|\bpops?\b|\bslips?\b"),
             ("p&r ball handler", r"p&r ball ?handler|ball[- ]screen handler|pick[- ]and[- ]roll handler|\bball screens?\b(?! defen)"), ("spot-up", r"spot[- ]?ups?"),
             ("post-up", r"post[- ]?ups?|out of the post|in the post"), ("cut", r"\bcuts?\b|cutting|cutter"),
             ("transition", r"transition"), ("off screen", r"off (a )?screens?|off-screen"), ("hand off", r"hand ?offs?|\bdho"),
             ("isolation", r"\biso\b|isolation"), ("offensive rebound", r"putbacks?|offensive rebounder"),
             ("@catch", r"catch[- ]and[- ]shoot"), ("@rim", r"at the rim|at the basket"), ("@drive", r"\bdrives?\b|driving"),
             ("@early", r"early in the (half-court |shot )?(shot )?clock"), ("@late", r"late in the (half-court |shot )?(shot )?clock"))


def _film(ctx, who, player=None):
    """This game's possessions of one side ('us' / 'them'), or of one player -- inside a lineup key, only the possessions
    that lineup played (ctx["group"] = (side, [surnames]))."""
    f = ctx["film"]
    if f.empty:
        return f
    f = f[f["offense_team"].astype(str) == (ctx["us_team"] if who == "us" else ctx["opp_team"])]
    grp = ctx.get("group")
    if grp and not player and grp[0] == who and "offense_lineup" in f.columns:
        f = f[f["offense_lineup"].astype(str).apply(lambda L: all(w in L for w in grp[1]))]
    if player:
        f = f[f["player"].astype(str).map(_sq) == _sq(player)]
    return f


def _kind(f, kind):
    """The possessions of one kind of play, from Synergy's own description (and the shot-clock tag)."""
    if f.empty:
        return f
    s = f["synergy_string"].astype(str) if "synergy_string" in f.columns else pd.Series("", index=f.index)
    pt = f["synergy_play_type"].astype(str).str.lower() if "synergy_play_type" in f.columns else pd.Series("", index=f.index)
    three = s.str.contains(r"Long/3pt|Make 3 Pts|Miss 3 Pts")
    if kind == "@catch":
        return f[s.str.contains("No Dribble Jumper")]
    if kind == "@pnr_catch":                 # (he finished a play the ball handler passed out of a ball screen)
        return f[s.str.contains("P&R Ball Handler") & s.str.contains("Ball Delivered")]
    if kind == "@catch3":
        return f[s.str.contains("No Dribble Jumper") & three]
    if kind == "@dribble":
        return f[s.str.contains(r"(?<!No )Dribble Jumper|Pull Up")]
    if kind == "@rim":
        return f[~three & s.str.contains(r"Basket|At Rim|Layup|Dunk", case=False)]
    if kind == "@drive":
        return f[s.str.contains(r"Drives|Drive Baseline")]
    if kind in ("@early", "@late"):
        sc = f["shot_clock_situation"].astype(str).str.lower() if "shot_clock_situation" in f.columns else pd.Series("", index=f.index)
        return f[sc.str.contains(kind[1:]) & ~pt.eq("transition")]
    if kind == "p&r roll man":               # (the screener: Synergy's roll / pop / slip, or the coaches' screener tags)
        scr = f["screener_actions"].astype(str).str.strip().replace("nan", "") if "screener_actions" in f.columns \
            else pd.Series("", index=f.index)
        return f[pt.eq(kind) | s.str.contains(r"Pick and Pops|Slips the Pick|Rolls to Basket") | scr.ne("")]
    return f[pt == kind]


def _made(f):
    """(made, attempts) of the field-goal tries on these possessions."""
    s = f["synergy_string"].astype(str) if len(f) and "synergy_string" in f.columns else pd.Series(dtype=str)
    sh = s.str.contains(r"Make \d Pts|Miss \d Pts")
    return int((sh & s.str.contains(r"Make \d Pts")).sum()), int(sh.sum())


def _bullet_subject(b, key, ctx, side):
    """(who, player) the bullet is about: a player it names, else the team it speaks of, else the key's player / side."""
    bl = b.lower()
    osn = re.escape(ctx["opp_short"].lower())
    if re.search(r"^(they|" + osn + r")\b.{0,25}\b(give up|allow|hold teams|hold opponents)|teams (shoot|score|make)[^.]*against "
                 + osn + r"|against them\b", bl):
        return "us", None                     # (what they allow = what we should get)
    if re.search(r"\b(teams|opponents) (shoot|score|make|get)[^.]*against us|\bwe (give up|allow)\b", bl):
        return "them", None
    for n in _names_in(b, ctx["opp_roster"]):
        return "them", n
    for n in _names_in(b, ctx["us_roster"]):
        return "us", n
    if re.search(r"^(we|our)\b|\bwe (shoot|score|get|are)\b", bl):
        return "us", None
    if re.search(r"^(they|their|" + osn + r")\b", bl):
        return "them", None
    hp = _names_in(key["headline"], ctx["opp_roster"])
    if hp:
        return "them", hp[0]
    hu = _names_in(key["headline"], ctx["us_roster"])
    if hu:
        return "us", hu[0]
    return side, None


def measure_bullet(b, key, ctx, side):
    """[{measure, actual, baseline, verdict, note}] for one bullet of a key."""
    g = ctx["game"]
    who0, pl0 = _bullet_subject(b, key, ctx, side)
    bl = b.lower()
    ctx["group"] = None
    if re.search(r"\b(combo|lineup|unit|trio)\b", key["headline"].lower()):
        _nm = [w for w in re.findall(r"[A-Z][A-Za-z'\-]+", re.split(r"\bwith\b|'s\b|\bthe\b", key["headline"])[-1])
               if any(_sur(n) == w for n in ctx["opp_roster"] + ctx["us_roster"])]
        if len(_nm) >= 2:
            _th = sum(any(_sur(n) == w for n in ctx["opp_roster"]) for w in _nm) >= \
                sum(any(_sur(n) == w for n in ctx["us_roster"]) for w in _nm)
            ctx["group"] = ("them" if _th else "us", _nm)
    res, seen = [], set()
    roster = [(n, "them") for n in ctx["opp_roster"]] + [(n, "us") for n in ctx["us_roster"]]
    roster = [(n, w) for n, w in roster if len(n) > 4 and n.strip().upper() != "TEAM" and " " in n.strip()]

    def lab(who, pl, x):
        return f"{pl}: {x}" if pl else f"{'Our' if who == 'us' else ctx['opp_short']} {x}"

    def boxof(who, pl):
        return (ctx["box_us"] if who == "us" else ctx["box_them"]).get(pl) if pl else g[who]

    def near(pos):
        """The player named closest before this point of the bullet (within 45 characters), with his side."""
        best = None
        for n, w in roster:
            for nm_ in (n, _sur(n)):
                i = bl.rfind(nm_.lower(), max(0, pos - 45), pos)
                if i >= 0 and (best is None or i > best[0]):
                    best = (i, n, w)
        return (best[2], best[1]) if best else (who0, pl0)

    def add(measure, actual, base, higher_good, tol, fmt="{:.0f}", note="", n=None, nmin=0):
        if measure in seen:
            return
        seen.add(measure)
        v = _verdict(actual, base, higher_good, tol)
        if n is not None and n < nmin and v != "Not measurable":
            v, note = "Too few to judge", (note + "; " if note else "") + f"only {n}"
        res.append({"measure": measure, "actual": actual, "baseline": base, "verdict": v, "fmt": fmt, "note": note})

    def nomeasure(measure, note):
        if measure not in seen:
            seen.add(measure)
            res.append({"measure": measure, "actual": None, "baseline": None, "verdict": "Not measurable", "fmt": "{}",
                         "note": note})

    # 0. offensive rebounding ("Alma get back 33% of their own misses", "we secure 67% of opponents' missed threes")
    used = set()
    for m in re.finditer(r"get back (\d+)% of their (own )?(misses|missed shots)", bl):
        w = "them" if who0 == "them" or pl0 else who0
        add(lab(w, None, "offensive rebound %"), g[w]["orb"], float(m.group(1)), w == "us", 3.0, "{:.0f}",
            f"{int(g[w]['OREB'])} offensive rebounds")
        used.add(m.start(1))
    for m in re.finditer(r"(\d+)%[^.]{0,30}(missed|misses|rebound)", bl):
        used.add(m.start(1))
    # 1. shooting percentages, each for the player named just before it; a number with no words of its own takes the kind
    #    of the one before it ("Bradley drives the most (41, makes 61%), then Dugener (29, 55%)")
    last_kind, prev_end = None, 0
    for m in re.finditer(r"(\d+(?:\.\d+)?)%(?=\s*([^%;]{0,60}))", b):
        if m.start(1) in used:
            continue
        pct, phrase = float(m.group(1)), m.group(2).lower()
        pre = bl[max(prev_end, m.start() - 45): m.start()]          # (only the words since the last number)
        prev_end = m.end()
        ctxs = pre + " " + phrase
        if re.search(r"of the time|of (their|our|his) (possessions|points|offense|shots)|of possessions|share|usage|on \d+% of",
                     phrase + " " + pre[-12:]) or re.match(r"\s*(better|worse|more|less|higher|lower|below|above|"
                                                            r"percentage points|points (better|worse|below|above))", phrase) \
                or re.search(r"shot mix|\bmix\b", bl[max(0, m.start() - 40): m.start()]):
            continue                         # (a share or a difference, not a shooting percentage)
        who, pl = near(m.start())
        hg = who == "us"
        if pl and boxof(who, pl) is None:
            nomeasure(pl, "did not play")
            continue
        bx = boxof(who, pl)
        _kinds = (r"catch[- ]and[- ]shoot|off the dribble|pull[- ]?up|dribble jumper|\bdrives?\b|driving|at the rim|at the basket|"
                  r"around the rim|three|3pt|3-point|from deep|beyond the arc|inside|twos|2-point|free throw|from the line|"
                  r"\bft\b|from the field|overall|shooting|on everything|\bfg\b|\bmakes?\b")
        if not re.search(_kinds, ctxs) and last_kind:
            ctxs = last_kind
        else:
            last_kind = ctxs
        for k_, rx, nm_ in (("@catch3", r"catch[- ]and[- ]shoot", "catch-and-shoot threes"),
                            ("@dribble", r"off the dribble|pull[- ]?up|dribble jumper", "jumpers off the dribble"),
                            ("@drive", r"\bdrives?\b|driving", "on drives"),
                            ("@rim", r"at the rim|at the basket|around the rim", "at the rim")):
            if re.search(rx, ctxs):
                mk, at = _made(_kind(_film(ctx, who, pl), k_))
                add(lab(who, pl, f"{nm_} ({mk}-{at})"), _pct(mk, at), pct, hg, 5.0,
                    note="Synergy's description, this game", n=at, nmin=2)
                break
        else:
            if re.search(r"three|3pt|3-point|from deep|beyond the arc", ctxs):
                mk, at = int(bx["FG3M"]), int(bx["FG3A"])
                add(lab(who, pl, f"3P% ({mk}-{at})"), _pct(mk, at), pct, hg, 3.0, n=at, nmin=2)
            elif re.search(r"inside the arc|inside|twos|2-point|2pt", ctxs):
                mk, at = int(bx["FGM"] - bx["FG3M"]), int(bx["FGA"] - bx["FG3A"])
                add(lab(who, pl, f"2P% ({mk}-{at})"), _pct(mk, at), pct, hg, 3.0, n=at, nmin=2)
            elif re.search(r"free throw|from the line|\bft\b", ctxs):
                mk, at = int(bx["FTM"]), int(bx["FTA"])
                add(lab(who, pl, f"FT% ({mk}-{at})"), _pct(mk, at), pct, hg, 5.0, n=at, nmin=1)
            elif re.search(r"from the field|overall|shooting|on everything|\bfg\b|\bmakes?\b", ctxs) \
                    and not re.search(r"better|worse|than", phrase[:12]):
                mk, at = int(bx["FGM"]), int(bx["FGA"])
                add(lab(who, pl, f"FG% ({mk}-{at})"), _pct(mk, at), pct, hg, 3.0, n=at, nmin=2)
    # 2. points per possession on a kind of play -- the FIRST number after the words is the one checked
    for m in re.finditer(r"(\d\.\d\d)", b):
        if not re.search(r"PPP|a possession|per possession|\bon (ours|theirs)\b|in transition|there\b",
                         b[max(0, m.start() - 30): m.end() + 30]):
            continue
        if re.match(r"\s*(half-court |overall )?average|\s*(ppp )?when (he|they)\b", bl[m.end():]) \
                or re.search(r"\bv\.?\s*$|\bagainst\s*$", bl[:m.start()]):
            continue                                 # (the comparison average, not a claim)
        # the kind of play named NEAREST the number wins, one named before it first ("an offensive rebounder ... 0.94
        # PPP, then cutter 18%" is a putback number)
        _cand = []
        for pt, rx in _PT_WORDS:
            for x in re.finditer(rx, bl[max(0, m.start() - 60): m.end() + 40]):
                d_ = x.start() - min(60, m.start())
                _cand.append((abs(d_) + (40 if d_ > 0 else 0), pt))
        for _, pt in sorted(_cand)[:1]:
            if True:
                who, pl = near(m.start())
                if re.search(r"\bwe (score|get)\b[^.]{0,30}$", bl[max(0, m.start() - 40): m.start()]):
                    who, pl = "us", None
                f = _kind(_film(ctx, who, pl), pt)
                p = pd.to_numeric(f["points"], errors="coerce").dropna() if len(f) else pd.Series(dtype=float)
                _ptn = {"p&r roll man": "as the screener", "@catch": "catch-and-shoot", "@rim": "at-the-rim", "@drive": "drive", "@early": "early-clock",
                        "@late": "late-clock"}.get(pt, pt)
                add(lab(who, pl, f"{_ptn} PPP ({len(p)} poss)"), float(p.mean()) if len(p) else None, float(m.group(1)), who == "us", 0.1,
                    "{:.2f}", "this game's film", n=len(p), nmin=3)
                break
    # 3. play calls named with their record ("Horns #1 (1/1)", "Motion – Rhino (2.13 PPP, 3 Poss)")
    calls = re.findall(r"([A-Z][\w#&'./-]*(?: (?:–|-|[\w#&'./]+)){0,3}?) \((?:\d+\s*/\s*\d+|\d\.\d\d PPP)", b)
    _rs = {_sur(n).lower() for n, _ in roster} | {n.lower() for n, _ in roster}
    calls = [c.strip() for c in calls if not any(w.lower().strip(",") in _rs for w in c.split())
             and not re.search(r"\b(finishes|drives|shoots|scores|makes)\b", c)]
    if calls:
        who = "us" if re.search(r"\bour\b|\bwe\b", bl) and not re.search(r"\bthey\b|\btheir\b", bl) else who0
        f = _film(ctx, who)
        cols = [c for c in ("play_call", "play_set", "play_series", "play_call_detail") if c in f.columns]
        tagged = int((f["decode_quality"].astype(str) != "Untagged").sum()) if len(f) and "decode_quality" in f.columns else 0
        if not tagged:
            nomeasure(f"{', '.join(calls)} in this game", "this game's possessions aren't tagged yet")
        else:
            want = {_sq(c) for c in calls}
            hit = f[f[cols].astype(str).apply(lambda r_: any(_sq(v) in want for v in r_), axis=1)]
            p = pd.to_numeric(hit["points"], errors="coerce").dropna()
            extra = ""
            if pl0 and len(hit):
                mine = hit[hit["player"].astype(str).map(_sq) == _sq(pl0)]
                extra = f"; {_sur(pl0)} finished {len(mine)} ({int(pd.to_numeric(mine['points'], errors='coerce').sum())} pts)"
            add(f"{', '.join(calls)}: PPP when run ({len(p)} times)", float(p.mean()) if len(p) else None,
                ctx["team_ppp"][who], who == "us", 0.05, "{:.2f}",
                f"baseline = the team's PPP in this game; {tagged} possessions tagged" + extra, n=len(p), nmin=3)
    # 4. the screener's side of a ball screen ("catching off a ball screen", "pops and slips", "usually off the ball screen")
    if pl0 and re.search(r"catch(es|ing)? (the ball )?off (a|the) ball screen|kick[- ]?outs? off (a|the) ball screen", bl):
        f = _kind(_film(ctx, who0, pl0), "@pnr_catch")
        p = pd.to_numeric(f["points"], errors="coerce").dropna() if len(f) else pd.Series(dtype=float)
        mk, at = _made(f)
        add(f"{pl0}: catching off a ball screen ({len(p)} poss, {mk}-{at} FG)", float(p.mean()) if len(p) else None,
            ctx["team_ppp"][who0], who0 == "us", 0.05, "{:.2f}",
            "plays the ball handler passed out of a ball screen and he finished; baseline = the team's PPP",
            n=len(p), nmin=2)
    elif pl0 and re.search(r"off (a|the) ball screen|screener|\bpops?\b|\bslips?\b|\brolls?\b|pick and pop", bl) \
            and not any(x["measure"].startswith(f"{pl0}: as the screener") for x in res):
        f = _film(ctx, who0, pl0)
        s = f["synergy_string"].astype(str) if len(f) else pd.Series(dtype=str)
        scr = f.get("screener_actions", pd.Series("", index=f.index)).astype(str).str.strip().replace("nan", "") if len(f) \
            else pd.Series(dtype=str)
        sc = f[s.str.contains(r"P&R Roll Man|Pick and Pops|Slips the Pick|Rolls to Basket") | scr.ne("")] if len(f) else f
        p = pd.to_numeric(sc["points"], errors="coerce").dropna() if len(sc) else pd.Series(dtype=float)
        add(f"{pl0}: as the screener ({len(p)} poss)", float(p.mean()) if len(p) else None, ctx["team_ppp"][who0],
            who0 == "us", 0.05, "{:.2f}", "Synergy roll / pop / slip and the coaches' screener tags; baseline = the team's PPP",
            n=len(p), nmin=2)
    # 5. a lineup's two ends ("On offense they score 0.55 PPP", "On defense they give up 1.07 PPP")
    if re.search(r"\b(combo|lineup|unit|trio|five)\b", key["headline"].lower()):
        named = [w for w in re.findall(r"[A-Z][A-Za-z'\-]+", re.split(r"\bwith\b|'s\b|\bthe\b", key["headline"])[-1])
                 if w.lower() not in ("combo", "lineup", "unit", "trio", "and", "struggles", "at", "both", "ends")]
        theirs = sum(any(_sur(n) == w for n in ctx["opp_roster"]) for w in named) > \
            sum(any(_sur(n) == w for n in ctx["us_roster"]) for w in named)
        for m in re.finditer(r"on (offense|defense)[^.]*?(\d\.\d\d)", bl):
            end = m.group(1)
            f = ctx["film"]
            if f.empty or len(named) < 2:
                break
            team = ctx["opp_team"] if theirs else ctx["us_team"]
            col, tcol = ("offense_lineup", "offense_team") if end == "offense" else ("defense_lineup", "defense_team")
            if col not in f.columns:
                break
            x = f[(f[tcol].astype(str) == team) & f[col].astype(str).apply(lambda L: all(w in L for w in named))]
            p = pd.to_numeric(x["points"], errors="coerce").dropna()
            good_high = (end == "offense") != theirs           # their offense low = good; their defense high = good
            add(f"The group's {end}: PPP {'scored' if end == 'offense' else 'allowed'} ({len(p)} poss)",
                float(p.mean()) if len(p) else None, float(m.group(2)), good_high, 0.1, "{:.2f}", "this game's film",
                n=len(p), nmin=3)
    # 6. a season average quoted for both teams ("Season averages, blocks: we are at 3.0 and Olivet at 5.2")
    m = re.search(r"season averages?, ([a-z ]+?): we are at ([\d.]+) and .+? at ([\d.]+)", bl)
    if m:
        c = {"blocks": "BLK", "assists": "AST", "steals": "STL", "turnovers": "TO", "rebounds": "REB", "points": "PTS",
             "3pa": "FG3A", "offensive rebounds": "OREB"}.get(m.group(1).strip())
        if c:
            add(f"Our {m.group(1).strip()}", g["us"][c], float(m.group(2)), c != "TO", 0.5)
            add(f"{ctx['opp_short']} {m.group(1).strip()}", g["them"][c], float(m.group(3)), c == "TO", 0.5)
    # 7. a scoring average ("leads them at 24.4 a night", "16.5 points a game")
    m = re.search(r"([\d.]+) (?:a night|points a game|ppg|points per game)", bl)
    if m and pl0 and boxof(who0, pl0) is not None:
        add(f"{pl0}: points", float(boxof(who0, pl0)["PTS"]), float(m.group(1)), who0 == "us", 1.0)
    # 8. a share of the time in a defense ("Olivet plays 2-3 Zone 99% of the time on defense")
    m = re.search(r"plays? ([\w\- ]*?(zone|man|press)[\w\- ]*?) (\d+)% of the time", bl)
    if m:
        f = _film(ctx, "us")                                  # their defense = our possessions
        col = next((c for c in ("defense_faced", "defense_type") if c in f.columns), None)
        x = f[f[col].astype(str).str.strip().replace("nan", "").ne("")] if col and len(f) else f.iloc[0:0]
        if len(x):
            sh = _pct(int(x[col].astype(str).str.lower().str.contains(m.group(2)).sum()), len(x))
            res.append({"measure": f"Their defense: {m.group(2)} share ({len(x)} tagged)", "actual": sh,
                        "baseline": float(m.group(3)), "fmt": "{:.0f}", "note": "a scouting claim, not a key we carry out",
                        "verdict": "As scouted" if abs(sh - float(m.group(3))) <= 15 else "Not as scouted"})
        else:
            nomeasure(f"Their defense ({m.group(1)})", "our possessions of this game aren't tagged with the defense yet")
    return res


# ---------------------------------------------------------------------------------------------- one game
def review_game(opp, gdate, brief, data):
    box = data["box"]
    gb = box[(box["game_date"].astype(str).str[:10] == gdate) & (box["opponent"].astype(str) == opp)]
    if gb.empty:
        return None
    bus, bthem = gb[gb["team"].astype(str).str.contains("Whitewater")], gb[~gb["team"].astype(str).str.contains("Whitewater")]
    g = game_numbers(_team_line(bus), _team_line(bthem))
    opp_team = str(bthem["team"].iloc[0]) if len(bthem) else opp
    opp_short = brief.get("short") or opp.split()[0]
    # our averages before this game (from our own earlier box scores)
    prior = box[(box["game_date"].astype(str).str[:10] < gdate)]
    pu = prior[prior["team"].astype(str).str.contains("Whitewater")]
    us_avg = {}
    if len(pu):
        for n, x in pu.groupby("player"):
            us_avg[n] = {"pts": float(pd.to_numeric(x["PTS"], errors="coerce").mean()), "gp": len(x)}
    pthem_allowed = prior[~prior["team"].astype(str).str.contains("Whitewater")]
    fg2b = {"us": _pct(pu["FGM"].sum() - pu["FG3M"].sum(), pu["FGA"].sum() - pu["FG3A"].sum()) if len(pu) else None,
            "them": _pct(pthem_allowed["FGM"].sum() - pthem_allowed["FG3M"].sum(),
                         pthem_allowed["FGA"].sum() - pthem_allowed["FG3A"].sum()) if len(pthem_allowed) else None}
    # this game's film (both teams' possessions) and transition baselines from film before it
    pc = data["film"]
    film, trb, lbase = pd.DataFrame(), {}, {}
    if not pc.empty:
        _t = {opp_team, "UW-Whitewater"}
        on = pc["game_date"].astype(str).str[:10] == gdate
        film = pc[on & pc["offense_team"].astype(str).isin(_t) & pc["defense_team"].astype(str).isin(_t)]
        bef = pc[pc["game_date"].astype(str).str[:10] < gdate]
        for side, tn in (("us", "UW-Whitewater"), ("them", opp_team)):
            tr = bef[(bef["offense_team"].astype(str) == tn) & bef["synergy_play_type"].astype(str).str.lower().eq("transition")]
            p = pd.to_numeric(tr["points"], errors="coerce").dropna()
            trb[side] = float(p.mean()) if len(p) >= 10 else None
            if side == "them":                 # (what we allow in transition, for a team with too little film of its own)
                ta = bef[(bef["defense_team"].astype(str) == "UW-Whitewater")
                         & bef["synergy_play_type"].astype(str).str.lower().eq("transition")]
                pa_ = pd.to_numeric(ta["points"], errors="coerce").dropna()
                trb["allowed"] = float(pa_.mean()) if len(pa_) >= 10 else None
            if "shot_clock_situation" in bef.columns:
                x = bef[bef["offense_team"].astype(str) == tn]
                x = x[x["shot_clock_situation"].astype(str).str.strip().replace("nan", "").ne("")]
                if len(x) >= 20:
                    lbase[side] = _pct(int((~x["shot_clock_situation"].astype(str).str.lower().str.contains("late")).sum()), len(x))
    st = data["stints"]
    st = st[(st["game_date"].astype(str).str[:10] == gdate) & (st["opponent"].astype(str) == opp)] if not st.empty else st
    ctx = {"game": g, "brief": brief, "opp_short": opp_short, "opp_team": opp_team, "us_team": "UW-Whitewater",
           "opp_players": list(bthem["player"].astype(str)), "us_players": list(bus["player"].astype(str)),
           "opp_roster": list(dict.fromkeys(list(bthem["player"].astype(str)) + data.get("opp_names", {}).get(opp, []))),
           "us_roster": data["us_names"], "late_base": lbase,
           "box_them": {r["player"]: r for _, r in bthem.iterrows()}, "box_us": {r["player"]: r for _, r in bus.iterrows()},
           "us_avg": us_avg, "film": film, "stints": st, "tr_base": trb, "fg2_base": fg2b,
           "team_ppp": {"us": g["us"]["ppp"], "them": g["them"]["ppp"]}}
    ctx["lines"] = player_lines(brief["_text"], ctx["opp_roster"] + ctx["us_roster"])
    keys = []
    for k in brief["keys"]:
        grp = k["group"] or ("Offense" if _side_of(k, ctx["opp_players"]) == "us" else "Defense")
        side = _side_of(k, ctx["opp_players"])
        ms = measure_key(k, ctx)
        if not ms:
            ms = [{"measure": "", "actual": None, "baseline": None, "verdict": "Not measurable", "fmt": "{}",
                   "note": "nothing in the box score or the tagged film measures the headline -- see its bullets"}]
        seen = {m_["measure"] for m_ in ms if m_["measure"]}
        for mm in ms:
            keys.append(dict(group=grp, key=k["headline"], bullet="", **mm))
        for b in k.get("bullets") or []:
            try:
                bm = [x for x in measure_bullet(b, k, ctx, side) if x["measure"] not in seen]
            except Exception as e_:
                bm = [{"measure": "", "actual": None, "baseline": None, "verdict": "Not measurable", "fmt": "{}",
                       "note": f"not read ({type(e_).__name__}: {e_})"}]
            raw = bm
            try:
                raw = measure_bullet(b, k, ctx, side)
            except Exception:
                pass
            seen |= {x["measure"] for x in bm}
            if not bm and raw:
                bm = [{"measure": "", "actual": None, "baseline": None, "verdict": "See above", "fmt": "{}",
                       "note": "checked above: " + "; ".join(x["measure"] for x in raw if x["measure"])}]
            if not bm:
                bm = [{"measure": "", "actual": None, "baseline": None, "verdict": "Not measured", "fmt": "{}",
                       "note": ""}]
            for mm in bm:
                keys.append(dict(group=grp, key=k["headline"], bullet=b, **mm))
    # starters / scorers
    # the brief's projected five: its starters strip (sf-n), else the first five of their players named after "Starters"
    ros = ctx["opp_roster"]
    proj = [n for n in brief["starters"] if n and any(_sur(n) == _sur(r_) for r_ in ros)][:5]
    if len(proj) < 3:
        t = brief["_text"]
        for m_ in re.finditer(r"\bStarters\b", t):
            # (12/5 on: each starter's card opens "#23 Nathan Richardson #23 G 6-1 ...")
            cand = [x.group(2) for x in re.finditer(r"#(\d+) ([A-Z][\w'.\-]+(?: [A-Z][\w'.\-]+){1,3}) #\1\b",
                                                    t[m_.end(): m_.end() + 80000])]
            cand = [n for n in dict.fromkeys(cand) if any(_sur(n) == _sur(r_) for r_ in ros)][:5]
            if len(cand) >= 4:
                proj = cand
                break
    started = list(bthem.loc[bthem["started"].astype(str).str.lower().eq("true"), "player"].astype(str))
    top = bthem.sort_values("PTS", ascending=False).head(5)
    scorers = []
    for _, r in top.iterrows():
        pa = ctx["lines"].get(r["player"])
        scorers.append({"player": r["player"], "pts": int(r["PTS"]), "avg": pa["pts"] if pa else None,
                        "line": f"{int(r['FGM'])}-{int(r['FGA'])} FG, {int(r['FG3M'])}-{int(r['FG3A'])} 3P, {int(r['FTM'])}-{int(r['FTA'])} FT"})
    return {"opp": opp, "opp_short": opp_short, "date": gdate, "game": g, "brief": brief, "keys": keys,
            "started": started, "proj": proj, "scorers": scorers}


# ---------------------------------------------------------------------------------------------- report
_CSS = """
body{font-family:Montserrat,Segoe UI,Arial,sans-serif;color:#262730;margin:0;background:#f6f4fa}
.page{max-width:1100px;margin:0 auto;padding:24px}
h1{color:#4E2A84;margin:0 0 4px} h2{color:#fff;background:#4E2A84;padding:10px 14px;border-radius:8px;margin:28px 0 10px}
h3{color:#4E2A84;margin:18px 0 6px;font-size:1rem;text-transform:uppercase;letter-spacing:.4px}
.mini{color:#666;font-size:.82rem} .card{background:#fff;border:1px solid #e0e0e0;border-radius:8px;padding:12px 14px;margin:8px 0}
table{border-collapse:collapse;width:100%;font-size:.86rem} th{background:#F0EDF5;color:#4E2A84;text-align:left;padding:6px 8px}
td{padding:5px 8px;border-top:1px solid #eee;vertical-align:top} td.n{text-align:right;white-space:nowrap}
.v{font-weight:700;border-radius:10px;padding:1px 8px;white-space:nowrap;font-size:.78rem}
.Done{background:#e6f4ea;color:#1e7b34}.Missed{background:#fdecea;color:#c62828}.Even{background:#fff3cd;color:#7a5200}
.Not{background:#eee;color:#666}.Too{background:#eee;color:#666}.As{background:#e3eefb;color:#1565c0}
.bul{color:#555;font-size:.8rem;margin:3px 0 0 6px} tr.nm td{color:#999}
.res{font-size:1.15rem;font-weight:700} .W{color:#1e7b34}.L{color:#c62828}
.tiles{display:flex;gap:10px;flex-wrap:wrap} .tile{flex:1 1 160px;background:#fff;border:1px solid #e0e0e0;border-radius:8px;padding:10px}
.tile .t{font-size:.7rem;color:#888;text-transform:uppercase;letter-spacing:.4px}.tile .b{font-size:1.25rem;font-weight:700;color:#4E2A84}
details summary{cursor:pointer;color:#4E2A84;font-weight:600;margin:6px 0}
"""


def _fmt(v, fmt):
    if v is None or (isinstance(v, float) and v != v):
        return "—"
    try:
        return fmt.format(v)
    except Exception:
        return str(v)


def _vchip(v):
    return f'<span class="v {v.split()[0]}">{v}</span>'


def key_scores(keys):
    """(done, measurable, not measurable) counted by KEY, not by measure: a key is done when more of its measures were
    Done than Missed (a key measured two ways -- "Win rebounds & turnovers" -- counts once)."""
    by = {}
    for k in keys:
        by.setdefault(k["key"], []).append(k["verdict"])
    done = meas = nm = 0
    for v in by.values():
        d, m = v.count("Done"), v.count("Missed")          # ("As scouted" / "Not measured" don't count either way)
        if d or m or "Even" in v:
            meas += 1
            done += d > m
        else:
            nm += 1
    return done, meas, nm


def build_report(reviews):
    e = _html.escape
    out = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Scouting report vs result</title><style>{_CSS}</style>"
           "</head><body><div class='page'><h1>Scouting report vs. how we did</h1>"
           f"<div class='mini'>Built {pd.Timestamp.now():%B %d, %Y %I:%M %p}. Each game is compared with the LATEST brief "
           "for that team (data/scouting_briefs). A key is <b>Done</b> when the game's number beat the brief's baseline in "
           "the direction the key asked for, <b>Missed</b> when it went the other way, <b>Even</b> inside a small margin.</div>"]
    # season summary
    rows = []
    for r in reviews:
        d_, m_, nm_ = key_scores(r["keys"])
        rows.append({"Opponent": r["opp_short"], "Date": r["date"],
                     "Result": f"{'W' if r['game']['us']['PTS'] > r['game']['them']['PTS'] else 'L'} "
                               f"{int(r['game']['us']['PTS'])}-{int(r['game']['them']['PTS'])}",
                     "Expected": (f"{r['brief']['expected'][0]}-{r['brief']['expected'][1]}" if r["brief"]["expected"] else "—"),
                     "Keys done": f"{d_} of {m_}", "Keys not measurable": nm_})
    if rows:
        sm = pd.DataFrame(rows)
        out.append("<h2>Season so far</h2><div class='card'><table><tr>" + "".join(f"<th>{c}</th>" for c in sm.columns) + "</tr>")
        for _, x in sm.iterrows():
            out.append("<tr>" + "".join(f"<td>{e(str(v))}</td>" for v in x.values) + "</tr>")
        out.append("</table>")
        allk = pd.concat([pd.DataFrame(r["keys"]).assign(won=r["game"]["us"]["PTS"] > r["game"]["them"]["PTS"])
                          for r in reviews if r["keys"]], ignore_index=True) if any(r["keys"] for r in reviews) else pd.DataFrame()
        if len(allk):
            wins = [r for r in reviews if r["game"]["us"]["PTS"] > r["game"]["them"]["PTS"]]
            loss = [r for r in reviews if r not in wins]

            def _rate(rs):
                d = m = 0
                for r_ in rs:
                    a_, b_, _ = key_scores(r_["keys"])
                    d, m = d + a_, m + b_
                return d, m
            (dw, mw), (dl, ml) = _rate(wins), _rate(loss)
            out.append("<p class='mini'>Measurable keys done: "
                       + (f"<b>{dw / mw:.0%}</b> in wins ({dw} of {mw})" if mw else "no wins yet") + " &middot; "
                       + (f"<b>{dl / ml:.0%}</b> in losses ({dl} of {ml})" if ml else "no losses yet") + "</p>")
            # which kinds of keys we carry out, season-long (by what measured them)
            mk = allk[allk["verdict"].isin(["Done", "Missed", "Even"])].copy()
            if len(mk):
                mk["kind"] = mk["measure"].astype(str).str.replace(r"^[A-Z][\w'.\- ]*?: ", "Player / play: ", regex=True) \
                    .str.replace(r"\(.*\)", "", regex=True).str.strip()
                tb = mk.groupby("kind")["verdict"].agg(done=lambda v: int((v == "Done").sum()), n="size").sort_values("n", ascending=False)
                out.append("<details><summary>What the keys asked for, season-long</summary><table><tr><th>Measured by</th>"
                           "<th class='n'>Done</th><th class='n'>Measured</th></tr>"
                           + "".join(f"<tr><td>{e(i_)}</td><td class='n'>{x_['done']}</td><td class='n'>{x_['n']}</td></tr>"
                                     for i_, x_ in tb.iterrows()) + "</table></details>")
        out.append("</div>")
    for r in reviews:
        g, br = r["game"], r["brief"]
        won = g["us"]["PTS"] > g["them"]["PTS"]
        out.append(f"<h2>{e(r['opp'])} &mdash; {pd.Timestamp(r['date']):%a %b %d, %Y}</h2>")
        gen = br["generated"]
        late = gen is not None and not pd.isna(gen) and gen.normalize() > pd.Timestamp(r["date"])
        out.append(f"<div class='mini'>Brief: {e(os.path.basename(br['path']))}"
                   + (f", generated {gen:%b %d, %Y %I:%M %p}" if gen is not None and not pd.isna(gen) else "")
                   + (" &mdash; <b style='color:#c62828'>made AFTER the game</b>, so it isn't the pre-game report" if late else "")
                   + "</div>")
        tiles = [("Result", f"<span class='res {'W' if won else 'L'}'>{'W' if won else 'L'} {int(g['us']['PTS'])}-{int(g['them']['PTS'])}</span>")]
        if br["expected"]:
            ex = br["expected"]
            tiles.append(("Brief expected", f"{ex[0]}-{ex[1]} ({ex[0] - ex[1]:+d})"))
            tiles.append(("Margin vs expected", f"{(g['us']['PTS'] - g['them']['PTS']) - (ex[0] - ex[1]):+.0f}"))
        tiles.append(("Possessions", f"{g['pace']:.0f}"))
        d_, m_, nm_ = key_scores(r["keys"])
        tiles.append(("Keys done", f"{d_} of {m_}" + (f" <span class='mini'>({nm_} not measurable)</span>" if nm_ else "")))
        out.append("<div class='tiles'>" + "".join(f"<div class='tile'><div class='t'>{t}</div><div class='b'>{b}</div></div>"
                                                     for t, b in tiles) + "</div>")
        # keys
        out.append("<h3>Keys to Victory</h3><div class='card'><table><tr><th>Card</th><th>Key</th><th>Measured by</th>"
                   "<th class='n'>Game</th><th class='n'>Brief / before</th><th>Verdict</th></tr>")
        last, lastb = None, None
        for kk in r["keys"]:
            same = kk["key"] == last
            last = kk["key"]
            b_ = kk.get("bullet") or ""
            kcell = ("" if same else "<b>" + e(kk["key"]) + "</b>")
            if b_ and b_ != lastb:
                kcell += f"<div class='bul'>&bull; {e(b_)}</div>"
            lastb = b_ if b_ else lastb if same else None
            if b_ and kk["verdict"] == "See above":
                out.append(f"<tr class='nm'><td></td><td>{kcell}</td><td colspan='4' class='mini'>{e(kk['note'])}</td></tr>")
                continue
            if b_ and kk["verdict"] == "Not measured":
                out.append(f"<tr class='nm'><td>{'' if same else e(kk['group'])}</td><td>{kcell}</td>"
                           "<td colspan='4' class='mini'>nothing in the box score or this game's film checks this one</td></tr>")
                continue
            out.append(f"<tr><td>{'' if same else e(kk['group'])}</td><td>{kcell}</td>"
                       f"<td>{e(kk['measure'])}<div class='mini'>{e(kk.get('note') or '')}</div></td>"
                       f"<td class='n'>{_fmt(kk['actual'], kk['fmt'])}</td><td class='n'>{_fmt(kk['baseline'], kk['fmt'])}</td>"
                       f"<td>{_vchip(kk['verdict'])}</td></tr>")
        out.append("</table></div>")
        # four factors
        if br["ff"]:
            out.append("<h3>Four factors: expected vs. the game</h3><div class='card'><table><tr><th>Factor</th>"
                       "<th class='n'>Us expected</th><th class='n'>Us game</th><th class='n'>Them expected</th>"
                       "<th class='n'>Them game</th><th>Who it favored</th></tr>")
            for kf, lab, hg in (("efg", "Shot quality (eFG%)", True), ("tov", "Turnovers (TOV%)", False),
                                ("orb", "Offensive boards (ORB%)", True), ("ftr", "Free-throw rate", True)):
                ff = br["ff"].get(kf, {})
                gu, gt = g["us"][kf], g["them"][kf]
                fav = "us" if (gu - gt > 0) == hg else "them"
                out.append(f"<tr><td>{lab}</td><td class='n'>{_fmt(ff.get('us'), '{:.1f}')}</td><td class='n'><b>{gu:.1f}</b></td>"
                           f"<td class='n'>{_fmt(ff.get('them'), '{:.1f}')}</td><td class='n'><b>{gt:.1f}</b></td>"
                           f"<td>{'UW-Whitewater' if fav == 'us' else e(r['opp_short'])}</td></tr>")
            out.append("</table></div>")
        # season averages vs game
        if br["avgs"]:
            m_ = {"Points": "PTS", "Field Goal %": "fg", "3PT %": "fg3", "3PA": "FG3A", "Rebounds": "REB", "Assists": "AST",
                  "Turnovers": "TO", "Steals": "STL", "Blocks": "BLK", "Pace (poss/g)": "pace"}
            out.append("<details><summary>Season averages before the game vs. this game</summary><div class='card'><table>"
                       f"<tr><th>Stat</th><th class='n'>UWW avg</th><th class='n'>UWW game</th><th class='n'>{e(r['opp_short'])} avg</th>"
                       f"<th class='n'>{e(r['opp_short'])} game</th></tr>")
            for lab, (a_u, a_t) in br["avgs"].items():
                c = m_.get(lab)
                if not c:
                    continue
                gu = g["pace"] if c == "pace" else g["us"][c]
                gt = g["pace"] if c == "pace" else g["them"][c]
                out.append(f"<tr><td>{e(lab)}</td><td class='n'>{_fmt(a_u, '{:.1f}')}</td><td class='n'><b>{gu:.1f}</b></td>"
                           f"<td class='n'>{_fmt(a_t, '{:.1f}')}</td><td class='n'><b>{gt:.1f}</b></td></tr>")
            out.append("</table></div></details>")
        # starters & scorers
        proj, started = r["proj"], r["started"]
        if started:
            hit = [n for n in started if any(_sur(n).lower() in p.lower() for p in proj)] if proj else []
            out.append("<h3>Their personnel</h3><div class='card'>"
                       + (f"<p><b>Starters:</b> the brief had {e(', '.join(proj[:5]))}. They started {e(', '.join(started))}"
                          f" &mdash; {len(hit)} of 5 as projected.</p>" if proj else
                          f"<p><b>Starters:</b> {e(', '.join(started))} (this brief has no projected-starters row).</p>"))
            out.append("<table><tr><th>Their top scorers</th><th class='n'>Points</th><th class='n'>Brief average</th>"
                       "<th class='n'>Difference</th><th>Line</th></tr>")
            for s_ in r["scorers"]:
                d = (s_["pts"] - s_["avg"]) if s_["avg"] is not None else None
                out.append(f"<tr><td>{e(s_['player'])}</td><td class='n'><b>{s_['pts']}</b></td><td class='n'>{_fmt(s_['avg'], '{:.1f}')}</td>"
                           f"<td class='n'>{_fmt(d, '{:+.1f}')}</td><td class='mini'>{e(s_['line'])}</td></tr>")
            out.append("</table></div>")
    out.append("</div></body></html>")
    return "".join(out)


# ---------------------------------------------------------------------------------------------- entry point
def postgame_review(data_dir, out_dir, teams=None, briefs_dir=None, season_start=None):
    """Compare each played opponent's latest brief with the game. Returns (reviews, keys DataFrame, html path)."""
    briefs_dir = briefs_dir or os.path.join(data_dir, "scouting_briefs")
    rd = lambda n: pd.read_csv(os.path.join(data_dir, n), low_memory=False) if os.path.exists(os.path.join(data_dir, n)) \
        else pd.DataFrame()                                                                     # noqa: E731
    data = {"box": rd("uww_pbp_box_score.csv"), "stints": rd("uww_lineup_stints.csv"), "film": rd("uww_play_calls.csv")}
    if data["box"].empty:
        raise RuntimeError(f"no uww_pbp_box_score.csv in {data_dir}")
    f = data["film"]
    if not f.empty:
        if "exhibition" in f.columns:
            f = f[~f["exhibition"].astype(str).str.lower().isin(["true", "1"])]
        if "points" in f.columns:
            f = f[pd.to_numeric(f["points"], errors="coerce").notna()]
            s_ = f["synergy_string"].astype(str).str.lower() if "synergy_string" in f.columns else pd.Series("", index=f.index)
            f = f[~s_.str.contains("non possession") | (pd.to_numeric(f["points"], errors="coerce") > 0)]
        data["film"] = f
    box = data["box"]
    if season_start is None:                 # (the season of the latest game: games since Aug 1 of its fall)
        _last = pd.to_datetime(box["game_date"], errors="coerce").max()
        if not pd.isna(_last):
            season_start = f"{_last.year if _last.month >= 8 else _last.year - 1}-08-01"
    data["us_names"] = sorted(set(box.loc[box["team"].astype(str).str.contains("Whitewater"), "player"].astype(str)))
    ros = rd("uww_live_rosters.csv")
    data["opp_names"] = {}
    if not ros.empty and {"team", "player"} <= set(ros.columns):
        for t_, x in ros.groupby(ros["team"].astype(str)):
            nm_ = [re.sub(r"\s+", " ", str(n)).strip().title() if str(n).isupper() else str(n) for n in x["player"]]
            if "whitewater" in t_.lower():
                data["us_names"] = sorted(set(data["us_names"]) | set(nm_))
            else:
                data["opp_names"][t_] = nm_
    if season_start:
        box = box[box["game_date"].astype(str).str[:10] >= str(season_start)[:10]]
    games = (box[["opponent", "game_date"]].drop_duplicates().assign(game_date=lambda x: x["game_date"].astype(str).str[:10])
             .sort_values("game_date"))
    if teams:
        want = [_sq(t) for t in teams]
        games = games[games["opponent"].map(lambda o: any(w in _sq(o) or _sq(o) in w for w in want))]
    reviews, skipped = [], []
    for opp, gd in games.itertuples(index=False):
        p = os.path.join(briefs_dir, f"scouting_brief_{_slug(opp)}.html")
        if not os.path.exists(p):
            skipped.append(f"{gd} {opp}: no scouting_brief_{_slug(opp)}.html")
            continue
        br = read_brief(p)
        # a team we played twice: the latest brief belongs to the first game on or after the day it was made
        later = games[(games["opponent"] == opp) & (games["game_date"] > gd)]
        gen = br["generated"]
        if len(later) and gen is not None and not pd.isna(gen) and gen.normalize() > pd.Timestamp(gd):
            skipped.append(f"{gd} {opp}: the latest brief was made for the later game")
            continue
        rv = review_game(opp, gd, br, data)
        if rv is None:
            skipped.append(f"{gd} {opp}: no box score yet")
            continue
        reviews.append(rv)
    # (12/13, "Why is it not making the Alma one?") a game already played that isn't in the box scores yet is named,
    # instead of silently missing: data/ only has it after parser_models or parser_brief runs past it
    sch = rd("uww_schedule.csv")
    if not sch.empty and {"date", "opponent", "team"} <= set(sch.columns):
        y0 = int(str(season_start)[:4]) if season_start else pd.Timestamp.now().year
        for _, r_ in sch[sch["team"].astype(str).str.contains("Whitewater")].iterrows():
            d_ = pd.to_datetime(f"{r_['date']} {y0}", format="%a, %b %d %Y", errors="coerce")
            if pd.isna(d_):
                continue
            if d_.month < 8:
                d_ = d_.replace(year=y0 + 1)
            opp_, ds = str(r_["opponent"]), str(d_.date())
            if d_.normalize() >= pd.Timestamp.now().normalize() or ds < str(season_start)[:10]:
                continue
            if teams and not any(w in _sq(opp_) or _sq(opp_) in w for w in [_sq(t) for t in teams]):
                continue
            if games[(games["opponent"] == opp_) & (games["game_date"] == ds)].empty:
                skipped.append(f"{ds} {opp_}: played, but its box score isn't in {os.path.basename(os.path.abspath(data_dir))}/ "
                               "yet -- run parser_brief (after FastScout posts the game), then run this again. parser_models does not "
                               "write the box score, schedule or lineups to data/; only parser_brief's export does")
    reviews.sort(key=lambda r: r["date"], reverse=True)
    os.makedirs(out_dir, exist_ok=True)
    kdf = pd.DataFrame([dict(opponent=r["opp"], game_date=r["date"],
                             result=("W" if r["game"]["us"]["PTS"] > r["game"]["them"]["PTS"] else "L"),
                             **{k: v for k, v in kk.items() if k != "fmt"}) for r in reviews for kk in r["keys"]])
    kdf.to_csv(os.path.join(out_dir, "postgame_keys.csv"), index=False)
    sdf = pd.DataFrame([{"opponent": r["opp"], "game_date": r["date"], "us": r["game"]["us"]["PTS"],
                         "them": r["game"]["them"]["PTS"],
                         "expected_us": r["brief"]["expected"][0] if r["brief"]["expected"] else None,
                         "expected_them": r["brief"]["expected"][1] if r["brief"]["expected"] else None,
                         "possessions": round(r["game"]["pace"], 1),
                         **{f"{s}_{k}": round(r["game"][s][k], 1) for s in ("us", "them") for k in ("efg", "tov", "orb", "ftr")},
                         "brief": os.path.basename(r["brief"]["path"])} for r in reviews])
    sdf.to_csv(os.path.join(out_dir, "postgame_summary.csv"), index=False)
    hp = os.path.join(out_dir, "postgame_review.html")
    with open(hp, "w", encoding="utf-8") as fh:
        fh.write(build_report(reviews))
    for s in skipped:
        print(f"  !! (left out) {s}")
    print(f"Compared {len(reviews)} game(s) with their scouting brief -> {hp}")
    return reviews, kdf, hp


def summary_table(reviews):
    """One row a game: result, what the brief expected, keys done -- for showing in the notebook."""
    rows = []
    for r in reviews:
        g, ex = r["game"], r["brief"]["expected"]
        d_, m_, nm_ = key_scores(r["keys"])
        rows.append({"Opponent": r["opp"], "Date": r["date"],
                     "Result": f"{'W' if g['us']['PTS'] > g['them']['PTS'] else 'L'} {int(g['us']['PTS'])}-{int(g['them']['PTS'])}",
                     "Brief expected": f"{ex[0]}-{ex[1]}" if ex else "",
                     "Margin vs expected": (f"{(g['us']['PTS'] - g['them']['PTS']) - (ex[0] - ex[1]):+.0f}" if ex else ""),
                     "Keys done": f"{d_} of {m_}", "Not measurable": nm_})
    return pd.DataFrame(rows)
