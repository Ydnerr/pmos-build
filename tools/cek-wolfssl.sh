#!/bin/sh
# wolfssljni di mesin app Android Cheip: tutup koneksi pas thread lain masih baca. Tanpa perbaikan harus crash, dengan
# perbaikan harus lolos. Dipakai .github/workflows/cek-wolfssl.yml di alpine:edge, repo di /w
set -eu
apk add -q git patch gcc musl-dev linux-headers openjdk8 wolfssl-jni-dev
export JAVA_HOME=/usr/lib/jvm/java-1.8-openjdk; PATH=$JAVA_HOME/bin:$PATH
# tanpa provider NSS punya Alpine, yang nggak bisa jalan di container
S=$JAVA_HOME/jre/lib/security/java.security; grep '^security.provider' $S; awk '/^security.provider\.[0-9]/{if(/pkcs11/)next; n++; sub(/^security.provider\.[0-9]+/,"security.provider." n)}1' $S > /tmp/js && cat /tmp/js > $S
C=726860e0026668fefd0fa4fed81e1a2f419fe200
git init -q /tmp/art; cd /tmp/art; git fetch -q --depth 1 --filter=blob:none https://github.com/nexumia-de/art_standalone $C; git config remote.origin.url https://github.com/nexumia-de/art_standalone; git config remote.origin.promisor true
git sparse-checkout set external/wolfssljni; git checkout -q FETCH_HEAD; cd external/wolfssljni
keytool -genkeypair -alias k -keyalg RSA -keysize 2048 -dname CN=localhost -validity 30 -keystore /tmp/k.jks -storetype JKS -storepass secret -keypass secret 2> /dev/null
D=$(sed -n 's/^LOCAL_CFLAGS:= -D__ANDROID__ //p' Android.mk)
coba() { # NAMA
	O=/tmp/$1; mkdir -p $O; cp /tmp/k.jks $O
	echo 'int __android_log_print(int p, const char *t, const char *f, ...) { return 0; }' > $O/log.c
	gcc -shared -fPIC -w $D -I$JAVA_HOME/include -I$JAVA_HOME/include/linux -Inative native/*.c $O/log.c -lwolfssl -o $O/libwolfssljni.so
	javac -nowarn -d $O $(find src/java -name '*.java') /w/tools/CloseWhileReading.java 2>&1 | grep -v '^Note' || true
	(cd $O && timeout 600 java -Djava.library.path=$O -cp $O CloseWhileReading > $O/hasil 2>&1); echo "== $1: keluar $?"; grep -a ' closed, \|LOLOS\|SIG\|Problematic\|^# C\|Exception\|^j ' $O/hasil | head -14; for f in $O/hs_err*; do [ -f "$f" ] && grep -a -A12 '^Native frames\|^Java frames' "$f" | head -30; done; return 0
}
set +e
coba sebelum
patch -p3 < /w/tools/close-while-reading.patch || exit 1
coba sesudah; tail -5 /tmp/sesudah/hasil
grep -q LOLOS /tmp/sesudah/hasil && ! grep -q LOLOS /tmp/sebelum/hasil
