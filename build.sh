#!/bin/sh
set -e
cd "$(dirname "$0")"
SJ=${SJASMPLUS:-sjasmplus}
python3 render.py            # render.png, render_lin.npy
python3 convert.py           # photo_data.inc, tvc_preview.png
$SJ --nologo photo.asm
python3 mkcas.py photo.bin karacsonyi_kep.cas
