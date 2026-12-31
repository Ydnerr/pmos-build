#!/bin/sh
# Radio modem Redmi 4A dengar menara seluler atau tidak. Tanpa kartu SIM, di dalam rumah juga boleh, sekitar 3 menit.
# IMEI, nomor sel, dan lokasi tidak ditampilkan. Tidak ada yang ditulis. Jalankan sebagai root
q() { timeout 300 qmicli -d qrtr://0 "$@" 2>&1; }
q --dms-get-ids | grep -q "IMEI: '[0-9]\{14,\}'" && echo "IMEI: ada" || echo "IMEI: kosong"
echo "radio awal: $(q --dms-get-operating-mode | sed -n "s/.*[^W]Mode: //p" | head -1)"
q --dms-set-operating-mode=online | tail -1; sleep 25
echo "== menara yang kedengeran sekarang"
q --nas-get-cell-location-info | grep -iE 'rsrp|rscp|rssi|rx level|error' | sed 's/^[[:space:]]*//' | sort | uniq -c | sort -rn | head -12
echo "== operator yang ketemu (bisa 3 menit)"
q --nas-network-scan | grep -iE "status:|description:|error" | sed 's/^[[:space:]]*//' | sort | uniq -c | head -20
q --dms-set-operating-mode=low-power | tail -1
echo "== selesai"
