#!/bin/sh
# Cari TWS dari rolex, sambil mencatat apa yang keluar masuk radionya (btmon): sekarang, lalu dengan
# firmware radio baru yang WiFi-nya belum pernah dinyalakan. Hasilnya di /tmp/tws.log.
# WiFi mati sekitar 1 menit, tidak ada yang berubah permanen. Jalankan sebagai root
exec > /tmp/tws.log 2>&1
S=/var/lib/cheip/no-sleep
apk add -q bluez-btmon || echo "btmon tidak terpasang"
[ -e $S ] || { touch $S; trap 'rm -f $S; nmcli radio wifi on; apk del -q bluez-btmon' EXIT; }
cari() {
	echo "== $1, scan $2, wlan0 $(cat /sys/class/net/wlan0/operstate)"
	btmon > /tmp/btmon.txt 2>&1 & M=$!
	sleep 1; bluetoothctl --timeout 20 scan "$2" | grep -aE 'NEW|Failed'; kill $M
	grep -aE 'Command: (Inquiry|LE Set (Ext|Scan))|Event: |Status: |RSSI: ' /tmp/btmon.txt | sed 's/  *#[0-9].*//' | sort | uniq -c | sort -rn | head -14
}
for d in /sys/class/remoteproc/*; do grep -qi wcnss "$d/firmware" && R=$d; done
cari "sekarang" bredr
nmcli radio wifi off; sleep 2
echo stop > "$R/state"; sleep 2; echo start > "$R/state"; sleep 8
bluetoothctl --timeout 5 power on
cari "radio baru, WiFi belum pernah nyala" bredr
cari "radio baru, WiFi belum pernah nyala" le
dmesg | grep -iE 'bluetooth|hci0|wcn36xx: (mac|firm)' | tail -8
echo "== selesai"
