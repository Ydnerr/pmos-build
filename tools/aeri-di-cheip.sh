#!/bin/sh
# Aeri di dalam compositor Cheip, dibuka shell lewat spawn_app dan sandbox-nya, persis seperti di
# HP. Dipakai job "Aeri di dalam compositor Cheip" (build-aeri.yml) di container alpine:edge,
# dengan repo ini di /w: paketnya di aeri-out/, tes shell-nya di tes/.
set -eu
if [ "$(id -u)" = 0 ]; then
	apk upgrade -q
	apk add -q --allow-untrusted /w/aeri-out/ytm-rs-[0-9]*.apk
	apk add -q bubblewrap mesa-dri-gallium dbus font-dejavu gstreamer gst-plugins-base fontconfig \
		libxkbcommon eudev-libs libinput-libs mesa-gbm libdrm xkeyboard-config
	# di rolex /dev/media itu folder: bubblewrap berhenti di situ dan tidak ada app Linux yang terbuka
	mkdir -p /dev/media/folder
	# seperti shell di HP: user biasa
	adduser -D -u 10000 cheip
	install -d -m 700 -o cheip -g cheip /run/user /run/user/10000
	chown cheip /w/shots
	exec su cheip -s /bin/sh -c "sh $0"
fi
export HOME=/home/cheip XDG_RUNTIME_DIR=/run/user/10000 XDG_CURRENT_DESKTOP=cheip
export LIBGL_ALWAYS_SOFTWARE=1 YTM_MUTE=1 RUST_LOG=info CHEIP_APP=ytm-rs CHEIP_SHOTS=/w/shots
CHEIP_STEPS=$(grep -v '^#' /w/tools/aeri-steps.txt | tr '\n' ';'); export CHEIP_STEPS
r=0
timeout 300 dbus-run-session -- /w/tes/cheip-shell-test real_app --ignored --nocapture > /w/shots/aeri.log 2>&1 || r=$?
cp $XDG_RUNTIME_DIR/cheip-app-linux.ytm-rs.log /w/shots/aeri-app.log || true
tail -n 60 /w/shots/aeri.log; echo "== log Aeri"; tail -n 40 /w/shots/aeri-app.log || true
# tanpa sandbox, tes ini tidak membuktikan apa-apa untuk HP
grep -q "hidden from Store apps" /w/shots/aeri.log || { echo "::error::sandbox shell tidak jalan di mesin ini"; exit 1; }
exit $r
