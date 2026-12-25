#!/bin/sh
# ambil.sh RUN ARTIFACT: the artifact's files, through a branch
cd /home/claude/work/servo-port || exit 1
B=refs/remotes/gh/shots-$2
old=$(git rev-parse -q --verify $B 2>/dev/null)
gh api -X POST repos/Ydnerr/pmos-build/actions/workflows/artifact-ke-branch.yml/dispatches -f ref=main -f "inputs[run_id]=$1" -f "inputs[artifact]=$2" || exit 1
i=0
while [ $i -lt 14 ]; do
	sleep 8
	git fetch -q origin "+refs/heads/shots-$2:$B" 2>/dev/null
	if git log -1 --format=%s%b $B 2>/dev/null | grep -q "$1" && [ "$(git rev-parse $B)" != "$old" ]; then break; fi
	i=$((i + 1))
done
git log -1 --format='%h %s' $B
rm -rf "/tmp/hasil-$2"; mkdir -p "/tmp/hasil-$2"
git archive $B | tar x -C "/tmp/hasil-$2"; ls "/tmp/hasil-$2" | tr '\n' ' '
