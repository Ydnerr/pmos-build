#!/bin/sh
# servo-macet.sh: browser Servo berhenti menjawab: tiap thread-nya sedang menunggu apa. Butuh gdb.
# Dijalankan lewat SSH selagi halamannya macet. Hanya membaca, dan isi maupun alamat halaman tidak ditulis.
S=${CHEIP_SERVO:-/usr/lib/cheip-servo/cheip-servo}
P=$(for p in /proc/[0-9]*; do [ "$(readlink "$p/exe" 2>/dev/null)" = "$S" ] && echo "${p#/proc/}"; done | head -n 1)
[ -n "$P" ] || { echo "Servo tidak jalan"; exit 1; }
echo "== $(date '+%d/%m %H:%M') $(apk info -v 2>/dev/null | grep -E '^(cheip-servo|gstreamer)-[0-9]' | tr '\n' ' ')"
for s in /proc/asound/card*/pcm*p/sub*/status; do [ -f "$s" ] && echo "suara $s: $(tr -s ' \n' ' ' < "$s" | cut -c1-90)"; done
for t in /proc/"$P"/task/*; do grep -q '^State:.*D' "$t/status" && echo "di kernel: $(cat "$t/comm" "$t/wchan" "$t/stack" 2>/dev/null | tr '\n' ' ')"; done
timeout -k 5 90 gdb -p "$P" -batch -ex "python import sys; exec(sys.stdin.read())" 2>&1 <<'E' | grep '^[|]' | cut -c1-900 | sort | uniq -c
awal = int(open(f"/proc/{gdb.selected_inferior().pid}/maps").read().split("-")[0], 16)
for t in gdb.selected_inferior().threads():
    t.switch(); f, r = gdb.newest_frame(), []
    try:
        while f and len(r) < 70:
            r.append(f.name() or (gdb.solib_name(f.pc()) or f"{f.pc() - awal:x}").rsplit("/")[-1]); f = f.older()
    except gdb.error as e: r.append(str(e)[:40])
    if not t.name.startswith(("Script", "cheip-servo")): r = [x for i, x in enumerate(r) if not x[0].isdigit() or not r[i - 1][0].isdigit()]
    print("|", t.name + ":", " < ".join(r))
E
echo "== selesai"
