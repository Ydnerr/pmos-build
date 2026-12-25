#!/bin/sh
# tunggu.sh DETIK RUN...: tunggu semua run selesai, paling lama DETIK
T="${GH_TOKEN:-$GITHUB_TOKEN}"; n=$1; shift; a=$(date +%s)
while :; do
	O=$(for r; do curl -s -H "Authorization: Bearer $T" "https://api.github.com/repos/Ydnerr/pmos-build/actions/runs/$r" | python3 -c "
import json,sys
r=json.load(sys.stdin); print(r['id'],r['name'][:24],r['status'],r['conclusion'])"; done)
	echo "$O" | grep -q "in_progress\|queued" || break
	[ $(($(date +%s) - a)) -lt "$n" ] || break
	sleep 15
done; echo "$O"
