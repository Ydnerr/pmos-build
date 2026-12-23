#!/bin/sh
# servo-macet.sh: browser Servo berhenti menjawab: tiap thread-nya sedang menunggu apa. Butuh gdb.
# Dijalankan lewat SSH selagi halamannya macet. Hanya membaca, dan isi maupun alamat halaman tidak ditulis.
S=${CHEIP_SERVO:-/usr/lib/cheip-servo/cheip-servo}
P=$(for p in /proc/[0-9]*; do [ "$(readlink "$p/exe" 2>/dev/null)" = "$S" ] && echo "${p#/proc/}"; done | head -n 1)
[ -n "$P" ] || { echo "Servo tidak jalan"; exit 1; }
echo "== $(date '+%d/%m %H:%M') $(apk info -v 2>/dev/null | grep -E '^(cheip-servo|gstreamer|gdb)-[0-9]' | tr '\n' ' ')menyala $(cut -d. -f1 /proc/uptime)"
for s in /proc/asound/card*/pcm*p/sub*; do
	grep -qs state "$s/status" && echo "suara ${s#/proc/asound/}: $(cat "$s/status" "$s/hw_params" | tr -s ' \n' ' ')"
done
echo "thread: $(for t in /proc/"$P"/task/*; do echo "$(cat "$t/comm")=$(sed -n 's/^State:[[:space:]]*\(.\).*/\1/p' "$t/status"):$(cat "$t/wchan")"; done 2>/dev/null | sort | uniq -c | tr -s ' \n' ' ')"
command -v gdb > /dev/null || { echo "gdb belum ada, pasang dulu: sudo apk add gdb"; exit 1; }
timeout -k 5 300 gdb -p "$P" -batch -ex "python import sys; exec(sys.stdin.read())" > /tmp/macet.gdb 2>&1 <<'E'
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
grep '^[|]' /tmp/macet.gdb | cut -c1-900 | sort | uniq -c
grep -q '^[|]' /tmp/macet.gdb || { echo "gdb gagal:"; tail -n 8 /tmp/macet.gdb; }
echo "== selesai"
