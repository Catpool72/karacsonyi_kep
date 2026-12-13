#!/usr/bin/env python3
"""Valósághű karácsonyi csendélet: fenyőág, két tükröződő üveggömb, bokeh-fények.
Sugárkövetett gömbök környezeti tükröződéssel, lineáris fényben számolva.
Kimenet: render.png (1024x960, sRGB), render_lin.npy (lineáris RGB)"""
import numpy as np, cv2, math, random

W, H = 1024, 960
rng = np.random.default_rng(7)
random.seed(7)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def srgb2lin(c):
    c = np.asarray(c, np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

# ---------------------------------------------------------------- háttér: sötét szoba, életlen fenyő és fények
bg = np.zeros((H, W, 3), np.float32)
g = np.clip(1.0 - yy / H, 0, 1)[..., None]
bg += srgb2lin([40, 22, 12]) * (0.35 + 0.65 * g)          # meleg, sötét szoba
# életlen fenyő a háttérben (sötétzöld folt)
tree = np.zeros((H, W), np.float32)
pts = np.array([[700, 60], [1080, 960], [380, 960]], np.int32)
cv2.fillPoly(tree, [pts], 1.0)
tree = cv2.GaussianBlur(tree, (0, 0), 60)
bg = bg * (1 - 0.6 * tree[..., None]) + tree[..., None] * srgb2lin([12, 40, 18]) * 0.9
# bokeh-korongok (additív, puha szélű)
bok = np.zeros((H, W, 3), np.float32)
warm = [(255, 196, 110), (255, 214, 150), (255, 170, 80), (255, 236, 200)]
other = [(255, 70, 50), (90, 255, 110), (120, 170, 255)]
for i in range(95):
    x = rng.uniform(-40, W + 40)
    y = rng.uniform(-40, H * 0.95)
    if rng.random() < 0.55:          # többségük a háttérfán
        t = rng.uniform(0.05, 1)
        y = 60 + t * 880
        half = 40 + t * 360
        x = 730 + rng.uniform(-half, half)
    r = rng.uniform(18, 62)
    col = srgb2lin(random.choice(warm) if rng.random() < 0.9 else random.choice(other))
    inten = rng.uniform(0.25, 0.9) * (1.0 if r < 40 else 0.7)
    d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
    m = np.clip((r - d) / 2.5, 0, 1)
    m *= 0.75 + 0.25 * np.clip(d / r, 0, 1) ** 3                 # kissé világosabb perem
    bok += m[..., None] * col * inten
bok = cv2.GaussianBlur(bok, (0, 0), 1.5)
bg += bok
# halvány derengés a fények körül
bg += cv2.GaussianBlur(bok, (0, 0), 40) * 0.5

def env(R):
    """környezet a tükröződéshez: R = (x, y, z) irány (z: a kamera felé)"""
    Rx, Ry, Rz = R[..., 0], R[..., 1], R[..., 2]
    out = np.zeros(R.shape, np.float32)
    # szoba: meleg derengés, lent sötét
    up = np.clip(-Ry, -1, 1)
    out += srgb2lin([150, 90, 50]) * (0.30 + 0.55 * np.clip(up + 0.4, 0, 1))[..., None]
    # a szoba közepe: meleg fényű fal, rajta a kandalló fénye
    out += (np.exp(-((Rx + 0.1) ** 2 + (Ry - 0.1) ** 2) / 0.25) * (Rz > 0))[..., None] * srgb2lin([255, 150, 70]) * 0.9
    # mögöttünk (a kamera felől) lévő ablak: hideg kék fény, bal fent
    wx, wy = -0.45, -0.55
    win = np.clip(1 - np.maximum(np.abs(Rx - wx) / 0.22, np.abs(Ry - wy) / 0.30), 0, 1) * (Rz > 0.2)
    win = np.clip(win * 6, 0, 1)
    cross = (np.abs(Rx - wx) < 0.012) | (np.abs(Ry - wy) < 0.012)
    out += (win * ~cross)[..., None] * srgb2lin([150, 185, 255]) * 1.6
    # mögöttünk lévő meleg fényfüzér: kis, nagyon fényes pontok
    for (px, py, c) in LIGHTS:
        d2 = (Rx - px) ** 2 + (Ry - py) ** 2
        out += (np.exp(-d2 / 0.00025) * (Rz > 0))[..., None] * c * 9.0
    # a háttér (a gömb mögötti jelenet) a kamerától elfelé eső irányokban
    back = Rz < 0
    sx = np.clip((0.5 + Rx * 0.5) * (W - 1), 0, W - 1).astype(np.int32)
    sy = np.clip((0.5 + Ry * 0.5) * (H - 1), 0, H - 1).astype(np.int32)
    out[back] = out[back] * 0.3 + bgblur[sy[back], sx[back]] * 1.2
    # meleg kulcsfény (lámpa) jobb fent elöl: nagy, puha fényfolt
    kd = (Rx - 0.80) ** 2 + (Ry - 0.30) ** 2
    out += (np.exp(-kd / 0.006) * (Rz > 0))[..., None] * srgb2lin([255, 210, 150]) * 2.5
    return out

LIGHTS = []
for i in range(18):                  # ferde, belógó füzér jobb fent
    t = i / 17
    px = 0.05 + 0.85 * t
    py = -0.85 + 0.55 * t + 0.10 * math.sin(t * math.pi)
    LIGHTS.append((px, py, srgb2lin(random.choice(warm))))
for i in range(14):                  # szórt, távoli fények lent
    LIGHTS.append((rng.uniform(-0.9, 0.9), rng.uniform(0.35, 0.9), srgb2lin(random.choice(warm))))
bgblur = cv2.GaussianBlur(bg, (0, 0), 6)

img = bg.copy()

# ---------------------------------------------------------------- fenyőág (előtér)
branch = np.zeros((H, W, 3), np.float32)
alpha = np.zeros((H, W), np.float32)
SS = 2   # szuperminta
bL = np.zeros((H * SS, W * SS, 3), np.float32)
aL = np.zeros((H * SS, W * SS), np.float32)
def stem(p0, p1, p2, n=60):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts
twigs = []
main = stem((-60, 150), (480, 40), (1100, 120), 90)
twigs.append((main, 1.0))
for (s, e, c) in (((180, 105), (90, 300), (170, 220)), ((420, 80), (360, 230), (410, 160)),
                  ((640, 85), (760, 260), (700, 170)), ((860, 100), (1060, 270), (980, 160)),
                  ((300, 90), (520, -40), (420, 20)), ((760, 95), (900, -40), (850, 20))):
    twigs.append((stem(s, c, e, 40), 0.75))
order = []
for pts, sc in twigs:
    for i in range(len(pts) - 1):
        order.append((pts[i], pts[i + 1], sc, i / len(pts)))
# szár
for pts, sc in twigs:
    for i in range(len(pts) - 1):
        a = (int(pts[i][0] * SS), int(pts[i][1] * SS)); b = (int(pts[i + 1][0] * SS), int(pts[i + 1][1] * SS))
        cv2.line(bL, a, b, tuple(float(v) for v in srgb2lin([70, 45, 25])), int(9 * sc * SS), cv2.LINE_AA)
        cv2.line(aL, a, b, 1.0, int(9 * sc * SS), cv2.LINE_AA)
# tűlevelek: két oldalra, előre-hátra dőlve; a hátsók sötétebbek
needles = []
for (p, q, sc, t) in order:
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) + 1e-6
    ux, uy = dx / L, dy / L
    for k in range(8):
        f = rng.random()
        x0, y0 = p[0] + dx * f, p[1] + dy * f
        for side in (-1, 1):
            ang = side * rng.uniform(0.75, 1.25) + rng.uniform(-0.15, 0.15)
            ca, sa = math.cos(ang), math.sin(ang)
            vx, vy = ux * ca - uy * sa, ux * sa + uy * ca
            ln = rng.uniform(42, 62) * sc * (0.6 + 0.4 * (1 - abs(t - 0.5)))
            depth = rng.random()          # 0 = hátul, 1 = elöl
            needles.append((depth, x0, y0, vx, vy, ln, sc))
needles.sort()
for depth, x0, y0, vx, vy, ln, sc in needles:
    x1, y1 = x0 + vx * ln, y0 + vy * ln
    # fény felülről-elölről: a felfelé néző tűk világosabbak
    lit = 0.35 + 0.65 * depth
    base = np.array(srgb2lin([24, 62, 30])) * lit
    hi = np.array(srgb2lin([95, 140, 80])) * lit
    th = max(2, int((3.5 + 2.0 * depth) * sc * SS))
    a = (int(x0 * SS), int(y0 * SS)); b = (int(x1 * SS), int(y1 * SS))
    cv2.line(bL, a, b, tuple(float(v) for v in base), th, cv2.LINE_AA)
    cv2.line(aL, a, b, 1.0, th, cv2.LINE_AA)
    # csúcsfény a tű felső élén
    o = (int((x0 - vy * 1.2) * SS), int((y0 + vx * 1.2 - 1.5) * SS)); o2 = (int((x1 - vy * 1.2) * SS), int((y1 + vx * 1.2 - 1.5) * SS))
    cv2.line(bL, o, o2, tuple(float(v) for v in hi), max(1, th // 3), cv2.LINE_AA)
    # dér/hó a tű végén
    if rng.random() < 0.10 and depth > 0.5:
        cv2.circle(bL, b, int(rng.uniform(2, 4.5) * SS), tuple(float(v) for v in srgb2lin([235, 240, 255]) * 0.8), -1, cv2.LINE_AA)
        cv2.circle(aL, b, int(rng.uniform(2, 4.5) * SS), 1.0, -1, cv2.LINE_AA)
branch = cv2.resize(bL, (W, H), interpolation=cv2.INTER_AREA)
alpha = cv2.resize(aL, (W, H), interpolation=cv2.INTER_AREA)
# melegfényű derengés (a háttérfények szórt fénye) az ágon
branch *= 1.0 + 0.6 * cv2.GaussianBlur(bok.mean(axis=2), (0, 0), 30)[..., None]
img = img * (1 - alpha[..., None]) + branch

# ---------------------------------------------------------------- gömbök
def bauble(cx, cy, r, tint, rough_spec, cap_col, string_top):
    global img
    # akasztó: vékony aranyszál
    s = np.zeros((H * SS, W * SS), np.float32)
    cv2.line(s, (int(cx * SS), int(string_top * SS)), (int(cx * SS), int((cy - r - 18) * SS)), 1.0, int(1.6 * SS), cv2.LINE_AA)
    s = cv2.resize(s, (W, H), interpolation=cv2.INTER_AREA)
    img = img * (1 - s[..., None]) + s[..., None] * srgb2lin([230, 190, 110]) * 0.7
    dx = (xx - cx) / r
    dy = (yy - cy) / r
    d2 = dx * dx + dy * dy
    inside = d2 < 1.0
    cov = np.clip((1.0 - np.sqrt(d2)) * r / 1.2, 0, 1)        # élsimítás
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    N = np.stack([dx, dy, nz], -1)
    V = np.array([0, 0, 1], np.float32)
    ndv = nz
    R = 2 * ndv[..., None] * N - V
    E = env(R)
    # fémes (színezett) tükröződés + Fresnel a pereme felé
    F = 0.55 + 0.45 * (1 - ndv) ** 3
    col = E * tint * F[..., None]
    # puha kulcsfény-csúcsfény (Blinn), a lámpa irányából
    Lk = np.array([0.75, 0.35, 0.55]); Lk /= np.linalg.norm(Lk)
    Hh = Lk + V; Hh /= np.linalg.norm(Hh)
    spec = np.clip((N * Hh).sum(-1), 0, 1) ** rough_spec
    col += spec[..., None] * srgb2lin([255, 235, 200]) * 0.6
    # éles ablak-csúcsfény
    Lw = np.array([-0.40, -0.50, 0.77]); Lw /= np.linalg.norm(Lw)
    Hw = Lw + V; Hw /= np.linalg.norm(Hw)
    spw = np.clip((N * Hw).sum(-1), 0, 1) ** 900
    col += spw[..., None] * np.array([3.0, 3.3, 4.0])
    # árnyék a gömb alján (önárnyékolás a környezetből)
    occ = np.clip(0.55 + 0.45 * (-dy + 0.3), 0.25, 1)
    col *= occ[..., None]
    m = (cov * inside)[..., None]
    img = img * (1 - m) + col * m
    # sapka: aranyszínű, bordázott kis henger
    cw, ch = r * 0.30, r * 0.17
    capx0, capy0 = cx - cw, cy - r * math.sqrt(1 - (cw / r) ** 2) - ch * 0.75
    cm = (np.abs(xx - cx) < cw) & (yy > capy0) & (yy < capy0 + ch)
    u = (xx - cx) / cw
    rib = 0.55 + 0.45 * np.cos(u * 18) ** 2
    shade = np.clip(0.25 + 0.95 * np.clip(1 - u ** 2, 0, 1) ** 0.5 * (1 - 0.6 * (u > 0.3)), 0, 1.3)
    capc = cap_col * (shade * rib)[..., None]
    capc += (np.exp(-((u + 0.35) ** 2) / 0.01))[..., None] * np.array([2.0, 1.8, 1.4]) * cm[..., None]
    img = np.where(cm[..., None], capc, img)
    # gyűrű a sapka tetején
    ring = np.zeros((H * SS, W * SS), np.float32)
    cv2.ellipse(ring, (int(cx * SS), int((capy0 - 6) * SS)), (int(9 * SS), int(8 * SS)), 0, 0, 360, 1.0, int(3 * SS), cv2.LINE_AA)
    ring = cv2.resize(ring, (W, H), interpolation=cv2.INTER_AREA)
    img = img * (1 - ring[..., None]) + ring[..., None] * cap_col * 1.1

RED = np.array([0.80, 0.045, 0.035], np.float32)
GOLD = np.array([1.25, 0.85, 0.30], np.float32)
SILV = np.array([0.80, 0.85, 0.95], np.float32)
CAPG = srgb2lin([200, 160, 80])
bauble(780, 455, 140, GOLD, 260, CAPG, 112)
bauble(420, 585, 235, RED, 200, CAPG, 135)

# ---------------------------------------------------------------- utómunka: enyhe fénylés, vignetta
glow = cv2.GaussianBlur(np.clip(img - 1.0, 0, None), (0, 0), 18)
img += glow * 0.6
vig = 1 - 0.45 * (((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
img *= np.clip(vig, 0.3, 1)[..., None]
img = img / (1 + img * 0.18)                                    # lágy tónusleképezés
np.save("render_lin.npy", img.astype(np.float32))
out = np.where(img <= 0.0031308, img * 12.92, 1.055 * np.clip(img, 0, None) ** (1 / 2.4) - 0.055)
cv2.imwrite("render.png", cv2.cvtColor((np.clip(out, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
print("ok")
