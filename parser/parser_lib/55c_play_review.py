# 55c_play_review.py -- code for the notebook section "Play review"
# Runs inside the notebook via run_section("55c_play_review"); its settings are in that notebook cell.

# --- Play review: the player checks and the Title review together, on the next 5 unreviewed plays per game ------------------------
# CONFIRMED CHANGE (requested: "combine the player-number review and the Title review into one file and do both at the
# same time; only 20 plays per game, a random set -- a different 20 when I run it again; a 'wrong team' option; and a
# gif of the play, the clip, or a link to Synergy").
#
# One review per game and run, in the Streamlit app (package: <data>/play_review/<game>/review.json + media; no review.html
# any more). For each of the 20 plays:
#   * an animated GIF of the play -- the tracking frames at real speed, every player's box and assigned number drawn on;
#   * a link to the game on Synergy with the clip's number and where it starts in the game video;
#   * the START and END pictures with a row per box: correct / really <player on his team> / really <player on the OTHER
#     team> / wrong team (don't know who) / not a player;
#   * the Title review: the coach's Title, the automatic Title (held-out for tagged plays) and right / wrong / can't tell
#     per field, with a box for the right answer.
# The app's Save commits the answers as <data>/play_review_saves/*.json (Titles and player checks are saved separately);
# the parser reads that folder next run (player checks -> certain names, "wrong team" moves the player to the other team;
# Title answers -> scored, and labels for the Tag model on untagged plays).
import os
import re
import shutil
import glob
import sys
import json
import random
import subprocess
import tempfile
import time
import datetime as _pr_dt     # NOT "import datetime": the notebook's datetime is the class (section 01)
import html as _pr_html
import pandas as pd
import numpy as np
from PIL import Image


# ---- helpers moved here from the retired "Validation pictures" and "Auto-Title review" sections ------------------
# CONFIRMED CHANGE (requested: clean up -- the Play review replaced both pages). The Play review used these from
# those two sections; they live here now, unchanged, so both sections (cells and files) could be removed.

def _pr_pkg_stale(doc, g):
    """An open review package whose player pictures don't match the current tracking: a picture's frame isn't one of the
    game's tracking frames any more, or it isn't the clip's naming frame (track_name_frame)."""
    try:
        cur, nf = {}, {}
        for _, r in g.iterrows():
            fl = [f for f in str(r.get("track_files") or "").split(";") if f]
            if fl:
                cur[str(r.get("clip_number"))] = fl
                v = pd.to_numeric(r.get("track_name_frame"), errors="coerce")
                if pd.notna(v) and 0 <= int(v) < len(fl):
                    nf[str(r.get("clip_number"))] = fl[int(v)]
        for p in doc.get("plays", []):
            for pic in p.get("pictures") or []:
                ff = pic.get("frame_file")
                fl = cur.get(str(p.get("clip_number")))
                if not ff or fl is None:
                    continue
                if ff not in fl:
                    return True
                want = nf.get(str(p.get("clip_number")))
                if pic.get("which") == "frame" and want and ff != want and not pic.get("alt_frame"):
                    return True
        # CONFIRMED BUG (fixed; the Wheaton @ North Park player check kept offering "really #? Jerome Smith" and "really #?
        # Jr." after the name fix). An open review with nothing saved is never rebuilt, so it kept the fives it was built
        # with. It is now also rebuilt when a play's two fives no longer match today's lineups (nothing on it is saved, so
        # nothing is lost).
        fives = {str(r.get("clip_number")): {"offense": _trk_five(r.get("offense_lineup")),
                                             "defense": _trk_five(r.get("defense_lineup"))} for _, r in g.iterrows()}
        for p in doc.get("plays", []):
            if "teams" not in p:                       # built before the team codes in the dropdown (see "teams" below)
                return True
            now = fives.get(str(p.get("clip_number")))
            was = p.get("five")
            if now is not None and isinstance(was, dict) and any(
                    sorted(was.get(sd) or []) != sorted(now[sd]) for sd in ("offense", "defense")):
                return True
        # CONFIRMED BUG (fixed; "there was not 1 player named in the player number tracking for the next set of clips for the
        # Wheaton game"). The open batch was built by a run with jersey numbers off (names on 2 of 199 boxes); the next run read
        # the numbers and named most players, but an open batch with nothing saved was never rebuilt, so the app kept the
        # blank boxes. It is now rebuilt when tracking's names for its boxes have changed (nothing in it is saved -- nothing lost).
        pt_ = globals().get("player_tracks")
        if isinstance(pt_, pd.DataFrame) and not pt_.empty and {"clip_key", "track"} <= set(pt_.columns):
            tck = {str(r.get("clip_number")): r.get("track_clip_key") for _, r in g.iterrows()}
            want = {tck.get(str(p.get("clip_number"))) for p in doc.get("plays", [])} - {None}
            by = {ck: grp for ck, grp in pt_[pt_["clip_key"].isin(want)].groupby("clip_key")}
            for p in doc.get("plays", []):
                grp = by.get(tck.get(str(p.get("clip_number"))))
                if grp is None:
                    continue
                cur = {int(rr["track"]): (rr.get("name") if isinstance(rr.get("name"), str) else None,
                                          rr.get("guess_name") if isinstance(rr.get("guess_name"), str) else None)
                       for rr in grp.to_dict("records") if pd.notna(pd.to_numeric(rr.get("track"), errors="coerce"))}
                for pic in p.get("pictures") or []:
                    for b in pic.get("boxes") or []:
                        if b.get("track") is None:
                            continue
                        if int(b["track"]) not in cur or cur[int(b["track"])][0] != b.get("name"):
                            return True
                        # requested ("do all 3"): an unnamed box's suggestion ("looks like ...") changed -- rebuilt too
                        if b.get("name") is None and cur[int(b["track"])][1] != b.get("hidden_guess"):
                            return True
    except Exception:
        return False
    return False


# CONFIRMED BUG (fixed; "Fix Beloit's Player Number Tracking check is empty again"): on a new game tracking can't split the
# people into teams yet ("Teams by jersey color: no -- no anchors"), so every track of Beloit@Carroll clip 1 had NO side.
# Pictures and boxes only took offense / defense tracks, so the check was built with no picture and no boxes -- and the
# coach checks that would teach the team colors could never be made. A clip where no track has a side now shows every
# track as side "unknown" (the dropdown lists both teams; the coach's names then tell tracking which color is which).
_PR_SIDES = ("offense", "defense", "unknown")


def _val_frame_pick(tr_rows, lo, hi, prefer_late=False):
    """The frame in [lo, hi] where the most players are visible (ties -> the earliest, or the latest)."""
    count = {}
    for r in tr_rows:
        if r.get("side") not in _PR_SIDES:
            continue
        for p in _trk_json.loads(r["path"]):
            t = int(p[0])
            if lo <= t <= hi:
                count[t] = count.get(t, 0) + 1
    if not count:
        return None
    return max(count, key=lambda t: (count[t], t if prefer_late else -t))


def _val_font(size):
    from PIL import ImageFont
    for f in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def _val_draw(img_path, boxes, header_lines, out_path, scale=1.6, grid=None):
    """Picture enlarged (scale), bigger font, labels that would overlap stacked upward with a line to their box.
    grid = (columns, rows): faint lines with letters across the top and numbers down the left, so a coach can name the
    square at the feet of a player who has NO box (the app's "Players with no box")."""
    from PIL import Image, ImageDraw
    im = Image.open(img_path).convert("RGB")
    W, H = im.size
    im = im.resize((int(W * scale), int(H * scale)), Image.LANCZOS)
    fh, fl = _val_font(18), _val_font(17)
    head_h = 24 * len(header_lines) + 10
    canvas = Image.new("RGB", (im.size[0], im.size[1] + head_h), (20, 20, 20))
    canvas.paste(im, (0, head_h))
    d = ImageDraw.Draw(canvas)
    for n_, line in enumerate(header_lines):
        d.text((8, 5 + 24 * n_), line, fill=(255, 255, 255), font=fh)
    if grid:
        _gc, _gr = int(grid[0]), int(grid[1])
        _cw, _rh = im.size[0] / _gc, im.size[1] / _gr
        _gcol = (255, 255, 120)
        for c_ in range(1, _gc):
            for yy in range(head_h, canvas.size[1], 14):                # dotted, so it doesn't hide anyone
                d.line([(c_ * _cw, yy), (c_ * _cw, min(yy + 5, canvas.size[1]))], fill=_gcol, width=1)
        for r_ in range(1, _gr):
            for xx in range(0, canvas.size[0], 14):
                d.line([(xx, head_h + r_ * _rh), (min(xx + 5, canvas.size[0]), head_h + r_ * _rh)], fill=_gcol, width=1)
        _fg = _val_font(15)
        for c_ in range(_gc):
            for r_ in range(_gr):
                tag_ = f"{chr(65 + c_)}{r_ + 1}"
                d.rectangle([c_ * _cw + 2, head_h + r_ * _rh + 2, c_ * _cw + 30, head_h + r_ * _rh + 20], fill=(0, 0, 0))
                d.text((c_ * _cw + 4, head_h + r_ * _rh + 3), tag_, fill=_gcol, font=_fg)
    placed = []                                            # label rectangles already drawn
    for b in sorted(boxes, key=lambda b: b["box"][1]):     # top-most players first
        x1, y1, x2, y2 = [c * scale for c in b["box"]]
        y1 += head_h
        y2 += head_h
        col = {"offense": (255, 150, 0), "defense": (60, 170, 255)}.get(b["side"], (150, 150, 150))
        if b["guess"]:
            for yy in range(int(y1), int(y2), 10):
                d.line([(x1, yy), (x1, min(yy + 5, y2))], fill=col, width=3)
                d.line([(x2, yy), (x2, min(yy + 5, y2))], fill=col, width=3)
            for xx in range(int(x1), int(x2), 10):
                d.line([(xx, y1), (min(xx + 5, x2), y1)], fill=col, width=3)
                d.line([(xx, y2), (min(xx + 5, x2), y2)], fill=col, width=3)
        else:
            d.rectangle([x1, y1, x2, y2], outline=col, width=1 if not b["label"] else 4)
        tag = f"{b['id']}  {b['label']}" if b["label"] else b["id"]
        tw = int(d.textlength(tag, font=fl)) + 10
        th = 22
        lx, ly = x1, y1 - th - 2
        # move up until it no longer overlaps an earlier label
        for _ in range(12):
            if not any(lx < px2 and lx + tw > px1 and ly < py2 and ly + th > py1 for px1, py1, px2, py2 in placed):
                break
            ly -= th + 2
        ly = max(head_h, ly)
        placed.append((lx, ly, lx + tw, ly + th))
        if ly + th < y1 - 2:
            d.line([(lx + 6, ly + th), (x1 + 6, y1)], fill=col, width=2)
        d.rectangle([lx, ly, lx + tw, ly + th], fill=col if b["label"] else (90, 90, 90))
        d.text((lx + 5, ly + 2), tag, fill=(0, 0, 0) if b["label"] else (235, 235, 235), font=fl)
    canvas.save(out_path, quality=90)


_TR_FIELDS = [("situation", "Situation"), ("formation", "Formation"), ("play_call", "Play call"),
              ("play_call_sub", "Play call subcategory"),      # (12/2) requested: "Twins" + "Left", "Ram" + "15"
              ("primary_action", "Main action"), ("defense", "Defense"), ("press", "Press"),
              ("ball_screen_coverage", "Ball-screen coverage"), ("offball_coverage", "Off-ball coverage"),
              ("screener", "Screener"), ("screen_defender", "Screen defender")]


def _tr_val(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    s = str(v).strip()
    return None if s in ("", "None", "nan") else s


def _tr_same(a, b):
    norm = lambda x: re.sub(r"[^a-z0-9#]+", "", str(x).lower())
    return norm(a) == norm(b)


def _tr_auto(r, f, tagged):
    """The automatic answer for one field: (value, confidence, note)."""
    v, c, note = _tr_auto_raw(r, f, tagged)
    # CONFIRMED CHANGE (requested: "it should not be autofilling the formation and play call when the situation was
    # autofilled with 'Transition'. And that should be coming from the Synergy play information"). Transition comes from
    # Synergy's play type ("... > Transition > ..."): then Situation = Transition (sure) and Formation / Play call get NO
    # automatic answer. The model's own "Transition" guess on a play Synergy doesn't call transition isn't offered.
    if f in ("situation", "formation", "play_call"):
        _tr_syn = bool(re.search(r">\s*Transition\s*>", str(r.get("synergy_string") or ""), re.I))
        if f == "situation":
            if _tr_syn:
                return "Transition", 1.0, "from Synergy's play type"
            if v is not None and str(v).strip().lower() == "transition":
                return None, None, ""
        elif _tr_syn:
            return None, None, "transition (Synergy): no set"
    # CONFIRMED CHANGE (requested: never just "Motion" -- recommendation 5). The Play call model isn't better than always
    # picking "Motion" yet, so a bare "Motion" guess tells the coach nothing: it's only offered WITH the predicted Main
    # action ("likely Ball-screen Motion -- Main action: Ball Screen"); with no Main action guess, no play call is offered.
    # CONFIRMED CHANGE (Tag model retargeted to the Motion type): the model now answers e.g. "Screen Motion". The play call
    # offered stays "Motion" (what the coaches tag; the action says which), with the type as the note.
    # (CONFIRMED CHANGE, requested: play calls stay what the coaches tagged -- a predicted name is offered as it is, no
    # longer turned into "Motion" + a family note)
    if f == "play_call" and v is not None and str(v).strip().lower() == "motion":
        pa = _tr_auto_raw(r, "primary_action", tagged)[0]
        if not pa:
            return None, None, ""
        fam = _pl_motion_family([pa])[0] if "_pl_motion_family" in globals() else None
        fam = f"{fam} Motion" if fam and fam != "other" else "Motion"
        return v, c, f"likely {fam} -- Main action: {pa}"
    return v, c, note


def _tr_auto_raw(r, f, tagged):
    if tagged:
        v, c = _tr_val(r.get(f"heldout_{f}")), r.get(f"heldout_{f}_conf")
        if v is None and _tr_val(r.get(f"pred_{f}")) is not None:
            return None, None, "held-out answer not available until the Tag model retrains"
        return v, (float(c) if pd.notna(c) else None), ""
    v, c = _tr_val(r.get(f"pred_{f}")), r.get(f"pred_{f}_conf")
    return v, (float(c) if pd.notna(c) else None), ""


# CONFIRMED BUG (fixed; Film Tagging in the app: every dropdown -- Situation, Formation, Play call, Defense, Press -- offered
# only "--"). The answer lists came ONLY from the coach_* / pred_* columns, which the Tag model section makes; with
# RUN_TAG_MODEL = False those columns don't exist, so every list went to the app empty. The lists now come from:
#   1. the coaches' answers in their decoded Titles (the Tag model's own label reader, _tm_labels -- defined even when the
#      model isn't run), plus the coach_* / pred_* columns when the model did run;
#   2. every answer saved in the app (Film Tagging / Play review);
#   3. the lists from earlier runs (<data>/play_tag_vocab.json), so an answer once known is never dropped.
def _tr_vocab():
    vals = {f: set() for f, _lab in _TR_FIELDS}
    # ("None" stays: it is a real answer, e.g. Press = None)
    add = lambda f, s: vals[f].update(str(v).strip() for v in s if v is not None and str(v).strip() not in ("", "nan", "NaN"))
    srcs = [d for d in (globals().get("play_calls"), globals().get("play_calls_other"))
            if isinstance(d, pd.DataFrame) and not d.empty]
    for src in srcs:
        if "play_call_sub" in src.columns:          # (12/2) the subcategories already in use (Film Tagging + play_call_remap.csv)
            add("play_call_sub", src["play_call_sub"].dropna())
        for f in vals:
            for c in (f"coach_{f}", f"pred_{f}"):
                if c in src.columns:
                    add(f, src[c].dropna())
        if "_tm_labels" in globals() and "TAG_MODEL_TARGETS" in globals():
            try:
                lab = _tm_labels(src)
                for f in vals:
                    col = TAG_MODEL_TARGETS.get(f)
                    if col and col in lab.columns:
                        add(f, lab[col].dropna())
            except Exception as _e:
                print(f"  (answer lists: coaches' Titles not read -- {type(_e).__name__}: {_e})", flush=True)
    try:
        for (_ck, f), v in (title_review_answers() or {}).items():
            if f in vals:
                add(f, [v])
    except Exception:
        pass
    p = os.path.join(_pr_app_dir(), "play_tag_vocab.json")
    try:
        with open(p, encoding="utf-8") as fh:
            for f, lst in (json.load(fh) or {}).items():
                if f in vals:
                    add(f, lst)
    except Exception:
        pass
    # the Tag model's Motion types ("Screen Motion" ...) are not play calls the coaches pick -- the list keeps "Motion"
    # (CONFIRMED CHANGE, requested: the coaches' own play-call names are offered as they are -- no Motion mapping)
    # one spelling per answer: "No Screens" / "No screens" (capitals / spaces / punctuation only) are the same answer --
    # the capitalized spelling is kept
    _nrm = lambda s: re.sub(r"[^a-z0-9#]+", "", s.lower())
    # CONFIRMED CHANGE (requested: clean up the answer lists -- recommendation 6): typos, a second spelling or an answer for
    # another field typed into this one (PLAY_ANSWER_ALIASES in Play calls) leave the lists; saved answers aren't changed
    if "_pl_answer_alias" in globals():
        vals = {f: {a for a in (_pl_answer_alias(f, x) for x in v) if a is not None and str(a).strip()} for f, v in vals.items()}
    out = {}
    for f, v in vals.items():
        one = {}
        for s in sorted(v, key=lambda s: (s == s.lower(), s)):      # capitalized spellings first
            one.setdefault(_nrm(s) or s, s)
        out[f] = sorted(one.values(), key=str.lower)
    try:
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
    except Exception:
        pass
    empty = [lab_ for f, lab_ in _TR_FIELDS if not out[f]]
    if empty:
        print(f"  [answer lists] no known answers yet for: {', '.join(empty)} -- coaches type them the first time", flush=True)
    return out


def _pr_vocab_now():
    """This run's answer lists, worked out once. CONFIRMED BUG (fixed; "Film Tagging skipped: AttributeError: 'NoneType' object
    has no attribute 'get'"): the run reset the saved lists to None, and setdefault() keeps an existing None, so every
    Film Tagging batch failed and the open batches were never refreshed."""
    if not globals().get("_pr_vocab_run"):
        globals()["_pr_vocab_run"] = _tr_vocab()
    return globals()["_pr_vocab_run"]


def _tr_title(r, tagged):
    """The automatic Title in the coaches' shorthand -- the Tag model's own builder, fed the (held-out) answers."""
    rr = dict(r)
    for f, _lab in _TR_FIELDS:
        v, c, _n = _tr_auto(r, f, tagged)
        rr[f"pred_{f}"], rr[f"pred_{f}_conf"] = v, (c if c is not None else np.nan)
    try:
        return _tm_suggest(rr) if "_tm_suggest" in globals() else None
    except Exception:
        return None


def _tr_film(key):
    """What tracking saw on the film for this clip: a sentence, or None."""
    scr = (globals().get("_ti_tables") or {}).get("uww_trk_screens")
    if not isinstance(scr, pd.DataFrame) or scr.empty or "clip_key" not in scr.columns:
        return None
    rows = scr[scr["clip_key"] == key]
    if rows.empty:
        return None
    s = rows.iloc[0]
    who = lambda x: x if isinstance(x, str) and x else "an unnamed player"
    txt = f"{s.get('screen_type') or 'Screen'}: {who(s.get('screener'))} screened for {who(s.get('screened'))}"
    d1, d2 = s.get("screened_defender"), s.get("screener_defender")
    if isinstance(d1, str) or isinstance(d2, str):
        txt += f"; defended by {who(d1)} (on the player screened) and {who(d2)} (on the screener)"
    est = s.get("coverage_tracking_estimate")
    if isinstance(est, str) and est:
        txt += f"; coverage from the players' movement: {est}"
    conf = s.get("confidence")
    if pd.notna(conf):
        txt += f" (screen confidence {float(conf):.0%})"
    return txt


def _pr_ck(k):
    return _pl_ckey_norm(k) if "_pl_ckey_norm" in globals() else str(k)


def _pr_checked_t(clip_key):
    """The frames (their place in the clip, t) of every saved check of this clip -- player checks and starters checks."""
    used, ck = set(), _pr_ck(clip_key)
    try:
        for f in glob.glob(os.path.join(_review_saves_dir(), "*.json")):
            d = _review_doc(f)
            if d is None:
                continue
            for c in (d.get("checks") or []) + (d.get("missed") or []):
                if _pr_ck(c.get("clip_key")) != ck:
                    continue
                v = _trk_t_of(c, -1) if "_trk_t_of" in globals() else pd.to_numeric(c.get("t"), errors="coerce")
                if pd.notna(v) and int(v) >= 0:
                    used.add(int(v))
    except Exception:
        pass
    return used


def _pr_rechecked_keys(since):
    """Clip keys with a PLAYER check saved at or after `since` (a time) -- see PLAY_REVIEW_RECHECK_CLIPS."""
    keys = set()
    try:
        for f in glob.glob(os.path.join(_review_saves_dir(), "*.json")):
            d = _review_doc(f)
            if d is None or d.get("part") != "players":
                continue
            st_ = pd.to_datetime(d.get("saved"), utc=True, errors="coerce")
            if pd.notna(since) and (pd.isna(st_) or st_ < since):
                continue
            for c in (d.get("checks") or []) + (d.get("missed") or []):
                if c.get("clip_key"):
                    keys.add(_pr_ck(c.get("clip_key")))
    except Exception:
        pass
    return keys


def _pr_reviewed_keys(part=None):
    """Clip keys already reviewed: part "players" = a player check saved, "titles" = a Title answer saved, None = either."""
    keys = set()
    if part in (None, "players"):
        try:
            for ch in coach_checks_all()[0]:
                keys.add(_pr_ck(ch.get("clip_key")))
        except Exception:
            pass
    if part in (None, "titles"):
        try:
            title_review_answers()
            keys |= {_pr_ck(ck) for (ck, _f) in (globals().get("_title_review_marks") or {})}
        except Exception:
            pass
    return keys


def _pr_box_crop(src, box, target_h=None):
    """Close-up of one player's head and chest (top ~65% of his box, padded) from the original frame, enlarged to
    PLAY_REVIEW_CROP_HEIGHT px tall -> a JPEG data URI (or None)."""
    import io
    import base64
    target_h = int(target_h or globals().get("PLAY_REVIEW_CROP_HEIGHT", 220))
    x1, y1, x2, y2 = [float(v) for v in box]
    w, h = x2 - x1, y2 - y1
    if w <= 2 or h <= 2:
        return None
    cx1, cx2 = x1 - 0.12 * w, x2 + 0.12 * w          # tighter sides: every pixel of the crop is the player (was 0.30)
    cy1, cy2 = y1 - 0.04 * h, y1 + 0.62 * h
    W, H = src.size
    cx1, cy1, cx2, cy2 = max(0, int(cx1)), max(0, int(cy1)), min(W, int(cx2) + 1), min(H, int(cy2) + 1)
    if cx2 - cx1 < 4 or cy2 - cy1 < 4:
        return None
    im = src.crop((cx1, cy1, cx2, cy2))
    sc = target_h / im.size[1]
    im = im.resize((max(1, int(im.size[0] * sc)), target_h), Image.BICUBIC if sc > 4 else Image.LANCZOS)
    try:                                                # a light sharpen so the edges of numbers read better when enlarged
        from PIL import ImageFilter
        im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=int(globals().get("PLAY_REVIEW_CROP_SHARPEN", 120)), threshold=2))
    except Exception:
        pass
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=95)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _pr_best_instance(rows, track, t0, files, fps, cache):
    """CONFIRMED CHANGE (requested: the close-ups are blurry when blown up). The pictures come from a 1024-px-wide video, so a
    player is only ~40 px wide in any one frame -- the pixels can't be recovered. What CAN be done: a player is the same track
    in every frame of the clip, so cut his close-up from the frame where he is SHARPEST, biggest (closest to the camera) and
    least hidden behind another player, not from the one frame chosen for the big picture. -> (box, t) or None."""
    try:
        import cv2
        import numpy as np
        from PIL import Image
        rr = next((r for r in rows if int(r["track"]) == int(track)), None)
        if rr is None:
            return None
        path = [q for q in _trk_json.loads(rr["path"]) if len(q) >= 6]
        if len(path) < 2:
            return None
        others = {}
        for r2 in rows:
            if int(r2["track"]) == int(track) or r2.get("side") not in ("offense", "defense"):
                continue
            for q in _trk_json.loads(r2["path"]):
                if len(q) >= 6:
                    others.setdefault(int(q[0]), []).append(q)
        hmax = max(float(q[3]) for q in path)
        # only frames within PLAY_REVIEW_CROP_WINDOW_S seconds of the big picture's frame: a track can jump from one player to
        # another (a lost-and-refound player), and a close-up cut from far away in the clip could then show a DIFFERENT man than
        # the box being checked. 0 = anywhere in the clip.
        _win = float(globals().get("PLAY_REVIEW_CROP_WINDOW_S", 3.0))
        cand = [q for q in path if float(q[3]) >= 0.6 * hmax and int(q[0]) < len(files)
                and (_win <= 0 or abs(int(q[0]) - int(t0)) <= _win * fps)]
        if len(cand) > 24:
            cand = cand[::max(1, len(cand) // 24)]
        best = None
        for q in cand:
            t = int(q[0])
            fp = os.path.join(VISION_FRAMES_DIR, files[t])
            if fp not in cache:
                cache[fp] = np.asarray(Image.open(fp).convert("RGB")) if os.path.exists(fp) else None
            fr = cache[fp]
            if fr is None:
                continue
            Hpx, Wpx = fr.shape[:2]
            hh = float(q[3]) * Hpx
            x, y = float(q[4]), float(q[5])
            bx = [x - 0.21 * hh, y - hh, x + 0.21 * hh, y]
            if bx[0] < 2 or bx[1] < 2 or bx[2] > Wpx - 2 or bx[3] > Hpx - 2:
                continue                                    # cut off by the edge of the picture
            ov = 0.0                                        # share of his box covered by another player's box
            for o in others.get(t, []):
                oh = float(o[3]) * Hpx
                ox, oy = float(o[4]), float(o[5])
                ix = max(0.0, min(bx[2], ox + 0.21 * oh) - max(bx[0], ox - 0.21 * oh))
                iy = max(0.0, min(bx[3], oy) - max(bx[1], oy - oh))
                ov = max(ov, ix * iy / max(1.0, (bx[2] - bx[0]) * (bx[3] - bx[1])))
            gy = cv2.cvtColor(fr[int(bx[1]):int(bx[1] + 0.62 * hh) + 1, int(bx[0]):int(bx[2]) + 1], cv2.COLOR_RGB2GRAY)
            if gy.shape[0] < 6 or gy.shape[1] < 4:
                continue
            gy = cv2.resize(gy, (48, 96), interpolation=cv2.INTER_AREA)       # same size for every candidate: fair sharpness
            score = float(cv2.Laplacian(gy, cv2.CV_64F).var()) * (hh / max(hmax, 1.0)) ** 0.5 * max(0.05, 1.0 - 2.5 * ov)
            if best is None or score > best[0]:
                best = (score, bx, t)
        return (best[1], best[2]) if best else None
    except Exception:
        return None


def _pr_boxes(rows, t, Hpx, numtxt):
    boxes = []
    for rr in sorted(rows, key=lambda x: (str(x.get("side")), str(x.get("name")))):
        p = next((p for p in _trk_json.loads(rr["path"]) if int(p[0]) == t and len(p) >= 6), None)
        if p is None or rr.get("side") not in _PR_SIDES:
            continue
        hh = float(p[3]) * Hpx
        x, y = float(p[4]), float(p[5])
        named = isinstance(rr.get("name"), str)
        boxes.append({"id": chr(65 + len(boxes)) if len(boxes) < 26 else str(len(boxes)),
                      "track": int(rr["track"]), "side": rr["side"],
                      "box": [x - 0.21 * hh, y - hh, x + 0.21 * hh, y], "px": round(x, 1), "py": round(y, 1),
                      "name": rr.get("name") if named else None, "how": rr.get("name_how") if named else None,
                      "label": (numtxt(rr["name"]) + ((f"? {round(100 * float(rr['name_conf']))}%" if pd.notna(pd.to_numeric(rr.get("name_conf"), errors="coerce")) else "?")
                                                if rr.get("name_how") == "best guess" else "")) if named else "",
                      "conf": (float(rr["name_conf"]) if named and pd.notna(pd.to_numeric(rr.get("name_conf"), errors="coerce")) else None),
                      "guess": named and rr.get("name_how") == "best guess",
                      # the best guess NOT shown (under the cutoff) -- never displayed, saved with the check so it keeps being measured
                      "hidden_guess": (rr.get("guess_name") if not named and isinstance(rr.get("guess_name"), str) else None),
                      "hidden_guess_p": (float(rr["guess_p"]) if not named and pd.notna(pd.to_numeric(rr.get("guess_p"), errors="coerce")) else None)})
    return boxes


def _pr_guess_among_left(boxes, rows, r):
    """CONFIRMED CHANGE (requested: "the probability of it being the person compared to all the players on the team that
    weren't already automatically tagged"). For every box with no name, its "looks like ...?" guess and its % are worked
    out over the players LEFT on its team in this picture -- the five on the floor minus the players already named on
    another box -- from the tracking's score for each name (guess_scores: his look + his jersey vote, with a sharpness
    fitted on your checks). The %s of the players left add up to 100%; the box also says how many were left
    ("1 of 3 left"). Boxes without scores keep the tracking's old guess."""
    try:
        sc = {}
        for rr in rows:
            g_ = rr.get("guess_scores")
            if isinstance(g_, str) and g_:
                sc[int(rr["track"])] = _trk_json.loads(g_)
        five = {sd: _trk_five(r.get(f"{sd}_lineup")) for sd in ("offense", "defense")}
        named = {sd: {b["name"] for b in boxes if b.get("side") == sd and b.get("name") and not b.get("guess")}
                 for sd in ("offense", "defense")}
        probs = {}                                     # box index -> {name: share among the players left}
        for bi, b in enumerate(boxes):
            if b.get("name") and not b.get("guess"):
                continue
            s_ = sc.get(int(b.get("track", -1)))
            sd = b.get("side")
            if not s_ or sd not in five:
                continue
            left = [n for n in five[sd] if n not in named[sd] and n in s_]
            if not left:
                continue
            m_ = max(s_[n] for n in left)
            e_ = {n: float(np.exp(s_[n] - m_)) for n in left}
            z_ = sum(e_.values())
            probs[bi] = {n: e_[n] / z_ for n in left}
            b["guess_left"] = len(left)
            b["guess_all"] = {n: round(probs[bi][n], 2) for n in sorted(probs[bi], key=probs[bi].get, reverse=True)}
        # CONFIRMED CHANGE (clip 1's first picture: all five Carroll boxes said "looks like Bland?"). The unnamed boxes of a
        # team in one picture are guessed TOGETHER: each gets a different player -- the pairing the shares make most likely
        # -- and shows that player's share for its box.
        from scipy.optimize import linear_sum_assignment as _lsa
        for sd in ("offense", "defense"):
            bis = [bi for bi in probs if boxes[bi].get("side") == sd]
            if not bis:
                continue
            names_ = sorted({n for bi in bis for n in probs[bi]})
            cost = np.array([[-np.log(max(probs[bi].get(n, 0.0), 1e-6)) for n in names_] for bi in bis])
            ri, ci = _lsa(cost)
            got = {bis[r_]: names_[c_] for r_, c_ in zip(ri, ci)}
            for bi in bis:
                n_ = got.get(bi) or max(probs[bi], key=probs[bi].get)    # more boxes than players left: its own best
                boxes[bi]["hidden_guess"], boxes[bi]["hidden_guess_p"] = n_, round(probs[bi][n_], 2)
    except Exception as _ge:
        print(f"  [play review] guesses among the players left not worked out ({type(_ge).__name__}: {_ge})", flush=True)


def _pr_frames(files, rows, numtxt, every=1):
    """The play's tracking frames, as filmed (PIL images) -- CONFIRMED CHANGE (requested): no boxes or labels on the
    video; the player checks happen on the still pictures below it."""
    from PIL import Image
    out = []
    for t in range(0, len(files), every)[:400]:
        p_ = os.path.join(VISION_FRAMES_DIR, files[t])
        if not os.path.exists(p_):
            continue
        im = Image.open(p_).convert("RGB")
        W, H = im.size
        sc = PLAY_REVIEW_VIDEO_WIDTH / float(W)
        out.append(im.resize((PLAY_REVIEW_VIDEO_WIDTH // 2 * 2, int(H * sc) // 2 * 2)))      # even sizes (video needs them)
    return out


# CONFIRMED CHANGE (requested: "55c play review has been running a long time but there's no information about what it is
# doing"). Each play's video is cut from its 1080p clip and re-encoded (several seconds a play, more from the F: drive), and
# a game's batch can be 40+ plays -- 10-20 minutes with nothing printed. Every slow step now says what it's on, with a count,
# time so far and time left (every PLAY_REVIEW_PROGRESS_EVERY plays, at most every 30 s, and when the game is done).
def _pr_progress(label, done, total, t0, state):
    """Print '<label>: done / total (pct) -- x min so far, ~y min left' now and then."""
    now = time.time()
    every = max(1, int(globals().get("PLAY_REVIEW_PROGRESS_EVERY", 5)))
    if done < total and done % every and now - state.get("last", 0) < 30:
        return
    if done < total and now - state.get("last", 0) < 5:
        return
    state["last"] = now
    el = (now - t0) / 60.0
    left = (el / done * (total - done)) if done else float("nan")
    print(f"  {label}: {done} / {total} ({100 * done // max(total, 1)}%) -- {el:.1f} min so far"
          + (f", ~{left:.1f} min left" if done < total and left == left else ""), flush=True)


def _pr_mp4_ok():
    """imageio + imageio-ffmpeg (a bundled ffmpeg) for small, browser-playable MP4s -- installed once if missing."""
    import importlib
    if importlib.util.find_spec("imageio_ffmpeg") is None or importlib.util.find_spec("imageio") is None:
        try:
            print("  [play review] installing imageio-ffmpeg (small videos of each play, one time)...", flush=True)
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "imageio", "imageio-ffmpeg"])
            importlib.invalidate_caches()
        except Exception as e:
            print(f"  [play review] couldn't install imageio-ffmpeg ({type(e).__name__}: {e}) -- using GIFs", flush=True)
            return False
    return importlib.util.find_spec("imageio_ffmpeg") is not None


def _pr_clip_from_video(video, k0, k1, out_base):
    """CONFIRMED CHANGE (Synergy exports): a play read from a Synergy export gets its video from the real clip -- smooth motion
    at PLAY_REVIEW_EXPORT_FPS frames a second instead of a 4-a-second slideshow of the tracking frames. CONFIRMED CHANGE
    (coaches: the videos were choppy and not clear -- 560 px, 15 fps, CRF 30): now PLAY_REVIEW_EXPORT_WIDTH px (960) at
    PLAY_REVIEW_EXPORT_FPS (30, the clip's own rate) and CRF PLAY_REVIEW_EXPORT_CRF (25) -- about 2 MB per 15-second play.
    -> file name, or None."""
    import cv2
    import imageio.v2 as imageio
    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        return None
    vfps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    step = max(1, int(round(vfps / float(globals().get("PLAY_REVIEW_EXPORT_FPS", 30)))))
    _w = int(globals().get("PLAY_REVIEW_EXPORT_WIDTH", 960))
    _crf = str(int(globals().get("PLAY_REVIEW_EXPORT_CRF", 25)))
    path = out_base + ".mp4"
    wr, first, k = None, None, 0
    try:
        while k <= k1:
            ok = cap.grab()
            if not ok:
                break
            if k >= k0 and (k - k0) % step == 0:
                ok, fr = cap.retrieve()
                if not ok:
                    break
                H, W = fr.shape[:2]
                if W > _w:
                    sc = _w / float(W)
                    fr = cv2.resize(fr, (_w // 2 * 2, int(H * sc) // 2 * 2), interpolation=cv2.INTER_AREA)
                rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
                if wr is None:
                    wr = imageio.get_writer(path, fps=vfps / step, codec="libx264", quality=None, macro_block_size=2,
                                            pixelformat="yuv420p", ffmpeg_params=["-crf", _crf, "-preset", "medium",
                                                                                  "-movflags", "+faststart"])
                    first = rgb
                wr.append_data(rgb)
            k += 1
    finally:
        cap.release()
        if wr is not None:
            wr.close()
    if first is None:
        return None
    from PIL import Image
    Image.fromarray(first).save(out_base + "_poster.jpg", "JPEG", quality=80)
    return os.path.basename(path)


def _pr_clip(files, rows, numtxt, out_base, fps=None):
    """The play as a video (MP4, real speed, with play/pause) or an animated GIF -> file name, or None.
    CONFIRMED CHANGE: GIFs of a play were 3-7 MB each (~100 MB for 20 plays); an MP4 of the same frames is a small
    fraction of that and plays with a scrubber. GIF stays as the fallback (PLAY_REVIEW_VIDEO = "gif")."""
    fps = float(fps or globals().get("VISION_TRACK_FPS") or 2.0)      # the clip's own rate (8 a second on a tracking game)
    kind = PLAY_REVIEW_VIDEO
    # CONFIRMED CHANGE (lean mode): a game in lean mode keeps each clip's play video ready-made (<game>/media/<clip>.mp4)
    # instead of all its frames -- use it as is
    _pre = vision_clip_media(files) if "vision_clip_media" in globals() else None
    if _pre and kind == "mp4":
        shutil.copy2(_pre, out_base + ".mp4")
        _pp = _pre[:-4] + "_poster.jpg"
        if os.path.exists(_pp):
            shutil.copy2(_pp, out_base + "_poster.jpg")
        return os.path.basename(out_base + ".mp4")
    if kind == "mp4" and not globals().setdefault("_pr_mp4_ready", _pr_mp4_ok()):
        kind = "gif"
    if kind == "mp4" and files and "_fx_lookup" in globals():
        h0 = _fx_lookup(os.path.join(VISION_FRAMES_DIR, files[0]))
        h1 = _fx_lookup(os.path.join(VISION_FRAMES_DIR, files[-1]))
        if h0 is not None and h1 is not None and h0[0] == h1[0]:
            try:
                made = _pr_clip_from_video(h0[0], h0[1], h1[1], out_base)
                if made:
                    return made
            except Exception as e:
                print(f"  [play review] clip video from the export failed ({type(e).__name__}: {e}) -- using the frames",
                      flush=True)
    if kind == "mp4":
        frames = _pr_frames(files, rows, numtxt, every=1)
        if not frames:
            return None
        import imageio.v2 as imageio
        path = out_base + ".mp4"
        # crf 30: well under 1 MB for a 45-second play -- for watching the play and the labels move (numbers are read
        # in the enlarged pictures below it)
        w = imageio.get_writer(path, fps=fps, codec="libx264", quality=None, macro_block_size=2, pixelformat="yuv420p",
                               ffmpeg_params=["-crf", "30", "-preset", "medium", "-movflags", "+faststart"])
        for im in frames:
            w.append_data(np.asarray(im))
        w.close()
        # the video's cover image (its first frame, clean) -- otherwise it shows as a black box until played
        frames[0].save(out_base + "_poster.jpg", "JPEG", quality=70)
        return os.path.basename(path)
    if kind == "gif":
        every = max(1, int(round(fps / 2.0)))                   # 2 frames a second, shown at real speed
        frames = _pr_frames(files, rows, numtxt, every=every)
        if not frames:
            return None
        from PIL import Image
        path = out_base + ".gif"
        pal = [im.convert("P", palette=Image.ADAPTIVE, colors=64) for im in frames]
        pal[0].save(path, save_all=True, append_images=pal[1:], duration=int(1000 * every / fps), loop=0, optimize=True)
        return os.path.basename(path)


# CONFIRMED CHANGE (requested 11/18: "it should definitely be caching those videos so that we are not replicating any
# work"). Film Tagging offers the WHOLE game, so every time a coach saves a partial batch the next run throws the batch
# away and builds one with every clip still untagged -- on 11/18 that was 138 Elmhurst@Hope plays, 18.5 min of encoding
# for videos most of which had been made the run before. Every play video is now kept in PLAY_TAG_CLIP_CACHE_DIR
# (parser/inputs/_clip_cache, git-ignored) under a name made from the clip's own frames / export clip and the export
# settings, so a rebuilt batch copies what it already has and only encodes what is new. The cache is additive -- nothing
# in it is ever deleted by the parser; a whole season of captured clips is a few GB. PLAY_TAG_CLIP_CACHE = False turns it
# off. Changing PLAY_REVIEW_VIDEO / _EXPORT_WIDTH / _EXPORT_FPS / _EXPORT_CRF / VISION_TRACK_FPS changes the name, so a
# settings change re-encodes instead of serving an old-looking video.
def _pr_clip_cache_dir():
    d = globals().get("PLAY_TAG_CLIP_CACHE_DIR")
    if not d:
        base = globals().get("INPUT_DIR") or os.path.dirname(VISION_FRAMES_DIR)
        d = os.path.join(base, "_clip_cache")
    return d


def _pr_clip_cache_key(files, fps=None):
    """A name for this play's video: the frames it is made of, the clip/export it comes from (with that file's size and
    date, so a re-exported game is re-encoded) and every setting that changes what comes out."""
    import hashlib
    sig = ["v1", str(PLAY_REVIEW_VIDEO),
           str(globals().get("PLAY_REVIEW_EXPORT_WIDTH", 960)),
           str(globals().get("PLAY_REVIEW_EXPORT_FPS", 30)),
           str(globals().get("PLAY_REVIEW_EXPORT_CRF", 25)),
           str(float(fps or globals().get("VISION_TRACK_FPS") or 2.0)),
           "|".join(files)]
    src = None
    try:
        src = vision_clip_media(files) if "vision_clip_media" in globals() else None
        if not src and files and "_fx_lookup" in globals():
            h0 = _fx_lookup(os.path.join(VISION_FRAMES_DIR, files[0]))
            if h0 is not None:
                src = h0[0]
        if not src and files:
            src = os.path.join(VISION_FRAMES_DIR, files[0])
        if src and os.path.exists(src):
            st = os.stat(src)
            sig += [str(int(st.st_mtime)), str(st.st_size)]
    except Exception:
        pass
    return hashlib.sha1("\x1f".join(sig).encode("utf-8")).hexdigest()


def _pr_clip_cached(files, rows, numtxt, out_base, fps=None):
    """_pr_clip, with the finished video kept and reused. -> file name, or None (same as _pr_clip)."""
    if not globals().get("PLAY_TAG_CLIP_CACHE", True) or not files:
        return _pr_clip(files, rows, numtxt, out_base, fps=fps)
    cdir, key = _pr_clip_cache_dir(), _pr_clip_cache_key(files, fps)
    for ext in (".mp4", ".gif"):
        c = os.path.join(cdir, key + ext)
        try:
            if os.path.exists(c) and os.path.getsize(c) > 0:
                shutil.copy2(c, out_base + ext)
                cp = os.path.join(cdir, key + "_poster.jpg")
                if os.path.exists(cp):
                    shutil.copy2(cp, out_base + "_poster.jpg")
                globals()["_PR_CLIP_CACHE_HITS"] = int(globals().get("_PR_CLIP_CACHE_HITS", 0)) + 1
                return os.path.basename(out_base + ext)
        except Exception:
            break                                          # a cached file that cannot be copied: make the video instead
    made = _pr_clip(files, rows, numtxt, out_base, fps=fps)
    if made:
        try:
            os.makedirs(cdir, exist_ok=True)
            ext = os.path.splitext(made)[1]
            for a, b in ((out_base + ext, os.path.join(cdir, key + ext)),
                         (out_base + "_poster.jpg", os.path.join(cdir, key + "_poster.jpg"))):
                if os.path.exists(a):
                    shutil.copy2(a, b + ".part")            # .part then rename: a run stopped halfway leaves no half video
                    os.replace(b + ".part", b)
            globals()["_PR_CLIP_CACHE_NEW"] = int(globals().get("_PR_CLIP_CACHE_NEW", 0)) + 1
        except Exception as _ke:
            print(f"  [clip cache] {os.path.basename(out_base)} not kept ({type(_ke).__name__}: {_ke})", flush=True)
    return made
    return None


def _pr_embed(rdir, name, kind):
    """A file in the run folder as a data: URI (inside the page). Pictures are re-saved 1300 px wide at JPEG quality
    75 -- about 60% of the size; jersey numbers and labels stay clearly readable."""
    import base64
    import io
    path = os.path.join(rdir, name)
    if kind == "image":
        from PIL import Image
        buf = io.BytesIO()
        im = Image.open(path).convert("RGB")
        if im.size[0] > 1300:                         # 1300 px wide: numbers and labels still clearly readable
            im = im.resize((1300, int(im.size[1] * 1300 / im.size[0])), Image.LANCZOS)
        im.save(buf, "JPEG", quality=75, optimize=True)
        data, mime = buf.getvalue(), "image/jpeg"
    else:
        with open(path, "rb") as fh:
            data = fh.read()
        mime = "video/mp4" if name.endswith(".mp4") else "image/gif"
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def _pr_app_dir():
    """The app's data folder. CONFIRMED BUG (fixed): APP_DATA_DIR is first set in a LATER section (cell ~174), so in a
    fresh session the Play review (cell ~126) failed to copy reviews to the app. OUTPUT_DIR is the same folder (../data)."""
    return globals().get("APP_DATA_DIR") or OUTPUT_DIR


def _export_play_review_to_app(rdir, slug, game, run, plays, vocab, kind="play_review"):
    """Copy this run's review into the app's data folder: _pr_app_dir()/<kind>/<slug>/ (replacing the last one).
    kind "play_review" = the Play review (Titles + player checks); "play_tag" = the Film Tagging queue (Titles only)."""
    from PIL import Image
    dest = os.path.join(_pr_app_dir(), kind, slug)
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest, exist_ok=True)
    import base64
    import io

    def _media(value, name):
        """A separate file in the run folder, or one built into review.html (a data: URI) -> written to dest as name."""
        if not value:
            return None
        if str(value).startswith("data:"):
            head, b64 = str(value).split(",", 1)
            with open(os.path.join(dest, name), "wb") as fh:
                fh.write(base64.b64decode(b64))
            return name
        if os.path.exists(os.path.join(rdir, value)):
            shutil.copy2(os.path.join(rdir, value), os.path.join(dest, os.path.basename(value)))
            return os.path.basename(value)
        return None

    out = []
    for p in plays:
        q = json.loads(json.dumps(p, default=str))
        cn = int(q.get("clip_number") or 0)
        clip = q.get("clip") or q.get("gif")                  # older pages called it "gif"
        is_mp4 = str(clip or "").startswith("data:video") or str(clip or "").endswith(".mp4")
        fid = q.get("fid") or f"{cn:03d}"                      # file id: unique per play even when every clip number is 0
        q["clip"] = _media(clip, f"clip_{fid}.{'mp4' if is_mp4 else 'gif'}")
        q["clip_kind"] = "video" if is_mp4 else "image"
        q["poster"] = _media(q.get("poster"), f"clip_{fid}_poster.jpg")
        _npics = len(q.get("pictures", []))
        for _pix, pic in enumerate(q.get("pictures", [])):
            name = f"clip_{fid}_{'a_start' if pic.get('which') == 'start' else 'c_frame' if pic.get('which') == 'frame' else 'b_end'}" \
                   + (f"_{_pix + 1}" if _npics > 1 and pic.get("which") == "frame" else "") + ".jpg"
            # CONFIRMED BUG (fixed; clip 1's 3 pictures all showed the LAST one): every "frame" picture was saved to the app
            # under the same name, so each overwrote the one before -- each picture now keeps its own file
            v = pic.get("image")
            try:
                if str(v or "").startswith("data:"):
                    im = Image.open(io.BytesIO(base64.b64decode(str(v).split(",", 1)[1]))).convert("RGB")
                elif v and os.path.exists(os.path.join(rdir, v)):
                    im = Image.open(os.path.join(rdir, v)).convert("RGB")
                else:
                    im = None
            except Exception:
                im = None
            if im is not None:
                # CONFIRMED CHANGE (requested: much clearer pictures for the player-number checks). The pictures were drawn
                # 1.6x (1638 px wide, quality 90) and then SHRUNK to 1100 px and re-saved at quality 72 for the app -- a second
                # round of compression that smeared the numbers. Now kept at their drawn size by default (width / quality in
                # the notebook cell: PLAY_REVIEW_PICTURE_WIDTH / PLAY_REVIEW_PICTURE_QUALITY).
                _maxw = int(globals().get("PLAY_REVIEW_PICTURE_WIDTH", 1920))       # 1920 = a Synergy export frame, not shrunk
                if im.size[0] > _maxw:
                    im = im.resize((_maxw, int(im.size[1] * _maxw / im.size[0])), Image.LANCZOS)
                im.save(os.path.join(dest, name), "JPEG", quality=int(globals().get("PLAY_REVIEW_PICTURE_QUALITY", 92)),
                        optimize=True, subsampling=0)
                pic["image"] = name
            else:
                pic["image"] = None
        out.append(q)
    with open(os.path.join(dest, "review.json"), "w", encoding="utf-8") as fh:
        json.dump({"game": game, "slug": slug, "run": run, "plays": out, "vocab": vocab,
                   "built": _pr_dt.datetime.now().isoformat(timespec="seconds")}, fh, indent=1)
    size = sum(os.path.getsize(os.path.join(dest, f)) for f in os.listdir(dest)) / 1e6
    print(f"  [play review] copied to the app: {dest} ({size:.0f} MB) -- commit and push it with the data", flush=True)


def _pr_synergy(r):
    """(Synergy page link, clip position on that page) from the capture log."""
    cf = globals().get("clip_frames")
    if not isinstance(cf, pd.DataFrame) or cf.empty or "source_url" not in cf.columns:
        return None, None
    ff = str(r.get("frame_files") or "")
    hit = cf[cf.get("frame_files", pd.Series("", index=cf.index)).astype(str) == ff] if ff else cf.iloc[0:0]
    if hit.empty and "description" in cf.columns:
        hit = cf[cf["description"].astype(str).str.strip() == str(r.get("synergy_string") or "").strip()]
    if hit.empty:
        return None, None
    h = hit.iloc[0]
    return h.get("source_url"), h.get("position")


def _pr_nk(n):
    """A name as a comparison key: lower case, no punctuation, no Jr / II suffix ("Collin Madson, JR" -> "collin madson")."""
    toks = re.sub(r"[^a-z0-9 ]+", " ", str(n or "").lower()).split()
    while len(toks) > 2 and toks[-1] in ("jr", "sr", "ii", "iii", "iv", "v"):
        toks = toks[:-1]
    return " ".join(toks)


def _pr_departed():
    """CONFIRMED CHANGE (requested, film-tracking review: between seasons, put the returning players first). When the next
    game is a scrimmage played between seasons, {name key} of last season's seniors on both teams -- the same rule the
    brief's strike-through uses (strike_seniors_plan, brief cell). Otherwise an empty set.
    PLAY_REVIEW_RETURNERS_FIRST = "auto" (default) / True / False."""
    s = str(globals().get("PLAY_REVIEW_RETURNERS_FIRST", "auto")).strip().lower()
    if s in ("false", "0", "no", "off", "never"):
        return set()
    try:
        if "strike_seniors_plan" not in globals():
            # the brief cell runs after this one: load just its strike helpers (they sit before class _SeniorStrike)
            lib = globals().get("PARSER_LIB") or os.path.join(os.getcwd(), "parser_lib")
            src = open(os.path.join(lib, "87_build_html_scouting_brief_for_upcoming.py"), encoding="utf-8").read()
            a, b = src.find("import html as _sk_html"), src.find("class _SeniorStrike")
            if a < 0 or b < a:
                return set()
            exec(src[a:b], globals())
        sched = pd.read_csv(os.path.join(globals().get("APP_DATA_DIR") or OUTPUT_DIR, "uww_schedule.csv"), low_memory=False)
        ros = pd.read_csv(os.path.join(globals().get("APP_DATA_DIR") or OUTPUT_DIR, "uww_live_rosters.csv"), low_memory=False)
        uw = sched[sched["team"].astype(str).str.contains("Whitewater", case=False, na=False)] if "team" in sched.columns else sched
        up = uw[uw["Upcoming"].astype(str).str.strip().str.lower() == "yes"] if "Upcoming" in uw.columns else uw.iloc[0:0]
        if up.empty:
            return set()
        game = up.iloc[0]
        plan = strike_seniors_plan(game, ros, "UW-Whitewater", str(game.get("opponent") or ""),
                                   "true" if s in ("true", "1", "yes", "on", "always") else
                                   globals().get("STRIKE_LAST_SEASON_SENIORS", "auto"),
                                   globals().get("STRIKE_SENIORS_KEEP") or ())
    except Exception as e:
        print(f"  [play review] returners-first skipped ({type(e).__name__}: {e})", flush=True)
        return set()
    return {_pr_nk(n) for n in (plan["seniors"] if plan else [])}


def _pr_starters_used_t(slug):
    """The frames (their place in the clip, t) shown in this game's earlier STARTERS checks that were saved."""
    used = set()
    try:
        for f in glob.glob(os.path.join(_review_saves_dir(), "*.json")):
            d = _review_doc(f)
            if d is None or d.get("part") != "starters" or _pr_game_slug(d.get("game")) != slug:
                continue
            for c in (d.get("checks") or []) + (d.get("missed") or []):
                # by its frame FILE where it can (a game made denser -- 8 frames a second -- moved its old frames)
                v = _trk_t_of(c, -1) if "_trk_t_of" in globals() else pd.to_numeric(c.get("t"), errors="coerce")
                if pd.notna(v) and int(v) >= 0:
                    used.add(int(v))
    except Exception:
        pass
    return used


def _pr_tipoff_index(g):
    """CONFIRMED CHANGE (requested: "a clip right at the tipoff (first possession) for each game"). The index (in g) of the
    game's first tracked possession: first half first, highest clock, then play-by-play order, then clip number. None when
    the game has no tracked clip."""
    if g is None or g.empty:
        return None
    _rank = lambda x: {"H1": 1, "H2": 2}.get(str(x), 3 if str(x).startswith("OT") else 9)
    num = lambda c: pd.to_numeric(g[c], errors="coerce") if c in g.columns else pd.Series(np.nan, index=g.index)
    k = pd.DataFrame({"pd": g["period"].map(_rank) if "period" in g.columns else 9,
                      "clk": -(num("time_remaining_seconds").fillna(-1.0)),       # no clock -> after every clocked clip
                      "eo": num("pbp_event_order").fillna(np.inf),
                      "cn": num("clip_number").fillna(np.inf)}, index=g.index)
    return k.sort_values(["pd", "clk", "eo", "cn"], kind="stable").index[0]


def _pr_synergy_starters(gd, g):
    """A banked game's starters read from Synergy's box score (Frame capture -> inputs/_bank_games.json), keyed by this
    game's own team names (offense_team / defense_team). {} when there are none."""
    try:
        if "bank_games" not in globals() or "_bank_cache" not in globals():
            return {}
        day = pd.Timestamp(gd).normalize()
        b = next((b for b in bank_games() if b["date"] is not None and b["date"] == day), None)
        st = ((_bank_cache().get(b["gid"]) or {}).get("starters") or {}) if b else {}
        if sum(len(v) for v in st.values()) < 10:
            return {}
        teams = [t for t in pd.concat([g.get("offense_team", pd.Series(dtype=object)),
                                       g.get("defense_team", pd.Series(dtype=object))]).dropna().astype(str).unique()]
        wd = lambda x: {w for w in re.split(r"[^a-z]+", str(x).lower()) if len(w) > 3
                        and w not in ("pioneers", "college", "university", "wisconsin")}
        out = {}
        for syn_t, names in st.items():
            # (Synergy's short names run words together -- "UWPlatteville" -- so a team word found INSIDE the name counts)
            _sc = lambda t: sum(1 for w in wd(t) if w in re.sub(r"[^a-z]+", "", str(syn_t).lower()))
            hit = max(teams, key=_sc, default=None)
            if hit is None or not _sc(hit):
                left = [t for t in teams if t not in out]
                hit = left[0] if len(left) == 1 else syn_t
            out[hit] = list(names)
        return out
    except Exception:
        return {}


def play_review():
    globals()["_pr_starters_waiting"] = []            # games whose starters check is open and not saved yet (see the stop below)
    pt = player_tracks if isinstance(globals().get("player_tracks"), pd.DataFrame) else pd.DataFrame()
    if pt.empty or "clip_key" not in pt.columns:
        print("Play review: no player tracks yet -- run Player tracking first.")
        return
    # CONFIRMED CHANGE (coach: "why only the Oshkosh game when there are frames for three games?"). The Play review needs
    # PLAYER TRACKING (tracking frames, boxes, assigned numbers); say which games were left out and why.
    _all = play_calls.copy()
    if PLAY_REVIEW_ONLY_GAME:
        _all = _all[_all["game_code"].astype(str).str.contains(PLAY_REVIEW_ONLY_GAME, regex=False)]
    ver = int(globals().get("VISION_CAPTURE_VERSION", 1))
    tracked_keys = set(pt["clip_key"])
    for (gd, gc), g in _all.groupby(["game_date", "game_code"], dropna=False):
        has_track = g["track_files"].notna().any() if "track_files" in g.columns else False
        if has_track and g["track_clip_key"].isin(tracked_keys).any():
            continue
        ff = g["frame_files"].dropna().astype(str) if "frame_files" in g.columns else pd.Series(dtype=str)
        if not has_track and ff.empty:
            why = "no frames captured for it"
        elif not has_track and ver >= 2 and not ff.str.contains(f"_v{ver}_", regex=False).any():
            why = ("only key frames from BEFORE the clip-start fix (they may show a different play) -- run Frame capture "
                   "for this game (VISION_ONLY_GAME) to recapture it with tracking frames")
        elif not has_track:
            why = "key frames but no tracking frames -- run Frame capture for this game with VISION_TRACK_FPS on"
        else:
            why = "tracking frames but no player tracks yet -- run Player tracking"
        print(f"Play review: {gd} {gc} left out -- {why}", flush=True)
    pc = play_calls[play_calls["track_files"].notna()].copy()
    if PLAY_REVIEW_ONLY_GAME:
        pc = pc[pc["game_code"].astype(str).str.contains(PLAY_REVIEW_ONLY_GAME, regex=False)]
    pc = pc[pc["track_clip_key"].isin(tracked_keys)]
    # CONFIRMED BUG (fixed; the Coe and Oshkosh reviews came out "0 MB" -- plays with no video and no pictures): their frame
    # folders were deleted to free space, so nothing can be drawn. A game whose tracking frames aren't on disk (or packed by
    # the frame archive / kept as lean-mode videos) is left out of the Play review until it's captured again.
    def _pr_frames_here(ff):
        f0 = next((f for f in str(ff).split(";") if f), None)
        if not f0:
            return False
        p0 = os.path.join(VISION_FRAMES_DIR, f0)
        return os.path.exists(p0) or bool(globals().get("vision_frame_leaned") and vision_frame_leaned(p0)) \
            or bool(globals().get("vision_clip_media") and vision_clip_media([f0]))
    _here = pc["track_files"].map(_pr_frames_here)
    for (gd, gc), g_ in pc[~_here].groupby(["game_date", "game_code"], dropna=False):
        if not _here[g_.index].any():
            print(f"Play review: {gd} {gc} left out -- its frames aren't on disk any more (folder deleted); recapture it "
                  f"(Frame capture, VISION_ONLY_GAME) to review it again", flush=True)
    pc = pc[_here]
    # CONFIRMED CHANGE (requested: the player checks move on once saved, while the Title checks stay on the same plays until
    # THEY are saved). PLAY_REVIEW_QUEUES = "separate": each part is its own queue -- the next PLAY_REVIEW_PLAYS_PER_GAME plays
    # in game order with no saved player check, and the next ones with no saved Title answer. One package holds both; each
    # play says which part(s) it's open for, and the app shows it only there. "together" = the old way (the same plays for
    # both, and a new batch only once BOTH parts are saved).
    _sep = str(globals().get("PLAY_REVIEW_QUEUES", "separate")).lower() != "together"
    _skip = PLAY_REVIEW_SKIP_REVIEWED
    done = _pr_reviewed_keys() if _skip else set()
    done_p = _pr_reviewed_keys("players") if _skip else set()
    done_t = _pr_reviewed_keys("titles") if _skip else set()
    # how the automatic Title did on everything reviewed so far
    marks = globals().get("_title_review_marks") or {}
    rep = {}
    # CONFIRMED BUG (fixed; review of the 10/23 run: "Situation 0/36 (0%); Formation 0/16; Play call 0/31"). A play whose batch
    # was built with the Tag model off had NO automatic answer; the coach's answer there was saved as "wrong" and counted as the
    # automatic Title being wrong. Only plays that HAD an automatic answer for the field are scored now.
    # CONFIRMED BUG (fixed; review of the 10/26 run: still "Situation 0/45; Formation 0/24; Play call 0/39"). Only the answers a
    # coach CHANGED were scored -- and he only changes a field when the automatic answer is wrong, so every scored answer was
    # "wrong". A field he left on the automatic answer, on a play he worked on (changed something), was accepted -- the same
    # rule the app and the Tag model use -- and now counts as right.
    _worked = {ck_ for (ck_, _f), a_ in marks.items() if not a_.get("prefilled")}
    for (_ck, f), a in marks.items():
        if a.get("prefilled") and not (_ck in _worked and a.get("verdict") == "right"):
            continue
        if a.get("verdict") in ("right", "wrong") and a.get("auto") not in (None, ""):
            rep.setdefault(f, [0, 0])
            rep[f][1] += 1
            rep[f][0] += int(a["verdict"] == "right")
    if rep:
        lab = dict(_TR_FIELDS) if "_TR_FIELDS" in globals() else {}
        print("Play review -- how often each field of the automatic Title was RIGHT on the plays reviewed so far: "
              + "; ".join(f"{lab.get(f, f)} {r_}/{n} ({100 * r_ / n:.0f}%)" for f, (r_, n) in rep.items()), flush=True)
    rng = random.Random(PLAY_REVIEW_SEED)
    stamp = _pr_dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    fps = _fps0 = float(globals().get("VISION_TRACK_FPS") or 2.0)
    min_c = float(globals().get("TAG_MODEL_MIN_CONFIDENCE", 0.6))
    if "_play_review_file_saves" in globals():
        _play_review_file_saves()                     # the saved reviews live in <data>/play_review_saves (one-time copy from the old folders)
    # between seasons: the player checks go to the plays with the most RETURNING players on the floor first (last season's
    # seniors won't be on the floor next game), ties in game order; their boxes are marked "senior, gone" in the app
    _dep = _pr_departed()
    if _dep:
        print(f"Play review: between seasons -- player checks go to the plays with the most returning players first "
              f"({len(_dep)} of last season's seniors set aside; PLAY_REVIEW_RETURNERS_FIRST = False turns it off)", flush=True)

    def _by_returners(df):
        if not _dep or df.empty:
            return df.sort_values("clip_number", kind="stable")
        # returners KNOWN to be on the floor (a play with no lineup counts none, so it doesn't jump the queue)
        back = df.apply(lambda r: sum(_pr_nk(n) not in _dep for sd in ("offense", "defense")
                                      for n in _trk_five(r.get(f"{sd}_lineup"))), axis=1)
        return (df.assign(_back=back).sort_values(["_back", "clip_number"], ascending=[False, True], kind="stable")
                .drop(columns="_back"))

    globals()["_tag_cur_run"] = None                  # this run's games, worked out fresh (see _tag_run_reason)
    _keep_slugs = set()                               # the games whose player checks stay in the app this run
    # CONFIRMED CHANGE (requested: Player Number Tracking moves on to one new game -- PLAYER_TRACKING_GAMES, frame capture
    # cell). Only those games get starters / player checks; every other game's Title checks go on exactly as before. The
    # app lists only them in Player Number Tracking (uww_player_tracking_games.csv; no file = every game, the old way).
    _ptl = globals().get("player_tracking_listed")
    _ptg_file = os.path.join(_pr_app_dir(), "uww_player_tracking_games.csv")
    _ptg_on = _ptl is not None and bool(globals().get("PLAYER_TRACKING_GAMES"))
    try:
        if _ptg_on:
            _ptg_keys = sorted({f"{a}|{b}" for a, b in play_calls[["game_date", "game_code"]].dropna().drop_duplicates()
                               .itertuples(index=False) if _ptl(a, b)})
            pd.DataFrame({"game": _ptg_keys}, columns=["game"]).to_csv(_ptg_file, index=False)
            print(f"Play review: Player Number Tracking works on {', '.join(map(str, globals().get('PLAYER_TRACKING_GAMES')))}"
                  + (f" ({', '.join(_ptg_keys)})" if _ptg_keys else " -- not captured yet (Frame capture exports it)")
                  + "; other games keep their Title checks, no new player checks", flush=True)
        elif os.path.exists(_ptg_file):
            os.remove(_ptg_file)
    except Exception as _pe:
        print(f"Play review: player-tracking game list not written ({type(_pe).__name__}: {_pe})", flush=True)
    # CONFIRMED CHANGE (requested: "I want to be given a clip right at the tipoff (first possession) for each game ... use the
    # models to find all 10 of the starters ... I will then validate and determine the actual 10 starters"). Until a game's
    # starters are saved, its open batch also carries a STARTERS check: the first tracked possession, every box with what
    # tracking named it, both teams' whole rosters to choose from, and the five starters of each team to confirm. Saved in
    # the app (Analytics > Player Number Tracking, "Starters" at the top); player tracking then knows what each starter
    # looks like. PLAY_REVIEW_STARTERS = False turns it off.
    # CONFIRMED BUG (fixed; Thiel@UWPlatteville never got a STARTERS check, so tracking stayed on clip 2 forever): this
    # defaulted to False while Player tracking (new_game_in_process) defaults to True and waits for the starters. Both now
    # default to True.
    _st_on = bool(globals().get("PLAY_REVIEW_STARTERS", True))
    try:
        _st_info = new_game_info() if _st_on else None
        _st_saved = _st_info[0] if _st_info else {}
        _st_partial = starters_saved_all(include_incomplete=True) if _st_on else {}
    except Exception as _se:
        print(f"Play review: saved starters not read ({type(_se).__name__}: {_se})", flush=True)
        _st_info, _st_saved = None, {}
    for (gd, gc), g in pc.groupby(["game_date", "game_code"], dropna=False):
        _slug_app = re.sub(r"[^A-Za-z0-9]+", "_", f"{gd}|{gc}").strip("_")
        _pkg = os.path.join(_pr_app_dir(), "play_review", _slug_app)
        # CONFIRMED CHANGE (review of the 10/23 run: MarianWI@MSOE still had open player checks in the app after MSOE stopped
        # being the opponent). The player checks follow the same "this run only" rule as Film Tagging (PLAY_TAG_RUN_ONLY): the
        # upcoming opponent's games and our most recent game. A game outside the run gets no batch, and its open one (nothing
        # saved in it) leaves the app; saved checks are kept and still teach the tracking.
        _ptg_this = _ptl(gd, gc) if _ptg_on else None      # True / False with PLAYER_TRACKING_GAMES, else None
        if not PLAY_REVIEW_ONLY_GAME and not _ptg_this and _tag_run_reason(gd, gc, g) is None:
            if os.path.isdir(_pkg):
                shutil.rmtree(_pkg, ignore_errors=True)
                print(f"Play review: removed the open review for {gd} {gc} from the app -- not part of this run "
                      f"(saved checks are kept)", flush=True)
            else:
                print(f"Play review: {gd} {gc} left out -- not part of this run", flush=True)
            continue
        _keep_slugs.add(_slug_app)
        # the tipoff clip, while this game's starters aren't validated yet (None = validated, or the check is off)
        # only NEW games get the starters check (new_game_in_process: no player checks saved before this process; see the
        # play calls section -- also PLAY_REVIEW_STARTERS_GAMES)
        _st_this = _st_on and new_game_in_process(f"{gd}|{gc}", _st_info) if _st_info is not None else False
        if _ptg_this is False:
            _st_this = False                              # not a PLAYER_TRACKING_GAMES game: no starters / player checks
        _st_need = _pr_tipoff_index(g) if _st_on and _st_this and _slug_app not in _st_saved else None
        # CONFIRMED CHANGE (requested: everything in the data folder; the Title and player-number checks are done in the
        # Streamlit app, not review.html pages). A game's open review is its package in <data>/play_review/<game>/. With
        # PLAY_REVIEW_QUEUES = "separate" it's rebuilt once EITHER part is saved (the saved part moves on to its next plays,
        # the other keeps its plays); "together" = only once BOTH are saved. Nothing saved = no new run
        # (PLAY_REVIEW_REQUIRE_SAVED = False skips that).
        if os.path.exists(os.path.join(_pkg, "review.json")):
            try:
                with open(os.path.join(_pkg, "review.json"), encoding="utf-8") as fh:
                    _pkg_doc = json.load(fh)
                _pkg_run = _pkg_doc.get("run")
                _open = set()
                for _pl_ in _pkg_doc.get("plays", []):
                    _open |= set(_pl_.get("parts") or ["titles", "players"])
                _saved = _run_parts_saved(_slug_app, _pkg_run)
                _done_now = (bool(_saved & _open) if _sep else {"titles", "players"} <= _saved)
                _has_st = "starters" in _open
                if _done_now:
                    shutil.rmtree(_pkg, ignore_errors=True)
                    _what = " and ".join({"titles": "Title checks", "players": "player checks"}[x] for x in sorted(_saved & _open))
                    print(f"Play review: {gd} {gc} -- {_what} of review run {_pkg_run} saved; a new batch is built"
                          + ("" if _open <= _saved else " (the part not saved yet keeps its plays)"), flush=True)
                elif globals().get("PLAY_REVIEW_REBUILD_STALE", True) and _pr_pkg_stale(_pkg_doc, g):
                    # CONFIRMED CHANGE (requested: sharp, one-frame player checks): an open review whose pictures were drawn
                    # from frames the tracking no longer uses (e.g. the old 1280 web captures, before the Synergy-export
                    # restart) or without the naming frame is rebuilt -- nothing on it is saved, so nothing is lost
                    shutil.rmtree(_pkg, ignore_errors=True)
                    print(f"Play review: {gd} {gc} -- its open review (run {_pkg_run}) was built from old frames, old "
                          f"lineups, without team codes or before tracking's latest names; rebuilt on the current tracking (nothing in it was saved)", flush=True)
                elif (_st_need is not None) != _has_st:
                    # the starters check is added to an open batch built before it (or dropped once the starters are saved)
                    shutil.rmtree(_pkg, ignore_errors=True)
                    print(f"Play review: {gd} {gc} -- its open review (run {_pkg_run}) rebuilt "
                          + ("with the STARTERS check (tipoff clip)" if _st_need is not None else
                             "without the starters check (the starters are saved)") + " -- nothing in it was saved", flush=True)
                elif _has_st and _st_need is not None:
                    # the starters check is open and not saved: keep the batch as it is (and stop the notebook below)
                    globals()["_pr_starters_waiting"].append((gd, gc, None))
                    print(f"Play review: {gd} {gc} -- waiting for its STARTERS check (open review run {_pkg_run}) to be "
                          f"saved in the app", flush=True)
                    continue
                elif _ptg_this and globals().get("PLAY_REVIEW_REBUILD_UNSAVED", True):
                    # CONFIRMED CHANGE (requested: "don't check clip 1 yet -- rerun first" kept showing the OLD pictures: an
                    # unsaved batch was kept as it was). In the Player Number Tracking game an unsaved batch is rebuilt from
                    # THIS run's tracking -- the same clips, as tracking sees them now. PLAY_REVIEW_REBUILD_UNSAVED = False =
                    # keep it.
                    shutil.rmtree(_pkg, ignore_errors=True)
                    print(f"Play review: {gd} {gc} -- its open review (run {_pkg_run}) wasn't saved: rebuilt from this run's "
                          f"tracking", flush=True)
                elif globals().get("PLAY_REVIEW_REQUIRE_SAVED", True):
                    print(f"Play review: {gd} {gc} -- no new run: nothing in its open review (run {_pkg_run}) is saved yet "
                          f"(Title checks: Analytics > Film Tagging; player checks: Analytics > Player Number Tracking).", flush=True)
                    continue
            except Exception:
                pass
        g = g.assign(_key=[f"{r.get('game_date')}|{r.get('clip_number')}|{r.get('synergy_string')}" for _, r in g.iterrows()])
        _kn = g["_key"].map(_pr_ck)
        _rc_idx = set()                                   # plays that came back for a re-check (PLAY_REVIEW_RECHECK_CLIPS)
        fresh = g[~_kn.isin(done)]
        # CONFIRMED CHANGE (requested: "the first 5 clips, then groups of 5 after that that haven't had a check run on them"):
        # PLAY_REVIEW_PICK = "next" takes the first PLAY_REVIEW_PLAYS_PER_GAME plays, in game order, that have no saved check yet;
        # "random" is the old behaviour (a random set).
        _mode = str(globals().get("PLAY_REVIEW_PICK", "next")).lower()
        if _mode == "random":
            pool = fresh if len(fresh) else g
            pick = pool.loc[rng.sample(list(pool.index), min(PLAY_REVIEW_PLAYS_PER_GAME, len(pool)))].sort_values("clip_number")
        elif _sep:
            _n = PLAY_REVIEW_PLAYS_PER_GAME
            # (the tipoff clip isn't also a regular player check while it's the starters check)
            _pool = g[~_kn.isin(done_p) & ~g.index.isin([_st_need])]
            # CONFIRMED CHANGE (requested: "after it is done with the starters for this game, I want to see what it assigned for
            # clip #2"). A starters-check game's player checks go in GAME ORDER (clip 2, 3, ... -- the clips before the first
            # substitution, where the starters' looks are used), not returners-first.
            _pp = (_pool.assign(_cn=pd.to_numeric(_pool["clip_number"], errors="coerce")).sort_values("_cn", kind="stable")
                   .drop(columns="_cn") if _st_on and _st_this else _by_returners(_pool)).head(_n)
            # CONFIRMED CHANGE (requested: "why is it building out stuff for other games when I only did the check for starters
            # in a different game" -- 20 player checks were built for Wheaton @ North Park and WashU next to their starters
            # checks). While a game's starters check is open, it gets NO other player checks: the next clips come once all ten
            # starters are identified.
            if _st_need is not None or _ptg_this is False:
                _pp = _pp.iloc[0:0]
            # CONFIRMED CHANGE (requested: "stop moving forward with clips 9 and later"): no new player checks past
            # TRACK_HOLD_AT_CLIP in the Player Number Tracking game (the re-checks below still come)
            _hold = (ptg_setting("TRACK_HOLD_AT_CLIP", gd, gc) if "ptg_setting" in globals()
                     else globals().get("TRACK_HOLD_AT_CLIP"))      # (can be per game -- see ptg_setting, 46)
            if _hold and _ptg_this and len(_pp):
                _pp = _pp[~(pd.to_numeric(_pp["clip_number"], errors="coerce") > int(_hold))]
            # CONFIRMED CHANGE (requested: "can we go back to checking clip 1 -- I just want to make sure that each clip is
            # getting the correct players"). PLAY_REVIEW_RECHECK_CLIPS (clip numbers) come back as player checks -- first in
            # the batch, as the tracking sees them NOW -- until a player check of that clip is saved after
            # PLAY_REVIEW_RECHECK_SINCE. Your earlier checks of them are kept; the new ones are added (the latest wins on the
            # same box).
            _rc_v = (ptg_setting("PLAY_REVIEW_RECHECK_CLIPS", gd, gc, []) if "ptg_setting" in globals()
                     else globals().get("PLAY_REVIEW_RECHECK_CLIPS"))   # (can be per game -- see ptg_setting, 46)
            _rc = [int(x) for x in (_rc_v or []) if str(x).strip().isdigit()]
            if _rc and _st_need is None and _ptg_this is not False:
                _since = pd.to_datetime(globals().get("PLAY_REVIEW_RECHECK_SINCE"), utc=True, errors="coerce")
                _redone = _pr_rechecked_keys(_since)
                _redo = g[pd.to_numeric(g["clip_number"], errors="coerce").isin(_rc) & ~_kn.isin(_redone)]
                if len(_redo):
                    _rc_idx = set(_redo.index)
                    _pp = pd.concat([_redo, _pp[~_pp.index.isin(_redo.index)]])
                    print(f"Play review: {gd} {gc} -- clip(s) {', '.join(str(x) for x in sorted(pd.to_numeric(_redo['clip_number'], errors='coerce').dropna().astype(int)))} "
                          f"come back for a re-check (PLAY_REVIEW_RECHECK_CLIPS)", flush=True)
            # Title checks: only clips a coach already tagged (a Synergy Title) -- untagged clips are tagged in their own
            # Film Tagging batch (requested: tagging only on Analytics > Film Tagging, no duplicate plays)
            _tagged = g["decode_quality"].astype(str).ne("Untagged") if "decode_quality" in g.columns \
                else pd.Series(True, index=g.index)
            _pt = g[~_kn.isin(done_t) & _tagged].sort_values("clip_number", kind="stable").head(_n)
            if not len(_pp) and not len(_pt) and _st_need is None:
                print(f"Play review: {gd} {gc} -- every play already has its checks; nothing new to review", flush=True)
                continue
            pick = g.loc[sorted(set(_pp.index) | set(_pt.index), key=lambda i: list(g.index).index(i))]
            pick = pick.sort_values("clip_number", kind="stable")
        else:
            if not len(fresh) and _st_need is None:
                print(f"Play review: {gd} {gc} -- every play already has a check; nothing new to review", flush=True)
                continue
            pick = _by_returners(fresh).head(PLAY_REVIEW_PLAYS_PER_GAME).sort_values("clip_number", kind="stable")
        _parts_of = {}
        for _i in pick.index:
            if _sep and _mode != "random":
                _parts_of[_i] = [x for x, sub in (("titles", _pt), ("players", _pp)) if _i in sub.index]
            else:
                _parts_of[_i] = ["titles", "players"]
        slug = re.sub(r"[^A-Za-z0-9]+", "_", f"{gd}|{gc}").strip("_")
        # scratch folder for this game's pictures / clips while they're built; the finished review goes to <data>/play_review
        rdir = tempfile.mkdtemp(prefix=f"play_review_{slug}_")
        # CONFIRMED CHANGE (requested: every clip has 10 players, but many pictures show fewer boxes -- coaches can now mark
        # players with NO box). The player-check picture gets a faint grid (PLAY_REVIEW_GRID = (columns, rows); None = off).
        _grid = globals().get("PLAY_REVIEW_GRID", (12, 8))
        gnums = _trk_numbers_for_game(gd, gc)
        numtxt = lambda n: f"#{gnums.get(str(n).lower(), '?')} {str(n).split()[-1]}"
        # CONFIRMED BUG (fixed; banked Thiel@UWPlatteville player check listed only "WIS #22 Max Lucey"): g holds only the
        # TRACKED clips (one, before the starters check), so the roster came from that clip alone. It now comes from every
        # clip of the game in play_calls.
        _g_all = g
        try:
            _pcs = play_calls
            _g_all = _pcs[(_pcs["game_date"] == gd) & (_pcs["game_code"] == gc)]
            if _g_all.empty:
                _g_all = g
        except Exception:
            _g_all = g
        _rosters_pr = _tag_rosters(_g_all) if "_tag_rosters" in globals() else {}
        _items = [(_ri, r, _parts_of.get(_ri, ["titles", "players"])) for _ri, r in pick.iterrows()]
        if _st_need is not None:
            _items.insert(0, (_st_need, g.loc[_st_need], ["starters"]))   # the STARTERS check (tipoff clip) first
        plays = []
        print(f"Play review: {gd} {gc}: building {len(_items)} play(s) -- pictures, close-ups and a video of each...", flush=True)
        _pg_t0, _pg_st = time.time(), {}
        for _pg_i, (_ri, r, _parts) in enumerate(_items, 1):
            _pr_progress(f"[play review] {gc} plays built", _pg_i - 1, len(_items), _pg_t0, _pg_st)
            _is_st = "starters" in _parts
            files = [f for f in str(r["track_files"]).split(";") if f]
            rows = pt[pt["clip_key"] == r["track_clip_key"]].to_dict("records")
            if rows and not any(rr_.get("side") in ("offense", "defense") for rr_ in rows):
                rows = [dict(rr_, side="unknown") for rr_ in rows]          # (see _PR_SIDES)
                print(f"  [play review] {gc} clip {r.get('clip_number')}: tracking hasn't split the players into teams yet "
                      f"-- every box is shown with team '?' so the check can teach it", flush=True)
            n = len(files)
            cn = int(r["clip_number"])
            # CONFIRMED BUG (fixed; the review showed the SAME picture for different plays): picture / clip files were named from
            # the clip number, and a game exported with every clip number = 0 (WWW@AC) wrote all 20 plays to clip_000_*.jpg, so
            # the last play's picture overwrote the others. Files now carry the play's position in the review as well.
            fid = f"{cn:03d}_{len(plays):02d}"
            # this clip's own frames a second (a PLAYER_TRACKING_GAMES game is captured at 8, the others at 4)
            fps = _trk_clip_fps(r, _fps0) if "_trk_clip_fps" in globals() else _fps0
            # pictures: the start and the end of the play, most players visible
            t_end = pd.to_numeric(r.get("track_finish_frame"), errors="coerce")
            end_hi = int(min(n - 1, t_end)) if pd.notna(t_end) else n - 1
            # CONFIRMED CHANGE (requested: "1 frame for player number tracking per play"): ONE picture per play -- the frame of the
            # whole clip where the most players are visible (PLAY_REVIEW_PICTURES = 2 brings back the start + end pair).
            if int(globals().get("PLAY_REVIEW_PICTURES", 1)) >= 2:
                picks_ = [("start", _val_frame_pick(rows, 0, max(1, int(0.25 * n)))),
                          ("end", _val_frame_pick(rows, int(max(0, end_hi - 2 * fps)), end_hi, prefer_late=True))]
            else:
                # CONFIRMED CHANGE (requested: ONE frame per video, sharp): the tracking's naming frame -- the sharpest frame
                # with the most players, the one the jersey numbers were read on (track_name_frame). Older tracking runs
                # without it fall back to the frame with the most players.
                _nf = pd.to_numeric(r.get("track_name_frame"), errors="coerce")
                picks_ = [("frame", int(_nf) if pd.notna(_nf) and 0 <= int(_nf) < n
                           else _val_frame_pick(rows, 0, max(0, n - 1)))]
            # CONFIRMED CHANGE (requested: "after the initial save of the player numbers for the starters, I would like it to
            # take a new frame at a different time during the clip"). A starters check that comes back (not all ten
            # identified yet) shows a frame at least STARTERS_NEW_FRAME_GAP_S (2) seconds from every frame already saved for
            # it -- the one there with the most players -- so players hidden or boxless before can show up.
            _alt = False
            # CONFIRMED CHANGE (requested: "go back to another frame for clip 1 -- make sure everything is carrying correctly
            # through the first clip"). A re-checked clip (PLAY_REVIEW_RECHECK_CLIPS) also shows a NEW moment: at least
            # PLAY_REVIEW_RECHECK_GAP_S (3) seconds from every frame of it you've already checked, picked like the starters' one.
            _is_rc = _ri in _rc_idx and "players" in _parts
            if _is_st or _is_rc:
                _used = _pr_starters_used_t(_slug_app) if _is_st else _pr_checked_t(r.get("_key"))
                if _used:
                    _gap = max(1, int(round(float(globals().get("STARTERS_NEW_FRAME_GAP_S", 2.0) if _is_st else
                                                  globals().get("PLAY_REVIEW_RECHECK_GAP_S", 3.0)) * fps)))
                    _far = [t_ for t_ in range(n) if min(abs(t_ - u_) for u_ in _used) >= _gap]
                    if _far:
                        # CONFIRMED CHANGE (requested: a smarter next starters picture). Each far-enough frame is scored, not
                        # just by how many players have boxes: + the boxes that could be a starter still missing (a box
                        # unnamed, or named / quietly guessed as one of the missing starters), - boxes that overlap another
                        # box (two players stacked -- the one behind is hard to name). STARTERS_FRAME_SMART = False = the
                        # old most-boxes frame.
                        _smart = bool(globals().get("STARTERS_FRAME_SMART", True))
                        try:
                            _miss = {_pr_nk(x_) for x_ in ((_st_partial.get(_slug_app) or {}).get("missing") or [])}
                        except Exception:
                            _miss = set()
                        try:
                            from PIL import Image as _Im_
                            _Hpx = _Im_.open(os.path.join(VISION_FRAMES_DIR, files[0])).size[1] if _smart else 0
                        except Exception:
                            _Hpx, _smart = 0, False
                        _cnt, _bx = {}, {}
                        _farset = set(_far)
                        for rr_ in rows:
                            if rr_.get("side") not in ("offense", "defense"):
                                continue
                            _nm_ = rr_.get("name") if isinstance(rr_.get("name"), str) else None
                            _gs_ = rr_.get("guess_name") if isinstance(rr_.get("guess_name"), str) else None
                            _hint = (_nm_ is None) or bool(_miss and (_pr_nk(_nm_) in _miss or (_gs_ and _pr_nk(_gs_) in _miss)))
                            if _nm_ is None and _gs_ and _miss and _pr_nk(_gs_) in _miss:
                                _hint = 2                          # quietly guessed as a missing starter: the best hint
                            for p_ in _trk_json.loads(rr_["path"]):
                                t_ = int(p_[0])
                                if t_ not in _farset:
                                    continue
                                _cnt[t_] = _cnt.get(t_, 0) + 1
                                if _smart and len(p_) >= 6:
                                    hh_ = float(p_[3]) * _Hpx
                                    x_, y_ = float(p_[4]), float(p_[5])
                                    _bx.setdefault(t_, []).append(((x_ - 0.21 * hh_, y_ - hh_, x_ + 0.21 * hh_, y_), int(_hint)))
                        def _iou_(a_, b_):
                            ix_ = max(0.0, min(a_[2], b_[2]) - max(a_[0], b_[0]))
                            iy_ = max(0.0, min(a_[3], b_[3]) - max(a_[1], b_[1]))
                            in_ = ix_ * iy_
                            un_ = (a_[2] - a_[0]) * (a_[3] - a_[1]) + (b_[2] - b_[0]) * (b_[3] - b_[1]) - in_
                            return in_ / un_ if un_ > 0 else 0.0
                        def _score_(t_):
                            bs_ = _bx.get(t_) or []
                            if not _smart or not bs_:
                                return float(_cnt.get(t_, 0))
                            over_ = sum(1 for j_, (b1_, _h1) in enumerate(bs_)
                                        if any(_iou_(b1_, b2_) > 0.15 for k_, (b2_, _h2) in enumerate(bs_) if k_ != j_))
                            hint_ = sum(h_ for _b, h_ in bs_ if h_)
                            return len(bs_) + 1.0 * hint_ - 1.5 * over_
                        _best_t = max(_far, key=lambda t_: (round(_score_(t_), 2), _cnt.get(t_, 0),
                                                           min(abs(t_ - u_) for u_ in _used)))
                        picks_ = [("frame", _best_t)]
                        _alt = True
            # CONFIRMED CHANGE (requested: "go back to just checking different frames of clip 1 -- 3 different times during
            # clip 1"). A re-checked clip shows PLAY_REVIEW_RECHECK_FRAMES (3) pictures, one in each part of the clip (start /
            # middle / end), each the moment there with the most players. Frames you already checked are skipped unless
            # PLAY_REVIEW_RECHECK_REUSE = True (on a checked frame the boxes you checked just show your own answers back).
            _nrc = int(globals().get("PLAY_REVIEW_RECHECK_FRAMES", 1) or 1)
            # CONFIRMED CHANGE (requested: PLAYER_TRACKING_TYPE "Starters" -- 3 frames of the first clip until all 10 starters
            # are listed): the STARTERS check shows STARTERS_PICTURES frames (start / middle / end of the tipoff clip), each
            # the moment there with the most players, skipping moments already saved.
            _nst = int(globals().get("STARTERS_PICTURES", 1) or 1)
            if _is_st and _nst >= 2 and n > 0:
                _nrc = _nst
            if ((_is_rc and _nrc >= 2) or (_is_st and _nst >= 2)) and n > 0:
                _used_rc = _pr_starters_used_t(_slug_app) if _is_st else _pr_checked_t(r.get("_key"))
                _reuse = bool(globals().get("PLAY_REVIEW_RECHECK_REUSE", False))
                _cnt_rc = {}
                for rr_ in rows:
                    if rr_.get("side") not in ("offense", "defense"):
                        continue
                    for p_ in _trk_json.loads(rr_["path"]):
                        _cnt_rc[int(p_[0])] = _cnt_rc.get(int(p_[0]), 0) + 1
                _near = max(1, int(round(1.0 * fps)))          # a new frame stays 1 s from a checked one
                picks_ = []
                for s_ in range(_nrc):
                    lo_, hi_ = int(n * s_ / _nrc), max(int(n * (s_ + 1) / _nrc) - 1, int(n * s_ / _nrc))
                    mid_ = (lo_ + hi_) // 2
                    prev_ = [u for u in _used_rc if lo_ <= u <= hi_]
                    if _reuse and prev_:
                        t_ = min(prev_, key=lambda u: abs(u - mid_))
                    else:
                        cands = [t2 for t2 in range(lo_, hi_ + 1)
                                 if _cnt_rc.get(t2, 0) and all(abs(t2 - u) >= _near for u in _used_rc)] \
                            or [t2 for t2 in range(lo_, hi_ + 1) if _cnt_rc.get(t2, 0)] or [mid_]
                        t_ = max(cands, key=lambda t2: (_cnt_rc.get(t2, 0), -abs(t2 - mid_)))
                    picks_.append(("frame", int(t_)))
                _alt = True
            clock = r.get("time_remaining_seconds")
            clock_txt = f"{r.get('period', '')} {int(clock // 60)}:{int(clock % 60):02d}" if pd.notna(clock) else "(no clock)"
            lu = lambda side: ", ".join(numtxt(nm) for nm in _trk_five(r.get(f"{side}_lineup"))) or "(lineup unknown)"
            pics = []
            if "players" not in _parts and not _is_st:
                picks_ = []                    # a Title-check-only play: no player pictures / close-ups to build
            for which, t in picks_:
                if t is None or t >= n or any(p_["t"] == t for p_ in pics):
                    continue
                img_path = os.path.join(VISION_FRAMES_DIR, files[t])
                if not os.path.exists(img_path):
                    continue
                from PIL import Image
                boxes = _pr_boxes(rows, t, Image.open(img_path).size[1], numtxt)
                _pr_guess_among_left(boxes, rows, r)
                for b in boxes:                # last season's senior (between seasons): the app lists him after the returners
                    if _dep and b.get("name") and _pr_nk(b["name"]) in _dep:
                        b["departed"] = True
                header = [f"Clip {cn}  {clock_txt}  {str(r.get('synergy_string'))[:100]}",
                          (f"STARTERS -- the first possession of the game, {t / fps:.1f} s into the clip"
                           + (" (a NEW moment -- not the frame you saved before)" if _alt else "")
                           + ": name every box, confirm each team's five starters" if _is_st else
                           f"{'START' if which == 'start' else 'END'} of the play -- {t / fps:.1f} s into the clip" if which != "frame"
                           else f"Frame for the player check -- {t / fps:.1f} s into the clip"
                           + (" (a NEW moment -- not one you checked before)" if _alt else ", the sharpest with the most players")),
                          f"OFFENSE (orange) {r.get('offense_team')}: {lu('offense')}",
                          f"DEFENSE (blue)  {r.get('defense_team')}: {lu('defense')}",
                          "Solid box = identified from evidence; DASHED box with ? = best guess; grey = not named"
                          + ("   |   A player with NO box? Pick the grid square at his feet in the app" if _grid else "")]
                fname = f"clip_{fid}_{'a_start' if which == 'start' else 'c_frame' if which == 'frame' else 'b_end'}" \
                        + (f"_{len(pics) + 1}" if len(picks_) > 1 and which == "frame" else "") + ".jpg"
                _fw, _fh = Image.open(img_path).size
                # CONFIRMED CHANGE (requested: the pictures were blurry): a full-width frame (Synergy export, 1920) is drawn at
                # its own size -- it used to be blown up 1.6x and then shrunk back to 1640, softening it twice. Small
                # frames are still enlarged 1.6x.
                _sc = 1.0 if _fw >= 1600 else 1.6
                _val_draw(img_path, boxes, header, os.path.join(rdir, fname), grid=_grid, scale=_sc)
                # where each box sits on the PICTURE, as fractions of its width / height (the frame is drawn _sc x under
                # a header) -- the app lets a coach click a box in the picture (requested)
                _hh = 24 * len(header) + 10
                for b in boxes:
                    x1, y1, x2, y2 = b["box"]
                    b["nbox"] = [round(x1 / _fw, 4), round((y1 * _sc + _hh) / (_fh * _sc + _hh), 4),
                                 round(x2 / _fw, 4), round((y2 * _sc + _hh) / (_fh * _sc + _hh), 4)]
                # CONFIRMED CHANGE (requested: much clearer pictures for the player-number checks). A zoomed close-up of every
                # box (head and chest, where the number is) cut from the ORIGINAL captured frame -- not the picture with
                # boxes drawn on it -- enlarged with Lanczos and shown beside the box's row in the app. Stored in the box
                # as a small JPEG data URI (box["crop"]).
                if globals().get("PLAY_REVIEW_CROPS", True):
                    try:
                        _src = Image.open(img_path).convert("RGB")
                        _fcache = {}
                        for b in boxes:
                            b["crop"] = _pr_box_crop(_src, b["box"])
                            # close-ups come from the same one frame (requested: one frame per video) unless
                            # PLAY_REVIEW_CROP_BEST_FRAME is turned back on
                            if globals().get("PLAY_REVIEW_CROP_BEST_FRAME", False):
                                _bi = _pr_best_instance(rows, b["track"], t, files, fps, _fcache)
                                if _bi is not None and _bi[1] != t:
                                    _fp2 = os.path.join(VISION_FRAMES_DIR, files[_bi[1]])
                                    _c2 = _pr_box_crop(Image.fromarray(_fcache[_fp2]), _bi[0])
                                    if _c2:
                                        b["crop"], b["crop_s"] = _c2, round(_bi[1] / fps, 1)
                    except Exception as _ce:
                        print(f"  [play review] close-ups not made ({type(_ce).__name__}: {_ce})", flush=True)
                pics.append({"which": which, "image": fname, "frame_file": files[t], "t": int(t), "boxes": boxes,
                             "alt_frame": bool(_alt),
                             "grid": list(_grid) if _grid else None, "W": int(_fw), "H": int(_fh)})
            clip_file = _pr_clip(files, rows, numtxt, os.path.join(rdir, f"clip_{fid}"), fps=fps) if PLAY_REVIEW_VIDEO else None
            # the Title review part (same logic as the Auto-Title review)
            tagged = any(_tr_val(r.get(f"coach_{f}")) is not None for f, _ in _TR_FIELDS)
            fields = []
            for f, label in _TR_FIELDS:
                cv = _tr_val(r.get(f"coach_{f}"))
                av, ac, note = _tr_auto(r, f, tagged)
                # CONFIRMED CHANGE (coaches tag in the app now): a clip with no Title shows EVERY field (except the
                # Synergy-named screener), so it can be tagged even where the automatic Title has no answer yet
                if cv is None and av is None and (tagged or f == "screener"):
                    continue
                # untrusted fields (Tag model not better than guessing yet) are offered, never prefilled
                sure = (av is not None and ac is not None and ac >= min_c
                        and (tag_field_trusted(f) if "tag_field_trusted" in globals() else True))
                fields.append({"field": f, "label": label, "coach": cv, "auto": av, "conf": round(ac, 2) if ac is not None else None,
                               "sure": sure, "same": (_tr_same(cv, av) if cv is not None and sure else None), "note": note})
            url, pos = _pr_synergy(r)
            vs = pd.to_numeric(r.get("video_start_s"), errors="coerce")
            plays.append({"clip_key": r["_key"], "clip_number": cn, "clock": clock_txt, "parts": _parts,
                          # its play-by-play row (the app shows the review inside that row of the play-by-play)
                          "pbp_event_order": (float(r["pbp_event_order"]) if pd.notna(pd.to_numeric(r.get("pbp_event_order"), errors="coerce"))
                                              else None),
                          "synergy": str(r.get("synergy_string") or ""), "coach_title": _tr_val(r.get("play_title")),
                          "auto_title": _tr_title(r, tagged),
                          "film": _tr_film(r.get("track_clip_key")),
                          "validation": bool(r.get("tag_validation")) if pd.notna(r.get("tag_validation")) else False,
                          "clip": clip_file, "clip_kind": ("video" if str(clip_file).endswith(".mp4") else "image"),
                          "poster": (f"clip_{fid}_poster.jpg"
                                     if clip_file and os.path.exists(os.path.join(rdir, f"clip_{fid}_poster.jpg")) else None),
                          "fid": fid,
                          "synergy_url": url,
                          "synergy_pos": int(pos) if pd.notna(pos) else None,
                          "video_at": (f"{int(vs // 60)}:{int(vs % 60):02d}" if pd.notna(vs) else None),
                          "pictures": pics, "fields": fields,
                          "five": {"offense": _trk_five(r.get("offense_lineup")), "defense": _trk_five(r.get("defense_lineup"))},
                          # CONFIRMED CHANGE (requested: the dropdown says "UWW #12 Marino" / "NPA #0 ...", not "really #12"):
                          # each side's team, so the app can put the team's three-letter code on every player
                          "teams": {sd: (str(r.get(f"{sd}_team")) if pd.notna(r.get(f"{sd}_team")) else "")
                                    for sd in ("offense", "defense")},
                          # CONFIRMED BUG (fixed; clip 29, no clock: "this one has no roster"): a side whose five isn't known gets
                          # that team's roster for the game, so "really ..." in the player check still lists names and numbers
                          # (the STARTERS check: both teams' whole rosters for the game, after the five on the floor)
                          "roster": {sd: [n for n in _rosters_pr.get(str(r.get(f"{sd}_team")), [])
                                          if n not in _trk_five(r.get(f"{sd}_lineup"))]
                                     for sd in ("offense", "defense") if len(_trk_five(r.get(f"{sd}_lineup"))) < 5 or _is_st},
                          "five_labels": {nm: f"{numtxt(nm).split(' ')[0]} {nm}" for side in ("offense", "defense")
                                          for nm in _trk_five(r.get(f"{side}_lineup"))
                                          + (_rosters_pr.get(str(r.get(f"{side}_team")), [])
                                             if len(_trk_five(r.get(f"{side}_lineup"))) < 5 or _is_st else [])},
                          **({"kind": "starters"} if _is_st else {}),
                          # (the starters saved so far, when not all ten are identified yet: the app starts from them)
                          **({"starters_prev": _st_partial[_slug_app]["starters"],
                              "starters_missing": _st_partial[_slug_app]["missing"]}
                             if _is_st and _slug_app in _st_partial else
                             # CONFIRMED CHANGE (requested: starters from Synergy's box score for banked games): nothing
                             # saved yet -> the app starts from Synergy's ten starters
                             ({"starters_prev": _syn_st, "starters_missing": [n for v in _syn_st.values() for n in v]}
                              if _is_st and (_syn_st := _pr_synergy_starters(gd, g)) else {}))})
        # every answer already known for each field (coaches' Titles and the model's answers, all games) -- offered as
        # suggestions for a typed answer, so it matches an existing spelling (page and app)
        vocab = _pr_vocab_now()
        # CONFIRMED CHANGE (requested: the play reviews inside the Streamlit app, saved to GitHub; no more review.html).
        # The open review goes to the app's data folder (_pr_app_dir()/play_review/<game>/): review.json + each play's
        # video, cover image and pictures (1100 px). Commit / push it with the rest of the data; the app saves each
        # coach's answers to data/play_review_saves, which the parser reads after a git pull. One package per game:
        # a new run replaces it, and it's removed once its run has a saved review.
        try:
            _export_play_review_to_app(rdir, slug, f"{gd}|{gc}", stamp, plays, vocab)
            shutil.rmtree(rdir, ignore_errors=True)
        except Exception as _ae:
            print(f"  [play review] not exported to the app: {type(_ae).__name__}: {_ae} (scratch files kept in {rdir})", flush=True)
        _nt = sum("titles" in p_.get("parts", []) for p_ in plays)
        _np = sum("players" in p_.get("parts", []) for p_ in plays)
        _rng = lambda part: (lambda cs: f"clips {min(cs)}-{max(cs)}" if cs else "none")(
            [p_["clip_number"] for p_ in plays if part in p_.get("parts", [])])
        print(f"Play review: {gd} {gc}: {_nt} Title check(s) ({_rng('titles')}) -- Analytics > Film Tagging; {_np} player check(s) "
              f"({_rng('players')}) -- Analytics > Player Number Tracking "
              f"({'next unreviewed, in game order' if _mode != 'random' else 'random'})", flush=True)
        _stp = next((p_ for p_ in plays if p_.get("kind") == "starters"), None)
        if _stp is not None:
            globals()["_pr_starters_waiting"].append((gd, gc, f"clip {_stp['clip_number']}, {_stp['clock']}"))
            _nb = sum(len(pic_.get("boxes") or []) for pic_ in _stp.get("pictures") or [])
            _nn = sum(1 for pic_ in _stp.get("pictures") or [] for b_ in pic_.get("boxes") or [] if b_.get("name"))
            if _stp.get("starters_missing"):
                print(f"Play review: {gd} {gc}: starters not all identified yet -- still to put on a player: "
                      f"{', '.join(_stp['starters_missing'])} (clip 2 waits until all ten are)", flush=True)
            print(f"Play review: {gd} {gc}: STARTERS check on the first possession (clip {_stp['clip_number']}, "
                  f"{_stp['clock']}) -- {_nb} box(es), {_nn} named by tracking; validate it at the top of Analytics > "
                  f"Player Number Tracking", flush=True)
            _r0 = g.loc[_st_need]
            _c0 = pd.to_numeric(_r0.get("time_remaining_seconds"), errors="coerce")
            if str(_r0.get("period")) != "H1" or pd.isna(_c0) or _c0 < 1140:
                print(f"  [starters] NOTE: the game's first TRACKED clip isn't at the opening tip ({_stp['clock']}) -- the "
                      f"five on the floor may not be the starters; pick the real starters in the app", flush=True)
    # CONFIRMED CHANGE (requested: "these games for the Player Number Tracking aren't using the latest version, so can they be
    # removed from the application?" -- WWW@AC, WWW@COE, WOS@WWW and MarianWI@MSOE still showed batches built on the old
    # frames before the tracking restart). An open batch for a game with no player tracks this run, or outside this run, is
    # removed from the app. Checks already saved are kept (play_review_saves) and still count.
    if not PLAY_REVIEW_ONLY_GAME:
        for _d in sorted(glob.glob(os.path.join(_pr_app_dir(), "play_review", "*"))):
            if os.path.isdir(_d) and os.path.basename(_d) not in _keep_slugs:
                shutil.rmtree(_d, ignore_errors=True)
                print(f"Play review: removed the old player-check batch {os.path.basename(_d)} from the app -- no player "
                      f"tracks for that game this run (saved checks are kept)", flush=True)


# ---- Film Tagging queue: the clips with no tag yet, in game order, Titles only -------------------------------------------
# CONFIRMED CHANGE (requested: coaches tag games in the app only, not in Synergy's Title field). The Play review only takes
# 5 tracked plays a game at a time (it's built for the player checks). Tagging a game needs more: every captured clip of
# every game (ours and the upcoming opponent's) that has no tag yet goes into a batch (UWW games: all of our offense, then all
# of our defense; other games: PLAY_TAG_PER_GAME_OTHER at a time, in game order -- see the CONFIRMED CHANGE below), into a
# Titles-only package in <data>/play_tag/<game>/ -- the play as a short video, the automatic Title and one column per
# field. The app shows it on Analytics > Film Tagging; what a coach saves there is the clip's tag (play-calls cell:
# _pl_apply_app_tags). A game gets its next batch once the open one is saved (PLAY_TAG_REQUIRE_SAVED).
def _tag_titles_saved(slug_game, run):
    for f in glob.glob(os.path.join(_review_saves_dir(), "*.json")):
        d = _review_doc(f)
        if d is None or str(d.get("run")) != str(run):
            continue
        if re.sub(r"[^A-Za-z0-9]+", "_", str(d.get("game"))).strip("_") != slug_game:
            continue
        if "titles" in _review_parts(d):
            return True
    return False


def _pr_film_here(r):
    """True when a clip's film is on disk: its tracking frames (or, without them, its 5 frames) exist -- as JPEGs, inside a
    Synergy export or a frame archive (the frame hooks make those count), or as a lean-mode play video."""
    for col in ("track_files", "frame_files"):
        f0 = next((f for f in str(r.get(col) or "").split(";") if f and f != "nan"), None)
        if not f0:
            continue
        p0 = os.path.join(VISION_FRAMES_DIR, f0)
        return os.path.exists(p0) or bool(globals().get("vision_clip_media") and vision_clip_media([f0]))
    return False


def _tag_rosters(g):
    """{team: every player who was on the floor for that team in this game} -- from all of the game's clip lineups."""
    out = {}
    for _, r in g.iterrows():
        for side in ("offense", "defense"):
            team = r.get(f"{side}_team")
            if isinstance(team, str) and team.strip():
                out.setdefault(team, set()).update(_trk_five(r.get(f"{side}_lineup")))
    # CONFIRMED CHANGE (requested: rosters for games with no play-by-play -- banked games): every player Synergy names with a
    # number in the game's play descriptions ("0 Logan Luxem > ...") is added to the team that had the ball on that clip,
    # so the lists offer both teams' players even when no lineup is known.
    for _, r in g.iterrows():
        team = r.get("offense_team")
        if isinstance(team, str) and team.strip():
            for _j, _n in re.findall(r"(?:^|>)\s*(\d{1,2})\s+([A-Za-z][^>]*?)\s*(?=>|$)", str(r.get("synergy_string") or "")):
                # CONFIRMED BUG (fixed; the player lists offered "WIS #1 Pts" / "THI #1 Pts"): Synergy's "... Foul > 1 Pts"
                # (the and-one) looked like player #1 "Pts". Only a name of 2+ words that isn't a stat is a player.
                _n = _n.strip()
                if len(_n.split()) < 2 or re.search(r"(?i)\b(pts?|points?|fga?|fta?|3pt|2pt|shots?|fouls?|free throws?)\b", _n):
                    continue
                out.setdefault(team, set()).add(_n)
    return {t: sorted(n for n in v if n) for t, v in out.items()}


def _tag_people(r, rosters, _gn):
    """A Film Tagging play's offense / defense, both fives with jersey numbers, and -- for a side whose five isn't known
    (CONFIRMED BUG, fixed: "a few times player numbers and names are not showing up") -- that team's roster for the game,
    so the Trigger / Screener / Screen defender lists are never empty."""
    _cl = lambda v: None if v is None or (isinstance(v, float) and pd.isna(v)) else str(v)
    five = {"offense": _trk_five(r.get("offense_lineup")), "defense": _trk_five(r.get("defense_lineup"))}
    roster = {}
    for side in ("offense", "defense"):
        if len(five[side]) < 5:
            team = _cl(r.get(f"{side}_team"))
            roster[side] = [n for n in rosters.get(team, []) if n not in five[side]] if team else []
    names = [nm for side_ in ("offense", "defense") for nm in five[side_] + roster.get(side_, [])]
    return {"offense": _cl(r.get("offense_team")), "defense": _cl(r.get("defense_team")), "five": five, "roster": roster,
            "five_labels": {nm: (f"#{_gn[str(nm).lower()]} {nm}" if _gn.get(str(nm).lower()) else nm) for nm in names}}


def _tag_fields(r):
    """One Film Tagging play's fields: the automatic answer for each (Tag model), its confidence, and whether it's trusted."""
    min_c = float(globals().get("TAG_MODEL_MIN_CONFIDENCE", 0.6))
    fields = []
    for f, label in _TR_FIELDS:
        if f == "screener":
            continue
        av, ac, note = _tr_auto(r, f, False)
        if globals().get("FILM_TAGGING_SUGGESTIONS", True) is False:     # (parser_models option) no suggestions at all
            av, ac, note = None, None, ""
        # CONFIRMED CHANGE (requested: coaches complained it "always just puts Motion and 5 Out"): a field whose model isn't
        # trusted (not 5+ points better than always guessing on 50+ held-out plays -- see Tag model) gets NO suggestion; its
        # list starts blank. Synergy's own Transition answer for Situation is kept.
        if ("tag_field_trusted" in globals() and not tag_field_trusted(f)
                and not (f == "situation" and note == "from Synergy's play type")):
            av, ac, note = None, None, ""
        # untrusted fields (Tag model not better than guessing yet) are offered, never prefilled
        sure = (av is not None and ac is not None and ac >= min_c
                and (tag_field_trusted(f) if "tag_field_trusted" in globals() else True))
        fields.append({"field": f, "label": label, "coach": None, "auto": av,
                       "conf": round(ac, 2) if ac is not None else None, "sure": sure, "same": None, "note": note})
    return fields


def _tag_refresh_people(pkg, g, gd, gc):
    """An open (unsaved) Film Tagging batch keeps its plays, but who was on offense / defense and the two fives are updated
    from today's play calls. CONFIRMED BUG (fixed with the team-code fix in Play calls): batches built before it listed our
    five as the offense on the opponent's possessions (the Screener list showed UWW players)."""
    rj = os.path.join(pkg, "review.json")
    try:
        with open(rj, encoding="utf-8") as fh:
            doc = json.load(fh)
    except Exception:
        return
    by_key = {_pl_ckey_norm(f"{r.get('game_date')}|{r.get('clip_number')}|{r.get('synergy_string')}"): r for _, r in g.iterrows()}
    try:
        _gn = _trk_numbers_for_game(gd, gc) if "_trk_numbers_for_game" in globals() else {}
    except Exception:
        _gn = {}
    n = n_auto = 0
    # (12/2) a field added since the batch was built (Play call subcategory) is put into each play, after its play call, and
    # its answer list into the batch -- saves are keyed by field NAME, so nothing saved before changes meaning
    _fl = dict(_TR_FIELDS)
    _voc = _pr_vocab_now() if "_pr_vocab_now" in globals() else {}
    _added = 0
    for pl in doc.get("plays", []):
        _have = [f.get("field") for f in pl.get("fields", [])]
        if "play_call_sub" not in _have and "play_call" in _have:
            pl["fields"].insert(_have.index("play_call") + 1,
                                {"field": "play_call_sub", "label": _fl.get("play_call_sub", "Play call subcategory"),
                                 "coach": None, "auto": None, "conf": None, "sure": False, "same": None, "note": ""})
            _added += 1
    if isinstance(doc.get("vocab"), dict) and "play_call_sub" in _voc:
        doc["vocab"]["play_call_sub"] = _voc["play_call_sub"]
    if _added:
        n += 1
    rosters = _tag_rosters(g)
    _have_pred = any(c.startswith("pred_") for c in g.columns)
    for pl in doc.get("plays", []):
        r = by_key.get(_pl_ckey_norm(pl.get("clip_key")))
        if r is None:
            continue
        new = _tag_people(r, rosters, _gn)
        # (12/26, "Correct everything") the clock shown on the play: the real one (47), not Synergy's. Shown only -- a play is keyed by
        # its date, clip number and Synergy text, so no save or batch changes
        _ck = pd.to_numeric(r.get("time_remaining_seconds"), errors="coerce")
        if pd.notna(_ck) and isinstance(r.get("period"), str) and "clock" in pl:
            new["clock"] = f"{r.get('period')} {int(_ck // 60)}:{int(_ck % 60):02d}"
        if any(pl.get(k) != v for k, v in new.items()):
            pl.update(new)
            n += 1
        # CONFIRMED BUG (fixed; Film Tagging showed "Automatic Title: (bs):" and no suggestion in any list). An open batch
        # kept its automatic answers from the run that BUILT it -- that run had the Tag model off, so every answer was blank,
        # and later runs with the model on never filled them in. The automatic answers and Title are now refreshed from
        # this run's Tag model (only when it ran: a run without it leaves the last ones in place).
        if _have_pred:
            nf, nt = _tag_fields(r), _tr_title(r, False)
            _old = {f_.get("field"): (f_.get("auto"), f_.get("conf"), f_.get("sure")) for f_ in pl.get("fields", [])}
            _new = {f_["field"]: (f_["auto"], f_["conf"], f_["sure"]) for f_ in nf}
            if _old != _new or pl.get("auto_title") != nt:
                _by = {f_["field"]: f_ for f_ in nf}
                for f_ in pl.get("fields", []):           # keep each field's place and anything else on it
                    if f_.get("field") in _by:
                        f_.update({k: _by[f_["field"]][k] for k in ("auto", "conf", "sure", "note")})
                pl["auto_title"] = nt
                n_auto += 1
    if n or n_auto:
        with open(rj, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, default=str)
        print(f"Film Tagging: {gd} {gc}: open batch -- "
              + ", ".join(x for x in (f"offense / defense and lineups updated on {n} play(s)" if n else "",
                                      f"automatic answers updated on {n_auto} play(s)" if n_auto else "") if x),
              flush=True)


# CONFIRMED CHANGE (requested: "Why is this doing work on the Oshkosh film when I have the upcoming opponent being the Wheaton
# game?"). Film Tagging made a batch for EVERY game with film on disk -- the 1/3 Oshkosh game came back once its folder on the
# F: drive could be read again. Now only the games in THIS run get batches (PLAY_TAG_RUN_ONLY, default True) -- the same rule
# the frame archive uses (_fa_current_run): the upcoming opponent's games before facing us, any earlier meeting with them, and
# UWW's most recent game (the one the staff is still reviewing). A game outside the run gets no batch, and its open batch
# (nothing saved in it) leaves the app; answers already saved are kept and still count.
def _tag_run_reason(gd, gc, g):
    """Why this game is part of the current run, or None when it isn't. 'every game' when the run can't be worked out."""
    if "bank_game_for" in globals():
        _tm = tuple(g[c].dropna().astype(str).iloc[0] for c in ("offense_team", "defense_team") if c in g.columns and g[c].notna().any())
        _b = bank_game_for(game_date=gd, teams=_tm + (str(gc),))
        if _b is not None:
            return f"banked for {_b['for']}"
    if not globals().get("PLAY_TAG_RUN_ONLY", True) or "_fa_current_run" not in globals():
        return "every game"
    cur = globals().get("_tag_cur_run")
    if cur is None:
        try:
            cur = globals()["_tag_cur_run"] = _fa_current_run()
        except Exception:
            cur = globals()["_tag_cur_run"] = {}
    if not cur:
        return "every game"
    d = _fa_as_date(gd)
    if d is None:
        return "every game"
    low = str(gc).lower().replace("-", "").replace(" ", "")
    side = g["side"].astype(str) if "side" in g.columns else pd.Series(dtype=str)
    is_uww = side.eq("UWW").any() or any(k in low for k in ("whitewater", "www", "uww"))
    is_opp = side.eq("Opponent").any() or any(w in low for w in _fa_words(globals().get("upcoming_opponent_short") or ""))
    need = {"opp": is_opp, "uww": is_uww, "both": is_uww and is_opp}
    # CONFIRMED CHANGE (requested 11/15: "leave all UWW games open for film tagging during the current season"). Before
    # this, only our MOST RECENT game had a batch, so the morning after a game the previous game's batch left the app --
    # on 11/15 the UWW @ Carroll batch was removed because the 11/14 Ripon game had become our most recent one, and its
    # film could not be exported yet, leaving the coaches nothing of ours to tag. Every UWW game of the CURRENT season now
    # keeps its batch. PLAY_TAG_ALL_UWW_THIS_SEASON = False goes back to our most recent game only.
    if is_uww and globals().get("PLAY_TAG_ALL_UWW_THIS_SEASON", True):
        _sy = globals().get("SEASON_START_YEAR")
        try:
            _s0 = pd.Timestamp(int(_sy), 8, 1).date() if _sy else None
        except Exception:
            _s0 = None
        if _s0 is not None and d >= _s0:
            return "our game this season (PLAY_TAG_ALL_UWW_THIS_SEASON)"
    return next((why for (cd, kind), why in cur.items() if abs((d - cd).days) <= 1 and need.get(kind)), None)


def _tq_fresh_game_skips():
    """CONFIRMED BUG (fixed 12/3: "Why is parser_models doing this work right now? ... HowardPayne@OlivetCollege play videos
    made: 155 / 241"). A coach skipped HowardPayne@OlivetCollege in the app at 20:11, while parser_models was already
    running: 47 had read the saves at 19:24, so the game was not marked skipped, and this step -- which fetches the saves
    branch AGAIN when it starts -- still built its 241-clip batch (~35 minutes of play videos). The whole-game skips are now
    read here from the saves just fetched (latest save per game wins; an "unskipped_game" save undoes it)."""
    import glob, json as _j
    d_ = os.path.join(globals().get("OUTPUT_DIR") or "../data", "play_review_saves")
    last = {}
    for f_ in glob.glob(os.path.join(d_, "*.json")):
        try:
            with open(f_, encoding="utf-8") as fh:
                doc = _j.load(fh)
        except Exception:
            continue
        if not isinstance(doc, dict) or not ("skipped_game" in doc or "unskipped_game" in doc):
            continue
        g_ = str(doc.get("game") or "").strip().lower()
        on = bool(doc.get("skipped_game")) and not bool(doc.get("unskipped_game"))
        when = str(doc.get("saved") or os.path.basename(f_))
        if g_ and (g_ not in last or when >= last[g_][0]):
            last[g_] = (when, on)
    return {g_ for g_, (_w, on) in last.items() if on}


def tag_queue():
    globals()["_tag_cur_run"] = None                     # worked out fresh each run (the upcoming opponent may have changed)
    try:
        _TQ_GAME_SKIPS = _tq_fresh_game_skips()          # (12/3) whole-game skips saved since 47 read the saves
    except Exception:
        _TQ_GAME_SKIPS = set()
    pc = play_calls.copy() if isinstance(globals().get("play_calls"), pd.DataFrame) else pd.DataFrame()
    if pc.empty:
        print("Film Tagging: no play calls yet.")
        return
    if "side" in pc.columns:
        # banked games (BANK_GAMES) are tagged now even while they're "Other" (a later opponent's game)
        _bnk = pd.Series(False, index=pc.index)
        if "bank_game_for" in globals() and bank_games():
            _bnk = pd.Series([bank_game_for(game_date=r.get("game_date"), teams=(r.get("offense_team"), r.get("defense_team"),
                                                                                   r.get("game_code"))) is not None
                              for _, r in pc.iterrows()], index=pc.index)
        pc = pc[pc["side"].isin(["UWW", "Opponent"]) | _bnk]
    has = lambda c: pc[c].notna() if c in pc.columns else pd.Series(False, index=pc.index)
    pc = pc[has("track_files") | has("frame_files")]
    print(f"Film Tagging: checking which of {len(pc):,} captured clip(s) still have their film on disk...", flush=True)
    # CONFIRMED BUG (fixed; Film Tagging listed "2026-03-06 Loras@UWWhitewater -- tag 1 play(s)" with no video: its frames were
    # deleted at the restart on the Synergy exports). A clip is only offered for tagging when its film is on disk, and a batch
    # already in the app for a game with no film left is removed -- it comes back once the game is exported.
    pc = pc[[_pr_film_here(r) for _, r in pc.iterrows()]] if not pc.empty else pc
    if not PLAY_REVIEW_ONLY_GAME:
        _filmed = {f"{gd}|{gc}" for gd, gc in pc[["game_date", "game_code"]].drop_duplicates().itertuples(index=False)} \
            if not pc.empty else set()
        _tbase = os.path.join(_pr_app_dir(), "play_tag")
        for _sub in (sorted(os.listdir(_tbase)) if os.path.isdir(_tbase) else []):
            _rj = os.path.join(_tbase, _sub, "review.json")
            try:
                with open(_rj, encoding="utf-8") as fh:
                    _gm = str(json.load(fh).get("game") or "")
            except Exception:
                continue
            if _gm and _gm not in _filmed:
                shutil.rmtree(os.path.join(_tbase, _sub), ignore_errors=True)
                print(f"Film Tagging: removed the batch for {_gm} from the app -- the game has no film on disk "
                      f"(it comes back once the game is exported)", flush=True)
    if PLAY_REVIEW_ONLY_GAME:
        pc = pc[pc["game_code"].astype(str).str.contains(PLAY_REVIEW_ONLY_GAME, regex=False)]
    if pc.empty:
        print("Film Tagging: no captured clips to tag.")
        return
    print("Film Tagging: reading the coaches' saved answers...", flush=True)
    title_review_answers()
    answered = {_pl_ckey_norm(ck) for (ck, _f) in (globals().get("_title_review_marks") or {})}
    n_per = int(globals().get("PLAY_TAG_PER_GAME", 20))
    stamp = _pr_dt.datetime.now().strftime("%Y%m%d_%H%M%S") + "_tag"
    min_c = float(globals().get("TAG_MODEL_MIN_CONFIDENCE", 0.6))
    if "_play_review_file_saves" in globals():
        _play_review_file_saves()
    vocab = _pr_vocab_now()
    print("Film Tagging: answer lists -- " + ", ".join(f"{lab_} {len(vocab.get(f, []))}" for f, lab_ in _TR_FIELDS),
          flush=True)
    summary, _outside = [], []
    for (gd, gc), g in pc.groupby(["game_date", "game_code"], dropna=False):
        slug_game = re.sub(r"[^A-Za-z0-9]+", "_", f"{gd}|{gc}").strip("_")
        slug = "tag_" + slug_game
        pkg = os.path.join(_pr_app_dir(), "play_tag", slug)
        # (requested: Film Tagging stays exactly as it is -- a PLAYER_TRACKING_GAMES game isn't added to it;
        # PLAY_TAG_INCLUDE_TRACKING_GAMES = True adds it)
        _ptl_t = globals().get("player_tracking_listed")
        if _ptl_t is not None and _ptl_t(gd, gc) and not globals().get("PLAY_TAG_INCLUDE_TRACKING_GAMES", False) \
                and not os.path.isdir(pkg):
            print(f"Film Tagging: {gd} {gc} left out -- it's a Player Number Tracking game (PLAYER_TRACKING_GAMES)", flush=True)
            continue
        if not PLAY_REVIEW_ONLY_GAME and _tag_run_reason(gd, gc, g) is None:
            _outside.append(f"{gd} {gc}")
            if os.path.isdir(pkg):
                shutil.rmtree(pkg, ignore_errors=True)
                print(f"Film Tagging: removed the open batch for {gd} {gc} from the app -- not part of this run "
                      f"(answers already saved are kept)", flush=True)
            continue
        g = g.assign(_key=[_pl_ckey_norm(f"{r.get('game_date')}|{r.get('clip_number')}|{r.get('synergy_string')}")
                           for _, r in g.iterrows()])
        untagged = g["decode_quality"].eq("Untagged") if "decode_quality" in g.columns else pd.Series(True, index=g.index)
        # CONFIRMED CHANGE (requested 11/15: "a way for the coach to mark the clip as skipped ... they won't want to see it
        # again unless we specifically tell it to be in the app again" -- coaches don't want to tag every part of a game).
        # "Skip this clip" in Film Tagging saves the clip as skipped (47 reads it into the `skipped` column): it is NOT
        # tagged and adds nothing to any table, it just never goes into another batch. PLAY_TAG_UNSKIP (47) puts clips back.
        skipped = (g["skipped"].fillna(False).astype(bool) if "skipped" in g.columns
                   else pd.Series(False, index=g.index))
        # (11/16, requested) a coach skipped the WHOLE game in the app: its batch leaves the app and it is never offered
        # again (47 marks every clip of it skipped). PLAY_TAG_UNSKIP with the game's name brings it back.
        _gkey = f"{gd}|{gc}".strip().lower()
        _unsk = [str(x).strip().lower() for x in (globals().get("PLAY_TAG_UNSKIP") or []) if str(x).strip()] \
            if isinstance(globals().get("PLAY_TAG_UNSKIP"), (list, tuple)) else \
            ([str(globals().get("PLAY_TAG_UNSKIP")).strip().lower()] if globals().get("PLAY_TAG_UNSKIP") else [])
        _fresh_skip = (_gkey in _TQ_GAME_SKIPS and not any(u == "all" or u in _gkey for u in _unsk))
        if len(g) and ((bool(skipped.all()) and _gkey in (globals().get("_title_review_game_skips") or set())) or _fresh_skip):
            if os.path.isdir(pkg):
                shutil.rmtree(pkg, ignore_errors=True)
            print(f"Film Tagging: {gd} {gc} -- a coach skipped the whole game in the app, so it has no batch "
                  f"({len(g)} clip(s) left untagged on purpose; PLAY_TAG_UNSKIP brings it back)", flush=True)
            continue
        todo = g[untagged & ~skipped & ~g["_key"].isin(answered)]
        n_tagged, n_skip = int((~untagged).sum()), int(skipped.sum())
        summary.append(f"{gd} {gc}: {n_tagged} of {len(g)} clip(s) tagged, {len(todo)} to go"
                       + (f" ({n_skip} skipped by a coach)" if n_skip else ""))
        # CONFIRMED CHANGE (requested): a UWW game's batch is EVERY untagged UWW offensive play, then -- once those are all
        # tagged -- every defensive play (PLAY_TAG_UWW_MAX caps a batch; None = all). Any other game (an opponent's earlier
        # game) goes PLAY_TAG_PER_GAME_OTHER plays at a time (40), in game order: the first 40, then the next 40.
        todo = todo.assign(_cn=pd.to_numeric(todo["clip_number"], errors="coerce")).sort_values("_cn", kind="stable")
        _uww_game = ("side" in g.columns and g["side"].astype(str).eq("UWW").any()) or bool(re.search(r"(?i)whitewater|WWW", str(gc)))
        # CONFIRMED CHANGE (requested: "I want to remove the steps of only putting offense or defensive possessions into the
        # app. I want all possessions in the app"): every untagged possession of the game, both teams, in game order.
        # PLAY_TAG_ALL_POSSESSIONS = False = the old way (one side first). PLAY_TAG_UWW_MAX / PLAY_TAG_OTHER_MAX still cap it.
        if globals().get("PLAY_TAG_ALL_POSSESSIONS", True):
            _phase = "all"
            pick = todo
            _cap = globals().get("PLAY_TAG_UWW_MAX" if _uww_game else "PLAY_TAG_OTHER_MAX", None)
            if _cap:
                pick = pick.head(int(_cap))
        elif _uww_game:
            _ot = todo["offense_team"].astype(str) if "offense_team" in todo.columns else pd.Series("", index=todo.index)
            _ps = todo["possession_side"].astype(str) if "possession_side" in todo.columns else pd.Series("", index=todo.index)
            _ours = _ot.str.contains("whitewater", case=False, na=False) | (_ot.isin(["nan", "None", ""]) & _ps.eq("Offense"))
            _phase = "offense" if _ours.any() else "defense"
            pick = todo[_ours] if _ours.any() else todo
            _cap = globals().get("PLAY_TAG_UWW_MAX", None)
            if _cap:
                pick = pick.head(int(_cap))
        elif globals().get("PLAY_TAG_OTHER_OFFENSE_FIRST", True):
            # CONFIRMED CHANGE (requested: "all of the offensive possessions of Wheaton for both of their games"): an
            # opponent's game works like ours -- EVERY untagged play of the scouted team on offense in one batch
            # (PLAY_TAG_OTHER_MAX caps it; None = all), then the rest once those are tagged.
            # PLAY_TAG_OTHER_OFFENSE_FIRST = False = the old way (PLAY_TAG_PER_GAME_OTHER plays at a time, in game order).
            _ot = todo["offense_team"].astype(str).str.lower() if "offense_team" in todo.columns else pd.Series("", index=todo.index)
            _sc = str(g["scouted_opponent"].dropna().iloc[0]).lower() if "scouted_opponent" in g.columns and g["scouted_opponent"].notna().any() \
                else str(globals().get("upcoming_opponent") or "").lower()
            _bk_ = bank_game_for(game_date=gd, teams=tuple(g["offense_team"].dropna().astype(str).unique()) + (str(gc),)) \
                if "bank_game_for" in globals() and "offense_team" in g.columns else None
            if _bk_ is not None:
                _sc = _bk_["for"].lower()                  # a banked game: the team it's banked for, on offense first
            _w = [w for w in re.split(r"[^a-z]+", _sc) if len(w) > 3 and w not in ("thunder", "warhawks")][:1] or [_sc]
            _theirs = _ot.map(lambda o: bool(_sc) and (o == _sc or any(w_ and w_ in o for w_ in _w)))
            _phase = "offense" if _theirs.any() else "rest"
            pick = todo[_theirs] if _theirs.any() else todo
            _cap = globals().get("PLAY_TAG_OTHER_MAX", None)
            if _cap:
                pick = pick.head(int(_cap))
        else:
            _phase = None
            pick = todo.head(int(globals().get("PLAY_TAG_PER_GAME_OTHER", 40)))
        if todo.empty:
            shutil.rmtree(pkg, ignore_errors=True)
            continue
        if os.path.exists(os.path.join(pkg, "review.json")):
            try:
                with open(os.path.join(pkg, "review.json"), encoding="utf-8") as fh:
                    _old = json.load(fh)
                old_run = _old.get("run")
                if _tag_titles_saved(slug_game, old_run):
                    shutil.rmtree(pkg, ignore_errors=True)
                elif globals().get("PLAY_TAG_REQUIRE_SAVED", True):
                    # an open batch made under the old rule (the first 20 plays) is rebuilt to the new one -- nothing in
                    # it is saved yet, so nothing is lost
                    _old_keys = {_pl_ckey_norm(p_.get("clip_key")) for p_ in _old.get("plays", [])}
                    if todo.empty or _old_keys == set(pick["_key"]) or _old_keys <= set(pick["_key"]) and len(_old_keys) >= len(pick) - 2:
                        _tag_refresh_people(pkg, g, gd, gc)        # same plays, today's offense / defense and lineups
                        continue                                   # its open batch isn't saved yet
                    shutil.rmtree(pkg, ignore_errors=True)
                    print(f"Film Tagging: {gd} {gc}: the open batch ({len(_old_keys)} plays, nothing saved) is rebuilt "
                          f"to the new order", flush=True)
            except Exception:
                pass
        rdir = tempfile.mkdtemp(prefix=f"play_tag_{slug_game}_")
        plays = []
        try:
            _gn = _trk_numbers_for_game(gd, gc) if "_trk_numbers_for_game" in globals() else {}
        except Exception:
            _gn = {}
        _rosters = _tag_rosters(g)
        print(f"Film Tagging: {gd} {gc}: making the video of each of {len(pick)} play(s) for the app "
              f"(ones made on an earlier run are copied from the clip cache)...", flush=True)
        _tg_t0, _tg_st = time.time(), {}
        _tg_h0, _tg_n0 = int(globals().get("_PR_CLIP_CACHE_HITS", 0)), int(globals().get("_PR_CLIP_CACHE_NEW", 0))
        # CONFIRMED BUG (fixed; 11/16: 256 "clip video not made (OSError: [Errno 28] No space left on device)" lines in a
        # row, then a batch the app could not use). A full disk is not something to keep writing through: the batch stops
        # where it is, with the clips it has, and says so.
        _tg_minfree = float(globals().get("PARSER_MIN_FREE_GB", 10)) / 2.0
        for _tg_i, (_, r) in enumerate(pick.iterrows(), 1):
            if _tg_i % 20 == 1:
                try:
                    _tg_free = shutil.disk_usage(rdir).free / 1024 ** 3
                except Exception:
                    _tg_free = None
                if _tg_free is not None and _tg_free < _tg_minfree:
                    print(f"!! [film tagging] {gc}: stopped at {_tg_i - 1} of {len(pick)} play video(s) -- only "
                          f"{_tg_free:.1f} GB free where the clips are written ({rdir}). The plays made so far are kept; "
                          f"free space and run again for the rest.", flush=True)
                    break
            _pr_progress(f"[film tagging] {gc} play videos made", _tg_i - 1, len(pick), _tg_t0, _tg_st)
            files = [f for f in str(r.get("track_files") or "").split(";") if f] or \
                    [f for f in str(r.get("frame_files") or "").split(";") if f]
            cn = int(r["_cn"]) if pd.notna(r["_cn"]) else 0
            fid = f"{cn:03d}_{len(plays):02d}"
            clip_file = None
            if PLAY_REVIEW_VIDEO and files:
                try:
                    clip_file = _pr_clip_cached(files, [], None, os.path.join(rdir, f"clip_{fid}"))
                except Exception as _ce:
                    print(f"  [film tagging] clip video not made ({type(_ce).__name__}: {_ce})", flush=True)
            if PLAY_REVIEW_VIDEO and not clip_file:
                continue                                   # no video of the play: nothing for a coach to tag from
            fields = _tag_fields(r)
            clock = r.get("time_remaining_seconds")
            url, pos = _pr_synergy(r)
            plays.append({"clip_key": f"{r.get('game_date')}|{r.get('clip_number')}|{r.get('synergy_string')}",
                          "clip_number": cn,
                          "clock": (f"{r.get('period', '')} {int(clock // 60)}:{int(clock % 60):02d}" if pd.notna(clock) else "(no clock)"),
                          "synergy": str(r.get("synergy_string") or ""), "coach_title": None,
                          "auto_title": _tr_title(r, False), "film": _tr_film(r.get("track_clip_key")),
                          "offense": r.get("offense_team"), "defense": r.get("defense_team"), "player": r.get("player"),
                          "result": r.get("result"), "clip": clip_file,
                          "clip_kind": ("video" if str(clip_file).endswith(".mp4") else "image"),
                          "poster": (f"clip_{fid}_poster.jpg" if clip_file and os.path.exists(os.path.join(rdir, f"clip_{fid}_poster.jpg")) else None),
                          "fid": fid, "synergy_url": url, "synergy_pos": int(pos) if pd.notna(pos) else None,
                          "pictures": [], "fields": fields,
                          # requested: the Screener / Screen defender lists show each player's jersey number; a side with
                          # no known five gets the team's roster for the game instead (see _tag_people)
                          **_tag_people(r, _rosters, _gn)})
        _pr_progress(f"[film tagging] {gc} play videos made", len(pick), len(pick), _tg_t0, _tg_st)
        _tg_h = int(globals().get("_PR_CLIP_CACHE_HITS", 0)) - _tg_h0
        _tg_n = int(globals().get("_PR_CLIP_CACHE_NEW", 0)) - _tg_n0
        if _tg_h or _tg_n:
            print(f"  [clip cache] {gc}: {_tg_h} play video(s) copied from the cache, {_tg_n} newly made", flush=True)
        if not plays:
            shutil.rmtree(rdir, ignore_errors=True)
            shutil.rmtree(pkg, ignore_errors=True)
            print(f"Film Tagging: {gd} {gc}: no play videos could be made -- no batch", flush=True)
            continue
        try:
            print(f"  [film tagging] copying {gc}'s batch into the app's data folder...", flush=True)
            _export_play_review_to_app(rdir, slug, f"{gd}|{gc}", stamp, plays, vocab, kind="play_tag")
            shutil.rmtree(rdir, ignore_errors=True)
            print(f"Film Tagging: {gd} {gc}: {len(plays)} clip(s) to tag"
                  + (" -- every untagged possession, both teams" if _phase == "all" else "")
                  + ((f" -- our {_phase} (every untagged UWW {_phase} play" + (", defense once all of the offense is tagged)"
                                                                        if _phase == "offense" else ")")) if _phase and _phase != "all" and _uww_game
                     else (" -- the scouted team's offense (every untagged play; the rest once those are tagged)"
                           if _phase == "offense" else "") if _phase and _phase != "all" else "")
                  + f" (of {len(todo)} untagged) -- in the app: Analytics > Film Tagging", flush=True)
        except Exception as _ae:
            print(f"  [film tagging] not exported to the app: {type(_ae).__name__}: {_ae}", flush=True)
    try:
        _tag_reopen(pc, vocab, min_c)
    except Exception as _re:
        print(f"  [fix saved plays] not built: {type(_re).__name__}: {_re}", flush=True)
    if summary:
        print("Film Tagging -- tagging progress by game (Titles + app tags):\n  " + "\n  ".join(summary), flush=True)
    if _outside:
        print(f"Film Tagging: {len(_outside)} game(s) with film left out -- not part of this run (the upcoming opponent's "
              f"games and our most recent game; PLAY_TAG_RUN_ONLY = False tags every game): " + "; ".join(_outside),
              flush=True)


# CONFIRMED CHANGE (requested: "add a way to reopen saved plays for edits"). PLAY_TAG_REOPEN (parser_models' first cell:
# REOPEN_PLAYS) lists plays that are already tagged and saved, to be opened again in Film Tagging:
#   "action:split"         every tagged play with that action (typos like "Spilit" / "Spilt" count for split)
#   "motion-no-action"     every Motion play saved with no action
#   "Elmhurst 44"          one play: part of the game code + its clip number
# They go into their own batch per game ("fix_<game>"), next to the game's normal batch, which is not touched. The form
# starts on what was saved (every earlier save of that game, the latest winning); a coach changes what he wants and saves --
# the new save is the latest, so it wins everywhere. Nothing already saved is deleted. Once saved, the fix batch goes on the
# next run; empty REOPEN_PLAYS removes an unsaved fix batch.
_REOPEN_ACTION_RX = {"split": r"spi?l?i?t", "wide pin": r"wide\s*pin", "side ball screen": r"side\s*(ball\s*screen|bs)"}


def _tag_reopen(pc, vocab, min_c):
    req = globals().get("PLAY_TAG_REOPEN") or []
    if isinstance(req, str):
        req = [req]
    req = [str(x).strip() for x in req if str(x).strip()]
    base = os.path.join(_pr_app_dir(), "play_tag")
    have = {d_: os.path.join(base, d_) for d_ in (os.listdir(base) if os.path.isdir(base) else []) if d_.startswith("fix_")}
    if pc.empty:
        return
    pc = pc.copy()
    pc["_key"] = [_pl_ckey_norm(f"{r.get('game_date')}|{r.get('clip_number')}|{r.get('synergy_string')}") for _, r in pc.iterrows()]
    tagged = pc[pc["decode_quality"].astype(str) != "Untagged"] if "decode_quality" in pc.columns else pc
    acts = (tagged.get("play_actions", pd.Series("", index=tagged.index)).fillna("").astype(str) + " | "
            + tagged.get("primary_action", pd.Series("", index=tagged.index)).fillna("").astype(str)).str.lower()
    want = pd.Series(False, index=tagged.index)
    for q in req:
        ql = q.lower()
        if ql.startswith("action:"):
            a = ql.split(":", 1)[1].strip()
            want |= acts.str.contains(_REOPEN_ACTION_RX.get(a, re.escape(a)), regex=True)
        elif ql in ("coverage-missing", "coverage missing"):
            # CONFIRMED CHANGE (12/6, requested: the brief's "7 coverages untagged" -- "we need to be able to see them in the film
            # tagging section of the app"). Every saved ball-screen / handoff play with no coverage in the upcoming opponent's
            # games (their offense or their defense) is reopened, so the coach adds the coverage on the play he already tagged.
            _bsr = (tagged.get("synergy_string", pd.Series("", index=tagged.index)).astype(str).str.contains(r"P&R|Hand Off", case=False, na=False)
                    | acts.str.contains(r"ball\s*screen|\bdho\b|hand\s*off", regex=True))
            _cvr = tagged.reindex(columns=["coach_ball_screen_coverage", "coverage_faced", "defense_coverage", "coverage_played"]) \
                .fillna("").astype(str).apply(lambda r: any(c.strip() and c.strip().lower() not in ("nan", "none") for c in r), axis=1)
            _opp = str(globals().get("upcoming_opponent_short") or "").strip()
            _isopp = ((tagged.get("offense_team", pd.Series("", index=tagged.index)).astype(str) == _opp)
                      | (tagged.get("defense_team", pd.Series("", index=tagged.index)).astype(str) == _opp)) if _opp else False
            want |= _bsr & ~_cvr & _isopp
        elif ql in ("motion-no-action", "motion no action"):
            if "play_call_family" in tagged.columns:
                want |= tagged["play_call_family"].astype(str).eq("no action tagged")
        else:
            m = re.match(r"^(.*?)\s+#?(\d+)$", q)
            if m:
                want |= (tagged["game_code"].astype(str).str.contains(m.group(1).strip(), case=False, regex=False)
                         & (pd.to_numeric(tagged["clip_number"], errors="coerce") == int(m.group(2))))
            else:
                print(f"  [fix saved plays] didn't understand {q!r} -- use \"action:split\", \"motion-no-action\", "
                      f"\"coverage-missing\" or \"<game> <clip #>\"", flush=True)
    # CONFIRMED CHANGE (12/6, requested: put the clips a scouting brief flags as untagged back into the app). uww_brief_retag.csv
    # (written by the brief, 87) lists saved clips with a field still blank -- "plays" (play call), "actions" (action), "coverages"
    # (ball-screen coverage). Each one still blank is added to its game's fix batch; one tagged since is left alone.
    # BRIEF_RETAG_AUTO = False turns it off.
    if globals().get("BRIEF_RETAG_AUTO", True):
        try:
            _rp = os.path.join(_pr_app_dir(), "uww_brief_retag.csv")
            _bl = pd.read_csv(_rp) if os.path.exists(_rp) else pd.DataFrame()
            if not _bl.empty and {"game_date", "game_code", "clip_number", "field"} <= set(_bl.columns):
                _opp = str(globals().get("upcoming_opponent_short") or "").strip()
                if "opponent" in _bl.columns and _opp:
                    _bl = _bl[_bl["opponent"].astype(str) == _opp]
                _blank = lambda cols: tagged.reindex(columns=cols).fillna("").astype(str).apply(  # noqa: E731
                    lambda r: not any(c.strip() and c.strip().lower() not in ("nan", "none", "--", "no play call") for c in r), axis=1)
                _miss = {"plays": _blank(["play_call"]), "actions": _blank(["primary_action", "play_actions"]),
                         "coverages": _blank(["coach_ball_screen_coverage", "coverage_faced", "defense_coverage", "coverage_played"]),
                         # (12/22) the brief's "What to tag next" also flags defenses (man / zone) that are still blank
                         "defenses": _blank(["coach_defense", "defense_type", "defense_played", "defense_faced"]),
                         "situations": _blank(["coach_situation", "play_situation"])}
                _gk = tagged["game_date"].astype(str).str[:10] + "|" + tagged["game_code"].astype(str) + "|" \
                    + pd.to_numeric(tagged["clip_number"], errors="coerce").fillna(-1).astype(int).astype(str)
                _bw = pd.Series(False, index=tagged.index)
                for _f, _g in _bl.groupby("field"):
                    _ks = set(_g["game_date"].astype(str).str[:10] + "|" + _g["game_code"].astype(str) + "|"
                              + pd.to_numeric(_g["clip_number"], errors="coerce").fillna(-1).astype(int).astype(str))
                    _bw |= _gk.isin(_ks) & _miss.get(str(_f), pd.Series(True, index=tagged.index))
                if _bw.any():
                    want |= _bw
                    print(f"Fix saved plays: {int(_bw.sum())} clip(s) the scouting brief flagged as untagged go back into Film "
                          f"Tagging (uww_brief_retag.csv; BRIEF_RETAG_AUTO = False turns it off)", flush=True)
        except Exception as _bre:
            print(f"  [fix saved plays] the brief's fix list was not read: {type(_bre).__name__}: {_bre}", flush=True)
    pick_all = tagged[want]
    keep = set()
    for (gd, gc), g in (pick_all.groupby(["game_date", "game_code"]) if not pick_all.empty else []):
        slug_game = re.sub(r"[^A-Za-z0-9]+", "_", f"{gd}|{gc}").strip("_")
        slug = "fix_" + slug_game
        keep.add(slug)
        pkg = os.path.join(base, slug)
        rj = os.path.join(pkg, "review.json")
        if os.path.exists(rj):
            try:
                with open(rj, encoding="utf-8") as fh:
                    _old = json.load(fh)
                _ok = {_pl_ckey_norm(p_.get("clip_key")) for p_ in _old.get("plays", [])}
                if _tag_titles_saved(slug_game, _old.get("run")):
                    shutil.rmtree(pkg, ignore_errors=True)
                    print(f"Fix saved plays: {gd} {gc} -- the fix batch was saved; take it out of REOPEN_PLAYS "
                          f"(it's rebuilt otherwise)", flush=True)
                    keep.discard(slug)
                    continue
                if _ok == set(g["_key"]):
                    continue                                    # same plays, not saved yet: kept as it is
            except Exception:
                pass
        g = g.assign(_cn=pd.to_numeric(g["clip_number"], errors="coerce")).sort_values("_cn", kind="stable")
        rdir = tempfile.mkdtemp(prefix=f"play_fix_{slug_game}_")
        try:
            _gn = _trk_numbers_for_game(gd, gc) if "_trk_numbers_for_game" in globals() else {}
        except Exception:
            _gn = {}
        _rosters = _tag_rosters(pc[(pc["game_date"] == gd) & (pc["game_code"] == gc)])
        plays = []
        print(f"Fix saved plays: {gd} {gc}: making the video of each of {len(g)} saved play(s) to reopen...", flush=True)
        for _, r in g.iterrows():
            files = [f for f in str(r.get("track_files") or "").split(";") if f] or \
                    [f for f in str(r.get("frame_files") or "").split(";") if f]
            cn = int(r["_cn"]) if pd.notna(r["_cn"]) else 0
            fid = f"{cn:03d}_{len(plays):02d}"
            clip_file = None
            if PLAY_REVIEW_VIDEO and files:
                try:
                    clip_file = _pr_clip_cached(files, [], None, os.path.join(rdir, f"clip_{fid}"))
                except Exception as _ce:
                    print(f"  [fix saved plays] clip video not made ({type(_ce).__name__}: {_ce})", flush=True)
            if PLAY_REVIEW_VIDEO and not clip_file:
                continue
            clock = r.get("time_remaining_seconds")
            url, pos = _pr_synergy(r)
            plays.append({"clip_key": f"{r.get('game_date')}|{r.get('clip_number')}|{r.get('synergy_string')}",
                          "clip_number": cn,
                          "clock": (f"{r.get('period', '')} {int(clock // 60)}:{int(clock % 60):02d}" if pd.notna(clock) else "(no clock)"),
                          "synergy": str(r.get("synergy_string") or ""),
                          "coach_title": _tr_val(r.get("play_title")),
                          "auto_title": _tr_title(r, False), "film": _tr_film(r.get("track_clip_key")),
                          "offense": r.get("offense_team"), "defense": r.get("defense_team"), "player": r.get("player"),
                          "result": r.get("result"), "clip": clip_file,
                          "clip_kind": ("video" if str(clip_file).endswith(".mp4") else "image"),
                          "poster": (f"clip_{fid}_poster.jpg" if clip_file and os.path.exists(os.path.join(rdir, f"clip_{fid}_poster.jpg")) else None),
                          "fid": fid, "synergy_url": url, "synergy_pos": int(pos) if pd.notna(pos) else None,
                          "pictures": [], "fields": _tag_fields(r), **_tag_people(r, _rosters, _gn)})
        if not plays:
            shutil.rmtree(rdir, ignore_errors=True)
            print(f"Fix saved plays: {gd} {gc}: no play videos could be made -- no fix batch", flush=True)
            continue
        stamp = _pr_dt.datetime.now().strftime("%Y%m%d_%H%M%S") + "_fix"
        _export_play_review_to_app(rdir, slug, f"{gd}|{gc}", stamp, plays, vocab, kind="play_tag")
        shutil.rmtree(rdir, ignore_errors=True)
        try:                                         # the app starts the form on every earlier save of this game
            with open(rj, encoding="utf-8") as fh:
                _doc = json.load(fh)
            _doc["seed_all_runs"], _doc["reopen"] = True, True
            with open(rj, "w", encoding="utf-8") as fh:
                json.dump(_doc, fh, default=str)
        except Exception as _we:
            print(f"  [fix saved plays] couldn't mark the batch ({type(_we).__name__}: {_we})", flush=True)
        print(f"Fix saved plays: {gd} {gc}: {len(plays)} saved play(s) reopened -- in the app: Analytics > Film Tagging "
              f"(\"fix ... saved play(s)\")", flush=True)
    for slug, path in have.items():
        if slug not in keep:
            shutil.rmtree(path, ignore_errors=True)
            print(f"Fix saved plays: removed {slug} from the app -- not in REOPEN_PLAYS any more (anything saved in it is "
                  f"kept)", flush=True)


def _pr_retire_redated():
    """CONFIRMED BUG (fixed with the Play calls date fix): the WashU game (3/7) had been filed one day early, as
    "2026-03-06 UWWhitewater@Wash(StLouis)", and its Play review / Film Tagging batch went to the app under that date.
    Now that it's dated right, a review or batch whose game is no longer among the play calls -- but the same game code
    is, a day away -- is the old copy: it's removed from the app's data folder so the app doesn't show it twice."""
    pc = globals().get("play_calls")
    if not isinstance(pc, pd.DataFrame) or pc.empty or not {"game_date", "game_code"} <= set(pc.columns):
        return
    have = set()
    by_code = {}
    for gd_, gc_ in pc[["game_date", "game_code"]].dropna().drop_duplicates().itertuples(index=False):
        try:
            d_ = pd.Timestamp(gd_).date()
        except Exception:
            continue
        have.add((d_, str(gc_)))
        by_code.setdefault(str(gc_), set()).add(d_)
    for kind in ("play_review", "play_tag"):
        base = os.path.join(_pr_app_dir(), kind)
        if not os.path.isdir(base):
            continue
        for sub in sorted(os.listdir(base)):
            rj = os.path.join(base, sub, "review.json")
            if not os.path.isfile(rj):
                continue
            try:
                with open(rj, encoding="utf-8") as fh:
                    game = str(json.load(fh).get("game") or "")
                gd_, gc_ = game.split("|", 1)
                d_ = pd.Timestamp(gd_).date()
            except Exception:
                continue
            if (d_, gc_) in have:
                continue
            if any(abs((x - d_).days) <= 1 for x in by_code.get(gc_, ())):
                shutil.rmtree(os.path.join(base, sub), ignore_errors=True)
                print(f"  [{'play review' if kind == 'play_review' else 'film tagging'}] removed the old copy of {gc_} "
                      f"filed under {d_} (the game is dated right now; a new one is made under the right date)", flush=True)


def _pr_refresh_vocab():
    """Every open Film Tagging / Play review batch in the app gets today's answer lists (a batch kept from an earlier run --
    nothing saved in it yet -- would otherwise keep the empty lists it was built with)."""
    vocab = globals().get("_pr_vocab_run") or _tr_vocab()
    n = 0
    for kind in ("play_tag", "play_review"):
        for rj in glob.glob(os.path.join(_pr_app_dir(), kind, "*", "review.json")):
            try:
                with open(rj, encoding="utf-8") as fh:
                    doc = json.load(fh)
                old = doc.get("vocab") or {}
                _nrm = lambda s: re.sub(r"[^a-z0-9#]+", "", str(s).lower())
                new = {}
                for f in set(old) | set(vocab):
                    one = {}
                    for s in sorted(set(old.get(f) or []) | set(vocab.get(f) or []),
                                    key=lambda s: (str(s) == str(s).lower(), str(s))):
                        one.setdefault(_nrm(s) or s, s)                 # one spelling per answer
                    new[f] = sorted(one.values(), key=lambda s: str(s).lower())
                if new != old:
                    doc["vocab"] = new
                    with open(rj, "w", encoding="utf-8") as fh:
                        json.dump(doc, fh, default=str)
                    n += 1
            except Exception:
                continue
    if n:
        print(f"  [answer lists] updated in {n} open batch(es) in the app -- commit and push the data", flush=True)


globals()["_pr_vocab_run"] = None                         # the answer lists are worked out fresh each run
try:
    _pr_retire_redated()
except Exception as _e:
    print(f"  (old re-dated reviews not checked: {type(_e).__name__}: {_e})")

if RUN_PLAY_REVIEW:
    try:
        play_review()
    except Exception as _e:
        print(f"Play review skipped: {type(_e).__name__}: {_e}")

# CONFIRMED CHANGE (requested: "How do I keep the Film Tagging videos out of git history?" -> "Yes, build option 1"; C: had
# filled up and the repo's .git was ~10 GB, mostly clip videos). The clip videos of the open Film Tagging / Play review
# batches (data/play_tag/*/ and data/play_review/*/: *.mp4 and *_poster.jpg) go to their OWN branch, VIDEOS_BRANCH ("videos"),
# as ONE fresh commit each run (no parent) that replaces the last -- so that branch never builds up a history -- and main
# stops tracking them (.gitignore + "git rm --cached": the files stay on disk). The app downloads a clip from that branch the
# first time it's shown. The git objects for it live in a separate folder, VIDEOS_GIT_DIR (default
# <SYNERGY_EXPORT_DIR>\_videos.git on F:), not in the repo's .git on C:, and old ones are pruned after each push.
# Main is only touched AFTER GitHub confirms the push, so no batch is ever left without its videos.
# VIDEOS_BRANCH = "" turns it all off (videos committed to main as before).
_VID_IGNORE = ["data/play_tag/**/*.mp4", "data/play_tag/**/*_poster.jpg",
               "data/play_review/**/*.mp4", "data/play_review/**/*_poster.jpg",
               "data/model_feedback/**/*.mp4", "data/model_feedback/**/*_poster.jpg"]   # (12/24) Tagging Ball Screens Model Feedback


def _push_clip_videos():
    import subprocess as _sp
    import glob as _gl
    br = str(globals().get("VIDEOS_BRANCH", "videos") or "").strip()
    if not br:
        return
    git_ = _find_git() if "_find_git" in globals() else None
    if not git_:
        print("  [videos] git not found -- clip videos not pushed (they stay in data/ as before)", flush=True)
        return
    app = os.path.abspath(_pr_app_dir())
    top = _sp.run([git_, "-C", app, "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=60)
    if top.returncode != 0:
        print("  [videos] the data folder isn't in a git repository -- clip videos not pushed", flush=True)
        return
    top = os.path.normpath(top.stdout.strip())
    url = _sp.run([git_, "-C", top, "remote", "get-url", "origin"], capture_output=True, text=True, timeout=60).stdout.strip()
    if not url:
        print("  [videos] no 'origin' remote -- clip videos not pushed", flush=True)
        return
    files = []
    for kind in ("play_tag", "play_review", "model_feedback"):
        for pat in ("*.mp4", "*_poster.jpg"):
            files += _gl.glob(os.path.join(app, kind, "*", pat))
    rels = sorted({os.path.relpath(f_, top).replace(os.sep, "/") for f_ in files if os.path.getsize(f_) > 0})
    if not rels:
        print("  [videos] no clip videos in the open batches -- nothing to push", flush=True)
        return
    _root = str(globals().get("SYNERGY_EXPORT_DIR") or "")
    gdir = str(globals().get("VIDEOS_GIT_DIR") or (os.path.join(_root, "_videos.git") if _root and os.path.isdir(_root) else ""))
    if not gdir:
        print("  [videos] no place for the videos' git folder (SYNERGY_EXPORT_DIR not found; set VIDEOS_GIT_DIR) -- not pushed", flush=True)
        return
    env = dict(os.environ, GIT_DIR=gdir, GIT_WORK_TREE=top, GIT_INDEX_FILE=os.path.join(gdir, "videos_index"),
               GIT_TERMINAL_PROMPT="0", GIT_AUTHOR_NAME="uwwmensbball parser", GIT_AUTHOR_EMAIL="parser@localhost",
               GIT_COMMITTER_NAME="uwwmensbball parser", GIT_COMMITTER_EMAIL="parser@localhost")
    g = lambda *a, t=600, inp=None: _sp.run([git_, "-C", top, *a], capture_output=True, text=True, timeout=t, env=env, input=inp)
    if not os.path.isfile(os.path.join(gdir, "HEAD")):
        os.makedirs(gdir, exist_ok=True)
        r = _sp.run([git_, "init", "--bare", gdir], capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            print(f"  [videos] couldn't create {gdir}: {r.stderr.strip()[:200]}", flush=True)
            return
        print(f"  [videos] created the videos' git folder: {gdir}", flush=True)
    if g("remote", "get-url", "origin").returncode != 0:
        g("remote", "add", "origin", url)
    else:
        g("remote", "set-url", "origin", url)
    t0 = time.time()
    try:
        os.remove(env["GIT_INDEX_FILE"])
    except OSError:
        pass
    # CONFIRMED CHANGE (requested: "I need the print statements in the parser_models that help me when it feels like this is
    # stuck"): every silent step of this push says what it is doing, so the status line keeps moving during the long ones.
    print(f"  [videos] asking GitHub which of the {len(rels)} clip file(s) it already has...", flush=True)
    g("fetch", "--no-tags", "origin", f"+refs/heads/{br}:refs/remotes/origin/{br}", t=3600)
    _has_remote = g("rev-parse", "--verify", "-q", f"refs/remotes/origin/{br}").returncode == 0
    _on_github = set(g("ls-tree", "-r", "--name-only", f"refs/remotes/origin/{br}", t=900).stdout.splitlines()) if _has_remote else set()
    print(f"  [videos] GitHub has {len(_on_github & set(rels))} of them; {len(set(rels) - _on_github)} are new", flush=True)

    # CONFIRMED CHANGE (requested: "Can you write code to do the 'Push in chunks' part when there is more than 1 game to
    # push?"). One push of every new clip is 5+ GB in a single transfer, and GitHub's smart HTTP answers 500 and drops it
    # ("RPC failed; HTTP 500 ... the remote end hung up", twice on 11/16-11/17, 1,952 files). The branch is one orphan
    # commit holding every open batch's clips, so it can be built up a game at a time: each push sends ONE game's new
    # clips (about 400 MB) on top of what GitHub already has, and the branch ends on the same full-tree commit as before.
    # Every step is a superset of the one before, so a batch already on GitHub never disappears mid-way, and if a push
    # fails the games already sent STAY sent -- the next run carries on with the rest instead of starting over.
    # VIDEOS_PUSH_PER_GAME = False goes back to one push for everything.
    def _vid_game(_p):
        _parts = _p.split("/")
        return "/".join(_parts[:3]) if len(_parts) > 3 else os.path.dirname(_p)

    _by_game = {}
    for _p in rels:
        _by_game.setdefault(_vid_game(_p), []).append(_p)
    _new_games = [_gm for _gm, _ps in sorted(_by_game.items()) if any(_p not in _on_github for _p in _ps)]
    # the game(s) the coaches are waiting on go FIRST, so a later push that fails cannot hold them up. Any part of the
    # batch folder's name matches ("Ripon_UWWhitewater", "11_14"). [] = oldest game first, as the names sort.
    _first = globals().get("VIDEOS_PUSH_FIRST") or []
    _first = [_first] if isinstance(_first, str) else list(_first)
    if _first:
        _new_games.sort(key=lambda _gm: (not any(str(_w).lower() in _gm.lower() for _w in _first), _gm))
    _per_game = bool(globals().get("VIDEOS_PUSH_PER_GAME", True)) and len(_new_games) > 1

    def _add(_paths):
        print(f"  [videos] adding {len(_paths)} clip file(s) to the videos git folder (reading each file)...", flush=True)
        _r = g("add", "-f", "--pathspec-from-file=-", t=3600, inp="\n".join(_paths) + "\n")
        if _r.returncode != 0:
            print(f"  [videos] git add failed: {_r.stderr.strip()[:300]}", flush=True)
        return _r.returncode == 0

    # CONFIRMED BUG (fixed; 11/17: every push enumerated the WHOLE branch -- "1714 objects, 2.06 GiB" -- and GitHub
    # answered HTTP 500 three times, while the same files pushed in four 95 MB pushes once the commit had a parent).
    # A parentless commit gives git no shared history to diff against, so it offers every object in the tree however
    # much of it GitHub already has. Each push is now a child of what GitHub has (a fast-forward, only the new clips
    # go up); the branch is flattened back to ONE parentless commit at the end, so it still never builds up history.
    _base = g("rev-parse", "--verify", "-q", f"refs/remotes/origin/{br}").stdout.strip()
    if _base and g("rev-parse", "--verify", "-q", f"refs/remotes/origin/{br}^{{tree}}").returncode != 0:
        print("  [videos] the branch's objects aren't in the videos git folder any more (pruned) -- fetching them again "
              "so only new clips are uploaded...", flush=True)
        g("update-ref", "-d", f"refs/remotes/origin/{br}")
        g("fetch", "--no-tags", "origin", f"+refs/heads/{br}:refs/remotes/origin/{br}", t=3600)
        _base = g("rev-parse", "--verify", "-q", f"refs/remotes/origin/{br}").stdout.strip()

    def _commit_tree(_label, _parent=None):
        _tree = g("write-tree").stdout.strip()
        if not _tree:
            print("  [videos] couldn't write the tree -- not pushed", flush=True)
            return None, None
        _msg = f"Film Tagging clip videos ({_label}) -- replaced every parser run"
        _args = ["commit-tree", _tree] + (["-p", _parent] if _parent else []) + ["-m", _msg]
        _c = g(*_args).stdout.strip()
        if not _c:
            print("  [videos] couldn't make the commit -- not pushed", flush=True)
        return _tree, _c

    if not _per_game:
        if not _add(rels):
            return
        tree = g("write-tree").stdout.strip()
        have = g("rev-parse", "--verify", "-q", f"refs/remotes/origin/{br}^{{tree}}").stdout.strip()
        if have and have == tree:
            print(f"  [videos] {len(rels)} clip file(s) -- the '{br}' branch already has exactly these, nothing to push", flush=True)
            commit = g("rev-parse", f"refs/remotes/origin/{br}").stdout.strip()
        else:
            tree, commit = _commit_tree(f"{len(rels)} files", _base)
            if not commit:
                return
            print(f"  [videos] pushing {len(rels)} clip file(s) to the '{br}' branch on GitHub (only new ones are uploaded)...", flush=True)
            r = g("push", "--force", "origin", f"{commit}:refs/heads/{br}", t=3600)
            if r.returncode != 0:
                print(f"  [videos] push failed -- main still has the videos, nothing changed: {r.stderr.strip()[-400:]}", flush=True)
                return
    else:
        _n_new = sum(len(_by_game[_gm]) for _gm in _new_games)
        _done_games = [_gm for _gm in sorted(_by_game) if _gm not in set(_new_games)]
        _sent = [_p for _gm in _done_games for _p in _by_game[_gm]]
        if _sent and not _add(_sent):                 # the clips GitHub already has: nothing is uploaded for these
            return
        # CONFIRMED BUG (fixed; 11/17 11:25: one game per push still failed -- "1 of 2: UWWhitewater_Carroll_WI, 48 new
        # clip file(s), 41 MB" went through, "2 of 2: Ripon_UWWhitewater, 270 new clip file(s), 389 MB" got the same
        # HTTP 500). A whole game is still too big, so the steps are cut to VIDEOS_PUSH_CHUNK_MB (120 MB) instead: a
        # game goes up in parts, each part a push of its own. Every part is still a superset of the one before, so the
        # only cost of stopping halfway is that the game's last clips wait for the next run.
        _chunk_mb = float(globals().get("VIDEOS_PUSH_CHUNK_MB", 120))
        _steps, _mbs = [], []
        for _gm in _new_games:
            _cur, _cur_mb = [], 0.0
            for _p in _by_game[_gm]:
                try:
                    _sz = os.path.getsize(os.path.join(top, _p)) / 1024 ** 2
                except OSError:
                    _sz = 0.0
                if _cur and _cur_mb + _sz > _chunk_mb:
                    _steps.append((_gm, _cur)); _mbs.append(_cur_mb); _cur, _cur_mb = [], 0.0
                _cur.append(_p); _cur_mb += _sz
            if _cur:
                _steps.append((_gm, _cur)); _mbs.append(_cur_mb)
        _parts = {_gm: sum(1 for _g2, _ in _steps if _g2 == _gm) for _gm, _ in _steps}
        print(f"  [videos] {_n_new} new clip file(s) in {len(_new_games)} game(s) -- {len(_steps)} push(es) of up to "
              f"{_chunk_mb:,.0f} MB (one big push is what GitHub answers 500 to; VIDEOS_PUSH_CHUNK_MB)", flush=True)
        commit, _seen = None, {}
        for _i, ((_gm, _paths), _mb) in enumerate(zip(_steps, _mbs), 1):
            _seen[_gm] = _seen.get(_gm, 0) + 1
            _what = os.path.basename(_gm) + (f" part {_seen[_gm]} of {_parts[_gm]}" if _parts[_gm] > 1 else "")
            if not _add(_paths):
                return
            _sent += _paths
            tree, commit = _commit_tree(f"{len(_sent)} files", commit or _base)
            if not commit:
                return
            print(f"  [videos] {_i} of {len(_steps)}: {_what} -- {len(_paths)} clip file(s), {_mb:,.0f} MB...", flush=True)
            r = g("push", "--force", "origin", f"{commit}:refs/heads/{br}", t=3600)
            if r.returncode != 0:
                print(f"  [videos] push failed on {_what} ({_i} of {len(_steps)}) -- everything pushed before it IS on "
                      f"GitHub and stays there; the rest go on the next run. Main still has the videos, nothing "
                      f"changed: {r.stderr.strip()[-400:]}", flush=True)
                return
            print(f"  [videos] {_i} of {len(_steps)}: {_what} pushed ({time.time() - t0:.0f}s so far)", flush=True)
        if commit is None:
            commit = g("rev-parse", f"refs/remotes/origin/{br}").stdout.strip()
    # CONFIRMED BUG (fixed 12/24): this last step -- squashing the branch to one parentless commit -- shares no history with what
    # GitHub has, so git offers EVERY clip again (3,762 files). It hit its 30-minute limit on all of the last runs that pushed,
    # after the new clips were already up. Off unless VIDEOS_FLATTEN = True: the branch keeps its small step commits instead.
    if globals().get("VIDEOS_FLATTEN", False) and commit and tree and _base and commit != _base:
        _flat = g("commit-tree", tree, "-m",
                  f"Film Tagging clip videos ({len(rels)} files) -- replaced every parser run").stdout.strip()
        if _flat:
            if g("push", "--force", "origin", f"{_flat}:refs/heads/{br}", t=1800).returncode == 0:
                commit = _flat
            else:
                print(f"  [videos] (the '{br}' branch keeps this run's step commits -- the flattening push was refused; "
                      "the clips are all there, the next run flattens it again)", flush=True)
    ls = g("ls-remote", "origin", f"refs/heads/{br}", t=300).stdout.split()
    if not ls or ls[0] != commit:
        print(f"  [videos] GitHub doesn't show the new '{br}' commit yet -- main left as it is (next run tries again)", flush=True)
        return
    g("update-ref", f"refs/heads/{br}", commit)
    g("update-ref", f"refs/remotes/origin/{br}", commit)
    g("reflog", "expire", "--expire=now", "--all")
    print("  [videos] clearing old clips out of the videos git folder...", flush=True)
    g("prune", "--expire=now", t=1800)               # earlier runs' clips no longer in any batch
    print(f"  [videos] '{br}' branch = {len(rels)} clip file(s) ({time.time() - t0:.0f}s)", flush=True)
    # main: ignore and stop tracking them (the files stay on disk; GitHub Desktop shows them as removed -- commit that)
    gi = os.path.join(top, ".gitignore")
    try:
        cur = open(gi, encoding="utf-8").read() if os.path.exists(gi) else ""
        add = [p for p in _VID_IGNORE if p not in cur.splitlines()]
        if add:
            with open(gi, "a", encoding="utf-8") as fh:
                fh.write(("" if cur.endswith("\n") or not cur else "\n")
                         + "# Film Tagging / Play review clip videos live on the 'videos' branch (parser 55c _push_clip_videos)\n"
                         + "\n".join(add) + "\n")
    except Exception as e:
        print(f"  [videos] .gitignore not updated ({type(e).__name__}: {e})", flush=True)
    r = _sp.run([git_, "-C", top, "rm", "-r", "--cached", "--quiet", "--ignore-unmatch", "--",
                 *[f":(glob){p}" for p in _VID_IGNORE]], capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        print(f"  [videos] main still tracks the videos (git rm --cached: {r.stderr.strip()[:200]}) -- close GitHub Desktop "
              f"and run again", flush=True)
    else:
        n = _sp.run([git_, "-C", top, "diff", "--cached", "--name-only", "--diff-filter=D", "--", "data/play_tag", "data/play_review"],
                    capture_output=True, text=True, timeout=120).stdout.split()
        if n:
            print(f"  [videos] main stops tracking {len(n)} clip file(s) -- in GitHub Desktop they show as removed: commit "
                  f"and push that with streamlit_app.py (the files stay on this computer)", flush=True)

if globals().get("RUN_TAG_QUEUE", True):
    try:
        tag_queue()
    except Exception as _e:
        print(f"Film Tagging skipped: {type(_e).__name__}: {_e}")
# CONFIRMED CHANGE (requested 12/24): "Tagging Ball Screens Model Feedback" -- the ball-screen coverage model's report and its 5 most / 5
# least sure clips, every parser_models run (see 55g). Before the push, so its 10 videos go up with the rest.
_cfb_made = False
if globals().get("RUN_TAG_MODEL"):
    run_section("55g_coverage_feedback")
if globals().get("RUN_TAG_QUEUE", True) or RUN_PLAY_REVIEW or _cfb_made:
    try:
        _pr_refresh_vocab()
    except Exception as _e:
        print(f"  (answer lists not refreshed in the open batches: {type(_e).__name__}: {_e})")
    try:
        _push_clip_videos()
    except Exception as _e:
        print(f"  [videos] clip videos not pushed ({type(_e).__name__}: {_e}) -- they stay in data/ and main as before")

# CONFIRMED CHANGE (requested: the starters check works "similar to the court calibration where the notebook stops until it
# is completed"). After the Play review and Film Tagging batches are written, the notebook STOPS while any game's starters
# check is open and not saved. PLAY_REVIEW_STARTERS_STOP = False carries on without stopping.
_stw = globals().get("_pr_starters_waiting") or []
if RUN_PLAY_REVIEW and _stw and globals().get("PLAY_REVIEW_STARTERS_STOP", False):
    print("  " + "=" * 100)
    print(f"  STOPPED after the Play review: {len(_stw)} game(s) need their 10 STARTERS validated:")
    for _g1, _g2, _where in _stw:
        print(f"    - {_g1} {_g2}" + (f" ({_where})" if _where else ""))
    print("  What to do:")
    print("    1. Commit and push the data folder (GitHub Desktop) so the app has the starters clip.")
    print("    2. In the app: Analytics > Player Number Tracking, pick the game. At the top, \"Starters\": check every box")
    print("       (who it really is), pick each team's five starters, and press Save.")
    print("    3. Rerun from the Player tracking cell (Run > Run Selected Cell and All Below). Tracking then knows what each")
    print("       starter looks like and uses it on the clips before the first substitution.")
    print("  (PLAY_REVIEW_STARTERS_STOP = False carries on without stopping; PLAY_REVIEW_STARTERS = False turns the check off.)")
    print("  " + "=" * 100, flush=True)
    raise StartersNeeded(f"{len(_stw)} game(s) need their starters validated -- see the steps printed above")
