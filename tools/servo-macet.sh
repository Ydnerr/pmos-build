#!/bin/sh
# servo-macet.sh: browser Servo berhenti menjawab: tiap thread-nya sedang menunggu apa. Butuh gdb.
# Dijalankan lewat SSH selagi halamannya macet. Hanya membaca, dan isi maupun alamat halaman tidak ditulis.
S=${CHEIP_SERVO:-/usr/lib/cheip-servo/cheip-servo}
P=$(for p in /proc/[0-9]*; do [ "$(readlink "$p/exe" 2>/dev/null)" = "$S" ] && echo "${p#/proc/}"; done | head -n 1)
[ -n "$P" ] || { echo "Servo tidak jalan"; exit 1; }
echo "== $(date '+%d/%m %H:%M') $(apk info -v 2>/dev/null | grep -E '^(cheip-servo|gstreamer)-[0-9]' | tr '\n' ' ')"
for s in /proc/asound/card*/pcm*p/sub*/status; do [ -f "$s" ] && echo "suara $s: $(tr -s ' \n' ' ' < "$s" | cut -c1-90)"; done
for t in /proc/"$P"/task/*; do grep -q '^State:.*D' "$t/status" && echo "di kernel: $(cat "$t/comm" "$t/wchan" "$t/stack" 2>/dev/null | tr '\n' ' ')"; done
timeout -k 5 300 gdb -p "$P" -batch -ex "python import sys; exec(sys.stdin.read())" 2>&1 <<'E' | grep '^[|]' | cut -c1-900 | sort | uniq -c
p = gdb.selected_inferior(); awal = next(int(b.split("-")[0], 16) for b in open(f"/proc/{p.pid}/maps") if gdb.current_progspace().filename in b)
for t in p.threads():
    t.switch(); f, r = gdb.newest_frame(), []
    try:
        while f and len(r) < 70:
            n = f.name() or (gdb.solib_name(f.pc()) or f"{f.pc() - awal:x}").rsplit("/")[-1].split(".so")[0]
            r += [n] if [n] != r[-1:] else []; f = f.older()
    except gdb.error as e: r.append(str(e)[:40])
    print("|", t.name + ":", " < ".join(r if t.name.startswith(("Script", "cheip-servo", "GstPlay")) or "gst" in str(r) else r[:9]))
E
echo "== selesai"
