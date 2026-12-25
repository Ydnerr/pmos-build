#!/bin/bash
# Ferro di emulator seukuran vivo X60: foto tiap layar, terus lagu berikutnya waktu layar mati.
# Lagunya bikinan sendiri, karena YouTube nolak alamat server GitHub.
set -u
P=io.github.ydnerr.ferro; F=foto; mkdir -p $F
a() { adb shell "$@"; }
foto() { adb exec-out screencap -p > "$F/$1.png"; }
k=30; tap() { a input tap $(($1 * k / 10)) $(($2 * k / 10)); sleep "${3:-3}"; }   # titik, layarnya 360 x 792
isi() { tap "$1" $((atas + $2)) "${3:-3}"; }                       # titik di bawah status bar
sesi() { a dumpsys media_session | grep -A20 "package=$P" | grep -oP 'state=PlaybackState \{state=\K[^,]*|position=\K[0-9]+|description=.*' | head -4 | tr '\n' ' '; }

a wm size 1080x2376; a wm density 480; a settings put system screen_off_timeout 1800000; a settings put global hide_error_dialogs 1
adb install -r -g "$1" || exit 1

# sepuluh lagu 20 detik di Library > Downloads, covernya dari web kayak lagu beneran
isi=; mkdir -p lagu
C='[{"url":"https://raw.githubusercontent.com/grapedjuice/ytm-rs/main/assets/icon/icon.png","width":544,"height":544}]'
for i in $(seq 0 9); do
  ffmpeg -v error -y -f lavfi -i "sine=frequency=$((220 * i + 220)):duration=20" -c:a aac -b:a 128k "lagu/$i.m4a"
  adb push -q "lagu/$i.m4a" /data/local/tmp/; a chmod 644 "/data/local/tmp/$i.m4a"
  T="{\"id\":\"tes0000000$i\",\"title\":\"Lagu $i 日本語 🎵\",\"artists\":[{\"name\":\"Penyanyi $i\",\"id\":null}],\"album\":null,\"duration\":20,\"thumbs\":$C,\"track_nr\":null,\"plays\":null}"
  # satu lagu beneran, buat lihat liriknya disimpan (nggak pernah difoto). Panjangnya harus cocok.
  ms=20000; [ $i = 1 ] && ms=197000 && T=$(sed 's/Lagu 1 日本語 🎵/Evaluasi/; s/Penyanyi 1/Hindia/; s/"duration":20/"duration":197/' <<< "$T")
  isi="$isi${isi:+,}\"tes0000000$i\":{\"path\":\"/data/user/0/$P/files/lagu/$i.m4a\",\"duration_ms\":$ms,\"loudness_db\":null,\"track\":$T}"
done
echo "{$isi}" > downloads.json; adb push -q downloads.json /data/local/tmp/; a chmod 644 /data/local/tmp/downloads.json
a "run-as $P sh -c 'cd files 2>/dev/null || { mkdir files; cd files; }; mkdir -p lagu; for i in 0 1 2 3 4 5 6 7 8 9; do cp /data/local/tmp/\$i.m4a lagu/; done; cp /data/local/tmp/downloads.json .; ls -l . lagu'"
adb logcat -c; a wm dismiss-keyguard
a am start -W -n $P/app.aerimusic.android.AeriActivity | tee $F/mulai.txt
sleep 5; foto 01-baru-buka; sleep 20; foto 02-home
a dumpsys window displays | grep -iE "navigationBars|statusBars|cutout" | head -20 > $F/insets.txt
inset() { a dumpsys window displays | grep -oP "ITYPE_$1 frame=\\[\\K[0-9,\\]\\[]+" | head -1 | tr -s '][,' ' '; }
ukuran() {
  set -- $(inset NAVIGATION_BAR); bawah=$((${2:-2304} * 10 / k)); tab=$((bawah - 28))
  set -- $(inset STATUS_BAR); atas=$((${4:-72} * 10 / k)); echo "atas=$atas bawah=$bawah" | tee -a $F/insets.txt
}
ukuran
# [saran] di pesan commit: cuma bagian saran pencarian.
if [ -z "${BAGIAN:-}" ]; then

isi 200 28; a input text hindia; a input keyevent 66; sleep 10; foto 07-hasil
isi 320 461 3; foto 07b-menu-lagu; tap 230 589 6; foto 07c-info-lagu; a input keyevent 4; sleep 2
isi 80 186 10; foto 08-artis
a input swipe 540 1700 540 700 250; sleep 3; foto 09-artis-bawah
isi 80 576 10; foto 09b-album
a input keyevent 4; sleep 2; a input keyevent 4; sleep 2

# lebih dari tiga lagu, layarnya mati
tap 225 $tab 4; isi 154 231 4; foto 10-unduhan
isi 50 286 5; foto 11-putar
tap 150 $((tab - 60)) 5; foto 12-pemutar; isi 331 36 3; foto 12a-menu-pemutar; a input keyevent 4; sleep 1
tap 225 $((bawah - 27)) 3; foto 12b-berikutnya; a input swipe 852 824 852 1390 1500; sleep 2; foto 12d-dipindah; tap 135 $((bawah - 27)) 6; foto 12c-lirik; tap 45 $((bawah - 27)) 2
a cmd statusbar expand-notifications; sleep 3; foto 13-notifikasi; a cmd statusbar collapse; sleep 1
a dumpsys media_session > $F/sesi.txt
a locksettings set-disabled false; a input keyevent 26; mati=$(date +%s)
catat() { echo "$(($(date +%s) - mati)) detik, $1: $(sesi)" | tee -a $F/layar-mati.txt; }
for _ in 1 2 3 4 5; do catat "layar mati"; sleep 8; done
a dumpsys battery unplug; a dumpsys deviceidle force-idle
for _ in 1 2 3 4 5; do catat "HP tidur (doze)"; sleep 8; done
a dumpsys deviceidle unforce; a dumpsys battery reset
for t in pause play next; do a cmd media_session dispatch $t; sleep 2; catat "tombol headset $t"; done
adb emu gsm call 5551234; sleep 5; catat "ditelepon"; adb emu gsm cancel 5551234; sleep 4; catat "telepon selesai"
a dumpsys power | grep -iE "aeri|mWakefulness=" >> $F/layar-mati.txt
a input keyevent 224; sleep 3; foto 14-layar-kunci
a wm dismiss-keyguard; sleep 4; foto 15-balik
a input keyevent 4; sleep 2; foto 16-back
tap 45 $tab 5; foto 16b-home-mix
a input keyevent 4; sleep 1; a input keyevent 4; sleep 1; a input keyevent 4; sleep 1; a input keyevent 4; sleep 3; foto 17-back-habis
a input swipe 540 1900 540 500 200; sleep 3; foto 17b-laci-app
a dumpsys activity activities | grep -m3 -iE "ResumedActivity|topResumed" >> $F/layar-mati.txt; echo "di belakang: $(sesi)" >> $F/layar-mati.txt
a am start -n $P/app.aerimusic.android.AeriActivity > /dev/null; sleep 4; foto 18-dibuka-lagi
a settings put system accelerometer_rotation 0; a settings put system user_rotation 1; sleep 4; foto 19-miring
a settings put system user_rotation 0; sleep 4; foto 20-tegak-lagi
# Lagu dari HP, terus jeda: lagu YouTube ditolak di sini, dan pesannya nutupin yang mau diketuk.
tap 225 $tab 4; isi 154 231 4; isi 50 286 2; a cmd media_session dispatch pause; sleep 9
tap 315 $tab; foto 20b-setelan; isi 70 587; foto 21-setelan-suara; a input swipe 540 1900 540 900 250; sleep 3; foto 21b-kualitas; a input keyevent 4; sleep 2
isi 70 413; foto 21d-tema; tap 109 260 3; foto 21e-dropdown; a input keyevent 4; sleep 1; a input keyevent 4; sleep 2
a input swipe 540 1900 540 500 250; sleep 3; foto 22-setelan-bawah
tap 150 614 4; foto 22b-tentang; a input swipe 540 1900 540 500 250; sleep 3; foto 22c-tentang-bawah; a input keyevent 4; sleep 1; a input keyevent 4; sleep 2

# kartu Hasil teratas, terus cover gedenya harus udah tajam begitu pemutarnya kebuka
a am start -n $P/app.aerimusic.android.AeriActivity > /dev/null; sleep 2; tap 45 $tab 3; isi 200 28; a input text hindia%sevaluasi; a input keyevent 66; sleep 10; foto 23-hasil-lagu
# YouTube nolak alamat server GitHub, 2 sampai 15 detik kemudian: pesannya ada tombol Sign in.
isi 120 470 0; for _ in $(seq 1 30); do a "run-as $P tail -n 4 files/ferro.log" | grep -q "play .*refusing" && break; sleep 0.7; done; sleep 1; foto 23b-ditolak
tap 278 $((bawah - 205)) 9; foto 23c-masuk; a input keyevent 4; sleep 2; tap 150 $((tab - 60)) 0; foto 24-cover-baru-buka; sleep 2; foto 25-cover
tap 36 $((bawah - 104)); tap 324 $((bawah - 104)) 12; foto 25b-acak-ulang; tap 315 $((bawah - 27)) 6; foto 25c-terkait; tap 45 $((bawah - 27)) 2; a input keyevent 4; sleep 2; a input keyevent 4; sleep 2

# Kelancaran, layarnya dikecilin biar GPU bohongannya nggak ikut nahan. Yang dilihat "ms of work".
a wm size 540x1188; a wm density 240; k=15; sleep 5; ukuran
ukur() { echo "$1:"; a "run-as $P cat files/ferro.log" | grep 'frames a second' | tail -n "$2" | cut -d']' -f2; }
geser() { for _ in $(seq 1 8); do a input swipe 270 800 270 400 150; sleep 0.4; a input swipe 270 400 270 800 150; sleep 0.4; done; }
{ tap 45 $tab 5; geser; ukur "geser Home" 3
  tap 225 $tab 4; isi 154 231 4; isi 50 286 5; foto 26-kecil; geser; ukur "geser daftar, lagunya jalan" 3
  tap 150 $((tab - 60)) 12; foto 27-kecil-pemutar; ukur "pemutar didiemin" 2
  for _ in 1 2 3 4 5 6; do a input keyevent 4; sleep 0.6; tap 150 $((tab - 60)) 0.6; done; ukur "buka tutup pemutar" 2; } | tee $F/fps.txt

a "run-as $P ls -laR files" > $F/files.txt 2>&1
a "run-as $P cat files/ferro.log" > $F/aeri.log 2>&1
a ps -A -o PID,RSS,NAME | grep -i aeri >> $F/files.txt
adb logcat -d | grep -iE "aeri|AndroidRuntime|DEBUG  |playback" | grep -vE "VM exiting|libc    " | tail -300 > $F/logcat.log

# Mode terang: jam di status bar harus gelap, dan putih lagi di atas pemutar.
a wm size 1080x2376; a wm density 480; k=30; a am force-stop $P; a "run-as $P cat files/app.ron" > app.ron
sed -i 's/"appearance": *"[a-z]*"/"appearance":"light"/' app.ron; grep -o '"appearance":"[a-z]*"' app.ron
adb push -q app.ron /data/local/tmp/; a chmod 644 /data/local/tmp/app.ron; a "run-as $P cp /data/local/tmp/app.ron files/app.ron"
a am start -n $P/app.aerimusic.android.AeriActivity > /dev/null; sleep 15; ukuran; foto 28-terang
tap 150 $((tab - 60)) 5; foto 28b-terang-pemutar; a input keyevent 4; sleep 2; tap 315 $tab; foto 28c-terang-setelan
# Habis update: kartu "Yang baru" harus isinya catatan rilis Ferro, dan muat di layar.
a am force-stop $P; sed -E 's/("appearance": *)"[a-z]*"/\1"dark"/; s/("last_version": *)"[^"]*"/\1"0.4.9"/' app.ron > baru.ron
adb push -q baru.ron /data/local/tmp/app.ron; a chmod 644 /data/local/tmp/app.ron; a "run-as $P cp /data/local/tmp/app.ron files/app.ron"
a am start -n $P/app.aerimusic.android.AeriActivity > /dev/null; sleep 12; foto 29-yang-baru
fi
# Saran pencarian di atas keyboard: digeser jari pelan, baru dipilih. Keyboard cuma boleh disuruh
# nutup sekali per geser, dan muncul lagi waktu kotaknya dipencet (kedip-kedip di vivo, 25 Des 20:16).
ime() { a dumpsys input_method | grep -oE 'SoftInputShowHide[A-Za-z]* ?#[0-9]+' | grep -oE '[0-9]+$' | sort -n | tail -1; }
suruh() { n=$(ime); "${@:2}"; sleep 2; echo "$1: $(($(ime) - n)) perintah ke keyboard, $(a dumpsys input_method | grep -m1 -oE 'mInputShown=[a-z]+')"; }
a settings put secure show_ime_with_hard_keyboard 1; isi 200 28 3; a input text love; sleep 5; foto 30-saran
{ suruh "digeser" a input swipe 540 1150 540 500 1500; foto 30b-saran-digeser; suruh "digeser lagi" a input swipe 540 1150 540 500 1500
  suruh "kotaknya dipencet" isi 200 28 1; foto 30d-ngetik-lagi; suruh "dipencet lagi" isi 200 28 1; suruh "digeser cepat" a input swipe 540 1150 540 500 150; } | tee $F/keyboard.txt
a dumpsys input_method | grep -A3 SoftInputShowHide > $F/keyboard-riwayat.txt
tap 150 $((atas + 240)) 8; foto 30c-saran-dipilih; a settings put secure show_ime_with_hard_keyboard 0
if [ -n "${BAGIAN:-}" ]; then a "run-as $P cat files/ferro.log" > $F/aeri.log; exit; fi
# Warna HP ganti waktu Ferro kebuka, kayak habis ganti wallpaper: prosesnya harus tetap yang sama.
p=$(a pidof $P); a "settings put secure theme_customization_overlay_packages '{\"android.theme.customization.system_palette\":\"FF0000\",\"android.theme.customization.color_source\":\"preset\"}'"; sleep 8
echo "warna HP ganti: pid $p, sekarang $(a pidof $P)" | tee $F/warna.txt
adb logcat -d -b main,system,crash,events -t 4000 | grep -E "ferro|aeri|AndroidRuntime|DEBUG  |Fatal|wm_relaunch|wm_destroy|am_proc_died|am_kill|am_crash|Zygote|EGL" | tail -300 > $F/terang.log
a "run-as $P cat files/ferro.log" > $F/terang-ferro.log
