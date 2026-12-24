#!/bin/sh
# Stream Tube di dalam compositor Cheip, dibuka shell lewat sandbox-nya di tempat Aeri, sama seperti tes di HP.
# Dipakai streamtube-lihat.yml di container alpine:edge, repo di /w: binary-nya di hasil/, tes shell-nya di tes/
set -eu
if [ "$(id -u)" = 0 ]; then
	apk upgrade -q
	apk add -q ca-certificates wayland-libs-client wayland-libs-cursor wayland-libs-egl bubblewrap dbus \
		mesa-dri-gallium mesa-egl mesa-gles mesa-gbm libdrm font-dejavu font-roboto font-noto-emoji fontconfig gstreamer gst-plugins-base \
		libxkbcommon xkeyboard-config eudev-libs libinput-libs
	apk add -q sudo; cd /w/hasil
	# HP-nya sekarang: build 1-10 numpang di Aeri. Habis "pasang", Aeri dan data Stream Tube harus di tempat masing-masing
	D=$HOME/.local/share/cheip-apps; mkdir -p /usr/lib/ytm-rs $D/linux.ytm-rs/.local/share/StreamTube
	printf '#!/bin/sh\necho Aeri\n' > /usr/lib/ytm-rs/ytm-rs.sh; cp streamtube /usr/lib/ytm-rs/; echo "numpang" > /usr/bin/ytm-rs
	echo '{"codec_pref": "h264"}' > $D/linux.ytm-rs/.local/share/StreamTube/settings.json
	sh streamtube-tes.sh pasang; tail -n 1 /usr/bin/ytm-rs /usr/bin/streamtube; cat $D/linux.streamtube/.local/share/StreamTube/settings.json; ls /usr/lib/ytm-rs /usr/lib/streamtube
	sh streamtube-tes.sh copot; A=ytm-rs sh streamtube-tes.sh pasang; cd /
	# YouTube menolak mesin GitHub, jadi semua video diganti film tes ini: kelihatan kalau warnanya salah atau kebalik
	apk add -q ffmpeg; ffmpeg -v error -f lavfi -i testsrc2=s=1280x720:r=30:d=60 -f lavfi -i sine=r=48000:d=60 -c:v libx264 -preset ultrafast -pix_fmt yuv420p /usr/lib/ytm-rs/film.mp4
	apk add -q alsa-utils; mkdir -p /etc/alsa/conf.d # suaranya lewat setelan HP: langsung ke kartu, 16 bit
	printf 'pcm.!default { type plug; slave { pcm "hw:0,0"; format S16_LE; } }\nctl.!default { type hw; card 0; }\n' > /etc/alsa/conf.d/50-rolex.conf
	# satu Short yang pasti ada komentarnya
	sed -i 's|STREAMTUBE_PERF=1|& STREAMTUBE_FILM=/usr/lib/ytm-rs/film.mp4 STREAMTUBE_SHORT=jNQXAC9IVRw|' /usr/bin/ytm-rs
	apk add -q perf; (sleep 60; A=ytm-rs sh /w/hasil/streamtube-tes.sh profil > /w/shots/profil.txt 2>&1) & # selagi komentarnya digeser
	echo "nyala sejak: $(cut -d. -f1 /proc/uptime) detik"; adduser -D -u 10000 cheip
	install -d -m 700 -o cheip -g cheip /run/user /run/user/10000
	chown cheip /w/shots
	exec su cheip -s /bin/sh -c "sh $0"
fi
export HOME=/home/cheip XDG_RUNTIME_DIR=/run/user/10000 XDG_CURRENT_DESKTOP=cheip LIBGL_ALWAYS_SOFTWARE=1
export MESA_GL_VERSION_OVERRIDE=3.1 MESA_GLES_VERSION_OVERRIDE=3.0 CHEIP_APP=ytm-rs CHEIP_SHOTS=/w/shots
# detik, lalu apa yang dilakukan (titik layar 360x612)
export CHEIP_STEPS='15 opened 1;15 shot 01-beranda;16 tap 330 28;19 shot 02-cari;20 text me at the zoo;24 shot 03-saran;25 key 28;36 shot 04-hasil;37 tap 180 250;48 shot 05-video;49 tap 180 414;54 shot 06-komentar;55 drag 180 500 180 440;58 shot 07-komentar-geser;59 drag 180 560 180 260;60 drag 180 560 180 260;61 drag 180 560 180 260;62 drag 180 560 180 260;63 drag 180 560 180 260;64 drag 180 560 180 260;65 drag 180 560 180 260;66 drag 180 560 180 260;68 back;71 shot 08-komentar-tutup;72 tap 180 60;74 tap 338 22;76 shot 09-menu;77 tap 180 100;79 back;83 shot 10-mini;84 tap 332 345;87 shot 11-menu-kartu;88 tap 100 60;90 back;93 tap 135 586;103 shot 12-shorts;104 tap 324 368;111 shot 13-shorts-komentar;112 back;114 shot 14-shorts-tutup;115 drag 180 450 180 150;119 shot 15-shorts-2;134 closed 0'
(sleep 50; A=ytm-rs sh /w/hasil/streamtube-tes.sh angka > /w/shots/angka.txt 2>&1) &
r=0
# app lain megang kartu suaranya waktu videonya mulai (detik 40), terus gantian lewat MPRIS kayak shell r98
cat > /tmp/suara.sh <<'AKHIR'
main() { aplay -q -N -D hw:0,0 -f S16_LE -r 48000 -c 2 -d "$1" /dev/zero 2> /dev/null; }
bilang() { dbus-send --session --print-reply --dest=org.mpris.MediaPlayer2.streamtube /org/mpris/MediaPlayer2 org.mpris.MediaPlayer2.Player."$1" > /dev/null; }
hasil() { if [ $1 = $2 ]; then echo "OK $3"; else echo "SALAH $3"; fi; }
sleep 30; main 22; echo "kartu dilepas app lain: detik 52"
sleep 69; r=0; main 1 || r=1; hasil $r 1 "lagi muter: kartunya dipegang"
bilang Pause; sleep 1; r=0; main 2 || r=1; hasil $r 0 "di-pause: kartunya dilepas"
bilang Play; sleep 2; r=0; main 1 || r=1; hasil $r 1 "diputar lagi: kartunya dipegang"
AKHIR
timeout 210 dbus-run-session -- sh -c 'sh /tmp/suara.sh > /w/shots/suara.txt 2>&1 & exec /w/tes/cheip-shell-test real_app --ignored --nocapture' > /w/shots/cheip.log 2>&1 || r=$?
cp $XDG_RUNTIME_DIR/cheip-app-linux.ytm-rs.log /w/shots/app.log || true
head -c 400000 $HOME/.local/share/cheip-apps/linux.ytm-rs/mpv.log > /w/shots/mpv.log || true
grep -v "frames so far" /w/shots/cheip.log | tail -n 25; echo "== log Stream Tube"; grep -v '^\[perf\]' /w/shots/app.log | head -n 30; echo "== suara"; cat /w/shots/suara.txt; grep "AO: \|Set property: ao\|Failed to init" /w/shots/mpv.log; echo "== angka"; grep "CPU\|gpu\|putar\|perf" /w/shots/angka.txt
exit $r
