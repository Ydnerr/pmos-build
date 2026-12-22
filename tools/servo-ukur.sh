#!/bin/sh
# Memori Servo dengan beberapa setelan, dan Cheip Web (WebKit) di halaman yang sama. Dijalankan di
# container alpine:edge oleh build-servo.yml: /w = repo, /w/servo-hasil/cheip-servo = programnya,
# /w/cheip = source Cheip OS. Hasil (gambar, log, angka.txt) di /w/servo-foto.
set -u
F=/w/servo-foto; mkdir -p $F
apk upgrade -q
apk add -q weston weston-shell-kiosk weston-backend-headless mesa-dri-gallium mesa-egl mesa-gles font-dejavu fontconfig freetype libstdc++ libxkbcommon wayland-libs-client wayland-libs-cursor wayland-libs-egl ca-certificates python3 dbus || exit 1
export XDG_RUNTIME_DIR=/tmp/run; mkdir -m 700 $XDG_RUNTIME_DIR
# dalam titik: 360x612 skala 2 = bagian layar yang didapat sebuah app
weston --backend=headless --renderer=pixman --width=360 --height=612 --scale=2 --shell=kiosk --socket=servo --idle-time=0 > $F/weston.log 2>&1 &
sleep 3
export WAYLAND_DISPLAY=servo XDG_SESSION_TYPE=wayland LIBGL_ALWAYS_SOFTWARE=1

ukur() { # nama, alamat, setelan Servo, [setelan jemalloc]
	export HOME=/tmp/rumah-$1; mkdir -p $HOME
	env CHEIP_SERVO_PREFS="$3" _RJEM_MALLOC_CONF="${4:-}" MALLOC_CONF="${4:-}" CHEIP_SERVO_WAIT=8 CHEIP_SERVO_REPORT=1 \
		CHEIP_SERVO_SHOT=$F/$1.png timeout 150 /w/servo-hasil/cheip-servo "$2" > $F/$1.log 2>&1
	k=$?
	printf '%-22s %s, keluar %s, %s\n' "$1" "$(grep -m1 ' s  Complete' $F/$1.log | cut -c1-9)" "$k" "$(grep ' s  waited' $F/$1.log | sed 's/.*frames, //')" | tee -a $F/angka.txt
}

HEMAT='layout_threads=1|thread_pool_workers_max=2|thread_pool_webrender_workers_max=1|thread_pool_async_runtime_workers_max=2|network_http_cache_size=500|js_mem_gc_compacting_enabled=true|js_mem_gc_per_zone_enabled=true|js_mem_gc_low_frequency_heap_growth=120|js_mem_gc_malloc_threshold_base_mb=8'
JE='dirty_decay_ms:0,muzzy_decay_ms:0,narenas:2'
W=https://id.m.wikipedia.org/wiki/Indonesia

ukur tes file:///w/tools/servo-tes.html ""
ukur tes-hemat file:///w/tools/servo-tes.html "$HEMAT" "$JE"
ukur wiki-lama "$W" 'user_agent=|viewport_meta_enabled=false'
ukur wiki-hp "$W" ''
ukur wiki-hp-je "$W" '' "$JE"
ukur wiki-hemat "$W" "$HEMAT"
ukur wiki-hemat-je "$W" "$HEMAT" "$JE"
ukur wiki-hemat-io "$W" "$HEMAT|dom_intersection_observer_enabled=true" "$JE"
ukur cari 'https://html.duckduckgo.com/html/?q=cheip+os' "$HEMAT" "$JE"
ukur berita https://www.bbc.com/indonesia "$HEMAT|dom_intersection_observer_enabled=true" "$JE"
ukur servo-org https://servo.org/ "$HEMAT" "$JE"

echo "--- WebKit (Cheip Web), semua prosesnya dijumlah" | tee -a $F/angka.txt
apk add -q webkit2gtk-6.0 gtk4.0 py3-gobject3 adwaita-icon-theme || echo "WebKit tidak bisa dipasang" | tee -a $F/angka.txt
for x in "tes file:///w/tools/servo-tes.html" "wiki $W" "berita https://www.bbc.com/indonesia"; do
	set -- $x
	export HOME=/tmp/rumah-webkit-$1; mkdir -p $HOME
	dbus-run-session -- python3 /w/tools/servo-banding.py webkit-$1 "$2" -- python3 /w/cheip/system/cheip-web/cheip-web 2> $F/webkit-$1.log | tee -a $F/angka.txt
done
echo; cat $F/angka.txt
