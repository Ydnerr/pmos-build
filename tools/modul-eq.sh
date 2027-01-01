#!/bin/sh
# Driver chip suara (msm8916-wcd-digital) dengan patches/linux/0004, buat kernel 7.1.3-r2 yang ada di HP: config dan modul
# aslinya dari kernel.apk (release kernel-bin). Dipakai .github/workflows/modul-eq.yml di alpine:edge, repo di /w
set -eu
apk add -q git build-base clang lld llvm pahole bash grep coreutils gzip bc bison flex perl openssl-dev elfutils-dev linux-headers python3 findutils xz zstd kmod diffutils tar
M=snd-soc-msm8916-digital; mkdir -p /tmp/k /w/hasil
tar -xzf /w/kernel.apk -C /tmp/k 2> /dev/null || apk extract --allow-untrusted --destination /tmp/k /w/kernel.apk
git clone -q --depth 1 -b v7.1.3-r1 https://github.com/msm89x7-mainline/linux.git /tmp/linux; cd /tmp/linux
bash scripts/extract-ikconfig "$(find /tmp/k -name 'vmlinuz*' -type f | head -n 1)" > /w/hasil/config
cp /w/patches/linux/0004-*.patch /tmp/p.patch; git apply --check /tmp/p.patch; perl scripts/checkpatch.pl --no-signoff --strict /tmp/p.patch | tail -n 12 || true
git apply /tmp/p.patch; rm -rf .git
# compiler-nya harus sama: kernel HP dibuild clang dengan CFI, dan modul tanpa CFI bikin kernelnya crash
export ARCH=arm64 LLVM=1
cp /w/hasil/config .config; make -s olddefconfig
diff /w/hasil/config .config | tee /tmp/beda; ! grep '^[<>]' /tmp/beda | grep -v '_VERSION\(_TEXT\)\?=\|CC_CAN_LINK\|_ML_\?DSA' || { echo "config-nya beda"; exit 1; }
make -s -j"$(nproc)" modules_prepare
make -j"$(nproc)" W=1 M=sound/soc/codecs KBUILD_MODPOST_WARN=1 modules > /tmp/build.log 2>&1 || { tail -n 40 /tmp/build.log; exit 1; }
! grep -A4 'msm8916-wcd-digital.c.*\(warning\|error\)' /tmp/build.log
a=$(find /tmp/k -name "$M.ko*"); case "$a" in *.zst) zstd -qdc "$a" ;; *.xz) xz -dc "$a" ;; *.gz) gzip -dc "$a" ;; *) cat "$a" ;; esac > /tmp/asli.ko
llvm-strip -g "sound/soc/codecs/$M.ko" -o "/w/hasil/$M.ko"
for k in /tmp/asli.ko "/w/hasil/$M.ko"; do modinfo -F vermagic "$k"; llvm-nm -u "$k" | sort > "/tmp/$(basename "$k").nm"; echo "CFI: $(llvm-nm "$k" | grep -c __kcfi_typeid)"; done
echo "== simbol yang asli nggak punya"; ! comm -13 /tmp/asli.ko.nm "/tmp/$M.ko.nm" | grep .
[ "$(modinfo -F vermagic /tmp/asli.ko)" = "$(modinfo -F vermagic "/w/hasil/$M.ko")" ]
cp /w/tools/rolex-eq.py /w/hasil/; python3 /w/hasil/rolex-eq.py hitung; ls -l /w/hasil
