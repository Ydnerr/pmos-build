#!/bin/sh
# Driver suara yang udah dibenerin, ditaruh di sebelah yang asli. Dijalankan di rolex: "pasang", "cek" habis restart, "balik"
set -eu
D="/lib/modules/$(uname -r)/updates"
case "$1" in
pasang)
	zcat /proc/config.gz | cmp - config || { echo "Kernelnya beda dari yang gw build. Jangan dipasang, kirim tulisan ini"; exit 1; }
	# dicoba dulu ke kernel yang lagi jalan. "File exists" = filenya diterima, cuma yang lama masih dipakai
	for m in q6asm q6asm-dai; do
		t=$(sudo insmod "$m.ko" 2>&1) || true
		case "$t" in *"File exists"*) echo "OK $m" ;; *) echo "$m ditolak: $t"; sudo dmesg | tail -n 3; exit 1 ;; esac
	done
	sudo mkdir -p "$D"; sudo cp q6asm.ko q6asm-dai.ko "$D/"; sudo depmod -a
	modinfo -n q6asm_dai; echo "BERES. Restart HP-nya" ;;
cek) # "out-of-tree" = yang baru yang kepakai
	sudo dmesg | grep -i "q6asm.*out-of-tree" || echo "BELUM kepakai"
	echo "Error suara sejak nyala: $(sudo dmesg | grep -c "queuing playback")" ;;
balik) sudo rm "$D/q6asm.ko" "$D/q6asm-dai.ko"; sudo depmod -a; modinfo -n q6asm_dai; echo "BERES. Restart HP-nya" ;;
esac
