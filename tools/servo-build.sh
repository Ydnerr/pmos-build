#!/bin/sh
# Build cheip-servo di container alpine:edge (build-servo.yml): /w = repo, /w/servo-src = source Servo
# yang sudah dipatch dengan program kita di ports/cheip, /w/servo-js = SpiderMonkey yang sudah jadi.
# Hasilnya ke /w/servo-hasil. /w/target, /w/cargo dan /w/stylo dipakai lagi oleh run berikutnya.
set -eu
cd /w/servo-src
apk upgrade -q
apk add -q build-base cargo clang clang-dev llvm lld cmake python3 perl m4 bash linux-headers zlib-dev pkgconf curl fontconfig-dev freetype-dev libxkbcommon-dev wayland-dev mesa-dev gstreamer-dev gst-plugins-base-dev gst-plugins-bad-dev
export CC=clang CXX=clang++ CARGO_TARGET_DIR=/w/target CARGO_HOME=/w/cargo
export CFLAGS="-O2 -mcpu=cortex-a53" CXXFLAGS="-O2 -mcpu=cortex-a53"
export RUSTFLAGS="-C target-cpu=cortex-a53 -C link-arg=-fuse-ld=lld"
MOZJS_ARCHIVE=$(ls /w/servo-js/libmozjs-*.tar.gz); export MOZJS_ARCHIVE
H=/w/servo-hasil; T=$(date +%s)

# Stylo (mesin CSS Servo) datang dari crates.io: disalin ke folder sendiri, dipatch, dipakai sebagai gantinya
if [ ! -d /w/stylo ]; then
	V=$(sed -n '/^name = "stylo"$/{n;s/^version = "\(.*\)"$/\1/p;}' Cargo.lock)
	cargo fetch
	cp -r "$(ls -d $CARGO_HOME/registry/src/*/stylo-"$V")" /w/stylo
	for p in /w/packages/cheip-servo/patches-stylo/*.patch; do
		echo "$(basename "$p")"; patch -p1 --no-backup-if-mismatch -s -d /w/stylo < "$p"
	done
	sed -i 's|^\[patch.crates-io\]$|&\nstylo = { path = "/w/stylo" }|' Cargo.toml
	grep -n '^stylo = { path' Cargo.toml
fi

# --keep-going: kalau ada yang gagal, semua kegagalannya kelihatan dalam satu run
cargo build --release --keep-going -p cheip-servo
D=$(($(date +%s) - T)); echo "$D" > $H/detik
mb() { echo "$1: $(($(stat -c %s $H/cheip-servo) / 1048576)) MB"; }
{
	echo "lama build: $((D / 60)) menit $((D % 60)) detik"
	cp /w/target/release/cheip-servo $H/; mb "biner"
	llvm-nm -nC --defined-only $H/cheip-servo | gzip > $H/simbol.gz # nama fungsi untuk alamat dari browser yang macet
	strip $H/cheip-servo; mb "biner tanpa simbol"
} | tee $H/hasil.txt
# satu pengatur memori untuk semuanya, juga untuk Mesa (src/memory.rs): malloc kita harus kelihatan dari luar
llvm-nm -D --defined-only $H/cheip-servo | grep -E ' T (malloc|calloc|realloc|free|aligned_alloc|memalign|posix_memalign|malloc_usable_size)$' | sort -k 3 > $H/malloc.txt
[ "$(wc -l < $H/malloc.txt)" = 8 ] || { echo "malloc kita tidak lengkap:"; cat $H/malloc.txt; exit 1; }
scanelf --needed --nobanner --format '%n#p' $H/cheip-servo | tee $H/library.txt
cp Cargo.lock $H/
cargo test --release -p cheip-servo > $H/tes-unit.txt 2>&1 || { cat $H/tes-unit.txt; exit 1; }
grep '^test ' $H/tes-unit.txt
