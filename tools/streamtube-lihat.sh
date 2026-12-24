#!/bin/sh
# Build Stream Tube untuk HP (musl aarch64) lalu foto di layar sebesar rolex, dengan GLES 3.0 seperti
# Adreno 308. Dipakai .github/workflows/streamtube-lihat.yml, di dalam container alpine:edge, repo di /w:
# "build" menaruh binary-nya di hasil/, "foto" menjalankannya
set -eu
cd /w
apk upgrade -q
apk add -q git build-base cargo clang-dev fontconfig-dev freetype-dev libxkbcommon-dev libxcb-dev wayland-dev \
	mpv-libs sway grim mesa-dri-gallium mesa-egl mesa-gles dbus font-dejavu ca-certificates zstd
git config --global --add safe.directory '*'

if [ "$1" = build ]; then
export CARGO_HOME=/w/cargo-home CARGO_TARGET_DIR=/w/st-target CARGO_PROFILE_RELEASE_LTO=off CARGO_PROFILE_RELEASE_DEBUG=0
C=$(cat packages/streamtube/commit)
rm -rf st-src; git init -q st-src; cd st-src
git fetch -q --depth=1 https://github.com/Ydnerr/Stream-Tube-Desktop "$C"; git checkout -q FETCH_HEAD
for p in ../packages/streamtube/0*.patch; do git apply "$p" && echo "OK $(basename "$p")"; done
# cuma yang berubah sejak build terakhir yang dibuild ulang
find . -path ./.git -prune -o -type f -exec sha1sum {} + | sort > /tmp/isi
find . -path ./.git -prune -o -type f -exec touch -d '2026-01-01' {} +
[ ! -f "$CARGO_TARGET_DIR/isi" ] || comm -13 "$CARGO_TARGET_DIR/isi" /tmp/isi | cut -c43- | while read -r f; do touch "$f"; done
mkdir -p "$CARGO_TARGET_DIR"; cp /tmp/isi "$CARGO_TARGET_DIR/isi"
cargo fetch --locked
for d in "$CARGO_HOME"/registry/src/*/rquickjs-sys-*/src/bindings; do
	ln -sf "$(uname -m)-unknown-linux-musl.rs" "$d/$(uname -m)-alpine-linux-musl.rs"
done
# gagal compile harus gagal di sini, bukan lanjut pakai binary yang lama
set -o pipefail; cargo build --release --locked 2>&1 | grep -v '^ *Compiling\|^ *Download'
cd /w; rm -rf hasil; mkdir hasil
cp st-target/release/streamtube hasil/ && strip -g hasil/streamtube && cp tools/streamtube-tes.sh st-src/packaging/linux/streamtube.desktop hasil/ && cp st-src/assets/logo.png hasil/streamtube.png && ls -l hasil
exit
fi

rm -rf shots; mkdir shots
export XDG_RUNTIME_DIR=/tmp/run; mkdir -p -m 700 $XDG_RUNTIME_DIR
cp /usr/bin/sway /tmp/sway # tanpa capability-nya, yang tidak boleh di docker
export LIBGL_ALWAYS_SOFTWARE=1 MESA_GL_VERSION_OVERRIDE=3.1 MESA_GLES_VERSION_OVERRIDE=3.0
foto() { # nama, skala: jendelanya memenuhi layar 720x1280
	printf 'output HEADLESS-1 resolution 720x1280 scale %s\ndefault_border none\nbar { mode invisible\n}\n' "$2" > "/tmp/$1.sway"
	WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman /tmp/sway -c "/tmp/$1.sway" > "shots/$1-sway.log" 2>&1 & S=$!
	sleep 3
	export WAYLAND_DISPLAY="$(ls -t $XDG_RUNTIME_DIR | grep -m1 '^wayland-[0-9]*$')"
	RUST_LOG=info STREAMTUBE_DATA_DIR="/tmp/data-$1" dbus-run-session -- hasil/streamtube > "shots/$1.log" 2>&1 & A=$!
	for t in 10 30; do sleep "$([ $t = 10 ] && echo 10 || echo 20)"; timeout 20 grim "shots/$1-$t.png" || echo "$1: tidak bisa difoto"; done
	ps -o rss,comm 2>/dev/null | grep streamtube || true
	echo "== $1: soket ${WAYLAND_DISPLAY:-tidak ada}, $(ls $XDG_RUNTIME_DIR | tr '\n' ' ')"; tail -n 6 "shots/$1-sway.log"; tail -n 6 "shots/$1.log"
	for x in streamtube sway dbus-daemon; do pkill -9 $x || true; done; rm -f $XDG_RUNTIME_DIR/wayland-* || true
}
foto hp 2
foto lebar 1
for l in hp lebar; do echo "== $l"; grep -aiE 'adapter|GPU|error|panic|limit' "shots/$l.log" | head -20; done
