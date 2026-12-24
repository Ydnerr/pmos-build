#!/bin/sh
# Lihat berkas setelan radio (NV) mana yang dipakai rolex sekarang, dan mana yang asli dari Android-nya.
# Cuma membaca: partisi dibuka ro. Jalankan sebagai root
echo "== yang dipakai kernel: $(cat /sys/module/firmware_class/parameters/path)"
find / -xdev \( -name '*wlan_nv*' -o -name 'wcnss.mdt' \) 2>/dev/null | while read -r f; do ls -l "$f"; md5sum "$f" 2>/dev/null; done
grep -E 'firmware|persist' /proc/mounts
dmesg | grep -iE 'wlan_nv|wcnss_ctrl' | head -5
M=/tmp/nvro; mkdir -p $M
for p in persist system cust; do
	mount -t ext4 -o ro,noload /dev/disk/by-partlabel/$p $M 2>/dev/null || { echo "== $p: tidak bisa dibuka"; continue; }
	echo "== $p"; ls $M | head -30 | tr '\n' ' '; echo
	find $M \( -iname '*wlan_nv*' -o -iname 'WCNSS_qcom_cfg*' -o -name 'hci_qcomm*' -o -name 'btnvtool*' -o -name 'init.qcom.bt*' -o -name '.bt_nv*' \) 2>/dev/null | while read -r f; do ls -l "$f"; md5sum "$f" 2>/dev/null; done
	grep -hiE '^(btc|gEnableBt|gAnt)' "$(find $M -name 'WCNSS_qcom_cfg.ini' -type f 2>/dev/null | head -1)" /dev/null
	umount $M
done
echo "== selesai"
