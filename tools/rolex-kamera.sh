#!/bin/sh
# Nanya ke kamera belakang rolex, sensornya apa. Nggak ada yang dipasang: modulnya keluar sendiri habis nanya
zcat /proc/config.gz | cmp -s - config || { echo "Kernelnya beda dari yang gw build, jadi berhenti. Kirim ini: $(uname -rv)"; exit 1; }
t=$(sudo insmod rolex-cam.ko 2>&1); case "$t" in *"No such device"*) ;; *) echo "Modulnya ditolak: $t" ;; esac
sudo dmesg | grep 'rolex_cam\|Failed to enable\|cci.*\(timeout\|words\)' | tail -n 25
