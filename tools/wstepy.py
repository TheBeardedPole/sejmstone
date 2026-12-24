"""Wstępy liderów przed meczem: krótkie prawdziwe cytaty z mównicy, cięte z nagrań Sejmu do glos/<id>-in.mp3 (i -in2, gdy obie strony mają ten sam klub).
wstepy.py <katalog data/speeches Sejmomatu> <katalog roboczy> <katalog gry> [część/ile części]
Każdy wycinek jest drugi raz przepisywany i porównywany z cytatem; raport w <katalog roboczy>/wstepy-*.json."""
import sys, os, re, json, html, difflib
from datetime import timedelta
from glosy import speeches, fetch, cut, norm, WD
# klub: (id posła, plik, data, numer wystąpienia, cytat)
W = [
 (400, 'in', '2024-02-22', 92, 'Wy się boicie, bo dokładnie wiecie, co zrobiliście.'), (400, 'in2', '2026-09-04', 31, 'Zobaczymy, czy stać was na to.'),
 (148, 'in', '2025-04-24', 76, 'Prawdy się boicie, panicznie się boicie.'), (148, 'in2', '2025-02-05', 10, 'Nie spodziewałem się z pana strony dobrych rad.'),
 (442, 'in', '2023-12-12', 241, 'Jest już późno, nie czas na retoryczne popisy.'), (442, 'in2', '2025-01-08', 4, 'Naprawdę dość już tchórzenia w tej sprawie.'),
 (58, 'in', '2023-12-11', 121, 'Może was to zaboleć.'), (58, 'in2', '2023-12-11', 121, 'I nie dacie rady.'),
 (241, 'in', '2023-12-21', 14, 'Nie macie żadnej wymówki.'), (241, 'in2', '2025-04-02', 4, 'Ale to nie koniec.'),
 (133, 'in', '2023-11-13', 31, 'Przyszedłem do polityki spoza polityki.'), (133, 'in2', '2023-11-13', 31, 'Polityka to nie przemoc, polityka to troska.'),
 (246, 'in', '2023-11-28', 2, 'Zakasać rękawy, do roboty.'), (246, 'in2', '2026-07-30', 9, 'Nie macie pojęcia.'),
 (174, 'in', '2025-03-07', 176, 'Ale spokojnie, my to po was naprawiamy.'), (174, 'in2', '2025-04-24', 78, 'Wiem, że prawda boli.'),
 (128, 'in', '2024-11-21', 181, 'Spokojnie, nic się nie martwcie.'), (128, 'in2', '2024-11-27', 254, 'Prawda w oczy boli.'),
 (340, 'in', '2024-12-04', 223, 'Teraz przyszedł czas na zapłatę.'), (340, 'in2', '2025-09-25', 329, 'Czego się boicie?'),
 (321, 'in', '2026-12-04', 15, 'z faktami nie wygracie.'), (321, 'in2', '2026-10-23', 151, 'Weźcie się do roboty.'),
 # emotki: br = brawo, zd = zdziwienie, pr = przeprosiny, gr = groźba (powitanie i podziękowanie to -we i -wy z glosy.py, groźba to zwykle -in albo -in2)
 (400, 'br', '2024-02-22', 92, 'Gratuluję tego, czego pan dokonał.'), (400, 'zd', '2023-12-12', 3, 'Jak to jest możliwe?'), (400, 'pr', '2025-06-11', 269, 'Za to przejęzyczenie przepraszam.'),
 (148, 'br', '2023-12-11', 3, 'Przyniosła natomiast bardzo wiele pozytywnych zmian.'), (148, 'zd', '2023-12-11', 3, 'A początki tego już tutaj widzimy, tego widowiska właśnie.'), (148, 'pr', '2025-03-20', 124, 'Ale jak się okazało, tylko mi się wydawało.'),
 (442, 'br', '2024-09-11', 127, 'Panie pośle, ma pan rację.'), (442, 'zd', '2025-12-03', 18, 'To jest jakiś wyrafinowany żart?'), (442, 'pr', '2025-12-03', 18, 'Proszę państwa, naprawdę żarty na bok.'), (442, 'po', '2026-11-05', 7, 'Szanowni Państwo!'),
 (58, 'br', '2023-12-11', 121, 'Normalny gość, uśmiechnięty.'), (58, 'zd', '2023-12-11', 121, 'Wiecie, dlaczego to jest takie ważne?'), (58, 'pr', '2023-12-11', 121, 'Ludzie się zmieniają.'),
 (241, 'br', '2024-09-26', 99, 'Bardzo dobrze opisała pani działanie Donalda Tuska.'), (241, 'zd', '2024-01-17', 115, 'Ludzie, serio mamy tu takie standardy?'), (241, 'pr', '2024-10-10', 123, 'Kiedy pan przeprosi i kiedy pan odejdzie?'),
 (133, 'br', '2023-11-13', 31, 'Bardzo się z tego cieszę.'), (133, 'zd', '2023-11-13', 31, 'Jest pan prezydent?'), (133, 'gr', '2026-07-30', 247, 'Zmieniłem zdanie. No i co mi pan zrobi?'), (133, 'pr', '2023-11-13', 31, 'Przepraszam, panie prezydencie.'),
 (246, 'br', '2023-12-11', 2, 'I bardzo dobrze.'), (246, 'zd', '2023-11-29', 200, 'Jak mogliście coś takiego zrobić?'), (246, 'pr', '2023-12-11', 114, 'Może się pan pomylił, to prostuję.'),
 (174, 'br', '2025-09-11', 124, 'Oczywiście, pełna zgoda.'), (174, 'zd', '2026-09-04', 30, 'To jest niebywały skandal.'), (174, 'pr', '2024-12-05', 13, 'Naprawiamy te błędy.'),
 (128, 'br', '2026-04-30', 20, 'I słusznie, szanowni państwo.'), (128, 'zd', '2025-09-26', 94, 'Nie przystoi, naprawdę.'), (128, 'pr', '2024-11-21', 181, 'Spokojnie, nic się nie martwcie. Robimy wszystko.'), (128, 'gr', '2025-09-26', 94, 'Może pan się uspokoić?'),
 (340, 'br', '2026-01-09', 176, 'Jak bardzo dobrze, że pan tu jest.'), (340, 'zd', '2026-05-27', 282, 'To jest sytuacja absurdalna.'), (340, 'pr', '2026-10-20', 219, 'Oj, przepraszam.'),
 (321, 'br', '2024-09-13', 76, 'Oklaski dla obecnego pana premiera.'), (321, 'zd', '2026-05-14', 50, 'Wy tak na poważnie?'), (321, 'pr', '2025-05-20', 72, 'Przepraszam, coś mnie atakuje.')]

# stenogram wygładza: w dymku stoi to, co naprawdę słychać
MOWI = {(174, 'in2'): 'Ja wiem, że prawda boli.', (133, 'in'): 'Ja przyszedłem do polityki spoza polityki.', (442, 'in2'): 'I naprawdę dość już tchórzenia w tej sprawie.', (174, 'in'): 'Ale spokojnie, my to naprawiamy po was.', (148, 'br'): 'Ale przyniosła bardzo wiele pozytywnych zmian.',
        (241, 'pr'): 'To kiedy pan przeprosi i kiedy pan odejdzie?', (246, 'pr'): 'Może się pan pomylił, no to prostuję.', (174, 'br'): 'Oczywiście, to pełna zgoda.', (174, 'pr'): 'Tak, naprawiamy te błędy.', (321, 'zd'): 'Wy tak poważnie?', (400, 'pr'): 'I za to przejęzyczenie przepraszam.'}
SALA = {(133, 'gr'): 234} # słowa marszałka padły w trakcie cudzego wystąpienia: czyjego

def szukaj(w, q): # okno słów najbliższe cytatowi: whisper czasem słyszy inną końcówkę
    c = norm(q).strip(); n = len(c.split()); t = [norm(x.word).strip() for x in w]; naj = (0, None)
    for i in range(len(t)):
        for d in (n - 1, n, n + 1):
            if d > 0 and i + d <= len(t):
                k = difflib.SequenceMatcher(None, c, ' '.join(t[i:i + d])).ratio()
                if k > naj[0]: naj = (k, (i, i + d - 1))
    return naj[1] if naj[0] >= .8 else None

def main():
    folder, work, game = sys.argv[1:4]; k, n = map(int, (sys.argv[4] if len(sys.argv) > 4 else '0/1').split('/'))
    from faster_whisper import WhisperModel
    m = WhisperModel('large-v3-turbo', device='cpu', compute_type='int8', cpu_threads=4); os.makedirs(work, exist_ok=True); rep = {}
    slowa = lambda f: [WD(w.word, w.start, w.end) for g in m.transcribe(f, language='pl', word_timestamps=True, beam_size=5)[0] for w in g.words]
    for mp, kl, data, num, q in W[k::n]:
        jf = f'{work}/{mp}-{kl}.json'
        if os.path.exists(jf) and json.load(open(jf))['cytat'] == q and os.path.exists(f'{game}/glos/{mp}-{kl}.mp3'): continue
        s = next((x for x in speeches(folder, SALA.get((mp, kl), mp), 14400, 3, data) if x['date'] == data and x['num'] == num), None)
        if not s: rep[f'{mp}-{kl}'] = 'brak wystąpienia'; continue
        t = re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', s['text']))); gdzie = s['a'] + timedelta(seconds=s['sec'] * t.find(q[:-1]) / len(t)); wynik = 'nie znaleziono'
        for zap in (30, 120, 420): # okno wokół miejsca wyliczonego ze stenogramu, w razie potrzeby szersze
            a, b = max(s['a'], gdzie - timedelta(seconds=zap)), min(s['b'], gdzie + timedelta(seconds=zap)); wav = f'{work}/{mp}-{data}-{num}-{norm(q)[:12].replace(" ", "_")}-{zap}.wav'
            if not fetch({**s, 'a': a, 'b': b}, wav): wynik = 'nie pobrano'; continue
            wj = wav[:-4] + '.slowa'
            if os.path.exists(wj): w = [WD(*x) for x in json.load(open(wj))]
            else: w = slowa(wav); json.dump(w, open(wj, 'w'))
            f = szukaj(w, q)
            if not f: continue
            d = f'{game}/glos/{mp}-{kl}.mp3'; cut(wav, w[f[0]].start, w[f[1]].end, d); po = ''.join(x.word for x in slowa(d)).strip()
            wynik = {'cytat': q, 'slychac': po, 'zgodne': round(difflib.SequenceMatcher(None, norm(q), norm(po)).ratio(), 2), 's': round(w[f[1]].end - w[f[0]].start, 1), 'przed': ''.join(x.word for x in w[max(0, f[0] - 5):f[0]]), 'po': ''.join(x.word for x in w[f[1] + 1:f[1] + 5])}; break
        rep[f'{mp}-{kl}'] = wynik; json.dump(wynik, open(f'{work}/{mp}-{kl}.json', 'w'), ensure_ascii=False) if isinstance(wynik, dict) else None; print(f'{mp}-{kl}', json.dumps(wynik, ensure_ascii=False), flush=True)
    json.dump(rep, open(f'{work}/wstepy-{k}.json', 'w'), ensure_ascii=False, indent=1)
if __name__ == '__main__': main()
