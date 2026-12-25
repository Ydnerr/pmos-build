#!/bin/bash
# Gambar tiap tema buat pemilih tema Ferro: satu lagu yang cover, judul, dan liriknya bikinan sendiri.
set -u
P=io.github.ydnerr.ferro; A=$P/app.aerimusic.android.AeriActivity; F=foto; mkdir -p $F
a() { adb shell "$@"; }
tap() { a input tap $(($1 * 3)) $(($2 * 3)); sleep "$3"; }
a wm size 1080x2376; a wm density 480; a settings put global hide_error_dialogs 1; a settings put system screen_off_timeout 1800000
adb install -r -g "$1" || exit 1
ffmpeg -v error -y -f lavfi -i "sine=frequency=330:duration=60" -c:a aac tema.m4a
python3 - <<'PY'
import gzip, json
baris = ["Turn it up a little more", "Every word lights up right on the beat", "Sing it loud or sing it wrong", "Nobody here is keeping score",
         "Play it again before we go", "The sea is glowing, the night is slow", "Stay until the chorus ends"]
mulai = [0, 4500, 18000, 24000, 30000, 36000, 42000, 50000]
def larik(n, teks):
    kata = teks.split(); d = (mulai[n + 1] - mulai[n] - 500) // len(kata); bagian = []
    for i, k in enumerate(kata):
        t = mulai[n] + i * d
        if i: bagian.append(dict(start=t, dur=0, text=" ", bg=False))
        bagian.append(dict(start=t, dur=d, text=k, bg=False))
    return dict(start=mulai[n], dur=mulai[n + 1] - mulai[n] - 500, text=teks, parts=bagian, agent=None, instrumental=False, translations=[], romanization=None, timed_roman=[])
lirik = dict(lines=[larik(n, t) for n, t in enumerate(baris)], sync="Word", provider="BLyricsRich", language=None, songwriters=[], unison=None)
gzip.open("lirik.json.gz", "wt").write(json.dumps(dict(version=1, video_id="tema0000001", set=dict(sources=[lirik]))))
cover = [dict(url="https://raw.githubusercontent.com/Ydnerr/pmos-build/aeri-android/tools/sampul.jpg", width=900, height=900)]
lagu = dict(id="tema0000001", title="Mercusuar", artists=[dict(name="Ferro", id=None)], album=None, duration=60, thumbs=cover, track_nr=None, plays=None)
json.dump(dict(tema0000001=dict(path="/data/user/0/io.github.ydnerr.ferro/files/lagu/tema.m4a", duration_ms=60000, loudness_db=None, track=lagu)), open("downloads.json", "w"))
PY
adb push -q tema.m4a lirik.json.gz downloads.json /data/local/tmp/; a chmod 644 /data/local/tmp/tema.m4a /data/local/tmp/lirik.json.gz /data/local/tmp/downloads.json
a "run-as $P sh -c 'mkdir -p files/lagu files/lyrics_custom; cd files; cp /data/local/tmp/tema.m4a lagu/; cp /data/local/tmp/lirik.json.gz lyrics_custom/tema0000001.json.gz; cp /data/local/tmp/downloads.json .'"
a wm dismiss-keyguard; a am start -W -n $A > /dev/null; sleep 20
set -- $(a dumpsys window displays | grep -oP 'ITYPE_NAVIGATION_BAR frame=\[\K[0-9,\]\[]+' | head -1 | tr -s '][,' ' '); bawah=$((${2:-2304} / 3))
set -- $(a dumpsys window displays | grep -oP 'ITYPE_STATUS_BAR frame=\[\K[0-9,\]\[]+' | head -1 | tr -s '][,' ' '); atas=$((${4:-72} / 3))
tap 225 $((bawah - 28)) 4; tap 154 $((atas + 231)) 4; tap 50 $((atas + 286)) 1; a cmd media_session dispatch pause; sleep 2; adb exec-out screencap -p > $F/0-lagu.png
sleep 40; a am force-stop $P; a "run-as $P cat files/app.ron" > app.ron; grep -oE '"[a-z_]+":' app.ron | tr '\n' ' ' > $F/kunci.txt
# Lebar 960 titik: cover dan lirik bersebelahan. Bar atas (36) dan bawah HP dipotong belakangan, sisanya 1440x900.
a wm size 1440x1028; a wm density 240; sleep 3
for t in aeri classic $(ls aeri/android/themes/presets | sed 's/\.json$//'); do
  a am force-stop $P; sed -E "s/(\"theme\": *)\"[^\"]*\"/\1\"$t\"/; s/(\"np_art\": *)\"1\"/\1\"0\"/" app.ron > satu.ron; grep -q "\"$t\"" satu.ron || echo "tema $t nggak kepasang"
  adb push -q satu.ron /data/local/tmp/app.ron; a chmod 644 /data/local/tmp/app.ron; a "run-as $P cp /data/local/tmp/app.ron files/app.ron"
  a am start -n $A > /dev/null; sleep 6; a input keyevent 62; sleep 1; a input keyevent 42; sleep 7
  adb exec-out screencap -p > "$F/tema-$t.png"
done 2>&1 | tee $F/tema.txt
a "run-as $P cat files/ferro.log" > $F/aeri.log
