#!/bin/bash
# Ferro selalu kebuka? Ditutup paksa lalu dibuka lagi 14 kali (layarnya kadang baru ganti ukuran),
# terus warna dan huruf HP-nya diganti waktu Ferro kebuka: prosesnya harus tetap yang sama.
set -u
P=io.github.ydnerr.ferro; F=foto; mkdir -p $F
a() { adb shell "$@"; }
depan() { echo "$1: pid $(a pidof $P) $(a dumpsys activity activities | grep -m1 -o 'topResumedActivity=.*' | cut -c1-110)"; }
a wm size 1080x2376; a wm density 480; a settings put global hide_error_dialogs 1
adb install -r -g "$1" || exit 1
a wm dismiss-keyguard; a input keyevent 3; sleep 20; adb logcat -c; adb logcat -G 16M
{ for i in $(seq 1 14); do
    [ $((i % 3)) = 0 ] && a wm density $((420 + i * 4))
    a am force-stop $P; a am start -n $P/app.aerimusic.android.AeriActivity > /dev/null; sleep 7; depan "buka $i"
  done
  adb exec-out screencap -p > $F/mulai.png
  # Layarnya ganti ukuran persis sebelum dibuka, dari kecil ke gede. Kalau nggak kebuka, ambil lognya.
  for i in $(seq 1 16); do
    a wm size 540x1188; a wm density 240; sleep 4; a wm size 1080x2376; a wm density 480; a am force-stop $P; [ $((i % 2)) = 0 ] && sleep 1
    a am start -n $P/app.aerimusic.android.AeriActivity > /dev/null; sleep 7; depan "ukuran $i"
    [ -n "$(a pidof $P)" ] || a "run-as $P cat files/ferro.log" | cut -c1-300 | tail -40 | tee -a $F/gagal.log
  done
  for w in FF0000 00C853; do
    a "settings put secure theme_customization_overlay_packages '{\"android.theme.customization.system_palette\":\"$w\",\"android.theme.customization.accent_color\":\"$w\",\"android.theme.customization.color_source\":\"preset\"}'"
    sleep 8; depan "warna $w"
  done
  a settings put secure font_weight_adjustment 300; sleep 6; depan "huruf tebal"
  a cmd uimode night yes; sleep 5; depan "mode gelap"
  a settings put system font_scale 1.15; sleep 5; depan "huruf gede"; } | tee $F/mulai.txt
adb exec-out screencap -p > $F/mulai-akhir.png
adb logcat -d -b main,system,crash,events > /tmp/semua.log
grep -E "ferro|Ferro|aeri|AndroidRuntime|DEBUG  |Fatal|wm_relaunch|wm_destroy|am_proc_died|am_kill|am_crash|Zygote|surfaceflinger.*error|EGL" /tmp/semua.log | cut -c1-260 | tail -1500 > $F/mulai.log
