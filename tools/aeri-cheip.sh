#!/bin/sh
# Pasang Aeri (YouTube Music) di Cheip OS yang sedang jalan, tanpa flash. Jalankan di HP lewat
# SSH, dengan file ytm-rs-*.apk di folder yang sama:
#   sh aeri-cheip.sh pasang
#   sh aeri-cheip.sh log       kalau tidak terbuka atau tidak bunyi
#   sh aeri-cheip.sh hapus     balik seperti sebelumnya
# Kernel, boot dan paket sistem tidak disentuh: kalau apk mau mengubahnya, script berhenti
# sebelum memasang apa pun.
set -eu

# Shell Cheip hanya menampilkan app Linux yang ada di daftarnya. Shell yang belum mengenal Aeri
# (belum dibuild dengan patches/shell/aeri.patch) dipinjami tempat Amberol, pemutar musik yang
# memang ada di daftar itu.
SLOT=/usr/share/applications/io.bassi.Amberol.desktop
SISTEM='linux-postmarketos|cheip-|postmarketos-|device-|soc-|firmware-|lk2nd|mesa|musl|busybox|openrc|apk-tools|alpine-'
kenal() { grep -qa "YouTube Music, native and light" /usr/bin/cheip-shell; }

restart_shell() {
	# restart biasa dihitung sebagai crash dan shell pindah ke renderer cadangan
	touch "/run/user/$(id -u)/gpu-ui-planned"
	sudo rc-service cheip-shell restart
}

case "${1:-}" in
pasang)
	f=${2:-$(ls "$(dirname "$0")"/ytm-rs-[0-9]*.apk 2>/dev/null | tail -n 1)}
	[ -f "$f" ] || { echo "file ytm-rs-*.apk tidak ada di folder ini" >&2; exit 1; }
	case $f in /*) ;; *) f=$PWD/$f ;; esac
	sudo apk update >/dev/null || echo "apk update tidak lengkap, lanjut dengan daftar yang ada"
	rencana=$(sudo apk add --simulate --allow-untrusted "$f") || { echo "$rencana"; exit 1; }
	echo "$rencana" | tail -n 1
	ubah=$(echo "$rencana" | grep -E ' (Upgrading|Downgrading|Purging|Replacing|Reinstalling) ' || true)
	if echo "$ubah" | grep -E " ($SISTEM)"; then
		echo "BERHENTI: apk mau mengubah paket sistem di atas. Belum ada yang dipasang." >&2
		exit 1
	fi
	if [ -n "$ubah" ]; then
		echo "$ubah"
		printf 'Paket di atas ikut berubah (bukan paket sistem). Lanjut? [y/N] '
		read -r j
		[ "$j" = y ] || { echo "Dibatalkan, belum ada yang dipasang."; exit 1; }
	fi
	sudo apk add --allow-untrusted "$f"
	if kenal; then
		echo "Shell sudah mengenal Aeri: ikonnya muncul di home."
	elif apk info -e amberol >/dev/null 2>&1; then
		echo "Shell ini belum mengenal Aeri, dan tempat Amberol dipakai Amberol sendiri. Aeri terpasang tapi tidak tampil di home." >&2
	else
		printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Name=Aeri' 'Exec=ytm-rs' 'Icon=ytm-rs' 'X-Aeri-Slot=1' |
			sudo tee "$SLOT" >/dev/null
		echo "Shell ini belum mengenal Aeri, jadi di home namanya Amberol."
		echo "Di shell ini: jendela login tidak tampil (pakai tanpa akun) dan gambarnya dihitung CPU, jadi lebih berat."
	fi
	echo "Layar berkedip sebentar, shell dimulai ulang."
	restart_shell
	;;
log)
	for l in "/run/user/$(id -u)"/cheip-app-linux.amberol.log "/run/user/$(id -u)"/cheip-app-linux.ytm-rs.log; do
		if [ -f "$l" ]; then echo "== $l"; tail -n 60 "$l"; fi
	done
	find "$HOME/.local/share/cheip-apps" "$HOME/.local/share/ytm-rs" -name '*.log' 2>/dev/null |
		grep -i -e ytm -e aeri | while read -r l; do echo "== $l"; tail -n 80 "$l"; done
	;;
hapus)
	if grep -q X-Aeri-Slot "$SLOT" 2>/dev/null; then sudo rm -f "$SLOT"; fi
	sudo apk del ytm-rs
	restart_shell
	;;
*)
	echo "pakai: sh $0 pasang | log | hapus" >&2
	exit 2
	;;
esac
