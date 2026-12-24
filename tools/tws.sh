#!/bin/sh
# Cari TWS dari rolex tiga kali: keadaan sekarang, firmware radio baru tanpa WiFi, lalu dengan WiFi lagi.
# Hasilnya di /tmp/tws.log. WiFi mati sekitar 1 menit, tidak ada yang berubah permanen. Jalankan sebagai root
exec > /tmp/tws.log 2>&1
S=/var/lib/cheip/no-sleep B=/run/modprobe.d/tws.conf
cari() { echo "== $1"; bluetoothctl --timeout 20 scan bredr | grep -aE 'NEW|RSSI|Failed|Discovering: no'; }
for d in /sys/class/remoteproc/*; do grep -qi wcnss "$d/firmware" && R=$d; done
echo "kernel $(uname -r) $(uname -v), nyala $(cut -d. -f1 /proc/uptime) detik, radio ${R:-tidak ketemu} $(cat "$R/state")"
[ -e $S ] || { touch $S; trap 'rm -f $S' EXIT; }
cari "1. sekarang"
if [ -n "$R" ]; then
	mkdir -p /run/modprobe.d && echo "blacklist wcn36xx" > $B
	modprobe -r wcn36xx
	echo stop > "$R/state"; sleep 2; echo start > "$R/state"; sleep 6
	bluetoothctl --timeout 5 power on
	echo "radio $(cat "$R/state"), wcn36xx terpasang: $(lsmod | grep -c '^wcn36xx')"
	cari "2. firmware baru, tanpa WiFi"
	rm -f $B; modprobe wcn36xx; sleep 12
	cari "3. WiFi nyala lagi"
fi
dmesg | grep -iE 'bluetooth|hci0|wcn36xx|remoteproc|wcnss' | tail -25
echo "== selesai"
