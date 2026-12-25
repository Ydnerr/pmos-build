# tahap.sh PATCH SCRIPT: pasang semua patch sebelum PATCH, lalu PATCH itu sendiri, jalankan SCRIPT, tulis ulang PATCH, pastikan sisanya masih masuk
set -eu
P=/home/claude/work/st-coba/packages/streamtube; cd /home/claude/work/streamtube
git add -A; git reset -q --hard
for p in $P/0*.patch; do
	n=$(basename $p)
	git apply $p
	if [ "$n" = "$1" ]; then
		python3 $2; git add -N .
		{ sed '/^diff --git/,$d' $p; git diff; } > /tmp/baru.patch; mv /tmp/baru.patch $p
		for f in $(git diff --name-only | grep '\.rs$'); do rustfmt --edition 2024 --check $f 2>&1 | grep -m3 -A4 "^error" || true; done
	fi
	git add -A
done
echo "OK $1"
