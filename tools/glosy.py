"""Głosy posłów do Sejmstone: wejście, atak, zejście, cięte z nagrań Sejmu.
glosy.py <katalog data/speeches Sejmomatu> <katalog roboczy> <katalog gry> <id posła>[=fraza ataku] ...
Tekst i czasy wystąpień z Sejmomatu, dokładne czasy słów z faster-whisper."""
import sys, json, glob, re, subprocess, os, unicodedata, collections
WD = collections.namedtuple('WD', 'word start end')
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import numpy as np
from glosy_poziom import CEL, MARG, probki, pasmo, poczatek, niepewne, glosnosc, popraw_klip
W = ZoneInfo('Europe/Warsaw')
ZAKAZ = re.compile(r'gwałt|aborc|in vitro|azyl|ukrai|partnersk|pedof|zabi|śmier|mord|samobój|żyd|gaśnic', re.I)
ADR = re.compile(r'^(pan|pani|panie|panowie|marszalku|marszalek|wysoka|wysoki|izbo|sejmie|szanowny|szanowna|szanowni|szanowne|panstwo|poslowie|poslanki|ministrze|minister|premierze|premier|prezydencie|i|oraz|drodzy|rodacy|kolezanki|koledzy|nieobecny|ponownie)$')
norm = lambda s: re.sub(r'[^a-z0-9 ]', '', unicodedata.normalize('NFKD', s.lower().replace('ł', 'l')).encode('ascii', 'ignore').decode())

def speeches(folder, mp, naj=1500, min_s=25, dzien='*'):
    out = []
    for f in sorted(glob.glob(f'{folder}/{dzien}.json')):
        d = json.load(open(f))
        for s in d['statements']:
            if s.get('mp') != mp or s['unspoken'] or not s['start'] or not s['end']: continue
            a, b = (datetime.fromisoformat(x).replace(tzinfo=W) for x in (s['start'], s['end']))
            sec = (b - a).total_seconds()
            v = next((v for v in d['videos'] if datetime.fromisoformat(v['start']).replace(tzinfo=W) - timedelta(minutes=2) <= a), None)
            if v and min_s <= sec <= naj: out.append({'date': d['date'], 'num': s['num'], 'a': a, 'b': b, 'sec': sec, 'link': v['link'], 'text': s['text'], 'fn': s['function'], 'name': s.get('name') or ''})
    return out

def fetch(sp, path):
    if os.path.exists(path): return True
    ms = lambda t: int(t.timestamp() * 1000)
    url = f"{sp['link']}?start={ms(sp['a'] - timedelta(seconds=6))}&stop={ms(sp['b'] + timedelta(seconds=6))}"
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-user_agent', 'media-fetch/1.0', '-i', url, '-vn', '-ac', '1', '-ar', '16000', path], capture_output=True, timeout=240)
    return r.returncode == 0 and os.path.exists(path) and os.path.getsize(path) > 20000

def cut(src, a, b, dst):
    """Wycina słowa od a do b: początek w najcichszym miejscu do 0,2 s przed słowem, bez długiej ciszy z przodu, głośność -17 LUFS."""
    x = probki(src); d = pasmo(x, 0); k0, k1 = max(0, int((a - .2) * 100)), max(1, int((a - .02) * 100))
    s = (k0 + int(np.argmin(d[k0:k1]))) / 100 if k1 > k0 else 0.
    slowa = np.percentile(d[int(a * 100):max(int(b * 100), int(a * 100) + 1)], 90); luka = d[int(s * 100)] < slowa - 20
    if not luka: s = max(0., a - .08)          # mówi bez przerwy: nie ma gdzie ciąć, więc dłuższe wejście z ciszy
    dl = b + .12 - s; surowy = dst + '.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{s:.2f}', '-t', f'{dl:.2f}', '-i', src, surowy], check=True)
    y = probki(surowy); p = max(0., poczatek(y) - MARG); p = 0. if p < .15 or niepewne(y, p) else p
    popraw_klip(surowy, dst, p, dl - p, CEL - glosnosc(surowy, dl=dl), .04 if luka else .1); os.remove(surowy)

def find(words, phrase):
    p = norm(phrase).split(); nw = [norm(w.word).strip() for w in words]
    for i in range(len(nw) - len(p) + 1):
        if sum(1 for k, x in enumerate(p) if nw[i + k] == x) >= len(p) - (1 if len(p) > 4 else 0): return i, i + len(p) - 1
    return None

def main():
    folder, work, game, *who = sys.argv[1:]
    from faster_whisper import WhisperModel
    model = WhisperModel('large-v3-turbo', device='cpu', compute_type='int8', cpu_threads=12)
    os.makedirs(work, exist_ok=True); os.makedirs(game + '/glos', exist_ok=True); rep = {}
    for arg in who:
        mp, _, want = arg.partition('='); mp = int(mp)
        if os.path.exists(f'{work}/mp-{mp}.json'): continue
        sp = speeches(folder, mp); want = want.rstrip(' .!?')
        # zwykłe wystąpienia z mównicy, najpierw średniej długości, z całej kadencji
        got = {}; cand = []; zw = sorted((s for s in sp if s['sec'] <= 330), key=lambda s: abs(s['sec'] - 110))
        if not want:  # sam wybiera: krótkie zdanie z wykrzyknikiem albo pytajnikiem ze stenogramu
            for s in zw[:40]:
                for z in re.findall(r'(?<=[.!?…] )([A-ZŁŚŻŹĆÓ][^.!?\n]{8,60}[!?])', re.sub(r'\([^)]*\)', '', s['text'])):
                    w = norm(z).split()
                    if 3 <= len(w) <= 7 and not ZAKAZ.search(z) and not all(ADR.match(x) for x in w) and not re.search(r'dziekuj|posel |poslanka ', norm(z)): want = want or z
        pick = ([s for s in sp if want and norm(want) in norm(s['text'])][:2] + zw[:8]) if want else zw[:8]
        for s in pick:
            if all(k in got for k in ('we', 'at', 'wy')): break
            wav = f"{work}/{mp}-{s['date']}-{s['num']}.wav"
            try:
                if not fetch(s, wav): continue
            except Exception as e: continue
            wj = wav[:-4] + '.json'
            if os.path.exists(wj): words = [WD(*x) for x in json.load(open(wj))]
            else:
                segs, _ = model.transcribe(wav, language='pl', word_timestamps=True, vad_filter=False, beam_size=3)
                words = [WD(w.word, w.start, w.end) for g in segs for w in g.words]; json.dump(words, open(wj, 'w'))
            if len(words) < 12: continue
            src = f"{s['date']} nr {s['num']}"
            # nagranie ma 6 s zapasu z obu stron: tam mówi prowadzący obrady (zapowiedź, „dziękuję”), nie poseł
            st = norm(re.sub(r'\([^)]*\)', ' ', s['text'])).split(); nw = [norm(w.word).strip() for w in words]
            dl = os.path.getsize(wav) / 32000; nazw = set(norm(s['name']).split())
            zap = max([k for k, w in enumerate(words[:40]) if w.start < 10 and (re.search(r'^(prosze|posel|poslanka|glos|zabierze|udzielam|marszalek|klub|kolo)$', norm(w.word).strip()) or norm(w.word).strip() in nazw) and not (norm(w.word).strip() == 'marszalek' and k and norm(words[k - 1].word).strip() in ('pani', 'panie'))] or [-1]) + 1
            # wejście: zwrot do Marszałka i Izby na początku
            if 'we' not in got:
                # zwrot musi iść słowo w słowo jak początek stenogramu posła (prowadzący też mówi „panie ministrze”)
                i = next((k for k in range(zap, min(len(words) - 2, zap + 25)) if words[k].start >= 3 and nw[k:k + 2] == st[:2] and ADR.match(nw[k])), None)
                if i is not None:
                    j = i + 1
                    while j + 1 < len(words) and j - i < 8 and nw[j + 1] == (st[j + 1 - i] if j + 1 - i < len(st) else '') and ADR.match(nw[j + 1]) and words[j + 1].start - words[j].end < .9: j += 1
                    while j > i + 1 and nw[j] in ('i', 'oraz', 'pan', 'pani', 'panie', 'szanowny', 'szanowni', 'panowie'): j -= 1
                    if .45 <= words[j].end - words[i].start <= 5 and ADR.match(nw[j]):
                        cut(wav, words[i].start, words[j].end, f'{game}/glos/{mp}-we.mp3'); got['we'] = (''.join(w.word for w in words[i:j + 1]).strip(), src)
            # zejście: ostatnie „dziękuję”
            if 'wy' not in got:
                k = None; ds = next((q for q in range(len(st) - 1, max(len(st) - 5, 1), -1) if st[q].startswith('dziekuj')), None)
                if ds is not None and ds >= 3:
                    ctx = st[ds - 3:ds]
                    k = next((q for q in range(len(words) - 1, max(len(words) - 40, 3), -1) if nw[q].startswith('dziekuj') and sum(1 for x in nw[q - 3:q] if x in ctx) >= 2 and words[q].start - words[q - 1].end < 1.5), None)
                # dwa „dziękuję” z rzędu: drugie mówi już prowadzący obrady
                if k is not None: k = next((q for q in range(max(0, k - 3), k) if nw[q].startswith('dziekuj')), k)
                if k is not None:
                    j = k
                    while j + 1 < len(words) and j - k < 2 and words[j + 1].start - words[j].end < .4 and re.search(r'bardzo|panstwu|uprzejmie|za', norm(words[j + 1].word)): j += 1
                    if norm(words[j].word).strip() == 'za': j = k
                    cut(wav, words[k].start, words[j].end, f'{game}/glos/{mp}-wy.mp3'); got['wy'] = (''.join(w.word for w in words[k:j + 1]).strip(), src)
            # atak: wskazana fraza albo krótkie zdanie z wykrzyknikiem/pytajnikiem
            if 'at' not in got:
                if want and norm(want) in norm(s['text']):
                    f = find(words, want)
                    if f and words[f[0]].start >= 5 and words[f[1]].end <= dl - 5: cut(wav, words[f[0]].start, words[f[1]].end, f'{game}/glos/{mp}-at.mp3'); got['at'] = (''.join(w.word for w in words[f[0]:f[1] + 1]).strip(), src)
        if 'at' not in got and cand:
            txt, src, wav, a, b = cand[0]; cut(wav, a, b, f'{game}/glos/{mp}-at.mp3'); got['at'] = (txt, src)
        for f in glob.glob(f'{work}/{mp}-*.wav'): os.remove(f)
        rep[mp] = {'fraza': want, 'ma': got, 'inne': [c[0] for c in cand[1:8]], 'wystapien': len(sp)}; json.dump(rep[mp], open(f'{work}/mp-{mp}.json', 'w'), ensure_ascii=False); print(mp, json.dumps(rep[mp], ensure_ascii=False), flush=True)
    json.dump(rep, open(work + '/raport.json', 'w'), ensure_ascii=False, indent=1)
if __name__ == '__main__': main()
