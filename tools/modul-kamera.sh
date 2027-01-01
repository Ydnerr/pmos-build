#!/bin/sh
# Modul kamera belakang buat kernel 7.1.3 yang ada di HP: config-nya dari kernel.apk (release kernel-bin). Dipakai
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
cp drivers/media/v4l2-core/v4l2-cci.c drivers/media/i2c/dw9714.c /w/tools/rolex-cam/
make -j"$(nproc)" M=/w/tools/rolex-cam KBUILD_MODPOST_WARN=1 W=1 modules > /tmp/build.log 2>&1 || { tail -n 40 /tmp/build.log; exit 1; }
grep -A6 '\(ov13850\|rolex-overlay\).c.*\(warning\|error\)' /tmp/build.log && exit 1
perl scripts/checkpatch.pl --no-tree --strict -f /w/tools/rolex-cam/ov13850.c | tail -n 40 || true
cd /w/hasil; for m in ov13850 v4l2-cci dw9714 rolex-overlay; do llvm-strip -g /w/tools/rolex-cam/$m.ko -o $m.ko; done
asli="$(find /tmp/k -name '*.ko.zst' | head -n 1)"; zstd -qdc "$asli" > /tmp/asli.ko
modinfo -F vermagic ov13850.ko; for m in *.ko; do [ "$(modinfo -F vermagic /tmp/asli.ko)" = "$(modinfo -F vermagic $m)" ]; done
# CFI-nya ikut kalau kernelnya pakai
grep -q '^CONFIG_CFI\(_CLANG\)\?=y' config && grep -o 'fsanitize=kcfi' /w/tools/rolex-cam/.ov13850.o.cmd | head -n 1
# tiap fungsi yang dipanggil harus ada di kernel HP, di modul videonya, atau di modul kita sendiri
mkdir -p /tmp/ada; find /tmp/k -path '*drivers/media*' -name '*.ko.zst' | while read -r f; do zstd -qdc "$f" > "/tmp/ada/$(basename "$f" .zst)"; done
python3 - "$K" <<'PY'
import glob,re,subprocess,sys,zlib
b=open(sys.argv[1],'rb').read(); d=[b]
for m in re.finditer(b'\x1f\x8b\x08|\\x28\xb5\x2f\xfd',b):
    try: d.append(zlib.decompressobj(31).decompress(b[m.start():]) if m[0][0]==0x1f else subprocess.run(['zstd','-dcqf'],input=b[m.start():],capture_output=True).stdout)
    except zlib.error: pass
d=max(d,key=len); print('kernel',len(d)>>20,'MB'); nm=lambda *a: subprocess.run(['llvm-nm',*a],capture_output=True,text=True).stdout
ada=set(re.findall(r'__ksymtab_(\w+)',nm(*glob.glob('/tmp/ada/*.ko'),*glob.glob('/w/hasil/*.ko')))); print(len(ada),'fungsi dari modul')
k=[(f.split('/')[-1],x) for f in glob.glob('/w/hasil/*.ko') for x in nm('-u',f).split()[1::2] if x not in ada and b'\0'+x.encode()+b'\0' not in d]; print('yang nggak ada:',k); sys.exit(bool(k))
PY
apk add -q dtc; python3 /w/tools/cek-rear-dts.py > /tmp/rear.dts; dtc -I dts -O dtb -o /tmp/rear.dtbo /tmp/rear.dts; dtc -q -I dtb -O dts /tmp/rear.dtbo | grep -A12 'fixups__'
cp /w/tools/rolex-rear.py /w/tools/rolex-fokus.py .; ls -l
