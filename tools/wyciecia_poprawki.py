#!/usr/bin/env python3
"""Ręczne poprawki dwóch źle wyciętych portretów: Matecki (biała poświata po tle) i Gosek (resztki tła:
krzesło i ciemne plamy przy uszach). Poprawia mp/<id>.webp i kafel w portrety-N.webp.
Można uruchamiać ponownie.   python3 tools/wyciecia_poprawki.py"""
import json
import re
from collections import deque
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
KAFLE = json.loads(re.search(r'window\.KAFLE=(\{.*?\})', (ROOT / 'foto.js').read_text()).group(1))
KW, KH = 220, 274            # kafel w arkuszu portrety-N.webp (8 x 6)


def bez_poswiaty(im, jasne=140, szare=30):
    """Zalewa od przezroczystego tła w głąb: jasne, prawie białe piksele przy krawędzi znikają."""
    w, h = im.size
    px, a = im.convert('RGB').load(), im.split()[3].load()
    q = deque((x, y) for y in range(h) for x in range(w) if a[x, y] < 40)
    seen = set(q)
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen:
                r, g, b = px[nx, ny]
                # z prawej u góry poświata jest szersza i lekko różowa, kończy się na ciemnej linii włosów
                luz = 16 if nx > 170 and ny < 150 else 0
                if min(r, g, b) >= jasne and max(r, g, b) - min(r, g, b) <= szare + luz:
                    seen.add((nx, ny)); a[nx, ny] = 0; q.append((nx, ny))
    return im


def wygladz(im, ile=1):
    """Krawędź o piksel do środka i lekko zmiękczona; środek zostaje nietknięty."""
    a = im.split()[3]
    m = a.filter(ImageFilter.MinFilter(2 * ile + 1)).filter(ImageFilter.GaussianBlur(.8))
    im.putalpha(ImageChops.darker(a, m))
    return im


def matecki(im):
    im = bez_poswiaty(im)
    a = im.split()[3]                      # resztka poświaty za ciemną linią włosów z prawej
    ImageDraw.Draw(a).polygon([(182, 44), (196, 60), (206, 80), (211, 100), (213, 120), (214, 143), (232, 143), (232, 40)], fill=0)
    im.putalpha(a)
    return wygladz(im, 2)


def gosek(im):
    a = im.split()[3]
    d = ImageDraw.Draw(a)
    d.polygon([(179, 147), (208, 147), (208, 193), (192, 193), (184, 186), (175, 180), (175, 158)], fill=0)   # krzesło
    d.rectangle((186, 88, 204, 136), fill=0)                                                                  # plama za prawym uchem
    px = im.convert('RGB').load(); al = a.load()
    for y in range(96, 156):                                                                                   # ciemna plama przy lewym uchu
        for x in range(38, 70):
            if max(px[x, y]) < 92:
                al[x, y] = 0
    im.putalpha(a)
    return wygladz(im)


def main():
    for mp, f in ((234, matecki), (109, gosek)):
        p = ROOT / f'mp/{mp}.webp'
        im = f(Image.open(p).convert('RGBA'))
        im.save(p, quality=90, method=6, alpha_quality=95)
        k = KAFLE[str(mp)]; m = k % 48
        ark = ROOT / f'portrety-{k // 48}.webp'
        sh = Image.open(ark).convert('RGBA')
        x, y = m % 8 * KW, m // 8 * KH
        sh.paste(im.resize((KW, KH), Image.LANCZOS), (x, y))
        sh.save(ark, quality=86, method=6, alpha_quality=90)
        print(p.name, '->', ark.name, 'kafel', m)


if __name__ == '__main__':
    main()
