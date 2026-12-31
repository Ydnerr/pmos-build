#!/bin/sh
# Suara di headset Bluetooth, dua perbaikan buat dicoba di HP. Jalankan sebagai root, "balik" mengembalikan semuanya.
#  1. semua bunyi ke headset 48 kHz. Bunyi kunci layar 22 kHz, itu membuat bluealsa mengganti setelan headset (SelectCodec)
#     dan sambungan lagu yang sedang jalan putus
#  2. HP tidak tidur selama headset bunyi: suara Bluetooth tidak pernah kelihatan di /proc/asound
B=/usr/libexec/cheip; L=/root/bt-suara-lama
if [ "$1" = balik ]; then cp -p $L/* $B/ && rm -f /etc/asound.conf && echo "balik seperti semula"; exit; fi
P=$(bluealsactl -q list-pcms | grep a2dp | head -1)
lihat() { echo "$1: $(bluealsactl -q info "$P" 2>&1 | grep -E '^(Rate|Sampling|Channels|Running)' | tr '\n' ' ')"; }
[ "$P" ] || { echo "headset belum nyambung"; exit 1; }
grep slave /etc/asound.conf; lihat "lagu jalan"
timeout 8 aplay -v -d 1 -t raw -f S16_LE -r 22050 -c 1 /dev/zero 2>&1 | grep -iE 'rate|busy|error' | head -5
sleep 2; lihat "habis bunyi 22 kHz"
tail -n 5 /var/log/cheip-sleep.log
mkdir -p $L; for f in cheip-helper cheip-sleep; do [ -e $L/$f ] || cp -p $B/$f $L/; done
sed -E -i 's/slave(\.pcm "bluealsa"| \{ pcm "bluealsa"[^}]*\})/slave { pcm "bluealsa" channels 2 rate 48000 }/' $B/cheip-helper
grep -q bluealsactl $B/cheip-sleep || sed -i '/grep -qs RUNNING/a\
for p in $(timeout 5 bluealsactl -q list-pcms 2>/dev/null); do\
	! timeout 5 bluealsactl -q info "$p" 2>/dev/null | grep -q "Running: true" || no "Bluetooth sound is playing"\
done' $B/cheip-sleep
sh -n $B/cheip-helper && sh -n $B/cheip-sleep || { sh "$0" balik; exit 1; }
# shell-nya menulis ulang berkas ini dalam 15 detik, dan membaca ulang setelannya
rm -f /etc/asound.conf; for i in 1 2 3 4 5 6 7 8 9 10; do sleep 2; [ -e /etc/asound.conf ] && break; done
grep slave /etc/asound.conf || echo "belum ditulis ulang"
grep -c bluealsactl $B/cheip-sleep; echo "== selesai"
