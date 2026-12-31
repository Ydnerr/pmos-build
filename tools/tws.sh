#!/bin/sh
# Apa yang kedengeran Bluetooth rolex waktu WiFi nyambung, lalu waktu WiFi mati. Hasilnya di /tmp/tws.log.
# WiFi mati sekitar 45 detik, tidak ada yang berubah permanen. Jalankan sebagai root
exec > /tmp/tws.log 2>&1
S=/var/lib/cheip/no-sleep; [ -e $S ] && S=/tmp/tws.dulu; touch $S
trap 'rm -f $S; nmcli radio wifi on' EXIT
b() { bluetoothctl "$@" </dev/null; }
cari() {
	echo "== $1, wlan0 $(cat /sys/class/net/wlan0/operstate) $(iw dev wlan0 link | grep -o 'signal.*')"
	for o in l b b b; do
		echo "-- $o"; b mgmt.find -$o | sed -n 's/.*dev_found: //p; /ailed\|nable\|rror\|nvalid/p'
	done
}
b --version; b show | grep -E 'Powered|Discovering'
cari "WiFi nyambung"
nmcli radio wifi off; sleep 4
cari "WiFi mati"
dmesg | grep -iE 'bluetooth|hci0|remoteproc2' | tail -6
echo "== selesai"
