#!/usr/bin/env python3
"""GPS Redmi 4A masuk ke Maps-nya Cheip. Di luar rumah, sebagai root, sekitar 8 menit, SESUDAH HP di-restart.

Nyalain radio modemnya sekali, nyari posisi, masang bagian GPS rolex, terus nunggu Maps dibuka. Paling akhir radionya
dimatiin dan dinyalain lagi, buat mastiin itu yang bikin GPS-nya tuli. Koordinat tidak ditampilkan.
"balik" di belakang perintahnya = semua dikembalikan."""
import functools, os, signal, struct, subprocess, sys, time, types, urllib.request

print = functools.partial(print, flush=True)
signal.signal(signal.SIGHUP, lambda *a: sys.exit())  # SSH putus: radionya tetap dimatikan
GPS = "https://raw.githubusercontent.com/Ydnerr/pmos-build/9242a7dd33699b9b16875e69814e955e12cdde42/tools/cheip-gps"
LIB, DIR = "/usr/libexec/cheip/", "/run/cheip-gnss/"
HELPER, LAMA, BAGIAN = LIB + "cheip-helper", LIB + "cheip-helper.sebelum-gps", LIB + "cheip-gps"
PINTU = '''				if [ -f "$D/pid" ] && kill -0 "$(cat "$D/pid")" 2>/dev/null; then exit 0; fi
'''
KAIT = PINTU + '''				# a receiver that wants more than this before it hears a
				# satellite: its device ships its own part, for the same files
				if [ -x /usr/libexec/cheip/cheip-gps ]; then
					/usr/libexec/cheip/cheip-gps </dev/null >/dev/null 2>&1 &
					echo $! > "$D/pid"
					exit 0
				fi
'''

if sys.argv[1:] == ["balik"]:
    if os.path.exists(LAMA):
        os.replace(LAMA, HELPER)
    for f in BAGIAN, "/var/lib/cheip/gps-fresh":
        if os.path.exists(f):
            os.unlink(f)
    sys.exit("Sudah kembali seperti semula")

isi = urllib.request.urlopen(GPS, timeout=40).read()
g = types.ModuleType("cheip_gps")
exec(isi, g.__dict__)
u32 = lambda jenis, angka: g.field(jenis, "I", angka)


def coba(kerja, *a):
    try:
        return kerja(*a)
    except (OSError, KeyError, ValueError, struct.error) as e:
        return e


class Amati:
    """Yang dilaporkan modem, satu baris tiap 10 detik"""

    def __init__(self, loc):
        self.loc, self.mulai, self.baris = loc, time.monotonic(), 1
        self.sat, self.meter, self.status, self.pasti = [], None, None, None

    def satu(self):
        r = coba(self.loc.read)
        if not isinstance(r, Exception):
            _, pesan, f = r
            if pesan == 0x25 and 0x10 in f:
                d = f[0x10][1:]
                self.sat = sorted((s[8] for s in struct.iter_unpack("<IIHBIBfff", d[:len(d) // 28 * 28]) if s[0] & 0x80 and s[8] > 0), reverse=True)
            elif pesan == 0x24:
                self.status = struct.unpack("<I", f[1])[0]
                self.meter = struct.unpack("<f", f[0x12])[0] if {0x10, 0x11, 0x12} <= f.keys() else None
                if self.status == 0 and self.meter is not None:
                    self.pasti = self.pasti or time.monotonic() - self.mulai
        t = time.monotonic() - self.mulai
        if t >= self.baris * 10:
            self.baris += 1
            print("  %3.0f dtk: %2d satelit (%s), %s, status %s" % (t, len(self.sat), " ".join("%.0f" % x for x in self.sat[:5]),
                  "belum ada posisi" if self.meter is None else "%.0f meter" % self.meter, self.status))
        return t


def cari(loc, nama, tinggi, batas):
    print(nama)
    loc.ask(0x22, g.field(1, "B", 1) + u32(0x10, 1) + (u32(0x11, 3) if tinggi else b"") + u32(0x12, 1) + u32(0x13, 1000), g.ANSWER)
    a = Amati(loc)
    while a.satu() < (batas if a.pasti is None else a.pasti + 15):
        pass
    coba(loc.ask, 0x23, g.field(1, "B", 1), g.ANSWER)
    print("  => %s" % ("posisi pasti detik ke-%.0f" % a.pasti if a.pasti else "belum ada posisi pasti"))
    time.sleep(2)


subprocess.run(["pkill", "-f", BAGIAN])
print("HP-nya nyala %.0f menit" % (float(open("/proc/uptime").read().split()[0]) / 60))
radio, loc = g.Service(g.DMS), g.Service(g.LOC)
loc.s.settimeout(3)
mode = radio.ask(0x2D, last=g.ANSWER)[1][0]
print("Radio: %s" % ("sudah nyala" if mode == 0 else "mati (%d), dinyalakan" % mode))
if mode:
    radio.ask(0x2E, g.field(1, "B", 0), g.ANSWER)
    time.sleep(10)
loc.ask(0x3A, u32(1, 1))
loc.ask(0x4A, u32(1, 4))
print("Jam: %s. Data satelit: %s" % (coba(g.give_time, loc) or "ok", coba(g.give_orbits, loc) or "ok"))
loc.ask(0x21, g.field(1, "Q", 3), g.ANSWER)
cari(loc, "1. sesudah restart, radionya baru sekali dinyalakan", True, 100)

s = open(HELPER).read()
if KAIT not in s:
    if s.count(PINTU) != 1:
        sys.exit("cheip-helper di HP ini beda, nggak ada yang dipasang. Kirim semuanya")
    if not os.path.exists(LAMA):
        subprocess.run(["cp", "-p", HELPER, LAMA], check=True)
    with open(HELPER + ".baru", "w") as o:
        o.write(s.replace(PINTU, KAIT))
    subprocess.run(["sh", "-n", HELPER + ".baru"], check=True)
    os.chmod(HELPER + ".baru", 0o755)
    os.replace(HELPER + ".baru", HELPER)
with open(BAGIAN, "wb") as o:
    o.write(isi)
os.chmod(BAGIAN, 0o755)

umur = lambda nama: os.path.getmtime(DIR + nama) if os.path.exists(DIR + nama) else 0
print("Terpasang. SEKARANG BUKA MAPS di HP-nya, Lokasi dinyalakan, layarnya jangan mati (ditunggu 5 menit)")
mulai, minta, dapat = time.time(), None, None
pantau = Amati(loc)
while time.time() - mulai < 300 and (dapat is None or time.time() - dapat < 20):
    pantau.satu()
    if minta is None and umur("wanted") > mulai:
        minta = time.time()
        print("  Maps minta posisi")
    if minta and dapat is None and umur("nmea") > minta:
        dapat = time.time()
        print("  MAPS DAPAT POSISI sesudah %.0f detik" % (dapat - minta))
if dapat is None:
    print("  Maps %s" % ("nggak dapat posisi" if minta else "nggak pernah minta posisi"))
subprocess.run(["pkill", "-f", BAGIAN])
radio.ask(0x2E, g.field(1, "B", 1), g.ANSWER)
time.sleep(5)
radio.ask(0x2E, g.field(1, "B", 0), g.ANSWER)
time.sleep(10)
cari(loc, "2. radionya dimatikan lalu dinyalakan lagi", True, 60)
print("== selesai, kirim semuanya, dan bilang titiknya di peta bener atau nggak")
