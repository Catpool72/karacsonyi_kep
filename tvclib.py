#!/usr/bin/env python3
"""GRAND THEFT TRABANT VI – BALATON VICE  (TVC 64K paródia-trailer)
Adatgenerátor: font, háttérképek (RLE), sprite-ok, táblák, zene, feliratok -> data.inc
Előnézeti képek: preview_*.png

TVC 16 színű mód: 128x240 képpont, 64 bájt/sor, bájtonként 2 képpont
(bal: b7,b5,b3,b1 ; jobb: b6,b4,b2,b0), szín = I*8+G*4+R*2+B.
"""
import math, random
from PIL import Image, ImageDraw

W, H = 128, 240
SPREAD = [0, 1, 4, 5, 16, 17, 20, 21, 64, 65, 68, 69, 80, 81, 84, 85]
HI, LO = 255, 146
def rgb(c):
    i, g, r, b = (c >> 3) & 1, (c >> 2) & 1, (c >> 1) & 1, c & 1
    v = HI if i else LO
    return (r * v, g * v, b * v)

BLK, BLU, RED, MAG, GRN, CYN, BRN, GRY = range(8)
LBLU, LRED, LMAG, LGRN, LCYN, YEL, WHT = range(9, 16)

def pbyte(l, r):
    return (SPREAD[l] << 1) | SPREAD[r]

# ---------------------------------------------------------------- font
# 3x5 betűk; ékezet: 2 sor (4 képpont széles), a betű 5 sora duplázva -> 12 sor
G = {
 ' ': "... ... ... ... ...", 'A': ".X. X.X XXX X.X X.X", 'B': "XX. X.X XX. X.X XX.",
 'C': ".XX X.. X.. X.. .XX", 'D': "XX. X.X X.X X.X XX.", 'E': "XXX X.. XX. X.. XXX",
 'F': "XXX X.. XX. X.. X..", 'G': ".XX X.. X.X X.X .XX", 'H': "X.X X.X XXX X.X X.X",
 'I': "XXX .X. .X. .X. XXX", 'J': "..X ..X ..X X.X .X.", 'K': "X.X X.X XX. X.X X.X",
 'L': "X.. X.. X.. X.. XXX", 'M': "X.X XXX XXX X.X X.X", 'N': "XX. X.X X.X X.X X.X",
 'O': ".X. X.X X.X X.X .X.", 'P': "XX. X.X XX. X.. X..", 'Q': ".X. X.X X.X XX. .XX",
 'R': "XX. X.X XX. X.X X.X", 'S': ".XX X.. .X. ..X XX.", 'T': "XXX .X. .X. .X. .X.",
 'U': "X.X X.X X.X X.X XXX", 'V': "X.X X.X X.X .X. .X.", 'W': "X.X X.X XXX XXX X.X",
 'X': "X.X X.X .X. X.X X.X", 'Y': "X.X X.X .X. .X. .X.", 'Z': "XXX ..X .X. X.. XXX",
 '0': "XXX X.X X.X X.X XXX", '1': ".X. XX. .X. .X. XXX", '2': "XX. ..X .X. X.. XXX",
 '3': "XX. ..X .X. ..X XX.", '4': "X.X X.X XXX ..X ..X", '5': "XXX X.. XX. ..X XX.",
 '6': ".XX X.. XXX X.X XXX", '7': "XXX ..X .X. .X. .X.", '8': "XXX X.X XXX X.X XXX",
 '9': "XXX X.X XXX ..X XX.", '.': "... ... ... ... .X.", ',': "... ... ... .X. X..",
 ':': "... .X. ... .X. ...", '!': ".X. .X. .X. ... .X.", '?': "XX. ..X .X. ... .X.",
 '-': "... ... XXX ... ...", "'": ".X. .X. ... ... ...", '/': "..X ..X .X. X.. X..",
 '*': "... X.X .X. X.X ...", '+': "... .X. XXX .X. ...", '=': "... XXX ... XXX ...",
 '(': ".X. X.. X.. X.. .X.", ')': ".X. ..X ..X ..X .X.", '"': "X.X X.X ... ... ...",
 '$': ".XX XX. .X. .XX XX.", '#': ".X. XXX .X. X.X ...",   # '#' = csillag (körözés)
}
ACC = {'Á': ('A', "..X. .X.."), 'É': ('E', "..X. .X.."), 'Í': ('I', "..X. .X.."),
       'Ó': ('O', "..X. .X.."), 'Ú': ('U', "..X. .X.."), 'Ö': ('O', ".... X.X."),
       'Ü': ('U', ".... X.X."), 'Ő': ('O', ".X.X X.X."), 'Ű': ('U', ".X.X X.X.")}
CHARS = list(G.keys()) + list(ACC.keys())
CIDX = {c: i for i, c in enumerate(CHARS)}

def glyph_rows(ch):
    """12 sor, soronként 4 bit (b3 = bal)."""
    if ch in ACC:
        base, acc = ACC[ch]
    else:
        base, acc = ch, ".... ...."
    rows = []
    for a in acc.split():
        rows.append(sum(8 >> i for i, c in enumerate(a) if c == 'X'))
    for r in G[base].split():
        v = sum(8 >> i for i, c in enumerate(r) if c == 'X')
        rows += [v, v]
    return rows

def glyph_pixels(ch):
    """5x3 (+ékezet) képpontok a képekre rajzoláshoz: (x, y) lista, y: -2..4"""
    pts = []
    base, acc = ACC.get(ch, (ch, ".... ...."))
    for y, a in enumerate(acc.split()):
        for x, c in enumerate(a):
            if c == 'X':
                pts.append((x, y - 2))
    for y, r in enumerate(G[base].split()):
        for x, c in enumerate(r):
            if c == 'X':
                pts.append((x, y))
    return pts

def enc(s):
    return [CIDX[c] for c in s] + [0xFF]

# ---------------------------------------------------------------- vászon
class Canvas:
    def __init__(self, bg=0):
        self.img = Image.new('L', (W, H), bg)
        self.d = ImageDraw.Draw(self.img)
    def px(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            self.img.putpixel((x, y), c)
    def get(self, x, y):
        return self.img.getpixel((x, y))
    def rect(self, x0, y0, x1, y1, c):
        self.d.rectangle((x0, y0, x1, y1), fill=c)
    def poly(self, pts, c):
        self.d.polygon(pts, fill=c)
    def ell(self, cx, cy, rx, ry, c):
        self.d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=c)
    def line(self, pts, c, w=1):
        self.d.line(pts, fill=c, width=w)
    def hdither(self, y0, y1, a, b, x0=0, x1=W - 1):
        """sakktábla-keverés két színből (soronként egyforma bájt)"""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, a if (x + y) % 2 == 0 else b)
    def text(self, s, x, y, c, sx=1, sy=2, shadow=None):
        for i, ch in enumerate(s):
            for (gx, gy) in glyph_pixels(ch):
                for k in ([(1, 1, shadow)] if shadow is not None else []) + [(0, 0, c)]:
                    ox, oy, col = k
                    if col is None:
                        continue
                    self.rect(x + i * 4 * sx + gx * sx + ox, y + gy * sy + oy,
                              x + i * 4 * sx + gx * sx + sx - 1 + ox, y + gy * sy + sy - 1 + oy, col)
    def to_bytes(self):
        out = bytearray()
        for y in range(H):
            for xb in range(64):
                out.append(pbyte(self.get(xb * 2, y), self.get(xb * 2 + 1, y)))
        return out
    def png(self, name):
        im = Image.new('RGB', (W, H))
        im.putdata([rgb(v) for v in self.img.getdata()])
        im.resize((W * 4, H * 2), Image.NEAREST).save(name)

def rowbyte(cv, y, xb):
    return pbyte(cv.get(xb * 2, y), cv.get(xb * 2 + 1, y))

def rle(data):
    """bájt-RLE: 0..127 = n+1 nyers bájt; 128..255 = (n-125) ismétlés (3..130)"""
    out = bytearray(); i = 0; lit = bytearray()
    def flush():
        nonlocal lit
        while lit:
            chunk = lit[:128]; lit = lit[128:]
            out.append(len(chunk) - 1); out.extend(chunk)
    while i < len(data):
        j = i
        while j < len(data) and data[j] == data[i] and j - i < 130:
            j += 1
        if j - i >= 3:
            flush(); out.append(j - i + 125); out.append(data[i]); i = j
        else:
            lit.append(data[i]); i += 1
    flush()
    return out

def unrle_check(src, n):
    out = bytearray(); i = 0
    while len(out) < n:
        b = src[i]; i += 1
        if b < 128:
            out += src[i:i + b + 1]; i += b + 1
        else:
            out += bytes([src[i]]) * (b - 125); i += 1
    return out

