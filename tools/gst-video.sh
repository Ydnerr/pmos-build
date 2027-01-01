#!/bin/sh
# Dipakai .github/workflows/gst-video.yml di alpine:edge, repo di /w
set -eu
apk add -q build-base meson git curl patch gst-plugins-base-dev gstreamer-dev gstreamer-tools libgudev-dev linux-headers
V=$(pkg-config --modversion gstreamer-1.0)
git clone -q --depth 1 https://github.com/cheipstudio-cmyk/cheip-os /tmp/cheip
curl -fsSL "https://gstreamer.freedesktop.org/src/gst-plugins-good/gst-plugins-good-$V.tar.xz" | tar -xJ -C /tmp; cd "/tmp/gst-plugins-good-$V"
for p in seek-deadlock capture-after-output; do patch -p1 < "/tmp/cheip/devices/microsoft-cityman/gst-v4l2/$p.patch"; done
meson setup --prefix=/usr --buildtype=release -Dauto_features=disabled -Dv4l2=enabled -Dv4l2-gudev=enabled -Dv4l2-probe=true output
meson compile -C output
mkdir -p /w/hasil && strip -o /w/hasil/libgstvideo4linux2.so output/sys/v4l2/libgstvideo4linux2.so && echo "$V" > /w/hasil/VERSI
# kebaca sama GStreamer-nya, dan didahuluin dari punya sistem kalau ditaruh di folder user
apk add -q gst-plugins-good
mkdir -p ~/.local/share/gstreamer-1.0/plugins && cp /w/hasil/libgstvideo4linux2.so ~/.local/share/gstreamer-1.0/plugins/
gst-inspect-1.0 video4linux2 | grep -i 'filename\|version'
gst-inspect-1.0 video4linux2 | grep -q "Filename.*$HOME/.local"
