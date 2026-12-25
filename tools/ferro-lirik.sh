#!/bin/bash
# Lirik Ferro tanpa server Aeri: satu lagu beneran (suaranya bikinan) dicari sekali, terus harus
# kebaca lagi dari HP tanpa internet. Liriknya sendiri nggak difoto dan nggak masuk log.
set -u
P=io.github.ydnerr.ferro; F=foto; mkdir -p $F
a() { adb shell "$@"; }
tap() { a input tap $(($1 * 3)) $(($2 * 3)); sleep "${3:-3}"; }
a wm size 1080x2376; a wm density 480; adb install -r -g "$1" || exit 1
ffmpeg -v error -y -f lavfi -i "sine=frequency=440:duration=20" -c:a aac -b:a 128k 1.m4a
echo '{"tes00000001":{"path":"/data/user/0/'$P'/files/1.m4a","duration_ms":197000,"loudness_db":null,"track":{"id":"tes00000001","title":"Evaluasi","artists":[{"name":"Hindia","id":null}],"album":null,"duration":197,"thumbs":[],"track_nr":null,"plays":null}}}' > downloads.json
adb push -q 1.m4a downloads.json /data/local/tmp/; a "chmod 644 /data/local/tmp/1.m4a /data/local/tmp/downloads.json"
a "run-as $P sh -c 'mkdir -p files; cp /data/local/tmp/1.m4a /data/local/tmp/downloads.json files/'"
putar() { a am start -W -n $P/app.aerimusic.android.AeriActivity > /dev/null; sleep 20; tap 225 740 4; tap 154 255 4; tap 50 310 15; }
a wm dismiss-keyguard; putar; a am force-stop $P; a svc wifi disable; a svc data disable; sleep 3; putar
{ for f in ferro.prev.log ferro.log; do a "run-as $P cat files/$f" | grep -i lyric | cut -c1-400 | sed "s/^/$f: /"; done
  a "run-as $P ls -l files/lyrics_cache"; } | tee $F/lirik.txt
