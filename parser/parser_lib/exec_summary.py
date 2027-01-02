"""Executive summary for the head coach (last cell of parser_brief and parser_analysis).

CONFIRMED CHANGE (2027-01-01, requested by Corey: "a cell at the very bottom of parser_brief and parser_analysis that allows me to
show the top 3 offensive keys to victory and the top 3 defensive keys ... each ... a simple statistic ... list out the top 3
tendencies for their best player. So 9 very simple bullet points formatted so that I can just copy and paste into the body of an
email"). It reads the FINISHED brief, so the email always says what the brief's cards say. It changes no file.

  keys         the Offense and Defense cards of KEYS TO VICTORY, in the brief's order; the statistic is the first short line of the
               key's own bullets with a number in it (a line that shows us BELOW the comparison is passed over when there is a better one)
  best player  the top scorer a game in their current rotation (3+ games, on the floor in one of the last 3); BEST_PLAYER names another
  tendencies   the first three Key tendencies on his roster card
"""
import glob as _es_glob
import html as _es_html
import os as _es_os
import re as _es_re

import pandas as _es_pd


def _es_text(h):
    h = _es_re.sub(r"<a class=\"ktvclip\".*?</a>", "", str(h), flags=_es_re.S)
    return _es_re.sub(r"\s+", " ", _es_html.unescape(_es_re.sub(r"<[^>]+>", "", h))).replace(" )", ")").strip()


def _es_plain(s):
    """Film shorthand out: no possession counts, PPP spelled out, one kind of dash."""
    s = _es_re.sub(r",? ?\(\d+ Poss\)", "", s)
    s = _es_re.sub(r", \d+ Poss(?=\))", "", s)
    s = s.replace(" \u00b7 ", ", ")
    s = _es_re.sub(r"\bPPP\b", "points per possession", s)
    s = _es_re.sub(r"\s*(?:--|\u2014)\s*", " \u2013 ", s)
    return _es_re.sub(r"\s+", " ", s).strip()


def _es_stat(bullets):
    """The one simple statistic for a key, from its own bullets."""
    cand = []
    for b in bullets:
        for i, c in enumerate(_es_re.split(r";\s+|(?<=[a-z0-9)%]\.)(?<!\bSt\.)(?<!\bMt\.)(?<!\bvs\.)\s+(?=[A-Z])", b)):
            c = _es_plain(c).rstrip(". ")
            c = _es_re.sub(r"(against their [\d.]+ average) and [\d.]+ for other teams", r"\1", c)
            # the rest of a sentence has to stand on its own; "(24 tagged, 729 not)" is about our film, not about the game
            if _es_re.search(r"\d", c) and len(c.split()) >= (7 if i else 4) and not _es_re.search(r"\btagged\b", c):
                cand.append(c)
    if not cand:
        return ""

    def poor(c):        # "we score 0.78 ..., against 0.83 for other teams" argues against an offense key
        if "below our" in c:
            return True
        m = _es_re.search(r"we score ([\d.]+\d).*?against (?:our )?([\d.]+\d)", c, _es_re.I)
        return bool(m and float(m.group(1)) < float(m.group(2)))
    good = [c for c in cand if not poor(c)] or cand
    return next((c for c in good if len(c.split()) <= 20), min(good, key=lambda c: len(c.split())))


def _es_keys(doc, end):
    """[(headline, [bullets])] on one KEYS TO VICTORY card."""
    i = doc.find('<div class="lcards ktv-cards">')
    if i < 0:
        return []
    j = doc.find('<details class="rosdet"', i)
    cards = _es_re.split(r'(?=<div class="lc"><div class="lc-t">)', doc[i:j if j > 0 else len(doc)])
    card = next((c for c in cards if c.startswith(f'<div class="lc"><div class="lc-t">{end}</div>')), "")
    out = []
    for p in _es_re.split(r'(?=<div class="lc-n")', card)[1:]:
        m = _es_re.match(r'<div class="lc-n"[^>]*>(.*?)</div>', p, _es_re.S)
        bl = _es_re.findall(r"<li>(.*?)</li>", p, _es_re.S) + _es_re.findall(r'<div class="lc-s ktv-why">(.*?)</div>', p, _es_re.S)
        if m:
            out.append((_es_text(m.group(1)), [_es_text(x) for x in bl]))
    return out


def _es_best_player(data_dir, opp, name=""):
    """(name, "14.7 points, 10.5 rebounds a game")"""
    b = _es_pd.read_csv(_es_os.path.join(data_dir, "uww_opponent_prior_games_box_score.csv"))
    b = b[(b["team"].astype(str) == opp) & ~b["player"].astype(str).isin(["TEAM", opp])].copy()
    for c in ("MIN", "PTS", "REB"):
        b[c] = _es_pd.to_numeric(b.get(c), errors="coerce").fillna(0)
    b = b[b["MIN"] > 0]
    last = sorted(b["game_date"].astype(str).unique())[-3:]
    g = b.groupby("player").agg(gp=("game_date", "nunique"), PTS=("PTS", "sum"), REB=("REB", "sum"))
    if name:
        g = g[g.index.str.contains(_es_re.escape(name.strip()), case=False)]
    else:
        rec = set(b[b["game_date"].astype(str).isin(last)]["player"])
        cur = g[(g["gp"] >= 3) & g.index.isin(rec)]
        g = cur if len(cur) else g
    if not len(g):
        raise RuntimeError(f'No player matching "{name}" in {opp}\'s box scores.')
    g = g.assign(p=g["PTS"] / g["gp"], r=g["REB"] / g["gp"]).sort_values("p", ascending=False)
    r = g.iloc[0]
    return str(g.index[0]), f"{r['p']:.1f} points, {r['r']:.1f} rebounds a game"


def _es_tendencies(doc, player, n=3):
    m = _es_re.search(r'<span class="p-hd-nm">\s*' + _es_re.escape(_es_html.escape(player)) + r"\s*</span>", doc, _es_re.I)
    if not m:
        return []
    nx = doc.find('<span class="p-hd-nm">', m.end())
    seg = doc[m.end():nx if nx > 0 else len(doc)]
    out = []
    for t in _es_re.finditer(r'<b class="kt-t">(.*?)</b>\s*(?:<span class="kt-todo">(.*?)</span>)?', seg, _es_re.S):
        h, todo = _es_text(t.group(1)), _es_text(t.group(2) or "")
        todo = _es_re.sub(r"^(?:--|\u2014|\u2013)\s*", "", todo)
        # the efficiency numbers go (his card and the key count his possessions differently); a count or a share stays
        s = _es_re.sub(r"\. Better going .*$", "", h)
        s = _es_re.sub(r": \d\.\d+ PPP(?:, \d+ of \d+ shooting)?$", "", s)
        s = _es_re.sub(r", \d\.\d+ PPP(?=\))", "", s)
        s = s if _es_re.search(r"\d", s) else h
        s = _es_re.sub(r"^The one on the offensive glass in their most-used five", "Their man on the offensive glass", s)
        out.append((_es_plain(s).rstrip(". "), _es_plain(todo).rstrip(". ")))
        if len(out) == n:
            break
    return out


def exec_summary(data_dir, best_player="", with_date=True):
    """The summary as data: {"title", "offense", "defense", "player", "line", "tendencies", "built", "path"}."""
    k = _es_pd.read_csv(_es_os.path.join(data_dir, "uww_ktv_keys.csv"))
    if k.empty:
        raise RuntimeError("No keys to victory on file: run the cell at the top first.")
    opp = str(k["opponent"].iloc[0])
    slug = _es_re.sub(r"[^A-Za-z0-9]+", "_", opp).strip("_")
    path = _es_os.path.join(data_dir, "scouting_briefs", f"scouting_brief_{slug}.html")
    if not _es_os.path.exists(path):
        raise RuntimeError(f"No finished brief for {opp} ({path}): run the cell at the top first.")
    with open(path, encoding="utf-8") as fh:
        doc = fh.read()
    # the name the brief itself uses ("UW-River Falls", "St. Norbert", "Gustavus") when it is part of the full one
    txt = _es_text(doc[doc.find('<div class="lcards ktv-cards">'):][:60000])
    w = opp.split()
    short = next((" ".join(w[:n]) for n in range(len(w) - 1, 0, -1) if _es_re.search(r"\b" + _es_re.escape(" ".join(w[:n])) + r"\b", txt)), opp)
    off, dfn = _es_keys(doc, "Offense")[:3], _es_keys(doc, "Defense")[:3]
    if not off and not dfn:
        raise RuntimeError("This brief has no Keys to Victory cards (a team-only report, FULL_BRIEF = False, doesn't).")
    who, line = _es_best_player(data_dir, opp, best_player)
    d = _es_pd.to_datetime(k["game_date"].iloc[0], errors="coerce") if with_date else None
    return {"title": f"Game plan summary: {short}" + (f" ({d.strftime('%a, %b')} {d.day})" if d is not None and _es_pd.notna(d) else ""),
            "offense": [(_es_plain(h), _es_stat(b)) for h, b in off], "defense": [(_es_plain(h), _es_stat(b)) for h, b in dfn],
            "player": who, "line": line, "tendencies": _es_tendencies(doc, who), "built": _es_os.path.getmtime(path), "path": path}


def show_exec_summary(job="brief", team="", best_player=""):
    """Show it under the cell, ready to copy into an email (the Copy button, or select it and Ctrl+C)."""
    from IPython.display import HTML, display
    if job == "analysis":
        slug = _es_re.sub(r"[^A-Za-z0-9]+", "_", str(team)).strip("_")
        roots = [globals().get("ANALYSIS_DIR"), r"F:\Backups\uwwmensbball_analysis", _es_os.path.join("..", "data_analysis")]
        dd = next((p for r in roots if r for p in [_es_os.path.join(str(r), slug)] if _es_os.path.exists(_es_os.path.join(p, "uww_ktv_keys.csv"))), None)
        if dd is None:
            raise RuntimeError(f"No finished analysis for {team}: run the cell at the top first.")
    else:
        dd = _es_os.path.join("..", "data")
    s = exec_summary(dd, best_player, with_date=(job != "analysis"))
    e = _es_html.escape
    li = lambda a, b: f"<li><b>{e(a)}.</b>{' ' + e(b[:1].upper() + b[1:]) + '.' if b else ''}</li>"      # noqa: E731
    ul = lambda x: "<ul style=\"margin:2px 0 12px 0\">" + "".join(x) + "</ul>"   # noqa: E731
    body = (f"<p style=\"margin:0 0 10px 0\"><b>{e(s['title'])}</b></p>"
            "<p style=\"margin:0\"><b>Offense: top 3 keys</b></p>" + ul(li(*x) for x in s["offense"])
            + "<p style=\"margin:0\"><b>Defense: top 3 keys</b></p>" + ul(li(*x) for x in s["defense"])
            + f"<p style=\"margin:0\"><b>Their best player: {e(s['player'])}</b> ({e(s['line'])})</p>" + ul(li(*x) for x in s["tendencies"]))
    js = ("var r=document.createRange();r.selectNodeContents(document.getElementById('uww-exec'));var g=window.getSelection();"
          "g.removeAllRanges();g.addRange(r);document.execCommand('copy');g.removeAllRanges();this.textContent='Copied';")
    display(HTML(f"<button onclick=\"{js}\" style=\"margin:4px 0 8px 0;padding:4px 12px\">Copy for email</button>"
                 "<div id=\"uww-exec\" style=\"background:#fff;color:#000;font-family:Calibri,Arial,sans-serif;font-size:11pt;"
                 f"line-height:1.35;max-width:760px;padding:10px 14px\">{body}</div>"))
    t = _es_pd.Timestamp(s["built"], unit="s", tz="UTC").tz_convert("America/Chicago")
    print(f"From the brief built {t.strftime('%b')} {t.day}, {t.strftime('%I:%M %p').lstrip('0')}: {_es_os.path.basename(s['path'])}")
    for end, n in (("Offense", len(s["offense"])), ("Defense", len(s["defense"])), ("tendencies", len(s["tendencies"]))):
        if n < 3:
            print(f"  Only {n} {end if end == 'tendencies' else end + ' key(s)'} in the brief.")
