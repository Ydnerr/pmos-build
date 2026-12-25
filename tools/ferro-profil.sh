#!/bin/bash
# Ke mana waktu CPU tiap gambar waktu halaman digeser: simpleperf di thread yang menggambar.
set -u
P=io.github.ydnerr.ferro; F=foto; mkdir -p $F
a() { adb shell "$@"; }
adb root; sleep 3; adb wait-for-device
a wm size 540x1188; a wm density 240; a settings put system screen_off_timeout 1800000
adb install -r -g "$1" || exit 1
a wm dismiss-keyguard; a am start -W -n $P/app.aerimusic.android.AeriActivity; sleep 25
adb exec-out screencap -p > $F/profil-home.png
rekam() {   # nama, lalu yang dikerjain selama direkam
  a "simpleperf record -p $(a pidof $P) -e cpu-clock -f 2000 --call-graph fp --duration 14 -o /data/local/tmp/$1.data" > /dev/null 2>&1 & sleep 2
  $2; wait
  r() { a "simpleperf report -i /data/local/tmp/$n.data $*" 2>&1; }; n=$1
  tid=$(r --sort tid | grep -E '^[ 0-9.]+%' | head -1 | awk '{print $2}')
  { echo "== $1, thread $tid"; r --sort tid | head -12; r --tids "$tid" --sort dso | head -16
    echo "-- sendiri"; r --tids "$tid" --sort symbol | grep -E '^[ 0-9.]+%' | head -70
    echo "-- sama yang dipanggilnya"; r --tids "$tid" --children --sort symbol | grep -E '^[ 0-9.]+%' | head -260; } | cut -c1-230 > "$F/profil-$1.txt"
}
geser() { for _ in $(seq 1 11); do a input swipe 270 800 270 300 150; sleep 0.25; a input swipe 270 300 270 800 150; sleep 0.25; done; }
rekam home geser
a input tap 300 78; sleep 1; a input text hindia; a input keyevent 66; sleep 10; adb exec-out screencap -p > $F/profil-hasil.png
rekam hasil geser
a "run-as $P cat files/ferro.log" > $F/profil-aeri.log
