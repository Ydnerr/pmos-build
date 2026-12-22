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
# waktu CPU yang sudah dipakai, dalam 1/100 detik
cpu() { [ -z "$1" ] || sed 's/.*) //' "/proc/$1/stat" 2>/dev/null | awk '{ print $12 + $13 }'; }
# yang dihitung Servo sendiri sejak terakhir ditanya: jumlah frame, dan lamanya
frame() {
	python3 - <<-'EOF' 2>/dev/null
		import glob, json, socket, time
		s = socket.socket(socket.AF_UNIX)
		s.settimeout(3)
		s.connect(glob.glob("/run/user/*/cheip-web.sock")[0])
		s.sendall(b'{"frames": 1}\n')
		isi, batas = b"", time.time() + 3
		while time.time() < batas:
		    isi += s.recv(1 << 16)
		    for b in isi.split(b"\n")[:-1]:
		        f = json.loads(b).get("frames")
		        if f:
		            print(f"frame: {f['rate']} per detik selagi bergerak ({f['count']} frame), menggambar {f['paint_ms']} ms, menyerahkan {f['show_ms']} ms, kerja CPU {f.get('work_ms', '?')} ms per frame, jeda terlama {f['longest_ms']} ms")
		            raise SystemExit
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
	frame > /dev/null
	a=$(cpu "$P") b=$(cpu "$Q")
	sleep "$LAMA"
	c=$(cpu "$P") d=$(cpu "$Q")
	frame
	if [ -z "$c" ]; then
		echo "Servo MATI selagi digeser"
	else
		echo "CPU selagi digeser (100 = satu inti penuh, ada 4): Servo $(((c - a) / LAMA)), shell $(((${d:-0} - ${b:-0}) / LAMA))"
	fi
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
