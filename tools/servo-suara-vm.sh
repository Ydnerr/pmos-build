#!/bin/sh
# init of the virtual machine: a sound card, the test, off
mount -t proc proc /proc; mount -t sysfs sys /sys; mount -t devtmpfs dev /dev; mkdir -p /dev/shm /run/x; mount -t tmpfs tmpfs /run; mkdir -p /run/x
export XDG_RUNTIME_DIR=/run/x HOME=/root PATH=/usr/sbin:/usr/bin:/sbin:/bin
modprobe -a snd-hda-intel snd-hda-codec-generic 2>&1; sleep 2; cat /proc/asound/cards
amixer -q sset Master 80% unmute 2>/dev/null
printf 'pcm.!default { type plug\n slave { pcm "hw:0,0"\n format S16_LE } }\n' > /etc/asound.conf
GST_DEBUG=alsasink:5 timeout 5 gst-launch-1.0 audiotestsrc num-buffers=40 ! audio/x-raw,rate=44100,channels=2 ! alsasink 2>&1 | grep -i "support pause\|buffer time\|period time\|buffer size\|period size" | sed 's/.*gstalsasink.c//' | sort -u | head
echo "== tanpa beban"; servo-suara file:///film.mp4 60; servo-suara file:///film.mp4 60 tambal
for i in 1 2 3 4 5 6 7 8; do sh -c 'while :; do :; done' & done
echo "== CPU penuh"; servo-suara file:///film.mp4 120; servo-suara file:///film.mp4 120 tambal
echo "== selesai semua"; poweroff -f
