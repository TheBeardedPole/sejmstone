"""Adds the v3 fields to data.js (run after build_data.py, same data folder):
nv  personal votes in the 2023 election (Sejm API numberOfVotes)
role marshal / vmarshal / chair (club chair), from poprawki.json "funkcje": the Sejm API does not have them
meta.coh  {"A|B": share of votes where clubs A and B took the same majority position}, last 183 days
meta.size {club: MPs}
usage: python3 augment_v3.py <sejmomat data dir> [data.js] [--dzien=RRRR-MM-DD]; normally run by tools/przebuduj.py"""
import collections, datetime, glob, itertools, json, os, sys
DZIEN = next((datetime.date.fromisoformat(x[8:]) for x in sys.argv if x.startswith('--dzien=')), datetime.date.today())
sys.argv = [x for x in sys.argv if not x.startswith('--dzien=')]
DATA = sys.argv[1].rstrip('/'); OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), 'data.js')
src = open(OUT).read(); S = json.loads(src[src.index('=') + 1:].rstrip().rstrip(';'))
mps = {m['id']: m for m in json.load(open(f'{DATA}/mps.json'))}
POPR = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'poprawki.json')))
role = {o['id']: o['rola'] for o in POPR['funkcje']['osoby']}
for c in S['cards']:
    c['nv'] = mps.get(c['id'], {}).get('numberOfVotes') or 0
    c['role'] = role.get(c['id'])
# government office from signed answers to written questions (interpelacje): ministers who rarely speak
# in the chamber still sign answers every few weeks. The latest signature in the last 120 days wins over
# the speech-based guess in build_data.py. Window is a year because answers are sparse
# (Kulasek: none between June and December 2026); the latest signature decides the office kind.
MINISTRY = [('Finansów', 'treasury'), ('Rozwoju i Technologii', 'treasury'), ('Aktywów', 'treasury'), ('Funduszy', 'treasury'),
    ('Przemysłu', 'treasury'), ('Cyfryzacji', 'treasury'), ('Energii', 'treasury'), ('Sprawiedliwości', 'law'),
    ('Obrony', 'security'), ('Spraw Wewnętrznych', 'security'), ('Koordynator', 'security'),
    ('Zdrowia', 'society'), ('Rodziny', 'society'), ('Edukacji', 'society'), ('Nauki', 'society'), ('Kultury', 'society'),
    ('Sportu', 'society'), ('Senioralnej', 'society'), ('Równości', 'society'),
    ('Spraw Zagranicznych', 'world'), ('Unii Europejskiej', 'world'),
    ('Rolnictwa', 'land'), ('Infrastruktury', 'land'), ('Klimatu', 'land'), ('Środowiska', 'land')]
KINDS = [('Prezes Rady Ministrów', 'pm'), ('Wiceprezes Rady Ministrów', 'minister'), ('Minister', 'minister'),
         ('Sekretarz stanu', 'deputy'), ('Podsekretarz stanu', 'deputy')]
byname = {}
for c in S['cards']:
    byname.setdefault(c['n'].lower(), c)
gov = {}; areas = {}
qs = json.load(open(f'{DATA}/questions.json')) if os.path.exists(f'{DATA}/questions.json') else []
if isinstance(qs, dict):
    qs = [x for v in qs.values() if isinstance(v, list) for x in v]
last = max((r['date'] for q in qs for r in q.get('replies') or [] if r.get('date')), default='')
cutq = (datetime.date.fromisoformat(last) - datetime.timedelta(days=365)).isoformat() if last else '9'
for q in qs:
    for r in q.get('replies') or []:
        fr, dt = (r.get('from') or '').strip(), r.get('date') or ''
        if dt < cutq:
            continue
        for pre, kind in KINDS:
            if fr.lower().startswith(pre.lower() + ' '):
                c = byname.get(fr[len(pre) + 1:].strip().lower())
                if not c:
                    break
                tos = [t for t in q.get('to') or [] if 'prezes rady' not in t.lower()] or (q.get('to') or [])
                if len(tos) == 1:  # single-addressee answers tell us the ministry
                    ar = next((g for k, g in MINISTRY if k.lower() in tos[0].lower()), None)
                    areas.setdefault(c['id'], collections.Counter())[(ar, tos[0])] += 1
                if c['id'] not in gov or dt > gov[c['id']][0]:
                    gov[c['id']] = (dt, kind)
                break
RANK = {'pm': 3, 'minister': 2, 'deputy': 1, 'cchair': 0, None: 0}
changed = []
for c in S['cards']:
    g = gov.get(c['id'])
    if not g or str(c['id']) in POPR['bez_urzedu']:  # left the government, although a signature is still in the window
        continue
    _, kind = g
    (ar, label), _n = areas[c['id']].most_common(1)[0] if c['id'] in areas else ((None, ''), 0)
    if kind == c.get('pw') and c.get('off', '').startswith(('Minister (', 'Sekretarz stanu (')):  # rerun: refresh label only
        lab = 'KPRM' if 'prezes rady' in label.lower() else label
        if kind == 'minister' and lab.startswith('minister'):
            c['off'] = lab[0].upper() + lab[1:]
        continue
    if RANK[kind] > RANK[c.get('pw')] or (kind == c.get('pw') and not c.get('pa')):
        bump = {'pm': 3, 'minister': 2, 'deputy': 1}[kind] - {'pm': 3, 'minister': 2, 'deputy': 1}.get(c.get('pw'), 0)
        c['cost'] = min(5, c['cost'] + max(0, bump))
        c['pw'], c['pa'] = kind, ar or c.get('pa')
        c['rar'] = 'legendary' if kind in ('pm', 'minister') else ('epic' if c['rar'] in ('common', 'rare') else c['rar'])
        pre = {'pm': 'Prezes Rady Ministrów', 'minister': 'Minister', 'deputy': 'Sekretarz stanu'}[kind]
        lab = 'KPRM' if 'prezes rady' in label.lower() else label
        c['off'] = (lab[0].upper() + lab[1:]) if kind == 'minister' and lab.startswith('minister') else f"{pre}{' (' + lab + ')' if lab and kind != 'pm' else ''}"
        changed.append(f"{c['n']}: {kind} {ar}")
print('offices from answers:', len(gov), 'changed:', changed)
# offices checked by hand (poprawki.json), only where the data above found none
byid = {c['id']: c for c in S['cards']}
for u in POPR['urzedy']:
    c = byid.get(u['id'])
    if not c or RANK[u['pw']] <= RANK[c.get('pw')]:
        print('poprawki: urząd już w danych albo poseł bez mandatu, wpis do usunięcia:', u['n'])
        continue
    c['cost'] = min(5, c['cost'] + RANK[u['pw']] - RANK[c.get('pw')])
    c['pw'], c['pa'], c['off'] = u['pw'], u['pa'], u['off']
    if c['g'] == 'none' and u['pa']:  # no committees: the ministry decides the group, as in build_data.py
        c['g'] = u['pa']
    c['rar'] = 'epic' if u['pw'] == 'deputy' else 'legendary'
since = (DZIEN - datetime.timedelta(days=183)).isoformat()
agree = collections.Counter(); tot = collections.Counter(); magr = collections.Counter(); mtot = collections.Counter()
for f in glob.glob(f'{DATA}/votings/*.json'):
    for v in json.load(open(f))['votings']:
        if v['date'] < since: continue
        m = {}
        for club, bl in (v.get('ballots') or {}).items():
            if club == 'niez.': continue
            n = {k: len(bl.get(k, [])) for k in 'YNA'}; t = sum(n.values())
            if t >= 2:
                top = max(n, key=n.get)
                if n[top] / t >= .6: m[club] = top
        for a, b in itertools.combinations(sorted(m), 2):
            tot[a, b] += 1; agree[a, b] += m[a] == m[b]
        for club, bl in (v.get('ballots') or {}).items():
            for k in 'YNA':
                for mp in bl.get(k, []):
                    for c2, pos in m.items():
                        mtot[mp, c2] += 1; magr[mp, c2] += k == pos
# per-MP agreement with each club's majority (Zgodność), last 183 days
for c in S['cards']:
    ag = {c2: round(magr[c['id'], c2] / mtot[c['id'], c2], 2) for (mp, c2) in list(mtot) if mp == c['id'] and mtot[mp, c2] >= 30}
    if ag: c['ag'] = ag
S['meta']['coh'] = {f'{a}|{b}': round(agree[a, b] / tot[a, b], 3) for (a, b) in tot if tot[a, b] >= 50}
S['meta']['size'] = dict(collections.Counter(c['c'] for c in S['cards']))
S['meta']['augmented'] = DZIEN.isoformat()
open(OUT, 'w').write('window.SEJM=' + json.dumps(S, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('roles', collections.Counter(role.values()), 'pairs', len(S['meta']['coh']))
print(sorted(((v, k) for k, v in S['meta']['coh'].items()))[:6])
