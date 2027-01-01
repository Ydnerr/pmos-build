#!/bin/sh
# Speaker rolex: A = kayak sekarang, cuma suara sebelah kanan. B = kiri dan kanan dicampur. Kerasnya disamain.
# Lagunya diputer dulu, volume 70% ke bawah. Gantian tiap 6 detik, 5 putaran, terus balik ke semula
m() { amixer -q -c 0 sset "$@"; }
v=$(amixer -c 0 sget 'RX2 Digital' | sed -n 's/^  Mono: \([0-9]*\) .*/\1/p')
trap 'm "RX2 MIX1 INP2" ZERO; m "RX2 Digital" "$v"' EXIT
trap exit INT TERM
for i in 1 2 3 4 5; do
	echo "A  (sekarang)"; sleep 6
	m 'RX2 Digital' $((v - 6)); m 'RX2 MIX1 INP2' RX1; echo "     B  (dicampur)"; sleep 6
	m 'RX2 MIX1 INP2' ZERO; m 'RX2 Digital' "$v"
done
