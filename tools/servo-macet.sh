#!/bin/sh
# servo-macet.sh: browser Servo berhenti menjawab: tiap thread-nya sedang menunggu apa.
# Butuh gdb (sudo apk add gdb). Jalankan lewat SSH selagi halamannya macet, lalu salin hasilnya:
#   wget -qO- https://raw.githubusercontent.com/Ydnerr/cheip-servo/main/tools/servo-macet.sh | sudo sh
# Hanya membaca. Isi halaman dan alamat yang dibuka tidak ikut ditulis.
S=${CHEIP_SERVO:-/usr/lib/cheip-servo/cheip-servo}
P=$(for p in /proc/[0-9]*; do [ "$(readlink "$p/exe" 2>/dev/null)" = "$S" ] && echo "${p#/proc/}"; done | head -n 1)
[ -n "$P" ] || { echo "Servo tidak jalan"; exit 1; }
echo "== $(date '+%d/%m %H:%M') $(apk info -v 2>/dev/null | grep -E '^(cheip-servo|gstreamer)-[0-9]' | tr '\n' ' ')"
echo "kartu suara: $(cat /proc/asound/card*/pcm*p/sub*/status 2>/dev/null | head -n 4 | tr -s ' \n' ' ')"
gdb -p "$P" -batch -ex 'set pagination off' -ex 'set print frame-arguments none' -ex 'thread apply all bt 30' 2>/dev/null |
	awk '/^Thread /{ if (n) print n ":" f; n = $0; sub(/^[^"]*"/, "", n); sub(/".*/, "", n); f = "" }
		/^#/{ x = $0; sub(/^#[0-9]+ +(0x[0-9a-f]+ in )?/, "", x); sub(/ .*/, "", x); if (x != "??") f = f " < " x }
		END { print n ":" f }' | sed 's/: < /: /' | cut -c1-400 | sort | uniq -c
echo "== selesai"
