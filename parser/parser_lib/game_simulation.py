# game_simulation.py -- "what if" late-game simulations from a saved FastScout play-by-play.
# Used by parser/game_simulation.ipynb (all settings are in that notebook's first cell).
# CONFIRMED CHANGE (requested 12/31/2026: "I want to run a simulation study that helps play out the game from a
# certain situation. Maybe create a notebook in the parser folder that allows me to do something similar in the
# future."). Nothing here is tied to one game or one opponent. It only READS the parser's files; everything it writes
# goes under parser/simulations/. No parser job runs it.
import csv, glob, html as _h, json, math, os, random, re
from collections import Counter, defaultdict

# ---------------------------------------------------------------------------------------------- play-by-play
_PAT = [(r'^(.*?) ?Makes Free Throw \((\d) of (\d)\)', 'FT1'), (r'^(.*?) ?Misses Free Throw \((\d) of (\d)\)', 'FT0'),
        (r'^(.*?) ?Makes 3PT', 'M3'), (r'^(.*?) ?Misses 3PT', 'X3'), (r'^(.*?) ?Makes 2PT', 'M2'),
        (r'^(.*?) ?Misses 2PT', 'X2'), (r'^(.*?) ?(?:Offensive|Defensive) Deadball Rebound', 'DB'),
        (r'^(.*?) ?Offensive Rebound', 'OR'), (r'^(.*?) ?Defensive Rebound', 'DR'), (r'^(.*?) ?Assists', 'AST'),
        (r'^(.*?) ?Turnover', 'TO'), (r'^(.*?) ?Steals', 'STL'), (r'^(.*?) ?Blocks', 'BLK'),
        (r'^(.*?) ?Commits Offensive Foul', 'OF'), (r'^(.*?) ?Commits .*Foul', 'PF'), (r'^(.*?) ?Subs Out', 'OUT'),
        (r'^(.*?) ?Subs In', 'IN'), (r'TV Timeout', 'TV'), (r'^(.*?) ?Timeout', 'TMO')]
_PAT = [(re.compile(p), k) for p, k in _PAT]
SHOTS = ('X2', 'X3', 'M2', 'M3')


def read_pbp(path):
    """A saved FastScout play-by-play page -> {"teams": (left, right), "ev": [(period, seconds left, side 0/1, kind,
    player, (n, of m), "left-right" score, text)]}."""
    from lxml import html as LH
    t = LH.fromstring(open(path, encoding='utf-8', errors='replace').read())
    tb = t.xpath('//table')
    if not tb:
        return None
    rows = [[re.sub(r'\s+', ' ', c.text_content()).strip() for c in r.xpath('./td|./th')] for r in tb[0].xpath('.//tr')]
    ev = []
    for r in rows[1:]:
        if len(r) < 4:
            continue
        m = re.match(r'(\d+):(\d+) \((\w+)\)', r[0])
        if not m or not re.match(r'\d+-\d+$', r[2]):
            continue
        s = int(m[1]) * 60 + int(m[2])
        for side, x in ((0, r[1]), (1, r[3])):
            for p, k in _PAT:
                q = p.search(x) if x else None
                if q:
                    g = q.groups()
                    if k in ('TMO', 'DB', 'TV') or _same_team(g[0] if g else '', rows[0][1 if side == 0 else 3]):
                        g = ('',) + tuple(g[1:])                   # a team event, not a player
                    ev.append((m[3], s, side, k, (g[0] if g else '').strip(), tuple(int(z) for z in g[1:]), r[2], x))
                    break
    return dict(teams=(rows[0][1], rows[0][3]), ev=ev) if ev else None


def _sc(s):
    a, b = s.split('-')
    return [int(a), int(b)]


def _possessions(ev, per):
    """The period cut into possessions. Free throws at one clock time are one trip (FastScout sometimes lists
    "2 of 2" before "1 of 2")."""
    E = [e for e in ev if e[0] == per]
    first = next((i for i, e in enumerate(ev) if e[0] == per), None)
    if first is None:
        return []
    score = _sc(ev[first - 1][6]) if first else [0, 0]
    P, cur, i, n = [], None, 0, len(E)
    t0 = 1200 if per[0] == 'H' else 300
    new = lambda o, t: dict(off=o, t0=t, t1=t, ev=[], s0=list(score), end=None)

    def close(end, t, nxt):
        nonlocal cur
        cur['end'], cur['t1'], cur['s1'] = end, t, list(score)
        P.append(cur)
        cur = new(nxt, t)

    while i < n:
        _, t, side, k, pl, ft, ss, _x = E[i]
        if k == 'DR':
            if cur is not None and cur['off'] != side:
                close('DR', t, side)
            else:
                cur = new(side, t)
        elif k in SHOTS or k in ('OR', 'TO', 'FT0', 'FT1'):
            if cur is None:
                cur = new(side, t0)
            elif cur['off'] != side:
                close('?', t, side)
            if k in ('FT0', 'FT1'):
                j, trip = i, []
                while j < n and E[j][1] == t and (E[j][3] in ('OUT', 'IN', 'TV', 'TMO', 'PF', 'DB', 'AST') or
                                                  (E[j][3] in ('FT0', 'FT1') and E[j][2] == side)):
                    if E[j][3] in ('FT0', 'FT1'):
                        trip.append((E[j][5][0], E[j][3] == 'FT1', E[j][4], E[j][5][1]))
                    j += 1
                trip.sort()
                score = _sc(E[j - 1][6])
                cur['ev'].append(('FT', t, trip))
                cur['t1'] = t
                i = j
                if trip[-1][1]:
                    close('FT', t, 1 - side)
                continue
            score = _sc(ss)
            cur['ev'].append((k, t, pl))
            cur['t1'] = t
            if k == 'TO':
                close('TO', t, 1 - side)
            elif k in ('M2', 'M3'):
                j, and1 = i + 1, False
                while j < n and E[j][1] == t:
                    and1 = and1 or (E[j][3] in ('FT0', 'FT1') and E[j][2] == side)
                    j += 1
                if not and1:
                    close(k, t, 1 - side)
        i += 1
    return P


# ---------------------------------------------------------------------------------------------- the league
def _left(e):
    """Seconds left in regulation."""
    return e[1] + (1200 if e[0] == 'H1' else 0)


def _game_flow(ev, marks, runs):
    """For one game: the margin at every minute with the final margin (how much a lead is worth), and what happened in the
    3 minutes after each 7-0 run, with and without a timeout by the team that was run on."""
    ev = [e for e in ev if e[0] in ('H1', 'H2')]
    if not ev:
        return
    fin = _sc(ev[-1][6])
    line = [(_left(e), _sc(e[6])) for e in ev]

    def at(t):
        r = [0, 0]
        for a, b in line:
            if a < t:
                break
            r = b
        return r
    for m in range(1, 40):
        a = at(m * 60)
        marks[str(m)].append((a[0] - a[1], fin[0] - fin[1]))
    pts, armed, prev = [0, 0], [True, True], [0, 0]
    for i, e in enumerate(ev):
        sc = _sc(e[6])
        for side in (0, 1):
            if sc[side] > prev[side]:
                pts[side] += sc[side] - prev[side]
                pts[1 - side], armed[1 - side] = 0, True
        prev = sc
        for side in (0, 1):
            t = _left(e)
            if pts[side] >= 7 and armed[side]:
                armed[side] = False
                if t >= 400:
                    to = any(q[3] == 'TMO' and q[2] == 1 - side and t - 20 <= _left(q) <= t for q in ev[i:i + 12])
                    b = at(t - 180)
                    runs['timeout' if to else 'none'].append((b[1 - side] - sc[1 - side]) - (b[side] - sc[side]))


def _fit(v):
    """(slope, spread) of the final margin on the margin now."""
    n = len(v); mx = sum(a for a, _ in v) / n; my = sum(b for _, b in v) / n
    k = sum((a - mx) * (b - my) for a, b in v) / max(1e-9, sum((a - mx) ** 2 for a, _ in v))
    return [k, math.sqrt(sum((b - my - k * (a - mx)) ** 2 for a, b in v) / n)]


def lead_chance(F, margin, sec_left):
    """Two even D-III teams: the chance to win from this margin with this much of regulation left."""
    k, sd = F['lead'][str(max(1, min(39, round(sec_left / 60))))]
    return .5 * (1 + math.erf(k * margin / sd / math.sqrt(2)))


def league_facts(input_dirs, cache):
    """How late possessions really go, measured from EVERY saved play-by-play. Cached; re-measured when the number
    of saved games changes."""
    files = []
    for d in input_dirs:
        files += sorted(glob.glob(os.path.join(d, '*_pbp.html')))
    if os.path.exists(cache):
        F = json.load(open(cache, encoding='utf-8'))
        if 'runs' in F and (F.get('files') == len(files) or not files):
            return F
    print(f'Measuring late-game possessions from {len(files)} saved games (once, a few minutes) ...')
    c = Counter()
    dur = defaultdict(list)
    tr = defaultdict(Counter)
    foul_t, cases = [], []
    marks, runs = defaultdict(list), dict(timeout=[], none=[])
    n_games = 0
    for f in files:
        g = read_pbp(f)
        if not g:
            continue
        n_games += 1
        for e in g['ev']:
            c[e[3]] += 1
        _game_flow(g['ev'], marks, runs)
        P = _possessions(g['ev'], 'H2')
        for p in P:
            for i, e in enumerate(p['ev']):                       # rebounds of missed last free throws
                if e[0] == 'FT' and not e[2][-1][1]:
                    nx = p['ev'][i + 1] if i + 1 < len(p['ev']) else None
                    c['ftmiss'] += 1
                    c['ftorb'] += bool(nx and nx[0] == 'OR' and e[1] - nx[1] <= 4)
            m = p['s0'][p['off']] - p['s0'][1 - p['off']]
            if p['t0'] > 150 or not p['ev'] or abs(m) > 12:
                continue
            e0 = p['ev'][0]
            d0 = p['t0'] - e0[1]
            if m <= 0:
                key = ('far' if m <= -4 else 'close') + ('_a' if p['t0'] > 60 else '_b' if p['t0'] > 30 else '_c')
                T = tr[key]
                T['n'] += 1
                dur[key].append(d0)
                T['TO'] += e0[0] == 'TO'
                T['FT'] += e0[0] == 'FT'
                T['A1'] += e0[0] in ('M2', 'M3') and len(p['ev']) > 1 and p['ev'][1][0] == 'FT' and p['ev'][1][1] == e0[1]
                for e in p['ev']:
                    if e[0] in SHOTS:
                        T[e[0]] += 1
                    T['OR'] += e[0] == 'OR'
            else:
                if e0[0] == 'FT' and p['t0'] <= 60:
                    foul_t.append(d0)
                if p['t0'] <= 45 and m >= 4:                      # everybody is fouling here
                    T = tr['press']
                    T['n'] += 1
                    T['TO'] += e0[0] == 'TO'
                    T['LAY'] += e0[0] == 'M2'
                if p['t0'] > 45 and not (e0[0] == 'FT' and d0 <= 12):  # the leader left alone
                    T = tr['hold']
                    T['n'] += 1
                    dur['hold'].append(d0)
                    T['TO'] += e0[0] == 'TO'
                    T['FT'] += e0[0] == 'FT'
                    for e in p['ev']:
                        if e[0] in SHOTS:
                            T[e[0]] += 1
                        T['OR'] += e[0] == 'OR'
        fin = _sc([e for e in g['ev'] if e[0] == 'H2'][-1][6]) if P else None
        for p in P:                                                # real "leader has the ball" states
            m = p['s0'][p['off']] - p['s0'][1 - p['off']]
            if 45 <= p['t0'] <= 180 and 1 <= m <= 15:
                cases.append([m, p['t0'], fin[p['off']] - fin[1 - p['off']], n_games])
    F = dict(files=len(files), games=n_games,
             ft=c['FT1'] / (c['FT1'] + c['FT0']), p3=c['M3'] / (c['M3'] + c['X3']), p2=c['M2'] / (c['M2'] + c['X2']),
             ftorb=c['ftorb'] / c['ftmiss'], foul_t=sorted(foul_t), dur={k: sorted(v) for k, v in dur.items()},
             tr={k: dict(v) for k, v in tr.items()}, cases=cases, lead={k: _fit(v) for k, v in marks.items()},
             runs={k: [len(v), sum(v) / max(1, len(v))] for k, v in runs.items()})
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    json.dump(F, open(cache, 'w', encoding='utf-8'))
    return F


# ---------------------------------------------------------------------------------------------- the situation
_KEYS = ('PTS', 'FGM', 'FGA', 'FG3M', 'FG3A', 'FTM', 'FTA', 'OREB', 'DREB', 'AST', 'TO', 'STL', 'BLK', 'PF')


def _tally(box, e):
    _, _, side, k, pl, ft, _s, _x = e
    if not pl:
        return
    b = box[side].setdefault(pl, Counter())
    if k in ('M2', 'M3', 'X2', 'X3'):
        three, made = k[1] == '3', k[0] == 'M'
        b['FGA'] += 1; b['FGM'] += made; b['FG3A'] += three; b['FG3M'] += three and made
        b['PTS'] += (3 if three else 2) if made else 0
    elif k in ('FT0', 'FT1'):
        b['FTA'] += 1; b['FTM'] += k == 'FT1'; b['PTS'] += k == 'FT1'
    else:
        kk = {'OR': 'OREB', 'DR': 'DREB', 'AST': 'AST', 'TO': 'TO', 'STL': 'STL', 'BLK': 'BLK', 'PF': 'PF', 'OF': 'PF'}.get(k)
        if kk:
            b[kk] += 1


def situation(game, period, clock, our_team):
    """Everything known the moment AFTER the last event at `clock` ("1:34"): score, whose ball, team fouls, every
    player's line and who is on the floor. Index 0 = us, 1 = them."""
    sec = int(clock.split(':')[0]) * 60 + int(clock.split(':')[1])
    us = 0 if _same_team(game['teams'][0], our_team) else 1
    if not _same_team(game['teams'][us], our_team):
        raise ValueError(f'{our_team!r} is not one of {game["teams"]}')
    ev = [(p, s, 0 if sd == us else 1, k, pl, ft, sc, x) for p, s, sd, k, pl, ft, sc, x in game['ev']]
    order = []
    for e in ev:
        if e[0] not in order:
            order.append(e[0])
    pi = order.index(period)
    before = [e for e in ev if order.index(e[0]) < pi or (e[0] == period and e[1] >= sec)]
    after = [e for e in ev if e not in before] if len(set(ev)) == len(ev) else ev[len(before):]
    box = [{}, {}]
    for e in before:
        _tally(box, e)
    sc = _sc(before[-1][6])
    score = sc if us == 0 else sc[::-1]
    half = 'H2' if period != 'H1' else 'H1'                        # overtime carries the second half's fouls
    tf = [sum(1 for e in before if e[2] == s and e[3] == 'PF' and (e[0] == half or 'OT' in e[0])) for s in (0, 1)]
    ofl = [sum(1 for e in before if e[2] == s and e[3] == 'OF' and (e[0] == half or 'OT' in e[0])) for s in (0, 1)]
    tmo = [sum(1 for e in before if e[2] == s and e[3] == 'TMO') for s in (0, 1)]
    # who is on the floor: play the subs back from the end of the period to the first mention of each player
    five = []
    for s in (0, 1):
        on, seen = set(), set()
        for e in [x for x in before if x[0] == period and x[2] == s and x[4]][::-1]:
            if e[4] in seen:
                continue
            seen.add(e[4])
            if e[3] != 'OUT':
                on.add(e[4])
        for e in [x for x in after if x[0] == period and x[2] == s and x[4]]:   # on the whole time, no event yet
            if e[4] not in seen:
                seen.add(e[4])
                if e[3] != 'IN':
                    on.add(e[4])
        five.append(sorted(on))
    last = [e for e in before if e[3] in ('M2', 'M3', 'FT1', 'DR', 'TO', 'OR', 'X2', 'X3', 'FT0')][-1]
    ball = last[2] if last[3] in ('DR', 'OR') else 1 - last[2]
    return dict(period=period, sec=sec, clock=clock, score=score, ball=ball, tf=tf, off_fouls=ofl, tmo=tmo, five=five,
                box=box, after=after, left=us, teams=(game['teams'][us], game['teams'][1 - us]))


def _norm(s):
    s = re.sub(r'\b(uw|wis|wisconsin)\b\.?', 'uw', str(s).lower().replace('wis.', 'uw '))
    return re.sub(r'[^a-z]+', ' ', s).strip()


def _same_team(a, b):
    a, b = _norm(a), _norm(b)
    return bool(a and b) and (a == b or a.startswith(b + ' ') or b.startswith(a + ' '))


# ---------------------------------------------------------------------------------------------- the players
def season_lines(team, input_dir, before_date, extra_csv=None):
    """Season totals for one team from its saved play-by-plays played BEFORE this game, plus box scores typed into
    extra_box.csv for games the parser has not saved yet (a game that is on file is never counted twice)."""
    tot, allowed, dates = {}, Counter(), []
    for f in glob.glob(os.path.join(input_dir, '*_pbp.html')):
        m = re.match(r'(\d+)_(\d+)_(\d+) (.*?)_pbp', os.path.basename(f))
        if not m or 'EXH' in m[4]:                                 # exhibitions never count
            continue
        d = (2000 + int(m[3]), int(m[1]), int(m[2]))
        if d >= before_date or _norm(team).split()[-1] not in _norm(m[4]):
            continue
        g = read_pbp(f)
        side = [i for i in (0, 1) if g and _same_team(g['teams'][i], team)]
        if not side or d in dates:
            continue
        dates.append(d)
        box = [{}, {}]
        for e in g['ev']:
            _tally(box, e)
        for p, b in box[side[0]].items():
            t = tot.setdefault(p, Counter()); t.update(b); t['G'] += 1
        for b in box[1 - side[0]].values():
            allowed.update(b)
    if extra_csv and os.path.exists(extra_csv):
        for r in csv.DictReader(open(extra_csv, encoding='utf-8')):
            d = tuple(int(x) for x in r['date'].split('-'))
            if d >= before_date or d in dates:
                continue
            line = Counter({k: int(r[k] or 0) for k in _KEYS})
            if _same_team(r['team'], team):
                t = tot.setdefault(r['player'], Counter()); t.update(line); t['G'] += 1
            elif _same_team(r['opponent'], team):
                allowed.update(line)
    return tot, allowed, len(dates)


# How many league-average attempts are mixed into a player's own numbers (small samples lean on the league).
SHRINK = dict(ft=25, p3=60, p2=50)


def players(sit, season, F, side):
    """Rates for everybody who can be on the floor: season + this game so far, pulled toward the league average."""
    out = {}
    for p in set(sit['box'][side]) | set(sit['five'][side]):
        t = Counter(season.get(p, {}))
        t.update({k: v for k, v in sit['box'][side].get(p, {}).items()})
        a2, m2 = t['FGA'] - t['FG3A'], t['FGM'] - t['FG3M']
        sh = lambda m, a, lg, k: (m + lg * k) / (a + k)
        g = max(1, t['G'] + 1)
        out[p] = dict(ft=sh(t['FTM'], t['FTA'], F['ft'], SHRINK['ft']), p3=sh(t['FG3M'], t['FG3A'], F['p3'], SHRINK['p3']),
                      p2=sh(m2, a2, F['p2'], SHRINK['p2']), ftm=t['FTM'], fta=t['FTA'], fg3m=t['FG3M'], fg3a=t['FG3A'],
                      w3=t['FG3A'] / g + .3, w2=a2 / g + .5, wft=t['FTA'] / g + .5, wreb=(t['OREB'] + t['DREB']) / g + .5,
                      pf=sit['box'][side].get(p, {}).get('PF', 0))
    return out


def defense_factor(allowed, F):
    """How well opponents shoot against a team, as a multiplier; half weight, pulled toward 1 (no schedule adjustment)."""
    r = {}
    for k, m, a, lg in (('p3', allowed['FG3M'], allowed['FG3A'], F['p3']),
                        ('p2', allowed['FGM'] - allowed['FG3M'], allowed['FGA'] - allowed['FG3A'], F['p2'])):
        r[k] = 1 + .5 * (((m + lg * 300) / (a + 300)) / lg - 1)
    return r


# ---------------------------------------------------------------------------------------------- one simulated finish
class Sim:
    """Plays the rest of the game one possession at a time."""

    def __init__(self, F, sit, pl, dfac=None, opp_foul_start=35, within=3, within_clock=35):
        self.F, self.sit, self.pl = F, sit, pl
        self.dfac = dfac or [dict(p3=1, p2=1), dict(p3=1, p2=1)]
        self.opp_start, self.within, self.within_clock = opp_foul_start, within, within_clock
        self.ctx = {}
        base = defaultdict(Counter)
        for k, v in F['tr'].items():
            base[k.split('_')[0]].update(v)
        for k in F['dur']:
            v, g = F['tr'][k], base[k.split('_')[0]]
            n = v['n']
            s3, s2 = v.get('M3', 0) + v.get('X3', 0), v.get('M2', 0) + v.get('X2', 0)
            miss = g['X3'] + g['X2']
            # make rates late v the league's all-game rates, pooled over the clock and pulled toward 1
            m3 = ((g['M3'] + F['p3'] * 100) / (g['M3'] + g['X3'] + 100)) / F['p3']
            m2 = ((g['M2'] + F['p2'] * 100) / (g['M2'] + g['X2'] + 100)) / F['p2']
            self.ctx[k] = dict(dur=F['dur'][k], to=v.get('TO', 0) / n, ft=v.get('FT', 0) / n, three=s3 / max(1, s3 + s2),
                               m3=m3, m2=m2, a1=g['A1'] / max(1, g['M2'] + g['M3']), orb=min(.4, g['OR'] / max(1, miss)))
        p = F['tr']['press']
        self.p_to, self.p_lay = p['TO'] / p['n'], p['LAY'] / p['n']
        self.foul_t = F['foul_t']
        self.cum = {}

    def _pick(self, r, side, five, w):
        ps = five[side]
        ws = [self.pl[side][p][w] for p in ps]
        return r.choices(ps, ws)[0]

    def run(self, r, start, target=None, state=None, log=None, mult=None, quick=False, guard_first=False):
        """One finish. `start`: we foul on purpose once the clock is at or under this many seconds (and we trail).
        `target`: name of the man we try to foul. `quick`: down 4 or more we play every trip at the pace and shot mix
        trailing teams use in the last 30 seconds (first good look, mostly threes). `guard_first`: guard the trip going on now and start fouling on the next one.
        Returns the result and a few counts."""
        st = state or self.sit
        t, score, ball = float(st['sec']), list(st['score']), st['ball']
        tf = [st['tf'][0] + st['off_fouls'][0], st['tf'][1] + st['off_fouls'][1]]
        five = [list(x) for x in st['five']]
        pf = [{p: v['pf'] for p, v in s.items()} for s in self.pl]
        mu = mult or {}
        k_ft, k_3 = mu.get('their_ft', 1), mu.get('our_3', 1)
        S = dict(their_fta=0, their_ftm=0, our_3a=0, our_3m=0, our_to=0, their_to=0, our_poss=0, best=score[0] - score[1],
                 fouls=0, close=False)
        per = st['period']
        ot = 0

        def say(side, txt):
            if log is not None:
                log.append((per, t, side, txt, tuple(score)))

        def commit(side, how):                                    # a foul by `side`
            tf[side] += 1
            c = min(five[side], key=lambda p: (pf[side].get(p, 0), r.random()))
            pf[side][c] = pf[side].get(c, 0) + 1
            say(side, f'{c} {how}')
            if pf[side][c] >= 5:
                bench = [p for p in self.pl[side] if p not in five[side] and pf[side].get(p, 0) < 5]
                if bench:
                    n = max(bench, key=lambda p: self.pl[side][p]['w2'] + self.pl[side][p]['w3'])
                    five[side][five[side].index(c)] = n
                    say(side, f'{c} fouls out; {n} in')
            return c

        def fts(side, p, n, oneone=False):                        # free throws; True if the last one went in
            ok, i = True, 0
            while i < n:
                i += 1
                ok = r.random() < self.pl[side][p]['ft'] * (k_ft if side else 1)
                score[side] += ok
                if side:
                    S['their_fta'] += 1; S['their_ftm'] += ok
                say(side, f'{p} {"makes" if ok else "misses"} free throw ({i} of {n}{", one-and-one" if oneone else ""})')
                if oneone and i == 1 and not ok:
                    return False
            return ok

        def loose(side):                                          # rebound of a missed last free throw
            if r.random() < self.F['ftorb']:
                say(side, f'{self._pick(r, side, five, "wreb")} offensive rebound')
                return side
            say(1 - side, f'{self._pick(r, 1 - side, five, "wreb")} defensive rebound')
            return 1 - side

        while True:
            if t <= 0:
                if score[0] != score[1]:
                    break
                ot += 1
                per, t, ball = ('OT' if ot == 1 else f'{ot}OT'), 300., r.randrange(2)
                start = min(start, 45)
                say(ball, f'Overtime, tied at {score[0]}')
            de = 1 - ball
            m = score[ball] - score[de]
            S['best'] = max(S['best'], score[0] - score[1])
            if score[0] - score[1] >= -3 and ball == 0 and t > 5:
                S['close'] = True
            if 't1' not in S and ball != st['ball']:
                S['t1'] = (st['sec'] - t, score[st['ball']] - st['score'][st['ball']])
            lim = start if de == 0 else self.opp_start
            if guard_first and de == 0 and 't1' not in S:
                lim = -1
            if m > 0 and t <= lim and (m > self.within or t <= self.within_clock):
                # ------------- the defense fouls on purpose
                dt = r.choice(self.foul_t) + r.random()
                if dt >= t:
                    t = 0
                    continue
                t -= dt
                x = r.random()
                if x < self.p_to:
                    S['their_to' if ball else 'our_to'] += 1
                    say(ball, f'{self._pick(r, ball, five, "w2")} turnover before the foul')
                    ball = de
                    continue
                if x < self.p_to + self.p_lay:
                    score[ball] += 2
                    say(ball, f'{self._pick(r, ball, five, "w2")} gets behind the pressure and scores')
                    ball = de
                    continue
                p = self._pick(r, ball, five, 'wft')
                if target and ball == 1 and target in five[1] and r.random() < .6:
                    p = target
                S['fouls'] += de == 0
                commit(de, f'fouls {p} to stop the clock')
                if tf[de] < 7:
                    continue
                if not fts(ball, p, 2, tf[de] < 10):
                    ball = loose(ball)
                    t -= min(t, 1 + r.random())
                else:
                    ball = de
                continue
            # ----------------- a normal possession
            key = 'hold' if m > 0 else ('far' if m <= -4 else 'close') + ('_a' if t > 60 else '_b' if t > 30 else '_c')
            if quick and ball == 0 and key.startswith('far'):
                key = 'far_c'
            C = self.ctx[key]
            S['our_poss'] += ball == 0
            d = r.choice(C['dur']) + r.random()
            if m > 0 and d >= t:                                  # the leader runs it out
                t = 0
                continue
            rush = d >= t
            t = t - d if not rush else min(t, .5 * r.random())
            x = r.random()
            if x < C['to']:
                S['their_to' if ball else 'our_to'] += 1
                say(ball, f'{self._pick(r, ball, five, "w2")} turnover')
                ball = de
                if rush:
                    t = 0
                continue
            if x < C['to'] + C['ft'] and not rush:
                p = self._pick(r, ball, five, 'wft')
                commit(de, f'fouls {p}')
                shooting = r.random() < .7
                if not shooting and tf[de] < 7:
                    continue
                if fts(ball, p, 2, (not shooting) and tf[de] < 10):
                    ball = de
                else:
                    ball = loose(ball)
                    t -= min(t, 1 + r.random())
                continue
            while True:
                m = score[ball] - score[de]
                want3 = .9 if (-9 <= m <= -3 and t <= 12) else C['three']
                three = r.random() < want3
                p = self._pick(r, ball, five, 'w3' if three else 'w2')
                q = self.pl[ball][p]['p3' if three else 'p2'] * C['m3' if three else 'm2'] * self.dfac[de]['p3' if three else 'p2']
                if three and ball == 0:
                    q *= k_3
                if rush:
                    q *= .6
                made = r.random() < q
                if ball == 0 and three:
                    S['our_3a'] += 1; S['our_3m'] += made
                if made:
                    score[ball] += 3 if three else 2
                    say(ball, f'{p} makes a {"three" if three else "two"}')
                    if r.random() < (C['a1'] if not three else C['a1'] / 4) and not rush:
                        commit(de, f'fouls {p} on the shot')
                        if not fts(ball, p, 1):
                            ball = loose(ball)
                            break
                    ball = de
                    break
                say(ball, f'{p} misses a {"three" if three else "two"}')
                t -= min(t, 1 + 2 * r.random())
                if t <= 0:
                    break
                if r.random() < C['orb']:
                    say(ball, f'{self._pick(r, ball, five, "wreb")} offensive rebound')
                    t -= min(t, 1 + 5 * r.random())
                    if t <= 0:
                        break
                    continue
                say(de, f'{self._pick(r, de, five, "wreb")} defensive rebound')
                ball = de
                break
        S.setdefault('t1', (st['sec'], score[st['ball']] - st['score'][st['ball']]))
        S.update(margin=score[0] - score[1], win=score[0] > score[1], ot=ot > 0, score=tuple(score))
        return S

    def study(self, n, start, seed=1, **kw):
        """n finishes under one plan."""
        r = random.Random(seed)
        return [self.run(r, start, **kw) for _ in range(n)]


def summary(R):
    n = len(R)
    w = sum(x['win'] for x in R) / n
    ms = sorted(x['margin'] for x in R)
    return dict(n=n, win=w, se=math.sqrt(max(w * (1 - w), 1 / n) / n), ot=sum(x['ot'] for x in R) / n,
                close=sum(x['close'] for x in R) / n, med=ms[n // 2], mean=sum(ms) / n, p10=ms[n // 10], p90=ms[-n // 10],
                blow=sum(m <= -10 for m in ms) / n, one=sum(-3 <= m for m in ms) / n, margins=Counter(ms))


def backtest(F, lead=(4, 12), sec=(60, 150), n=300, seed=7, foul_start=60):
    """Average D-III teams played out from every REAL late state on file (the leader has the ball), against what
    really happened. One state a game, so a game is never counted twice."""
    seen, C = set(), []
    for m, t, fin, g in F['cases']:
        if lead[0] <= m <= lead[1] and sec[0] <= t <= sec[1] and g not in seen:
            seen.add(g); C.append((m, t, fin))
    avg = dict(ft=F['ft'], p3=F['p3'], p2=F['p2'], w3=1, w2=1, wft=1, wreb=1, pf=2)
    pl = [{f'{s}{i}': dict(avg) for i in range(5)} for s in 'AB']
    r = random.Random(seed)
    real, mod = Counter(), Counter()
    for m, t, fin in C:
        sit = dict(period='H2', sec=t, score=[60, 60 + m], ball=1, tf=[7, 7], off_fouls=[0, 0], five=[list(pl[0]), list(pl[1])])
        S = Sim(F, sit, pl)
        real['tie'] += fin <= 0; real['one'] += fin <= 3; real['sum'] += fin - m; real['win'] += fin < 0
        for _ in range(n):
            x = S.run(r, foul_start)
            mod['tie'] += x['margin'] > 0 or x['ot']; mod['win'] += x['win']
            mod['one'] += x['margin'] >= -3 or x['ot']; mod['sum'] += (0 if x['ot'] else -x['margin']) - m
    k = len(C)
    return dict(n=k, real={a: v / k for a, v in real.items()}, model={a: v / k / n for a, v in mod.items()})


# ---------------------------------------------------------------------------------------------- the whole study
def find_game(game, dirs):
    """A path, or words like "12/30/26 St. Norbert": the saved play-by-play whose name has the date and the words."""
    if os.path.exists(game):
        return game
    m = re.search(r'(\d+)/(\d+)/(\d+)', game)
    date = f'{int(m[1])}_{int(m[2])}_{m[3][-2:]} ' if m else ''
    words = _norm(re.sub(r'\d+/\d+/\d+', '', game)).split()
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(d, '*_pbp.html')))[::-1]:
            b = os.path.basename(f)
            if b.startswith(date) and all(w in _norm(b) for w in words):
                return f
    raise FileNotFoundError(f'No saved play-by-play matches {game!r}. Open the game on FastScout, click Play By Play, save the '
                            f'page (Ctrl+S) into {dirs[0]} as "<m_d_yy> <Away> @ <Home>_pbp.html", and run again.')


def clk(t):
    t = max(0, t)
    return f'{int(t) // 60}:{int(t) % 60:02d}'


SIDE_MAX = 20000                                  # caps that keep a run to a few minutes


def _side_n(n):                                                    # finishes for the smaller tables
    return max(2000, min(n // 2, SIDE_MAX))


def stints(ev, side):
    """Our fives in order: dicts with period, t0, t1, five, us / them points, score at both ends, who came in and out."""
    out = []
    for per in [p for p in dict.fromkeys(e[0] for e in ev)]:
        E = [e for e in ev if e[0] == per]
        first = {}
        for e in E:
            if e[2] == side and e[4]:
                first.setdefault(e[4], e[3])
        on = {p for p, k in first.items() if k != 'IN'}
        k0 = ev.index(E[0])
        s0 = _sc(ev[k0 - 1][6]) if k0 else [0, 0]
        t0, i, came = (1200 if per[0] == 'H' else 300), 0, ([], [])
        while i < len(E):
            j = i
            while j < len(E) and E[j][1] == E[i][1]:
                j += 1
            subs = [e for e in E[i:j] if e[2] == side and e[3] in ('IN', 'OUT')]
            if subs or j == len(E):
                s1 = _sc(E[j - 1][6])
                t1 = E[i][1] if subs else 0
                if t0 > t1:
                    out.append(dict(per=per, t0=t0, t1=t1, five=frozenset(on), us=s1[side] - s0[side], them=s1[1 - side] - s0[1 - side],
                                    a=(s0[side], s0[1 - side]), b=(s1[side], s1[1 - side]), out=came[0], into=came[1]))
                came = ([e[4] for e in subs if e[3] == 'OUT'], [e[4] for e in subs if e[3] == 'IN'])
                on = (on - set(came[0])) | set(came[1])
                t0, s0 = t1, s1
            i = j
    return out


def coach_levers(game, our_team, F, season, input_dir, before_date, brief=None):
    """What the coach could have changed that moved the score most. Hindsight, from the play-by-play: (1) the substitution
    stretch that cost most, (2) the best five that was broken up, (3) their best shooter getting loose. Ranked by points."""
    us = 0 if _same_team(game['teams'][0], our_team) else 1
    ev = [e for e in game['ev'] if e[0] in ('H1', 'H2')]
    ST = stints(ev, us)
    top = sorted(season[0][0], key=lambda p: -season[0][0][p]['PTS'])
    played = {e[4] for e in ev if e[2] == us}
    top = [p for p in top if p in played][:4]
    left = lambda s, k: s[k] + (1200 if s['per'] == 'H1' else 0)
    L = []
    # (1)
    w = min(ST, key=lambda s: s['us'] - s['them'])
    if w['us'] - w['them'] <= -4:
        since = {}
        for p in top:
            if p not in w['five']:
                o = [s for s in ST if left(s, 't0') > left(w, 't0') and p in s['five']]
                since[p] = (o[-1]['per'], o[-1]['t1']) if o else None
        inside = [e for e in ev if e[0] == w['per'] and w['t1'] < e[1] < w['t0']]
        run, best, prev, st = 0, (0, None, None), list(w['a']), None
        for e in inside + [e for e in ev if e[0] == w['per'] and e[1] == w['t1']]:
            sc = _sc(e[6]); sc = sc if us == 0 else sc[::-1]
            if sc[0] > prev[0]:
                run = 0
            elif sc[1] > prev[1]:
                st = e[1] if run == 0 else st
                run += sc[1] - prev[1]
                if run > best[0]:
                    best = (run, st, e[1])
            prev = sc
        ses = [Counter(), Counter()]                               # season: with / without our top scorer, games within 10
        fives, n_sea = 0, 0
        for f in glob.glob(os.path.join(input_dir, '*_pbp.html')):
            m = re.match(r'(\d+)_(\d+)_(\d+) (.*?)_pbp', os.path.basename(f))
            if not m or 'EXH' in m[4] or (2000 + int(m[3]), int(m[1]), int(m[2])) >= before_date or _norm(our_team).split()[-1] not in _norm(m[4]):
                continue
            g = read_pbp(f)
            sd = [i for i in (0, 1) if g and _same_team(g['teams'][i], our_team)]
            if not sd:
                continue
            n_sea += 1
            S2 = stints([e for e in g['ev'] if e[0] in ('H1', 'H2')], sd[0])
            fives += sum(s['five'] == w['five'] for s in S2)
            fin = _sc(g['ev'][-1][6])
            if abs(fin[0] - fin[1]) <= 10:
                for s in S2:
                    if len(s['five']) == 5:
                        ses[top[0] not in s['five']].update(sec=s['t0'] - s['t1'], pm=s['us'] - s['them'])
        now = [Counter(), Counter()]
        for s in ST:
            now[top[0] not in s['five']].update(sec=s['t0'] - s['t1'], pm=s['us'] - s['them'])
        L.append(dict(kind='bench', pts=w['them'] - w['us'], st=w, top=top, since=since, run=best, fives=fives, n_sea=n_sea, ses=ses, now=now,
                      dead=any(e[3] in ('PF', 'OF', 'TMO', 'TV') for e in inside), left=left(w, 't1')))
    # (2)
    good = [s for s in ST if s['us'] - s['them'] >= 4 and s['t0'] - s['t1'] >= 120 and s['t1'] >= 300]
    cand = []
    for b in good:
        nx = [s for s in ST if s['per'] == b['per'] and s['t0'] <= b['t1']]
        if any(s['five'] == b['five'] for s in nx):
            continue
        end = b['t1'] - 300
        sc = b['b']
        for e in ev:
            if e[0] == b['per'] and e[1] >= end:
                sc = _sc(e[6]) if us == 0 else _sc(e[6])[::-1]
        us5, th5 = sc[0] - b['b'][0], sc[1] - b['b'][1]
        if th5 - us5 >= 4:
            did, aft = [{}, {}], [{}, {}]
            for e in ev:
                if e[0] == b['per'] and b['t1'] < e[1] <= b['t0'] or (e[0] == b['per'] and e[1] == b['t1'] and e[3] in ('FT0', 'FT1')):
                    if e[1] < b['t0']:
                        _tally(did, e)
                elif e[0] == b['per'] and end <= e[1] < b['t1']:
                    _tally(aft, e)
            o = nx[0]['out'] if nx else []
            rest = {}
            for p in o:                                            # how long he had been on the floor, and when he came back
                t0 = b['t0']
                for q in [q for q in ST if q['per'] == b['per'] and q['t0'] > b['t1']][::-1]:
                    if p not in q['five']:
                        break
                    t0 = q['t0']
                bk = [q['t0'] for q in nx if p in q['five']]
                rest[p] = (t0 - b['t1'], bk[0] if bk else None)
            cand.append(dict(kind='broke', pts=th5 - us5, st=b, us5=us5, th5=th5, next=nx[0] if nx else None, did=did[us], aft=aft[us], rest=rest))
    if cand:
        L.append(max(cand, key=lambda c: c['pts']))
    # (3)
    txt = ''
    if brief and os.path.exists(brief):
        txt = re.sub(r'\s+', ' ', _h.unescape(re.sub(r'<(style|script).*?</\1>|<[^>]+>', ' ', open(brief, encoding='utf-8').read(), flags=re.S)))
    best = None
    for p, t in season[1][0].items():
        if t['FG3A'] < 30 or t['FG3M'] / t['FG3A'] < .37:
            continue
        mk = [e for e in ev if e[2] == 1 - us and e[4] == p and e[3] == 'M3']
        for a, b in zip(mk, mk[1:]):
            if a[0] == b[0] and a[1] - b[1] <= 120:
                n = [e for e in mk if e[0] == a[0] and a[1] >= e[1] >= a[1] - 120]
                if not best or len(n) > best['n']:
                    pre = ev[ev.index(a) - 1]
                    c0 = _sc(pre[6]); c1 = _sc(n[-1][6])
                    said = re.search(re.escape(_surname(p)) + r":[^:]{0,40}[Tt]hree.{0,900}?close out hard and don't help off him", txt)
                    ast = sum(any(q[3] == 'AST' and q[2] == 1 - us and q[:2] == e[:2] for q in ev) for e in n)
                    orb = sum(any(q[3] == 'OR' and q[2] == 1 - us and q[0] == e[0] and 0 <= q[1] - e[1] <= 15 for q in ev) for e in n)
                    all3 = [e[3] == 'M3' for e in ev if e[2] == 1 - us and e[4] == p and e[3] in ('M3', 'X3')]
                    best = dict(ast=ast, orb=orb, all3=(sum(all3), len(all3)), kind='shooter', pts=3 * len(n), n=len(n), p=p, t0=a[1], t1=n[-1][1], per=a[0], a=c0 if us == 0 else c0[::-1],
                                b=c1 if us == 0 else c1[::-1], m=t['FG3M'], att=t['FG3A'], said=bool(said),
                                tmo=any(e[3] == 'TMO' and e[2] == us and e[0] == a[0] and a[1] <= e[1] <= a[1] + 30 for e in ev))
    if best:
        L.append(best)
    return sorted(L, key=lambda x: -x['pts'])[:3]


def _coach_html(D):
    """The section at the bottom of the report: the list, then only the first one explained."""
    L, F, e = D.get('coach') or [], D['F'], _h.escape
    if not L:
        return ''
    half = lambda per: 'in the first half' if per == 'H1' else 'in the second half'
    names = lambda ps: (lambda q: q[0] if len(q) == 1 else ', '.join(q[:-1]) + ' and ' + q[-1])([_surname(p) for p in ps]) if ps else ''
    sp = lambda m: 'tied' if m == 0 else f'up {m}' if m > 0 else f'down {-m}'

    def worth(real, even, t, per, what, last='Even'):
        sec = t + (1200 if per == 'H1' else 0)
        mid = round((real + even) / 2)
        row = lambda lab, m, c='': f'<tr{c}><td>{lab}</td><td>{sp(m)}</td><td>{_pc(lead_chance(F, m, sec))}</td></tr>'
        return (f'<p><b>What it was worth</b>, for two even teams with {clk(t)} left {half(per)}:</p><div class="tw"><table><thead><tr><th>If {what} went</th><th>We would be</th><th>Chance to win</th></tr></thead><tbody>'
                + row('The way it did', real, ' class="sum"') + (row('Half as badly', mid) if last == 'Even' else '') + row(last, even) + '</tbody></table></div>'
                )
    H = ['<h2>What we could have changed most</h2><p>This looks at the whole game, not just the end. We ranked coaching choices by how many points they cost on the scoreboard. Open each one for the reasons.</p>']
    n_ = 0
    for x in L:
        n_ += 1
        s = x.get('st')
        if x['kind'] == 'bench':
            sat = [p for p in x['top'] if p not in s['five']]
            who = 'all four of our top scorers' if len(sat) == 4 else names(sat)
            H.append(f'<div class="card key lev"><p>{n_}. <b>{"Do not sit " + who + " at the same time" if len(sat) >= 2 else "Change that five sooner"}.</b> From {clk(s["t0"])} to {clk(s["t1"])} {half(s["per"])} we were outscored {s["them"]}-{s["us"]}.</p>')
        elif x['kind'] == 'broke':
            o = x['next']['out'] if x['next'] else []
            H.append(f'<div class="card key lev"><p>{n_}. <b>Stay with the five that {"got us back in it" if s["a"][0] < s["a"][1] else "was working"}.</b> {names(sorted(s["five"]))} won their stretch {s["us"]}-{s["them"]} and made it {s["b"][0]}-{s["b"][1]}. {names(o) + " came out" if o else "We changed the group"} at {clk(s["t1"])} {half(s["per"])}, that five never came back, and we were outscored {x["th5"]}-{x["us5"]} over the next five minutes.</p>')
        else:
            H.append(f'<div class="card key lev"><p>{n_}. <b>Do not lose {e(_surname(x["p"]))} at the three-point line.</b> He hit {x["n"]} threes in {x["t0"] - x["t1"]} seconds{", the first right after our timeout," if x["tmo"] else ""} to turn {x["a"][0]}-{x["a"][1]} into {x["b"][0]}-{x["b"][1]} {half(x["per"])}. He came in shooting {100 * x["m"] / x["att"]:.0f}% ({x["m"]}-{x["att"]}).{" Our brief said to close out hard and not help off him." if x["said"] else ""}</p>')
        H.append('<details><summary>Why</summary>')
        if x['kind'] == 'bench':
            s = x['st']; star = _surname(x['top'][0])
            sat = [p for p in x['top'] if p not in s['five']]
            out = [p for p in sat if p in s['out']]
            rest = [p for p in sat if p not in s['out'] and x['since'].get(p) and x['since'][p][0] == s['per']]
            lead = s['a'][0] - s['a'][1]
            final = D['final'][0] - D['final'][1]
            t = f'<p>We {"led" if lead > 0 else "trailed" if lead < 0 else "were tied"} {s["a"][0]}-{s["a"][1]}'
            t += f' when {names(out)} came out' if out else ''
            t += f'. {names(rest)} {"were" if len(rest) > 1 else "was"} already sitting' if rest else ''
            t += f'. That left {names(sorted(s["five"]))}'
            t += f', a five that had not played together in our {x["n_sea"]} earlier games on file' if x['fives'] == 0 and x['n_sea'] >= 3 else ''
            t += f'. By {clk(s["t1"])} it was {s["b"][0]}-{s["b"][1]}'
            t += f', and {x["run"][0]} of their points came in a row' if x['run'][0] >= 7 else ''
            t += f'. We lost the stretch by {x["pts"]}' + (f' and the game by {-final}.' if final < 0 else '.')
            H.append(t + '</p>')
            n1, n0 = x['now'][1], x['now'][0]
            c1, c0 = x['ses'][1] + Counter(), x['ses'][0]
            sg = lambda v: f'+{v}' if v > 0 else str(v)
            if star and x['top'][0] not in s['five'] and n1['sec']:
                H.append(f'<p><b>It fits what we have seen.</b> We were {sg(n0["pm"])} in this game with {star} on the floor and {sg(n1["pm"])} in the {n1["sec"] / 60:.0f} minutes he sat.'
                         + (f' In our earlier games decided by 10 or less, we are {sg(c0["pm"])} in {c0["sec"] / 60:.0f} minutes with him and {sg(x["ses"][1]["pm"])} in {x["ses"][1]["sec"] / 60:.0f} minutes without him.' if x['ses'][1]['sec'] >= 600 else '') + '</p>')
            do = '<p><b>What to do instead:</b> '
            if rest and out:
                do += 'bring in ' + ' and '.join(f'{_surname(p)} (out since {clk(x["since"][p][1])})' for p in rest) + f' when {names(out)} {"come" if len(out) > 1 else "comes"} out, so at least two scorers are always on the floor. '
            else:
                do += 'keep at least two of our top scorers on the floor at all times. ' if len(sat) >= 3 else 'change that group or call timeout sooner once the run starts. '
            if not x['dead'] and x['run'][0] >= 7:
                do += 'Play never stopped during that stretch, so once the run started, a timeout was the only sure way to get them back in. '
            r1, r0 = F['runs']['timeout'], F['runs']['none']
            if r1[0] >= 50 and r1[1] - r0[1] < .75:
                do += f'The timeout alone is not the fix: after a 7-0 run in our saved D-III games, teams that called one did no better over the next 3 minutes than teams that did not ({r1[0]} with, {r0[0]} without).'
            H.append(do + '</p>')
            H.append(worth(s['b'][0] - s['b'][1], lead, s['t1'], s['per'], 'that stretch'))
        elif x['kind'] == 'broke':
            s = x['st']; o, i = (x['next']['out'], x['next']['into']) if x['next'] else ([], [])
            did = sorted((p for p in x['did'] if x['did'][p]['PTS'] or x['did'][p]['AST'] >= 2), key=lambda p: -x['did'][p]['PTS'])
            line = lambda b: ' and '.join(z for z in (f'{b["PTS"]} points' if b['PTS'] > 1 else '1 point' if b['PTS'] else '', f'{b["AST"]} assists' if b['AST'] > 1 else '') if z)
            tot = sum(x['did'].values(), Counter()); af = sum(x['aft'].values(), Counter())
            H.append(f'<p><b>What was working:</b> from {clk(s["t0"])} to {clk(s["t1"])} we made {tot["FGM"]} of {tot["FGA"]} shots. ' + '. '.join(f'{_surname(p)} had {line(x["did"][p])}' for p in did) + '.</p>')
            t = f'<p><b>What changed:</b> {names(o)} came out for {names(i)}. ' if o and i else '<p><b>What changed:</b> '
            H.append(t + f'Over the next five minutes we made {af["FGM"]} of {af["FGA"]} shots and {af["FTM"]} of {af["FTA"]} free throws, and were outscored {x["th5"]}-{x["us5"]}.</p>')
            long = [(p, r) for p, r in x['rest'].items() if r[0] >= 480]
            t = '<p><b>What to do instead:</b> '
            if long:
                p, r = max(long, key=lambda z: z[1][0])
                t += f'{_surname(p)} had played {r[0] // 60} minutes straight, so a short rest made sense. ' + (f'He was back at {clk(r[1])}, but with a different group. Put the same four back out with him.' if r[1] else 'Bring him back with the same four.')
            else:
                t += 'leave the group in until the next media timeout, or bring it back within a couple of minutes.'
            H.append(t + '</p>')
            m = s['b'][0] - s['b'][1]
            H.append(worth(m - x['pts'], m, s['t1'] - 300, s['per'], 'those five minutes'))
        else:
            who = e(_surname(x['p'])); num = {1: 'one', 2: 'two', 3: 'three', 4: 'four'}
            H.append(f'<p><b>Why him:</b> he came in making {100 * x["m"] / x["att"]:.0f}% of his threes, against {100 * F["p3"]:.0f}% for D-III players in our saved games. He finished {x["all3"][0]} of {x["all3"][1]}.</p>')
            bits = []
            if x['ast'] == x['n']:
                bits.append(('both' if x['n'] == 2 else 'all') + ' came off a pass')
            if x['orb']:
                bits.append(f'{num.get(x["orb"], x["orb"])} came right after they got an offensive rebound')
            if bits:
                H.append(f'<p><b>How he got them:</b> {", and ".join(bits)}. Check the film for who left him or got there late.</p>')
            H.append('<p><b>What to do instead:</b> give one defender the job of staying attached to him with no help duty.' + (' On an offensive rebound, find him before the ball.' if x['orb'] else '') + (' Name that defender in the timeout.' if x['tmo'] else '') + '</p>')
            H.append(worth(x['b'][0] - x['b'][1], x['a'][0] - x['a'][1], x['t1'], x['per'], 'that stretch', 'Without those threes'))
        H.append('</details></div>')
    return ''.join(H)


def _work(S, seed, a, b, kw, wins_only):
    r, out, w = random.Random(), [], 0
    for i in range(a, b):
        r.seed(seed * 1000003 + i)
        q = S.run(r, **kw)
        if wins_only:
            w += q['win']
        else:
            out.append(q)
    return w if wins_only else out


def run_study(game_path, our_team, period, clock, plans, input_dirs, sim_dir, n=100000, change=None, brief=None, seed=2026, cores=None):
    """Every number the report prints. `plans`: [(name, settings for Sim.run)]; the FIRST plan is what really happened."""
    F = league_facts(input_dirs, os.path.join(sim_dir, '_league_late_game.json'))
    g = read_pbp(game_path)
    sit = situation(g, period, clock, our_team)
    sit.update(change or {})
    m = re.match(r'(\d+)_(\d+)_(\d+)', os.path.basename(game_path))
    date = (2000 + int(m[3]), int(m[1]), int(m[2])) if m else (9999, 1, 1)
    extra = os.path.join(sim_dir, 'extra_box.csv')
    sea = [season_lines(t, input_dirs[-1], date, extra) for t in sit['teams']]
    pl = [players(sit, sea[i][0], F, i) for i in (0, 1)]
    df = [defense_factor(sea[i][1], F) for i in (0, 1)]
    S = Sim(F, sit, pl, df)
    r = random.Random(seed)

    try:                                                           # several processor cores, when the computer allows it
        import multiprocessing as mp
        cores = cores or max(1, min(6, (os.cpu_count() or 2) - 1))
        pool = mp.Pool(cores) if cores > 1 else None
    except Exception as ex:
        print(f'(running on one core: {ex})')
        cores, pool = 1, None

    def study(k, wins_only=False, **kw):
        if pool is None:
            return _work(S, seed, 0, k, kw, wins_only)
        cut = [round(j * k / cores) for j in range(cores + 1)]
        parts = pool.starmap(_work, [(S, seed, a, b, kw, wins_only) for a, b in zip(cut, cut[1:])])
        return sum(parts) if wins_only else [q for p in parts for q in p]

    D = dict(F=F, sit=sit, season=sea, pl=pl, plans=[], date=date, n=n, path=game_path)
    for name, kw in plans:
        R = study(n, **kw)
        x = summary(R)
        W = [q for q in R if q['win']]
        avg = lambda Q, k: sum(q[k] for q in Q) / max(1, len(Q))
        KS = ('their_fta', 'their_ftm', 'our_3a', 'our_3m', 'their_to', 'our_to', 'our_poss', 'fouls')
        x.update(name=name, kw=kw, all={k: avg(R, k) for k in KS}, won={k: avg(W, k) for k in KS}, nwon=len(W),
                 t1=sum(q['t1'][0] for q in R) / n, p1=sum(q['t1'][1] for q in R) / n, zero=sum(q['t1'][1] == 0 for q in R) / n)

        def replay(pool, target):                                 # the finish closest to the group's averages
            j = min(pool, key=lambda i: sum(abs(R[i][k] - target[k]) / (1 + target[k]) for k in KS))
            log = []
            r.seed(seed * 1000003 + j)
            end = S.run(r, log=log, **kw)
            return dict(log=log, score=end['score'])
        x['typical'] = replay([i for i in range(n) if R[i]['margin'] == x['med']], x['all'])
        reg = [i for i in range(n) if R[i]['win'] and not R[i]['ot']]
        x['comeback'] = replay(reg, x['won']) if reg else None
        D['plans'].append(x)
        print(f'{name}: wins {100 * x["win"]:.2f}% of {n:,} finishes')
    best = max(D['plans'][1:], key=lambda x: x['win'])
    D['best'] = best
    k = _side_n(n)
    # the rest of the real game, each time the ball changed hands
    D['real'] = []
    seen = set()
    for e in sit['after']:
        c = clk(e[1])
        if e[0] != period or c in seen or e[1] < 5 or e[1] >= sit['sec']:
            continue
        s2 = situation(g, period, c, our_team)
        if D['real'] and s2['ball'] == D['real'][-1]['ball'] and s2['score'] == D['real'][-1]['score']:
            continue
        seen.add(c)
        for i in (0, 1):
            for p in s2['five'][i]:
                pl[i].setdefault(p, players(s2, sea[i][0], F, i)[p])
        w = study(k, True, **{**best['kw'], 'guard_first': False}, state=s2) / k
        D['real'].append(dict(clock=c, score=s2['score'], ball=s2['ball'], win=w))
    # the same moment after each way that one trip could go
    D['after'] = []
    if sit['ball'] == 1:
        tb, ta = int(sit['sec'] - best['t1']), int(sit['sec'] - D['plans'][0]['t1'])
        f1 = [sit['tf'][0] + 1, sit['tf'][1]]
        for lab, t, p, tf in (('We foul, they make none', tb, 0, f1), ('We foul, they make one', tb, 1, f1), ('We foul, they make both', tb, 2, f1),
                              ('We guard and get a stop', ta, 0, sit['tf']), ('We guard, they score two', ta, 2, sit['tf'])):
            s2 = dict(sit, sec=t, score=[sit['score'][0], sit['score'][1] + p], ball=0, tf=tf)
            D['after'].append((lab, clk(t), tuple(s2['score']), study(k, True, **{**best['kw'], 'guard_first': False}, state=s2) / k))
    base1 = best['kw']
    D['target'] = []
    if sit['ball'] == 1:
        for p in sit['five'][1]:
            D['target'].append((p, study(k, True, **{**base1, 'target': p}) / k))
    if pool is not None:
        pool.close()
    D['back'] = backtest(F)
    lead = sit['score'][1] - sit['score'][0]
    near, done = [], set()
    for a, t, fin, gm in F['cases']:
        if abs(a - lead) <= 2 and abs(t - sit['sec']) <= 20 and gm not in done:
            done.add(gm); near.append(fin)
    D['coach'] = coach_levers(g, our_team, F, sea, input_dirs[-1], date, brief)
    fin = _sc(g['ev'][-1][6])
    D['final'] = fin if sit['left'] == 0 else fin[::-1]
    D['near'] = dict(n=len(near), tie=sum(x == 0 for x in near), won=sum(x < 0 for x in near))
    return D


# ---------------------------------------------------------------------------------------------- the report
_CSS = """
:root{--p:#4E2A84;--a:#7B4FC0;--b:#B07A1E;--l:#F0EDF5;--e:#e0e0e0;--t:#262730;--d:#5b5e66}
*{box-sizing:border-box}body{margin:0;padding:18px 16px 56px;background:#fff;color:var(--t);font:15px/1.5 Montserrat,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}
.page{max-width:1000px;margin:0 auto}h1{font-size:1.55rem;line-height:1.25;margin:0 0 4px;color:#fff}h2{font-size:1.08rem;color:var(--p);margin:30px 0 8px;border-top:3px solid var(--l);padding-top:14px}
h3{font-size:.92rem;margin:0 0 6px}.ban{background:#1a1a2e;color:#fff;border-radius:10px;padding:18px 20px}.ban p{margin:0;color:#d9d6e3;font-size:.88rem}
.row{display:flex;gap:12px;flex-wrap:wrap}.row>*{flex:1 1 280px;min-width:0}.row .pbp td,.row .pbp th{padding:5px 5px}.card{border:1px solid var(--e);border-radius:8px;padding:12px 14px}
.big{font-size:1.9rem;font-weight:800;line-height:1.15}.lab{font-weight:700;font-size:.86rem}.dim{color:var(--d);font-size:.82rem}.key{border-left:5px solid var(--a)}.key0{border-left:5px solid var(--b)}
.ans{background:var(--l);border-radius:8px;padding:14px 16px;margin:14px 0;font-size:1rem}.ans p{margin:0 0 8px}.ans p:last-child{margin:0}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.84rem}th{background:var(--p);color:#fff;text-align:right;padding:6px 8px;font-weight:700}td{border-bottom:1px solid var(--e);padding:6px 8px;text-align:right;vertical-align:top}
th:first-child,td:first-child{text-align:left}.pbp td,.pbp th{text-align:left}.pbp td{white-space:normal;font-size:.8rem}.pbp td:first-child,.pbp td:nth-child(2){white-space:nowrap;font-variant-numeric:tabular-nums}
.tw table:not(.pbp) td:not(:first-child){white-space:nowrap}.us td{background:#f6f3fb}.sum td{font-weight:800;background:var(--l)}details{margin:10px 0}summary{cursor:pointer;font-weight:700;color:var(--p)}
svg text{font-family:inherit;fill:var(--t)}.leg{display:flex;gap:18px;flex-wrap:wrap;font-size:.84rem;margin:4px 0}.leg i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.hi{background:#e6ddf5;font-weight:700}.how{border-top:3px solid var(--l);margin-top:30px;padding-top:14px}.how>summary h2{display:inline;border:0;margin:0;padding:0}.lev{margin:0 0 10px}.lev>p{margin:0 0 6px}.lev details{margin:0}ul{padding-left:1.15rem;margin:6px 0}li{margin:3px 0}
@media print{details{display:block}.card,table{break-inside:avoid}body{padding:0}}
"""


def _pc(w):
    return f'{100 * w:.0f}%' if w >= .0995 else f'{100 * w:.1f}%' if w >= .0005 else 'under 0.1%'


def _odds(w):
    if w <= 0:
        return 'none'
    x = 1 / w
    return f'about 1 in {x:.0f}' if x < 20 else f'about 1 in {5 * round(x / 5)}' if x < 100 else f'about 1 in {10 * round(x / 10):,}'


def _short(n):
    return n.split()[-1] if n else ''


def _pbp_table(rows, us, them):
    out = [f'<div class="tw"><table class="pbp"><thead><tr><th>Clock</th><th>Score</th><th>What happened</th></tr></thead><tbody>']
    for t, sc, side, txt in rows:
        out.append(f'<tr{" class=us" if side == 0 else ""}><td>{t}</td><td>{sc[0]}-{sc[1]}</td><td>{_h.escape(txt)}</td></tr>')
    return ''.join(out) + '</tbody></table></div>'


def _surname(n):
    w = n.split()
    return ' '.join(w[1:]) if len(w) > 1 else n


def _join(items):
    """[(player, kind, detail)] at one moment -> a short sentence or two; a trip to the line is one phrase."""
    out, i = [], 0
    while i < len(items):
        p, k, d = items[i]
        if k == 'ft':
            j, res = i, []
            while j < len(items) and items[j][1] == 'ft' and items[j][0] == p:
                res.append(items[j][2][0]); j += 1
            made, one = sum(res), items[i][2][1]
            out.append(f'{p} {"misses the front end" if one and not res[0] else f"makes {made} of {len(res)}"}{" (one-and-one)" if one else ""}')
            i = j
            continue
        out.append(f'{p} {d}'.strip())
        i += 1
    return '. '.join(out) + '.'


def _group(log):
    """The simulated log, one row per moment."""
    rows = []
    for per, t, side, txt, sc in log:
        c = ('' if per[0] == 'H' else per + ' ') + clk(t)
        m = re.match(r'(.*?) (makes|misses) free throw \((\d) of (\d)(, one-and-one)?\)', txt)
        if m:
            it = (_surname(m[1]), 'ft', (m[2] == 'makes', bool(m[5])))
        else:
            for n in _NAMES:
                txt = txt.replace(n, _surname(n))
            it = (txt, 'x', '')
        if rows and rows[-1][0] == c and (m or 'rebound' in txt or 'fouls out' in txt or 'on the shot' in txt):
            rows[-1][1] = sc; rows[-1][3].append(it)
        else:
            rows.append([c, sc, side, [it]])
    return [(c, sc, side, _join(it)) for c, sc, side, it in rows]


_NAMES = []


def _real_rows(sit):
    """The real rest of the game in the same short form."""
    word = dict(M2='makes a two', M3='makes a three', X2='misses a two', X3='misses a three', OR='offensive rebound', DR='defensive rebound',
                TO='turnover', STL='steal', BLK='block', AST='assist', PF='foul', OF='offensive foul', TMO='timeout')
    ev = [x for x in sit['after'] if x[3] in word or x[3] in ('FT0', 'FT1')]
    out, i = [], 0
    while i < len(ev):
        j = i
        while j < len(ev) and ev[j][:2] == ev[i][:2]:
            j += 1
        grp = sorted(ev[i:j], key=lambda r: r[5][0] if r[3] in ('FT0', 'FT1') and r[5] else 0)
        sc = _sc(ev[j - 1][6])
        c = ('' if ev[i][0][0] == 'H' else ev[i][0] + ' ') + clk(ev[i][1])
        out.append((c, tuple(sc if sit['left'] == 0 else sc[::-1]), grp[0][2],
                    _join([(_surname(g[4]) or ('We' if g[2] == 0 else 'They'), 'ft', (g[3] == 'FT1', False)) if g[3] in ('FT0', 'FT1')
                           else (_surname(g[4]) or ('Our' if g[2] == 0 else 'Their'), 'x', word[g[3]]) for g in grp])))
        i = j
    return out


def _hist(D):
    A, B = D['plans'][0], D['best']
    lo, hi = -20, 4
    val = lambda x, m: (sum(v for k, v in x['margins'].items() if (k <= lo if m == lo else k >= hi if m == hi else k == m))) / x['n']
    ms = [m for m in range(lo, hi + 1)]
    mx = max(max(val(A, m), val(B, m)) for m in ms)
    W, H, L, T = 960, 230, 34, 12
    bw = (W - L - 8) / len(ms)
    s = [f'<svg viewBox="0 0 {W} {H + 44}" role="img" aria-label="Final margins under each plan" style="width:100%;height:auto">']
    for g in (0, .05, .10, .15, .20):
        if g <= mx * 1.05:
            y = T + (H - T) * (1 - g / (mx * 1.08))
            s.append(f'<line x1="{L}" x2="{W}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e6e6e6"/><text x="{L - 6}" y="{y + 4:.1f}" font-size="12" text-anchor="end">{100 * g:.0f}%</text>')
    for i, m in enumerate(ms):
        for j, (x, c) in enumerate(((A, '#B07A1E'), (B, '#7B4FC0'))):
            v = val(x, m)
            h = (H - T) * v / (mx * 1.08)
            w = bw / 2 - 3
            s.append(f'<rect x="{L + i * bw + 2 + j * (w + 2):.1f}" y="{H - h:.1f}" width="{w:.1f}" height="{max(h, .5):.1f}" rx="2" fill="{c}"><title>{_h.escape(x["name"])}: {"win by" if m > 0 else "lose by"} {abs(m)}{"+" if m in (lo, hi) else ""}, {100 * v:.1f}% of finishes</title></rect>')
        if m % 2 == 0:
            s.append(f'<text x="{L + (i + .5) * bw:.1f}" y="{H + 17}" font-size="12" text-anchor="middle">{"+" if m > 0 else ""}{m}</text>')
    x0 = L + ms.index(0) * bw
    s.append(f'<line x1="{x0:.1f}" x2="{x0:.1f}" y1="{T}" y2="{H}" stroke="#262730" stroke-dasharray="4 3"/><text x="{x0 - 6:.1f}" y="{T + 12}" font-size="12" text-anchor="end">lose</text><text x="{x0 + 6:.1f}" y="{T + 12}" font-size="12">win</text>')
    s.append(f'<text x="{(W + L) / 2}" y="{H + 38}" font-size="12.5" text-anchor="middle">Our final margin (the end bars include everything beyond them)</text></svg>')
    return ''.join(s)


def write_report(D, out, us=None, them=None):
    _NAMES[:] = sorted({p for i in (0, 1) for p in D['pl'][i]}, key=len, reverse=True)
    sit, F, best, act = D['sit'], D['F'], D['best'], D['plans'][0]
    us, them = us or sit['teams'][0], them or sit['teams'][1]
    lead = sit['score'][1] - sit['score'][0]
    e = _h.escape
    final = _real_rows(sit)[-1][1] if sit['after'] else tuple(sit['score'])
    diff, se = best['win'] - act['win'], math.hypot(best['se'], act['se'])
    clear = abs(diff) > 2.5 * se
    H = []
    add = H.append
    q_bonus = lambda n: 'no free throws yet' if n < 7 else 'one-and-one' if n < 10 else 'two free throws'
    nxt = sit['tf'][0] + sit['off_fouls'][0] + 1
    y, mo, d = D['date']
    add(f'<div class="ban"><h1>What if we had started fouling at {sit["clock"]}?</h1><p>{e(us)} at {e(them)}, {mo}/{d}/{y}. We trailed {sit["score"][0]}-{sit["score"][1]} with {sit["clock"]} left and {e(them) if sit["ball"] else "we"} had the ball. Final: {final[0]}-{final[1]}.</p></div>')
    add('<div class="ans">')
    if clear and diff > 0 and diff < .5 * act['win'] and best['win'] < .1:
        add(f'<p><b>Fouling right away would have helped a little, but not enough to expect a different result.</b> It lifts our chance to win from {_odds(act["win"])} to {_odds(best["win"])}.</p>')
    elif clear and diff > 0:
        add(f'<p><b>Fouling right away was the better plan{", but the game was already very hard to win" if best["win"] < .05 else ""}.</b> It lifts our chance to win from {_odds(act["win"])} to {_odds(best["win"])}.</p>')
    elif clear:
        add(f'<p><b>What we did was the better plan.</b> Our chance was {_odds(act["win"])}; the best other plan was {_odds(best["win"])}.</p>')
    else:
        add(f'<p><b>The two plans come out about even.</b> Our chance was {_odds(act["win"])} either way.</p>')
    if D['real'] and sit['ball'] == 1 and D['real'][0]['ball'] == 0:
        q = D['real'][0]
        used = sit['sec'] - (int(q['clock'].split(':')[0]) * 60 + int(q['clock'].split(':')[1]))
        add(f'<p>The trip we guarded took {used} seconds and gave up {q["score"][1] - sit["score"][1]} points. After it, at {q["score"][0]}-{q["score"][1]} with {q["clock"]} left, our chance was {_odds(q["win"])}.' + next((f' If we foul and they make both, the score is the same, but there is {c} left and our chance is {_odds(w)}.' for lab, c, sc, w in D['after'] if sc == tuple(q['score']) and lab.startswith('We foul')), '') + '</p>')
    slow = [x for x in D['plans'][1:] if x['kw'].get('start') == best['kw'].get('start') and best['kw'].get('quick') and not x['kw'].get('quick')]
    if slow and best['win'] - slow[0]['win'] > 2.5 * math.hypot(best['se'], slow[0]['se']):
        add(f'<p><b>Fouling only helps if we also shoot quickly.</b> If we foul and then take our time on offense, the chance falls to {_odds(slow[0]["win"])}.</p>')
    nr = D['near']
    if nr['n'] >= 15:
        add(f'<p>Real games say the same. We have {nr["n"]} D-III games on file where the leader was up {max(1, lead - 2)} to {lead + 2} with the ball around this time. The trailing team won {nr["won"] or "none"} of them in regulation{" and forced overtime in " + str(nr["tie"]) if nr["tie"] else ""}.</p>')
    # CONFIRMED CHANGE (requested 12/31: add "Who to foul" "to the top section"; the sections "Our chance as the real
    # game went on", "For next time: when to start fouling" and "What would change the answer" are out)
    if D['target']:
        k = _side_n(D['n'])
        T = sorted(D['target'], key=lambda z: -z[1])
        spread = T[0][1] - T[-1][1]
        s = math.sqrt(2 * T[0][1] / k)
        fts = [D['pl'][1][p]['ft'] for p, _ in T]
        if spread < 3 * s:
            add(f'<p><b>Who to foul:</b> it barely mattered with this five. We expect all of them to shoot between {100 * min(fts):.0f}% and {100 * max(fts):.0f}%, so the quickest foul was the best foul.')
        else:
            add(f'<p><b>Who to foul:</b> {e(T[0][0])} was the best choice ({_pc(T[0][1])}); {e(T[-1][0])} was the worst ({_pc(T[-1][1])}).')
        none = [p for p, _ in T if not D['pl'][1][p]['fta']]
        if none:
            add(f' {e(" and ".join(none))} had not taken a free throw all season, so we used the D-III average for him.' if len(none) == 1 else f' {e(" and ".join(none))} had not taken a free throw all season, so we used the D-III average.')
        add('</p>')
    add('</div><div class="row">')
    for i, x in enumerate(D['plans']):
        add(f'<div class="card {"key" if i else "key0"}"><div class="lab">{e(x["name"])}</div><div class="big">{_pc(x["win"])}</div><div class="dim">chance to win, {_odds(x["win"])}<br>Usual finish: {"lose by " + str(-x["med"]) if x["med"] < 0 else "win by " + str(x["med"])}</div></div>')
    add(f'</div><p class="dim">Each plan was played out {D["n"]:,} times from the exact spot we were in.</p>')

    # the spot
    add(f'<h2>Where we were at {sit["clock"]}</h2><ul><li>{"They had" if sit["ball"] else "We had"} the ball, up {lead}.</li>' if sit['ball'] else f'<h2>Where we were at {sit["clock"]}</h2><ul><li>We had the ball, down {lead}.</li>')
    add(f'<li>We had {sit["tf"][0]} team fouls in the half. Our next foul was number {nxt}: <b>{q_bonus(nxt)}</b>.{" From number 10 on they shoot two every time." if 7 <= nxt < 10 else ""}</li>')
    add(f'<li>They had {sit["tf"][1]} team fouls{" plus " + str(sit["off_fouls"][1]) + " offensive" if sit["off_fouls"][1] else ""}. We had used {sit["tmo"][0]} timeouts, they had used {sit["tmo"][1]}.</li></ul>')

    def boxt(i, names, extra=True):
        o = ['<div class="tw"><table><thead><tr><th>Player</th><th>PTS</th><th>FG</th><th>3PT</th><th>FT</th><th>REB</th><th>AST</th><th>TO</th><th>PF</th>' + ('<th>Season FT</th>' if extra else '') + '</tr></thead><tbody>']
        for p in names:
            b = sit['box'][i].get(p, Counter()); v = D['pl'][i].get(p, {})
            o.append(f'<tr><td>{e(p)}</td><td>{b["PTS"]}</td><td>{b["FGM"]}-{b["FGA"]}</td><td>{b["FG3M"]}-{b["FG3A"]}</td><td>{b["FTM"]}-{b["FTA"]}</td><td>{b["OREB"] + b["DREB"]}</td><td>{b["AST"]}</td><td>{b["TO"]}</td><td>{b["PF"]}</td>'
                     + ((f'<td>{100 * v["ftm"] / v["fta"]:.0f}% ({v["ftm"]}-{v["fta"]})</td>' if v.get('fta') else '<td>none taken</td>') if extra else '') + '</tr>')
        return ''.join(o) + '</tbody></table></div>'
    pts = lambda i: sorted(sit['box'][i], key=lambda p: -sit['box'][i][p]['PTS'])
    add(f'<h3>{e(them)} on the floor</h3>' + boxt(1, sorted(sit['five'][1], key=lambda p: -sit['box'][1].get(p, Counter())['PTS'])))
    add(f'<h3 style="margin-top:14px">{e(us)} on the floor</h3>' + boxt(0, sorted(sit['five'][0], key=lambda p: -sit['box'][0].get(p, Counter())['PTS'])))
    add(f'<p class="dim">Lines are this game up to {sit["clock"]}. Season FT includes this game to that point.</p>')
    add(f'<details><summary>Everyone who had played by {sit["clock"]}</summary>' + ''.join(f'<h3 style="margin-top:10px">{e(n)}</h3>' + boxt(i, [p for p in pts(i) if p not in sit["five"][i]], False) for i, n in ((0, us), (1, them))) + '</details>')

    # the one trip
    if sit['ball'] == 1:
        real_t = D['real'][0] if D['real'] else None
        add('<h2>What fouling changes on that one trip</h2><div class="tw"><table><thead><tr><th>On that trip</th><th>Seconds it takes</th><th>Points they average</th><th>They come up empty</th></tr></thead><tbody>')
        for x in (act, best):
            add(f'<tr><td>{e(x["name"])}</td><td>{x["t1"]:.0f}</td><td>{x["p1"]:.2f}</td><td>{100 * x["zero"]:.0f}%</td></tr>')
        if real_t:
            add(f'<tr class="sum"><td>What really happened</td><td>{sit["sec"] - (int(real_t["clock"].split(":")[0]) * 60 + int(real_t["clock"].split(":")[1]))}</td><td>{real_t["score"][1] - sit["score"][1]}</td><td></td></tr>')
        add('</tbody></table></div>')
        if D['after']:
            add('<p>Here is our chance once that trip is over and we have the ball:</p><div class="tw"><table><thead><tr><th>How the trip goes</th><th>Clock</th><th>Score</th><th>Chance to win</th></tr></thead><tbody>')
            for lab, c, sc, w in D['after']:
                add(f'<tr><td>{e(lab)}</td><td>{c}</td><td>{sc[0]}-{sc[1]}</td><td>{_pc(w)}</td></tr>')
            if real_t and real_t['ball'] == 0:
                add(f'<tr class="sum"><td>What really happened</td><td>{real_t["clock"]}</td><td>{real_t["score"][0]}-{real_t["score"][1]}</td><td>{_pc(real_t["win"])}</td></tr>')
            add('</tbody></table></div>')
        dt, dp = act['t1'] - best['t1'], best['p1'] - act['p1']
        add(f'<p>Fouling saves about {dt:.0f} seconds on that trip{f" and costs us about {dp:.1f} of a point" if dp > .05 else " and does not cost us points on average" if dp > -.05 else f" and saves about {-dp:.1f} of a point"}. Over the whole finish it gives us {best["all"]["our_poss"]:.1f} possessions instead of {act["all"]["our_poss"]:.1f}.</p>')
        if best['med'] < act['med'] or best['mean'] < act['mean'] - .2:
            add(f'<p><b>The cost:</b> they shoot {best["all"]["their_fta"]:.0f} free throws instead of {act["all"]["their_fta"]:.0f}, so we lose by about {act["mean"] - best["mean"]:.1f} more on average. You accept a bigger loss most nights for a better chance on the rare one.</p>')

    # play by play
    add(f'<h2>How it could have played out</h2><p>The gold card is the real game. The purple ones are simulated with the same players on the floor. They are examples, not predictions.</p>')
    real = _real_rows(sit)
    add(f'<div class="row"><div><div class="card key0"><h3>What really happened: {final[0]}-{final[1]}</h3>{_pbp_table(real, "Us", "Them")}</div></div>')
    if best['typical']:
        s = best['typical']['score']
        add(f'<div><div class="card key"><h3>Fouling, a usual finish: {s[0]}-{s[1]}</h3>{_pbp_table(_group(best["typical"]["log"]), "Us", "Them")}</div></div>')
    if best['comeback']:
        s = best['comeback']['score']
        add(f'<div><div class="card key"><h3>Fouling, the comeback: {s[0]}-{s[1]}</h3>{_pbp_table(_group(best["comeback"]["log"]), "Us", "Them")}</div></div>')
    add('</div>')
    add(f'<p class="dim">The usual finish is the one closest to the average. The comeback is the winning finish closest to the average win; a win comes {_odds(best["win"])} times.</p>')

    # what a comeback needs
    a, w = best['all'], best['won']
    if best['nwon'] >= 50:
        ft = lambda q: 100 * q['their_ftm'] / max(.01, q['their_fta'])
        add('<h2>What it takes to win it</h2><div class="tw"><table><thead><tr><th>After ' + sit['clock'] + ', when we foul</th><th>Usual finish</th><th>When we win</th></tr></thead><tbody>'
            f'<tr><td>Their free throws</td><td>{a["their_ftm"]:.1f} of {a["their_fta"]:.1f} ({ft(a):.0f}%)</td><td>{w["their_ftm"]:.1f} of {w["their_fta"]:.1f} ({ft(w):.0f}%)</td></tr>'
            f'<tr><td>Our threes</td><td>{a["our_3m"]:.1f} of {a["our_3a"]:.1f}</td><td>{w["our_3m"]:.1f} of {w["our_3a"]:.1f}</td></tr>'
            f'<tr><td>Their turnovers</td><td>{a["their_to"]:.1f}</td><td>{w["their_to"]:.1f}</td></tr></tbody></table></div>'
            f'<p>Missed free throws alone rarely get it done. The wins average about {w["our_3m"]:.0f} threes and {w["their_to"]:.0f} turnovers in {sit["clock"]}. So deny the inbounds pass and trap first, then foul.</p>')

    add(f'<h2>Every finish, side by side</h2><div class="leg"><span><i style="background:#B07A1E"></i>{e(act["name"])}</span><span><i style="background:#7B4FC0"></i>{e(best["name"])}</span></div>{_hist(D)}')
    add(f'<p class="dim">We get within one possession or better at the end {_pc(act["one"])} of the time with what we did and {_pc(best["one"])} when we foul.</p>')

    # CONFIRMED CHANGE (requested 12/31: "Add a section to the bottom ... about how the outcome could have changed most by
    # something the coach could have done ... give the top 3 things but explain only the main one.") Moved above "How this works"
    # with the reasons for all three in collapsible sections (requested later the same day).
    add(_coach_html(D))

    B = D['back']
    add(f"""<details class="how"><summary><h2>How this works, and how far to trust it</h2></summary><ul>
<li><b>The method:</b> a possession-by-possession simulation. Each trip draws the time used, who has it, and whether it ends in a turnover, foul, shot or rebound. Then we count the wins.</li>
<li><b>How late possessions go</b> comes from {F['games']} saved D-III games: how fast teams foul, how quickly they shoot when behind, and how often a team loses the ball before the foul ({100 * F['tr']['press']['TO'] / F['tr']['press']['n']:.0f}%).</li>
<li><b>Player shooting</b> is this season plus this game up to {sit['clock']}. Small samples are pulled toward the D-III average ({100 * F['ft']:.0f}% on free throws, {100 * F['p3']:.0f}% on threes).</li>
<li><b>We tested it</b> with average teams on {B['n']} real late-game spots where a team trailed by 4 to 12. The simulation said the trailing team would tie or win {100 * B['model']['tie']:.1f}% of the time. It really happened {100 * B['real']['tie']:.1f}% of the time.</li>
<li><b>The chances are small, so read them as rough sizes.</b> The gap between plans matters more than the exact number.</li>
<li><b>What it leaves out:</b> substitutions (the five on the floor stay unless someone fouls out), timeouts, fatigue, and a foul called intentional. It gives no credit for a hot hand or pressure at the line.</li>""")
    if D.get('coach'):                                             # CONFIRMED CHANGE (requested 12/31): these two notes live here, and the section starts closed
        add(f"""<li><b>The chances under "What we could have changed most"</b> come from how leads held up in {F['games']} saved D-III games. They treat the teams as equal, so against a stronger opponent every row is lower. The gap between rows is the point.</li>
<li><b>That section is hindsight from the play-by-play.</b> A few minutes is a small sample and some of it is shots going in. We cannot see play calls, matchups, fatigue or injuries until the film is tagged.</li>""")
    add('</ul>')
    P = D['plans']
    add('<details><summary>The plans, spelled out</summary><ul>')
    for x in P:
        kw = x['kw']
        add(f'<li><b>{e(x["name"])}:</b> ' + ('guard the first trip, then ' if kw.get('guard_first') else '') + f'foul every trip once {clk(kw["start"])} or less is left' + ', except when we are within 3 with more than 35 seconds left' + ('. We shoot early and mostly threes' if kw.get('quick') else '. We shoot at the pace teams usually do when they are behind') + '.</li>')
    add('</ul></details></details>')
    title = f'What if we had fouled at {sit["clock"]}? {us} at {them}'
    doc = f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><style>{_CSS}</style></head><body><div class="page">{"".join(H)}</div><script>addEventListener("beforeprint",function(){{document.querySelectorAll("details").forEach(function(d){{d.open=true}})}})</script></body></html>'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(doc)
    return out
