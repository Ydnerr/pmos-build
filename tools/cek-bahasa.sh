#!/bin/sh
# Nyalain Android tiga kali lewat cheip-helper dan catat bahasanya
set -u
mkdir -p hasil; H="$PWD/hasil"
# Ubuntu pakai systemd: rc-service tiruan
printf '#!/bin/sh\nexec systemctl "$2" "$1"\n' | sudo tee /usr/local/bin/rc-service > /dev/null; sudo chmod 755 /usr/local/bin/rc-service
sudo mkdir -p /var/lib/cheip && sudo touch /var/lib/cheip/android-soft # tanpa GPU
export XDG_RUNTIME_DIR=/tmp/rt; mkdir -p $XDG_RUNTIME_DIR; chmod 700 $XDG_RUNTIME_DIR
dbus-daemon --session --fork --address=unix:path=$XDG_RUNTIME_DIR/bus; export DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_RUNTIME_DIR/bus
weston --backend=headless --width=720 --height=1280 --socket=wl > $H/weston.log 2>&1 &
sleep 3; export WAYLAND_DISPLAY=wl
didalam() { sudo timeout 60 lxc-attach -P /var/lib/waydroid/lxc -n waydroid --clear-env -- "$@"; }
nyala() {
	echo "== start '$1'"
	sudo sh system/cheip-helper android start $1
	waydroid session start > $H/sesi-$2.log 2>&1 &
	for i in $(seq 1 90); do sudo sh system/cheip-helper android booted 2>/dev/null && break; sleep 5; done
	echo "nyala sesudah $((i * 5)) detik"; sleep 15
	grep 'persist.sys.locale' /var/lib/waydroid/waydroid.cfg
	echo "getprop: $(didalam /system/bin/getprop persist.sys.locale)"
	echo "system_locales: $(didalam /system/bin/cmd settings get system system_locales)"
	echo "config: $(didalam /system/bin/cmd activity get-config 2>/dev/null | head -1 | cut -c1-90)"
}
mati() { waydroid session stop > /dev/null 2>&1; sudo sh system/cheip-helper android stop; sleep 5; }
nyala "" 1; mati
nyala id 2
# pertanyaan pasang app punya Android, difoto
didalam /system/bin/sh -c 'cp /system/app/EasterEgg/EasterEgg.apk /data/local/tmp/a.apk 2>/dev/null || cp $(ls /system/app/*/*.apk | head -1) /data/local/tmp/a.apk; chmod 644 /data/local/tmp/a.apk; am start -a android.settings.SETTINGS' | tail -1
sleep 25; didalam /system/bin/screencap -p /data/local/tmp/s.png; didalam /system/bin/cat /data/local/tmp/s.png > $H/setelan-id.png; ls -l $H/setelan-id.png
echo "judul: $(didalam /system/bin/sh -c 'uiautomator dump /data/local/tmp/u.xml >/dev/null 2>&1; grep -o "text=\"[^\"]*\"" /data/local/tmp/u.xml | grep -v "\"\"" | head -12' | tr '\n' ' ')"
mati
nyala en 3; mati
# seperti di HP user: dipasang dari dalam, terus restart
nyala "" 4; didalam /system/bin/setprop persist.sys.locale id-ID; mati
nyala "" 5; mati
