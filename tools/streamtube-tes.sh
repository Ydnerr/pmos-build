#!/bin/sh
# Stream Tube di tempat Aeri, cuma buat tes: shell cuma punya ikon untuk app yang dia kenal, dan cuma program di
# folder Aeri yang dikasih GPU. Dijalankan di rolex: "pasang", "angka" dan "profil" selagi videonya jalan, "fc" habis nutup sendiri, "putar" kalau pemutarnya aneh, "balik" ke Aeri
set -eu
H="$HOME/.local/share/cheip-apps/linux.ytm-rs" # rumahnya Stream Tube (dan Aeri)
case "$1" in
pasang)
	pkill -x ytm-rs || true; pkill -x streamtube || true
	sudo apk add mpv-libs libxkbcommon-x11 font-dejavu font-roboto font-noto-emoji
	sudo install -m 755 streamtube /usr/lib/ytm-rs/streamtube
	[ -e /usr/lib/ytm-rs/ytm-rs.sh ] || sudo cp /usr/bin/ytm-rs /usr/lib/ytm-rs/ytm-rs.sh
	printf '#!/bin/sh\nFD_MESA_DEBUG=inorder STREAMTUBE_PERF=1 STREAMTUBE_MPV_LOG=$HOME/mpv.log exec /usr/lib/ytm-rs/streamtube\n' | sudo tee /usr/bin/ytm-rs > /dev/null
	# build 4-6 bisa nyimpen kecepatan 2x tanpa diminta, build 1-9 nyimpen H.264 (berat) sebagai bawaan
	[ ! -d "$H" ] || find "$H" -name settings.json -exec sed -i -E 's/("last_speed":) *[0-9.]+/\1 null/; s/("remember_speed_per_channel":) *true/\1 false/; s/("codec_pref":) *"h264"/\1 "vp9"/' {} +
	echo "BERES. Buka ikon Aeri: isinya sekarang Stream Tube" ;;
angka)
	p=$(pgrep -x streamtube) || { echo "Stream Tube lagi nggak jalan"; p=; }
	if [ "$p" ]; then
		t() { awk '{print $14 + $15}' "/proc/$p/stat"; }
		# milidetik GPU yang dipakai satu proses (fd yang sama dihitung sekali)
		g() { cat /proc/$1/fdinfo/* 2> /dev/null | awk '/^drm-client-id/{c = $2} /^drm-engine-gpu/{v[c] = $2} END{for (i in v) s += v[i]; printf "%d", s / 1000000}'; }
		s=$(pgrep -o -x cheip-shell || echo 1)
		a=$(t); b=$(g "$p"); c=$(g "$s"); sleep 10
		echo "GPU: Stream Tube $((($(g "$p") - b) / 100))%, shell $((($(g "$s") - c) / 100))%"
		echo "CPU $((($(t) - a) / 10))% dari 400%, RAM $(awk '/VmRSS/{print int($2 / 1024)}' "/proc/$p/status") MB, sisa $(awk '/MemAvailable/{print int($2 / 1024)}' /proc/meminfo) MB"
	fi
	L="/run/user/$(id -u)/cheip-app-linux.ytm-rs.log"
	grep -v '^\[perf\]\|^\[putar\]\|^\[gpu\]\|proxy\]\|^\[hls' "$L" | cut -c1-220 | tail -n 20
	grep '^\[putar\]' "$L" | tail -n 5; grep '^\[perf\] mpv [1-9]' "$L" | tail -n 3; grep '^\[gpu\]' "$L" | tail -n 15 ;;
fc) # habis nutup sendiri: kata-kata terakhirnya
	grep -v '^\[perf\]\|^\[putar\]\|^\[gpu\]\|proxy\]\|^\[hls' "/run/user/$(id -u)/cheip-app-linux.ytm-rs.log" | tail -n 25 | cut -c1-600 ;;
putar) # catatan pemutarnya: kecepatan, suara, buffering
	grep -E 'property: speed|command: loadfile|audio (ready|playback|start|end)|underrun|buffering|Reset playback|Too many|restart complete|recover|lost|Opening' "$H/mpv.log" | cut -c1-190 | tail -n 90 ;;
profil) # selagi videonya jalan: CPU-nya habis di fungsi apa
	command -v perf > /dev/null || sudo apk add perf
	sudo perf record -q -g -o /tmp/st.perf -p "$(pgrep -x streamtube)" -- sleep 8 2> /tmp/st.perf.txt || cat /tmp/st.perf.txt
	for s in comm dso,sym; do sudo perf report -i /tmp/st.perf --stdio --no-children -g none -s $s 2> /dev/null | grep -v '^#\|^$' | head -n 32 | cut -c1-120; echo; done
	sudo rm /tmp/st.perf ;;
balik)
	pkill -x streamtube || true
	sudo mv /usr/lib/ytm-rs/ytm-rs.sh /usr/bin/ytm-rs
	sudo rm /usr/lib/ytm-rs/streamtube
	sudo apk del mpv-libs libxkbcommon-x11 font-dejavu font-roboto font-noto-emoji
	echo "BERES. Ikonnya Aeri lagi" ;;
esac
