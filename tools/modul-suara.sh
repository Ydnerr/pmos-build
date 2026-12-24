#!/bin/sh
# Dua modul suara dengan patches/linux/0003, buat kernel 7.1.3-r2 yang ada di HP: config dan modul aslinya dari
# kernel.apk (release kernel-bin). Dipakai .github/workflows/modul-suara.yml di alpine:edge, repo di /w
set -eu
apk add -q git build-base clang lld llvm pahole bash grep coreutils gzip bc bison flex perl openssl-dev elfutils-dev linux-headers python3 findutils xz zstd kmod diffutils tar
mkdir -p /tmp/k /tmp/asli /w/hasil
tar -xzf /w/kernel.apk -C /tmp/k 2> /dev/null || apk extract --allow-untrusted --destination /tmp/k /w/kernel.apk
git clone -q --depth 1 -b v7.1.3-r1 https://github.com/msm89x7-mainline/linux.git /tmp/linux; cd /tmp/linux; rm -rf .git
bash scripts/extract-ikconfig "$(find /tmp/k -name 'vmlinuz*' -type f | head -n 1)" > /w/hasil/config
# compiler-nya harus sama: kernel HP dibuild clang dengan CFI, dan modul tanpa CFI bikin kernelnya crash
export ARCH=arm64 LLVM=1
cp /w/hasil/config .config; make -s olddefconfig
diff /w/hasil/config .config | tee /tmp/beda; ! grep '^[<>]' /tmp/beda | grep -v '_VERSION\(_TEXT\)\?=\|CC_CAN_LINK\|_ML_\?DSA' || { echo "config-nya beda"; exit 1; }
make -s -j"$(nproc)" modules_prepare
patch -p1 < "$(ls /w/patches/linux/0003-*.patch)"
make -j"$(nproc)" M=sound/soc/qcom/qdsp6 KBUILD_MODPOST_WARN=1 modules > /tmp/build.log 2>&1 || { tail -n 40 /tmp/build.log; exit 1; }
for m in q6asm q6asm-dai; do
	a=$(find /tmp/k -name "$m.ko*"); case "$a" in *.zst) zstd -qdc "$a" ;; *.xz) xz -dc "$a" ;; *.gz) gzip -dc "$a" ;; *) cat "$a" ;; esac > "/tmp/asli/$m.ko"
	llvm-strip -g "sound/soc/qcom/qdsp6/$m.ko" -o "/w/hasil/$m.ko"
	for k in "/tmp/asli/$m.ko" "/w/hasil/$m.ko"; do modinfo -F vermagic "$k"; llvm-nm -u "$k" | sort > "$k.nm"; llvm-size "$k" | tail -n 1; echo "CFI: $(llvm-nm "$k" | grep -c __kcfi_typeid)"; llvm-objdump -s -j .comment "$k" | tail -n 3; done
	echo "== $m: simbol yang asli nggak punya"; ! comm -13 "/tmp/asli/$m.ko.nm" "/w/hasil/$m.ko.nm" | grep .
	rm "/w/hasil/$m.ko.nm"
	[ "$(modinfo -F vermagic "/tmp/asli/$m.ko")" = "$(modinfo -F vermagic "/w/hasil/$m.ko")" ]
done
grep PANIC /w/hasil/config; cp /w/tools/modul-suara-tes.sh /w/hasil/; ls -l /w/hasil
