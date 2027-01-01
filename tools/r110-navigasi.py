#!/usr/bin/env python3
"""Jalanin waktu navigasi Maps nyala, sambil jalan kaki. 40 detik: posisinya ganti apa nggak, dan siapa yang makan CPU.
Koordinatnya nggak ditulis, cuma berapa meter pindahnya."""
import glob, math, os, subprocess, time
pid = subprocess.run(["pgrep", "-o", "-x", "cheip-shell"], capture_output=True, text=True).stdout.strip()
def fix():
    try:
        p = open("/run/cheip-gnss/nmea").read().split(",")
        la, lo = (p[2], p[4]) if p[0].endswith("GGA") else (p[3], p[5])
        d = lambda v, n: float(v[:n]) + float(v[n:]) / 60
        return d(la, 2), d(lo, 3), time.time() - os.stat("/run/cheip-gnss/nmea").st_mtime
    except (OSError, ValueError, IndexError): return None
def cpu():
    a = {t: sum(map(int, open(f"{t}/stat").read().rsplit(")", 1)[1].split()[11:13])) for t in glob.glob(f"/proc/{pid}/task/*")}
    return a, list(map(int, open("/proc/stat").readline().split()[1:8]))
was, old = fix(), cpu()
for n in range(8):
    time.sleep(5)
    now, new = fix(), cpu()
    m = math.dist(was[:2], now[:2]) * 111320 if was and now else -1
    top = sorted((v - old[0].get(t, v), "UI" if t.endswith("/" + pid) else "lain") for t, v in new[0].items())[-3:][::-1]
    d = [b - a for a, b in zip(old[1], new[1])]
    print(f"{n * 5 + 5:3} dtk: posisi {'nggak ada' if not now else f'umur {now[2]:.0f} dtk, pindah {m:.1f} m'} | shell " +
          ", ".join(f"{k} {v / 5:.0f}%" for v, k in top) + f" | nganggur {100 * d[3] / sum(d):.0f}% | " +
          f"{max(int(open(t).read()) for t in glob.glob('/sys/class/thermal/thermal_zone*/temp')) / 1000:.0f} C", flush=True)
    was, old = now or was, new
