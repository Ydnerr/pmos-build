#!/bin/sh
# servo-hp.sh: browser Servo di HP, dalam angka: memori, CPU selagi digeser, suhu, GPU, dan yang salah.
# Jalankan lewat SSH selagi sebuah halaman kebuka di layar, lalu salin hasilnya:
#   wget -qO- https://raw.githubusercontent.com/Ydnerr/pmos-build/servo/tools/servo-hp.sh | sudo sh
# Hanya membaca, tidak mengubah apa pun. Isi halaman dan alamat yang dibuka tidak ikut ditulis.
S=${CHEIP_SERVO:-/usr/lib/cheip-servo/cheip-servo}
LAMA=${LAMA:-20}

# proses yang dijalankan dari program ini (sandbox-nya, bwrap, menyebut nama yang sama di belakang)
proses() {
	for p in /proc/[0-9]*; do
		k=$( { tr '\0' ' ' < "$p/cmdline"; } 2>/dev/null)
		case "$k" in "$1"*) echo "${p#/proc/}" ;; esac
	done
}
# selama $3 detik: CPU Servo ($1) dan shell ($2) per thread, dan frame yang dihitung Servo sendiri
ukur() {
	python3 - "$1" "$2" "$3" <<-'EOF'
		import glob, json, socket, sys, time
		def kerja(pid):
		    hasil = {}
		    for t in glob.glob(f"/proc/{pid}/task/*/stat") if pid else []:
		        try:
		            isi = open(t).read()
		        except OSError:
		            continue
		        nama, sisa = isi.split("(", 1)[1].rsplit(")", 1)
		        n = sisa.split()
		        hasil[t] = (nama, int(n[11]) + int(n[12]))
		    return hasil
		def frame():
		    try:
		        s = socket.socket(socket.AF_UNIX)
		        s.settimeout(3)
		        s.connect(glob.glob("/run/user/*/cheip-web.sock")[0])
		        s.sendall(b'{"frames": 1}\n')
		        for b in s.makefile("rb"):
		            f = json.loads(b).get("frames")
		            if f:
		                return f
		    except (OSError, IndexError, ValueError):
		        return None
		servo, shell, lama = sys.argv[1], sys.argv[2], int(sys.argv[3])
		frame()
		a = [kerja(servo), kerja(shell)]
		time.sleep(lama)
		b = [kerja(servo), kerja(shell)]
		f = frame()
		if not b[0]:
		    print("Servo MATI selagi digeser")
		    raise SystemExit
		if f:
		    print(f"frame: {f['rate']} per detik selagi bergerak ({f['count']} frame), menggambar {f['paint_ms']} ms, menyerahkan {f['show_ms']} ms, kerja CPU {f.get('work_ms', '?')} ms per frame, jeda terlama {f['longest_ms']} ms")
		print("CPU selagi digeser (100 = satu inti penuh, ada 4):")
		for siapa, dulu, kini in ("Servo", a[0], b[0]), ("shell", a[1], b[1]):
		    beda = sorted(((k - dulu.get(t, (n, 0))[1]) / lama, n) for t, (n, k) in kini.items())[::-1]
		    print(f"  {siapa} {sum(x for x, _ in beda):.0f}: " + ", ".join(f"{n} {x:.0f}" for x, n in beda[:7] if x >= 0.5))
		print(">> sekarang jangan disentuh, 6 detik ...", flush=True)
		time.sleep(2)
		frame()
		a = [sum(n for _, n in kerja(p).values()) for p in (servo, shell)]
		time.sleep(4)
		b = [sum(n for _, n in kerja(p).values()) for p in (servo, shell)]
		f = frame() or {"count": "?"}
		print(f"CPU selagi diam: Servo {(b[0] - a[0]) / 4:.0f}, shell {(b[1] - a[1]) / 4:.0f}, {f['count']} frame dalam 4 detik")
	EOF
}
suhu() {
	for z in /sys/class/thermal/thermal_zone*; do
		[ -r "$z/temp" ] && awk -v n="$(cat "$z/type")" '{ printf "%s %d  ", n, $1 / 1000 }' "$z/temp" 2>/dev/null
	done
	echo
}

echo "== $(date '+%d/%m %H:%M'), HP nyala $(($(cut -d. -f1 /proc/uptime) / 60)) menit"
apk info -v 2>/dev/null | grep -E '^(cheip-servo|mesa-egl|linux-postmarketos)-' | tr '\n' ' '
echo
for f in /home/*/.local/share/cheip-web/engine; do [ -e "$f" ] && echo "mesin yang dipilih: $(cat "$f")"; done
P=$(proses "$S" | head -n 1)
if [ -z "$P" ]; then
	echo "Servo TIDAK jalan sekarang. Browsernya harus kebuka di layar waktu ini dijalankan."
else
	awk '/^(Pss|Pss_Anon|Pss_Shmem|SwapPss):/ { n[$1] = $2 / 1024 }
		END { printf "memori Servo: %d MB, miliknya sendiri %d MB, di swap %d MB\n", n["Pss:"], n["Pss_Anon:"] + n["Pss_Shmem:"], n["SwapPss:"] }' "/proc/$P/smaps_rollup"
	Q=$(proses /usr/bin/cheip-shell | head -n 1)
	echo "suhu:         $(suhu)"
	echo ">> sekarang geser-geser halamannya di layar, $LAMA detik ..."
	ukur "$P" "$Q" "$LAMA"
	echo "GPU sekarang: $(cat /sys/class/devfreq/*gpu*/cur_freq 2>/dev/null | tr '\n' ' ')Hz"
	echo "suhu sesudah: $(suhu)"
fi
free -m | sed -n '1,3p'
echo "== log browser"
for f in /run/user/*/cheip-app-browser.log; do
	[ -e "$f" ] && grep -v '^console\|://' "$f" | cut -c1-160 | tail -n 15
done
echo "== kernel"
dmesg 2>/dev/null | grep -iE 'hangcheck|gpu fault|oom-kill|out of memory|killed process' | cut -c1-140 | tail -n 5
echo "== selesai"
