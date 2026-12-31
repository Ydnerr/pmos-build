#!/bin/sh
# Modul memshare (memori buat GPS di modem) dengan patches/linux/0004, buat kernel 7.1.3 yang ada di HP: config dan
# modul aslinya dari kernel.apk (release kernel-bin). Dipakai .github/workflows/modul-gps.yml di alpine:edge, repo di /w
set -eu
apk add -q git build-base clang lld llvm pahole bash grep coreutils gzip bc bison flex perl openssl-dev elfutils-dev linux-headers python3 findutils xz zstd kmod diffutils tar
mkdir -p /tmp/k /w/hasil
tar -xzf /w/kernel.apk -C /tmp/k 2> /dev/null || apk extract --allow-untrusted --destination /tmp/k /w/kernel.apk
git clone -q --depth 1 -b v7.1.3-r1 https://github.com/msm89x7-mainline/linux.git /tmp/linux; cd /tmp/linux; rm -rf .git
bash scripts/extract-ikconfig "$(find /tmp/k -name 'vmlinuz*' -type f | head -n 1)" > /w/hasil/config
# compiler-nya harus sama: kernel HP dibuild clang dengan CFI, dan modul tanpa CFI bikin kernelnya crash
export ARCH=arm64 LLVM=1
cp /w/hasil/config .config; make -s olddefconfig
diff /w/hasil/config .config | tee /tmp/beda; ! grep '^[<>]' /tmp/beda | grep -v '_VERSION\(_TEXT\)\?=\|CC_CAN_LINK\|_ML_\?DSA' || { echo "config-nya beda"; exit 1; }
make -s -j"$(nproc)" modules_prepare
patch -p1 < "$(ls /w/patches/linux/0004-*.patch)"
make -j"$(nproc)" M=drivers/soc/qcom KBUILD_MODPOST_WARN=1 modules > /tmp/build.log 2>&1 || { tail -n 40 /tmp/build.log; exit 1; }
grep -A6 'memshare.c.*\(warning\|error\)' /tmp/build.log && exit 1
m=qcom_memshare
zstd -qdc "$(find /tmp/k -name "$m.ko.zst")" > /tmp/asli.ko
llvm-strip -g "drivers/soc/qcom/$m.ko" -o "/w/hasil/$m.ko"
for k in /tmp/asli.ko "/w/hasil/$m.ko"; do modinfo -F vermagic "$k"; modinfo -F alias "$k"; llvm-nm -u "$k" | sort > "$k.nm"; llvm-size "$k" | tail -n 1; echo "CFI: $(llvm-nm "$k" | grep -c __kcfi_typeid)"; done
echo "== simbol yang asli nggak punya"; comm -13 /tmp/asli.ko.nm "/w/hasil/$m.ko.nm" | tee /tmp/baru; ! grep -v dma_alloc_attrs /tmp/baru; rm "/w/hasil/$m.ko.nm"
[ "$(modinfo -F vermagic /tmp/asli.ko)" = "$(modinfo -F vermagic "/w/hasil/$m.ko")" ]
cp /w/tools/modul-gps-tes.sh /w/hasil/; ls -l /w/hasil
