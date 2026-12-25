# baru.sh 00NN-nama.patch PESAN SCRIPT.py : patch baru di atas semua yang ada (tanpa 0099)
set -e
P=/home/claude/work/st-coba/packages/streamtube; cd /home/claude/work/streamtube
git add -A; git reset -q --hard
for p in $P/00[0-8]*.patch; do git apply $p; done
git add -A; python3 $3; git add -N .
{ cat $2; echo; git diff; } > $P/$1
for f in $(git diff --name-only -- '*.rs'); do rustfmt --edition 2024 --check $f 2>&1 | grep -m2 -A5 "^error" || true; done
git add -A; git apply --check $P/0099-log.patch; git apply $P/0099-log.patch; git add -A; echo "OK $1 ($(grep -c '^+[^+]' $P/$1)+ $(grep -c '^-[^-]' $P/$1)-)"
