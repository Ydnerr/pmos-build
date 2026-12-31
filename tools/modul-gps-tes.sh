#!/bin/sh
# Driver memori GPS yang baru, ditaruh di sebelah yang asli. Dijalankan di rolex: "pasang", "cek" habis restart, "balik"
set -eu
D="/lib/modules/$(uname -r)/updates"; M=qcom_memshare
case "$1" in
pasang)
	zcat /proc/config.gz | cmp - config || { echo "Kernelnya beda dari yang gw build. Jangan dipasang, kirim tulisan ini"; exit 1; }
	# dicoba dulu ke kernel yang lagi jalan. "File exists" = filenya diterima, cuma yang lama masih dipakai
	t=$(sudo insmod "$M.ko" 2>&1) || true
	case "$t" in *"File exists"*) echo "OK $M" ;; *) echo "$M ditolak: $t"; sudo dmesg | tail -n 3; exit 1 ;; esac
	sudo mkdir -p "$D"; sudo cp "$M.ko" "$D/"; sudo depmod -a; modinfo -n "$M"; echo "BERES. Restart HP-nya" ;;
cek) sudo dmesg | grep -i memshare || echo "nggak ada catatan memshare" ;;
balik) sudo rm "$D/$M.ko"; sudo depmod -a; modinfo -n "$M"; echo "BERES. Restart HP-nya" ;;
esac
