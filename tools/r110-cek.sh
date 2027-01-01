#!/bin/sh
# Kenapa app Android langsung nutup di r110, dan kamera belakang rolex itu apa. Nggak ada yang diubah, kecuali gdb dipasang
# buat r110-beku.sh
H=https://raw.githubusercontent.com/Ydnerr/pmos-build/$1
mkdir -p kamera && cd kamera && for f in config rolex-cam.ko rolex-kamera.sh; do curl -fsSLO "$H/$f" || exit 1; done
echo "== kamera"; sh rolex-kamera.sh
for f in "$XDG_RUNTIME_DIR" /run/user/$(id -u); do ls "$f"/cheip-app-linux.bridge.*.log 2>/dev/null; done | sort -u | while read -r f; do
	echo "== $(basename "$f")"; tail -n 25 "$f" | cut -c1-240
done
echo "== posisi lewat ModemManager"; time mmcli -m any --location-get -K 2>&1 | head -n 2
sudo apk add -q gdb && echo "== gdb siap"
