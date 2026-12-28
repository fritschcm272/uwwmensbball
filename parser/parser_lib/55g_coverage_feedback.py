# 55g_coverage_feedback.py -- "Tagging Ball Screens Model Feedback": how good the ball-screen coverage model is, and 30 clips to check.
# Run from 55c, right before the clip videos are pushed (parser_models only: it needs the Tag model's inputs from 53).
#
# CONFIRMED CHANGE (requested 12/24: "I really want to work on getting the ball screen coverages to be accurate ... I want you
# to report to me how well it does, as well as create another collapsible section ... called "Tagging Ball Screens Model Feedback" that shows
# the 5 highest confidence of being accurate clips and the 5 lowest confidence of being accurate clips of ball screen
# possessions. Give me a way to export the results to feed this information into our models. I would like to do this every time
# parser_models is run."). Every parser_models run:
#   1. scores the coverage model on games it never learned from, against always guessing the usual coverage, by coverage and
#      by how sure it was (printed with "[coverage model]" and written to uww_coverage_model_history.csv);
#   2. picks the ball-screen clips with no coverage tagged that it is MOST and LEAST sure about (COVERAGE_FEEDBACK_CLIPS each),
#      makes their videos and writes <data>/model_feedback/coverage/feedback.json for the app;
#   3. learns from the answers saved there (53 _tm_feedback_answers) on the next run. A clip answered once is not shown again.
# These answers teach the model ONLY. They are not Film Tagging saves: no clip is marked tagged, no batch changes.
# CONFIRMED CHANGE (requested 12/24: "do steps 1 and 2"): (1) the coverage is also learned and scored as two questions -- what the
# man guarding the ball did, what the screener's man did (53 _tm_cov_parts) -- and the app asks for the two; (2) the coach can mark
# the moment of the screen on each clip ("screen_at", seconds into the clip), used by the close-ups (53c) and any later work.
# With TRAIN_MODELS = False only this small coverage model is refit (under a minute), so new answers and close-ups still count.

COVERAGE_FEEDBACK = globals().get("COVERAGE_FEEDBACK", True)
# CONFIRMED CHANGE (requested 12/27: "Yes, let's do that" -- 30 clips to check at a time instead of 10; the app shows them 10 a page)
COVERAGE_FEEDBACK_CLIPS = int(globals().get("COVERAGE_FEEDBACK_CLIPS", 15))      # clips at each end
# CONFIRMED CHANGE (requested 12/24: "let's continue now that we did steps 1 and 2"): the model can only learn what happened AT the
# screen once it knows when the screen was, and 10 marks a run is too slow (the study we follow had 340). So the clips whose
# coverage is ALREADY tagged are offered too, only to mark the moment -- the tag is shown, nothing is tagged again and no Film
# Tagging batch is opened. This many wait in the app at a time (0 = off); marked ones are replaced on the next run.
# CONFIRMED CHANGE (requested 12/24: "Let's make it COVERAGE_MARK_CLIPS = 100 right away and then I'll have him go through all 100")
COVERAGE_MARK_CLIPS = int(globals().get("COVERAGE_MARK_CLIPS", 100))
_CFB_FIELD = "ball_screen_coverage"
_CFB_BS_RX = re.compile(r"P&R|Pick and Pop", re.I)


def _cfb_ball_screen(src):
    """The clips with a ball screen in them: Synergy says so, or a coach tagged a Ball Screen action."""
    out = src["synergy_string"].fillna("").astype(str).str.contains(_CFB_BS_RX)
    for c in ("primary_action", "play_actions"):
        if c in src.columns:
            out |= src[c].fillna("").astype(str).str.contains(r"ball ?screen", case=False, regex=True)
    # a dead-ball clip (no shot, no turnover) is not a possession to grade
    return out & ~src["synergy_string"].fillna("").astype(str).str.contains("Non Possession|No Violation", case=False, regex=True)


def _cfb_score_tables(y, p, c):
    """(by coverage, by how sure it was) from the held-out predictions."""
    ok = p == y
    by = []
    for cov, n in y.value_counts().items():
        i, j = y == cov, p == cov
        miss = p[i & ~ok].value_counts()
        by.append({"coverage": cov, "tagged": int(n), "found": int((i & ok).sum()),
                   "found_pct": round(100 * float(ok[i].mean())), "said": int(j.sum()),
                   "said_right_pct": round(100 * float(ok[j].mean())) if j.any() else None,
                   "mixed_up_with": (f"{miss.index[0]} ({int(miss.iloc[0])})" if len(miss) else "")})
    bands = []
    for lo, hi, lab in ((0, .4, "under 40%"), (.4, .5, "40-49%"), (.5, .6, "50-59%"), (.6, .75, "60-74%"), (.75, 1.01, "75% or more")):
        i = (c >= lo) & (c < hi)
        if i.any():
            bands.append({"sure": lab, "clips": int(i.sum()), "right_pct": round(100 * float(ok[i].mean()))})
    return by, bands


def _cfb_best(X, sets, y):
    """The inputs and strength that read y best on games held out -> (set, C, predictions, confidences) or None."""
    out, top = None, -1.0
    for nm, cl in sets.items():
        for cv in TAG_MODEL_C_OPTIONS:
            globals()["TAG_MODEL_C"] = cv
            p, c, _ = _tm_score(X[cl], y, _tm_groups, None)
            s = p.notna() & y.notna()
            a = float((p[s] == y[s]).mean()) if s.any() else -1.0
            if s.any() and (out is None or a > top + 0.005):            # a tie keeps the simpler one
                out, top = (nm, cv, p, c), a
    return out


_CFB_PARTS = (("on_ball", "His defender (guarding the ball)"), ("big", "Other defender (guarding the screener)"))


def _cfb_parts(X, sets, one, answers, key):
    """The two questions, each learned and scored on its own -> [(row for the app, how to predict it)]."""
    det = _tm_src["coverage_detail"] if "coverage_detail" in _tm_src.columns else pd.Series(None, index=_tm_src.index, dtype=object)
    rx = re.compile(r"(?:^|\| )(?:Ball Screen|DHO|Get|Double Drag):\s*([^(|]+)")
    val = {"on_ball": {}, "big": {}}
    for i in _tm_src.index:
        if pd.isna(one[i]) and key[i] not in answers:
            continue
        a = answers.get(key[i]) or {}
        tags = [v.strip() for v in rx.findall(det[i])] if isinstance(det[i], str) and pd.notna(one[i]) else []
        on, big = _tm_cov_parts([a.get("on_ball"), a.get("big")] + tags + [one[i] if pd.notna(one[i]) else None])
        val["on_ball"][i], val["big"][i] = on, big
    out = []
    for k, lab in _CFB_PARTS:
        y = pd.Series(val[k], dtype=object).reindex(_tm_src.index).where(~_tm_excl & ~_tm_valid).astype(object)
        vc = y.value_counts()
        y = y.where(y.isin(vc[vc >= TAG_MODEL_MIN_CLASS_EXAMPLES].index))
        if y.notna().sum() < TAG_MODEL_MIN_TRAIN_ROWS or y.dropna().nunique() < 2:
            continue
        b = _cfb_best(X, sets, y)
        if b is None:
            continue
        nm, cv, p, c = b
        s = p.notna() & y.notna()
        usual = y[s].value_counts().index[0]
        by, _ = _cfb_score_tables(y[s], p[s], c[s].astype(float))
        out.append(({"key": k, "label": lab, "accuracy_pct": round(100 * float((p[s] == y[s]).mean())), "usual": usual,
                     "baseline_pct": round(100 * float((y[s] == usual).mean())), "clips_scored": int(s.sum()), "by": by,
                     "learned_from": nm}, (nm, cv, y)))
    return out


def _cfb_checked(answers):
    """How the coaches judged earlier feedback clips: {"high": [right, judged], "low": [right, judged]}."""
    out = {"high": [0, 0], "low": [0, 0]}
    for a in answers.values():
        g = a.get("group")
        if g in out and a.get("verdict") in ("right", "wrong"):
            out[g][1] += 1
            out[g][0] += a["verdict"] == "right"
    return out


def _cfb_clip(i, key, folder):
    """The clip's video in folder and what the app shows about it -> dict, or None when there is no video."""
    r = _tm_src.loc[i]
    files = [f for f in str(r.get("track_files") if pd.notna(r.get("track_files")) else "").split(";") if f] or \
            [f for f in str(r.get("frame_files") if pd.notna(r.get("frame_files")) else "").split(";") if f]
    fid = hashlib.sha1(key[i].encode("utf-8")).hexdigest()[:12]
    try:
        vid = _pr_clip_cached(files, [], None, os.path.join(folder, f"clip_{fid}"))
    except Exception as _ce:
        print(f"  [coverage model] a clip's video was not made ({type(_ce).__name__}: {_ce})")
        vid = None
    if not vid or not str(vid).endswith(".mp4"):
        return None                                           # no video: nothing to check it from
    clk = pd.to_numeric(r.get("time_remaining_seconds"), errors="coerce")
    url, pos = _pr_synergy(r)
    return {"clip_key": key[i], "clip": vid,
            "poster": (f"clip_{fid}_poster.jpg" if os.path.exists(os.path.join(folder, f"clip_{fid}_poster.jpg")) else None),
            "game": f"{str(r.get('game_date'))[:10]}|{r.get('game_code')}",
            "clip_number": (int(r["clip_number"]) if pd.notna(r.get("clip_number")) else None),
            "clock": (f"{r.get('period', '')} {int(clk // 60)}:{int(clk % 60):02d}" if pd.notna(clk) else ""),
            "offense": (str(r.get("offense_team")) if pd.notna(r.get("offense_team")) else ""),
            "defense": (str(r.get("defense_team")) if pd.notna(r.get("defense_team")) else ""),
            "synergy": str(r.get("synergy_string") or ""), "synergy_url": url, "synergy_pos": (int(pos) if pd.notna(pos) else None)}


def _cfb_to_mark(y, key, marks, film):
    """Clips with a coverage tagged and no marked screen, taking the coverages in turn, newest game first -> [(index, tag)].
    CONFIRMED CHANGE (12/27, after the first 30 marks): every coverage came from one or two games (all the Jams from one gym), so the model could
    not be tested on a coverage in a game it hadn't seen. The turn is now per coverage AND game. The old small film (Oshkosh @ Whitewater, 1/3:
    560 wide, 4 pictures a second) is left out: players can't be told apart there."""
    day = pd.to_datetime(_tm_src["game_date"], errors="coerce").fillna(pd.Timestamp("2000-01-01"))
    want = y.notna() & ~key.isin(set(marks)) & ~key.duplicated() & film
    if "track_files" in _tm_src.columns:
        want &= ~_tm_src["track_files"].fillna("").astype(str).str.contains("/track1024|/track640", regex=True)
    o = pd.DataFrame({"cov": y[want], "day": day[want]}).sort_values("day", ascending=False, kind="stable")
    o["game"] = _tm_src.loc[o.index, "game_code"].astype(str) + o["day"].astype(str)
    o["nth"] = o.groupby(["cov", "game"]).cumcount()
    o = o.sort_values("nth", kind="stable")
    o["turn"] = o.groupby("cov").cumcount()
    det = _tm_src["coverage_detail"] if "coverage_detail" in _tm_src.columns else pd.Series(None, index=_tm_src.index, dtype=object)
    rx = re.compile(r"(?:^|\| )(Ball Screen|DHO|Get|Double Drag):\s*([^(|]+)")
    out = []
    for i in o.sort_values("turn", kind="stable").index:
        t = rx.findall(det[i]) if isinstance(det[i], str) else []
        out.append((i, " + ".join(dict.fromkeys(f"{b.strip()}" + ("" if a == "Ball Screen" else f" ({a})") for a, b in t)) or str(y[i])))
    return out


def _cfb_positions(big, key):
    """How far the screener's man stood from the ball when the screen was set, by coverage, from the coach's two clicks (53c
    screen_men_matrix), and whether that distance alone tells a High Hedge in games it never learned from -> dict or None."""
    raw = globals().get("_sm_raw") or {}
    i = [k for k in _tm_src.index if raw.get(key[k]) is not None and pd.notna(big.get(k)) and np.isfinite(raw[key[k]][0])]
    if len(i) < 8:
        return None
    d = pd.DataFrame({"big": [str(big[k]) for k in i], "gap": [raw[key[k]][0] for k in i], "game": [str(_tm_groups[k]) for k in i]})
    by = [{"coverage": c, "clips": int(len(g)), "gap": round(float(g["gap"].median()), 1)} for c, g in d.groupby("big")]
    hh, right = d["big"].eq("High Hedge"), 0
    for g in d["game"].unique():
        a = d["game"].ne(g)
        if not a.any():
            continue
        cut = max((((d["gap"][a] < t) == hh[a]).mean(), -t) for t in np.arange(.5, 3.05, .1))
        right += int(((d["gap"][~a] < -cut[1]) == hh[~a]).sum())
    n = len(d)
    return {"clips": n, "by": sorted(by, key=lambda r: r["gap"]), "hedge_right_pct": round(100 * right / n),
            "hedge_baseline_pct": round(100 * max(hh.mean(), 1 - hh.mean()))}


def coverage_feedback():
    need = ("_tm_X", "_tm_src", "_tm_lab", "_tm_groups", "_tm_sets", "_tm_keys", "_tm_valid", "_tm_excl", "_tm_hold")
    if not all(k in globals() for k in need) or len(globals()["_tm_X"]) != len(_tm_src):
        return False
    t0 = time.time()
    # (12/24) with the close-ups of the screen (53c), when 53 made them this run
    _tm_X, _tm_sets = globals().get("_tm_cov_X"), globals().get("_tm_cov_sets")
    if _tm_X is None or _tm_sets is None or len(_tm_X) != len(_tm_src):
        _tm_X, _tm_sets = globals()["_tm_X"], globals()["_tm_sets"]
    col = TAG_MODEL_TARGETS[_CFB_FIELD]
    y = _tm_lab[col].where(~_tm_excl & ~_tm_valid).astype(object)
    vc = y.value_counts()
    y = y.where(y.isin(vc[vc >= TAG_MODEL_MIN_CLASS_EXAMPLES].index))
    n_lab = int(y.notna().sum())
    if n_lab < TAG_MODEL_MIN_TRAIN_ROWS or y.dropna().nunique() < 2:
        print(f"  [coverage model] not enough coverages tagged to learn from yet ({n_lab})", flush=True)
        return False
    # ---- the settings: the ones 53 just picked, else the last ones picked
    keep = os.path.join(TAG_MODEL_DIR, "coverage_feedback_settings.json")
    best = (globals().get("_tm_best_by_field") or {}).get(_CFB_FIELD)
    if best:
        name, cval, p, c = best
        try:
            with open(keep, "w", encoding="utf-8") as fh:
                json.dump({"set": name, "c": cval}, fh)
        except OSError:
            pass
    else:
        # (12/24) no retraining this run: this one small model still compares its inputs (~30 s), so close-ups of the screen made
        # since -- and answers saved since -- are used as soon as they help
        best = _cfb_best(_tm_X, _tm_sets, y)
        if not best:
            print("  [coverage model] nothing could be scored (coverages from one game only)", flush=True)
            return False
        name, cval, p, c = best
    s = p.notna() & y.notna()
    if not s.any():
        print("  [coverage model] nothing could be scored (coverages from one game only)", flush=True)
        return False
    acc = 100 * float((p[s] == y[s]).mean())
    usual = y[s].value_counts().index[0]
    base = 100 * float((y[s] == usual).mean())
    by, bands = _cfb_score_tables(y[s], p[s], c[s].astype(float))
    answers = _tm_feedback_answers()
    chk = _cfb_checked(answers)
    bs = _cfb_ball_screen(_tm_src)
    skip = _tm_src["skipped"].astype(str).str.lower().eq("true") if "skipped" in _tm_src.columns else pd.Series(False, index=_tm_src.index)
    if "exhibition" in _tm_src.columns:
        skip |= _tm_src["exhibition"].astype(str).str.lower().isin(["true", "1"])
    no_cov = bs & _tm_lab[col].isna() & ~skip
    dq = _tm_src["decode_quality"].astype(str) if "decode_quality" in _tm_src.columns else pd.Series("", index=_tm_src.index)
    n_gap = int((no_cov & ~dq.isin(["Untagged", "Needs review", "nan", "None", ""])).sum())
    lift = float(globals().get("TAG_TRUST_MIN_LIFT", 5))
    state = ("good enough to suggest" if acc - base >= lift else "not good enough to suggest yet")
    # ---- the report
    print(f"  [coverage model] ball-screen coverage: {acc:.0f}% right on {int(s.sum())} clips from games it never learned from; "
          f"always guessing \"{usual}\" gets {base:.0f}% -- {state} (learned from: {name})", flush=True)
    print("  [coverage model]   by coverage: " + "; ".join(
        f"{r['coverage']} {r['found']} of {r['tagged']}" for r in by), flush=True)
    print("  [coverage model]   by how sure it was: " + "; ".join(
        f"{b['sure']}: {b['right_pct']}% right on {b['clips']}" for b in bands), flush=True)
    key = _tm_keys.map(_tm_fb_key)
    try:
        parts = _cfb_parts(_tm_X, _tm_sets, _tm_lab[col], answers, key)
    except Exception as _pe:
        parts = []
        print(f"  !! [coverage model] the two questions were not scored ({type(_pe).__name__}: {_pe})", flush=True)
    for q, _ in parts:
        print(f"  [coverage model]   {q['label'].lower()}: {q['accuracy_pct']}% right on {q['clips_scored']} clips, always guessing "
              f"\"{q['usual']}\" {q['baseline_pct']}% (" + "; ".join(f"{r['coverage']} {r['found']} of {r['tagged']}" for r in q["by"]) + ")", flush=True)
    marks = _tm_screen_marks()
    n_mark = sum(v is not None for v in marks.values())
    if n_mark:
        print(f"  [coverage model]   {n_mark} clip(s) have the moment of the screen marked by a coach", flush=True)
    pos_ = None
    try:
        big_y = next((z[2] for q, z in parts if q["key"] == "big"), None)
        pos_ = _cfb_positions(big_y, key) if big_y is not None else None
    except Exception as _poe:
        print(f"  !! [coverage model] player positions were not scored ({type(_poe).__name__}: {_poe})", flush=True)
    if pos_:
        print(f"  [coverage model]   other defender (guarding the screener) to the ball when the screen is set ({pos_['clips']} marked clips, in player heights): "
              + ", ".join(f"{r['coverage']} {r['gap']} ({r['clips']})" for r in pos_["by"])
              + f"; High Hedge or not from that alone: {pos_['hedge_right_pct']}% right in unseen games, always the usual answer {pos_['hedge_baseline_pct']}%", flush=True)
    if chk["high"][1] or chk["low"][1]:
        print("  [coverage model]   coaches' feedback so far: most sure clips "
              f"{chk['high'][0]} of {chk['high'][1]} right, least sure clips {chk['low'][0]} of {chk['low'][1]} right", flush=True)
    print(f"  [coverage model]   {n_lab} coverages to learn from; {n_gap} ball screens in tagged plays still have no coverage", flush=True)
    # ---- the clips
    globals()["TAG_MODEL_C"] = cval
    cols = _tm_sets[name]
    tr = y.notna() & ~_tm_hold
    m = _tm_pipeline(_tm_X[cols]).fit(_tm_X.loc[tr, cols], y[tr])
    cand = no_cov & ~key.isin(set(answers)) & ~key.duplicated()
    has = lambda c_: (_tm_src[c_].fillna("").astype(str).str.len() > 0) if c_ in _tm_src.columns else pd.Series(False, index=_tm_src.index)
    film = has("track_files") | has("frame_files")
    cand &= film
    if "closeup" in name and "has_closeup" in _tm_X.columns:      # it reads the close-ups: only clips that have them
        cand &= _tm_X["has_closeup"].eq(1)
    clips, dest = [], os.path.join(_pr_app_dir(), "model_feedback", "coverage")
    tmp = tempfile.mkdtemp(prefix="play_tag_coverage_feedback_")
    try:
        if cand.any():
            pr = m.predict_proba(_tm_X.loc[cand, cols])
            top = np.sort(pr, axis=1)[:, ::-1]
            o = np.argsort(-pr, axis=1)
            pred = pd.DataFrame({"pred": m.classes_[o[:, 0]], "conf": top[:, 0], "second": m.classes_[o[:, 1]],
                                 "second_conf": top[:, 1]}, index=_tm_src.index[cand])
            used = set()
            # (12/27) with 15 at each end, the "most sure" ones came out all Switch: no more than a third of a group with the same guess, unless
            # there aren't enough others
            for group, asc in (("high", False), ("low", True)):
                got, same = 0, {}
                o_ = pred.sort_values("conf", ascending=asc, kind="stable").head(40 * COVERAGE_FEEDBACK_CLIPS)
                for i, r_, last_ in [(i, r_, False) for i, r_ in o_.iterrows()] + [(i, r_, True) for i, r_ in o_.head(12 * COVERAGE_FEEDBACK_CLIPS).iterrows()]:
                    if got >= COVERAGE_FEEDBACK_CLIPS:
                        break
                    if i in used or (not last_ and same.get(r_["pred"], 0) >= max(2, COVERAGE_FEEDBACK_CLIPS // 3)):
                        continue
                    x_ = _cfb_clip(i, key, tmp)
                    if x_ is None:
                        continue
                    used.add(i)
                    got += 1
                    same[r_["pred"]] = same.get(r_["pred"], 0) + 1
                    clips.append({**x_, "group": group, "rank": got, "pred": str(r_["pred"]), "conf": round(float(r_["conf"]), 3),
                                  "second": str(r_["second"]), "second_conf": round(float(r_["second_conf"]), 3)})
        # the two questions, answered for the clips shown
        at = {key[i]: i for i in (_tm_src.index[cand] if clips else [])}
        for q, (nm_, cv_, y_) in parts if clips else []:
            globals()["TAG_MODEL_C"] = cv_
            t_ = y_.notna() & ~_tm_hold
            m_ = _tm_pipeline(_tm_X[_tm_sets[nm_]]).fit(_tm_X.loc[t_, _tm_sets[nm_]], y_[t_])
            pr_ = m_.predict_proba(_tm_X.loc[[at[x_["clip_key"]] for x_ in clips], _tm_sets[nm_]])
            for x_, z_ in zip(clips, pr_):
                x_[q["key"]] = {"pred": str(m_.classes_[z_.argmax()]), "conf": round(float(z_.max()), 3)}
        # the clips to mark the screen on
        to_mark, left, tm_ = [], _cfb_to_mark(y, key, marks, film) if COVERAGE_MARK_CLIPS > 0 else [], time.time()
        for i, tag in left:
            if len(to_mark) >= COVERAGE_MARK_CLIPS or time.time() - tm_ > 2400:     # at most 40 minutes of making videos
                break
            x_ = _cfb_clip(i, key, tmp)
            if x_ is not None:
                to_mark.append({**x_, "tag": tag})
        if left:
            print(f"  [coverage model] {len(to_mark)} tagged clip(s) ready to have the screen marked ({len(left)} not marked yet)", flush=True)
        now = pd.Timestamp.now(tz="UTC")
        std = list(dict.fromkeys(list(vc.index[vc >= 3]) + ["Over", "Under", "Switch", "Drop", "High Hedge", "Flat Hedge", "Jam", "Ice"]))
        doc = {"kind": "coverage_feedback", "run": now.strftime("%Y%m%d_%H%M%S"), "built": now.isoformat(timespec="seconds"),
               "accuracy_pct": round(acc), "baseline_pct": round(base), "usual": usual, "clips_scored": int(s.sum()),
               "labels": n_lab, "no_coverage": n_gap, "good_enough": bool(acc - base >= lift), "min_lift": lift, "learned_from": name,
               "parts": [q for q, _ in parts], "positions": pos_, "screens_marked": n_mark, "to_mark": to_mark, "to_mark_left": len(left), "by_coverage": by, "by_confidence": bands, "checked": chk, "options": std, "clips": clips}
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(os.path.join(tmp, "feedback.json"), "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=1, default=str)
        if os.path.isdir(dest):
            shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(tmp, dest, dirs_exist_ok=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # ---- one row a run, so the app can show whether it is getting better
    hp = os.path.join(_pr_app_dir(), "uww_coverage_model_history.csv")
    try:
        old = pd.read_csv(hp) if os.path.exists(hp) else pd.DataFrame()
        pd.concat([old, pd.DataFrame([{"run_at": doc["built"], "accuracy_pct": doc["accuracy_pct"], "baseline_pct": doc["baseline_pct"],
                                       "clips_scored": doc["clips_scored"], "labels": n_lab, "no_coverage": n_gap,
                                       "high_right": chk["high"][0], "high_checked": chk["high"][1], "low_right": chk["low"][0],
                                       "low_checked": chk["low"][1], "screens_marked": n_mark,
                                       **{f"{q['key']}_{z}": q[z] for q, _ in parts for z in ("accuracy_pct", "baseline_pct")}}])], ignore_index=True).to_csv(hp, index=False)
    except Exception as _he:
        print(f"  [coverage model] history not written ({type(_he).__name__}: {_he})")
    print(f"  [coverage model] {len(clips)} clip(s) to check in the app: Analytics > Film Tagging > Tagging Ball Screens Model Feedback, at the "
          f"bottom ({time.time() - t0:.0f} s)", flush=True)
    return bool(clips or to_mark)


import hashlib
import numpy as np

_cfb_made = False
if COVERAGE_FEEDBACK and globals().get("RUN_TAG_MODEL") and globals().get("_PARSER_MODE", "models") in ("models", None, ""):
    try:
        _cfb_made = coverage_feedback()
    except Exception as _e:
        print(f"  !! [coverage model] Tagging Ball Screens Model Feedback skipped: {type(_e).__name__}: {_e}", flush=True)
