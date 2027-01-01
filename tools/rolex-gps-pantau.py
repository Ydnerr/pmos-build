#!/usr/bin/env python3
"""GPS Redmi 4A, langsung di layar: satelit yang kedengeran tiap 5 detik, suhu, dan layarnya nyala atau mati. Jalan
sebagai root sampai Ctrl+C. Nggak masang apa-apa, koordinat tidak ditampilkan."""
import functools, glob, os, signal, struct, subprocess, sys, time, types, urllib.request

print = functools.partial(print, flush=True)
signal.signal(signal.SIGHUP, lambda *a: sys.exit())
GPS = "https://raw.githubusercontent.com/Ydnerr/pmos-build/e08fbf504abc5462756be859444aaec224be67b7/tools/cheip-gps"
g = types.ModuleType("cheip_gps")
exec(urllib.request.urlopen(GPS, timeout=40).read(), g.__dict__)
u32 = lambda jenis, angka: g.field(jenis, "I", angka)


def coba(kerja, *a):
    try:
        return kerja(*a)
    except (OSError, KeyError, ValueError, struct.error) as e:
        return e


def isi(nama):
    try:
        return open(nama).read().strip()
    except OSError:
        return ""


def suhu():
    """Chip paling panas / baterai"""
    z = [int(isi(d + "/temp") or 0) for d in glob.glob("/sys/class/thermal/thermal_zone*")]
    b = [int(v) for v in map(isi, glob.glob("/sys/class/power_supply/*/temp")) if v]
    return "%.0fC" % (max(z or [0]) / 1000) + ("/%.0fC" % (b[0] / 10) if b else "")


def layar():
    return "nyala" if any(isi(d + "/bl_power") == "0" and isi(d + "/brightness") != "0" for d in glob.glob("/sys/class/backlight/*")) else "mati"


bagian = "/usr/libexec/cheip/cheip-gps"
if os.path.exists(bagian):  # Maps jangan ikut campur
    os.rename(bagian, bagian + ".simpan")
subprocess.run(["pkill", "-f", bagian])
radio, loc = g.Service(g.DMS), g.Service(g.LOC)
mode = lambda: radio.ask(0x2D, last=g.ANSWER)[1][0]
awal = mode()
if awal:
    if awal != 1:  # dari "sedang dimatikan" (5) harus lewat hemat daya dulu
        print("hemat daya: %s" % (coba(radio.ask, 0x2E, g.field(1, "B", 1), g.ANSWER) and "ok"))
        time.sleep(3)
    print("nyala: %s" % (coba(radio.ask, 0x2E, g.field(1, "B", 0), g.ANSWER) and "ok"))
    time.sleep(8)
print("Radio tadinya %d, sekarang %d (0 = nyala)" % (awal, mode()))
loc.ask(0x3A, u32(1, 1))
loc.ask(0x4A, u32(1, 4))
print("Jam: %s. Data satelit: %s" % (coba(g.give_time, loc) or "ok", coba(g.give_orbits, loc) or "ok"))
loc.ask(0x21, g.field(1, "Q", 3), g.ANSWER)
loc.ask(0x22, g.field(1, "B", 1) + u32(0x10, 1) + u32(0x11, 3) + u32(0x12, 1) + u32(0x13, 1000), g.ANSWER)
loc.s.settimeout(2)
mulai, baris, sat, meter = time.monotonic(), 1, [], None
print("Jalan. Ctrl+C kalau sudah")
try:
    while True:
        r = coba(loc.read)
        if not isinstance(r, Exception):
            _, pesan, f = r
            if pesan == 0x25 and 0x10 in f:
                d = f[0x10][1:]
                semua = list(struct.iter_unpack("<IIHBIBfff", d[:len(d) // 28 * 28]))
                sat = sorted((s[8] for s in semua if s[0] & 0x80 and s[8] > 0), reverse=True)
            elif pesan == 0x24:
                meter = struct.unpack("<f", f[0x12])[0] if {0x10, 0x11, 0x12} <= f.keys() else None
        t = time.monotonic() - mulai
        if t >= baris * 5:
            baris += 1
            # muat di layar Termux
            print("%4.0f %2d satelit %-15s%7s layar %-5s %s" % (t, len(sat), " ".join("%.0f" % x for x in sat[:5]),
                  "" if meter is None else "%.0f m" % meter, layar(), suhu()))
except KeyboardInterrupt:
    pass
finally:
    coba(loc.ask, 0x23, g.field(1, "B", 1), g.ANSWER)
    if os.path.exists(bagian + ".simpan"):
        os.rename(bagian + ".simpan", bagian)
