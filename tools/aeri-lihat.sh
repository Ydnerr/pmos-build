#!/bin/sh
# Build Aeri tanpa optimasi lalu foto semua halamannya di layar selebar HP. Dipakai
# .github/workflows/aeri-lihat.yml (push ke branch aeri-coba), di dalam container alpine:edge,
# dengan repo ini di /w. Paket untuk HP tetap dari build-aeri.yml.
set -eu
cd /w
apk upgrade -q
apk add -q git patch build-base cargo alsa-lib-dev dbus-dev gtk+3.0-dev openssl-dev webkit2gtk-4.1-dev \
	weston weston-shell-kiosk weston-backend-headless mesa-dri-gallium mesa-egl mesa-gles dbus font-dejavu \
	glib-networking gst-plugins-good libxkbcommon nodejs yt-dlp font-noto-cjk python3
git config --global --add safe.directory '*'

export CARGO_HOME=/w/cargo-home CARGO_TARGET_DIR=/w/aeri-target OPENSSL_NO_VENDOR=1 CARGO_PROFILE_DEV_DEBUG=0
C=$(sed -n 's/^_commit=//p' packages/ytm-rs/APKBUILD)
rm -rf aeri-src; git init -q aeri-src; cd aeri-src
git fetch -q --depth=1 https://github.com/Ydnerr/ytm-rs.git "$C"; git checkout -q FETCH_HEAD
for p in ../packages/ytm-rs/0*.patch ../tools/aeri-lihat.patch; do git apply "$p"; done
# library di vendor/ tidak berubah: tanggalnya disamakan supaya tidak dibuild ulang tiap kali
find . -path ./.git -prune -o -type f -exec touch -d '2026-01-01' {} +
find src locales build.rs -type f -exec touch {} +
cargo fetch --locked
for d in "$CARGO_HOME"/registry/src/*/rquickjs-sys-*/src/bindings; do
	ln -sf "$(uname -m)-unknown-linux-musl.rs" "$d/$(uname -m)-alpine-linux-musl.rs"
done
cargo build --locked

cd /w; rm -rf shots; mkdir shots
export XDG_RUNTIME_DIR=/tmp/run; mkdir -p -m 700 $XDG_RUNTIME_DIR
export XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=cheip LIBGL_ALWAYS_SOFTWARE=1 GTK_A11Y=none
export YTM_MUTE=1 YTM_SCRIPT_DIR=/w/shots YTM_NO_SHADER=1 YTM_NO_GLASS=1 RUST_LOG=info
layar() { # nama, tinggi (titik), skala
	weston --backend=headless --renderer=pixman --width=360 --height="$2" --scale="$3" --shell=kiosk --socket="$1" --idle-time=0 > "shots/weston-$1.log" 2>&1 &
	sleep 3
}
foto() { # layar, nama, lama, YTM_SCRIPT, lalu VAR=nilai
	l=$1; n=$2; t=$3; s=$4; shift 4
	env WAYLAND_DISPLAY="$l" YTM_DATA_DIR="/tmp/$n" YTM_SCRIPT="$s" "$@" timeout "$t" dbus-run-session -- /w/aeri-target/debug/ytm-rs > "shots/$n.log" 2>&1 || echo "$n: keluar $?"
}
# layar yang sangat tinggi: satu foto memuat satu kategori Settings dari atas sampai bawah
layar tinggi 5200 1
s="16:c:315,5178;18:s:daftar"; t=20
for n in 0 1 2 3 4 5 6 7 10 11 13 14 16 17; do
	s="$s;$t:p:$n;$((t + 2)):s:atur-$(printf %02d "$n")"; t=$((t + 4))
done
foto tinggi atur 140 "$s;$t:q"
# ukuran HP yang sebenarnya, 720x1224
layar hp 612 2
# Back (k:BrowserBack): dari kategori ke daftar Settings, dari daftar ke Home
# Mix lagu di Home: riwayat putar buatan, HP-nya bahasa Indonesia
mkdir -p /tmp/mix; python3 /w/tools/aeri-riwayat.py /tmp/mix/history.db
foto hp mix 45 "3:s:mix-1;16:s:mix-2;17:d:300,300;17.1:m:270,300;17.2:m:210,300;17.3:m:150,300;17.4:u:140,300;19:s:mix-3;20:d:180,500;20.1:m:180,440;20.2:m:180,340;20.3:m:180,240;20.5:u:180,240;23:s:mix-4;24:c:288,250;26:s:mix-5;27:q" LANG=id_ID.UTF-8 LC_ALL=id_ID.UTF-8
foto hp hp 60 "16:s:hp-home;17:c:315,590;19:s:hp-settings;20:p:3;22:s:hp-lirik;23:k:BrowserBack;25:s:hp-back-1;26:k:BrowserBack;28:s:hp-back-2;29:q"
# pemutar: Cover, Lyrics, Up next, lalu Back ke halaman
foto hp pemutar 90 "45:s:hp-np-1;46:c:135,595;50:s:hp-np-2;51:c:225,595;54:s:hp-np-3;55:c:45,595;58:s:hp-np-4;59:k:BrowserBack;62:s:hp-np-5;63:q" YTM_SMOKE=tulus YTM_NOWPLAYING=1
ls -l shots
