# ---------------------------------------------------------------------------------------------------------
# 55f_play_videos.py -- the short video of each of OUR play calls, from FastScout's Plays page.
# CONFIRMED CHANGE (requested 11/30: "On the scouting briefs, I want to be able to view a small .mp4 video for each of the
# play calls. These play call videos are available here and could be downloaded as part of one of the parser_models or
# parser_briefs notebooks. https://fastscout.fastmodelsports.com/plays/plays?league=NCAAB-III&season=26"). Then: "Link to
# the app" -- the brief carries a link on each play call and the video plays in the app (Analytics > Play Diagrams).
#
# What the page is: our team's playbook (FastDraw). Each play has diagram frames and, for ~36 of them, a ~5 second video
# (its address is .../fastdraw-api.../v1/plays/<play id>/assets/<asset id>/video). It holds OUR plays only -- there is no
# video for an opponent's sets. Each row of the list is clicked, its video address read, and the file saved.
#
# Writes: <data>/play_videos/<key>.mp4 and <data>/uww_play_videos.csv (play_name, key, key2, series, season, file, bytes).
# Settings (all optional, in the notebook cell): RUN_PLAY_VIDEOS (True), PLAY_VIDEOS_URL, PLAY_VIDEOS_RECHECK_HOURS (24),
# PLAY_VIDEOS_REFRESH (False = download again even when the file is there), PLAY_VIDEOS_MAX (None = every video).
# A problem prints a "!!" line and the run goes on -- no brief or model depends on this section.
# ---------------------------------------------------------------------------------------------------------------------
import os
import re
import time

import pandas as pd

RUN_PLAY_VIDEOS = globals().get("RUN_PLAY_VIDEOS", True)


def _pv_key(x):
    """The app's / brief's play-call key (streamlit_app._pd_key, 87 _sb_pd_key) -- keep the three the same."""
    k = re.sub(r"\([^)]*\)", " ", str(x).lower())
    k = re.sub(r"\b(?:option|opt)\b\.?", " ", k)
    return re.sub(r"[^a-z0-9#]+", "", k).replace("#", "n") or "x"


_PV_ROWS_JS = """() => {
  const rows = [...document.querySelectorAll('tr')].filter(r => r.querySelectorAll('td').length >= 4);
  return rows.map((r, i) => {
    const t = [...r.querySelectorAll('td')].map(td => td.innerText.trim()).filter(Boolean);
    return {i: i, season: t[0] || '', team: t[1] || '', series: t[2] || '', name: t[3] || '',
            vid: !!r.querySelector('svg path[d^="M7 10h16"]')};
  });
}"""


def _pv_url():
    u = globals().get("PLAY_VIDEOS_URL")
    if u:
        return u
    s = str(globals().get("SEASON") or "")
    m = re.match(r"^(\d{4})", s)
    yy = (m.group(1)[2:] if m else str(time.localtime().tm_year)[2:])
    return f"https://fastscout.fastmodelsports.com/plays/plays?league=NCAAB-III&season={yy}"


def _pv_rows_ready(page, timeout_s=30):
    """True once the list has rows (the page fills in 10-16 s after it opens)."""
    for _ in range(int(timeout_s * 2)):
        n = page.evaluate("() => [...document.querySelectorAll('tr')].filter(r => r.querySelectorAll('td').length >= 4).length")
        if n > 3:
            return True
        page.wait_for_timeout(500)
    return False


def _pv_clear(page):
    """Close whatever the last play opened (its video player / detail panel) so the list can be clicked again."""
    for _ in range(2):
        try:
            page.keyboard.press("Escape")
        except Exception:
            pass
        page.wait_for_timeout(200)
    try:
        page.evaluate("() => document.querySelectorAll('video').forEach(v => { try { v.pause(); } catch (e) {} v.remove(); })")
    except Exception:
        pass


def _pv_click_row(page, idx, list_url):
    """CONFIRMED BUG (fixed 12/7, the 12/6 21:15 models run: "!! [play videos] not saved -- Specials / Wizard: TimeoutError:
    Locator.click: Timeout 10000ms exceeded" for 29 of 36 plays). Each run saved ONE new video and then every later row's click
    timed out: the video player the last play opened stayed over the list. Now the player is closed first (Escape, the video
    removed); if the click still can't land, the list is opened again and the row clicked once more."""
    _tag = ("(i) => { document.querySelectorAll('[data-pvi]').forEach(e => e.removeAttribute('data-pvi'));"
            " const rs = [...document.querySelectorAll('tr')].filter(r => r.querySelectorAll('td').length >= 4);"
            " if (rs[i]) rs[i].setAttribute('data-pvi', String(i)); }")
    for attempt in (1, 2):
        if attempt == 2:
            page.goto(list_url, wait_until="domcontentloaded", timeout=60000)
            if not _pv_rows_ready(page, 40):
                raise RuntimeError("the play list did not load again after a click failed")
            page.wait_for_timeout(1500)
        _pv_clear(page)
        page.evaluate(_tag, idx)
        row = page.locator(f'tr[data-pvi="{idx}"]').first
        try:
            row.scroll_into_view_if_needed(timeout=10000)
            row.click(timeout=10000)
            return
        except Exception as e:
            if attempt == 2:
                # the reason Playwright gave ("... intercepts pointer events", "element is not visible") is the last line
                _why = [x.strip() for x in str(e).splitlines() if x.strip()]
                raise RuntimeError(f"the row could not be clicked: {_why[-1][:160] if _why else type(e).__name__}")


def _pv_one(page, idx, name, want_file, list_url=None):
    """Click row idx, open its video, save it. -> (bytes written or 0, message).
    CONFIRMED BUG (fixed 11/30): the first version clicked the row with JavaScript (tr.click()). That synthetic click makes the
    FastScout page replace itself with a 404, so only the first play ever worked and every later row failed. A real mouse click
    (Playwright's own .click(), which moves the pointer onto the row) works, so the row is tagged and clicked for real."""
    if not _pv_rows_ready(page, 5):
        page.reload()
        if not _pv_rows_ready(page, 40):
            return 0, "the play list did not load (page reloaded once)"
    _pv_click_row(page, idx, list_url or page.url)
    # the detail heading ends with the play's name; wait for it so a stale thumbnail from the last play is never used
    want = name.strip().lower()
    ok = False
    for _ in range(40):
        head = page.evaluate("() => { const h = [...document.querySelectorAll('h1,h2,h3,h4,h5,div,span')].filter(e => e.children.length == 0).map(e => e.innerText.trim())"
                             ".filter(t => t.includes('\u2022')); return h.length ? h[h.length - 1] : ''; }")
        if str(head).strip().lower().endswith(want):
            ok = True
            break
        page.wait_for_timeout(250)
    if not ok:
        return 0, f"the detail for this play did not open (heading read: {str(head)[:60]!r})"
    page.wait_for_selector("img[src*='media-attachments']", timeout=15000)
    page.wait_for_timeout(600)
    seen = []
    _cb = lambda r: seen.append(r) if ("/assets/" in r.url and r.url.rstrip("/").endswith("/video")) else None
    page.on("response", _cb)
    try:
        page.click("img[src*='media-attachments']", timeout=10000)
        src = None
        for _ in range(40):
            src = page.evaluate("() => { const v = document.querySelector('video'); return v ? (v.currentSrc || v.src) : null; }")
            if src and "/assets/" in src:
                break
            page.wait_for_timeout(250)
        if not src or "/assets/" not in src:
            return 0, "no video address appeared after the click"
        return _pv_save(page, src, seen, want_file)
    finally:
        page.remove_listener("response", _cb)
        _pv_clear(page)                    # (12/7) close the player before the next row


def _pv_save(page, src, seen, want_file):
    src = src.split("#")[0]
    # 1) straight download with the browser's own sign-in (cookies); 2) the bytes the page itself fetched
    err = ""
    try:
        resp = page.context.request.get(src, timeout=60000)
        ctype = str(resp.headers.get("content-type", ""))
        if resp.ok and ("video" in ctype or "octet" in ctype or "mp4" in ctype):
            body = resp.body()
            if len(body) > 2000:
                with open(want_file, "wb") as fh:
                    fh.write(body)
                return len(body), ""
        err = f"direct download answered {resp.status} ({ctype or 'no type'})"
    except Exception as e:                                         # printed below, never swallowed
        err = f"direct download failed ({type(e).__name__}: {str(e)[:120]})"
    for r in seen:
        try:
            if r.status == 200:
                body = r.body()
                if len(body) > 2000:
                    with open(want_file, "wb") as fh:
                        fh.write(body)
                    return len(body), ""
        except Exception as e:
            err += f"; page copy failed ({type(e).__name__})"
    return 0, err or "the video could not be saved"


def _pv_run(page, rows, out_dir, refresh, limit, list_url=None):
    done, errs = [], []
    wanted = [r for r in rows if r["vid"]]
    for r in wanted[:limit] if limit else wanted:
        key, key2 = _pv_key(r["name"]), _pv_key(f"{r['series']} {r['name']}")
        if str(r["series"]).strip().upper() in ("SLOB", "BLOB", "ELOB", "ATO"):
            key = ""                  # an out-of-bounds play named "Snap" is not the play call "Snap" (it matches as "SLOB Snap")
        fn = f"{key2}_{_pv_key(r['season'])}.mp4"
        path = os.path.join(out_dir, fn)
        got = os.path.getsize(path) if os.path.exists(path) else 0
        if got and not refresh:
            done.append({**r, "key": key, "key2": key2, "file": fn, "bytes": got})
            continue
        try:
            n, msg = _pv_one(page, r["i"], r["name"], path, list_url)
        except Exception as e:
            n, msg = 0, f"{type(e).__name__}: {str(e)[:160]}"
        if n:
            done.append({**r, "key": key, "key2": key2, "file": fn, "bytes": n})
        else:
            errs.append(f"{r['series']} / {r['name']}: {msg}")
    return done, errs


def _pv_section():
    if not RUN_PLAY_VIDEOS:
        print("[play videos] switched off (RUN_PLAY_VIDEOS = False)")
        return
    if globals().get("ANALYSIS_MODE"):
        print("[play videos] skipped in a team-analysis run (no UW-Whitewater sections)")
        return
    data = globals().get("APP_DATA_DIR") or globals().get("OUTPUT_DIR") or "."
    out_dir = os.path.join(data, "play_videos")
    idx_path = os.path.join(data, "uww_play_videos.csv")
    os.makedirs(out_dir, exist_ok=True)
    refresh = bool(globals().get("PLAY_VIDEOS_REFRESH", False))
    hours = float(globals().get("PLAY_VIDEOS_RECHECK_HOURS", 24))
    limit = globals().get("PLAY_VIDEOS_MAX")
    # (12/7) a run that missed some videos leaves _retry behind, so the next run tries again instead of waiting 24 hours
    retry_path = os.path.join(out_dir, "_retry")
    if os.path.exists(idx_path) and not refresh and not os.path.exists(retry_path) \
            and (time.time() - os.path.getmtime(idx_path)) < hours * 3600:
        try:
            have = pd.read_csv(idx_path)
            if len(have) and all(os.path.exists(os.path.join(out_dir, str(f))) for f in have["file"]):
                print(f"[play videos] {len(have)} play video(s) on file, checked less than {hours:g} h ago -- not checked again")
                return
        except Exception as e:
            print(f"!! [play videos] the index {idx_path} could not be read ({type(e).__name__}: {e}) -- checking again")
    url = _pv_url()
    print(f"[play videos] reading {url}")

    def _job(page):
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("() => [...document.querySelectorAll('tr')].filter(r => r.querySelectorAll('td').length >= 4).length > 3",
                               timeout=60000)
        page.wait_for_timeout(2500)
        rows = page.evaluate(_PV_ROWS_JS)
        n_vid = sum(1 for r in rows if r["vid"])
        print(f"[play videos] {len(rows)} play(s) listed, {n_vid} with a video")
        return _pv_run(page, rows, out_dir, refresh, limit, url)

    try:
        done, errs = run_in_fastscout_session(_job)
    except Exception as e:
        print(f"!! [play videos] couldn't read FastScout's Plays page ({type(e).__name__}: {str(e)[:200]}) -- "
              f"no play videos this run; nothing else depends on them")
        return
    if done:
        df = pd.DataFrame(done).rename(columns={"name": "play_name"})
        df = df.sort_values("season", ascending=False)[["play_name", "key", "key2", "series", "season", "file", "bytes"]]
        df.to_csv(idx_path, index=False)
        mb = df["bytes"].sum() / 1e6
        print(f"[play videos] {len(df)} play video(s) in {out_dir} ({mb:.1f} MB; biggest {df['bytes'].max() / 1e6:.1f} MB)")
    for e in errs:
        print(f"!! [play videos] not saved -- {e}")
    try:
        if errs:
            with open(retry_path, "w") as fh:
                fh.write("\n".join(errs))
        elif os.path.exists(retry_path):
            os.remove(retry_path)
    except Exception:
        pass
    if not done and not errs:
        print("!! [play videos] the page listed no play with a video")


_pv_section()
