#!/bin/sh
# Puts the patches Aeri needs on the source of Cheip OS. From the folder of that source:
#   sh <this repository>/patches/shell/apply.sh
# They were made on Cheip OS 41e5227. One that Cheip OS has taken in is skipped.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
[ -f shell/src/wl.rs ] || { echo "run this in the folder of Cheip OS' source" >&2; exit 2; }
while read -r name file mark; do
	case $name in ''|'#'*) continue ;; esac
	if [ -f "$file" ] && grep -qF "$mark" "$file"; then
		echo "$name: already in this Cheip OS, skipped"
		continue
	fi
	if ! git apply -3 "$here/$name.patch"; then
		echo "$name.patch does not fit this Cheip OS any more. It was made on 41e5227." >&2
		exit 1
	fi
	grep -qF "$mark" "$file" || { echo "$name.patch went on, but $file has no \"$mark\"" >&2; exit 1; }
	echo "$name: applied"
done < "$here/series"
