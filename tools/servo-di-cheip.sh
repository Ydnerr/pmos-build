#!/bin/sh
# Shell Cheip utuh dengan Servo sebagai browsernya, tanpa HP: servo_in_cheip.rs menyentuh layarnya dan
# memeriksa yang terjadi. Dijalankan di container alpine:edge oleh build-servo.yml, dengan repo ini di
# /w: Servo di servo-hasil/, program tesnya di tes/. Foto dan log ke /w/servo-foto.
#   servo-di-cheip.sh          dengan Servo: cheip.txt
#   servo-di-cheip.sh webkit   shell yang sama dengan mesin lamanya (Cheip Web): cheip-webkit.txt
set -eu
if [ "$(id -u)" = 0 ]; then
	apk upgrade -q
	apk add -q bubblewrap mesa-dri-gallium mesa-egl mesa-gles dbus font-dejavu gstreamer gst-plugins-base gst-plugins-bad fontconfig freetype \
		libxkbcommon eudev-libs libinput-libs mesa-gbm libdrm xkeyboard-config libstdc++ ca-certificates python3 \
		wayland-libs-client wayland-libs-cursor wayland-libs-egl
	[ $# = 0 ] || apk add -q webkit2gtk-6.0 gtk4.0 py3-gobject3 adwaita-icon-theme xdg-dbus-proxy
	# tempatnya sama dengan di paket: dari situ shell mengenalinya
	install -D -m 755 /w/servo-hasil/cheip-servo /usr/lib/cheip-servo/cheip-servo
	install -m 755 /w/tes/cheip-web /usr/bin/cheip-web
	# di rolex /dev/media itu folder, dan bubblewrap harus tahan itu
	mkdir -p /dev/media/folder
	# seperti shell di HP: user biasa
	adduser -D -u 10000 cheip
	install -d -m 700 -o cheip -g cheip /run/user /run/user/10000
	chown cheip /w/servo-foto
	exec su cheip -s /bin/sh -c "sh $0 $*"
fi
export HOME=/home/cheip XDG_RUNTIME_DIR=/run/user/10000 LIBGL_ALWAYS_SOFTWARE=1 CHEIP_SERVO_TEST=1
# nama GPU di HP (Adreno 308): Servo menggambar dengan cara lain di situ (patch 0015), dan cara itu yang dites
export force_gl_renderer=FD306A
N=cheip${1:+-$1}
python3 /w/tools/servo_halaman.py &
r=0
timeout 400 dbus-run-session -- /w/tes/servo_in_cheip /w/servo-foto "$@" > /w/servo-foto/$N.txt 2> /w/servo-foto/$N.log || r=$?
cp $XDG_RUNTIME_DIR/cheip-app-browser.log /w/servo-foto/${N}-servo.log || true
cat /w/servo-foto/$N.txt
[ $r = 0 ] || { echo "== log shell"; tail -n 60 /w/servo-foto/$N.log; echo "== log browser"; tail -n 40 /w/servo-foto/${N}-servo.log || true; }
exit $r
