#!/bin/sh
# Stream Tube di dalam compositor Cheip, dibuka shell lewat sandbox-nya di tempat Aeri, sama seperti tes di HP.
# Dipakai streamtube-lihat.yml di container alpine:edge, repo di /w: binary-nya di hasil/, tes shell-nya di tes/
set -eu
if [ "$(id -u)" = 0 ]; then
	apk upgrade -q
	apk add -q ca-certificates wayland-libs-client wayland-libs-cursor wayland-libs-egl bubblewrap dbus \
		mesa-dri-gallium mesa-egl mesa-gles mesa-gbm libdrm font-dejavu fontconfig gstreamer gst-plugins-base \
		libxkbcommon xkeyboard-config eudev-libs libinput-libs
	mkdir -p /usr/lib/ytm-rs
	# pasang, balik, pasang lagi pakai alat yang sama seperti di HP (di sini Aeri-nya cuma pura-pura)
	apk add -q sudo; printf '#!/bin/sh\necho Aeri\n' > /usr/bin/ytm-rs; chmod +x /usr/bin/ytm-rs
	cd /w/hasil; for x in pasang balik; do sh streamtube-tes.sh $x; tail -n 1 /usr/bin/ytm-rs; done; sh streamtube-tes.sh pasang; cd /
	adduser -D -u 10000 cheip
	install -d -m 700 -o cheip -g cheip /run/user /run/user/10000
	chown cheip /w/shots
	exec su cheip -s /bin/sh -c "sh $0"
fi
export HOME=/home/cheip XDG_RUNTIME_DIR=/run/user/10000 XDG_CURRENT_DESKTOP=cheip LIBGL_ALWAYS_SOFTWARE=1
export MESA_GL_VERSION_OVERRIDE=3.1 MESA_GLES_VERSION_OVERRIDE=3.0 CHEIP_APP=ytm-rs CHEIP_SHOTS=/w/shots
# detik, lalu apa yang dilakukan (titik layar 360x612)
export CHEIP_STEPS='20 opened 1;20 shot 1-beranda;21 tap 180 200;40 shot 2-video;70 shot 3-video;71 back;74 shot 4-back;75 drag 180 500 180 150;77 shot 5-geser;78 closed 0'
(sleep 50; sh /w/hasil/streamtube-tes.sh angka > /w/shots/angka.txt 2>&1) &
r=0
timeout 200 dbus-run-session -- /w/tes/cheip-shell-test real_app --ignored --nocapture > /w/shots/cheip.log 2>&1 || r=$?
cp $XDG_RUNTIME_DIR/cheip-app-linux.ytm-rs.log /w/shots/app.log || true
grep -v "frames so far" /w/shots/cheip.log | tail -n 25; echo "== log Stream Tube"; grep -v '^\[perf\]' /w/shots/app.log | head -n 30; echo "== angka"; grep "CPU\|gpu" /w/shots/angka.txt
exit $r
