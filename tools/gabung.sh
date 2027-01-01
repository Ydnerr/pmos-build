#!/bin/sh
# Main Cheip + branch PR di uji-pr.txt + patch: Aeri dan Stream Tube (bukan PR, cuma buat build kita), dan PR yang
# branch-nya sudah di atas rilis berikutnya, di folder src
set -eu
git clone -q --filter=blob:none https://github.com/cheipstudio-cmyk/cheip-os src && cd src
git config user.name uji && git config user.email uji@example.org
for b in $(cat ../ytta/tools/uji-pr.txt); do
	# pull/N/head: PR orang lain yang ikut dites
	case $b in pull/*) r=cheipstudio-cmyk ;; *) r=Ydnerr ;; esac
	git fetch -q "https://github.com/$r/cheip-os" "$b" && git merge -q --no-edit FETCH_HEAD && echo "OK $b"
done
for p in aeri streamtube maps-new-way gps-own-part; do git apply -3 "../ytta/tools/$p.patch" && git commit -qam "$p" && echo "OK $p"; done
# Indonesia buat teks yang belum ada di main
cat ../ytta/tools/id-tambahan.po >> translations/id/LC_MESSAGES/cheip-shell.po && git commit -qam id
