# 02_parse_every_team_schedule_scrape_live_from.py -- code for the notebook section "Every team's own FastScout schedule snapshot (MHTML) lives in INPUT_DIR alongside per-game"
# Runs inside the notebook via run_section("02_parse_every_team_schedule_scrape_live_from"); its settings are in that notebook cell.

# Every team's own FastScout schedule snapshot (MHTML) lives in INPUT_DIR alongside per-game pbp/video/box
# MHTML files and scout-report PDFs -- process every "<Team> - Schedule.mhtml" file found there (not just
# UWW's). Filtering strictly on the "- Schedule.mhtml" suffix (not just "*.mhtml") matters here: INPUT_DIR is
# a single flat portable folder (unlike the original Databricks setup, which kept per-game MHTMLs in a
# separate volume from the team-schedule snapshots), so a bare "*.mhtml" glob would also match per-game files
# like "11_14_25 UW-Whitewater @ St. Thomas (TX)_box.mhtml" -- which also contains "whitewater" in its name
# and would otherwise be mistaken for UWW's own schedule snapshot below. Each real schedule file has the same
# 3 <table> structure: [0] game-by-game schedule/results, [1] season player box-score stats, [2] empty
# (template for future games).
import asyncio
import concurrent.futures
import os
import subprocess
import time
import traceback
from urllib.parse import urljoin, urlparse, parse_qs

schedules_dir = INPUT_DIR
# Glob both ".mhtml" (a manually-exported/uploaded snapshot) and ".html" (this notebook's own live-scrape
# cache -- see _save_scraped_html) -- the same *_scout.pdf/*_scout.html duality already used for reports.
schedule_mhtml_paths = sorted(
    p for p in glob.glob(f"{schedules_dir}/*.mhtml") + glob.glob(f"{schedules_dir}/*.html")
    # "(?:_\d{4})?" makes the "_<season start year>" suffix optional, so this matches both a legacy
    # filename (no suffix) and a new one saved with _add_season_suffix_to_path.
    if re.search(r"-\s*Schedule(?:_\d{4})?\.(mhtml|html)$", os.path.basename(p), re.IGNORECASE)
)
print(f"Found {len(schedule_mhtml_paths)} schedule MHTML file(s) in {schedules_dir}:")
for p in schedule_mhtml_paths:
    print(" -", os.path.basename(p))


def load_mhtml_html(path):
    """Extract the embedded text/html part from a saved MHTML web page archive."""
    with open(path, "rb") as f:
        raw = f.read()
    msg = email.message_from_bytes(raw, policy=policy.default)
    for part in msg.walk():
        if part.get_content_type() == "text/html":
            charset = part.get_content_charset() or "utf-8"
            return part.get_payload(decode=True).decode(charset, errors="replace")
    return None


def load_html_snapshot(path):
    """Load a saved HTML snapshot from disk, handling both a genuine MHTML web-page archive (from a
    browser's "Save as Webpage, Single File", parsed via load_mhtml_html) AND a plain rendered-HTML file (as
    saved by this notebook's own live-scrape caching -- see _save_scraped_html below) -- mirrors the same
    duality already established for scouting reports ("*_scout.pdf" vs "*_scout.html")."""
    if path.lower().endswith(".mhtml"):
        return load_mhtml_html(path)
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _save_scraped_html(html, dest_path, label):
    """Save raw scraped HTML to disk, the same way scouting reports are already cached as "*_scout.html" --
    confirmed by the user: they want everything this notebook scrapes persisted this way, not just held in
    memory for the current run, so a future run has a local backup if live scraping is unavailable or fails.
    Read back via load_html_snapshot (NOT load_mhtml_html directly -- this is plain HTML, not a real
    multipart MHTML archive)."""
    try:
        with open(dest_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"    [save] {label} -> {os.path.basename(dest_path)}")
    except Exception as save_error:
        print(f"    [save] Could not save {label} to {dest_path}: {type(save_error).__name__}: {save_error}")


def split_opponent(text):
    m = re.match(r"^(.*?)(\d+-\d+)$", str(text).strip())
    return (m.group(1).strip(), m.group(2)) if m else (text, None)


def split_result(text):
    m = re.match(r"^([WL])(\d+)-(\d+)$", str(text).strip())
    if not m:
        return (None, None, None)
    return (m.group(1), int(m.group(2)), int(m.group(3)))


# CONFIRMED CHANGE (requested: get from a game to its Synergy game page, e.g.
# https://apps.synergysports.com/basketball/games/69abb6434a361ba0101bd122/boxscore -- the start of exporting a game's
# clips as video). The 24-character Synergy game ID is already inside every schedule row's video link:
# ".../video?playlistUrl=https%3a%2f%2fbasketball.synergysportstech.com%2fapi%2fgames%2f<ID>%2ffullgamevideo%2fclips".
# Every schedule now carries it as synergy_game_id, plus that game's box-score page (synergy_boxscore_url). A game with no
# video link on FastScout (2025-26: 2/18 vs Stevens Point) has neither.
SYNERGY_BOXSCORE_URL = "https://apps.synergysports.com/basketball/games/{game_id}/boxscore"
_SYNERGY_GAME_ID_RE = re.compile(r"games(?:/|%2f)([0-9a-f]{24})(?![0-9a-f])", re.I)


def synergy_game_id(url):
    """The Synergy game ID in a FastScout/Synergy video link (or any Synergy game URL), else None."""
    if url is None or (isinstance(url, float) and pd.isna(url)):
        return None
    m = _SYNERGY_GAME_ID_RE.search(str(url))
    return m.group(1).lower() if m else None


def add_synergy_game_ids(df):
    """Adds synergy_game_id / synergy_boxscore_url from video_url (keeps an ID already there when the link is missing)."""
    if not isinstance(df, pd.DataFrame) or "video_url" not in df.columns:
        return df
    ids = df["video_url"].map(synergy_game_id)
    if "synergy_game_id" in df.columns:
        ids = ids.where(ids.notna(), df["synergy_game_id"])
    df["synergy_game_id"] = ids
    df["synergy_boxscore_url"] = ids.map(lambda g: SYNERGY_BOXSCORE_URL.format(game_id=g) if isinstance(g, str) and g else None)
    return df




def _resolve_team_link(href):
    """Normalize a team link href to an absolute fastscout.fastmodelsports.com URL. Live-rendered SPA pages
    often use RELATIVE hrefs (e.g. "/teams/<id>") for internal client-side-routed links, unlike an exported
    MHTML snapshot's browser-resolved absolute hrefs -- urljoin makes both cases resolve the same way."""
    return href if href.startswith("http") else urljoin(FASTSCOUT_ORIGIN, href)


# Games that have a scouting report -- one "*_scout.pdf" file per scouted matchup, named
# "<date> <Team A> @ <Team B>_scout.pdf", sitting alongside the schedule MHTMLs in INPUT_DIR. Used below
# to filter each team's own schedule down to only the games that have a matching scout report.
volume_dir = INPUT_DIR
# Confirmed by the user: no PDF is needed at all -- scouting reports auto-downloaded from FastScout are now
# saved as "*_scout.html" (the live report page's own rendered DOM) instead of trying to reproduce a PDF via
# Chromium's print pipeline, which never worked reliably across headless/headed and every print-media
# variation tried. Manually-uploaded reports stay as "*_scout.pdf" (from before this change) -- glob both so
# either format counts as "this opponent already has a report".
# Routed through find_scout_files() (Configuration cell) so the `before_scout` switch is honoured here:
# with before_scout="yes" the upcoming game's own report is left out of this list entirely, which in turn
# keeps it out of scouted_opponents_for() / _scout_pdf_already_exists() below.
scout_pdf_files = find_scout_files(volume_dir)


def scouted_opponents_for(team_name, scout_files):
    team_key = team_name.split()[0].lower()
    opponents = []
    for p in scout_files:
        # Confirmed by a live run: this only stripped "_scout.pdf" -- never updated when "*_scout.html"
        # downloads were added above, so any HTML-sourced report kept its "_scout.html" suffix baked into
        # the parsed opponent name (e.g. "Ripon Red Hawks_scout.html"). That garbled name then never matches
        # the real schedule's plain "Ripon Red Hawks" opponent text below, silently dropping that game from
        # the scouted-opponents filter -- confirmed by a live run where exactly the HTML-sourced AWAY-game
        # opponents (whose name ends up on the right side of " @ ", where the suffix lands) vanished from
        # UWW's own scouted schedule. Strip either extension.
        name = re.sub(r"_scout\.(pdf|html)$", "", os.path.basename(p), flags=re.IGNORECASE)
        name = re.sub(r"^\d+_\d+_\d+\s+", "", name)
        if " @ " not in name:
            continue
        left, right = [side.strip() for side in name.split(" @ ", 1)]
        if team_key in left.lower():
            opponents.append(right)
        elif team_key in right.lower():
            opponents.append(left)
    return opponents


# Parse the schedule dates (format from FastScout is like "Sat, Nov 16") into comparable datetimes.
# CONFIRMED CHANGE (requested): this used to hardcode "2025 if month >= 8 else 2026" -- a single
# season baked directly into the parser, silently wrong the moment a schedule snapshot from a
# DIFFERENT season is loaded (e.g. loading 2024-25 data alongside 2025-26). Confirmed live: every
# schedule page FastScout renders carries its own season directly on the page, in a "seasonDropdown"
# element showing text like "2025-2026" -- read via extract_season_start_year() below instead of
# assumed. _DEFAULT_SEASON_START_YEAR is kept as a fallback ONLY for the rare case a page's season
# text can't be found/parsed, so a run never hard-fails over this specifically.
_DEFAULT_SEASON_START_YEAR = 2025
# CONFIRMED CHANGE (season switch, 00b_season_switch): the run's season (SEASON_START_YEAR) is the default and the
# FastScout season code for the live pages -- a new season's first run has no saved schedule to read it from yet.
if globals().get("SEASON_START_YEAR"):
    _DEFAULT_SEASON_START_YEAR = int(SEASON_START_YEAR)
    FASTSCOUT_DOCS_SEASON = f"{int(SEASON_START_YEAR) % 100:02d}"

def extract_season_start_year(soup, fallback=None):
    """Read a FastScout team page's own season-selector text (e.g. "2025-2026") directly off the page,
    via its #seasonDropdown element, instead of assuming one hardcoded season for every page. Returns
    the season's START year (e.g. 2025 for "2025-2026") as an int, or `fallback` if the element isn't
    present or its text doesn't parse -- confirmed present on both UWW's own schedule page and every
    opponent schedule page checked so far, but not asserted as always-guaranteed to exist."""
    el = soup.find(id="seasonDropdown")
    if el is not None:
        m = re.search(r"(\d{4})\s*-\s*\d{2,4}", el.get_text(" ", strip=True))
        if m:
            return int(m.group(1))
    return fallback

def parse_schedule_date(date_str, season_start_year=None):
    """`season_start_year` is the ACADEMIC year the season started in (e.g. 2025 for "2025-2026") --
    pass the value extract_season_start_year() read off the specific page this date came from, so a
    date from a 2024-25 schedule and one from a 2025-26 schedule each resolve to their own real
    calendar year rather than both being forced through the same assumption. Falls back to
    _DEFAULT_SEASON_START_YEAR when no season_start_year is given (callers that can't easily thread a
    specific one through -- see the call sites further down this notebook)."""
    try:
        parsed = datetime.strptime(date_str.strip(), "%a, %b %d")
        _syear = season_start_year if season_start_year is not None else _DEFAULT_SEASON_START_YEAR
        year = _syear if parsed.month >= 8 else _syear + 1
        return parsed.replace(year=year)
    except (ValueError, AttributeError):
        return None

def _add_season_suffix_to_path(path, html):
    """Insert "_<season start year>" before the file extension, e.g. "UW-Whitewater - Schedule.html" ->
    "UW-Whitewater - Schedule_2025.html" -- read directly from the page's own season-selector text (see
    extract_season_start_year), so a schedule snapshot saved for one season can never collide with, or
    get silently confused with, one saved for a different season under the same base filename."""
    year = extract_season_start_year(BeautifulSoup(html, "lxml"), fallback=_DEFAULT_SEASON_START_YEAR)
    root, ext = os.path.splitext(path)
    return f"{root}_{year}{ext}"


def build_team_schedule_from_html(html, source_label):
    """Parse one team's own FastScout schedule page HTML (from an MHTML snapshot OR a live scrape) into a
    cleaned schedule DataFrame."""
    page_soup = BeautifulSoup(html, "lxml")
    page_tables = page_soup.find_all("table")

    team_name_raw = page_soup.find("h1").get_text(strip=True)
    team_name = re.match(r"^([^\d]+)", team_name_raw).group(1).strip()

    sched_raw = pd.read_html(StringIO(str(page_tables[0])))[0]

    row_els = [r for r in page_tables[0].find_all("tr") if r.find_all("td")]
    opponent_urls, game_urls, video_urls = [], [], []
    for row_el in row_els:
        hrefs = [a["href"] for a in row_el.find_all("a", href=True)]
        # Match on the "/teams/" path alone (not requiring the full domain) so RELATIVE hrefs from a live
        # SPA render match too -- see _resolve_team_link.
        fastscout_team_links = [h for h in hrefs if "/teams/" in h and "identity.hudl.com" not in h]
        opponent_links = [h for h in fastscout_team_links if "/games/" not in h]
        boxscore_links = [h for h in fastscout_team_links if "/boxscore" in h]
        video_links = [h for h in hrefs if "synergysports.com/video" in h]
        opponent_urls.append(_resolve_team_link(opponent_links[0]) if opponent_links else None)
        game_urls.append(_resolve_team_link(boxscore_links[0]) if boxscore_links else None)
        video_urls.append(video_links[0] if video_links else None)
    sched_raw["opponent_url"] = opponent_urls
    sched_raw["game_url"] = game_urls
    sched_raw["video_url"] = video_urls

    team_schedule = pd.DataFrame()
    team_schedule["date"] = sched_raw["Date"]
    opp_split = sched_raw["Opponent"].apply(split_opponent)
    team_schedule["opponent"] = opp_split.apply(lambda x: x[0])
    team_schedule["_rec"] = opp_split.apply(lambda x: x[1])   # the opponent's record; none = exhibition (see below)
    team_schedule["team"] = team_name
    team_schedule["location"] = sched_raw["Location"]
    team_schedule["opponent_url"] = sched_raw["opponent_url"]
    team_schedule["game_url"] = sched_raw["game_url"]
    team_schedule["video_url"] = sched_raw["video_url"]
    add_synergy_game_ids(team_schedule)
    res_split = sched_raw["Result"].apply(split_result)
    team_schedule["outcome"] = res_split.apply(lambda x: x[0])
    team_schedule["team_score"] = res_split.apply(lambda x: x[1])
    team_schedule["opponent_score"] = res_split.apply(lambda x: x[2])
    team_schedule["point_margin"] = team_schedule["team_score"] - team_schedule["opponent_score"]

    # This file's OWN real season, read from the page itself rather than assumed -- see
    # extract_season_start_year(). Stored as a real column (not just a local variable used once here) so
    # it travels with these rows through every later concat/filter, and any later code that needs to
    # resolve one of THIS team's own dates again (e.g. re-parsing a date pulled from a specific row) can
    # use the season that row actually came from, instead of falling back to a single assumed default.
    _season_start_year = extract_season_start_year(page_soup, fallback=_DEFAULT_SEASON_START_YEAR)
    team_schedule["season"] = f"{_season_start_year}-{str(_season_start_year + 1)[-2:]}"
    team_schedule["_parsed_date"] = team_schedule["date"].apply(lambda d: parse_schedule_date(d, _season_start_year))
    is_primary_team = "whitewater" in team_name.lower()

    if is_primary_team:
        scouted_opponents = scouted_opponents_for(team_name, scout_pdf_files)
        is_scouted = team_schedule["opponent"].apply(
            lambda opp: any(re.search(re.escape(short), opp, re.IGNORECASE) for short in scouted_opponents)
        )

        # Determine upcoming from the FULL schedule (not filtered to scouted-only) so that a new
        # opponent whose scout report hasn't been downloaded yet still gets flagged as upcoming and
        # triggers the live-scrape download below.
        team_schedule["Upcoming"] = "No"
        upcoming_idx = None
        upcoming_candidates = team_schedule[team_schedule["_parsed_date"] >= reference_date]
        if not upcoming_candidates.empty:
            upcoming_idx = upcoming_candidates["_parsed_date"].idxmin()
        if upcoming_idx is not None:
            team_schedule.loc[upcoming_idx, "Upcoming"] = "Yes"

        # Keep scouted opponents (played games) + the upcoming game (even if not yet scouted)
        keep_mask = (is_scouted & (team_schedule["_parsed_date"] < reference_date)) | (team_schedule.index == upcoming_idx)
        team_schedule = team_schedule[keep_mask].reset_index(drop=True)
        summary_note = f"scouted opponents: {scouted_opponents}"
    else:
        team_schedule = team_schedule[team_schedule["_parsed_date"] < reference_date].reset_index(drop=True)
        team_schedule["Upcoming"] = "No"
        summary_note = f"all games before {reference_date_str}"

    # CONFIRMED CHANGE (requested 12/1: "Exhibitions should not count anywhere."). FastScout lists every counting
    # opponent with its record ("Franklin Grizzlies 3-3"); a non-D-III opponent -- the exhibitions against D-I / D-II
    # teams (Olivet @ Saginaw Valley, Ripon @ Milwaukee) -- has none, and FastScout's own season stats leave those games
    # out. They are dropped here, before anything is built from the schedule, so no stat, box score, style match,
    # record, Film Tagging batch or brief ever sees them. The upcoming row is never dropped (a scrimmage / exhibition
    # we are about to play still needs its preseason brief). Overrides, matched on "<opponent words> <Mon D>" or the
    # opponent alone: EXHIBITION_GAMES forces a game out, COUNT_GAMES forces one in.
    _exh_rec = team_schedule["_rec"]
    if True:
        _key = (team_schedule["opponent"].astype(str) + " " + team_schedule["date"].astype(str)).str.lower()
        _hit = lambda lst: _key.apply(lambda k: any(all(w in k for w in str(e).lower().split()) for e in (lst or [])))   # noqa: E731
        _exh = _exh_rec.isna() | _hit(globals().get("EXHIBITION_GAMES"))
        _exh &= ~_hit(globals().get("COUNT_GAMES")) & (team_schedule["Upcoming"].astype(str) != "Yes")
        if _exh.any():
            print(f"  {team_name}: left out {int(_exh.sum())} exhibition game(s) (no D-III record on FastScout): "
                  + ", ".join(f"{d} {o}" for d, o in zip(team_schedule.loc[_exh, "date"], team_schedule.loc[_exh, "opponent"])),
                  flush=True)
            # CONFIRMED CHANGE (requested 12/2: "drop exhibition games from everything built from tagged film"). The games
            # dropped here are remembered in inputs/_exhibition_games.csv (accumulated across runs and teams), so the
            # play-call tables, the keys and the brief can leave the same games' FILM out too (47 _pl_exhibition_mask).
            try:
                _exf = os.path.join(INPUT_DIR, "_exhibition_games.csv")
                _new = pd.DataFrame({"team": str(team_name),
                                     "opponent": team_schedule.loc[_exh, "opponent"].astype(str).str.strip(),
                                     "game_date": pd.to_datetime(team_schedule.loc[_exh, "_parsed_date"], errors="coerce").dt.strftime("%Y-%m-%d")})
                _old = pd.read_csv(_exf) if os.path.exists(_exf) else pd.DataFrame(columns=_new.columns)
                pd.concat([_old, _new], ignore_index=True).drop_duplicates(["team", "opponent", "game_date"]) \
                    .to_csv(_exf, index=False)
            except Exception as _exe:
                print(f"  (exhibition list not saved: {type(_exe).__name__}: {_exe})", flush=True)
            team_schedule = team_schedule[~_exh].reset_index(drop=True)
    team_schedule = team_schedule.drop(columns=["_parsed_date", "_rec"], errors="ignore")

    # CONFIRMED BUG (fixed here): this nulls every column NOT in the allowlist below for the upcoming
    # (not-yet-played) row -- correct for score/outcome columns, which really would be a leak, but
    # "season" wasn't in the allowlist when it was added, so it silently got nulled out here too. Usually
    # invisible (any OTHER row's "season" value was still fine to read), but when the upcoming game is
    # the ONLY row left after filtering -- exactly the "reference_date before UWW's first game" case --
    # .iloc[0] hits this nulled row directly, and int(str(None).split("-")[0]) raised "ValueError:
    # invalid literal for int() with base 10: 'None'" two cells down. "season" isn't leaky information
    # the way a score/outcome is -- it's added to the allowlist alongside the other non-result columns.
    team_schedule.loc[
        team_schedule["Upcoming"] == "Yes",
        team_schedule.columns.difference(["date", "opponent", "Upcoming", "team", "location", "opponent_url", "game_url", "video_url",
                                         "synergy_game_id", "synergy_boxscore_url", "season"]),
    ] = None

    print(f"  {team_name} ({source_label}): {len(team_schedule)} game(s) -- {summary_note}")
    return team_schedule, page_soup, page_tables


def build_team_schedule(schedule_path):
    """Parse one team's own saved FastScout schedule snapshot (a genuine ".mhtml" export OR this notebook's
    own live-scrape ".html" cache -- see load_html_snapshot) into a cleaned schedule DataFrame."""
    html = load_html_snapshot(schedule_path)
    return build_team_schedule_from_html(html, source_label=os.path.basename(schedule_path))


def login_to_fastscout(page, username, password, timeout_ms=20000):
    """Log into FastScout via Hudl's Auth0 Universal Login flow. Selectors avoid the dynamic
    React-generated ids/names seen in a saved snapshot of this flow (e.g. "uniId_:r0:") since those
    regenerate every session -- input[type=...] plus button role/name are stable across sessions instead.

    Each step is wrapped separately and re-raises with the URL at that point PLUS any visible on-page error
    text (Auth0's Universal Login shows invalid-credential/MFA/CAPTCHA errors as text on the page itself,
    not as an HTTP error or a distinct exception type) -- otherwise every failure mode collapses into the
    same generic timeout with no way to tell WHY the login didn't go through.
    """

    def _page_error_text():
        for selector in ('[role="alert"]', ".error-message", "#error-element-password", "#error-element-username"):
            try:
                text = page.locator(selector).first.inner_text(timeout=1000)
                if text and text.strip():
                    return text.strip()
            except Exception:
                continue
        return None

    try:
        email_input = page.locator('input[type="email"]')
        email_input.wait_for(timeout=timeout_ms)
        email_input.fill(username)
        # An UNANCHORED "continue" regex also matches Hudl's "Continue with Google/Facebook/Apple" social
        # login buttons on this page, which Playwright's strict mode rejects as an ambiguous match (4
        # elements). Anchoring to the exact button text disambiguates it from those.
        page.get_by_role("button", name=re.compile(r"^continue$", re.IGNORECASE)).click()
    except Exception as e:
        error_text = _page_error_text()
        raise RuntimeError(
            f"FastScout login failed at the EMAIL step (url={page.url}): {type(e).__name__}: {e}"
            + (f" -- page showed: {error_text!r}" if error_text else "")
        ) from e

    try:
        password_input = page.locator('input[type="password"]')
        password_input.wait_for(timeout=timeout_ms)
        password_input.fill(password)
        page.get_by_role("button", name=re.compile(r"^(continue|log ?in)$", re.IGNORECASE)).click()
    except Exception as e:
        error_text = _page_error_text()
        raise RuntimeError(
            f"FastScout login failed at the PASSWORD step (url={page.url}): {type(e).__name__}: {e}"
            + (f" -- page showed: {error_text!r}" if error_text else "")
        ) from e

    try:
        page.wait_for_url(re.compile(r"fastscout\.fastmodelsports\.com"), timeout=timeout_ms)
    except Exception as e:
        error_text = _page_error_text()
        raise RuntimeError(
            "FastScout login did not redirect back to fastscout.fastmodelsports.com after submitting "
            f"credentials (still at url={page.url}): {type(e).__name__}: {e}"
            + (f" -- page showed: {error_text!r}" if error_text else "")
            + " -- this usually means the username/password was rejected (wrong credentials, an MFA prompt, "
            "or a CAPTCHA), not a code bug."
        ) from e


def _goto_with_auth_retry(page, url, wait_selector, timeout_ms=30000):
    """Navigate to url and wait for wait_selector to appear. FastScout's auth-guard redirect to
    identity.hudl.com is ASYNC client-side JS -- observed to fire well AFTER "domcontentloaded" (and even
    "networkidle") have already been reached, so checking page.url immediately after goto() returns is
    unreliable and can miss it entirely (page.url still showed the ORIGINAL url right after goto(), yet
    ended up on identity.hudl.com by the time wait_for_selector's own timeout had elapsed). Instead, let
    wait_for_selector run its full course; if it fails AND we're on identity.hudl.com by then (checked AFTER
    that wait, when the async redirect has had time to actually happen), log in and retry once."""
    page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
    try:
        page.wait_for_selector(wait_selector, timeout=timeout_ms)
        return
    except Exception:
        if "access_token=" in page.url:
            # A SILENT SSO re-auth (valid Hudl session cookies already present, so no interactive
            # email/password form was ever shown) can complete its ENTIRE identity.hudl.com -> callback ->
            # "#access_token=..." redirect dance WHILE this wait_for_selector call was already polling --
            # confirmed by a live run's own Playwright action log showing exactly that sequence happen
            # mid-wait. By the time it lands back on fastscout.fastmodelsports.com with the token in the URL
            # hash, most/all of the original timeout budget is already spent, leaving the SPA no time to
            # actually consume that token and render the page. This is NOT the "stuck needing interactive
            # login" case below (we're not on identity.hudl.com) -- just give it one more full timeout
            # window to finish rendering on its own instead of failing immediately.
            print(f"    [auth-retry] landed on an in-progress SSO callback ({page.url}) while waiting on {url} -- giving it a fresh wait instead of failing")
            page.wait_for_selector(wait_selector, timeout=timeout_ms)
            return
        if "identity.hudl.com" not in page.url:
            raise

    print(f"    [auth-retry] got redirected to identity.hudl.com while waiting on {url} -- logging in and retrying")
    login_to_fastscout(page, fastscout_username, fastscout_password, timeout_ms=timeout_ms)
    print(f"    [auth-retry] login_to_fastscout returned, now at {page.url} -- re-navigating to {url}")
    page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
    print(f"    [auth-retry] re-navigated, now at {page.url} -- waiting for {wait_selector!r}")
    try:
        page.wait_for_selector(wait_selector, timeout=timeout_ms)
    except Exception:
        # This is the SECOND failure (after an already-completed login) -- dump whatever is actually
        # visible on screen, since a bare timeout gives no clue whether this is a stuck spinner, a repeat
        # MFA/consent prompt, or something else entirely looping back through the auth provider.
        try:
            visible_text = page.locator("body").inner_text(timeout=2000)[:800]
        except Exception as text_error:
            visible_text = f"<could not read body text: {type(text_error).__name__}: {text_error}>"
        print(
            f"    [auth-retry] STILL stuck after retry -- url={page.url}, title={page.title()!r}\n"
            f"    [auth-retry] visible body text (first 800 chars): {visible_text!r}"
        )
        raise


def _click_tab_by_text(page, label, timeout_ms=30000):
    """Click a nav tab/link by its exact visible text (case-insensitive) within the already-loaded FastScout
    SPA. Direct page.goto() to a sub-route URL (e.g. '/games', '/documents') gets silently redirected back to
    '/analytics/dashboard' -- FastScout only renders those views via client-side navigation (an in-app click
    on the corresponding nav tab), not a fresh full-page load. Confirmed by observation: navigating straight
    to '.../games?...' consistently lands on '.../analytics/dashboard' instead, showing the SAME efficiency
    panel regardless of which team's page was requested."""
    page.get_by_text(re.compile(rf"^{re.escape(label)}$", re.IGNORECASE)).first.click(timeout=timeout_ms)


def scrape_rendered_html(page, url, wait_selector="#myTeamSchedule", timeout_ms=30000, save_path=None):
    """Navigate to a FastScout team's base page, then click the 'SCHEDULE' nav tab to reach its schedule
    table client-side -- see _click_tab_by_text for why a direct URL to the schedule sub-route doesn't work.
    If save_path is given, caches the scraped HTML there (see _save_scraped_html) the same way scouting
    reports are cached."""
    print(f"    [scrape] navigating to {url}")
    try:
        _goto_with_auth_retry(page, url, "text=SCHEDULE", timeout_ms)
        print(f"    [scrape] landed on {page.url} -- clicking 'SCHEDULE' tab")
        # CONFIRMED BUG (fixed; first 2026-27 run: Ripon's and Carroll's team pages asked for season=26 but FastScout sent
        # them to season=25, so last season's schedule was read as this season's -- the 2025 Ripon game came back dated
        # 2026-11-07 and Frame capture re-captured it under that date). When FastScout lands on another season, the
        # page's season selector is switched to the one asked for before the schedule is read.
        _want_s = re.search(r"season=(\d+)", url)
        _got_s = re.search(r"season=(\d+)", page.url)
        if _want_s and _got_s and _want_s.group(1) != _got_s.group(1):
            _yy = 2000 + int(_want_s.group(1))
            _lab = f"{_yy}-{_yy + 1}"
            try:
                page.locator("#seasonDropdown").first.click(timeout=timeout_ms)
                page.get_by_text(re.compile(rf"^\s*{_lab}\s*$")).last.click(timeout=timeout_ms)
                page.wait_for_timeout(2500)
                print(f"    [scrape] FastScout opened season {_got_s.group(1)} -- switched the season selector to {_lab}"
                      f" (now {page.url})", flush=True)
            except Exception as _se:
                print(f"    [scrape] FastScout opened season {_got_s.group(1)} and its season selector couldn't be "
                      f"switched to {_lab} ({type(_se).__name__}) -- this page is NOT used as {_lab}", flush=True)
                raise RuntimeError(f"FastScout showed season {_got_s.group(1)} instead of {_want_s.group(1)}")
        _click_tab_by_text(page, "SCHEDULE", timeout_ms)
        page.wait_for_selector(wait_selector, timeout=timeout_ms)
        # The container can become visible before its rows finish an async data fetch triggered by the tab
        # click -- wait for an actual <tr> inside it too, not just the container itself.
        page.wait_for_selector(f"{wait_selector} tr", timeout=timeout_ms)
        # This page ALSO renders a second table just below the schedule -- the season player box-score
        # stats table (tables[1] in the next cell) -- which loads via its OWN separate async fetch that the
        # waits above don't cover at all (they only target #myTeamSchedule, i.e. tables[0]). Confirmed by a
        # live run: tables[0] came back fully populated but tables[1] had zero data rows -- same "captured
        # before the async widget finished loading" issue already seen with the ScoutBuilder boxscore Tile.
        # Each populated player row renders its name in a "<div data-id=\"...\">" cell (header cells use
        # col/label/statkey attributes instead, never data-id), so wait on that as a stable marker that this
        # second table has actually loaded before capturing the page.
        #
        # Confirmed by a live run: for 3 opponents this STILL timed out even though the selector resolved to
        # 30+ matching elements on every single poll (e.g. 32 for Aurora) -- Playwright just never considered
        # the first one "visible". That's the signature of a virtualized/lazy-rendered table (react-window
        # style): rows already exist in the DOM with real data (a data-id already set), but with a
        # collapsed/zero-size bounding box until actually scrolled into view -- the exact same lazy-render
        # behavior already confirmed for the ScoutBuilder boxscore Tile, which needed an explicit
        # scroll_into_view_if_needed() to force it to render. Scroll the stats table's own header row into
        # view first (its rows share the same "stat-table-row" class already seen on the header) to trigger
        # that, before waiting on its data cells.
        try:
            page.locator("tr.stat-table-row").first.scroll_into_view_if_needed(timeout=5000)
        except Exception:
            pass
    except Exception as e:
        raise RuntimeError(
            f"Could not reach the schedule view from {url} (actual url={page.url}, title={page.title()!r}): "
            f"{type(e).__name__}: {e}"
        ) from e

    # Confirmed by a live run: for EVERY opponent, this wait timed out even though the schedule table
    # ({wait_selector} and its <tr> rows, both awaited above) had already loaded successfully -- the
    # elements it found (e.g. 30 for Ripon, showing a player name like "Olin Zellmer") belong to a
    # DIFFERENT widget entirely (a roster/top-players panel elsewhere on the team page), not the schedule
    # table's own rows. This step only exists for the season player box-score STATS table (tables[1]),
    # which build_team_schedule_from_html (the only consumer of this function's result) never reads --
    # it only ever uses tables[0], the schedule table already confirmed loaded above. Making a failure here
    # non-fatal instead of raising means an opponent's schedule (already successfully captured) no longer
    # gets thrown away and replaced by a usually-nonexistent local backup file just because this unrelated,
    # unused-by-this-caller widget didn't finish loading.
    try:
        page.wait_for_selector("td div[data-id]", timeout=timeout_ms)
    except Exception as e:
        print(f"    [scrape] (non-fatal) second stats table never loaded, proceeding with schedule table only: {type(e).__name__}: {e}")
    print(f"    [scrape] landed on {page.url}")
    html = page.content()
    if save_path:
        # Same season-suffixed save as UW-Whitewater's own schedule above -- see _add_season_suffix_to_path.
        _save_scraped_html(html, _add_season_suffix_to_path(save_path, html), "scraped opponent schedule")
    return html


def _ensure_playwright_ready():
    """Import playwright.sync_api, installing the pip package and/or the Chromium browser binary first if
    either isn't already present. Both the scouting-report-PDF download step and the opponent-schedule
    scraping step below need this, so it's centralized here instead of duplicated in each."""
    try:
        from playwright.sync_api import sync_playwright
    except ModuleNotFoundError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "playwright"])
        from playwright.sync_api import sync_playwright

    # The "playwright" PIP PACKAGE and the actual Chromium BROWSER BINARY install separately, and can drift
    # out of sync after a fresh pip install, an environment rebuild, or a Playwright version bump -- that's
    # exactly what the "Looks like Playwright was just installed or updated -- please run playwright install"
    # message means. Running this every time is a fast no-op once the browser is already downloaded, so
    # there's no need to run it manually in a separate terminal.
    # CONFIRMED BUG (fixed; "python.exe - Application Error ... (0xc0000142)" popup every run, and FastScout scraping /
    # scout-report check failing with exit status 3221225794): this started a second python.exe on EVERY run just to run
    # "playwright install chromium", and on this computer Windows fails to start that child process. Now the install
    # only runs when Chromium really isn't downloaded yet (checked in-process, no new python.exe), and a failed install
    # no longer stops the scrape when the browser is already there.
    if globals().get("_PW_CHROMIUM_OK"):
        return sync_playwright
    import glob as _pw_glob
    _pw_root = os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or os.path.join(
        os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "ms-playwright")
    _have = bool(_pw_glob.glob(os.path.join(_pw_root, "chromium-*")))        # no new process needed to check
    if not _have:
        try:
            subprocess.check_call([sys.executable, "-m", "playwright", "install", "chromium"])
        except Exception as _e:
            print(f"  (playwright install chromium failed: {type(_e).__name__}: {_e} -- trying the browser anyway)", flush=True)
    globals()["_PW_CHROMIUM_OK"] = True
    return sync_playwright




def _ensure_fastscout_login(page, timeout_ms=30000):
    """Log into FastScout if not already authenticated. Uses a KNOWN, always-valid URL ("myTeam" is a
    literal alias FastScout resolves to whichever team the logged-in account belongs to) to reliably trigger
    Hudl's auth redirect, rather than navigating to an arbitrary opponent's page first and hoping the
    redirect behaves consistently.

    IMPORTANT: after a fresh login, FastScout always lands on
    ".../teams/myTeam/analytics/dashboard?league=...&season=..." regardless of what URL originally triggered
    it -- so callers must always explicitly (re-)navigate to wherever they actually want afterward. This
    function only guarantees the session is authenticated, not that the page is showing anything useful.

    Confirmed by the user hitting a "season=25 -> season=26" redirect on this exact "myTeam" URL: FastScout's
    "myTeam" alias appears to resolve to the ACCOUNT'S currently-active season, silently overriding whatever
    `season=` this URL requested once real-world time moves past that season (e.g. the 2025-26 season this
    notebook analyzes was already over by the time this ran). Not fatal by itself (login still succeeds),
    but risky: any view reached via "myTeam" AFTER this redirect -- e.g. scrape_uww_live_schedule's SCHEDULE
    tab click below -- could then silently show the WRONG season's data instead of raising an error. Log a
    loud, explicit warning whenever the landed season doesn't match FASTSCOUT_DOCS_SEASON, rather than
    letting that redirect pass by unnoticed in the ordinary "landed on {page.url}" print below.
    """
    known_url = f"https://fastscout.fastmodelsports.com/teams/myTeam/analytics/dashboard?league={FASTSCOUT_DOCS_LEAGUE}&season={FASTSCOUT_DOCS_SEASON}"
    print(f"    [login] navigating to {known_url}")
    _goto_with_auth_retry(page, known_url, "text=SCHEDULE", timeout_ms)
    print(f"    [login] confirmed logged in, landed on {page.url}")

    landed_season = parse_qs(urlparse(page.url).query).get("season", [None])[0]
    if landed_season is not None and landed_season != FASTSCOUT_DOCS_SEASON:
        print(
            f"    [login] WARNING: requested season={FASTSCOUT_DOCS_SEASON!r} but FastScout's \"myTeam\" "
            f"redirect landed on season={landed_season!r} instead -- this account's \"current\" season has "
            f"moved on. Any view reached via \"myTeam\" from here (e.g. the live schedule scrape below) may "
            f"now be showing season {landed_season} data instead of season {FASTSCOUT_DOCS_SEASON}. Verify "
            "the scraped schedule's games actually belong to the intended season before trusting this run's output."
        )

    # Diagnostic: persist this login's own LANDING page HTML too -- the "myTeam" analytics/dashboard view,
    # captured BEFORE any caller clicks away to another tab (e.g. scrape_uww_live_schedule's SCHEDULE click).
    # Confirmed by inspecting the already-saved SCHEDULE tab snapshot: the "Top Rebounders/Scorers/3PT/FT"
    # leaderboard tiles the user asked about do NOT appear there -- so if they exist anywhere on this account,
    # this dashboard landing page (nothing currently captures it) is the next most likely place. One-time save
    # per session bootstrap (this function only runs once per lazily-opened session -- see
    # run_in_fastscout_session) -- cheap, and gives a real snapshot to search instead of guessing selectors.
    try:
        _save_scraped_html(
            page.content(), os.path.join(schedules_dir, "myTeam - Analytics Dashboard.html"),
            "myTeam analytics dashboard (diagnostic)",
        )
    except Exception as dashboard_save_error:
        print(f"    [login] (non-fatal) could not save analytics/dashboard diagnostic snapshot: {type(dashboard_save_error).__name__}: {dashboard_save_error}")


def scrape_uww_live_schedule(page, timeout_ms=30000, save_path=None):
    """Scrape UW-Whitewater's own schedule table live from FastScout, instead of relying on a manually
    exported/uploaded schedule MHTML snapshot. Assumes the page is already on a loaded, authenticated team
    page (e.g. via _ensure_fastscout_login) -- just clicks the 'SCHEDULE' nav tab from there (see
    _click_tab_by_text for why a direct URL to this sub-route doesn't work). If save_path is given, caches
    the scraped HTML there (see _save_scraped_html) the same way scouting reports are cached."""
    print("    [scrape] clicking 'SCHEDULE' tab")
    _click_tab_by_text(page, "SCHEDULE", timeout_ms)
    page.wait_for_selector("#myTeamSchedule", timeout=timeout_ms)
    # The container can become visible before its rows finish an async data fetch triggered by the tab
    # click -- wait for an actual <tr> inside it too, not just the container itself.
    try:
        page.wait_for_selector("#myTeamSchedule tr", timeout=timeout_ms)
    except Exception as e:
        raise RuntimeError(
            f"'#myTeamSchedule' appeared but never got any <tr> rows within {timeout_ms}ms (url={page.url}): "
            f"{type(e).__name__}: {e}"
        ) from e
    print(f"    [scrape] landed on {page.url}")
    html = page.content()
    if save_path:
        # CONFIRMED CHANGE (requested): save with a "_<season start year>" suffix (e.g.
        # "..._2025.html") so a snapshot saved for one season never collides with, or gets mistaken
        # for, one saved for a different season under the exact same base filename.
        _save_scraped_html(html, _add_season_suffix_to_path(save_path, html), "UW-Whitewater's own scraped schedule")
    return html


# FastScout login lives behind Hudl's identity provider. Credentials are resolved from
# FASTSCOUT_USERNAME / FASTSCOUT_PASSWORD environment variables, optionally loaded from a local ".env"
# file (via python-dotenv) sitting next to this notebook. A ".env" file (git-ignored!) would look like:
#   FASTSCOUT_USERNAME=you@example.com
#   FASTSCOUT_PASSWORD=your-password
try:
    from dotenv import load_dotenv

    load_dotenv()
except ModuleNotFoundError:
    pass

fastscout_username = os.environ.get("FASTSCOUT_USERNAME")
fastscout_password = os.environ.get("FASTSCOUT_PASSWORD")

if not (fastscout_username and fastscout_password):
    print(
        "No FastScout credentials found (checked FASTSCOUT_USERNAME/FASTSCOUT_PASSWORD env vars / .env) -- "
        "live scraping will be skipped and every opponent will fall back to its local backup MHTML."
    )

# Synergy Sports Tech (auth.synergysportstech.com) is a SEPARATE identity provider from FastScout/Hudl --
# confirmed by a live run that it does NOT share FastScout's username/password (login_to_synergy in the
# video-tagging helpers cell below submitted the FastScout credentials and got a real "Invalid username or
# password" back from Synergy's own server). Resolved the same way, from its own SYNERGY_USERNAME /
# SYNERGY_PASSWORD env vars / ".env" entries:
#   SYNERGY_USERNAME=you@example.com
#   SYNERGY_PASSWORD=your-synergy-password
synergy_username = os.environ.get("SYNERGY_USERNAME")
synergy_password = os.environ.get("SYNERGY_PASSWORD")

if not (synergy_username and synergy_password):
    print(
        "No Synergy credentials found (checked SYNERGY_USERNAME/SYNERGY_PASSWORD env vars / .env) -- "
        "live video-clip scraping will fail for any game not already cached locally."
    )


def _this_season_file(path):
    """CONFIRMED BUG (fixed with the season switch): a saved page with ANOTHER season's "_<year>" suffix
    ("UW-Whitewater - Schedule_2023.html", kept for head-to-head) must never be taken as this season's -- once this
    season's own page is saved as "..._2026.html", "..._2023.html" sorted first and would have been picked."""
    m = re.search(r"_(\d{4})\.m?html$", os.path.basename(str(path)), re.IGNORECASE)
    yr = globals().get("SEASON_START_YEAR")
    return not (m and yr and int(m.group(1)) != int(yr))


def _schedule_fresh(path):
    """CONFIRMED CHANGE (season switch): during the season being played (after the switch) a saved schedule is only
    reused for SCHEDULE_REFRESH_HOURS (12) -- then it's read live again so new results come in. A finished season's
    saved schedules are always reused (the original "captured once is enough" rule)."""
    if not path or not os.path.exists(path):
        return False
    if not globals().get("LAST_SEASON"):
        return True
    if _schedule_has_unscored_past_game(path):
        return False
    return (time.time() - os.path.getmtime(path)) < 3600 * float(globals().get("SCHEDULE_REFRESH_HOURS", 12))


def _schedule_has_unscored_past_game(path):
    """CONFIRMED BUG (fixed 12/6, the Alma brief): a schedule saved the morning of a game was reused for 12 hours, so the
    banner said 3-2 / 4-3 the night both teams played (UWW beat Olivet, Alma lost to Ohio Northern on 12/5). A saved
    schedule that lists a game dated before today with no result is now read live again, whatever its age."""
    try:
        html = load_html_snapshot(path)
        tbl = BeautifulSoup(html, "lxml").find("table")
        if tbl is None:
            return False
        raw = pd.read_html(StringIO(str(tbl)))[0]
        if not {"Date", "Result"} <= set(raw.columns):
            return False
        syear = extract_season_start_year(BeautifulSoup(html, "lxml"), fallback=_DEFAULT_SEASON_START_YEAR)
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        for d, res in zip(raw["Date"], raw["Result"]):
            pd_ = parse_schedule_date(str(d), syear)
            if pd_ is not None and pd_ < today and split_result(res)[0] is None:
                print(f"  {os.path.basename(path)}: {str(d).strip()} has no result yet -- reading the schedule live again")
                return True
    except Exception:
        return False
    return False


# CONFIRMED BUG (fixed 12/24, "Why does Hamline scouting report not look correct"): parser_analysis had TEAM = Hamline Pipers but
# TEAM_URL was still St. Norbert's page from the run before. St. Norbert's schedule and roster were saved under Hamline's name, so
# no game was "Hamline's" and the report came out empty, with St. Norbert's players. A FastScout page names its team in its title
# ("St. Norbert - Schedule"): every saved or scraped team page is now checked against the team it is for.
_TEAM_WORDS_COMMON = {"north", "south", "east", "west", "saint", "state", "college", "university", "central", "wisconsin", "the"}


def _team_page_title(src):
    """The team a FastScout schedule / roster page says it is (path or html), or None when it doesn't say."""
    try:
        if len(str(src)) < 1000 and os.path.exists(str(src)):
            with open(src, encoding="utf-8", errors="replace") as fh:
                src = fh.read(400000)
        m = re.search(r"<title[^>]*>\s*(.*?)\s+-\s+(?:Schedule|Roster)\s*</title>", str(src)[:400000], re.I | re.S)
        return m.group(1).strip() if m else None
    except Exception:
        return None


def _team_page_ok(src, team):
    """False only when the page names a different team."""
    t = _team_page_title(src)
    if not t:
        return True
    n = lambda v: re.sub(r"[^a-z0-9]+", "", str(v).lower())
    if n(t) in n(team) or n(team) in n(t):
        return True
    w = lambda v: {x for x in re.split(r"[^a-z0-9]+", str(v).lower()) if len(x) > 3} - _TEAM_WORDS_COMMON
    return bool(w(t) & w(team))


def _team_page_set_aside(path, team):
    """Move a page saved under the wrong team's name out of the way (kept, never deleted), so it is read again."""
    try:
        d = os.path.join(os.path.dirname(path) or ".", "_wrong_team_scrapes")
        os.makedirs(d, exist_ok=True)
        os.replace(path, os.path.join(d, f"{time.strftime('%Y%m%d_%H%M%S')} {os.path.basename(path)}"))
        print(f"  !! {os.path.basename(path)} was {_team_page_title(os.path.join(d, sorted(os.listdir(d))[-1])) or 'another team'}'s page, "
              f"not {team}'s -- moved to _wrong_team_scrapes, and read again", flush=True)
        return True
    except OSError as _oe:
        print(f"  !! {os.path.basename(path)} is not {team}'s page and couldn't be moved ({_oe}) -- not used", flush=True)
        return False


def find_backup_mhtml(opponent_name, schedules_dir):
    """Find a saved schedule snapshot for this opponent in schedules_dir, matched loosely by name -- either a
    genuine ".mhtml" export or this notebook's own live-scrape ".html" cache (see _save_scraped_html)."""
    for path in sorted(p for p in glob.glob(f"{schedules_dir}/*.mhtml") + glob.glob(f"{schedules_dir}/*.html")
                       if _this_season_file(p)):
        base = re.sub(r"(_schedule(?:_\d{4})?\.(mhtml|html)$|\s*-\s*Schedule(?:_\d{4})?\.(mhtml|html)$)", "", os.path.basename(path), flags=re.IGNORECASE)
        if base.lower() in opponent_name.lower():
            if not _team_page_ok(path, opponent_name):
                _team_page_set_aside(path, opponent_name)
                continue
            return path
    return None


# --- One shared FastScout Playwright session, reused by every scraping step below AND by the live-scrape
# fallbacks in the opponent-pbp/video cells further down -- instead of each opening and closing its own
# browser+thread. Confirmed by the user hitting a Windows greenlet "MemoryError" inside Playwright's own
# dispatch loop after many independent open/close cycles accumulated across repeated cell re-runs in one
# long-lived kernel: this notebook previously opened up to 5 separate sessions per full run (UWW schedule,
# scout PDFs, opponent schedules, plus the 2 pbp/video live-scrape fallbacks) -- now just 1, opened lazily on
# first use and left open/reused for the rest of this kernel session (call close_fastscout_session() to
# explicitly tear it down early if needed; otherwise a kernel restart cleans it up).
_fastscout_session = {"executor": None, "playwright": None, "browser": None, "page": None}


def run_in_fastscout_session(fn):
    """Run fn(page) against the single shared, lazily-opened FastScout session. All Playwright sync-API calls
    for a given browser/page must run on the SAME thread that created them (a brand-new thread has no
    asyncio event loop of its own, sidestepping Playwright's sync API refusing to start on a thread that
    already has one -- see the historical comment this replaced, preserved in git history), so this always
    dispatches through one persistent ThreadPoolExecutor(max_workers=1) worker thread -- created once and
    reused for every call -- rather than a fresh executor + browser + login per call. The Windows
    WindowsProactorEventLoopPolicy swap (needed because Jupyter/ipykernel forces WindowsSelectorEventLoopPolicy
    process-wide, which breaks Playwright's Node-driver asyncio subprocess) only needs to happen once, at
    first-use bootstrap, and is restored immediately after -- not on every call."""
    def _bootstrap():
        original_policy = asyncio.get_event_loop_policy() if sys.platform == "win32" else None
        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        # CONFIRMED BUG (fixed; run of 2026-10-22: the FastScout login timed out, and then EVERY later FastScout step --
        # rosters, the Synergy Editor export -- failed with "It looks like you are using Playwright Sync API inside the
        # asyncio loop"). A failed login left this worker thread's Playwright running (started, never stopped, and not
        # saved in _fastscout_session so nothing could stop it later); a running sync Playwright keeps an asyncio loop
        # on the thread, so the next sync_playwright().start() on the same thread refused to start. Now a failed
        # bootstrap closes what it opened before passing the error on, and the next step gets a clean retry.
        playwright = browser = None
        try:
            sync_playwright = _ensure_playwright_ready()
            playwright = sync_playwright().start()
            # CONFIRMED CHANGE (11/19): open the browser on a PROFILE THAT SURVIVES BETWEEN RUNS. Every run
            # used to get a brand-new throwaway profile, so Synergy saw an unrecognised device every time and
            # (since they turned on two-factor) emailed a security code every time -- a code no unattended run
            # can answer, which is what stopped the 11/18 Elmhurst export three days running. With a kept
            # profile, the "Remember My Login" token from one successful sign-in (see login_to_synergy, which
            # now ticks that box and can answer the code once) is still there on the next run. If the profile
            # can't be opened -- most often a second run already has it, Chromium locks it -- fall back to the
            # old throwaway browser so the run still happens, and say why the code will be asked for again.
            _prof = globals().get("FASTSCOUT_PROFILE_DIR") or os.path.join(INPUT_DIR, "_browser_profile")
            try:
                os.makedirs(_prof, exist_ok=True)
                browser = playwright.chromium.launch_persistent_context(_prof, headless=True)
                page = browser.pages[0] if browser.pages else browser.new_page()
            except Exception as _prof_err:
                print(f"    [session] the saved browser profile ({_prof}) could not be opened "
                      f"({type(_prof_err).__name__}: {_prof_err}) -- using a throwaway one for this run, so "
                      f"Synergy will ask for an emailed code again.", flush=True)
                browser = playwright.chromium.launch(headless=True)
                page = browser.new_page()
            _ensure_fastscout_login(page)
            _fastscout_session.update(playwright=playwright, browser=browser, page=page)
        except BaseException:
            for obj, closer in ((browser, "close"), (playwright, "stop")):
                if obj is not None:
                    try:
                        getattr(obj, closer)()
                    except Exception:
                        pass
            _fastscout_session.update(playwright=None, browser=None, page=None)
            raise
        finally:
            if sys.platform == "win32":
                asyncio.set_event_loop_policy(original_policy)

    def _discard_stale_session():
        for key, closer in (("browser", "close"), ("playwright", "stop")):
            obj = _fastscout_session.get(key)
            if obj is not None:
                try:
                    getattr(obj, closer)()
                except Exception:
                    pass
        _fastscout_session.update(playwright=None, browser=None, page=None)

    def _job():
        if _fastscout_session["page"] is None:
            _bootstrap()
        # A single automatic retry wasn't always enough -- confirmed by the user hitting the SAME
        # "Page.goto: Connection closed while reading from the driver" error again right after a first
        # reopen-and-retry (a flaky Windows-side Playwright driver subprocess can take more than one restart
        # to recover). Retry up to MAX_DEAD_SESSION_RETRIES times, with a short pause before each fresh
        # bootstrap to let the OS fully release the previous browser/driver process first, instead of giving
        # up (or leaving the shared session permanently broken) after only one attempt.
        MAX_DEAD_SESSION_RETRIES = 2
        for attempt in range(MAX_DEAD_SESSION_RETRIES + 1):
            try:
                return fn(_fastscout_session["page"])
            except Exception as e:
                # The shared browser/driver can die BETWEEN calls (a crash, a timeout, or a Windows-side
                # Playwright driver subprocess issue) even though it was fine at bootstrap. There was
                # previously no liveness check at all, so once the underlying browser died, EVERY subsequent
                # call in this kernel session would keep failing the same way. Treat any exception
                # mentioning a dead connection/driver/target as that signal: discard the stale session and
                # retry against a freshly-bootstrapped one.
                msg = str(e).lower()
                is_dead_session = any(s in msg for s in ("connection closed", "target closed", "browser has been closed", "driver"))
                if is_dead_session and attempt < MAX_DEAD_SESSION_RETRIES:
                    print(f"    [session] Detected a dead FastScout browser session (attempt {attempt + 1}/{MAX_DEAD_SESSION_RETRIES}) -- reopening and retrying.")
                    _discard_stale_session()
                    time.sleep(2)
                    _bootstrap()
                    continue
                raise

    if _fastscout_session["executor"] is None:
        _fastscout_session["executor"] = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    return _fastscout_session["executor"].submit(_job).result()


def close_fastscout_session():
    """Explicitly tear down the shared session (browser + driver + worker thread) to reclaim resources
    without a full kernel restart. Not required between runs -- the session is left open and reused by
    default."""
    def _job():
        if _fastscout_session["browser"] is not None:
            _fastscout_session["browser"].close()
        if _fastscout_session["playwright"] is not None:
            _fastscout_session["playwright"].stop()
        _fastscout_session.update(playwright=None, browser=None, page=None)

    executor = _fastscout_session["executor"]
    if executor is not None:
        executor.submit(_job).result()
        executor.shutdown(wait=False)
        _fastscout_session["executor"] = None


# 1) UW-Whitewater's own schedule: try scraping it LIVE from FastScout first (via the "myTeam" alias, which
#    resolves to whichever team the logged-in account belongs to -- no need to know UWW's own team id), the
#    same live-scrape-with-MHTML-backup pattern already used for every opponent below. Falls back to the
#    local MHTML snapshot if no credentials are set or the live scrape fails for any reason.
uww_mhtml_path = next((p for p in schedule_mhtml_paths if "whitewater" in os.path.basename(p).lower()
                       and _this_season_file(p)), None)

# CONFIRMED BUG (fixed here): FASTSCOUT_DOCS_SEASON was hardcoded to "25" (the 2025-26 season) in every
# live-scrape URL used to auto-download a missing scout report -- meaning the "Documents" page those
# URLs point to is ALWAYS the current season's, regardless of which season this run is actually
# processing. This is the real root cause behind two connected, real symptoms: before the game_date fix
# elsewhere in this cell, a WRONG (2025) game_date happened to coincidentally match SOMETHING on that
# same (2025) Documents page, so a scout report was downloaded and saved -- just the WRONG opponent's
# CURRENT-season report, mislabeled under the archived game's filename. After that fix, the CORRECT
# (2024) game_date can no longer match anything on a Documents page that only ever shows 2025-26, so
# nothing gets saved at all -- an honest failure instead of a silent wrong one, but still a failure.
# If a local schedule snapshot already exists for UWW, its own season (read the same way as everywhere
# else in this notebook -- see extract_season_start_year) is a far better guess than the hardcoded
# default, since it directly reflects the season this run is actually processing.
#
# IMPORTANT CAVEAT: this makes the live-scrape URL point at the RIGHT season, but it does NOT guarantee
# FastScout's live site actually serves a Documents listing for an archived past season at all -- that's
# a question about the external service's own data retention, which this notebook has no way to verify.
# If auto-download still finds nothing after this fix, the reliable path for a historical/archived
# season is to provide the scout report file directly in INPUT_DIR rather than rely on auto-download.
if uww_mhtml_path is not None:
    try:
        _fss_html = load_html_snapshot(uww_mhtml_path)
        _fss_year = extract_season_start_year(BeautifulSoup(_fss_html, "lxml"), fallback=None)
        if _fss_year is not None:
            FASTSCOUT_DOCS_SEASON = str(_fss_year)[-2:]
            print(f"Detected season {_fss_year} from UWW's local schedule snapshot -- using "
                  f"FASTSCOUT_DOCS_SEASON={FASTSCOUT_DOCS_SEASON!r} for any live-scrape URLs below "
                  f"(was hardcoded to '25').")
    except Exception as _fss_e:
        print(f"Could not read UWW's local schedule file to auto-detect FASTSCOUT_DOCS_SEASON "
              f"({type(_fss_e).__name__}: {_fss_e}) -- leaving it at the hardcoded default "
              f"({FASTSCOUT_DOCS_SEASON!r}).")
uww_html = None
if fastscout_username and fastscout_password:
    # Skip the live scrape entirely when a local schedule file already exists for UWW itself -- same
    # skip-check applied to every opponent below (see _run_fastscout_scrape_session's find_backup_mhtml
    # check), just using uww_mhtml_path (already resolved above via the same "whitewater" filename match)
    # instead of re-deriving it. Confirmed by the user: once a schedule has been captured once, there's no
    # need to pay for a fresh (slow, resource-heavy) live scrape on every subsequent run.
    if uww_mhtml_path is not None and _schedule_fresh(uww_mhtml_path):
        print(f"Skipping live scrape for UW-Whitewater's own schedule -- a local schedule file already exists: {os.path.basename(uww_mhtml_path)}")
    else:
        try:
            _uww_save_path = os.path.join(schedules_dir, "UW-Whitewater - Schedule.html")
            uww_html = run_in_fastscout_session(lambda page: scrape_uww_live_schedule(page, save_path=_uww_save_path))
            print("Scraped UW-Whitewater's own schedule live from FastScout (teams/myTeam/games).")
        except Exception as e:
            print(f"Could not scrape UWW's own live schedule, falling back to local MHTML: {type(e).__name__}: {e}")

if uww_html is None and uww_mhtml_path is None:
    raise FileNotFoundError(
        f"No UW-Whitewater schedule MHTML found in {schedules_dir}, and live scraping was unavailable or failed."
    )

# 1b) Before building UWW's (scouted-games-only) schedule, proactively download any MISSING scouting-report
#     PDF straight from each opponent's own FastScout "documents" page, using the same authenticated session
#     -- rather than requiring these to be manually collected ahead of time. This has to run on the RAW
#     (unfiltered) schedule, since the whole point is to discover games that don't have a scout PDF locally
#     YET; build_team_schedule_from_html's own scouted-games filter can't include a game until AFTER this
#     step has filled in its missing report.
def parse_raw_schedule_rows(html):
    """Parse a team's own FastScout schedule page HTML into (date, parsed_date, opponent, location,
    opponent_url) rows, with NO scouted-games filtering applied -- unlike build_team_schedule_from_html,
    which only returns games that ALREADY have a matching scout PDF. Used solely to discover which games are
    missing a report so one can be downloaded before that filter runs for real."""
    page_soup = BeautifulSoup(html, "lxml")
    page_tables = page_soup.find_all("table")
    sched_raw = pd.read_html(StringIO(str(page_tables[0])))[0]

    # CONFIRMED BUG (fixed here): parsed_date below used to call parse_schedule_date(r["Date"]) with no
    # season_start_year override, silently falling back to _DEFAULT_SEASON_START_YEAR (2025) regardless
    # of which season this HTML actually is. build_team_schedule_from_html() already reads this page's
    # real season correctly (see extract_season_start_year()), but THIS function runs earlier -- it's
    # what discovers which games need a scout report downloaded in the first place -- and never got the
    # same fix applied. Confirmed as the root cause of a real, reported case: a 2024-25 game on 11/12/24
    # got its auto-downloaded scout report saved as "11_12_25 ..._scout.html" -- a full year off -- because
    # the date used to NAME that file came from this function's un-overridden parsed_date. Fixed the same
    # way as build_team_schedule_from_html: read this page's own season directly, from the same page_soup
    # already built two lines up.
    _season_start_year = extract_season_start_year(page_soup, fallback=_DEFAULT_SEASON_START_YEAR)

    row_els = [r for r in page_tables[0].find_all("tr") if r.find_all("td")]
    opponent_urls = []
    for row_el in row_els:
        hrefs = [a["href"] for a in row_el.find_all("a", href=True)]
        fastscout_team_links = [h for h in hrefs if "/teams/" in h and "identity.hudl.com" not in h]
        opponent_links = [h for h in fastscout_team_links if "/games/" not in h]
        opponent_urls.append(_resolve_team_link(opponent_links[0]) if opponent_links else None)
    sched_raw["opponent_url"] = opponent_urls

    rows = []
    for _, r in sched_raw.iterrows():
        opponent, _ = split_opponent(r["Opponent"])
        rows.append({
            "date": r["Date"],
            "parsed_date": parse_schedule_date(r["Date"], _season_start_year),
            "opponent": opponent,
            "location": r["Location"],
            "opponent_url": r["opponent_url"],
        })
    return pd.DataFrame(rows)


def _scout_pdf_already_exists(opponent, scout_files):
    opponent_key = opponent.split()[0].lower()
    return any(opponent_key in os.path.basename(p).lower() for p in scout_files)


def _find_matching_scout_document_row(docs_soup, game_date, team=None):
    """Within an opponent's FastScout '/documents' page HTML, find the <tr> whose 'Game Date' column matches
    game_date (comparing month/day only, since the visible text format varies). Returns (row_element,
    row_index_within_body_rows) on a match, or (None, seen_dates) with whatever date text WAS found, so a
    non-match can still be explained rather than just failing silently."""
    docs_table = docs_soup.find("table")
    if docs_table is None:
        raise RuntimeError("No <table> found on the documents page.")

    headers = [th.get_text(strip=True) for th in docs_table.find_all("th")]
    try:
        date_col_idx = next(i for i, h in enumerate(headers) if "game date" in h.lower())
    except StopIteration:
        raise RuntimeError(f"No 'Game Date' column found in the documents table headers: {headers}")

    body_rows = [r for r in docs_table.find_all("tr") if r.find_all("td")]
    seen_dates = []
    # (12/29) the library lists every team's reports: with `team`, a row that names it is used before one matched by date only
    if team:
        _tw = {x for x in re.split(r"[^a-z0-9]+", str(team).lower()) if len(x) > 3} - _TEAM_WORDS_COMMON
        _named = [r for r in body_rows if _tw & set(re.split(r"[^a-z0-9]+", r.get_text(" ", strip=True).lower()))]
        body_rows = _named + [r for r in body_rows if not any(r is x for x in _named)]
    for row_idx, row_el in enumerate(body_rows):
        cells = row_el.find_all("td")
        if date_col_idx >= len(cells):
            continue
        cell_text = cells[date_col_idx].get_text(strip=True)
        seen_dates.append(cell_text)
        for fmt in ("%m/%d/%Y", "%m/%d/%y", "%b %d, %Y", "%B %d, %Y", "%a, %b %d, %Y", "%a, %b %d"):
            try:
                parsed = datetime.strptime(cell_text, fmt)
            except ValueError:
                continue
            # CONFIRMED BUG (fixed; Ripon's 11/14/26 brief got St. Thomas's report from 11/14/25 -- same month/day): a
            # date that carries a year must match the year too.
            if parsed.month == game_date.month and parsed.day == game_date.day and (
                    "%Y" not in fmt and "%y" not in fmt or parsed.year == game_date.year):
                return row_el, row_idx
    return None, seen_dates


# CONFIRMED CHANGE (requested: "check on the 'Last Modified' field because I believe the Carroll scouting report has been
# updated but we aren't bringing it in because we already had one"). The documents page's "Last Modified" value for each
# report is remembered in <schedules>/_scout_last_modified.json; the upcoming game's report is downloaded again when
# FastScout shows a different Last Modified than the one saved with it (the old copy is kept as "<name>.<time>.bak").
def _scout_lm_path():
    return os.path.join(schedules_dir, "_scout_last_modified.json")


def _scout_lm_read():
    import json
    try:
        with open(_scout_lm_path(), encoding="utf-8") as fh:
            return json.load(fh) or {}
    except Exception:
        return {}


def _scout_lm_write(fname, lm):
    import json
    if not lm:
        return
    d = _scout_lm_read()
    d[fname] = lm
    try:
        with open(_scout_lm_path(), "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1)
    except Exception as e:
        print(f"    (Last Modified not remembered for {fname}: {type(e).__name__}: {e})")


def _scout_row_last_modified(docs_soup, row_el):
    """The matched row's 'Last Modified' text on the documents page (None if the page has no such column)."""
    t = docs_soup.find("table")
    if t is None or row_el is None:
        return None
    headers = [th.get_text(" ", strip=True).lower() for th in t.find_all("th")]
    idx = next((i for i, h in enumerate(headers) if "modified" in h or "updated" in h), None)
    cells = row_el.find_all("td")
    if idx is None or idx >= len(cells):
        return None
    return cells[idx].get_text(" ", strip=True) or None


def _download_matching_scout_pdf(page, docs_url, opponent, game_date, location, timeout_ms=30000,
                                 refresh_if_modified=False):
    # docs_url's "/documents?..." deep link doesn't render directly via page.goto() (see _click_tab_by_text)
    # -- land on the opponent's own base team page first, then click through to their documents/scouts tab.
    opponent_base_url = docs_url.split("/documents")[0]
    try:
        _goto_with_auth_retry(page, opponent_base_url, "text=SCHEDULE", timeout_ms)
    except Exception as e:
        raise RuntimeError(
            f"Could not load {opponent}'s team page ({opponent_base_url}) (actual url={page.url}, "
            f"title={page.title()!r}): {type(e).__name__}: {e}"
        ) from e

    # Confirmed from saved snapshots: an opponent's tab pointing at this "/documents?..." URL is labeled
    # "SCOUTS" (MY OWN team's equivalent is "SELF SCOUTS") -- but the app ALSO has a global top-nav link
    # also labeled "SCOUTS" (pointing at a different library page), so a plain text match risks clicking the
    # wrong one. Click by href instead of by text to avoid that ambiguity -- but confirmed by an actual run
    # that an EXACT match against the absolute docs_url silently never matched (it landed on the global
    # "/library/opponents" page instead, meaning it fell through to the text-based fallback below and hit
    # the wrong "SCOUTS" link): a live SPA render authors this anchor's href ATTRIBUTE as a relative path
    # (e.g. "/teams/<id>/documents?..."), and browsers don't rewrite the raw attribute value to absolute --
    # only the resolved ".href" PROPERTY -- so an exact match against our absolute docs_url can never hit it.
    # Match on a *suffix* instead, which works whether this specific anchor's href happens to be authored as
    # relative or absolute.
    docs_path = docs_url.replace(FASTSCOUT_ORIGIN, "")
    try:
        page.locator(f'a[href$="{docs_path}"]').first.click(timeout=5000)
        clicked = True
    except Exception:
        clicked = False

    if not clicked:
        for label in ("SCOUTS", "SELF SCOUTS", "DOCUMENTS", "SCOUTING REPORTS"):
            try:
                _click_tab_by_text(page, label, timeout_ms=5000)
                break
            except Exception:
                continue
        else:
            try:
                visible_text = page.locator("body").inner_text(timeout=2000)[:800]
            except Exception:
                visible_text = "<could not read body text>"
            raise RuntimeError(
                f"Could not find a Documents/Scouts tab on {opponent}'s page (url={page.url}, "
                f"title={page.title()!r}) -- visible body text (first 800 chars): {visible_text!r}"
            )

    try:
        page.wait_for_selector("table", timeout=timeout_ms)
    except Exception as e:
        raise RuntimeError(
            f"No <table> appeared after clicking a Documents/Scouts tab for {opponent} (url={page.url}, "
            f"title={page.title()!r}): {type(e).__name__}: {e} -- this may mean no scouting reports exist "
            f"for {opponent} under league={FASTSCOUT_DOCS_LEAGUE!r} season={FASTSCOUT_DOCS_SEASON!r}."
        ) from e

    docs_soup = BeautifulSoup(page.content(), "lxml")
    try:
        matched_row_el, row_idx_or_seen_dates = _find_matching_scout_document_row(docs_soup, game_date, opponent)
    except Exception as e:
        # Surface the ACTUAL url/title Playwright ended up on, not just docs_url we asked for -- a table
        # with the wrong headers (e.g. a stats/efficiency panel instead of a documents list) usually means
        # the SPA redirected/rendered a different view than the one we navigated to, and the requested vs.
        # actual url diverging is the key signal for that.
        raise RuntimeError(
            f"Could not find a 'Game Date' column on {docs_url} (actual url={page.url}, title={page.title()!r}): "
            f"{type(e).__name__}: {e}"
        ) from e
    if matched_row_el is None:
        raise RuntimeError(
            f"No row matched game date {game_date.strftime('%b %d')} on {docs_url} -- 'Game Date' values "
            f"seen on the page: {row_idx_or_seen_dates}"
        )
    matched_row_idx = row_idx_or_seen_dates

    # Confirmed by the user: no PDF is needed at all -- auto-downloaded reports are saved as the live report
    # page's own rendered HTML instead (see below), so this filename ends in "_scout.html", not "_scout.pdf".
    matchup = f"{opponent} @ UW-Whitewater" if str(location).strip().lower() == "home" else f"UW-Whitewater @ {opponent}"
    filename = f"{game_date.month}_{game_date.day}_{game_date.strftime('%y')} {matchup}_scout.html"
    dest_path = os.path.join(schedules_dir, filename)

    # games_needing_scout_pdf was already filtered against scout_pdf_files (which now globs both "*_scout.pdf"
    # and "*_scout.html") up front, but that check is a fuzzy match on the OPPONENT'S first name-word against
    # ANY existing report filename -- it can't know the EXACT filename this specific game would produce until
    # game_date/matchup are resolved (both only available here, mid-function). Re-check the precise dest_path
    # too, as a second, exact line of defense, before doing any browser work at all.
    _lm = _scout_row_last_modified(docs_soup, matched_row_el)
    globals()["_scout_last_mod_seen"] = _lm
    _bak = None
    if os.path.exists(dest_path):
        _rec = _scout_lm_read().get(filename)
        _newer = False
        _lmt = pd.to_datetime(_lm, errors="coerce") if _lm else pd.NaT
        _fday = pd.Timestamp(os.path.getmtime(dest_path), unit="s").normalize()
        _age_h = (time.time() - os.path.getmtime(dest_path)) / 3600
        if refresh_if_modified and _lm and _lm != _rec:
            if _rec is not None:
                _newer = True                       # FastScout shows a different Last Modified than the saved copy's
            else:
                # first time it's seen: download again only if FastScout's Last Modified is on/after the saved file's day
                _newer = bool(pd.notna(_lmt) and _lmt.normalize() >= _fday)
        elif (refresh_if_modified and pd.notna(_lmt) and _lmt.normalize() >= _fday
              and _age_h >= float(globals().get("SCOUT_REFRESH_HOURS", 6))):
            # Last Modified is only a DATE: edited on (or after) the day the copy was saved, so a later edit that same
            # day can't be seen -- download again once the copy is SCOUT_REFRESH_HOURS old (it then carries a later day)
            _newer = True
        if not _newer:
            if _lm and _rec is None:
                _scout_lm_write(filename, _lm)
            print(f"  [{opponent}] scout report already exists in {schedules_dir} -- skipping download: {filename}"
                  + (f" (FastScout Last Modified: {_lm})" if _lm else ""))
            return dest_path
        _bak = f"{dest_path}.{pd.Timestamp.now():%Y%m%d_%H%M}.bak"
        os.replace(dest_path, _bak)
        print(f"  [{opponent}] FastScout's report was updated (Last Modified {_lm}; saved copy: {_rec or 'unknown'}) -- "
              f"downloading it again (old copy kept as {os.path.basename(_bak)})")

    # Prefer a direct <a href="...pdf"> link in the matched row -- fetch it with the browser context's own
    # authenticated cookies (page.context.request) rather than clicking through the UI.
    pdf_hrefs = [a["href"] for a in matched_row_el.find_all("a", href=True) if ".pdf" in a["href"].lower()]
    if pdf_hrefs:
        response = page.context.request.get(pdf_hrefs[0])
        if not response.ok:
            raise RuntimeError(f"GET {pdf_hrefs[0]} returned HTTP {response.status}")
        with open(dest_path, "wb") as f:
            f.write(response.body())
        _scout_lm_write(filename, _lm)
        return dest_path

    # No download button here after all (confirmed by the user) -- the team-name cell's edit icon carries
    # the report's numeric id directly, e.g. id="pencil-729471" -> https://fastscout.fastmodelsports.com/
    # report/729471. Extracting it from the already-parsed row avoids any ambiguous click target entirely.
    pencil_icon = matched_row_el.find(id=re.compile(r"^pencil-\d+$"))
    if pencil_icon is None:
        raise RuntimeError(
            f"Could not find a report id (an element with id='pencil-<id>') in the matched row for "
            f"{opponent} (url={page.url})."
        )
    report_id = pencil_icon["id"].split("-", 1)[1]
    # Confirmed the boxscore widget still stays empty no matter how long we wait, scroll it into view, or add
    # the SAME "?league=...&season=..." query params every other FastScout URL in this notebook carries --
    # none of that fixed it when reaching the report via a fresh page.goto() (a hard full-page load). That
    # matches the EXACT pattern _click_tab_by_text already documented for other sub-routes in this app: a
    # hard page load doesn't carry over whatever client-side app/router state a normal in-app navigation
    # would leave in place, and this SPA only fully renders some views when reached via an actual in-app
    # click. report_url is kept only for the direct-PDF-response check right below (a raw HTTP fetch, not a
    # page navigation, so it's unaffected either way) -- the actual navigation into the report happens further
    # down by CLICKING the pencil icon in the still-live documents-list page instead of goto()'ing this URL.
    report_url = f"{FASTSCOUT_ORIGIN}/report/{report_id}?league={FASTSCOUT_DOCS_LEAGUE}&season={FASTSCOUT_DOCS_SEASON}"

    response = page.context.request.get(report_url)
    if not response.ok:
        raise RuntimeError(f"GET {report_url} returned HTTP {response.status}")
    content_type = response.headers.get("content-type", "")
    if "pdf" in content_type.lower():
        with open(dest_path, "wb") as f:
            f.write(response.body())
        return dest_path

    # Not a direct PDF response -- the report renders as an HTML page instead, with the SAME information a
    # manually-exported PDF would have. Rather than writing a parallel HTML-parsing path, render the
    # currently-loaded page straight to a real PDF file via headless Chromium's native print engine
    # (page.pdf() always uses "print" media -- and the report's own CSS already has "hidden-print" classes
    # on UI chrome like the edit icon, so this should closely match what a real "Print"/"Export" action
    # would produce). The saved file then flows through the EXACT SAME PDF-parsing pipeline
    # (read_boxscore_table, extract_pdf_season_stats, etc.) as any manually-provided scout PDF.
    try:
        # CLICK into the report from the live documents-list page (still open in `page` from the matching
        # step above) instead of page.goto()'ing report_url -- see the comment where report_url is built for
        # why a hard full-page load leaves the boxscore widget permanently empty. This is an in-app
        # client-side navigation, exactly like a real user opening the report would trigger.
        #
        # Confirmed from a saved snapshot's own markup: the pencil <i> icon itself has NO click handler --
        # its ancestor <tr class="... scout-row cursor-pointer ..."> is the real click target (the whole row
        # is clickable; "cursor-pointer" on the row, not the icon, is the tell). A prior attempt clicked the
        # icon directly (even with force=True) and it silently did nothing -- no exception, but page.url
        # never changed, so the code went on to save the STILL-open documents-list page as the "report" HTML
        # (confirmed by the user opening the saved file and finding the reports LIST, not an actual report).
        # Click the containing row instead, and explicitly VERIFY the navigation actually happened afterward
        # -- silently saving the wrong page if it doesn't is exactly the bug just described, so this must
        # raise loudly rather than let that repeat.
        row_locator = page.locator(f"tr:has(#pencil-{report_id})").first
        try:
            row_locator.scroll_into_view_if_needed(timeout=5000)
        except Exception:
            pass
        row_locator.click(timeout=timeout_ms)
        try:
            page.wait_for_url(re.compile(r"/report/\d+"), timeout=timeout_ms)
        except Exception:
            pass
        try:
            page.wait_for_load_state("networkidle", timeout=5000)
        except Exception:
            pass
        if "/report/" not in page.url:
            raise RuntimeError(
                f"Clicking the documents-list row for report {report_id} did not navigate into the report "
                f"(still at url={page.url}, title={page.title()!r}) -- refusing to save this page, since it "
                f"would silently be the wrong content (the documents list itself, not the report)."
            )

        # Confirmed by the user: no PDF is needed at all -- every attempt at reproducing a clean PDF via
        # Chromium's print pipeline (headless page.pdf() under default/print media, forcing window.print(),
        # manual CSS/JS hacks under screen media, clicking the real "#print" icon in a headed browser) failed
        # in a different way each time (blank body, leftover chrome frame, broken layout, or a blocking native
        # OS dialog Playwright can't dismiss). Save the live report's own rendered HTML directly instead --
        # parse_scout_html_elements() (Cell 8) reconstructs the same element schema straight from this DOM,
        # which is actually MORE reliable than pdfplumber's text-clustering heuristics on a printed PDF.
        #
        # The season boxscore ("Tile boxscore") specifically is populated by an async API call after the
        # initial page shell loads -- confirmed empty in a "Save Page As" MHTML snapshot for exactly that
        # reason. Wait for its actual text content to appear (there's no <table> tag anywhere in this app at
        # all, so the earlier "wait_for_selector('table')" calls above never actually caught anything real)
        # before saving.
        # Confirmed by a real live download: waiting (even 30s) without ever SCROLLING to the boxscore's
        # page did NOT populate it -- it stayed completely empty. This report renders across 5 separate
        # print-style "pages" (react-grid-layout items), with the boxscore on the LAST one -- a very common
        # pattern for this kind of layout is to lazy-load/virtualize off-screen pages and only fetch a
        # widget's data once it's actually scrolled into view (e.g. via IntersectionObserver). Explicitly
        # scroll the boxscore tile into view first to trigger that, before waiting for its content.
        try:
            page.locator(".Tile.boxscore").scroll_into_view_if_needed(timeout=5000)
        except Exception:
            pass

        # Confirmed fixed once (a real downloaded report showed real boxscore content) but NOT reliable --
        # a later 6-opponent run had this populate for only 1 of 6. Root cause: waiting for ".fa-spin" to
        # clear (below) is an ABSENCE-of-loading inference, not a positive content check -- if the scroll
        # above fires before whatever actually triggers the boxscore's async fetch (a race condition, since
        # this is a one-shot scroll immediately followed by polling), there's simply no spinner to see in the
        # first place, so that loop finds 0 spinners on its very FIRST check and declares victory even though
        # the boxscore table is still completely empty -- confirmed exactly by that run (5 of 6 opponents
        # saved with an empty boxscore, no exception, no spinner ever observed). Wait for an ACTUAL populated
        # row in the boxscore table itself instead, retrying the scroll a few times in case an earlier
        # attempt didn't land while the fetch was still in flight.
        boxscore_loaded = False
        for _scroll_attempt in range(5):
            try:
                page.wait_for_selector(".Tile.boxscore table tbody tr", timeout=6000)
                boxscore_loaded = True
                break
            except Exception:
                try:
                    page.locator(".Tile.boxscore").scroll_into_view_if_needed(timeout=5000)
                except Exception:
                    pass
        if not boxscore_loaded:
            print(f"    [{opponent}] boxscore table never populated after retrying the scroll {5} times -- saving anyway (season-stat cells relying on it will be incomplete).")

        # The 4 playerStatTable tiles (Top Rebounders/Scorers/3PT/FT Shooters) each load via their OWN
        # independent async call too -- confirmed one ("Top Rebounders") was still showing its loading
        # spinner (a "<i class=\"fa fa-refresh fa-spin\">" icon, with an empty <tbody>) even after the
        # boxscore had already finished. Poll for ANY ".fa-spin" element left anywhere on the page as a
        # secondary check covering all of them at once (this absence-of-loading signal is fine here since the
        # boxscore's OWN readiness is now verified by positive content above, not inferred from this alone).
        for _attempt in range(10):
            _spinner_count = page.evaluate("document.querySelectorAll('.fa-spin').length")
            if _spinner_count == 0:
                break
            page.wait_for_timeout(3000)
        else:
            print(f"    [{opponent}] {_spinner_count} loading spinner(s) still visible after 30s -- saving anyway (some stat tiles may be incomplete).")

        # CONFIRMED BUG (fixed 12/29, see scout_page_team in 01): never save another team's report under this team's name
        _html = page.content()
        _got = scout_page_team(_html)
        if not scout_team_matches(_got, opponent):
            if _bak and os.path.exists(_bak) and not os.path.exists(dest_path):
                os.replace(_bak, dest_path)
            raise RuntimeError(f"the report dated {game_date:%b %d, %Y} is {_got}'s, not {opponent}'s -- not saved")
        with open(dest_path, "w", encoding="utf-8") as f:
            f.write(_html)
        _scout_lm_write(filename, _lm)
    except Exception as e:
        raise RuntimeError(
            f"GET {report_url} was not a PDF (content-type={content_type!r}), and saving its rendered HTML "
            f"also failed (url={page.url}, title={page.title()!r}): {type(e).__name__}: {e}"
        ) from e
    return dest_path


raw_uww_games = parse_raw_schedule_rows(uww_html if uww_html is not None else load_html_snapshot(uww_mhtml_path))

# Only games already played (parsed_date < reference_date) need a report for retrospective scouting, PLUS
# the single NEXT upcoming game (closest parsed_date >= reference_date) for pre-game prep -- not every game
# still remaining on the schedule after that. Mirrors the same "Upcoming" selection build_team_schedule_from_html
# uses for the primary team, computed independently here since this runs on the unfiltered raw schedule.
valid_dates = raw_uww_games.loc[raw_uww_games["parsed_date"].notna(), "parsed_date"]
upcoming_dates = valid_dates[valid_dates >= reference_date]
next_upcoming_date = upcoming_dates.min() if not upcoming_dates.empty else None


def _is_past_or_next_upcoming(d):
    if d is None:
        return False
    if d < reference_date:
        return True
    return next_upcoming_date is not None and d == next_upcoming_date


in_scope_mask = raw_uww_games["parsed_date"].apply(_is_past_or_next_upcoming)
n_future_excluded = (raw_uww_games["parsed_date"].notna() & ~in_scope_mask & (raw_uww_games["parsed_date"] >= reference_date)).sum()
if n_future_excluded:
    print(f"Excluding {n_future_excluded} game(s) scheduled beyond the next upcoming game -- not downloading those reports yet.")

# before_scout="yes" means "run as if the upcoming opponent's report doesn't exist". find_scout_files()
# already filters that report out of scout_pdf_files -- but that alone would make the upcoming game look
# MISSING to the check below and trigger a fresh download of the very report being ignored (re-creating it
# on disk, where the next re-glob would pick it back up). Drop the upcoming game from the download scope too.
if _before_scout_enabled and next_upcoming_date is not None:
    in_scope_mask = in_scope_mask & (raw_uww_games["parsed_date"] != next_upcoming_date)
    print(f"[before_scout=yes] Not downloading a scouting report for the upcoming "
          f"{next_upcoming_date:%m/%d/%y} game.")

# CONFIRMED BUG (fixed; the brief showed "S" / "L" for Ripon players' notes: the 11/14 report was downloaded on 11/9 while
# the staff was still typing it, and the Last Modified check only ran for an EXTRA_GAMES game). CONFIRMED CHANGE (requested:
# 'There is also a "Last Modified Date" on the scouting report that you could use'): the UPCOMING game's saved report is
# checked against FastScout's documents page every run and downloaded again when its Last Modified changed -- or, since
# Last Modified is only a date, when it's the same day as (or later than) the saved copy and that copy is
# SCOUT_REFRESH_HOURS (6) old, so edits made later the same day are picked up too (see _download_matching_scout_pdf).
if next_upcoming_date is not None and not _before_scout_enabled and fastscout_username and fastscout_password:
    _stem = f"{next_upcoming_date.month}_{next_upcoming_date.day}_{next_upcoming_date.strftime('%y')} "
    _have_up = [x for x in scout_pdf_files if os.path.basename(x).startswith(_stem) and x.lower().endswith("_scout.html")]
    _up = raw_uww_games[raw_uww_games["parsed_date"] == next_upcoming_date]
    if _have_up and len(_up) and pd.notna(_up.iloc[0].get("opponent_url")):
        _ur = _up.iloc[0]
        _docs = (f"{str(_ur['opponent_url']).split('?')[0].rstrip('/')}/documents?league={FASTSCOUT_DOCS_LEAGUE}"
                 f"&season={FASTSCOUT_DOCS_SEASON}")
        try:
            run_in_fastscout_session(lambda page: _download_matching_scout_pdf(
                page, _docs, _ur["opponent"], next_upcoming_date, _ur.get("location"), refresh_if_modified=True))
        except Exception as _re:
            print(f"  (upcoming game's report: couldn't check FastScout's Last Modified -- {type(_re).__name__}: "
                  f"{str(_re)[:160]})", flush=True)


def _scout_on_file(opponent, d):
    """CONFIRMED BUG (fixed 12/29): any report on this opponent counted as "already have it", so the next game's own report was
    never downloaded when an older one was on file (a second meeting in the season, or a wrong one). The NEXT game needs the
    report for its own date; a past game is as before."""
    if next_upcoming_date is not None and d is not None and pd.notna(d) and d == next_upcoming_date:
        return _scout_pdf_already_exists(opponent, [p for p in scout_pdf_files
                                                    if (scout_file_game_date(p) or datetime(1900, 1, 1)).date() == d.date()])
    return _scout_pdf_already_exists(opponent, scout_pdf_files)


games_needing_scout_pdf = raw_uww_games[
    raw_uww_games["opponent_url"].notna()
    & raw_uww_games["parsed_date"].notna()
    & in_scope_mask
    & ~pd.Series([_scout_on_file(o, d) for o, d in zip(raw_uww_games["opponent"], raw_uww_games["parsed_date"])],
                 index=raw_uww_games.index, dtype=bool)
]

if not fastscout_username or not fastscout_password:
    if not games_needing_scout_pdf.empty:
        print(
            f"\n{len(games_needing_scout_pdf)} game(s) are missing a local '*_scout.pdf' report and could be "
            "downloaded automatically from FastScout, but no FASTSCOUT_USERNAME/FASTSCOUT_PASSWORD were "
            "found -- skipping."
        )
elif raw_uww_games.empty:
    print("\nNo games were found in UWW's raw schedule at all (live scrape or MHTML) -- nothing to download.")
elif games_needing_scout_pdf.empty:
    n_missing_url = raw_uww_games["opponent_url"].isna().sum()
    n_missing_date = raw_uww_games["parsed_date"].isna().sum()
    print(
        f"\nEvery game already has a local scouting-report PDF, or is missing required data -- nothing to "
        f"download from FastScout. ({len(raw_uww_games)} raw game(s) found; {n_missing_url} missing "
        f"opponent_url, {n_missing_date} missing a parseable date.)"
    )
else:
    print(f"\nDownloading {len(games_needing_scout_pdf)} missing scouting-report PDF(s) from FastScout:")

    def _download_scout_pdfs(login_page):
        downloaded = {}
        for _, game_row in games_needing_scout_pdf.iterrows():
            opponent, opponent_url = game_row["opponent"], game_row["opponent_url"]
            game_date, location = game_row["parsed_date"], game_row["location"]
            # opponent_url already carries its own "?league=...&season=..." query string (e.g.
            # ".../teams/<id>?league=NCAAB-III&season=25"), so naively appending
            # "/documents?league=...&season=..." after it lands "/documents" INSIDE that first
            # query string instead of as a real path segment, producing a malformed URL. Strip
            # any existing query string before appending the documents path.
            opponent_base_url = opponent_url.split("?")[0].rstrip("/")
            docs_url = f"{opponent_base_url}/documents?league={FASTSCOUT_DOCS_LEAGUE}&season={FASTSCOUT_DOCS_SEASON}"
            try:
                saved_path = _download_matching_scout_pdf(login_page, docs_url, opponent, game_date, location)
                downloaded[opponent] = saved_path
                print(f"  [{opponent}] saved {os.path.basename(saved_path)}")
            except Exception as doc_error:
                print(f"  [{opponent}] could not download scouting report: {type(doc_error).__name__}: {doc_error}")
        return downloaded

    try:
        run_in_fastscout_session(_download_scout_pdfs)
    except Exception as download_session_error:
        print(
            "  Could not start an authenticated FastScout session for PDF downloads: "
            f"{type(download_session_error).__name__}: {download_session_error}"
        )
        traceback.print_exc()

    # Re-glob so build_team_schedule_from_html's scouted-games filter (right below) picks up whatever PDF(s)
    # were just downloaded.
    # Confirmed by the user: no PDF is needed at all -- scouting reports auto-downloaded from FastScout are now
# saved as "*_scout.html" (the live report page's own rendered DOM) instead of trying to reproduce a PDF via
# Chromium's print pipeline, which never worked reliably across headless/headed and every print-media
# variation tried. Manually-uploaded reports stay as "*_scout.pdf" (from before this change) -- glob both so
# either format counts as "this opponent already has a report".
# Routed through find_scout_files() (Configuration cell) so the `before_scout` switch is honoured here:
# with before_scout="yes" the upcoming game's own report is left out of this list entirely, which in turn
# keeps it out of scouted_opponents_for() / _scout_pdf_already_exists() below.
scout_pdf_files = find_scout_files(volume_dir)

if uww_html is not None:
    uww_team_schedule, soup, tables = build_team_schedule_from_html(uww_html, source_label="scraped live (myTeam)")
else:
    uww_team_schedule, soup, tables = build_team_schedule(uww_mhtml_path)
# The next cell (season player box-score stats) expects "soup"/"tables" for UWW specifically.
team_schedules = [uww_team_schedule]

# UWW's own real season, as a single reusable value -- every row of uww_team_schedule carries the same
# "season" (it all comes from ONE schedule snapshot, which represents one team's one season), so rather
# than thread a per-row season through every later call site that needs to re-parse one of UWW's own
# dates (the upcoming matchup date, a specific game's date when checking for a local PBP/video file,
# etc.), compute it ONCE here and reuse it everywhere below instead of the single-season assumption
# those call sites used to rely on implicitly.
# Reads the first NON-NULL "season" value rather than a bare .iloc[0] -- defensive on top of the
# allowlist fix a few lines up, rather than relying on that being the only thing standing between this
# and the same crash: any future column-nulling logic added above that forgets "season" the same way
# fails safely into the fallback below instead of crashing here again.
_uww_season_values = uww_team_schedule["season"].dropna() if "season" in uww_team_schedule.columns else pd.Series(dtype=object)
try:
    uww_season_start_year = int(str(_uww_season_values.iloc[0]).split("-")[0]) if not _uww_season_values.empty else _DEFAULT_SEASON_START_YEAR
except (ValueError, IndexError):
    uww_season_start_year = _DEFAULT_SEASON_START_YEAR
# Exposed at module level (not just inside build_team_schedule_from_html's local scope) since a later cell
# (identifying the upcoming opponent's own prior-game tendencies) also needs UWW's scouted-opponent list. The
# original notebook cell references a bare "scouted_opponents" name that was never actually assigned at module
# level either -- another pre-existing gap in the source notebook, filled in here the same way as
# opponent_from_scout_filename() above.
scouted_opponents = scouted_opponents_for(uww_team_schedule["team"].iloc[0], scout_pdf_files) if not uww_team_schedule.empty else []

# --- Extra game (a scrimmage / exhibition that isn't on UWW's FastScout schedule) -----------------------------------
# CONFIRMED CHANGE (requested: "We have a scrimmage coming up ... not on a season schedule for 2026-2027 ... treat it as an
# additional game after both of our last games in 2025-2026" / "I really just want a scouting brief set up for them prior
# to the game"). EXTRA_GAMES adds the game to UWW's 2025-26 schedule as the UPCOMING game, dated on reference_date (which
# must come after UWW's last 2025-26 game), so the normal pre-game pipeline builds the brief on that opponent from their
# own 2025-26 FastScout pages: their schedule, their games' play-by-play, season leaders, lineups, keys. Nothing about
# the scrimmage itself is added as a result (no score, no stats). Its real date is kept in the "note" column.
# The opponent's FastScout team page is found automatically in the schedule pages already saved (any UWW opponent that
# played them in 2025-26 links to it); if it isn't found, paste the address of their FastScout team page into
# "opponent_url".
def _extra_find_team_url(name):
    words = [w for w in re.split(r"[^a-z0-9]+", str(name).lower()) if len(w) > 2]
    if not words:
        return None, None
    hits = {}
    for path in glob.glob(f"{schedules_dir}/*.mhtml") + glob.glob(f"{schedules_dir}/*.html"):
        if not re.search(r"schedule", os.path.basename(path), re.I):
            continue
        try:
            soup_ = BeautifulSoup(load_html_snapshot(path), "lxml")
        except Exception:
            continue
        for a in soup_.find_all("a", href=True):
            h = a["href"]
            if "/teams/" not in h or "/games/" in h or "identity.hudl.com" in h:
                continue
            txt = re.sub(r"\s*\d+-\d+\s*$", "", a.get_text(" ", strip=True)).strip()
            low = txt.lower()
            if txt and (all(w in low for w in words) or (len(low) > 3 and low in str(name).lower())):
                url = _resolve_team_link(h)
                hits.setdefault(url, [txt, 0])[1] += 1
    if not hits:
        return None, None
    url, (txt, _n) = max(hits.items(), key=lambda kv: kv[1][1])
    # CONFIRMED BUG (fixed; parser_analysis opened UW-Stout's FastScout page for season=23: the link was found on an old
    # 2023-24 UWW schedule file). The team page is always asked for in the run's own season.
    _fs = globals().get("FASTSCOUT_DOCS_SEASON")
    if _fs:
        url = re.sub(r"season=\d+", f"season={_fs}", url) if "season=" in url else \
            url + ("&" if "?" in url else "?") + f"league={globals().get('FASTSCOUT_DOCS_LEAGUE') or 'NCAAB-III'}&season={_fs}"
    return url, txt


def _extra_note(g):
    """What the brief / app show in place of the game's placeholder date. CONFIRMED CHANGE (requested: "the Carroll game is
    the first game of the 2026-2027 year so the brief shouldn't say 'game, real date Nov 7, 2026'"): a real game shows its
    date ("Sat, Nov 7, 2026"); a scrimmage / exhibition still says so ("scrimmage, real date Oct 30, 2026")."""
    kind = str(g.get("type") or "scrimmage").strip()
    rd = pd.to_datetime(g.get("real_date"), errors="coerce") if g.get("real_date") else None
    if re.search(r"scrimmage|exhibition", kind, re.I) or rd is None or pd.isna(rd):
        return kind + (f", real date {g['real_date']}" if g.get("real_date") else "")
    return f"{rd:%a}, {rd:%b} {rd.day}, {rd.year}"


def _analysis_scheduled_game(g):
    """CONFIRMED CHANGE (12/29, the UW-River Falls brief said "no game scheduled", Neutral, four days before we play there):
    parser_analysis makes up a game against its team. When the team is on UWW's own FastScout schedule on or after the run's
    date, that game's date and place are used instead, so the coaches' report for it is found by its date."""
    if not g.get("analysis"):
        return
    sc = globals().get("raw_uww_games")
    if sc is None or getattr(sc, "empty", True) or "parsed_date" not in sc.columns:
        return
    n = lambda v: re.sub(r"[^a-z0-9]+", "", str(v).lower())
    me = n(g["opponent"])
    hit = sc[[bool(n(o)) and (n(o) in me or me in n(o)) and d is not None and pd.notna(d) and d >= reference_date
              for o, d in zip(sc["opponent"], sc["parsed_date"])]]
    if hit.empty:
        g["scheduled"] = False
        return
    r = hit.sort_values("parsed_date").iloc[0]
    d, loc = pd.Timestamp(r["parsed_date"]), str(r.get("location") or "")
    g["location"] = "Home" if loc.lower().startswith("home") else "Away" if loc.lower().startswith("away") else "Neutral"
    g["real_date"], g["scheduled"] = f"{d:%b} {d.day}, {d.year}", True
    if g.get("note"):
        g["note"] = f"team analysis \u2014 we play them {d:%a}, {d:%b} {d.day}, {d.year}"
    print(f"  EXTRA_GAMES: {g['opponent']} is on our schedule -- {d:%a}, {d:%b} {d.day}, {d.year}, {g['location']}: that date and "
          f"place are used", flush=True)


def _add_extra_games(uww_sched):
    games = [g for g in (globals().get("EXTRA_GAMES") or []) if g and g.get("opponent")]
    if not games:
        return uww_sched
    if len(games) > 1:
        print(f"  EXTRA_GAMES: {len(games)} listed -- only the first is used (one upcoming game at a time).")
    g = games[0]
    _analysis_scheduled_game(g)
    played = uww_sched[uww_sched.get("Upcoming", pd.Series("No", index=uww_sched.index)) != "Yes"]
    last = max((d for d in (parse_schedule_date(x, uww_season_start_year) for x in played["date"]) if d), default=None)
    slot = reference_date
    if last is not None and slot <= last:
        print(f"  !! EXTRA_GAMES: the run's date ({reference_date_str}) must come AFTER UWW's last 2025-26 game "
              f"({last:%Y-%m-%d}) -- the date is set from UWW's dated game files in INPUT_DIR, and that game's files "
              f"aren't there. Add them (or its _pbp file) and run again -- the extra game was NOT added.")
        return uww_sched
    date_txt = slot.strftime("%a, %b %d")
    if parse_schedule_date(date_txt, uww_season_start_year) != slot.replace(hour=0, minute=0, second=0, microsecond=0):
        print(f"  !! EXTRA_GAMES: {slot:%Y-%m-%d} doesn't fall inside the {uww_season_start_year}-{str(uww_season_start_year + 1)[-2:]} "
              f"season's calendar (August to July). Use a reference_date_str between UWW's last game and July 31, "
              f"{uww_season_start_year + 1} -- the extra game was NOT added.")
        return uww_sched
    url, found_as = (g.get("opponent_url") or None), None
    # CONFIRMED CHANGE (the MSOE link was their Analytics > Dashboard page): any page of a team on FastScout is turned into
    # that team's own page ("/teams/<id>?league=...&season=..."), the one its schedule and documents are read from
    if url:
        _m = re.match(r"^(https?://[^/]+)?/?(?:.*?/)?teams/([^/?#]+)[^?#]*(\?[^#]*)?", str(url).strip())
        if _m:
            _q = _m.group(3) or f"?league={FASTSCOUT_DOCS_LEAGUE}&season={FASTSCOUT_DOCS_SEASON}"
            url = f"{_m.group(1) or FASTSCOUT_ORIGIN}/teams/{_m.group(2)}{_q}"
        # the link must be this team's: the team's own page, as linked on the saved schedules, wins (12/24, Hamline)
        _own, _own_as = _extra_find_team_url(g["opponent"])
        _tid = lambda u: (re.search(r"/teams/([^/?#]+)", str(u or "")) or [None, None])[1]
        if _own and _tid(_own) != _tid(url):
            print(f"  !! TEAM_URL is NOT {g['opponent']}'s page (it is another team's, probably left from an earlier run) -- using "
                  f"their own instead. If you meant the other team, change TEAM.", flush=True)
            url, found_as = _own, _own_as
    if not url:
        url, found_as = _extra_find_team_url(g["opponent"])
    if url:
        print(f"  EXTRA_GAMES: {g['opponent']} -- FastScout team page "
              + (f"found on a saved schedule as '{found_as}': {url}" if found_as else f"from opponent_url: {url}"))
    else:
        print(f"  !! EXTRA_GAMES: no FastScout team page found for '{g['opponent']}' on any saved schedule. Open their team "
              f"page on FastScout (2025-26 season) and paste its address into EXTRA_GAMES' \"opponent_url\". The game is "
              f"still added, but their schedule and games can't be loaded without it.")
    row = {c: None for c in uww_sched.columns}
    row.update({"date": date_txt, "opponent": g["opponent"], "team": uww_sched["team"].iloc[0] if len(uww_sched) else "UW-Whitewater",
                "location": g.get("location") or "Neutral", "opponent_url": url, "game_url": None, "video_url": None,
                "season": f"{uww_season_start_year}-{str(uww_season_start_year + 1)[-2:]}", "Upcoming": "Yes",
                "game_type": g.get("type") or "scrimmage", "note": g.get("note") or _extra_note(g),
                "real_date": g.get("real_date")})
    # a real game that would have been "upcoming" at reference_date isn't played yet -- it's dropped, the extra game is next
    out = uww_sched[uww_sched["Upcoming"] != "Yes"].copy() if "Upcoming" in uww_sched.columns else uww_sched.copy()
    out["Upcoming"] = "No"
    for c in ("game_type", "note"):
        if c not in out.columns:
            out[c] = None
    out = pd.concat([out, pd.DataFrame([row])], ignore_index=True)
    print(f"  EXTRA_GAMES: added {g['opponent']} as the UPCOMING game ({row['note']}), placed on {date_txt}, "
          f"{(slot - last).days if last is not None else '?'} day(s) after UWW's last 2025-26 game")
    return out


def _new_season_check(uww_sched):
    """CONFIRMED CHANGE (requested: "if UWW or the upcoming opponent have played at least one game in the new season, it
    should not be treated the way it is now ... make a check for this since you know the new season schedules from
    FastScout"). With an EXTRA_GAMES game (a game after the season our data is from), UWW's and the opponent's NEXT-season
    schedules are read from FastScout (season=<next>), and the games each has already played are counted. Any played game
    means the new season is under way: the between-seasons treatment stops (last season's seniors are no longer struck --
    the rosters are this season's now) and the run says so loudly, because the scouting then belongs on the new season's
    data. The answer is saved (inputs/_new_season_check.json) and read again after NEW_SEASON_CHECK_HOURS (12).
    NEW_SEASON_CHECK = False turns it off. -> {team: games played this new season} ({} = not checked)."""
    import json
    games = [g for g in (globals().get("EXTRA_GAMES") or []) if g and g.get("opponent")]
    if not games or not globals().get("NEW_SEASON_CHECK", True) or "Upcoming" not in uww_sched.columns:
        return {}
    up = uww_sched[uww_sched["Upcoming"] == "Yes"]
    if up.empty:
        return {}
    nxt_year = int(uww_season_start_year) + 1
    # (12/29) only a game AFTER this season can mean the next one has started; a mid-season run spent 2 minutes on it
    _grd = pd.to_datetime(games[0].get("real_date"), errors="coerce") if games[0].get("real_date") else None
    if _grd is not None and pd.notna(_grd) and _grd < pd.Timestamp(nxt_year, 8, 1):
        return {}
    nxt = f"{nxt_year % 100:02d}"
    cache_p = os.path.join(INPUT_DIR, "_new_season_check.json")
    try:
        with open(cache_p, encoding="utf-8") as fh:
            cache = json.load(fh)
    except Exception:
        cache = {}
    opp = str(games[0]["opponent"])
    fresh = (cache.get("season") == nxt and cache.get("opponent") == opp and cache.get("checked")
             and (pd.Timestamp.now() - pd.Timestamp(cache["checked"])).total_seconds()
             < 3600 * float(globals().get("NEW_SEASON_CHECK_HOURS", 12)))
    if fresh:
        played = dict(cache.get("played") or {})
        print(f"  New-season check ({nxt_year}-{str(nxt_year + 1)[-2:]}, checked {str(cache['checked'])[:16]}): "
              + ", ".join(f"{t} {n} game(s) played" for t, n in played.items()))
    else:
        if not (fastscout_username and fastscout_password):
            print("  New-season check skipped -- no FastScout login (FASTSCOUT_USERNAME / FASTSCOUT_PASSWORD)")
            return {}
        origin = globals().get("FASTSCOUT_ORIGIN") or "https://fastscout.fastmodelsports.com"
        league = globals().get("FASTSCOUT_DOCS_LEAGUE") or "NCAAB-III"
        opp_url = str(up.iloc[-1].get("opponent_url") or "")
        urls = {"UW-Whitewater": f"{origin}/teams/myTeam?league={league}&season={nxt}"}
        if opp_url:
            urls[opp] = (re.sub(r"season=\d+", f"season={nxt}", opp_url) if "season=" in opp_url
                         else opp_url + ("&" if "?" in opp_url else "?") + f"league={league}&season={nxt}")
        played = {}
        for team, url in urls.items():
            try:
                html_ = run_in_fastscout_session(lambda page, u=url: scrape_rendered_html(page, u))
                soup_ = BeautifulSoup(html_, "lxml")
                yr = extract_season_start_year(soup_, fallback=None)
                if yr is not None and int(yr) != nxt_year:
                    print(f"  New-season check: {team}'s page showed the {yr} season, not {nxt_year} -- not counted")
                    continue
                tab_ = pd.read_html(StringIO(str(soup_.find_all("table")[0])))[0]
                res_ = tab_["Result"] if "Result" in tab_.columns else pd.Series(dtype=object)
                played[team] = int(sum(split_result(x)[0] is not None for x in res_))
            except Exception as e:
                print(f"  New-season check: {team}'s {nxt_year}-{str(nxt_year + 1)[-2:]} schedule not read "
                      f"({type(e).__name__}: {e})")
        if played:
            try:
                with open(cache_p, "w", encoding="utf-8") as fh:
                    json.dump({"season": nxt, "opponent": opp, "checked": pd.Timestamp.now().isoformat(timespec="seconds"),
                               "played": played}, fh, indent=1)
            except Exception:
                pass
        print(f"  New-season check ({nxt_year}-{str(nxt_year + 1)[-2:]} on FastScout): "
              + (", ".join(f"{t} {n} game(s) played" for t, n in played.items()) or "couldn't be read"))
    if any(int(n or 0) > 0 for n in played.values()):
        started = ", ".join(f"{t} {n}" for t, n in played.items() if int(n or 0) > 0)
        print("  " + "!" * 100)
        print(f"  !! The {nxt_year}-{str(nxt_year + 1)[-2:]} season has started ({started} game(s) played) -- this run is "
              f"NOT treated as between seasons: last season's seniors are no longer struck through. The scouting below is "
              f"still built on {uww_season_start_year}-{str(uww_season_start_year + 1)[-2:]} data; the new season's games "
              f"need the new season's FastScout pages.")
        print("  " + "!" * 100, flush=True)
        uww_sched.loc[up.index, "new_season_games"] = started
    else:
        if played:
            print(f"  New-season check: no {nxt_year}-{str(nxt_year + 1)[-2:]} games played yet by either team -- "
                  f"treated as between seasons (last season's seniors struck through)")
    globals()["NEW_SEASON_PLAYED"] = played
    return played


def _extra_game_scout_report(uww_sched):
    """CONFIRMED BUG (fixed; "There should now be a 2026-2027 scouting report available for Carroll. Why was it not
    brought in?"). Scout reports were only looked for on UWW's 2025-26 schedule (the EXTRA_GAMES game isn't on it), on
    the opponents' 2025-26 documents pages, and a "Carroll" report from last season counted as "already have it". The
    EXTRA_GAMES game's own report is now looked for on the opponent's NEXT-season documents page, matched on the game's
    real date, and saved as "<M>_<D>_<YY> UW-Whitewater @ <opponent>_scout.html" (the same name every report has). Only
    that exact file counts as "already have it". A game with no report posted yet is checked again after
    EXTRA_SCOUT_CHECK_HOURS (6). Its use is decided by BEFORE_SCOUT (Configuration cell)."""
    import json
    games = [g for g in (globals().get("EXTRA_GAMES") or []) if g and g.get("opponent")]
    if not games or "Upcoming" not in uww_sched.columns:
        return None
    g = games[0]
    rd = pd.to_datetime(g.get("real_date"), errors="coerce") if g.get("real_date") else None
    if rd is None or pd.isna(rd):
        print("  Scout report for the EXTRA_GAMES game: no real_date -- can't match it on FastScout's documents page")
        return None
    if g.get("analysis") and not g.get("scheduled"):
        print(f"  Scout report: we have no game scheduled with {g['opponent']}, so there is no report of ours to look for")
        return None
    up = uww_sched[uww_sched["Upcoming"] == "Yes"]
    opp_url = str(up.iloc[-1].get("opponent_url") or "") if not up.empty else ""
    location = g.get("location") or (up.iloc[-1].get("location") if not up.empty else "Away")
    opponent = str(g["opponent"])
    matchup = f"{opponent} @ UW-Whitewater" if str(location).strip().lower() == "home" else f"UW-Whitewater @ {opponent}"
    fname = f"{rd.month}_{rd.day}_{rd.strftime('%y')} {matchup}_scout.html"
    dest = os.path.join(schedules_dir, fname)
    _have = os.path.exists(dest)
    _cp = os.path.join(INPUT_DIR, "_extra_scout_check.json")
    _c = {}
    if _have:
        # (see _scout_lm_read: on file -- but have the coaches updated the report on FastScout since?)
        try:
            with open(_cp, encoding="utf-8") as fh:
                _c = json.load(fh)
        except Exception:
            _c = {}
        _hrs = float(globals().get("EXTRA_SCOUT_CHECK_HOURS", 6))
        _recent = bool(_c.get("modified_file") == fname and _c.get("modified_checked")
                       and (pd.Timestamp.now() - pd.Timestamp(_c["modified_checked"])).total_seconds() < 3600 * _hrs)
        _lm_saved = _scout_lm_read().get(fname)
        if _recent or _before_scout_enabled or not (fastscout_username and fastscout_password) or not opp_url:
            print(f"  Scout report for the upcoming game: {fname} (on file"
                  + (f"; FastScout Last Modified {_lm_saved}" if _lm_saved else "")
                  + (f"; Last Modified checked {str(_c['modified_checked'])[:16]}, again after {_hrs:g} hour(s)" if _recent else "")
                  + ")")
            return dest
    if _before_scout_enabled:
        print(f"  Scout report for the upcoming game: not downloaded -- BEFORE_SCOUT = \"yes\"")
        return None
    if not (fastscout_username and fastscout_password) or not opp_url:
        print(f"  Scout report for the upcoming game: can't download {fname} -- "
              + ("no FastScout login" if opp_url else f"no FastScout team page for {opponent}"))
        return None
    cache_p = os.path.join(INPUT_DIR, "_extra_scout_check.json")
    try:
        with open(cache_p, encoding="utf-8") as fh:
            cache = json.load(fh)
    except Exception:
        cache = {}
    if (not _have and cache.get("file") == fname and cache.get("checked")
            and (pd.Timestamp.now() - pd.Timestamp(cache["checked"])).total_seconds()
            < 3600 * float(globals().get("EXTRA_SCOUT_CHECK_HOURS", 6))):
        print(f"  Scout report for the upcoming game: none posted on FastScout when checked {str(cache['checked'])[:16]} "
              f"({cache.get('why', '')}) -- checked again after {globals().get('EXTRA_SCOUT_CHECK_HOURS', 6)} hour(s)")
        return None
    # CONFIRMED BUG (fixed 12/29): always asked for NEXT season's documents page (right only before a season). A game inside
    # this season has no such page, the tab wasn't found, and the run ended up in the library of every team's reports. The
    # season is the one the game is in.
    _gs = rd.year if rd.month >= 8 else rd.year - 1
    nxt = f"{_gs % 100:02d}"
    base = opp_url.split("?")[0].rstrip("/")
    docs_url = f"{base}/documents?league={FASTSCOUT_DOCS_LEAGUE}&season={nxt}"
    _old_season = globals().get("FASTSCOUT_DOCS_SEASON")
    globals()["FASTSCOUT_DOCS_SEASON"] = nxt          # the report page's own URL carries the season too
    if _have:
        try:
            run_in_fastscout_session(
                lambda page: _download_matching_scout_pdf(page, docs_url, opponent, rd.to_pydatetime(), location,
                                                          refresh_if_modified=True))
            print(f"  Scout report for the upcoming game: {fname} (on file; FastScout's Last Modified: "
                  f"{globals().get('_scout_last_mod_seen') or 'not shown on the documents page'})")
        except Exception as e:
            print(f"  Scout report for the upcoming game: {fname} (on file; couldn't check FastScout's Last Modified -- "
                  f"{type(e).__name__}: {str(e)[:160]})")
        finally:
            globals()["FASTSCOUT_DOCS_SEASON"] = _old_season
        try:
            _c["modified_file"], _c["modified_checked"] = fname, pd.Timestamp.now().isoformat(timespec="seconds")
            with open(_cp, "w", encoding="utf-8") as fh:
                json.dump(_c, fh)
        except Exception:
            pass
        return dest
    try:
        saved = run_in_fastscout_session(
            lambda page: _download_matching_scout_pdf(page, docs_url, opponent, rd.to_pydatetime(), location))
        print(f"  Scout report for the upcoming game: downloaded {os.path.basename(saved)} from {opponent}'s "
              f"{_gs}-{str(_gs + 1)[-2:]} documents page")
        return saved
    except Exception as e:
        why = f"{type(e).__name__}: {str(e)[:200]}"
        print(f"  Scout report for the upcoming game: not found on {opponent}'s documents page yet ({why})")
        try:
            with open(cache_p, "w", encoding="utf-8") as fh:
                json.dump({"file": fname, "checked": pd.Timestamp.now().isoformat(timespec="seconds"), "why": why}, fh)
        except Exception:
            pass
        return None
    finally:
        globals()["FASTSCOUT_DOCS_SEASON"] = _old_season


uww_team_schedule = _add_extra_games(uww_team_schedule)
try:
    _new_season_check(uww_team_schedule)
except Exception as _nse:
    print(f"  New-season check failed ({type(_nse).__name__}: {_nse})")
try:
    if _extra_game_scout_report(uww_team_schedule):
        scout_pdf_files = find_scout_files(volume_dir)
except Exception as _xse:
    print(f"  Scout report for the upcoming game: failed ({type(_xse).__name__}: {_xse})")
team_schedules[0] = uww_team_schedule

# 2) For every opponent that shows up in UWW's own (scouted, date-capped) schedule, scrape their live
#    FastScout team page via opponent_url -- falling back to a local " - Schedule.mhtml" backup on failure.
opponents = (
    uww_team_schedule[["opponent", "opponent_url"]]
    .dropna(subset=["opponent_url"])
    .drop_duplicates(subset=["opponent_url"])
)
print(f"\nFetching {len(opponents)} opponent schedule(s) (scrape opponent_url, MHTML backup on failure):")

scraped_html_by_opponent = {}
if fastscout_username and fastscout_password and opponents.empty:
    print(
        f"  No opponents with a resolvable opponent_url were found in {os.path.abspath(schedules_dir)} -- "
        "skipping the authenticated FastScout session entirely (every opponent will fall back to its local "
        "backup MHTML instead, if one exists). uww_team_schedule likely ended up empty because it's filtered "
        "down to only SCOUTED games, and that filter comes from '*_scout.pdf' files found in INPUT_DIR -- if "
        "none are found there, every game gets filtered out. Double check that INPUT_DIR (the absolute path "
        "above) actually contains all the '*_scout.pdf' scouting-report files alongside the schedule "
        "MHTMLs, not just the schedule MHTMLs themselves."
    )

if fastscout_username and fastscout_password and not opponents.empty:
    def _run_fastscout_scrape_session(login_page):
        # See run_in_fastscout_session above for why this needs to run inside a dedicated worker thread
        # with a temporarily-swapped WindowsProactorEventLoopPolicy on Windows.
        session_results = {}
        for _, opp_row in opponents.iterrows():
            opponent_name, opponent_url = opp_row["opponent"], opp_row["opponent_url"]
            # Skip the live scrape entirely when a local schedule file already exists for this opponent --
            # either a genuine manually-uploaded ".mhtml" export OR this notebook's own live-scrape ".html"
            # cache from a PRIOR run (find_backup_mhtml matches both). Confirmed by the user: once a
            # schedule has been captured once, there's no need to pay for a fresh (slow, resource-heavy)
            # live scrape on every subsequent run. This only skips the ATTEMPT -- the fallback loop below
            # still loads that same file via find_backup_mhtml, so the resulting team_schedules entry is
            # unchanged either way.
            if _schedule_fresh(find_backup_mhtml(opponent_name, schedules_dir)):
                print(f"  Skipping live scrape for {opponent_name} -- a local schedule file already exists.")
                continue
            try:
                opp_save_path = os.path.join(schedules_dir, f"{opponent_name} - Schedule.html")
                session_results[opponent_name] = scrape_rendered_html(login_page, opponent_url, save_path=opp_save_path)
            except Exception as scrape_error:
                print(f"  Could not scrape {opponent_name} ({opponent_url}): {type(scrape_error).__name__}: {scrape_error}")
        return session_results

    try:
        scraped_html_by_opponent = run_in_fastscout_session(_run_fastscout_scrape_session)
    except Exception as session_error:
        print(f"  Could not start an authenticated FastScout browser session: {type(session_error).__name__}: {session_error}")
        traceback.print_exc()

for _, opp_row in opponents.iterrows():
    opponent_name, opponent_url = opp_row["opponent"], opp_row["opponent_url"]
    opponent_html = scraped_html_by_opponent.get(opponent_name)
    if opponent_html and not _team_page_ok(opponent_html, opponent_name):
        find_backup_mhtml(opponent_name, schedules_dir)              # (moves the page just saved under the wrong name)
        if any(g_ and g_.get("opponent") == opponent_name for g_ in (globals().get("EXTRA_GAMES") or [])):
            raise RuntimeError(f"STOPPED: the FastScout link given for {opponent_name} is {_team_page_title(opponent_html)}'s page "
                               f"({opponent_url}). Put {opponent_name}'s own team page in TEAM_URL (parser_analysis) or "
                               f"\"opponent_url\" (EXTRA_GAMES), or fix the team's name.")
        opponent_html = None
    if opponent_html:
        opp_schedule, _, _ = build_team_schedule_from_html(opponent_html, source_label="scraped live")
        team_schedules.append(opp_schedule)
        continue

    backup_path = find_backup_mhtml(opponent_name, schedules_dir)
    if backup_path:
        print(f"  Falling back to local backup MHTML for {opponent_name}: {os.path.basename(backup_path)}")
        opp_schedule, _, _ = build_team_schedule(backup_path)
        team_schedules.append(opp_schedule)
    else:
        print(f"  No backup MHTML found for {opponent_name} either -- skipping this opponent.")

schedule = pd.concat(team_schedules, ignore_index=True) if team_schedules else pd.DataFrame()
add_synergy_game_ids(schedule)
if not schedule.empty and "synergy_game_id" in schedule.columns:
    _uw_rows = schedule[schedule["team"].astype(str).str.contains("Whitewater", case=False, na=False)]
    _uw_played = _uw_rows[_uw_rows.get("Upcoming", pd.Series("No", index=_uw_rows.index)).astype(str) != "Yes"]
    _uw_missing = _uw_played[_uw_played["synergy_game_id"].isna()]
    print(f"Synergy game IDs: {int(_uw_played['synergy_game_id'].notna().sum())} of {len(_uw_played)} played UWW game(s), "
          f"{int(schedule['synergy_game_id'].notna().sum())} game row(s) in all"
          + (" -- no video link on FastScout for: " + ", ".join(f"{r['date']} {r['opponent']}" for _, r in _uw_missing.iterrows())
             if len(_uw_missing) else ""))
print(schedule)
