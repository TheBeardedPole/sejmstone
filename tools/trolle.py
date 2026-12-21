#!/usr/bin/env python3
"""Farma trolli: portrety trolli Mateckiego (troll-1..6.webp) z jego zdjęcia mp/234.webp
z dorysowanymi wąsami, okularami, opaską, peruką i brodą.   python3 tools/trolle.py"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
K = 4                                   # rysujemy 4x większe i zmniejszamy: gładkie krawędzie
LE, RE, NOS, USTA = (93, 151), (161, 150), (127, 186), (128, 211)   # oczy, nos, usta na zdjęciu 264x329
s = lambda *v: [x * K for x in v]


def wasy(d, kolor=(46, 30, 20, 255)):
    x, y = NOS[0], NOS[1] + 13
    for z in (-1, 1):
        d.pieslice(s(x - 34 if z < 0 else x - 2, y - 13, x + 2 if z < 0 else x + 34, y + 15), 180 if z < 0 else 270, 270 if z < 0 else 360, fill=kolor)
        d.ellipse(s(x + z * 4 - 16, y - 4, x + z * 4 + 16, y + 9), fill=kolor)
        d.ellipse(s(x + z * 36 - 7, y - 14, x + z * 36 + 7, y - 1), fill=kolor)       # podkręcony koniec


def okulary(d, ciemne=False):
    r, ram = 25, (18, 18, 20, 255)
    for cx, cy in (LE, RE):
        d.ellipse(s(cx - r, cy - r + 3, cx + r, cy + r + 3), fill=(12, 12, 14, 235) if ciemne else (190, 220, 235, 70), outline=ram, width=5 * K)
        if not ciemne:
            d.arc(s(cx - r + 7, cy - r + 10, cx + r - 7, cy + r - 4), 200, 260, fill=(255, 255, 255, 200), width=3 * K)
    d.line(s(LE[0] + r - 2, LE[1] + 1, RE[0] - r + 2, RE[1] + 1), fill=ram, width=5 * K)
    d.line(s(LE[0] - r, LE[1], LE[0] - r - 22, LE[1] - 8), fill=ram, width=5 * K)
    d.line(s(RE[0] + r, RE[1], RE[0] + r + 22, RE[1] - 8), fill=ram, width=5 * K)


def opaska(d):
    cx, cy = RE
    d.line(s(40, 96, cx, cy - 6, 226, 150), fill=(15, 15, 15, 255), width=5 * K, joint='curve')
    d.polygon(s(cx - 27, cy - 20, cx + 27, cy - 20, cx + 22, cy + 16, cx, cy + 27, cx - 22, cy + 16), fill=(15, 15, 15, 255))
    d.ellipse(s(cx - 27, cy - 26, cx + 27, cy - 6), fill=(15, 15, 15, 255))


def peruka(d, kolor=(214, 170, 60, 255)):
    for k, (x, y, r) in enumerate([(62, 96, 30), (86, 66, 34), (126, 52, 38), (166, 62, 34), (194, 92, 30), (52, 132, 22), (206, 130, 22), (108, 78, 26), (150, 76, 26)]):
        c = tuple(min(255, v + (k % 3) * 12) for v in kolor[:3]) + (255,)
        d.ellipse(s(x - r, y - r, x + r, y + r), fill=c)


def broda(d, kolor=(60, 44, 34, 245)):
    d.pieslice(s(64, 150, 192, 286), 0, 180, fill=kolor)
    d.rectangle(s(64, 204, 192, 220), fill=kolor)
    d.ellipse(s(110, 201, 146, 221), fill=(150, 90, 84, 255))     # usta widać spod brody
    wasy(d, kolor)


def czapka(d):
    d.pieslice(s(44, 22, 212, 170), 180, 360, fill=(170, 24, 36, 255))
    d.rectangle(s(44, 92, 212, 104), fill=(140, 16, 28, 255))
    d.ellipse(s(96, 92, 250, 124), fill=(120, 12, 24, 255))        # daszek
    d.ellipse(s(118, 28, 138, 44), fill=(235, 235, 235, 255))


WERSJE = {1: [wasy], 2: [okulary], 3: [opaska], 4: [lambda d: okulary(d, True), wasy], 5: [peruka, okulary], 6: [czapka, broda]}


def main():
    foto = Image.open(ROOT / 'mp/234.webp').convert('RGBA')
    for n, kroki in WERSJE.items():
        w = Image.new('RGBA', (foto.width * K, foto.height * K), (0, 0, 0, 0))
        d = ImageDraw.Draw(w, 'RGBA')
        for f in kroki:
            f(d)
        w = w.resize(foto.size, Image.LANCZOS)
        cien = w.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: v * .5)
        out = Image.alpha_composite(Image.alpha_composite(foto, Image.composite(Image.new('RGBA', foto.size, (0, 0, 0, 90)), Image.new('RGBA', foto.size, (0, 0, 0, 0)), cien.split()[3])), w)
        out.putalpha(foto.split()[3])
        out.save(ROOT / f'troll-{n}.webp', quality=86, method=6)
        print('troll-%d.webp' % n)


if __name__ == '__main__':
    main()
