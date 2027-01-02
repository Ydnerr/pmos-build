#!/bin/sh
# Mic Redmi 4A, jalanin pakai sudo. Rekam 5 detik dari tiap mic, tulis kerasnya (paling keras 32767), puter balik,
# terus semua app diarahin ke mic pertama. `copot` = balik ke setelan asli.
C=xiaomi-rolex F=/etc/alsa/conf.d/50-rolex.conf
[ "$1" != copot ] || { [ ! -e $F.asli ] || mv $F.asli $F; exit; }
for m in Mic1 Mic2; do
	alsaucm -c $C set _verb HiFi set _enadev $m
	echo "== $m: NGOMONG SEKARANG, 5 detik"
	arecord -q -D plughw:0,1 -f S16_LE -r 48000 -c 1 -d 5 /tmp/$m.wav || continue
	python3 - $m <<-'P'
		import array, sys, wave
		w = wave.open(f"/tmp/{sys.argv[1]}.wav"); a = array.array("h", w.readframes(w.getnframes())); n = 4800
		r = [(sum(x * x for x in a[i:i + n]) / n) ** .5 for i in range(3 * n, len(a) - n + 1, n)]
		print(sys.argv[1], "ngomong", int(max(r)), "sepi", int(min(r)), "puncak", max(map(abs, a)))
	P
	aplay -q /tmp/$m.wav
done
amixer -c 0 cget "name=ADC1 Volume" | tail -n 1
alsaucm -c $C set _verb HiFi set _enadev Mic1
[ -e $F.asli ] || cp $F $F.asli
cat > $F <<'E2'
pcm.!default {
	type asym
	playback.pcm {
		type plug
		slave {
			pcm "hw:0,0"
			format S16_LE
		}
	}
	capture.pcm {
		type plug
		slave {
			pcm "hw:0,1"
			format S16_LE
		}
	}
}
ctl.!default {
	type hw
	card 0
}
E2
arecord -q -f S16_LE -r 48000 -c 1 -d 1 /tmp/app.wav && echo "SIAP: rekam video di Kamera"
