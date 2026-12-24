#!/bin/sh
# Stream Tube di dalam compositor Cheip, dibuka shell lewat sandbox-nya di tempat Aeri, sama seperti tes di HP.
# Dipakai streamtube-lihat.yml di container alpine:edge, repo di /w: binary-nya di hasil/, tes shell-nya di tes/
set -eu
if [ "$(id -u)" = 0 ]; then
	apk upgrade -q
	apk add -q ca-certificates wayland-libs-client wayland-libs-cursor wayland-libs-egl bubblewrap dbus \
		mesa-dri-gallium mesa-egl mesa-gles mesa-gbm libdrm font-dejavu font-roboto font-noto-emoji fontconfig gstreamer gst-plugins-base \
		libxkbcommon xkeyboard-config eudev-libs libinput-libs
	apk add -q sudo; cd /w/hasil; sh streamtube-tes.sh pasang; cd /
	# YouTube menolak mesin GitHub, jadi semua video diganti film tes ini: kelihatan kalau warnanya salah atau kebalik
	apk add -q ffmpeg; ffmpeg -v error -f lavfi -i testsrc2=s=1280x720:r=30:d=60 -f lavfi -i sine=r=48000:d=60 -c:v libx264 -preset ultrafast -pix_fmt yuv420p /usr/lib/streamtube/film.mp4
	# kartu suaranya: dipakai app lain (nggak bisa dibuka) sampai file ini diganti sama kartu kosong
	echo 'pcm.!default { type hw; card 9; }' > /etc/kartu.conf; chown 10000 /etc/kartu.conf
	sed -i 's|STREAMTUBE_PERF=1|& ALSA_CONFIG_PATH=/usr/share/alsa/alsa.conf:/etc/kartu.conf|' /usr/bin/streamtube
	# satu Short yang pasti ada komentarnya
	sed -i 's|STREAMTUBE_PERF=1|& STREAMTUBE_FILM=/usr/lib/streamtube/film.mp4 STREAMTUBE_SHORT=jNQXAC9IVRw|' /usr/bin/streamtube
	apk add -q perf; (sleep 67; sh /w/hasil/streamtube-tes.sh profil > /w/shots/profil.txt 2>&1) & # selagi komentarnya digeser
	echo "nyala sejak: $(cut -d. -f1 /proc/uptime) detik"; adduser -D -u 10000 cheip
	install -d -m 700 -o cheip -g cheip /run/user /run/user/10000
	chown cheip /w/shots
	exec su cheip -s /bin/sh -c "sh $0"
fi
export HOME=/home/cheip XDG_RUNTIME_DIR=/run/user/10000 XDG_CURRENT_DESKTOP=cheip LIBGL_ALWAYS_SOFTWARE=1
export MESA_GL_VERSION_OVERRIDE=3.1 MESA_GLES_VERSION_OVERRIDE=3.0 CHEIP_APP=streamtube CHEIP_SHOTS=/w/shots
# detik, lalu apa yang dilakukan (titik layar 360x612)
export CHEIP_STEPS='15 opened 1;15 shot 01-beranda;16 tap 330 28;19 shot 02-cari;20 text me at the zoo;24 shot 03-saran;25 key 28;36 shot 04-hasil;37 drag 180 500 180 260;38 drag 180 500 180 260;39 shot 19-hasil-geser;40 drag 180 260 180 500;41 drag 180 260 180 500;42 drag 180 260 180 500;44 tap 180 250;55 shot 05-video;56 tap 180 414;61 shot 06-komentar;62 drag 180 500 180 440;65 shot 07-komentar-geser;66 drag 180 560 180 260;67 drag 180 560 180 260;68 drag 180 560 180 260;69 drag 180 560 180 260;70 drag 180 560 180 260;71 drag 180 560 180 260;72 drag 180 560 180 260;73 drag 180 560 180 260;75 back;78 shot 08-komentar-tutup;79 drag 180 560 180 300;80 drag 180 560 180 300;81 drag 180 560 180 300;82 drag 180 560 180 300;83 drag 180 560 180 300;85 shot 16-saran-geser;86 drag 180 420 180 380;87 shot 17-saran-geser-dikit;88 tap 180 420;98 shot 18-saran-dibuka;99 back;103 tap 180 60;105 tap 338 22;107 shot 09-menu;108 back;110 shot 20-menu-ditutup;114 tap 180 60;115 tap 338 174;117 size 640 360;121 tap 320 100;122 tap 617 22;124 shot 21-menu-miring;125 back;127 shot 22-miring-ditutup;128 back;129 size 360 612;131 back;135 shot 10-mini;136 tap 332 345;139 shot 11-menu-kartu;140 back;142 shot 23-menu-kartu-ditutup;145 tap 135 586;155 shot 12-shorts;156 tap 324 368;163 shot 13-shorts-komentar;164 back;166 shot 14-shorts-tutup;167 drag 180 450 180 150;171 shot 15-shorts-2;186 closed 0'
(sleep 57; sh /w/hasil/streamtube-tes.sh angka > /w/shots/angka.txt 2>&1) &
r=0
# kartunya dilepas app lain di detik 173, terus gantian lewat MPRIS kayak shell r98
cat > /tmp/suara.sh <<'AKHIR'
bilang() { echo "$(cut -d. -f1 /proc/uptime) $1"; [ "$1" = dilepas ] || dbus-send --session --print-reply --dest=org.mpris.MediaPlayer2.streamtube /org/mpris/MediaPlayer2 org.mpris.MediaPlayer2.Player."$1" > /dev/null; }
sleep 173; echo 'pcm.!default { type null; }' > /etc/kartu.conf; bilang dilepas
sleep 3; bilang Pause; sleep 3; bilang Play
AKHIR
timeout 242 dbus-run-session -- sh -c 'sh /tmp/suara.sh > /w/shots/suara.txt 2>&1 & exec /w/tes/cheip-shell-test real_app --ignored --nocapture' > /w/shots/cheip.log 2>&1 || r=$?
cp $XDG_RUNTIME_DIR/cheip-app-linux.streamtube.log /w/shots/app.log || true
L=$HOME/.local/share/cheip-apps/linux.streamtube/mpv.log; head -c 400000 $L > /w/shots/mpv.log || true
{ echo "minta kartu lagi: $(grep -c 'Run command: ao-reload' $L)x"; grep "AO: \[\|Set property: ao\|draining\|drain timeout" $L | uniq -c -f 2 | tail -n 30; } >> /w/shots/suara.txt || true
grep -v "frames so far" /w/shots/cheip.log | tail -n 25; echo "== log Stream Tube"; grep -v '^\[perf\]\|^\[draw\]\|^\[gpu\]' /w/shots/app.log | head -n 30; echo "== suara"; cat /w/shots/suara.txt; echo "== angka"; grep "CPU\|gpu\|putar\|perf" /w/shots/angka.txt; grep "^\[draw\]" /w/shots/app.log
exit $r
