#!/bin/sh
# Modul rolex-cam buat kernel 7.1.3 yang ada di HP: config-nya dari kernel.apk (release kernel-bin). Dipakai
# .github/workflows/modul-kamera.yml di alpine:edge, repo di /w
set -eu
apk add -q git build-base clang lld llvm pahole bash grep coreutils gzip bc bison flex perl openssl-dev elfutils-dev linux-headers python3 findutils xz zstd kmod diffutils tar
mkdir -p /tmp/k /w/hasil
tar -xzf /w/kernel.apk -C /tmp/k 2> /dev/null || apk extract --allow-untrusted --destination /tmp/k /w/kernel.apk
git clone -q --depth 1 -b v7.1.3-r1 https://github.com/msm89x7-mainline/linux.git /tmp/linux; cd /tmp/linux; rm -rf .git
K="$(find /tmp/k -name 'vmlinuz*' -type f | head -n 1)"; bash scripts/extract-ikconfig "$K" > /w/hasil/config
# compiler-nya harus sama: kernel HP dibuild clang dengan CFI, dan modul tanpa CFI bikin kernelnya crash
export ARCH=arm64 LLVM=1
cp /w/hasil/config .config; make -s olddefconfig
! diff /w/hasil/config .config | grep '^[<>]' | grep -v '_VERSION\(_TEXT\)\?=\|CC_CAN_LINK\|_ML_\?DSA' || { echo "config-nya beda"; exit 1; }
make -s -j"$(nproc)" modules_prepare
make -j"$(nproc)" M=/w/tools/rolex-cam KBUILD_MODPOST_WARN=1 W=1 modules > /tmp/build.log 2>&1 || { tail -n 40 /tmp/build.log; exit 1; }
grep -A6 'rolex-cam.c.*\(warning\|error\)' /tmp/build.log && exit 1
llvm-strip -g /w/tools/rolex-cam/rolex-cam.ko -o /w/hasil/rolex-cam.ko; cd /w/hasil
asli="$(find /tmp/k -name '*.ko.zst' | head -n 1)"; zstd -qdc "$asli" > /tmp/asli.ko
modinfo -F vermagic rolex-cam.ko; [ "$(modinfo -F vermagic /tmp/asli.ko)" = "$(modinfo -F vermagic rolex-cam.ko)" ]
# CFI-nya ikut kalau kernelnya pakai
grep -q '^CONFIG_CFI\(_CLANG\)\?=y' config && grep -o 'fsanitize=kcfi' /w/tools/rolex-cam/.rolex-cam.o.cmd | head -n 1
# tiap fungsi yang dipanggil harus ada di kernel HP
python3 - "$K" <<'PY'
import re,subprocess,sys,zlib
b=open(sys.argv[1],'rb').read(); d=[b]
for m in re.finditer(b'\x1f\x8b\x08|\\x28\xb5\x2f\xfd',b):
    try: d.append(zlib.decompressobj(31).decompress(b[m.start():]) if m[0][0]==0x1f else subprocess.run(['zstd','-dcqf'],input=b[m.start():],capture_output=True).stdout)
    except zlib.error: pass
d=max(d,key=len); print('kernel',len(d)>>20,'MB')
s=subprocess.run(['llvm-nm','-u','/w/hasil/rolex-cam.ko'],capture_output=True,text=True).stdout.split()[1::2]
k=[x for x in s if b'\0'+x.encode()+b'\0' not in d]; print(len(s),'fungsi, yang nggak ada:',k); sys.exit(bool(k))
PY
cp /w/tools/rolex-kamera.sh .; ls -l
