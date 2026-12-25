#!/bin/bash
# Aeri A di emulator seukuran vivo X60: foto tiap layar, terus lagu berikutnya waktu layar mati.
# Lagunya bikinan sendiri, karena YouTube nolak alamat server GitHub.
set -u
P=io.github.ydnerr.aeri; F=foto; mkdir -p $F
a() { adb shell "$@"; }
foto() { adb exec-out screencap -p > "$F/$1.png"; }
tap() { a input tap $(($1 * 3)) $(($2 * 3)); sleep "${3:-3}"; }   # titik, layarnya 360 x 792
judul() { a dumpsys media_session | grep -A40 "$P" | grep -oP 'description=\K[^,]*' | head -1; }

a wm size 1080x2376; a wm density 480; a settings put system screen_off_timeout 1800000
adb install -r -g "$1" || exit 1

# empat lagu 20 detik di Library > Downloads
isi=; mkdir -p lagu
for i in 1 2 3 4; do
  ffmpeg -v error -y -f lavfi -i "sine=frequency=$((220 * i)):duration=20" -f lavfi -i "color=c=0x$((i * 2))04060:s=544x544:d=1" -map 0 -map 1 -frames:v 1 -c:v mjpeg \
    -disposition:v attached_pic -c:a aac -b:a 128k -metadata title="Lagu $i 日本語" -metadata artist="Penyanyi $i" -metadata album="Album tes" "lagu/$i.m4a"
  adb push -q "lagu/$i.m4a" /data/local/tmp/; a chmod 644 "/data/local/tmp/$i.m4a"
  isi="$isi${isi:+,}\"tes0000000$i\":{\"path\":\"/data/user/0/$P/files/lagu/$i.m4a\",\"duration_ms\":20000,\"loudness_db\":null}"
done
echo "{$isi}" > downloads.json; adb push -q downloads.json /data/local/tmp/; a chmod 644 /data/local/tmp/downloads.json
a "run-as $P sh -c 'mkdir -p files/lagu && cp /data/local/tmp/*.m4a files/lagu/ && cp /data/local/tmp/downloads.json files/'"

adb logcat -c
a am start -W -n $P/app.aerimusic.android.AeriActivity | tee $F/mulai.txt
sleep 5; foto 01-baru-buka; sleep 20; foto 02-home
a dumpsys window displays | grep -iE "navigationBars|statusBars|cutout" | head -20 > $F/insets.txt
bawah=$(a dumpsys window displays | grep -oP 'NAVIGATION_BAR.*?frame=\[0,\K[0-9]+' | head -1); bawah=$((${bawah:-2376} / 3)); echo "bawah=$bawah" >> $F/insets.txt
tab=$((bawah - 28))
tap 135 $tab 12; foto 03-explore
tap 315 $tab; foto 04-settings
a input keyevent 4; sleep 2
tap 225 $tab 5; foto 05-library
tap 45 $tab; tap 200 52; a input text hindia; sleep 5; foto 06-cari-keyboard
a input keyevent 66; sleep 12; foto 07-hasil

a "run-as $P cat files/aeri.log" > $F/aeri.log
adb logcat -d | grep -iE "aeri|AndroidRuntime|DEBUG  |libc    |playback" | tail -300 > $F/logcat.log
