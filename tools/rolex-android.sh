#!/bin/sh
# Image Android yang bisa memakai GPU Redmi 4A (rolex) untuk Waydroid, di HP yang
# sudah jalan. Image Cheip buatan build-cheip-rolex.yml tidak perlu ini: di sana
# cheip-helper sudah dipatch dan tile Android langsung mengambil image yang benar.
#
# "cheip-helper android setup" mengambil entri TERAKHIR dari daftar image
# Waydroid, padahal daftarnya urut dari yang terbaru: Android 10 buatan 31
# Agustus 2021 (vendor 26 MB). Mesa di situ (21.1) hanya kenal Adreno 305, 307,
# 320 dan 330. Di Adreno 308 EGL gagal, helper menunggu 10 menit lalu pindah ke
# SwiftShader (gambar lewat CPU), dan app Android berhenti di layar hitam.
# Adreno 308 (FD306A, chip id 0x03000620) ada di Mesa Waydroid sejak 24.3.
#
#   sudo sh rolex-android.sh              cek saja, tidak mengubah apa pun
#   sudo sh rolex-android.sh pasang       Android 13 32-bit, 726 MB: yang akhirnya
#                                         dipakai Cheip di Lumia
#   sudo sh rolex-android.sh pasang 11    Android 11 32-bit, 625 MB: lebih ringan,
#                                         cadangan kalau 13 bermasalah
#   sudo sh rolex-android.sh log          baris log grafis untuk dilaporkan
#   sudo sh rolex-android.sh bersih       hapus data Android lama yang disimpan
#
# Zip disimpan di ~/android13 atau ~/android11, jadi bisa disalin ke HP lain
# sebelum flash dan dipakai lagi. Unduhan yang putus dilanjutkan.
set -u

W=${W:-/var/lib/waydroid}
X=${X:-/etc/waydroid-extra/images}
CHEIP=${CHEIP:-/var/lib/cheip}
HELPER=${HELPER:-/usr/libexec/cheip/cheip-helper}
SETUP_LOG=${SETUP_LOG:-/run/cheip-android-setup.log}
SETUP_PID=${SETUP_PID:-/run/cheip-android-setup.pid}
MOUNTS=${MOUNTS:-/proc/mounts}
I=$W/images
CFG=$W/waydroid.cfg
SOFT=$CHEIP/android-soft

SF=https://sourceforge.net/projects/waydroid/files/images
VERSI=${2:-13}
case "$VERSI" in
	13)
		SYS_F=${SYS_F:-lineage-20.0-20260927-VANILLA-waydroid_arm-system.zip}
		SYS_S=${SYS_S:-c36f1298165c572c803c0d76ed6086d37e7639dbb3d8bcec0f5e16984e494152}
		SYS_B=${SYS_B:-688923306}
		VEN_F=${VEN_F:-lineage-20.0-20261022-MAINLINE-waydroid_arm-vendor.zip}
		VEN_S=${VEN_S:-c3e903a28f5e42c48a6e9bd6af5f70d9762a635cdddde1608e10c2622e6a78d5}
		VEN_B=${VEN_B:-72763290} ;;
	11)
		SYS_F=${SYS_F:-lineage-18.1-20250628-VANILLA-waydroid_arm-system.zip}
		SYS_S=${SYS_S:-98684dce6fe22b327766be0a499a671119949e67f1fe6ddf476a3a8ceb51cdc4}
		SYS_B=${SYS_B:-590168555}
		VEN_F=${VEN_F:-lineage-18.1-20250628-MAINLINE-waydroid_arm-vendor.zip}
		VEN_S=${VEN_S:-4178016188dd9871058af6fced3c66a42ad4c3fb89a8e5735e144f95ac609f9c}
		VEN_B=${VEN_B:-65154115} ;;
	*) echo "Pilihan versi: 13 atau 11."; exit 2 ;;
esac
SYS_U=$SF/system/lineage/waydroid_arm/$SYS_F/download
VEN_U=$SF/vendor/waydroid_arm/$VEN_F/download

[ "$(id -u)" = 0 ] || { echo "Jalankan pakai sudo."; exit 1; }
U=${U:-$(awk -F: '$3==10000{print $1}' /etc/passwd)}
H=${H:-$(awk -F: '$3==10000{print $6}' /etc/passwd)}
[ -n "$U" ] && [ -d "$H" ] || { echo "User 10000 tidak ketemu."; exit 1; }
Z=$H/android$VERSI
D=$H/.local/share/waydroid

gagal() { echo "GAGAL: $*"; exit 1; }

# "cheip-helper android setup" bekerja di belakang layar
setup_hidup() { [ -s "$SETUP_PID" ] && kill -0 "$(cat "$SETUP_PID")" 2>/dev/null; }
setup_akhir() { tr '\r' '\n' < "$SETUP_LOG" 2>/dev/null | tail -n 1; }

status() { lxc-info -P "$W/lxc" -n waydroid -sH 2>/dev/null; }

# Versi Android di dalam system.img (dibaca saja)
versi() {
	[ -s "$I/system.img" ] || return 0
	m=$(mktemp -d) || return 0
	if mount -o ro,noload,loop "$I/system.img" "$m" 2>/dev/null; then
		for p in "$m/system/build.prop" "$m/build.prop"; do
			[ -r "$p" ] || continue
			sed -n 's/^ro.build.version.release=//p' "$p" | head -n 1
			break
		done
		umount "$m"
	fi
	rmdir "$m" 2>/dev/null
}

cek() {
	v=$(versi)
	if [ -n "$v" ]; then echo "Image     : Android $v"; else echo "Image     : belum ada, atau tidak terbaca"; fi
	ls -l "$I" 2>/dev/null | awk '/\.img/ {printf "            %s, %d MB\n", $NF, $5/1048576}'
	echo "Grafis    : $(sed -n 's/^ro.hardware.egl *= *//p' "$CFG" 2>/dev/null | tail -n 1) (mesa = GPU, swiftshader = CPU)"
	if [ -e "$SOFT" ]; then
		echo "Boot GPU  : PERNAH GAGAL, pindah ke CPU"
		tail -n 2 /var/log/cheip-android.txt 2>/dev/null | sed 's/^/            /'
	else
		echo "Boot GPU  : belum tercatat gagal"
	fi
	echo "Container : $(status)"
	if setup_hidup; then
		echo "Setup     : sedang jalan. $(setup_akhir)"
	elif [ -e "$SETUP_LOG" ] && [ ! -s "$SETUP_LOG" ]; then
		echo "Setup     : MATI tanpa pesan. Daftar image tidak bisa diambil (internet, atau jam HP salah)"
	elif [ -e "$SETUP_LOG" ]; then
		echo "Setup     : berhenti. $(setup_akhir)"
	else
		echo "Setup     : belum dijalankan sejak HP nyala"
	fi
	[ -f "$CFG" ] || echo "Waydroid  : belum disiapkan (not initialized)"
	echo "Jam HP    : $(date '+%d-%m-%Y %H:%M')"
	echo
	if setup_hidup; then
		echo "Setup masih jalan: tunggu sampai log-nya berakhir dengan cheip-exit 0, tile jangan dipencet dulu."
		echo "  tail -f $SETUP_LOG"
		return 0
	fi
	if [ -n "$v" ] && [ ! -f "$CFG" ]; then
		echo "Image sudah ada, tinggal disiapkan:"
		echo "  sudo sh $0 pasang"
		return 0
	fi
	case "$v" in
		'') echo "Image Android belum ada. Pasang (unduh 726 MB, pakai WiFi):"
			echo "  sudo sh $0 pasang" ;;
		7*|8*|9*|10*)
			echo "Image ini belum kenal Adreno 308. Ganti (unduh 726 MB, pakai WiFi):"
			echo "  sudo sh $0 pasang" ;;
		*) if [ -e "$SOFT" ]; then
			echo "Android $v seharusnya kenal Adreno 308, tapi boot GPU gagal. Kirim hasil: sudo sh $0 log"
		else
			echo "Android $v sudah terpasang. Nyalakan dari tile Android."
		fi ;;
	esac
}

cocok() { [ -s "$Z/$1" ] && [ "$(sha256sum "$Z/$1" | cut -d' ' -f1)" = "$2" ]; }

# ambil <file> <sha256> <ukuran> <url>
ambil() {
	f=$Z/$1
	if cocok "$1" "$2"; then echo "$1: sudah ada, checksum cocok"; return 0; fi
	for t in 1 2 3 4 5 6 7 8 9 10; do
		if [ -e "$f" ]; then
			# halaman web, bukan zip, atau sudah penuh tapi rusak: mulai lagi
			n=$(stat -c %s "$f" 2>/dev/null || echo 0)
			if [ "$(head -c 2 "$f")" != PK ] || [ "$n" -ge "$3" ]; then rm -f "$f"; fi
		fi
		echo "Unduh $1 ($(($3 / 1048576)) MB), percobaan $t"
		wget -c -T 30 -O "$f" "$4"
		if cocok "$1" "$2"; then echo "$1: checksum cocok"; return 0; fi
		sleep "${JEDA:-5}"
	done
	return 1
}

# Semua mount di bawah sebuah folder dilepas, yang terdalam dulu
lepas() {
	awk '{print $2}' "$MOUNTS" | grep -E "^$1(/|\$)" | sort -r | while read -r p; do
		umount "$p" 2>/dev/null || umount -l "$p" 2>/dev/null
	done
}
masih_mount() { awk '{print $2}' "$MOUNTS" | grep -qE "^$1(/|\$)"; }

matikan() {
	echo "Matikan Android..."
	# penjaga boot GPU dari start sebelumnya: kalau dibiarkan, dia bisa memasang
	# lagi tanda "pakai CPU" setelah image diganti
	pkill -f 'cheip-helper android start' 2>/dev/null
	"$HELPER" android unfreeze >/dev/null 2>&1
	timeout 40 su "$U" -s /bin/sh -c 'XDG_RUNTIME_DIR=/run/user/10000 waydroid session stop' >/dev/null 2>&1
	timeout 60 rc-service waydroid-container stop >/dev/null 2>&1
	case "$(status)" in ''|STOPPED) ;; *) lxc-stop -P "$W/lxc" -n waydroid -k -t 15 >/dev/null 2>&1; sleep 2 ;; esac
	case "$(status)" in ''|STOPPED) ;; *) gagal "container Android belum berhenti ($(status)). Reboot HP, lalu ulangi perintah ini." ;; esac
	pkill -f 'waydroid session start' 2>/dev/null
	# Image yang masih terpasang tidak boleh ditimpa. Folder Download, Pictures,
	# Music dan Documents di data Android adalah folder pengguna yang di-bind:
	# dilepas dulu, supaya data lama bisa dipindah tanpa menyentuhnya
	lepas "$W/rootfs"
	lepas "$W/data"
	lepas "$D"
	masih_mount "$W/rootfs" && gagal "$W/rootfs masih terpasang. Reboot HP, lalu ulangi perintah ini."
	masih_mount "$D" && gagal "$D masih terpasang. Reboot HP, lalu ulangi perintah ini."
	return 0
}

pasang() {
	if setup_hidup; then
		echo "Setup Cheip sedang jalan di belakang: $(setup_akhir)"
		echo "Tunggu sampai selesai, supaya tidak mengunduh dua kali. Lihat progresnya:"
		echo "  tail -f $SETUP_LOG"
		exit 1
	fi
	mkdir -p "$Z" "$W" "$W/cache_http" || gagal "tidak bisa membuat $Z"
	# jam yang salah setelah flash membuat HTTPS ditolak
	timeout 20 busybox ntpd -n -q -p pool.ntp.org >/dev/null 2>&1

	v=$(versi)
	if [ "${v%%.*}" = "$VERSI" ] && [ -s "$I/vendor.img" ] && [ -e "$W/cache_http/system.done" ] && [ -e "$W/cache_http/vendor.done" ]; then
		echo "Image Android $VERSI sudah ada, tidak diunduh lagi."
		matikan
	else
		ganti_image
	fi

	mkdir -p "$X"
	# HP 64-bit: Waydroid hanya memakai image yang sudah ada kalau foldernya ini,
	# selain itu dia mengunduh versi arm64
	ln -sf "$I/system.img" "$I/vendor.img" "$X/"
	# Coba GPU lagi, dan ulangi penyiapan sekali-jalan
	rm -f "$SOFT" "$W/.cheip-slim-2"
	[ -f "$CFG" ] && sed -i '/^ro.hardware.gralloc/d; /^ro.hardware.egl/d; /^debug.hwui.renderer/d' "$CFG"

	echo "Siapkan Waydroid..."
	rm -f "$SETUP_LOG"
	"$HELPER" android setup
	n=0
	until grep -q '^cheip-exit' "$SETUP_LOG" 2>/dev/null; do
		n=$((n + 1)); [ "$n" -gt "${TUNGGU:-120}" ] && gagal "setup tidak selesai. Kirim: tail -n 20 $SETUP_LOG"
		sleep 1
	done
	grep -q '^cheip-exit 0$' "$SETUP_LOG" || { tail -n 8 "$SETUP_LOG"; gagal "setup Waydroid."; }

	echo
	cek
	echo
	echo "Beres. Nyalakan dari tile Android di QS. Boot pertama 2-5 menit."
	echo "Lalu install Aurora lagi dari Store dan buka."
}

ganti_image() {
	kb=$(df -Pk "$Z" | awk 'NR==2{print $4}')
	if ! cocok "$SYS_F" "$SYS_S" && [ "$kb" -lt "${RUANG_KB:-1500000}" ]; then
		gagal "ruang kosong tinggal $((kb / 1024)) MB, perlu sekitar 1500 MB."
	fi
	ambil "$VEN_F" "$VEN_S" "$VEN_B" "$VEN_U" || gagal "unduhan $VEN_F. Ulangi perintah ini, unduhannya dilanjutkan."
	ambil "$SYS_F" "$SYS_S" "$SYS_B" "$SYS_U" || gagal "unduhan $SYS_F. Ulangi perintah ini, unduhannya dilanjutkan."
	chown -R "$U" "$Z"

	matikan

	# Muat atau tidak setelah image lama dihapus?
	perlu=0
	for f in "$SYS_F" "$VEN_F"; do
		n=$(unzip -l "$Z/$f" | tail -n 1 | awk '{print int($1/1024)}')
		perlu=$((perlu + n))
	done
	lama=$(du -sk "$I" 2>/dev/null | awk '{print $1}')
	kb=$(df -Pk "$W" | awk 'NR==2{print $4}')
	[ $((kb + ${lama:-0})) -gt $((perlu + 100000)) ] || gagal "image baru perlu $((perlu / 1024)) MB, ruang tidak cukup."

	# Data dari versi Android lain tidak dipakai lagi: disimpan, tidak dihapus
	if [ -d "$D" ]; then
		O=$H/.local/share/waydroid-lama
		[ -e "$O" ] && O=$O-$(date +%s)
		mv "$D" "$O" || gagal "tidak bisa memindah $D"
		echo "Data Android lama disimpan di $O"
	fi

	echo "Bongkar image..."
	mkdir -p "$I"
	rm -f "$I/system.img" "$I/vendor.img" "$W/cache_http/system.done" "$W/cache_http/vendor.done"
	for f in "$SYS_F" "$VEN_F"; do
		unzip -o "$Z/$f" -d "$I" >/dev/null || gagal "membongkar $f"
	done
	[ -s "$I/system.img" ] && [ -s "$I/vendor.img" ] || gagal "system.img / vendor.img tidak ada di zip."
	touch "$W/cache_http/system.done" "$W/cache_http/vendor.done"
}

log_grafis() {
	cek
	echo "--- shell"
	grep -a -i 'wayland' /var/log/cheip-shell.log 2>/dev/null | tail -n 12
	echo "--- kernel"
	dmesg | grep -i -E 'adreno|gpu fault|hangcheck|iommu.*fault|a3[0-9][0-9]' | tail -n 10
	echo "--- android"
	timeout 20 lxc-attach -P "$W/lxc" -n waydroid --clear-env -- /system/bin/logcat -d 2>/dev/null |
		grep -i -E 'unsupported GPU|MESA|freedreno|libEGL|EGL_|gralloc|wayland-hwc|hwcomposer|RenderEngine|FATAL|OpenGLRenderer' | tail -n 40
	echo "--- waydroid"
	tail -n 12 "$W/waydroid.log" 2>/dev/null
}

bersih() {
	ada=0
	for o in "$H"/.local/share/waydroid-lama*; do
		[ -d "$o" ] || continue
		masih_mount "$o" && gagal "$o masih terpasang. Reboot HP dulu, baru hapus."
		ada=1; rm -rf "$o" && echo "Dihapus: $o"
	done
	[ "$ada" = 1 ] || echo "Tidak ada data Android lama."
}

case "${1:-cek}" in
	cek) cek ;;
	pasang) pasang ;;
	log) log_grafis ;;
	bersih) bersih ;;
	*) echo "Pakai: sudo sh $0 [cek|pasang [13|11]|log|bersih]"; exit 2 ;;
esac
