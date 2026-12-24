#!/usr/bin/env python3
"""Build data.js for Sejmstone from a Sejmomat checkout's data/ folder.

To rebuild data.js run ONE command, which does all three steps and shows what changed on the cards:
  python3 tools/przebuduj.py ~/projects/sejmomat/main            # today's data.js, only checks
  python3 tools/przebuduj.py ~/projects/sejmomat/main --zapisz   # writes data.js and mps.webp
It takes the data with git archive from the commit in poprawki.json ("baza") and never changes that repo.
Steps: build_data.py, augment_v3.py, tools/loko.py. Hand corrections live in poprawki.json, never in data.js.

This step alone: python3 build_data.py <sejmomat data dir> [out=data.js] [photo dir = static/foto] [--dzien=RRRR-MM-DD]
"""
import json, glob, re, sys, collections, datetime, os

DZIEN = next((datetime.date.fromisoformat(a[8:]) for a in sys.argv if a.startswith('--dzien=')), datetime.date.today())
sys.argv = [a for a in sys.argv if not a.startswith('--dzien=')]
DATA = sys.argv[1].rstrip('/')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.js')
j = lambda p: json.load(open(os.path.join(DATA, p)))
POPR = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'poprawki.json')))

# ---- committee groups (doc: Treasury, Law, Security, Society, World, Land) ----
GROUP_OF = {
    'FPB': 'treasury', 'GOR': 'treasury', 'DER': 'treasury', 'KOP': 'treasury', 'CNT': 'treasury',
    'SPC': 'law', 'UST': 'law', 'NKK': 'law', 'RSP': 'law', 'ODK': 'law', 'EPS': 'law', 'PET': 'law',
    'OBN': 'security', 'ASW': 'security', 'KSS': 'security',
    'ZDR': 'society', 'PSR': 'society', 'ENM': 'society', 'DIM': 'society', 'PSN': 'society', 'KFS': 'society', 'KSP': 'society',
    'SZA': 'world', 'SUE': 'world', 'LPG': 'world', 'MNE': 'world',
    'RRW': 'land', 'INF': 'land', 'OSZ': 'land', 'ESK': 'land', 'STR': 'land', 'GMZ': 'land', 'NOZ': 'land', 'NSP': 'land',
}
MINISTRY = [  # keyword in office label -> group
    ('Finansów', 'treasury'), ('Rozwoju i Technologii', 'treasury'), ('Aktywów', 'treasury'), ('Funduszy', 'treasury'),
    ('Przemysłu', 'treasury'), ('Cyfryzacji', 'treasury'), ('Energii', 'treasury'),
    ('Sprawiedliwości', 'law'),
    ('Obrony', 'security'), ('Spraw Wewnętrznych', 'security'), ('Koordynator', 'security'),
    ('Zdrowia', 'society'), ('Rodziny', 'society'), ('Edukacji', 'society'), ('Nauki', 'society'), ('Kultury', 'society'),
    ('Sportu', 'society'), ('Senioralnej', 'society'), ('Równości', 'society'),
    ('Spraw Zagranicznych', 'world'), ('Unii Europejskiej', 'world'),
    ('Rolnictwa', 'land'), ('Infrastruktury', 'land'), ('Klimatu', 'land'), ('Środowiska', 'land'),
]

# ---- bill pool: (sitting, voting number, category, topic group, short title) ----
POOL = [
    (27, 19, 'close', 'law', 'Prokuratura Europejska'),
    (42, 52, 'rejected', 'treasury', 'Ograniczenie biurokracji'),
    (67, 67, 'rejected', 'law', 'Zmiana Kodeksu wyborczego'),
    (29, 71, 'close', 'world', 'Zatrudnianie cudzoziemców'),
    (37, 60, 'close', 'land', 'Odległości elektrowni wiatrowych'),
    (39, 131, 'close', 'society', 'Reforma szpitali'),
    (51, 27, 'close', 'security', 'Pożyczki SAFE na obronność'),
    (58, 53, 'close', 'society', 'Prawa i obowiązki uczniów'),
    (60, 23, 'close', 'treasury', 'Podatek od nadzwyczajnych zysków z paliw'),
    (68, 89, 'close', 'world', 'Środki ograniczające (sankcje)'),
    (71, 129, 'close', 'treasury', 'Budżet na rok 2027'),
    (44, 89, 'clear', 'society', 'Wyższa opłata cukrowa'),
    (49, 28, 'clear', 'law', 'Kodeks spółek handlowych'),
    (37, 33, 'clear', 'security', 'Modernizacja Służby Więziennej'),
    (21, 70, 'close', 'world', 'Zmiany w służbie zagranicznej'),
    (41, 68, 'clear', 'land', 'Ochrona zwierząt'),
    (65, 82, 'clear', 'treasury', 'Umorzenie dawnych należności ZUS'),
    (69, 21, 'clear', 'security', 'Znaki Sił Zbrojnych'),
    (69, 87, 'clear', 'land', 'Hałas z obiektów sportowych'),
    (70, 39, 'clear', 'land', 'Homologacja pojazdów'),
    (70, 49, 'clear', 'law', 'Kodeks postępowania karnego'),
]

mps = [m for m in j('mps.json') if m['active']]
ids = {m['id'] for m in mps}
for p in POPR['kluby']:  # club changes newer than the data; an entry stops working once the data has caught up
    for m in mps:
        if m['id'] == p['id'] and m['club'] == p['z']:
            m['club'] = p['na']
votings = {}
for f in glob.glob(f'{DATA}/votings/*.json'):
    d = json.load(open(f))
    for v in d['votings']:
        votings[(d['sitting'], v['votingNumber'])] = v

# ---- attendance and rebellion over every vote of the term ----
tot = collections.Counter(); absent = collections.Counter(); part = collections.Counter(); rebel = collections.Counter()
for v in votings.values():
    for club, bl in (v.get('ballots') or {}).items():
        cnt = {k: len(bl.get(k, [])) for k in 'YNA'}
        pos = max(cnt, key=cnt.get) if sum(cnt.values()) else None
        for k, lst in bl.items():
            for i in lst:
                tot[i] += 1
                if k == 'X':
                    absent[i] += 1
                    continue
                part[i] += 1
                if club != 'niez.' and pos and k != pos and cnt[pos] >= 3:
                    rebel[i] += 1

# ---- speeches (as MP only; no chairing, no answering as minister) and latest office ----
speeches = collections.Counter(); office = {}
cut = (DZIEN - datetime.timedelta(days=150)).isoformat()
for f in sorted(glob.glob(f'{DATA}/speeches/*.json')):
    s = json.load(open(f))
    for t in s['statements']:
        mp, fn = t.get('mp'), t.get('function') or ''
        if mp not in ids:
            continue
        if fn == 'Poseł':
            speeches[mp] += 1
        elif s['date'] >= cut and not fn.startswith('Pos') and 'Sekretarz Poseł' not in fn:
            office[mp] = fn

def office_kind(fn):
    if not fn:
        return None
    if fn.startswith('Prezes Rady Ministrów'):
        return 'pm'
    if fn.startswith('Minister') or fn.startswith('Wiceprezes Rady Ministrów'):
        return 'minister'
    if 'Sekretarz Stanu' in fn or 'Podsekretarz Stanu' in fn:
        return 'deputy'
    return None

def area(fn):
    for k, g in MINISTRY:
        if k in (fn or ''):
            return g
    return None

# ---- committees ----
comm = collections.defaultdict(list); chair = {}; cname = {}
for c in j('committees.json'):
    g = GROUP_OF.get(c['code'])
    cname[c['code']] = re.sub(r'^Komisja (Nadzwyczajna|Ustawodawcza|Regulaminowa)?', lambda x: 'Komisji ' + (x[1][:-1] + 'ej' if x[1] else ''), c['name'])  # genitive: „Przewodnicząca Komisji Zdrowia”
    for m in c['members']:
        if g:
            comm[m['id']].append(g)
        fn_ = m.get('function') or ''
        if fn_.startswith('przewodnicz') and g:
            chair[m['id']] = (c['code'], g, fn_)

# ---- terms served ----
past = j('past_terms.json')
born = {(m['firstLastName'], m['birthDate']) for m in mps}
terms = collections.Counter()
for term, people in past.items():
    for n, b in people:
        if (n, b) in born:
            terms[(n, b)] += 1

# ---- votes against the line of the club the MP sat in on that day (bill effect „Zdrada”) ----
def against_club(v, i):
    for club, bl in (v.get('ballots') or {}).items():
        k = next((k for k, lst in bl.items() if i in lst), None)
        if not k:
            continue
        cnt = {x: len(bl.get(x, [])) for x in 'YNA'}; n = sum(cnt.values()); line = max(cnt, key=cnt.get)
        return club != 'niez.' and n >= 3 and cnt[line] * 2 > n and k in 'YN' and line in 'YN' and k != line
    return False

def pct_rank(vals):
    # tie-aware: equal values share their average rank
    xs = sorted(vals.values()); n = max(1, len(xs) - 1)
    import bisect
    return {k: (bisect.bisect_left(xs, v) + bisect.bisect_right(xs, v) - 1) / 2 / n for k, v in vals.items()}

ns_raw = {m['id']: absent[m['id']] / max(1, tot[m['id']]) for m in mps}
rb_raw = {m['id']: rebel[m['id']] / max(1, part[m['id']]) for m in mps if m['club'] != 'niez.'}
sp_raw = {m['id']: speeches[m['id']] for m in mps}
ns_p, rb_p, sp_p = pct_rank(ns_raw), pct_rank(rb_raw), pct_rank(sp_raw)

cards = []
for m in mps:
    i = m['id']
    fn = office.get(i)
    kind = office_kind(fn)
    rar = 'legendary' if kind in ('pm', 'minister') else 'epic' if kind == 'deputy' else 'rare' if i in chair else 'common'
    t = terms[(m['firstLastName'], m['birthDate'])]
    prom = .55 * sp_p[i] + .25 * min(t, 6) / 6 + {'legendary': .45, 'epic': .25, 'rare': .12, 'common': 0}[rar]
    gs = collections.Counter(comm[i])
    if kind in ('minister', 'deputy') and area(fn):
        primary = area(fn)
    elif i in chair:
        primary = chair[i][1]
    elif gs:
        primary = gs.most_common(1)[0][0]
    else:
        primary = 'none'
    ns = round(3 + 15 * ns_p[i])
    rb = 5 if m['club'] == 'niez.' else round(1 + 8 * rb_p[i])
    kw = 'yapper' if sp_p[i] >= .9 else 'quiet' if sp_p[i] <= .1 else 'maverick' if rb >= 6 else None
    power = None; parea = None
    if kind == 'pm':
        power = 'pm'
    elif kind == 'minister':
        power, parea = 'minister', area(fn)
    elif kind == 'deputy':
        power, parea = 'deputy', area(fn)
    elif i in chair:
        power, parea = 'cchair', chair[i][1]
    votes = ''; zdr = ''
    for (s, n, *_ ) in POOL:
        v = votings.get((s, n)); ch = ' '
        for club, bl in (v.get('ballots') or {}).items():
            for k, lst in bl.items():
                if i in lst:
                    ch = {'Y': 'F', 'N': 'A', 'A': 'a', 'X': '-'}[k]
        votes += ch; zdr += '1' if against_club(v, i) else '0'
    cards.append(dict(id=i, n=m['firstLastName'], c=m['club'], g=primary, gs=sorted(set(gs)), prom=round(prom, 4),
                      ns=ns, rb=rb, kw=kw, rar=rar, off=fn if rar in ('legendary', 'epic') else (f"Przewodnicząc{'a' if m['firstLastName'].split()[0].endswith('a') else 'y'} {cname[chair[i][0]]}" if i in chair else None),
                      pw=power, pa=parea, v=votes, z=zdr, sp=speeches[i], abs=round(100 * ns_raw[i], 1),
                      reb=round(100 * rb_raw.get(i, 0), 1), t=t))

# cost 1-5 by prominence rank: 30/25/20/15/10 %
order = sorted(cards, key=lambda c: c['prom'])
edges = [.30, .55, .75, .90, 1.01]
for k, c in enumerate(order):
    q = k / len(order)
    c['cost'] = next(n + 1 for n, e in enumerate(edges) if q < e)
    del c['prom']

bills = []
ai = j('ai/bills.json') if os.path.exists(f'{DATA}/ai/bills.json') else {}
for (s, n, cat, g, short) in POOL:
    v = votings[(s, n)]
    m = re.search(r'druk\w* nr (\d+)', v['title'])
    pr = m.group(1) if m else None
    summ = (ai.get(pr) or {}).get('summary', '')
    first = re.split(r'(?<=[a-ząęóśłżźćń)]{3}[.!?])\s+(?=[A-ZĄĘÓŚŁŻŹĆŃ])', summ)[0] if summ else ''
    if not first:
        t = re.sub(r'^Pkt\. \d+ ', '', v['title']); t = re.sub(r'\s*\(druk.*$', '', t)
        first = t[0].upper() + t[1:] + '.'
    first = POPR['ustawy'].get(short, first)
    pos = {}
    for club, bl in v['ballots'].items():
        cnt = {k: len(bl.get(k, [])) for k in 'YNA'}
        p = max(cnt, key=cnt.get)
        pos[club] = {'Y': 'F', 'N': 'A', 'A': 'a'}[p]
    bills.append(dict(t=short, s=first, cat=cat, g=g, sit=s, num=n, date=v['date'][:10], yes=v['yes'], no=v['no'],
                      abst=v['abstain'], pos=pos, druk=pr))
    if short in POPR['dalej']:
        bills[-1]['dalej'] = POPR['dalej'][short]

# ---- photo sprite (Sejmomat's static/foto/<id>.jpg, 110x137) ----
meta = dict(built=DZIEN.isoformat(), votes=len(votings), mps=len(cards),
            od=min(v['date'] for v in votings.values())[:10], do=max(v['date'] for v in votings.values())[:10])
FOTO = sys.argv[3] if len(sys.argv) > 3 else None
if FOTO:
    from PIL import Image
    W, H, COLS = 110, 137, 24
    rows = (len(cards) + COLS - 1) // COLS
    sheet = Image.new('RGB', (W * COLS, H * rows), (40, 30, 24))
    for k, c in enumerate(cards):
        fp = os.path.join(FOTO, f"{c['id']}.jpg")
        c['ph'] = k if os.path.exists(fp) else -1
        if c['ph'] >= 0:
            im = Image.open(fp).convert('RGB')
            if im.size != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            sheet.paste(im, ((k % COLS) * W, (k // COLS) * H))
    sp = os.path.join(os.path.dirname(OUT), 'mps.webp')
    sheet.save(sp, 'WEBP', quality=82, method=6)
    meta['sprite'] = dict(file='mps.webp', cols=COLS, rows=rows)
    print(sp, os.path.getsize(sp), 'bytes', sum(c['ph'] >= 0 for c in cards), 'photos')
with open(OUT, 'w') as f:
    f.write('window.SEJM=' + json.dumps(dict(meta=meta, cards=cards, bills=bills), ensure_ascii=False, separators=(',', ':')) + ';\n')
print(OUT, os.path.getsize(OUT), 'bytes', meta)
print(collections.Counter(c['rar'] for c in cards), collections.Counter(c['cost'] for c in cards))
print(collections.Counter(c['g'] for c in cards), collections.Counter(c['kw'] for c in cards))
