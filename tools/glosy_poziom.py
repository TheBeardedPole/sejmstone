#!/usr/bin/env python3
"""Równa głośność nagrań posłów (do -17 LUFS) i obcina długą ciszę przed pierwszym słowem. Używa tego też cut() w glosy.py.
python3 tools/glosy_poziom.py glos [--zapisz]    bez --zapisz tylko lista; rusza klipy cichsze o ponad 3 dB od mediany i te z ciszą ponad 0,4 s"""
import sys, glob, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
SR, N, CEL, MARG = 16000, 160, -17.0, .12      # próbkowanie do pomiaru, ramka 10 ms, głośność docelowa, zapas przed słowem

def ff(*a, **k): return subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *a], capture_output=True, check=True, **k)

def probki(f): return np.frombuffer(ff('-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-').stdout, '<f4').astype(float)

def glosnosc(f, a=0., dl=None):
    """LUFS (ebur128); klip krótszy niż jeden blok pomiaru (0,4 s) dopełniamy ciszą i odejmujemy jej wpływ."""
    pad, kor = 'anull', 0
    if dl and dl < .4: pad, kor = 'apad=whole_dur=0.41', 10 * np.log10(.4 / dl)
    e = ff('-ss', f'{a:.3f}', '-i', f, '-af', pad + ',ebur128', '-f', 'null', '-').stderr.decode()
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]) + kor

def pasmo(x, hp):
    if hp: x = np.fft.irfft(np.fft.rfft(x) * (np.fft.rfftfreq(len(x), 1 / SR) > 2500), len(x))
    r = x[:len(x) // N * N].reshape(-1, N); return 20 * np.log10(np.sqrt((r ** 2).mean(1)) + 1e-7)

def poczatek(x):
    """Sekunda, w której zaczyna się mowa: od pierwszej głośnej ramki cofamy się, aż trafi się 0,15 s ciszy bez przerwy.
    Cisza liczy się w całym paśmie i osobno powyżej 2,5 kHz, żeby nie uciąć cichego sz, s, c na początku słowa."""
    akt, i = False, 0
    for hp in (0, 1):
        d = pasmo(x, hp); mowa = np.percentile(d, 90)
        if not hp:
            i = int(np.argmax(d > mowa - 20))
            if i < 5: return 0.
        akt = akt | (d > min(max(np.percentile(d[:i], 30) + 10, mowa - 32), mowa - 20))
    j, p = i, i
    while j > 0 and p - j < 15:
        j -= 1
        if akt[j]: p = j
    return p * N / SR

def niepewne(x, a):
    """Czy w kawałku do obcięcia jest coś więcej niż szum (razem 80 ms cichego dźwięku)? Może to oddech albo ciche słowo, więc zostawiamy do odsłuchu."""
    n = int(a * SR / N); z = np.zeros(n, bool)
    for hp, gora, nad in ((0, 28, 6), (1, 16, 8)):
        d = pasmo(x, hp); z |= (d[:n] > np.percentile(d, 90) - gora) & (d[:n] > np.percentile(d[:n], 30) + nad)
    return z.sum() >= 8

def zapisz(src, dst, a=0., dl=None, gain=None, fade=.04):
    """Jedno kodowanie: przycięcie od a, wzmocnienie i ogranicznik szczytów -1,5 dB."""
    af = [f'afade=t=in:d={fade}'] if a or dl else []
    if dl: af.append(f'afade=t=out:st={max(0, dl - .12):.3f}:d=0.12')
    if gain: af.append(f'aresample=176400,volume={gain:.2f}dB,alimiter=limit=0.8:attack=2:release=40:level=0,aresample=44100')
    tmp = dst + '.tmp.mp3'
    ff('-y', '-ss', f'{a:.3f}', *(['-t', f'{dl:.3f}'] if dl else []), '-i', src, '-af', ','.join(af) or 'anull', '-map_metadata', '-1', '-ac', '1', '-ar', '44100', '-b:a', '64k', tmp); os.replace(tmp, dst)

def popraw_klip(src, dst, a=0., dl=None, gain=None, fade=.04):
    """Ogranicznik zabiera część wzmocnienia, więc po zapisie mierzymy i w razie potrzeby kodujemy jeszcze raz, zawsze ze źródła."""
    kop = dst + '.src.mp3' if src == dst else src
    if src == dst: os.replace(src, kop)
    g = gain
    for _ in range(3):
        zapisz(kop, dst, a, dl, g, fade)
        if g is None: break
        d = CEL - glosnosc(dst, dl=len(probki(dst)) / SR)
        if d < .7: break
        g += min(d * 1.3, 4)
    if src == dst: os.remove(kop)

def main():
    F = sorted(glob.glob(sys.argv[1] + '/*.mp3')); pisz = '--zapisz' in sys.argv
    def mierz(f):
        x = probki(f); d = pasmo(x, 0); cisza = np.argmax(d > np.percentile(d, 90) - 20) * N / SR; a = max(0., poczatek(x) - MARG)
        a = a if cisza > .4 and a >= .15 else 0.; return f, glosnosc(f, dl=len(x) / SR), cisza, a, bool(a) and niepewne(x, a)
    with ThreadPoolExecutor(4) as ex:
        R = list(ex.map(mierz, F)); med = float(np.median([r[1] for r in R])); print(f'{len(R)} klipów, mediana {med:.1f} LUFS')
        def popraw(r):
            f, l, cisza, a, np_ = r; g = CEL - l if abs(l - med) > 3 else None
            if not a and g is None: return
            if np_: a = 0.
            if pisz and (a or g is not None): popraw_klip(f, f, a, None, g)
            return f'{os.path.basename(f)} głośność {l:.1f}{f" zmiana {g:+.1f} dB" if g is not None else ""} cisza {cisza:.2f} s{f", obcięte {a:.2f} s" if a else ", nie obcinam: coś tam słychać" if np_ else ""}'
        W = [w for w in ex.map(popraw, R) if w]
    print('\n'.join(W)); print(sum('zmiana' in w or 'obcięte' in w for w in W), 'klipów', 'zapisanych' if pisz else 'do zmiany')

if __name__ == '__main__': main()
