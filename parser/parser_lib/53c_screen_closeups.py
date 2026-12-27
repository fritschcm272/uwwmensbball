# 53c_screen_closeups.py -- close-up pictures of the screen, for the ball-screen coverage model (run from 53).
#
# CONFIRMED CHANGE (requested 12/24: "You should build the close-up pictures of the screen so we can make the model better").
# The coverage model only saw 5 whole-court pictures a clip, where the screen is a few dozen pixels. For each clip this now
#   1. finds the players (TAG_MODEL's yolo11n) and the ball (yolo11s + ball_spotter.pt, a small network trained 12/24 on our
#      own film) about 6 times a second, at 960 wide;
#   2. follows the man with the ball, with the camera's pan taken out;
#   3. picks the 2 moments when two or three players bunch up on him away from everybody else -- a ball screen (or handoff);
#   4. cuts a close-up around him 0.4 s before to 1.9 s after each (6 pictures), and turns them into numbers (yolo11s-cls).
# It does not use team colours: telling the teams apart by colour failed too often to find screens with.
# Tested 12/24 on 95 tagged clips from 11 games, unseen games: close-ups 39% right, whole-court pictures 35%, always the usual
# answer 33% -- promising, NOT proven (6 clips). By eye, one of the 2 moments is players bunched on the ball in ~60% of clips.
# So 53 offers them to the coverage field as extra input sets and keeps them only when they score best on held-out games.
# Everything is saved per clip in _tag_model/closeups (the strip of pictures and its numbers), so a clip is done once.
# Settings: COVERAGE_CLOSEUPS (True), COVERAGE_CLOSEUP_MINUTES (60 = the most time a run spends making new ones; the rest are made
# on the next runs -- tagged coverages first, newest first).

import hashlib
import json
import os
import time

import numpy as np

COVERAGE_CLOSEUPS = globals().get("COVERAGE_CLOSEUPS", True)
_CU_VER = "v2"
_CU_OFF = (-0.4, 0.0, 0.4, 0.8, 1.3, 1.9)        # seconds around the screen
_CU_DEPTH = 2.2                                 # a step away from the camera looks shorter than one sideways
_CU_PCA = 12


# ---- players and ball ------------------------------------------------------------------------------------------------
def _cu_models():
    m = globals().get("_cu_loaded")
    if m is None:
        import torch
        import torch.nn as nn
        from ultralytics import YOLO
        if "vision_hooks_ensure" in globals():
            vision_hooks_ensure()                 # ultralytics replaces cv2.imread on Windows
        c = lambda i, o, k, st: [nn.Conv2d(i, o, k, st), nn.BatchNorm2d(o), nn.ReLU()]
        net = nn.Sequential(*c(3, 16, 3, 1), *c(16, 32, 3, 2), *c(32, 48, 3, 2), *c(48, 64, 4, 1), nn.Dropout(.25), nn.Conv2d(64, 1, 1))
        lib = globals().get("PARSER_LIB") or os.path.join(os.getcwd(), "parser_lib")
        sd = torch.load(os.path.join(lib, "ball_spotter.pt"), map_location="cpu", weights_only=True)
        net.load_state_dict({k[2:] if k.startswith("f.") else k: v for k, v in sd.items()})
        cls = YOLO("yolo11s-cls.pt").model.eval()
        m = globals()["_cu_loaded"] = {"people": YOLO("yolo11n.pt"), "ball": YOLO("yolo11s.pt"), "spot": net.eval(),
                                       "body": cls.model[:-1], "head": cls.model[-1]}
    return m


def _cu_spot(net, x, boxes, mh, K=5, th=-1.0):
    """ball-like spots near the players -> [x, y, score]"""
    import cv2
    import torch
    s = 24 / (2 * max(4, int(round(.24 * mh))) + 1)
    y = cv2.resize(x, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    X0, Y0 = max(0, int((boxes[:, 0].min() - .6 * mh) * s)), max(0, int((boxes[:, 1].min() - .6 * mh) * s))
    X1, Y1 = int(((boxes[:, 0] + boxes[:, 2]).max() + .6 * mh) * s), int(((boxes[:, 1] + boxes[:, 3]).max() + .1 * mh) * s)
    y = cv2.copyMakeBorder(y[Y0:Y1, X0:X1], 12, 12, 12, 12, cv2.BORDER_REPLICATE)
    with torch.inference_mode():
        z = net(torch.from_numpy(y[None].astype(np.float32).transpose(0, 3, 1, 2) / 127.5 - 1))[0, 0].numpy()
    yy, xx = np.nonzero(z > th)
    out = []
    for r in sorted((((j * 4 + X0) / s, (i * 4 + Y0) / s, float(z[i, j])) for i, j in zip(yy, xx)), key=lambda r: -r[2]):
        if all(np.hypot(r[0] - o[0], r[1] - o[1]) > .13 * mh for o in out):
            out.append(r)
        if len(out) >= K:
            break
    return out


def _cu_keep_players(b, c, H, mh=None):
    """standing people on the floor: no bench, no coaches in front of the camera, nobody boxed twice"""
    if not len(b):
        return b, c
    ar, foot = b[:, 3] / np.maximum(b[:, 2], 1), b[:, 1] + b[:, 3]
    k = (ar > 1.3) & (b[:, 3] > .07 * H) & (b[:, 3] < .5 * H) & (foot > .3 * H) & ~((foot > H - 5) & (ar < 2.1))
    b, c = b[k], c[k]
    if mh is not None and len(b):
        k = b[:, 3] > .62 * mh
        for i in range(len(b)):
            for j in range(i):
                if k[i] and k[j]:
                    w = max(0, min(b[i, 0] + b[i, 2], b[j, 0] + b[j, 2]) - max(b[i, 0], b[j, 0]))
                    h = max(0, min(b[i, 1] + b[i, 3], b[j, 1] + b[j, 3]) - max(b[i, 1], b[j, 1]))
                    a_, b_ = b[i, 2] * b[i, 3], b[j, 2] * b[j, 3]
                    if w * h > .72 * min(a_, b_):
                        k[i if a_ < b_ else j] = False
        b, c = b[k], c[k]
    return b, c


def _cu_detect(frames):
    """[(player boxes x y w h, jersey colours, ball spots x y score)] per frame, and the players' usual height"""
    import cv2
    M, H = _cu_models(), frames[0].shape[0]
    raw = []
    for i in range(0, len(frames), 8):
        for x, r in zip(frames[i:i + 8], M["people"].predict(frames[i:i + 8], classes=[0], conf=.3, iou=.6, imgsz=960, verbose=False)):
            b = r.boxes.xywh.cpu().numpy()
            b = np.c_[b[:, 0] - b[:, 2] / 2, b[:, 1] - b[:, 3] / 2, b[:, 2:4]].reshape(-1, 4)
            lab = cv2.cvtColor(x, cv2.COLOR_BGR2LAB)
            c = np.zeros((len(b), 3), np.float32)
            for n, (X, Y, w, h) in enumerate(b):
                p = lab[max(0, int(Y + .18 * h)):max(1, int(Y + .48 * h)), max(0, int(X + .28 * w)):max(1, int(X + .72 * w))].reshape(-1, 3)
                if len(p):
                    c[n] = np.median(p, 0)
            raw.append(_cu_keep_players(b, c, H))
    hs = np.concatenate([b[:, 3] for b, _ in raw])
    if len(hs) < 60:
        return None, None
    mh = float(np.median(hs))
    seen = {}
    ix = list(range(0, len(frames), 2))
    for i in range(0, len(ix), 8):
        for k, r in zip(ix[i:i + 8], M["ball"].predict([frames[k] for k in ix[i:i + 8]], classes=[32], conf=.02, imgsz=960, verbose=False)):
            seen[k] = np.c_[r.boxes.xywh.cpu().numpy(), r.boxes.conf.cpu().numpy()].reshape(-1, 5)
    out = []
    for k, (b, c) in enumerate(raw):
        b, c = _cu_keep_players(b, c, H, mh)
        L = []
        if len(b):
            L = [[a, d, .30 / (1 + np.exp(-1.6 * s))] for a, d, s in _cu_spot(M["spot"], frames[k], b, mh)]
            for z in seen.get(k, []):
                if not .05 * mh < z[2] < .42 * mh:
                    continue
                near = [q for q in L if np.hypot(q[0] - z[0], q[1] - z[1]) < .15 * mh]
                if near:
                    near[0][2] = min(.9, near[0][2] + z[4] + .15)
                else:
                    L.append([z[0], z[1], z[4]])
        out.append((b, c, np.array(L, float).reshape(-1, 3)))
    return out, mh


# ---- who has the ball, and when players bunch up on him ----------------------------------------------------------------------
def _cu_tracks(G, mh):
    from scipy.optimize import linear_sum_assignment
    T, act, shift = [], [], np.zeros((len(G), 2))
    for f, (b, c, _) in enumerate(G):
        ft = np.stack([b[:, 0] + b[:, 2] / 2, b[:, 1] + b[:, 3]], 1) if len(b) else np.zeros((0, 2))
        used = set()
        if act and len(b):
            P, C, s = np.array([a["p"] for a in act]), np.array([a["c"] for a in act]), np.zeros(2)
            for _ in range(3):                                   # the camera's pan: how far everybody moved together
                D = np.linalg.norm(P[:, None] + s - ft[None], axis=2) / mh
                j = D.argmin(1)
                ok = D[np.arange(len(P)), j] < 1.2
                if ok.sum() >= 3:
                    s = s + np.median(ft[j[ok]] - (P[ok] + s), axis=0)
            shift[f] = s
            D = np.linalg.norm(P[:, None] + s - ft[None], axis=2) / mh + np.linalg.norm(C[:, None] - c[None], axis=2) / 70
            for a_, b_ in zip(*linear_sum_assignment(np.minimum(D, 3))):
                if D[a_, b_] < 1.3:
                    a = act[a_]
                    a.update(p=ft[b_], c=.8 * a["c"] + .2 * c[b_], last=f)
                    a["ix"][f] = b_
                    used.add(b_)
            for a in act:
                if a["last"] != f:
                    a["p"] = a["p"] + s
        act = [a for a in act if f - a["last"] <= 5]
        for k in range(len(b)):
            if k not in used:
                a = dict(p=ft[k], c=c[k].astype(float), last=f, ix={f: k})
                act.append(a)
                T.append(a)
    cam, out = np.cumsum(shift, 0), []
    for t in T:
        fs = sorted(t["ix"])
        if len(fs) < 4:
            continue
        p = np.array([[G[f][0][t["ix"][f]][0] + G[f][0][t["ix"][f]][2] / 2, G[f][0][t["ix"][f]][1] + G[f][0][t["ix"][f]][3]] for f in fs]) - cam[fs]
        if fs[-1] - fs[0] > 30 and np.hypot(*(np.percentile(p, 90, 0) - np.percentile(p, 10, 0))) < .55 * mh:
            continue                                               # never moves: a coach or a fan
        out.append(t)
    return out, cam


def _cu_screens(G, mh, times, keep=2, at=None):
    """-> {"ev": [(score, frame, his track)], pos, cam, fps} or None. at: the second a coach marked as the screen."""
    n = len(G)
    T, cam = _cu_tracks(G, mh)
    m = len(T)
    if n < 8 or m < 6:
        return None
    box = np.full((m, n, 4), np.nan)
    for a, t in enumerate(T):
        fs = sorted(t["ix"])
        r, B = np.arange(fs[0], fs[-1] + 1), np.array([G[f][0][t["ix"][f]] for f in fs])
        for d in range(4):
            box[a, r, d] = np.interp(r, fs, B[:, d])
    pos = np.stack([box[..., 0] + box[..., 2] / 2, box[..., 1] + box[..., 3]], 2)
    # the man with the ball: the cheapest path of "ball seen on him" with a price for every change
    cost = np.full((n, m), 4.0)
    for f in range(n):
        for bx, by, cf in G[f][2]:
            e = np.hypot(np.maximum(np.maximum(box[:, f, 0] - bx, 0), bx - box[:, f, 0] - box[:, f, 2]) / mh,
                         np.maximum(np.maximum(box[:, f, 1] - .15 * mh - by, 0), by - box[:, f, 1] - box[:, f, 3]) / mh)
            v = 3.4 - 3.2 * min(1, (cf / .25) ** .6) * (1 - e / .35)
            cost[f] = np.where(e < .35, np.minimum(cost[f], np.where(np.isnan(v), 9, v)), cost[f])
        cost[f, np.isnan(box[:, f, 0])] = 9
    S, bk = cost[0].copy(), np.zeros((n, m), int)
    for f in range(1, n):
        j = S.argmin()
        bk[f] = np.where(S <= S[j] + 3.0, np.arange(m), j)
        S = np.minimum(S, S[j] + 3.0) + cost[f]
    h = np.zeros(n, int)
    h[-1] = S.argmin()
    for f in range(n - 1, 0, -1):
        h[f - 1] = bk[f][h[f]]
    seen = cost[np.arange(n), h] < 3.2
    if seen.sum() < 4:
        return None
    fps = 1 / float(np.median(np.diff(times)))
    if at is not None:                                              # (12/24) the coach's moment beats the guess
        for f in np.argsort(np.abs(np.asarray(times) - times[0] - at), kind="stable")[:max(3, int(fps))]:
            if not np.isnan(pos[h[f], f, 0]):
                return {"ev": [(9.0, int(f), int(h[f]))], "pos": pos, "cam": cam, "fps": fps}
    q = np.stack([pos[..., 0] / mh, _CU_DEPTH * pos[..., 1] / mh], 2)
    w, wp, ev = max(1, int(round(.7 * fps))), pos - cam[None], []
    for f in range(2, n - 2):
        a, u = h[f], slice(max(0, f - w), f + w + 1)
        loc, same = seen[u].mean(), (h[u] == a).mean()
        if np.isnan(q[a, f, 0]) or loc < .15 or not seen[u][h[u] == a].any():
            continue
        D = np.hypot(q[:, f, 0] - q[a, f, 0], q[:, f, 1] - q[a, f, 1])
        D[a] = np.nan
        far = np.append(D[~np.isnan(D)], 0.)
        D = np.sort(np.where(np.isnan(D), 9, D))
        if len(D) < 6:
            continue
        s = 1.1 * np.clip(1.6 - D[1], -1, 1.1) + .5 * np.clip(1.6 - D[0], -1, 1.) + .35 * np.clip(2.4 - D[2], -1, 1)
        s += -.6 * max(0, (D < 1.7).sum() - 3) + .25 * min(4, np.median(far)) + 1.2 * loc + .8 * same
        g = min(n - 1, f + int(1.2 * fps))
        if not np.isnan(wp[a, g, 0]):
            s += .3 * min(2, np.hypot(*((wp[a, g] - wp[a, f]) / mh)))
        s -= .5 * max(0, 1.5 - (n - 1 - f) / fps) + .8 * (times[f] - times[0] < 1.5)
        ev.append((float(s), f, a))
    ev.sort(key=lambda e: -e[0])
    pick = []
    for e in ev:
        if all(abs(e[1] - p[1]) > 1.6 * fps for p in pick):
            pick.append(e)
        if len(pick) == keep:
            break
    return {"ev": pick, "pos": pos, "cam": cam, "fps": fps} if pick else None


def _cu_crops(frames, A, mh):
    """per screen: 6 close-ups, centred on the man who had the ball at the screen"""
    import cv2
    H, W = frames[0].shape[:2]
    out = []
    for _, f, a in A["ev"]:
        last, one = A["pos"][a, f] - A["cam"][f], []
        for k in _CU_OFF:
            z = int(np.clip(round(f + k * A["fps"]), 0, len(frames) - 1))
            if not np.isnan(A["pos"][a, z, 0]):
                last = A["pos"][a, z] - A["cam"][z]
            p, r = last + A["cam"][z], int(1.7 * mh)
            X, Y = int(np.clip(p[0], 0, W - 1)), int(np.clip(p[1] - .5 * mh, 0, H - 1))
            c = cv2.copyMakeBorder(frames[z], r, r, r, r, cv2.BORDER_REPLICATE)[Y:Y + 2 * r, X:X + 2 * r]
            one.append(cv2.resize(c, (224, 224), interpolation=cv2.INTER_AREA))
        out.append(one)
    return out


# CONFIRMED CHANGE (requested 12/24: "let's continue now that we did steps 1 and 2" -- step 3, positions instead of pictures; after
# McIntyre et al., Sloan 2016, who read coverages from these distances alone). The four men of a screen without knowing teams: the
# man with the ball; his defender = nearest to him just before the screen; the two others nearest to him at the screen (the screener
# and the screener's man, the closer one first). The numbers: the 6 distances between them, from 1 s before to 1.9 s after.
_CU_MEN_T = (-1.0, -0.5, 0.0, 0.4, 0.8, 1.3, 1.9)


def _cu_men(A, mh):
    import warnings
    q, fps, n, out = np.stack([A["pos"][..., 0] / mh, _CU_DEPTH * A["pos"][..., 1] / mh], 2), A["fps"], A["pos"].shape[1], []
    for _, f, a in A["ev"]:
        D = np.hypot(q[..., 0] - q[a, :, 0], q[..., 1] - q[a, :, 1])
        D[a] = np.nan
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            before = np.nanmean(D[:, max(0, f - int(1.3 * fps)):max(1, f - int(.4 * fps))], 1)
            at = np.nanmin(D[:, max(0, f - 1):f + 2], 1)
        near = before if np.isfinite(before).any() else at
        if not np.isfinite(near).any():
            continue
        d = int(np.nanargmin(near))
        at[d] = np.nan
        men = [a, d] + [int(k) for k in np.argsort(np.where(np.isnan(at), 99, at))[:2]]
        one = []
        for k in _CU_MEN_T:
            p = q[men, int(np.clip(round(f + k * fps), 0, n - 1))]
            one += [np.hypot(*(p[i] - p[j])) for i in range(4) for j in range(i)]
        out.append(np.minimum(np.nan_to_num(np.array(one), nan=4.0), 6))
    return np.mean(out, 0).astype(np.float32) if out else np.full(6 * len(_CU_MEN_T), 4.0, np.float32)


def _cu_numbers(crops):
    import torch
    M = _cu_models()
    t = torch.from_numpy(np.stack([c[:, :, ::-1] for one in crops for c in one]).astype(np.float32).transpose(0, 3, 1, 2) / 255.)
    with torch.inference_mode():
        for layer in M["body"]:
            t = layer(t)
        f = M["head"].conv(t)
        f = torch.cat([f.mean((2, 3)), f.amax((2, 3))], 1).numpy()
    return f.reshape(len(crops), len(_CU_OFF), -1).mean(1).mean(0).astype(np.float32)     # the average of the 2 screens


def _cu_frames(row):
    """the clip's tracking frames (~6 a second), 960 wide, and their times"""
    import cv2
    files = [f for f in str(row.get("track_files") if isinstance(row.get("track_files"), str) else "").split(";") if f]
    if len(files) < 12:
        return None, None
    t = [x for x in str(row.get("track_times") if isinstance(row.get("track_times"), str) else "").split(";") if x]
    try:
        t = np.array(t, float)
    except ValueError:
        t = np.array([])
    if len(t) != len(files) or not (np.diff(t) > 0).all():
        t = np.arange(len(files)) / float(globals().get("VISION_TRACK_FPS") or 4)
    step = max(1, int(round(1 / float(np.median(np.diff(t))) / 6)))
    base, F, K = globals().get("VISION_FRAMES_DIR") or os.path.join(INPUT_DIR, "_vision_frames"), [], []
    for f, s in list(zip(files, t))[::step][:220]:
        x = cv2.imread(os.path.join(base, f))
        if x is None:
            if not F:
                return None, None                                    # its film isn't here
            continue
        F.append(cv2.resize(x, (960, int(round(x.shape[0] * 960 / x.shape[1]))), interpolation=cv2.INTER_AREA) if x.shape[1] != 960 else x)
        K.append(s)
    return (F, np.array(K)) if len(F) >= 12 else (None, None)


# ---- the column block for 53 ---------------------------------------------------------------------------------------------
def screen_closeup_matrix(src, keys, order, label=None):
    """src: the clips; keys: their clip keys; order: their index, most wanted first; label: which have a coverage tagged.
    -> DataFrame (cu_pc0.. the pictures, cu_men0.. the positions, has_closeup) on src.index, or None."""
    import cv2
    folder = os.path.join(TAG_MODEL_DIR, "closeups")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(TAG_MODEL_DIR, f"closeup_numbers_{_CU_VER}.pkl")
    have = _safe_read_pickle(path) if os.path.exists(path) else {}
    have = have if isinstance(have, dict) else {}
    # CONFIRMED CHANGE (requested 12/24: "do steps 1 and 2" -- step 2: the coach marks the screen): a clip with a marked moment is
    # cut there instead of at the 2 guessed ones (kept under its own name, so marking a clip later re-cuts it)
    mark = {k_: v_ for k_, v_ in _tm_screen_marks().items() if v_ is not None}
    name_ = lambda i: f"{keys[i]}@{mark[keys[i]]:.1f}" if keys[i] in mark else keys[i]
    todo = sorted([i for i in order if name_(i) not in have], key=lambda i: keys[i] not in mark)      # the marked ones first
    near, tried = 0, 0
    cap, t0, made, none, nofilm, last = float(globals().get("COVERAGE_CLOSEUP_MINUTES", 60)), time.time(), 0, 0, 0, time.time()
    err = {}
    for n, i in enumerate(todo):
        if (time.time() - t0) / 60 >= cap:
            break
        try:
            F, t = _cu_frames(src.loc[i])
            if F is None:
                nofilm += 1                                         # not remembered: the film may be back on a later run
                continue
            G, mh = _cu_detect(F)
            A = _cu_screens(G, mh, t) if G is not None else None
            if A is not None and keys[i] in mark:
                tried += 1
                near += any(abs(float(t[e[1]] - t[0]) - mark[keys[i]]) <= 1.0 for e in A["ev"])
                A = _cu_screens(G, mh, t, at=mark[keys[i]])
            if A is None:
                have[name_(i)] = None
                none += 1
            else:
                crops = _cu_crops(F, A, mh)
                have[name_(i)] = {"pic": _cu_numbers(crops), "men": _cu_men(A, mh)}
                nm = hashlib.sha1(keys[i].encode("utf-8")).hexdigest()[:16]
                cv2.imwrite(os.path.join(folder, nm + ".jpg"), np.vstack([np.hstack(o) for o in crops]), [cv2.IMWRITE_JPEG_QUALITY, 88])
                with open(os.path.join(folder, nm + ".json"), "w", encoding="utf-8") as fh:
                    json.dump({"clip_key": keys[i], "screens": [{"second": round(float(t[e[1]] - t[0]), 2), "score": round(e[0], 2)} for e in A["ev"]]}, fh)
                made += 1
        except Exception as e:
            err[type(e).__name__ + ": " + str(e)[:120]] = err.get(type(e).__name__ + ": " + str(e)[:120], 0) + 1
            if sum(err.values()) >= 5 and not made:
                break                                               # it isn't one bad clip
            continue
        if time.time() - last > 60:
            last = time.time()
            print(f"  [coverage model] close-ups: {made + none} of {len(todo)} clip(s), {(last - t0) / 60:.0f} of at most {cap:.0f} min", flush=True)
            _safe_to_pickle(have, path)
    if made or none:
        _safe_to_pickle(have, path)
    if tried:
        print(f"  [coverage model] screens marked by a coach: one of the 2 guessed moments was within a second on {near} of {tried}", flush=True)
    num = {}
    for i in src.index:
        v_ = have.get(name_(i))
        num[i] = v_ if v_ is not None else have.get(keys[i])         # marked but not cut again yet: the guessed one
    ok = [i for i in src.index if num[i] is not None]
    lab = set(label) if label is not None else set()
    left = sum(1 for i in order if name_(i) not in have)
    print(f"  [coverage model] close-ups of the screen: {made} new clip(s) this run ({(time.time() - t0) / 60:.0f} min); "
          f"{len([i for i in ok if i in lab])} of {len(lab)} tagged coverages have them"
          + (f"; {left} clip(s) still to do" if left else "") + (f" ({nofilm} with no film here)" if nofilm else "")
          + (f"; no screen found in {none}" if none else ""), flush=True)
    for k_, v_ in list(err.items())[:3]:
        print(f"  !! [coverage model] close-ups failed on {v_} clip(s): {k_}", flush=True)
    fit = [i for i in ok if i in lab]
    if len(fit) < 40:
        return None                                                 # too few to learn from yet
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import make_pipeline
    import joblib
    nm = sum(1 for i in fit if keys[i] in mark and name_(i) in have)
    print(f"  [coverage model] {nm} of them cut at a moment a coach marked", flush=True)
    pp, pca = os.path.join(TAG_MODEL_DIR, "closeup_pca.joblib"), None
    if globals().get("TAG_MODEL_RETRAIN") is False and os.path.exists(pp):
        try:
            pca = joblib.load(pp)
            pca = pca if isinstance(pca, dict) else None
        except Exception:
            pca = None
    if pca is None:
        pca = {z: make_pipeline(StandardScaler(), PCA(k_, random_state=0)).fit(np.stack([num[i][z] for i in fit]))
               for z, k_ in (("pic", _CU_PCA), ("men", 8))}
        joblib.dump(pca, pp)
    out = pd.concat([pd.DataFrame(0.0, index=src.index, columns=[f"{c_}{k}" for k in range(k_)]) for c_, k_ in (("cu_pc", _CU_PCA), ("cu_men", 8))], axis=1)
    for c_, z in (("cu_pc", "pic"), ("cu_men", "men")):
        T = pca[z].transform(np.stack([num[i][z] for i in ok]))
        out.loc[ok, [f"{c_}{k}" for k in range(T.shape[1])]] = T
    out["has_closeup"] = 0.0
    out.loc[ok, "has_closeup"] = 1.0
    return out


# ---- the two men a coach clicked ------------------------------------------------------------------------------------------
# CONFIRMED CHANGE (requested 12/27: "Teach the model from player positions around the screen. Analyze how well this does"). Checked on
# the first 40 marked clips: the guessed moment was within a second on 11 of 40 (luck: 9), and even AT the marked moment the tracker
# above followed the wrong man on 20 of 35. With the right moment and men (picked by eye), the screener's man stood a median 1.0
# player-heights from the ball on High Hedge, 2.3 on Flat Hedge and Switch, 3.0 on Drop. So the coach now also clicks the man with the
# ball and the screener's man, and this measures how far apart they are from the screen to 1.6 s after it.
# yolo11m at 1280 wide on ~2 seconds only (yolo11n on the whole clip missed men inside the screen). Done once a clip, kept in
# _tag_model/screen_men_v1.pkl. COVERAGE_MEN_MINUTES (45) = the most time a run spends on new ones.
_SM_T = (0.0, 0.5, 1.0, 1.6)
_SM_COLS = [f"cu_gap{k}" for k in range(4)] + [f"cu_near{k}" for k in range(4)] + ["cu_gap_ok"]


def _sm_videos():
    """{clip key: the clip's video in the app's data folder} -- the very video the coach marked, so his seconds and clicks fit it."""
    base = os.path.join(globals().get("APP_DATA_DIR") or OUTPUT_DIR, "model_feedback", "coverage")
    try:
        with open(os.path.join(base, "feedback.json"), encoding="utf-8") as fh:
            d = json.load(fh)
    except Exception:
        d = {}
    out = {x["clip_key"]: os.path.normpath(os.path.join(base, str(x["clip"]))) for x in (d.get("to_mark") or []) + (d.get("clips") or []) if x.get("clip_key")}
    return {_tm_fb_key(k): p for k, p in out.items() if os.path.exists(p)}


def _sm_window(row, at, video=None, key=None):
    """the clip's pictures from 0.3 s before the mark to 1.8 s after, 1280 wide, and their times from the clip's start: from the video
    the coach marked, else from the tracking frames"""
    import cv2
    if not video and key:                                           # an earlier feedback clip, still in the folder under its own name
        video = os.path.join(globals().get("APP_DATA_DIR") or OUTPUT_DIR, "model_feedback", "coverage",
                             f"clip_{hashlib.sha1(key.encode('utf-8')).hexdigest()[:12]}.mp4")
    if video and os.path.exists(video):
        c, F, K = cv2.VideoCapture(video), [], []
        fps, n, last = c.get(cv2.CAP_PROP_FPS) or 30.0, 0, -9
        while c.grab():
            s = n / fps
            n += 1
            if s > at + 1.8:
                break
            if s >= at - .3 and s - last > .12:
                ok, x = c.retrieve()
                if ok:
                    F.append(cv2.resize(x, (1280, int(round(x.shape[0] * 1280 / x.shape[1])))) if x.shape[1] != 1280 else x)
                    K.append(s)
                    last = s
        c.release()
        if len(F) >= 5:
            return F, K
    files = [f for f in str(row.get("track_files") if isinstance(row.get("track_files"), str) else "").split(";") if f]
    t = [x for x in str(row.get("track_times") if isinstance(row.get("track_times"), str) else "").split(";") if x]
    try:
        t = np.array(t, float)
    except ValueError:
        t = np.array([])
    if not files:
        return [], []
    if len(t) != len(files) or not (np.diff(t) > 0).all():
        t = np.arange(len(files)) / float(globals().get("VISION_TRACK_FPS") or 4)
    t = t - t[0]
    base, F, K, last = globals().get("VISION_FRAMES_DIR") or os.path.join(INPUT_DIR, "_vision_frames"), [], [], -9
    for f, s in zip(files, t):
        if at - .3 <= s <= at + 1.8 and s - last > .1:
            x = cv2.imread(os.path.join(base, f))
            if x is not None:
                F.append(cv2.resize(x, (1280, int(round(x.shape[0] * 1280 / x.shape[1]))), interpolation=cv2.INTER_AREA) if x.shape[1] != 1280 else x)
                K.append(float(s))
                last = s
    return F, K


def _sm_boxes(F):
    m = globals().get("_sm_model")
    if m is None:
        from ultralytics import YOLO
        if "vision_hooks_ensure" in globals():
            vision_hooks_ensure()
        m = globals()["_sm_model"] = YOLO("yolo11m.pt")
    out = []
    for x in F:
        b = m.predict(x, classes=[0], conf=.12, iou=.65, imgsz=1280, verbose=False)[0].boxes.xyxy.cpu().numpy().reshape(-1, 4)
        h = b[:, 3] - b[:, 1]
        out.append(b[(h > .06 * x.shape[0]) & (h < .5 * x.shape[0])])
    return out


def _sm_measure(B, t, at, ball, big, shape):
    """Boxes per frame + the two clicks -> [gap at each _SM_T, the nearest other man to the ball at each _SM_T] in player heights, or None."""
    from scipy.optimize import linear_sum_assignment
    H, W = shape[:2]
    t, z = np.asarray(t, float), int(np.argmin(np.abs(np.asarray(t, float) - at)))
    if abs(t[z] - at) > .35 or len(B[z]) < 2:
        return None
    feet = lambda b: np.c_[(b[:, 0] + b[:, 2]) / 2, b[:, 3]]

    def pick(p, taken=None):
        x, y, b = p[0] * W, p[1] * H, B[z]
        dx = np.maximum(np.maximum(b[:, 0] - x, 0), x - b[:, 2])
        dy = np.maximum(np.maximum(b[:, 1] - y, 0), y - b[:, 3])
        c = np.hypot(dx, dy) / (b[:, 3] - b[:, 1]) + .25 * np.abs((b[:, 0] + b[:, 2]) / 2 - x) / (b[:, 2] - b[:, 0])
        if taken is not None:
            c[taken] = 99
        return int(c.argmin()) if c.min() < .8 else None
    h = pick(ball)
    d = pick(big, h) if h is not None else None
    if h is None or d is None:
        return None
    mh = float(np.mean([B[z][k][3] - B[z][k][1] for k in (h, d)]))
    N, pan = len(B), np.zeros((len(B), 2))
    for f in range(1, N):                                           # how far the camera moved: the shift most men share
        a, b, best = feet(B[f - 1]), feet(B[f]), -9
        D = b[None] - a[:, None]
        for v in D.reshape(-1, 2)[np.hypot(*D.reshape(-1, 2).T) < 1.2 * mh] if len(a) and len(b) else ():
            s = (np.hypot(*(D - v).transpose(2, 0, 1)).min(1) < .12 * mh).sum() - .3 * np.hypot(*v) / mh
            if s > best:
                best, pan[f] = s, v
    cam, Q = np.cumsum(pan, 0), np.full((2, N, 2), np.nan)
    cur, vel, near = [feet(B[z])[k] - cam[z] for k in (h, d)], [np.zeros(2), np.zeros(2)], np.full(N, np.nan)
    dist = lambda v: np.hypot(v[..., 0], _CU_DEPTH * v[..., 1]) / mh
    for f in range(z, N):
        b = feet(B[f]) - cam[f]
        who = [None, None]
        if len(b):
            C = np.array([np.hypot(*(b - cur[r] - .6 * vel[r]).T) / mh for r in (0, 1)])
            for r, j in zip(*linear_sum_assignment(np.minimum(C, 1.2))):
                if C[r, j] < .75:
                    if f > z:
                        vel[r] = .5 * vel[r] + .5 * (b[j] - cur[r])
                    cur[r], who[r] = b[j], j
            o = [j for j in range(len(b)) if j not in who]
            near[f] = min([dist(b[j] - cur[0]) for j in o] + [6.0])
        Q[0, f], Q[1, f] = cur
    out = []
    for g in (dist(Q[0] - Q[1]), near):
        for s in _SM_T:
            k = int(np.argmin(np.abs(t - at - s)))
            out.append(float(np.clip(g[max(k, z)], 0, 6)) if np.isfinite(g[max(k, z)]) else np.nan)
    return out


def screen_men_matrix(src, keys):
    """The two men's distances for every clip with the coach's clicks -> DataFrame (_SM_COLS) on src.index, or None when there are none."""
    men = _tm_screen_men()
    if not men:
        return None
    path = os.path.join(TAG_MODEL_DIR, "screen_men_v1.pkl")
    have = _safe_read_pickle(path) if os.path.exists(path) else {}
    have = have if isinstance(have, dict) else {}
    name = lambda k: f"{k}@{men[k][0]:.1f}|{men[k][1][0]:.3f},{men[k][1][1]:.3f}|{men[k][2][0]:.3f},{men[k][2][1]:.3f}"
    vids = _sm_videos()
    cap, t0, made, bad = float(globals().get("COVERAGE_MEN_MINUTES", 45)), time.time(), 0, 0
    todo = [i for i in src.index if keys[i] in men and name(keys[i]) not in have]
    for i in todo:
        if (time.time() - t0) / 60 >= cap:
            break
        try:
            F, t = _sm_window(src.loc[i], men[keys[i]][0], vids.get(keys[i]), keys[i])
            if len(F) < 5:
                continue                                            # its film isn't here (or too few pictures a second)
            have[name(keys[i])] = _sm_measure(_sm_boxes(F), t, *men[keys[i]], F[0].shape)
            made += 1
        except Exception as e:
            bad += 1
            if bad == 1:
                print(f"  !! [coverage model] distances at a marked screen failed: {type(e).__name__}: {str(e)[:120]}", flush=True)
            if bad >= 5 and not made:
                break
    if made:
        _safe_to_pickle(have, path)
    out = pd.DataFrame(0.0, index=src.index, columns=_SM_COLS)
    for i in src.index:
        v = have.get(name(keys[i])) if keys[i] in men else None
        if v is not None:
            out.loc[i] = list(np.nan_to_num(np.array(v, float), nan=2.0)) + [1.0]
    globals()["_sm_raw"] = {keys[i]: have.get(name(keys[i])) for i in src.index if keys[i] in men}
    n = int(out["cu_gap_ok"].sum())
    print(f"  [coverage model] player positions at the screen: {n} clip(s) measured ({made} new, {(time.time() - t0) / 60:.0f} min)", flush=True)
    return out if n else None
