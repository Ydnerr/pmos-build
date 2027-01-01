#!/bin/sh
# r110, sekali jalan: kamera belakang (modul ketiga), awal catatan app Android yang nutup, versi, dan plugin video percobaan.
# Pakai: sh r110-cek2.sh HASH_modul-kamera-hasil HASH_gst-video-hasil
R=https://raw.githubusercontent.com/Ydnerr/pmos-build; G=libgstvideo4linux2.so; P=~/.local/share/gstreamer-1.0/plugins
mkdir -p ~/kamera && cd ~/kamera && for f in config rolex-cam.ko rolex-kamera.sh; do curl -fsSLO "$R/$1/$f" || exit 1; done
echo "== kamera"; sh rolex-kamera.sh
for f in /run/user/*/cheip-app-linux.bridge.*.log; do
	echo "== $(basename "$f")"; n=$(grep -n -m1 'Fatal signal' "$f" | cut -d: -f1); sed -n "${n:-1},$((${n:-1} + 12))p" "$f" | cut -c1-200
done
echo "== versi"; grep -m1 Features /proc/cpuinfo; apk list -I 2> /dev/null | grep -E '^(gstreamer|gst-plugins-good|wolfssl[a-z-]*|android-translation-layer|art-standalone)-[0-9]' | cut -d' ' -f1
# di folder user: GStreamer ngambil yang ini duluan, punya sistem nggak disentuh. Balikinnya: hapus file ini
echo "== plugin video"; curl -fsSL "$R/$2/VERSI"; mkdir -p "$P" && curl -fsSL "$R/$2/$G" -o "$P/$G" && ls -l "$P/$G"
