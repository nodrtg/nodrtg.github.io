"""Refresh site/data/current.json from PBP Stats. Changes nothing if any check fails."""
import datetime, json, pathlib, time, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

DATA = pathlib.Path(__file__).parent / 'site' / 'data'
API = 'https://api.pbpstats.com/get-totals/nba?'
TEAMS = set('ATL BOS BKN CHA CHI CLE DAL DEN DET GSW HOU IND LAC LAL MEM MIA MIL MIN NOP NYK OKC ORL PHI PHX POR SAC SAS TOR UTA WAS'.split())


def fetch(season):
    url = API + urllib.parse.urlencode({'Season': season, 'SeasonType': 'Regular Season', 'Type': 'Team'})
    request = urllib.request.Request(url, headers={'User-Agent': 'nba-relative-ratings daily update'})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response).get('multi_row_table_data') or []
        except (urllib.error.URLError, TimeoutError) as error:
            print('try', attempt + 1, 'failed:', error)
            time.sleep(20 * (attempt + 1))
    raise SystemExit('PBP Stats could not be reached')


def check(rows, season, old):
    new = [dict(s=season, t=r['TeamAbbreviation'], g=int(r['GamesPlayed']), op=int(r['OffPoss']), dp=int(r['DefPoss']),
                p=int(r['Points']), o=int(r['OpponentPoints'])) for r in rows]
    new.sort(key=lambda r: r['t'])
    assert len(new) == 30 and {r['t'] for r in new} == TEAMS, 'teams missing or unknown'
    for r, m in ((r, m) for r in new for m in rows if m['TeamAbbreviation'] == r['t']):
        assert r['p'] - r['o'] == int(m['PlusMinus']), f"{r['t']}: points do not match plus-minus"
        assert 1 <= r['g'] <= 82, f"{r['t']}: games out of range"
        assert all(85 * r['g'] < r[k] < 125 * r['g'] for k in ('op', 'dp')), f"{r['t']}: possessions out of range"
    total = {k: sum(r[k] for r in new) for k in ('g', 'op', 'dp', 'p', 'o')}
    assert total['g'] % 2 == 0, 'odd game total'
    assert abs(total['op'] - total['dp']) <= 20 and abs(total['p'] - total['o']) <= 150, 'league totals do not balance'
    if season == old['season']:
        was = {r['t']: r['g'] for r in old['teams']}
        assert all(r['g'] >= was[r['t']] for r in new), 'games went down'
    return new, total['g'] // 2


def line(r):
    return json.dumps(r, separators=(',', ':'))


def main():
    old = json.loads((DATA / 'current.json').read_text())
    today = datetime.datetime.now(ZoneInfo('America/Los_Angeles'))
    start = today.year if today.month >= 10 else today.year - 1
    season = max(f'{start}-{(start + 1) % 100:02d}', old['season'])
    rows = fetch(season)
    if season != old['season'] and len(rows) < 30:  # the new season has not fully started
        season = old['season']
        rows = fetch(season)
    new, games = check(rows, season, old)
    if season != old['season']:  # move the finished season into the history
        history = json.loads((DATA / 'history.json').read_text())
        if not any(r['s'] == old['season'] for r in history):
            history += old['teams']
        (DATA / 'history.json').write_text('[\n' + ',\n'.join(map(line, history)) + '\n]\n')
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    (DATA / 'current.json').write_text('{"season":%s,"updated":"%s","teams":[\n' % (json.dumps(season), now)
                                       + ',\n'.join(map(line, new)) + '\n]}\n')
    print(season, games, 'games counted')


if __name__ == '__main__':
    main()
