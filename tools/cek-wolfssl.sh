#!/bin/sh
# Dipakai .github/workflows/cek-wolfssl.yml di alpine:edge aarch64
set -eu
apk add -q alpine-sdk curl autoconf automake libtool linux-headers util-linux-misc binutils git bash
apk add -q wolfssl-jni; apk list -I 2> /dev/null | grep wolfssl; ls -l /usr/lib/libwolfssl.so*
L=$(readlink -f /usr/lib/libwolfssl.so.46); A="10e370 10ffec afaf8 b0d0c b6bbc"
lihat() { for a in $A; do echo "== $1 $a"; objdump -d --no-show-raw-insn --start-address=$((0x$a - 48)) --stop-address=$((0x$a + 12)) "$2" | tail -n +8; done; }
lihat paket "$L"
git clone -q --depth 1 --filter=blob:none --sparse https://github.com/alpinelinux/aports /tmp/aports; cd /tmp/aports; git sparse-checkout set community/wolfssl; cd community/wolfssl
V=$(sed -n 's/^pkgver=//p' APKBUILD)
curl -fsSL "https://github.com/wolfSSL/wolfssl/archive/v$V-stable/wolfssl-$V-stable.tar.gz" | tar -xz -C /tmp
mkdir -p /home/b && cd /tmp/wolfssl-$V-stable && patch -p1 < /tmp/aports/community/wolfssl/fix-test_ossl_bio-datagram.patch
. /usr/share/abuild/default.conf 2> /dev/null || . /etc/abuild.conf; export CFLAGS="$CFLAGS -g" CXXFLAGS LDFLAGS; echo "CFLAGS $CFLAGS | LDFLAGS $LDFLAGS"
./autogen.sh > /dev/null 2>&1
opsi=$(sed -n '/^_build() {/,/^}/p' /tmp/aports/community/wolfssl/APKBUILD | grep -o '\--[a-z][^ \\]*' | grep -v '^--build\|^--host' | tr '\n' ' ')
echo "opsi $opsi"; ./configure $opsi --enable-jni > /tmp/conf.log 2>&1 || { tail -20 /tmp/conf.log; exit 1; }
make -j"$(nproc)" > /tmp/make.log 2>&1 || { tail -20 /tmp/make.log; exit 1; }
S=$(ls src/.libs/libwolfssl.so.46.*.*); ls -l "$S"
lihat sendiri "$S"
for a in $A; do addr2line -fipe "$S" $((0x$a)) | head -5; printf '  '; addr2line -fipe "$S" "0x$a"; done
