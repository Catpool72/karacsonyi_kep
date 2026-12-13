# Karácsonyi csendélet – valósághű kép Videoton TVC 64K-ra

Fenyőágon lógó, tükröződő piros és aranyszínű üveggömb, mögöttük életlen (bokeh) karácsonyi fények,
16 színű módban (128×240). Közben szól a Csendes éj. `10 PRINT USR(6659)` betöltő, automatikus indítás.

▶️ **Videó:** https://youtu.be/KbGfh116Ivk

**Kész fájl:** [`dist/karacsonyi_kep.cas`](dist/karacsonyi_kep.cas) (10 KB) · **Esc:** kilépés a BASIC-be

| A TVC képernyőjén | Az eredeti render |
|---|---|
| ![TVC](docs/tvc.png) | ![Render](docs/render.png) |

## Hogyan készült
1. **Renderelés** (`render.py`): 1024×960-as jelenet lineáris fényben. A gömbök sugárkövetettek:
   színezett fémes tükröződés Fresnel-peremmel, bennük a szoba, az ablak, a fényfüzér és a mögöttük
   lévő bokeh-fények; a fenyőág tűlevelei mélység szerint árnyalva, dérrel.
2. **Átalakítás a TVC-re** (`convert.py`): 8×4-es blokkátlag 128×240-re (a TVC képpontja kétszer olyan széles,
   mint magas), majd kígyózó Floyd–Steinberg-dithering lineáris fényben. A paletta meleg színekre szűkítve
   (fekete, piros, barna, zöld, szürke, világospiros, világoszöld, sárga, fehér) és a hibaterjedés korlátozva:
   a teljes 16 színnel a sötét háttér tele lenne kék és lila szemcsékkel.
3. **TVC-program** (`photo.asm`): LZ-tömörített kép (9,6 KB) kibontása a képernyőre, zenelejátszó
   burkológörbével (a [tvc-karacsony](https://github.com/Catpool72/tvc-karacsony) demó motorjából).

## Fordítás
Python 3 + numpy + OpenCV + Pillow, [sjasmplus](https://github.com/z00m128/sjasmplus): `./build.sh`
