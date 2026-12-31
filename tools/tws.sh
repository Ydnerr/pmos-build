#!/bin/sh
# Apa yang kedengeran Bluetooth rolex: WiFi nyambung, WiFi mati, lalu dengan daya pancar yang disetel Android. Kalau
# TWS-nya ketemu, langsung disambungkan. Hasilnya di /tmp/tws.log, sekitar 3 menit. Tidak ada yang berubah permanen.
# Jalankan sebagai root
exec > /tmp/tws.log 2>&1
cd "$(dirname "$0")"
S=/var/lib/cheip/no-sleep; [ -e $S ] && S=/tmp/tws.dulu; touch $S
trap 'rm -f $S; nmcli radio wifi on' EXIT
b() { bluetoothctl "$@" </dev/null; }
cari() {
	echo "== $1, wlan0 $(cat /sys/class/net/wlan0/operstate) $(iw dev wlan0 link | grep -o 'signal.*')"; shift
	for o; do echo "-- $o"; b mgmt.find -$o | sed -n 's/.*dev_found: //p; /ailed\|nable\|rror\|nvalid/p'; done
}
b --version; b show | grep -E 'Powered|Discovering'; python3 bt-daya.py
cari "WiFi nyambung" l b b
nmcli radio wifi off; sleep 4
cari "WiFi mati" l b b
python3 bt-daya.py android; b power off; sleep 1; b power on; sleep 1; python3 bt-daya.py
cari "WiFi mati, daya Android" l b b b
nmcli radio wifi on; sleep 15
cari "WiFi nyambung, daya Android" l b b
M=$(sed -n 's/^\([0-9A-F:]\{17\}\) type BR.*rose ceramics.*/\1/p' /tmp/tws.log | head -1); echo "== TWS ${M:-nggak ketemu}"
if [ "$M" ]; then
	b --timeout 20 scan bredr >/dev/null
	b --agent NoInputNoOutput --timeout 25 pair $M | grep -a 'uccessful\|ailed\|lready'; b trust $M
	b --timeout 20 connect $M | grep -a 'uccessful\|ailed'
fi
dmesg | grep -iE 'bluetooth|hci0|remoteproc2' | tail -6
echo "== selesai"
