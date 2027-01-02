#!/bin/sh
# Main Cheip + branch PR di uji-pr.txt + patch Aeri dan gaya tile (bukan PR, cuma buat build kita), di folder src
set -eu
git clone -q --filter=blob:none -b main https://github.com/cheipstudio-cmyk/cheip-os src && cd src && git reset -q --hard 111a1e8f
git config user.name uji && git config user.email uji@example.org
echo "Cheip $(cat RELEASE) $(git log -1 --format='%h %ci')"
for b in $(cat ../ytta/tools/uji-pr.txt); do
	# pull/N/head: PR orang lain yang ikut dites
	case $b in pull/*) r=cheipstudio-cmyk ;; *) r=Ydnerr ;; esac
	git fetch -q "https://github.com/$r/cheip-os" "$b" && git merge -q --no-edit FETCH_HEAD && echo "OK $b"
done
git apply -3 ../ytta/tools/aeri.patch && git commit -qam aeri && echo "OK aeri"
python3 ../ytta/tools/gaya-tile.py && git commit -qam "gaya tile"
