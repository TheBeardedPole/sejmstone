"""Wzorce wychodzenia z meczów: kto regularnie oddaje mecze temu samemu rywalowi.
porzucenia.py <katalog danych serwera> [dni=30]
Czyta mecze.jsonl (dziennik meczów) i konta.json (nicki). Nic nie zmienia, tylko wypisuje.
Kod wyjścia 2, gdy coś jest oznaczone (do użycia w zadaniu cyklicznym)."""
import sys, json, os, collections
from datetime import datetime, timedelta, timezone

# progi: zmień tutaj, jeśli flag jest za dużo albo za mało
MIN_WYJSC = 3        # tyle wyjść jednego gracza z meczów z tym samym rywalem to już seria
UDZIAL_WYJSC = 0.5   # ...o ile to co najmniej połowa ich wspólnych meczów
MIN_WYMIANA = 2      # obaj wyszli po tyle razy przeciw sobie: wymiana wygranych
MIN_PARA = 6         # tyle meczów rankingowych jednej pary...
UDZIAL_PARY = 0.6    # ...i tyle wszystkich meczów rankingowych któregoś z nich: ciągle ten sam rywal
MIN_GRACZ = 5        # gracz z tyloma meczami rankingowymi...
UDZIAL_GRACZ = 0.4   # ...który wychodzi z takiej części: często wychodzi (bez względu na rywala)

WYJSCIA = ('wyjscie', 'rozlaczenie', 'bezczynnosc')   # kliknięte „Wyjdź”, brak powrotu po rozłączeniu, dwie tury bez ruchu

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    kat, dni = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else 30
    try: konta = json.load(open(os.path.join(kat, 'konta.json'), encoding='utf-8'))
    except Exception: konta = {}
    nick = lambda u: (konta.get(u) or {}).get('nick') or (u or '?')[:8]
    od = datetime.now(timezone.utc) - timedelta(days=dni)
    M = []
    try:
        for l in open(os.path.join(kat, 'mecze.jsonl'), encoding='utf-8'):
            try: m = json.loads(l)
            except Exception: continue
            if m.get('tryb') != 'rank' or not m.get('p') or not m.get('o'): continue   # tylko mecze, które liczą się do rangi
            if datetime.fromisoformat(m['kiedy'].replace('Z', '+00:00')) < od: continue
            M.append(m)
    except FileNotFoundError:
        print('Brak dziennika meczów (mecze.jsonl). Zapisuje go serwer od wersji z dziennikiem.'); return 0
    print(f'Mecze rankingowe z ostatnich {dni} dni: {len(M)}')
    if not M: return 0
    pary = collections.defaultdict(list); gracz = collections.Counter(); wyszedl = collections.Counter()
    for m in M:
        pary[tuple(sorted((m['p'], m['o'])))].append(m); gracz[m['p']] += 1; gracz[m['o']] += 1
        if m.get('powod') in WYJSCIA and m.get('porzucil'): wyszedl[m[m['porzucil']]] += 1
    flagi = []
    for (a, b), L in pary.items():
        w = {a: 0, b: 0}; wcz = 0
        for m in L:
            if m.get('powod') in WYJSCIA and m.get('porzucil'):
                w[m[m['porzucil']]] += 1; wcz += not m.get('glosowan')
        ost = max(m['kiedy'] for m in L)[:16].replace('T', ' ')
        opis = f'{nick(a)} i {nick(b)}: {len(L)} meczów, wyjścia {nick(a)} {w[a]}, {nick(b)} {w[b]} (przed 1. głosowaniem: {wcz}), ostatni {ost}'
        if w[a] >= MIN_WYMIANA and w[b] >= MIN_WYMIANA: flagi.append((3, 'WYMIANA WYGRANYCH', opis))
        else:
            for x, y in ((a, b), (b, a)):
                if w[x] >= MIN_WYJSC and w[x] >= UDZIAL_WYJSC * len(L): flagi.append((2, f'SERIA WYJŚĆ: {nick(x)} oddaje mecze graczowi {nick(y)}', opis)); break
            else:
                if len(L) >= MIN_PARA and len(L) >= UDZIAL_PARY * min(gracz[a], gracz[b]): flagi.append((1, 'CIĄGLE TEN SAM RYWAL (do sprawdzenia)', opis))
    for u, n in gracz.items():
        if n >= MIN_GRACZ and wyszedl[u] >= UDZIAL_GRACZ * n: flagi.append((0, 'CZĘSTO WYCHODZI', f'{nick(u)}: wyszedł z {wyszedl[u]} z {n} meczów rankingowych'))
    if not flagi: print('Nic do oznaczenia.'); return 0
    print(f'Oznaczone: {len(flagi)}\n')
    for _, co, opis in sorted(flagi, key=lambda f: -f[0]): print(f'[{co}]\n  {opis}\n')
    return 2

if __name__ == '__main__': sys.exit(main())
