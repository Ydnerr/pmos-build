#!/bin/sh
# servo-ukur.sh tes      cheip-servo disetir shell tiruan: tes.txt, keluar 1 kalau ada yang gagal
# servo-ukur.sh situs    foto dan memori situs-situs di tools/servo-situs.txt
# servo-ukur.sh geser    kerja CPU per frame waktu halaman digeser, dengan beberapa setelan
# servo-ukur.sh memori   memorinya di beberapa situs, disandingkan dengan Cheip Web (WebKit): angka.txt
# Dijalankan di container alpine:edge oleh build-servo.yml: /w = repo, /w/servo-hasil/cheip-servo =
# programnya, /w/cheip = source Cheip OS. Gambar dan log ikut di /w/servo-foto.
set -u
F=/w/servo-foto; mkdir -p $F
apk upgrade -q
apk add -q weston weston-clients weston-shell-kiosk weston-backend-headless mesa-dri-gallium mesa-egl mesa-gles font-dejavu fontconfig freetype libstdc++ libxkbcommon wayland-libs-client wayland-libs-cursor wayland-libs-egl ca-certificates python3 py3-pillow dbus gst-plugins-good gst-plugins-bad gst-libav || exit 1
export XDG_RUNTIME_DIR=/tmp/run; mkdir -m 700 $XDG_RUNTIME_DIR
# dalam titik: 360x612 skala 2 = bagian layar yang didapat sebuah app
weston --debug --backend=headless --renderer=pixman --width=360 --height=612 --scale=${SKALA:-2} --shell=kiosk --socket=servo --idle-time=0 > $F/weston.log 2>&1 &
sleep 3
export WAYLAND_DISPLAY=servo XDG_SESSION_TYPE=wayland LIBGL_ALWAYS_SOFTWARE=1
# nama GPU di HP (Adreno 308): Servo menggambar dengan cara lain di situ (patch 0015), dan cara itu yang dites
export force_gl_renderer=FD306A

if [ "$1" = tes ]; then
	apk add -q ffmpeg && ffmpeg -loglevel error -f lavfi -i testsrc=s=640x360:r=30 -f lavfi -i sine -t 6 -c:v libx264 -pix_fmt yuv420p /tmp/film.mp4
	# laporan yang dipakai di HP, dicoba pada mesin yang sedang dites (busybox yang sama)
	(sleep 3; CHEIP_SERVO=/w/servo-hasil/cheip-servo LAMA=3 sh /w/tools/servo-hp.sh > $F/hp.txt 2>&1) &
	hp=$!
	python3 /w/tools/servo-tes-mesin.py /w/servo-hasil/cheip-servo $F > $F/tes.txt 2>&1; k=$?
	wait $hp; cat $F/tes.txt $F/hp.txt; [ $k = 0 ] || tail -n 40 $F/mesin.log
	exit $k
fi

if [ "$1" = geser ]; then
	python3 /w/tools/servo-geser.py /w/servo-hasil/cheip-servo $F | tee $F/geser.txt
	exit
fi

if [ "$1" = tata ]; then
	apk add -q chromium py3-websocket-client || exit 1
	set -f; set -- $(grep -v "^#" /w/tools/servo-situs.txt)
	python3 /w/tools/servo-tata.py /w/servo-hasil/cheip-servo $F "$@" | tee $F/tata.txt
	exit
fi

if [ "$1" = shorts ]; then
	apk add -q ffmpeg gdb alsa-lib alsa-utils gst-plugins-base || exit 1
	ffmpeg -loglevel error -f lavfi -i testsrc2=s=360x640:r=30 -f lavfi -i sine=r=44100 -ac 2 -t 20 -c:v libx264 -b:v 700k -pix_fmt yuv420p -movflags faststart /tmp/film.mp4
	# suara lewat alsasink seperti di HP. Kartunya pulseaudio yang membuang semuanya, secepat kartu sungguhan
	apk add -q pulseaudio alsa-plugins-pulse cpulimit || exit 1
	rm -f /usr/lib/gstreamer-1.0/libgstpulseaudio.so
	pulseaudio -n --daemonize --exit-idle-time=-1 -L "module-native-protocol-unix auth-anonymous=1" -L module-null-sink 2>&1 | grep -v root
	printf 'pcm.!default {\n type pulse\n}\nctl.!default {\n type pulse\n}\n' > /etc/asound.conf
	aplay -D default -d 1 /dev/zero 2>&1 | head -3
	set -f; set -- $(grep -v "^#" /w/tools/servo-situs.txt)
	if [ "${KERJA:-}" = perf ]; then apk add -q perf; echo -1 > /proc/sys/kernel/perf_event_paranoid; fi
	if [ "${KERJA:-}" ]; then python3 /w/tools/servo-kerja.py /w/servo-hasil/cheip-servo $F "$@" | tee $F/kerja.txt; exit; fi
	python3 /w/tools/servo-shorts.py /w/servo-hasil/cheip-servo $F "$@" | tee $F/shorts.txt
	exit
fi

if [ "$1" = gulir ]; then
	set -f; set -- $(grep -v "^#" /w/tools/servo-situs.txt)
	for i in 1 2; do for b in servo-hasil2 servo-hasil; do python3 /w/tools/servo-gulir.py /w/$b/cheip-servo "$(cat /w/$b/nama)" $F "$@"; sleep 1; done; done | tee $F/gulir.txt
	exit
fi

if [ "$1" = laci ]; then
	python3 /w/tools/servo-laci3.py /w/servo-hasil/cheip-servo $F | tee $F/laci3.txt; exit
	python3 /w/tools/servo-laci.py /w/servo-hasil/cheip-servo $F | tee $F/laci.txt
	exit
fi

if [ "$1" = lama ]; then
	set -f; set -- $(grep -v "^#" /w/tools/servo-situs.txt)
	python3 /w/tools/servo-lama.py /w/servo-hasil/cheip-servo $F "$@" | tee $F/lama.txt
	exit
fi

if [ "$1" = chromium ]; then
	unset force_gl_renderer
	apk add -q chromium py3-websocket-client git webkit2gtk-6.0 gtk4.0 py3-gobject3 adwaita-icon-theme bubblewrap xdg-dbus-proxy || exit 1
	git clone -q --depth 1 https://github.com/cheipstudio-cmyk/cheip-os /tmp/cheip
	layar() {
		pkill weston; sleep 1; rm -f $XDG_RUNTIME_DIR/servo*
		weston --backend=headless --renderer=pixman --width=360 --height=612 --scale=2 --shell=kiosk --socket=servo --idle-time=0 >> $F/weston.log 2>&1 &
		sleep 3
	}
	set -f; set -- $(grep -v "^#" /w/tools/servo-situs.txt)
	for a in "$@"; do layar; python3 /w/tools/servo-banding.py servo $F "$a" -- /w/servo-hasil/cheip-servo 2>&1 | tail -n 3 | cut -c1-900; done
	for a in "$@"; do layar; dbus-run-session -- python3 /w/tools/servo-banding.py webkit $F "$a" -- python3 /tmp/cheip/system/cheip-web/cheip-web 2>&1 | tail -n 1; done
	exit
fi

if [ "$1" = jejak ]; then
	apk add -q ffmpeg && ffmpeg -loglevel error -f lavfi -i testsrc2=s=360x640:r=30 -f lavfi -i sine -t 20 -c:v libx264 -b:v 700k -pix_fmt yuv420p -movflags faststart /tmp/film.mp4
	HALAMAN="ppolos pterang pbayang pdua" python3 /w/tools/servo-video.py /w/servo-hasil/cheip-servo $F
	BARIS=400 HALAMAN="pterang pdua" JEJAK=/tmp/jejak.xml python3 /w/tools/servo-video.py /w/servo-hasil/cheip-servo $F
	exit
fi

if [ "$1" = wadah ]; then
	python3 /w/tools/servo-wadah.py /w/servo-hasil/cheip-servo $F
	exit
fi

if [ "$1" = video ]; then
	apk add -q ffmpeg && ffmpeg -loglevel error -f lavfi -i testsrc2=s=360x640:r=30 -f lavfi -i sine -t 20 -c:v libx264 -b:v 700k -pix_fmt yuv420p -movflags faststart /tmp/film.mp4
	python3 /w/tools/servo-video.py /w/servo-hasil/cheip-servo $F | tee $F/video.txt
	unset force_gl_renderer; python3 /w/tools/servo-video.py /w/servo-hasil/cheip-servo $F | tee -a $F/video.txt
	exit
fi

if [ "$1" = situs ]; then
	# nama=alamat per baris, lihat build-servo-situs.yml
	set -f; set -- $(grep -v '^#' /w/tools/servo-situs.txt)
	python3 /w/tools/servo-banding.py servo $F "$@" -- /w/servo-hasil/cheip-servo | tee $F/angka.txt
	exit
fi

B=https://www.bbc.com/indonesia; D=https://www.detik.com/; W=https://id.m.wikipedia.org/wiki/Indonesia
python3 /w/tools/servo-banding.py servo $F tes=file:///w/tools/servo-tes.html wiki=$W berita=$B detik=$D \
	'cari=https://html.duckduckgo.com/html/?q=cheip+os' github=https://github.com/servo/servo servo-org=https://servo.org/ \
	cheip=https://cheipstudio-cmyk.github.io/cheip-os/ kompas=https://www.kompas.com/ google=https://www.google.com/ \
	youtube=https://m.youtube.com/ tokopedia=https://www.tokopedia.com/ reddit=https://www.reddit.com/ \
	-- /w/servo-hasil/cheip-servo | tee $F/angka.txt
apk add -q webkit2gtk-6.0 gtk4.0 py3-gobject3 adwaita-icon-theme bubblewrap xdg-dbus-proxy || echo "WebKit tidak bisa dipasang" | tee -a $F/angka.txt
dbus-run-session -- python3 /w/tools/servo-banding.py webkit $F tes=file:///w/tools/servo-tes.html wiki=$W berita=$B detik=$D \
	-- python3 /w/cheip/system/cheip-web/cheip-web | tee -a $F/angka.txt
