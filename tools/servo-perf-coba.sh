#!/bin/sh
# which way of sampling works on this machine
apk add -q perf python3 2>&1 | tail -1; echo -1 > /proc/sys/kernel/perf_event_paranoid; uname -r; perf --version
cat > /tmp/s.py <<'P'
import time, threading
def f(n):
    s = 0
    for i in range(n): s += i * i
    return s
t = time.time()
while time.time() - t < 60: f(20000); time.sleep(0.004)
P
python3 /tmp/s.py & P=$!; sleep 1
for o in "-F 999" "-e cpu-clock:u -c 1000000" "-e cpu-clock:uk -F 999" "-e task-clock -c 1000000" "-e task-clock:u -F 999" "-e cycles:u -F 999" "-e cycles -c 3000000"; do
	rm -f /tmp/p; perf record $o --call-graph dwarf,16384 -t $P -o /tmp/p -- sleep 3 > /tmp/l 2>&1; echo "== $o: $(grep -i "samples\|support\|error" /tmp/l | head -2 | tr '\n' ' ')"
	[ -s /tmp/p ] && { perf evlist -v -i /tmp/p 2>/dev/null | cut -c1-200; echo "script: $(perf script -i /tmp/p -F time 2>/dev/null | wc -l) baris, $(perf script --no-inline -i /tmp/p -F time,ip,sym,dso 2>/dev/null | grep -c '^ *[0-9.]*: *$') tumpukan"; perf script -i /tmp/p -F time 2>/dev/null | awk '{ sub(":", ""); if (NR > 1) { d = ($1 - l) * 1000; if (d < 0.3) a++; else if (d < 1.5) b++; else c++ } l = $1 } END { print "jarak <0,3 ms:", a, " ~1 ms:", b, " lebih:", c }'; }
done
kill $P
