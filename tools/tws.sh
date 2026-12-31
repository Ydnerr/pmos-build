#!/bin/sh
# Rolex dengar TWS atau tidak: dengan setelan radio Cheip, lalu dengan daya pancar yang disetel Android. Ketemu = langsung
# disambungkan. WiFi mati selama tes. Hasilnya di /tmp/tws.log, sekitar 2 menit, tidak ada yang permanen. Sebagai root
exec > /tmp/tws.log 2>&1
cd "$(dirname "$0")"
TWS=F4:4E:FC:7B:B8:24
S=/var/lib/cheip/no-sleep; [ -e $S ] && S=/tmp/tws.dulu; touch $S
trap 'rm -f $S; nmcli radio wifi on; echo "== selesai"' EXIT
b() { bluetoothctl "$@" </dev/null; }
coba() {
	echo "== setelan $1"; python3 bt-daya.py
	for o in l b b; do echo "-- $o"; b mgmt.find -$o | sed -n 's/.*dev_found: //p; /ailed\|nable\|rror\|nvalid/p'; done
	# lewat alamatnya, tanpa perlu ketemu dulu
	r=$(b --timeout 30 mgmt.pair -c 3 $TWS | grep -a 'aired\|ailed'); echo "-- pair: $r"
	case $r in *aired*) ;; *) false ;; esac
}
echo "sebelum tes: saklar $(grep -ho '"t_bt": *"[01]"' /home/*/.local/share/cheip/data.json)" $(b show | grep Powered) $(rfkill list bluetooth | grep Soft)
/usr/libexec/cheip/cheip-helper bt on; sleep 2
b show | grep 'Powered: yes' || { echo "== Bluetooth tidak mau nyala"; b power on; dmesg | tail -20; exit; }
nmcli radio wifi off; sleep 3
coba Cheip || { python3 bt-daya.py android; b power off; sleep 1; b power on; sleep 2; coba Android; } && {
	b trust $TWS; b --timeout 30 connect $TWS | grep -a 'uccessful\|ailed'; }
