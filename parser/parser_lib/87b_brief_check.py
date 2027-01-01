# 87b_brief_check.py -- runs at the END of section 87 (run_section("87b_brief_check") on 87's last line); it has no
# notebook cell of its own, so every job that writes a brief (parser_brief, parser_analysis) checks it.
#
# CONFIRMED CHANGE (requested 11/14: "Brief check after every run. A script that reads the finished HTML against the CSVs
# and lists mismatches, empty sections and leftovers like '<NA>%' in the log"). It reads the brief file(s) 87 just wrote --
# the finished HTML, the way a coach gets it -- and looks for:
#     leftovers        "<NA>", "nan", "NaT", "inf", an unfilled "{name}" in the text a coach reads
#     empty sections   a section heading with nothing under it
#     missing sections KEYS TO VICTORY / ROSTER not in the brief at all
#     stale tables     a table in the data folder that is for a DIFFERENT opponent than this brief (the "two tables that
#                      should mean the same thing drift apart" pattern: e.g. after a parser_models run for the next
#                      opponent, uww_player_tendencies is theirs while uww_scouting_notes is still the last opponent's)
#     keys             a key printed on the brief that is not in uww_ktv_keys.csv; no keys at all
#     roster           the same player drawn twice; more than one "Leading scorer" / "Primary creator" / "Leads them on
#                      the glass"; a struck-through name left in the no-seniors copy
#     numbers          a percentage over 100 or under 0; "0 of 0"
#     links / photos   an empty or "None" link, an image with no source
#     consistency      (12/17) the contradictions a coach finds by reading the brief as a whole -- see _BC_RULES below
# It changes nothing in the brief EXCEPT the clear-cut automatic fixes (12/17, BRIEF_AUTOFIX; see brief_autofix), each of
# which is listed in the log and the CSV. Problems print with "!!" (so the job's "done 87_..." line shows them) and everything
# goes to uww_brief_check.csv (opponent, file, severity, check, detail). severity "problem" = look at it before the brief
# goes out; "note" = worth knowing.
import html as _bc_html

_BC_OUT = "uww_brief_check"
_BC_COLS = ["opponent", "file", "severity", "check", "detail"]
BRIEF_CHECK_MIN_BYTES = 50_000      # a brief smaller than this did not build properly (a normal one is 400 KB+)
# single-opponent tables keyed by "opponent" (most tables with an "opponent" column hold every game's opponent and are
# not checked); every table with a "scouted_opponent" column is checked
_BC_OPP_TABLES = ("uww_ktv_keys", "uww_scouting_notes", "uww_read_conflicts", "uww_brief_notes")
_BC_LEFTOVER = re.compile(r"<NA>|\bnan\b|\bNaN\b|\bNaT\b|\binf\b|None%|\{_?[A-Za-z][\w.\[\]'\" ]*\}")
_BC_SOLE = ("Leading scorer", "Primary creator", "Leads them on the glass")


def _bc_text(fragment):
    """The text a reader sees in a piece of the brief."""
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", fragment)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", _bc_html.unescape(t)).strip()


def _bc_ctx(text, m, width=45):
    return ("..." + text[max(0, m.start() - width):m.end() + width] + "...").replace("\n", " ")


def brief_check(path, short, data_dir, analysis=False, no_seniors=False):
    """Every finding for one brief file: a list of (severity, check, detail)."""
    out = []
    add = lambda sev, chk, det: out.append((sev, chk, str(det)[:400]))      # noqa: E731
    try:
        with open(path, encoding="utf-8") as fh:
            doc = fh.read()
    except Exception as e:
        return [("problem", "file", f"could not read the brief: {e}")]
    if len(doc) < BRIEF_CHECK_MIN_BYTES:
        add("problem", "file", f"only {len(doc):,} bytes -- a full brief is 400,000+")
    body = re.sub(r'(src|href)="data:[^"]*"', r'\1="data:"', doc)            # embedded pictures are not text
    body = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", body)
    text = _bc_text(body)

    # ---- leftovers ------------------------------------------------------------------------------------------
    seen = set()
    for m in _BC_LEFTOVER.finditer(text):
        k = (m.group(0), text[max(0, m.start() - 25):m.start()])
        if k in seen:
            continue
        seen.add(k)
        if len(seen) <= 8:
            add("problem", "leftover", f'"{m.group(0)}" in: {_bc_ctx(text, m)}')
    if len(seen) > 8:
        add("problem", "leftover", f"{len(seen) - 8} more leftover value(s) not listed")

    # ---- sections -------------------------------------------------------------------------------------------
    marks = [(m.start(), m.end(), _bc_text(m.group(1))) for m in
             re.finditer(r'<div class="sect"><div class="t">(.*?)</div></div>', body, flags=re.S)]
    # CONFIRMED BUG (fixed 12/15, the Cal Lutheran brief: '"NEEDS TAGGING OR STAFF INPUT" has nothing under it' when
    # it held a full SHOT QUALITY BY CONTEST table). A table inside a section carries its own small header
    # (<div class="gcell"><div class="sect">), and that header was taken as the next section, so the outer one
    # looked empty. A header that opens a gcell is content of the section above it, not a stop.
    _nested = {a for a, _b, _t in marks if body[max(0, a - 40):a].rstrip().endswith('<div class="gcell">')}
    stops = sorted([a for a, _b, _t in marks if a not in _nested]
                   + [m.start() for m in re.finditer(r'<div class="(?:divider|foot)"', body)] + [len(body)])
    titles = []
    for a, b, title in marks:
        title = re.sub(r"\s*ⓘ\d*\s*$", "", title).strip()               # (the circled-i note marker)
        titles.append(title)
        nxt = next(s for s in stops if s > a)
        if len(_bc_text(body[b:nxt])) < 15:
            add("problem", "empty section", f'"{title}" has nothing under it')
    want = ("ROSTER",) if analysis else ("KEYS TO VICTORY", "ROSTER")
    for w in want:
        # (12/1) the roster has had no section header since 11/22 -- the starters strip is what marks it
        if w == "ROSTER" and ('class="sfive"' in body or '<div class="lc-lab">Starters</div>' in body):
            continue                 # (12/6) the starters block is a "Starters" card with the pc2 table since 12/4
        if not any(w in t.upper() for t in titles):
            add("problem", "missing section", f"no {w} section in the brief")
    if short and _bc_text(str(short)).split()[0].lower() not in text.lower():
        add("problem", "file", f"{short} is not named anywhere in the brief")

    # ---- stale tables ---------------------------------------------------------------------------------------
    try:
        names = sorted(f[:-4] for f in os.listdir(data_dir) if f.startswith("uww_") and f.endswith(".csv"))
    except Exception:
        names = []
    stale = {}
    for name in names:
        p = os.path.join(data_dir, name + ".csv")
        try:
            cols = list(pd.read_csv(p, nrows=0).columns)
            col = "scouted_opponent" if "scouted_opponent" in cols else ("opponent" if name in _BC_OPP_TABLES and "opponent" in cols else None)
            if not col:
                continue
            vals = {str(v).strip() for v in pd.read_csv(p, usecols=[col])[col].dropna().unique()} - {"", "nan"}
        except Exception:
            continue
        if vals and str(short).strip() not in vals:
            stale.setdefault(", ".join(sorted(vals)[:3]), []).append(name)
    for other, tabs in stale.items():                 # one line per other opponent, not one per table
        add("problem", "stale table", f"{len(tabs)} table(s) are for {other}, not {short} (last written by a run for a "
                                      f"different opponent): {', '.join(tabs)}")

    # ---- keys -----------------------------------------------------------------------------------------------
    if not analysis:
        # CONFIRMED BUG (fixed 11/14; first real run flagged "Monitor three-point shooting." and two more): the Bottom Line
        # keys (source tag "Game Plan") are written by the brief itself and are never in uww_ktv_keys.csv -- not checked.
        _not_gp = lambda blob: ('class="src"' not in blob  # noqa: E731
                                or not re.search(r'class="src"[^>]*>\s*Game Plan\s*<', blob))
        shown = [_bc_text(m.group(2)) for m in
                 re.finditer(r'<div class="ktv-sentence">((?:(?!<div\b).)*?<span>(?:<a [^>]*>)?(.*?)(?:</a>| — |</span>)'
                             r'(?:(?!<div\b).)*?)</div>', body, flags=re.S)
                 if _not_gp(m.group(1))]
        # CONFIRMED BUG (fixed 11/19): the keys became CARDS on 11/18 (lcards ktv-cards / lc-n) and this check still
        # only knew the old "ktv-sentence" markup, so the 11/18 21:05 run reported "no Keys to Victory are printed"
        # on a brief that printed ten of them -- and, worse, silently stopped checking that every printed key is in
        # uww_ktv_keys.csv. Both shapes are read now, so the membership check below runs whichever the brief used.
        if not shown:
            shown = [_bc_text(m.group(2)) for m in
                     re.finditer(r'<div class="lc-t">Key[^<]*((?:(?!<div class="lc\b").)*?)</div>'
                                 r'<div class="lc-n">(?:<a [^>]*>)?(.*?)(?:</a>)?</div>', body, flags=re.S)
                     if _not_gp(m.group(1))]
        if not shown:
            # (12/1) the 11/19 cards group keys by Offense / Defense / Personnel: every key headline is an lc-n inside them
            _kc = re.search(r'<div class="lcards ktv-cards">(.*?)<details class="rosdet"><summary><span class="rd-open">All ',
                            body, flags=re.S) or re.search(r'<div class="lcards ktv-cards">(.*)', body, flags=re.S)
            if _kc:
                shown = [_bc_text(x) for x in re.findall(r'<div class="lc-n"[^>]*>(?:<a [^>]*>)?(.*?)(?:</a>)?</div>',
                                                         _kc.group(1).split('class="foot"')[0], flags=re.S)]
        if not shown:
            add("problem", "keys", "no Keys to Victory are printed")
        else:
            try:
                k = pd.read_csv(os.path.join(data_dir, "uww_ktv_keys.csv"))
                have = {re.sub(r"\W+", "", str(h)).lower() for h in k.get("headline", pd.Series(dtype=str)).dropna()}
            except Exception:
                have = set()
            norm = lambda s: re.sub(r"\W+", "", re.sub(r"</?s>", "", s)).lower()     # noqa: E731
            # CONFIRMED BUG (fixed 12/6): the player-tendency keys (12/5) are added by the brief itself, so they are never in
            # uww_ktv_keys.csv -- 87 hands their headlines over and they are counted as present
            have |= {norm(str(h)) for h in (globals().get("_SB_BRIEF_ONLY_KEYS") or ())}
            for h in shown:
                if have and not any(norm(h) == x or norm(h).startswith(x) or x.startswith(norm(h)) for x in have):
                    add("problem", "keys", f'"{h[:90]}" is on the brief but not in uww_ktv_keys.csv')

    # ---- one thing, one number (12/6, items 17-29 of the Alma review) --------------------------------------------
    # CONFIRMED CHANGE (12/6): Zona printed 1.29, 1.12 and 1.22; Alma's "overall" 0.77, 0.80, 0.88, 0.89 and 0.92. Two checks on
    # the finished page: (1) a play call quoted anywhere with the SAME possession count as its row in a play-call summary table
    # but a PPP more than 0.05 away; (2) a team's "overall" average for one end of the floor printed as more than one value.
    try:
        _rows = {}
        for m in re.finditer(r'<details class="pcs-r"><summary><span class="l">(.*?)</span><span class="t1">(\d+)</span>'
                             r'<span class="t1">([\d.]+|--)</span>', body, flags=re.S):
            nm_, n_, p_ = _bc_text(m.group(1)), int(m.group(2)), m.group(3)
            if p_ != "--" and len(nm_) >= 3 and not nm_.lower().startswith(("all ", "no play")):
                _rows.setdefault(nm_, (n_, float(p_)))
        _seen_pc = set()
        for nm_, (n_, p_) in _rows.items():
            _r1 = re.escape(nm_) + r"\b(?:(?![.;:]\s).){0,40}?(\d\.\d\d) PPP(?: \((\d+) Poss\))?"
            _r2 = r"(\d\.\d\d) PPP(?: \((\d+) Poss\))? on " + re.escape(nm_) + r"\b"
            for m in list(re.finditer(_r1, text)) + list(re.finditer(_r2, text)):
                v, nn = float(m.group(1)), (int(m.group(2)) if m.group(2) else None)
                # (12/29) an ACTION with the same name as a play call ("weakest action: Pass") is not that play call's row
                if re.search(r"(?i)\baction:?\s*$", text[max(0, m.start() - 12):m.start()]):
                    continue
                if abs(v - p_) > 0.05 and nn == n_ and (nm_, v) not in _seen_pc:
                    _seen_pc.add((nm_, v))
                    add("problem", "numbers", f'{nm_}: {v:.2f} PPP on {nn} possessions here, {p_:.2f} on {n_} in its table: {_bc_ctx(text, m)}')
        _opp1 = re.escape(str(short).split()[0]) if str(short).strip() else "THEM"
        # (12/19) the keys now say "against our 0.96 average on shots" and, for our defense, "We give up ..., against our 0.84
        # average": only a WE SCORE clause on the all-possession base is our offense
        _pat = {"our offense": r"(?:\bWe score (?:(?!\.\s).)*?against (\d\.\d\d) overall|\bWe score [^.;]*?against our (\d\.\d\d) (?:overall|average(?! on shots)(?! half-court)))",
                "our defense": r"\bWe allow (?:(?!\.\s).)*?against (\d\.\d\d) overall",
                "their offense": r"(?:" + _opp1 + r"\w* scores? (?:(?!\.\s).)*?against (?:their )?(\d\.\d\d) overall|against their (\d\.\d\d) overall)",
                "their defense": r"(?:" + _opp1 + r"\w* (?:allows|holds)|Teams score (?:(?!\.\s).)*?against " + _opp1 + r")(?:(?!\.\s).)*?\((?:against )?(\d\.\d\d) overall\)|"
                                 + _opp1 + r"\w* (?:allows|holds) (?:(?!\.\s).)*?against (\d\.\d\d) overall"}
        for end_, rx_ in _pat.items():
            vals = sorted({float(g) for m in re.finditer(rx_, text) for g in m.groups() if g})
            if len(vals) > 1:
                add("problem", "numbers", f"{end_}: the team average is printed as " + ", ".join(f"{v:.2f}" for v in vals)
                    + " -- every 'overall' should be the one all-film average (uww_team_baselines)")
    except Exception as e:
        add("note", "numbers", f"number check did not run: {type(e).__name__}: {e}")

    # (12/6, item 33) one unit per number: a shot is said as eFG%, a possession as PPP -- "1.20 a shot" next to "1.19 PPP" on the
    # same ball screen read as two numbers for one thing
    for m in re.finditer(r"\b\d?\.\d\d (?:points )?(?:a|per) shot\b", text):
        add("problem", "numbers", f"a shot's value in points (say it as eFG%): {_bc_ctx(text, m)}")

    # ---- roster ---------------------------------------------------------------------------------------------
    cards = [_bc_text(m.group(1)).rstrip("*").strip() for m in re.finditer(r'<div class="pc-nm">(.*?)</div>', body, flags=re.S)]
    dup = sorted({c for c in cards if c and cards.count(c) > 1})
    if dup:
        add("problem", "roster", "drawn more than once: " + ", ".join(dup[:8]))
    if not cards:
        add("problem", "roster", "no player cards in the brief")
    for lab in _BC_SOLE:
        n = len(re.findall(r"<li[^>]*>\s*" + re.escape(lab) + r"\b", body))
        if n > 1:
            add("problem", "roster", f'"{lab}" is on {n} players -- it can only be one')
    if no_seniors and "<s>" in body:
        add("problem", "roster", f"{body.count('<s>')} struck-through item(s) left in the no-seniors copy")
    n_none = body.count("nothing on file yet")
    if n_none:
        add("note", "roster", f'{n_none} Offense / Defense box(es) say "nothing on file yet"')

    # ---- numbers --------------------------------------------------------------------------------------------
    bad = []
    for m in re.finditer(r"(?<![\w.])(-?\d+(?:\.\d+)?)%", text):
        v = float(m.group(1))
        if v > 100 or v < 0:
            bad.append(_bc_ctx(text, m, 30))
    for b_ in bad[:5]:
        add("problem", "numbers", f"a percentage outside 0-100: {b_}")
    for m in list(re.finditer(r"\b0 of 0\b", text))[:3]:
        add("note", "numbers", f'"0 of 0" in: {_bc_ctx(text, m, 30)}')

    # ---- links and photos -----------------------------------------------------------------------------------
    n_bad = len(re.findall(r'href="(?:|None|nan|#)"', body))
    if n_bad:
        add("problem", "links", f"{n_bad} link(s) that go nowhere")
    n_img = len(re.findall(r'<img[^>]*\bsrc="(?:|None|nan)"', body))
    if n_img:
        add("note", "photos", f"{n_img} picture(s) with no source")
    return out


# =====================================================================================================================
# CONSISTENCY RULES -- CONFIRMED CHANGE (requested 12/17: "Yes, let's build that out and document that it should continue to
# add new things to flag in the future"). Every brief review so far has found the same KINDS of problem: one thing named as
# both a strength and a weakness, a key and a player card telling the coaches opposite things, two averages for one team, a
# key about a player who is not playing, a headline whose instruction contradicts its own numbers, a roster page read only
# in part. Each rule below reads the finished brief and reports one kind. They change nothing; a "problem" prints with !!.
#
# KEEP ADDING TO THIS LIST. When a brief review (Corey's or ours) finds something wrong that a rule could have caught, write
# the rule here as well as fixing the cause: a function (body, text, short, data_dir) -> [(severity, check, detail)], added
# to _BC_RULES with the date and the example that prompted it. The goal is that each run's log lists its own problems, so
# nothing has to be found by reading the brief.
# =====================================================================================================================
def _bc_blocks(body):
    """{'keys': the Keys to Victory cards, 'cards': [every <div class="lc"> card as (title, name, text)],
    'players': [(name, text of his roster card)]} -- the pieces the rules read."""
    _kc = re.search(r'<div class="lcards ktv-cards">(.*?)(?:<details class="rosdet"><summary><span class="rd-open">All |$)',
                    body, flags=re.S)
    cards = []
    for m in re.finditer(r'<div class="lc"><div class="lc-t">(.*?)</div><div class="lc-n"[^>]*>(.*?)</div>(.*?)(?=<div class="lc">|</div></div>\s*(?:</div>|<details|<div class="sechead"|$))',
                         body, flags=re.S):
        cards.append((_bc_text(m.group(1)), _bc_text(m.group(2)), _bc_text(m.group(3))))
    pl = []
    _pm = list(re.finditer(r'<div class="pc-nm">(.*?)</div>', body, flags=re.S))
    for i, m in enumerate(_pm):
        end = _pm[i + 1].start() if i + 1 < len(_pm) else min(len(body), m.end() + 60000)
        pl.append((_bc_text(m.group(1)).rstrip("*").strip(), _bc_text(body[m.end():end])))
    return {"keys": _bc_text(_kc.group(1)) if _kc else "", "cards": cards, "players": pl}


def _bcr_same_both_sides(body, text, short, data_dir, B):
    """(12/17, the Caltech brief: "What they're good at: Swing 0.78" and "What they struggle with: Swing 0.78")."""
    out = []
    good = {(t.lower().split(" good at")[0], n) for t, n, _x in B["cards"] if "good at" in t.lower() and n not in ("", "--")}
    bad = {(t.lower().split(" struggle")[0], n) for t, n, _x in B["cards"] if "struggle" in t.lower() and n not in ("", "--")}
    for w, n in good & bad:
        out.append(("problem", "consistency", f'"{n}" is both what {w.replace("what ", "")} are good at and what they struggle with'))
    return out


# opposite instructions: (rx A, rx B, what it means) -- A on a key, B on 2+ player cards (or both on one card)
_BC_OPPOSITES = (
    (r"\bcontest every three\b|every closeout is a real one|close out hard on every", r"live with his threes",
     "the keys say close out on every three; player cards say live with his threes"),
    (r"live with their threes", r"don't leave him on the catch|close out hard",
     "the keys say live with their threes; a player card says don't leave him"),
    (r"\bfront (?:him|the post)\b", r"play behind him",
     "fronting and playing behind the same post player"),
)


def _bcr_key_vs_cards(body, text, short, data_dir, B):
    """(12/17, the Caltech brief: "Contest every three -- every closeout is a real one" above Williamson, Geffen and Balami cards
    saying "live with his threes")."""
    out = []
    for a_, b_, what in _BC_OPPOSITES:
        if re.search(a_, B["keys"], re.I):
            who = [n for n, t in B["players"] if re.search(b_, t, re.I)]
            if len(who) >= 2:
                out.append(("problem", "consistency", f"{what}: {', '.join(who[:5])}"))
    for n, t in B["players"]:
        for a_, b_, what in _BC_OPPOSITES:
            if re.search(a_.replace("their", "his"), t, re.I) and re.search(b_, t, re.I) and a_ != b_:
                out.append(("problem", "consistency", f"{n}'s card says both -- {what}"))
    return out


# a headline whose instruction contradicts its own finding: (rx, what) -- matched inside one line of text
_BC_SELF_CONTRA = (
    (r"(?:Misses threes|Cold from three|not a three-point threat|misses them)[^.]{0,120}?(?:—|--)\s*(?:don't leave him|close out hard|"
     r"chase him off screens|run him off the line)", "says he misses his threes, then says not to leave him"),
    (r"(?:Real three-point shooter|is a three-point threat|very good with)[^.]{0,120}?(?:—|--)\s*live with his threes",
     "says he makes his threes, then says live with them"),
)


def _bcr_self_contra(body, text, short, data_dir, B):
    """(12/17, Fancher: "Misses threes on the catch (5 of 18) -- don't leave him on the catch")."""
    out = []
    for rx, what in _BC_SELF_CONTRA:
        for n, t in B["players"]:
            m = re.search(rx, t, re.I)
            if m:
                out.append(("problem", "consistency", f"{n}: the line {what}: {m.group(0)[:140]}"))
    return out


def _bcr_one_average(body, text, short, data_dir, B):
    """(12/17, the Caltech brief: their offense printed as 0.74, 0.76, 0.77 and 0.81 and their defense as 0.89 and 0.99). Every
    "above / below their X average" is grouped by whose team, which end (an allow / give up / hold verb in the same clause = the
    defense) and the base (half-court, on shots, everything); one group with two values is a problem."""
    out, seen = [], {}
    # (12/17) read line by line -- a card, a list item, a table cell or a paragraph is one line -- so the verb that decides the
    # end of the floor is looked for only in the same sentence, not across the cards before it
    _ln = re.sub(r"(?i)</(div|li|p|td|th|summary|h\d)>|<br\s*/?>", "\n", body)
    _ln = re.sub(r"<[^>]+>", " ", _ln)
    text = "\n".join(re.sub(r"\s+", " ", _bc_html.unescape(x)).strip() for x in _ln.split("\n"))
    # (12/19) "against their 1.02 average" is the keys' wording now (83 _ktv_against)
    rx = re.compile(r"(?:(above|below|the same as|right at|against)\s+(their|our)\s+(\d\.\d\d)(\s+half-court)?(?:\s+average)?(\s+on shots)?"
                    r"|(above|below|right at)\s+(their|our)\s+average\s+\((\d\.\d\d)\))")
    for sent in re.split(r"(?<=[.!?])\s+|\n", text):
        for clause in re.split(r",\s+and\s+|;\s+", sent):
            for m in rx.finditer(clause):
                who = m.group(2) or m.group(7)
                v = float(m.group(3) or m.group(8))
                pre = clause[:m.start()]
                if who == "their":
                    end = "defense" if re.search(r"\b(give up|gives up|hold|holds|allow|allows)\b", pre, re.I) else "offense"
                else:
                    end = "defense" if re.search(r"\bwe (give up|allow|hold)\b", pre, re.I) else "offense"
                base = "half-court" if m.group(4) else ("shots" if m.group(5) else "all")
                seen.setdefault((who, end, base), set()).add(v)
    for (who, end, base), vals in seen.items():
        if len(vals) > 1:
            # two pools a hundredth apart is a note (rounding, a few clips either way); more than that is a problem
            out.append(("problem" if max(vals) - min(vals) > 0.02 else "note", "consistency", f"{'our' if who == 'our' else 'their'} {end} average ({base}) is printed as "
                        + ", ".join(f"{v:.2f}" for v in sorted(vals)) + " -- one pool, one number"))
    return out


def _bc_rotation(short, data_dir):
    """Players of the upcoming opponent who played this season but are NOT in their current rotation (fewer than
    READ_MIN_GAMES games, or not in any of the last BRIEF_ROTATION_LAST games) -- the brief's own rule (87 _sb_rotation)."""
    try:
        b = pd.read_csv(os.path.join(data_dir, "uww_opponent_prior_games_box_score.csv"))
        b = b[b["team"].astype(str) == str(short)]
        if "MIN" in b.columns:
            mn = pd.to_numeric(b["MIN"], errors="coerce")
            b = b[mn.isna() | (mn > 0)]
        last = sorted(b["game_date"].astype(str).unique())[-int(globals().get("BRIEF_ROTATION_LAST", 3)):]
        gp = b.groupby("player")["game_date"].nunique()
        rec = set(b[b["game_date"].astype(str).isin(last)]["player"])
        return {p for p, g in gp.items() if g < int(globals().get("READ_MIN_GAMES", 3) or 3) or p not in rec}
    except Exception:
        return set()


def _bc_sur_rx(sur):
    """CONFIRMED BUG (fixed 12/29): their Ian Johnson was found inside our "Teague-Johnson", so the brief dropped "Counter with
    Madson, Robinson, McEwen, Rogers, Teague-Johnson" and warned six times. A surname never matches part of a hyphenated one."""
    return r"(?<![\w-])" + re.escape(sur) + r"(?![\w-])"


def _bc_our_surnames(data_dir):
    """Surnames on OUR team: a bare surname both teams have can't be pinned on the opponent."""
    try:
        b = pd.read_csv(os.path.join(data_dir, "uww_pbp_box_score.csv"), usecols=["team", "player"])
        return {str(n).split()[-1] for n in b[b["team"].astype(str).str.contains("Whitewater", case=False, na=False)]["player"].dropna().unique()}
    except Exception:
        return set()


def _bcr_rotation(body, text, short, data_dir, B):
    """(12/17, the Caltech brief: "Who closes it down: Ryan Rodrigue" and "Rodrigue is not a three-point threat" -- he started
    two games in November and has not played since)."""
    out = []
    _ours = _bc_our_surnames(data_dir)
    for p in sorted(_bc_rotation(short, data_dir)):
        sur = str(p).split()[-1]
        sur = str(p) if sur in _ours else sur
        if len(sur) >= 3 and re.search(_bc_sur_rx(sur), B["keys"]):
            out.append(("problem", "consistency", f"{p} is on the Keys to Victory but is not in their current rotation"))
        for t, n, _x in B["cards"]:
            if n == p or (len(sur) >= 3 and re.search(_bc_sur_rx(sur), n)):
                out.append(("problem", "consistency", f'{p} heads the "{t}" card but is not in their current rotation'))
    return out


_BC_SUBJECTS = (("post", r"post-?up|\bpost\b"), ("cuts", r"\bcuts?\b"), ("drives", r"\bdriv"), ("threes", r"\bthrees?\b"),
                ("ball screens", r"ball screen"), ("transition", r"transition"), ("the glass", r"rebound|\bglass\b|box out"))


def _bcr_same_subject_twice(body, text, short, data_dir, B):
    """(12/17, the Caltech brief: "Florescu: mostly a post-up player" on the Personnel card and "Take away Florescu's post-ups" /
    "Don't allow Caltech to drive, Florescu most of all" in the keys) -- one man, one subject, two keys."""
    out = []
    heads = [_bc_text(h) for h in re.findall(r'<div class="lc-n"[^>]*>(?:<a [^>]*>)?(.*?)(?:</a>)?</div>',
                                             (re.search(r'<div class="lcards ktv-cards">(.*?)(?:<details class="rosdet"><summary><span class="rd-open">All |$)',
                                                        body, flags=re.S) or [None, ""])[1], flags=re.S)]
    heads += [_bc_text(h) for h in re.findall(r'class="ktv-more"[^>]*>(?:<a [^>]*>)?(.*?)(?:</a>)?<', body)]
    names = {str(n).split()[-1] for n, _t in B["players"] if str(n).split()}
    hits = {}
    for h in dict.fromkeys(heads):
        for nm in names:
            if len(nm) >= 3 and re.search(r"\b" + re.escape(nm) + r"\b", h):
                for subj, rx in _BC_SUBJECTS:
                    if re.search(rx, h, re.I):
                        hits.setdefault((nm, subj), []).append(h)
    for (nm, subj), hs in hits.items():
        if len(hs) > 1:
            out.append(("problem", "consistency", f"{nm} and {subj} are on {len(hs)} keys: " + " | ".join(x[:70] for x in hs)))
    return out


def _bcr_roster_page(body, text, short, data_dir, B):
    """(12/17, the Caltech brief: Williamson, Geffen and Balami showed "No roster-page details on file" -- section 21 read a
    position of 1-4 letters and skipped every "GUARD/WING"). Two or more player cards with no roster-page line means the
    roster page was read only in part."""
    miss = [n for n, t in B["players"] if "No roster-page details on file" in t[:400]]
    if len(miss) >= 2:
        return [("problem", "consistency", f"{len(miss)} player cards have no roster-page details ({', '.join(miss[:6])}) -- "
                 "the roster page was read only in part: check its saved HTML in inputs against 21's _ROSTER_LINE_RE")]
    return []


def _bc_key_text(body):
    """(12/19) the text a coach reads first: the Keys to Victory cards and each player's key-tendency summaries (the line and
    its instruction) -- not the evidence tables behind them."""
    parts = []
    i = body.find('class="lcards ktv-cards"')
    if i >= 0:
        j = body.find("<details", i)
        parts.append(body[i:j if j > i else i + 20000])
    parts += [a + " " + b for a, b in re.findall(r'<b class="kt-t">(.*?)</b>\s*(?:<span class="kt-todo">(.*?)</span>)?', body, re.S)]
    return "\n".join("<div>" + p + "</div>" for p in parts)


def _bc_lines(body):
    """the brief as one line per card, list item, cell or paragraph, tags stripped (the one-average rule's reading)."""
    _ln = re.sub(r"(?i)</(div|li|p|td|th|summary|h\d)>|<br\s*/?>", "\n", body)
    _ln = re.sub(r"<[^>]+>", " ", _ln)
    return [y for y in (re.sub(r"\s+", " ", _bc_html.unescape(x)).strip() for x in _ln.split("\n")) if y]


_BC_LONG_WORDS = 35


def _bcr_long_sentence(body, text, short, data_dir, B):
    """CONFIRMED CHANGE (requested 12/19: "Yes, make all those changes" -- the Coe before/after: "add two brief-check flags so
    the wording stays tight"). A sentence with a number in it that runs past BRIEF_CHECK_LONG_WORDS (35) words: a coach reads
    a key in a few seconds, so a sentence that long is two sentences. Methodology paragraphs (no PPP, no %) are left alone."""
    lim = int(globals().get("BRIEF_CHECK_LONG_WORDS", _BC_LONG_WORDS))
    out, seen = [], set()
    for ln in _bc_lines(_bc_key_text(body)):
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", ln):
            if not re.search(r"\d\.\d\d PPP|\d%", sent):
                continue
            n = len(sent.split())
            if n > lim and sent not in seen:
                seen.add(sent)
                out.append(("problem", "wording", f"{n} words in one sentence -- split it: {sent[:140]}..."))
    return out[:8]


def _bcr_two_things(body, text, short, data_dir, B):
    """(12/19, same request) one sentence carrying two findings, each with its own rate and sample, joined by ", and"
    ("They score 1.13 PPP on threes (137 Poss) ..., and we give up 1.08 on threes (150 Poss)"): one thing per sentence."""
    out, seen = [], set()
    rx = re.compile(r"\d\.\d\d(?: PPP)?[^.;]*?\(\d+ (?:Poss|trips)\)[^.;]*?,\s+and\s+[^.;]*?\d\.\d\d(?: PPP)?[^.;]*?\(\d+ (?:Poss|trips)\)")
    for ln in _bc_lines(_bc_key_text(body)):
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", ln):
            if rx.search(sent) and sent not in seen:
                seen.add(sent)
                out.append(("problem", "wording", f"two findings in one sentence -- one per sentence: {sent[:140]}..."))
    return out[:8]


# name, function, when added and why -- ADD NEW RULES HERE (see the note above)
_BC_RULES = (
    ("same thing on both sides", _bcr_same_both_sides),          # 12/17 Swing on good-at and struggle-with
    ("key v player card", _bcr_key_vs_cards),                    # 12/17 contest every three v live with his threes
    ("headline v its instruction", _bcr_self_contra),           # 12/17 Fancher misses threes -- don't leave him
    ("one average per team", _bcr_one_average),                 # 12/17 0.74 / 0.76 / 0.77 / 0.81; 0.89 / 0.99
    ("current rotation", _bcr_rotation),                          # 12/17 Rodrigue
    ("one man, one subject", _bcr_same_subject_twice),          # 12/17 Florescu's post-ups on two keys
    ("roster page read in full", _bcr_roster_page),               # 12/17 GUARD/WING
    ("one sentence, not two", _bcr_long_sentence),                # 12/19 the Coe before/after: 40-word key bullets
    ("one finding per sentence", _bcr_two_things),                # 12/19 "They score ... , and we give up ..."
)


# =====================================================================================================================
# AUTOMATIC FIXES -- CONFIRMED CHANGE (requested 12/17: "So will the next scouting brief just list the inconsistency, or fix it
# during the parser_brief run?" -> "Yes, set that up"). Only the clear-cut cases, where one side ALWAYS gives way, are fixed in
# the finished brief (both copies), before the rules above run; each fix is listed in the log as "fixed:" and in
# uww_brief_check.csv (severity "fixed"), so nothing changes silently. Anything that needs judgment -- a key against player
# cards, two averages, one man on two keys, the roster page -- is only flagged. BRIEF_AUTOFIX = False turns the fixes off.
#   same thing on both sides   the "struggle with" card goes (a weakness can't be the strength the card beside it names)
#   current rotation           a key on the Keys to Victory cards that names a player outside their current rotation goes
#   headline v its instruction the instruction follows the numbers: "Misses threes ... -- don't leave him" becomes
#                              "-- live with his threes ..."; "Real three-point shooter -- live with his threes" -> close out
# ADD NEW FIXES HERE only when one side is always right; otherwise add a rule above and leave it to a person.
# =====================================================================================================================
def _bc_div_end(doc, start):
    """Index just past the </div> that closes the <div ...> starting at `start`."""
    depth, i = 0, start
    for m in re.finditer(r"<div\b|</div>", doc[start:]):
        depth += 1 if m.group(0) == "<div" else -1
        if depth == 0:
            return start + m.end()
    return len(doc)


_BC_FIX_TODO = (
    (r"Misses threes|Cold from three|not a three-point threat|misses them",
     r"don(?:'|&#x27;|’)t leave him|close out hard|chase him off screens|run him off the line(?! into a drive)",
     "live with his threes -- contest, don't run him off the line into a drive"),
    (r"Real three-point shooter|is a three-point threat|very good with",
     r"live with his threes", "close out on him"),
)


def brief_autofix(doc, short, data_dir):
    """(new html, [(check, detail)]) -- the clear-cut fixes above."""
    fixes = []
    # 1. same thing on both sides: drop the "struggle with" card
    goods = {_bc_text(m.group(1)) for m in re.finditer(r'<div class="lc-t">What \w+(?:’|&#x27;|\')re good at</div><div class="lc-n">(.*?)</div>', doc)}
    for m in list(re.finditer(r'<div class="lc"><div class="lc-t">What (\w+) struggle with</div><div class="lc-n">(.*?)</div>', doc))[::-1]:
        nm = _bc_text(m.group(2))
        if nm and nm != "--" and nm in goods:
            doc = doc[:m.start()] + doc[_bc_div_end(doc, m.start()):]
            fixes.append(("same thing on both sides", f'removed the "struggle with" card naming {nm} -- it is also what they are good at'))
    # 2. current rotation: a key on the KTV cards naming a player who is not in it
    _oursn = _bc_our_surnames(data_dir)
    out_rot = {str(p) if str(p).split()[-1] in _oursn else str(p).split()[-1]
               for p in _bc_rotation(short, data_dir) if len(str(p).split()[-1]) >= 3}
    _kc = re.search(r'<div class="lcards ktv-cards">', doc)
    if out_rot and _kc:
        _ke = doc.find('<details class="rosdet"><summary><span class="rd-open">All ', _kc.start())
        _ke = _ke if _ke > 0 else len(doc)
        seg = doc[_kc.start():_ke]
        for m in list(re.finditer(r'<div class="lc-n"[^>]*>(.*?)</div>\s*(<ul class="ktv-bul">.*?</ul>)?', seg, flags=re.S))[::-1]:
            hd = _bc_text(m.group(1))
            who = next((w for w in out_rot if re.search(_bc_sur_rx(w), hd)), None)
            if who:
                seg = seg[:m.start()] + seg[m.end():]
                fixes.append(("current rotation", f'removed the key "{hd[:80]}" -- {who} is not in their current rotation'))
        doc = doc[:_kc.start()] + seg + doc[_ke:]
    # 3. headline v its instruction, on the players' key tendencies -- the summary line and its opened text
    _rx = re.compile(r'<b class="kt-t">((?:(?!</b>).)*)</b>\s*<span class="kt-todo">(—\s*)((?:(?!</span>).)*)</span>', re.S)
    pos, parts = 0, []
    for m in _rx.finditer(doc):
        head, todo = m.group(1), m.group(3)
        rep = None
        for hr, tr, new in _BC_FIX_TODO:
            if re.search(hr, _bc_text(head), re.I) and re.search(tr, _bc_html.unescape(todo), re.I):
                rep = new
                break
        if rep is None:
            continue
        end = doc.find("</details>", m.end())
        end = end if end > 0 else m.end()
        block = doc[m.start():end].replace(todo, _bc_html.escape(rep))
        parts.append(doc[pos:m.start()] + block)
        pos = end
        fixes.append(("headline v its instruction", f'"{_bc_text(head)[:70]}": "{_bc_text(todo)[:60]}" -> "{rep}"'))
    doc = "".join(parts) + doc[pos:]
    return doc, fixes


def brief_consistency(path, short, data_dir, analysis=False):
    try:
        with open(path, encoding="utf-8") as fh:
            doc = fh.read()
    except Exception:
        return []
    body = re.sub(r'(src|href)="data:[^"]*"', r'\1="data:"', doc)
    body = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", body)
    text = _bc_text(body)
    B = _bc_blocks(body)
    out = []
    for nm, fn in _BC_RULES:
        try:
            out += fn(body, text, short, data_dir, B)
        except Exception as e:
            out.append(("note", "consistency", f'rule "{nm}" did not run: {type(e).__name__}: {e}'))
    return out


_bc_rows = []
try:
    _bc_files = []
    if globals().get("_sb_game") is not None and os.path.exists(str(globals().get("_sb_path") or "")):
        _bc_files.append((_sb_path, False))
        if globals().get("_sb_strike") and os.path.exists(str(globals().get("_sb_path2") or "")):
            _bc_files.append((_sb_path2, True))
    for _bc_p, _bc_ns in _bc_files:
        if globals().get("BRIEF_AUTOFIX", True):            # (12/17) the clear-cut fixes first, then every check on the result
            try:
                with open(_bc_p, encoding="utf-8") as _fh:
                    _doc0 = _fh.read()
                _doc1, _fx = brief_autofix(_doc0, _sb_short, APP_DATA_DIR)
                if _fx and _doc1 != _doc0:
                    with open(_bc_p, "w", encoding="utf-8") as _fh:
                        _fh.write(_doc1)
                for _chk, _det in (_fx if not _bc_ns else []):
                    _bc_rows.append({"opponent": str(_sb_short), "file": os.path.basename(_bc_p), "severity": "fixed",
                                     "check": _chk, "detail": str(_det)[:400]})
            except Exception as _afe:
                print(f"  !! Brief auto-fix did not run on {os.path.basename(_bc_p)} ({type(_afe).__name__}: {_afe}) -- checks go on", flush=True)
        for _sev, _chk, _det in brief_check(_bc_p, _sb_short, APP_DATA_DIR, analysis=bool(globals().get("ANALYSIS_MODE")) and not bool(globals().get("ANALYSIS_FULL_BRIEF", True)),
                                            no_seniors=_bc_ns):
            _bc_rows.append({"opponent": str(_sb_short), "file": os.path.basename(_bc_p), "severity": _sev,
                             "check": _chk, "detail": _det})
        if not _bc_ns:                     # (12/17) the consistency rules, once per brief (the no-seniors copy says the same)
            for _sev, _chk, _det in brief_consistency(_bc_p, _sb_short, APP_DATA_DIR):
                _bc_rows.append({"opponent": str(_sb_short), "file": os.path.basename(_bc_p), "severity": _sev,
                                 "check": _chk, "detail": str(_det)[:400]})
    brief_check_table = pd.DataFrame(_bc_rows, columns=_BC_COLS)
    brief_check_table.to_csv(os.path.join(APP_DATA_DIR, f"{_BC_OUT}.csv"), index=False)
    _bc_prob = brief_check_table[brief_check_table["severity"] == "problem"]
    if not _bc_files:
        print("Brief check: no brief was written this run -- nothing to check.")
    elif _bc_prob.empty:
        print(f"Brief check: {len(_bc_files)} file(s) read, no problems"
              + (f" ({len(brief_check_table)} note(s))" if len(brief_check_table) else "") + f" -> {_BC_OUT}.csv")
    else:
        print(f"  !! Brief check: {len(_bc_prob)} problem(s) in the finished brief -- details in {_BC_OUT}.csv and below")
    for _, _r in brief_check_table.iterrows():
        print(("  !! " if _r["severity"] == "problem" else "     fixed: " if _r["severity"] == "fixed" else "     note: ")
              + f"[{_r['check']}] {_r['detail']}"
              + (f"  ({_r['file']})" if len(_bc_files) > 1 else ""))
except Exception as _e:
    print(f"  !! Brief check could not run ({type(_e).__name__}: {_e}) -- the brief itself is not affected")
