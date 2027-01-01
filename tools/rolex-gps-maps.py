#!/usr/bin/env python3
"""GPS Redmi 4A masuk ke Maps-nya Cheip. Di luar rumah, sebagai root, sekitar 5 menit.

Nanya dulu ke modem (berkas satelit mana yang diterima, GPS jalan atau nggak dengan radio mati, posisi pertama
kapan), terus memasang bagian GPS rolex, terus nunggu Maps dibuka. Koordinat tidak ditampilkan.
"balik" di belakang perintahnya = semua dikembalikan."""
import functools, os, signal, struct, subprocess, sys, time, types, urllib.request

print = functools.partial(print, flush=True)
signal.signal(signal.SIGHUP, lambda *a: sys.exit())  # SSH putus: radionya tetap dimatikan
GPS = "https://raw.githubusercontent.com/Ydnerr/pmos-build/67b2aa13f0df5caa041cd2fe37d4a136ea63a13d/tools/cheip-gps"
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


def orbit(loc, pesan, data, most):
    """Berapa potongan yang diterima modem"""
    parts = [data[i:i + most] for i in range(0, len(data), most)]
    for n, part in enumerate(parts, 1):
        e = coba(loc.ask, pesan, u32(1, len(data)) + g.field(2, "H", len(parts)) + g.field(3, "H", n)
                 + g.field(4, "H%ds" % len(part), len(part), part) + (u32(0x10, 0) if pesan == 0x35 else b""))
        if isinstance(e, Exception):
            return "berhenti di potongan %d dari %d (%s)" % (n, len(parts), e)
    return "diterima, %d potongan" % len(parts)


def dengar(loc, nama, batas, lanjut):
    """Jalan paling lama `batas` detik, atau `lanjut` detik sesudah posisi yang pasti"""
    loc.ask(0x22, g.field(1, "B", 1) + u32(0x10, 1) + u32(0x11, 3) + u32(0x12, 1) + u32(0x13, 1000), g.ANSWER)
    mulai, sat, kasar, pasti, jumlah, akhir, status = time.monotonic(), None, None, None, 0, 0, set()
    while (t := time.monotonic() - mulai) < (batas if pasti is None else pasti[0] + lanjut):
        r = coba(loc.read)
        if isinstance(r, Exception):
            continue
        _, pesan, f = r
        if pesan == 0x25 and 0x10 in f:
            ada = [s for s in struct.iter_unpack("<IIHBIBfff", f[0x10][1:][:(len(f[0x10]) - 1) // 28 * 28]) if s[0] & 0x80 and s[8] > 0]
            sat = sat or (ada and t)
        elif pesan == 0x24:
            s = struct.unpack("<I", f[1])[0]
            status.add(s)
            if {0x10, 0x11, 0x12} <= f.keys():
                meter = struct.unpack("<f", f[0x12])[0]
                kasar = kasar or (t, meter)
                if s == 0:
                    pasti, jumlah, akhir = pasti or (t, meter), jumlah + 1, meter
    coba(loc.ask, 0x23, g.field(1, "B", 1), g.ANSWER)
    lama = lambda p: "belum" if not p else "detik ke-%.0f (%.0f meter)" % p
    print("%s: satelit %s, posisi kasar %s, posisi pasti %s, sesudahnya %d posisi sampai %.0f meter, status %s" % (
        nama, "detik ke-%.0f" % sat if sat else "nggak ada", lama(kasar), lama(pasti), jumlah, akhir, sorted(status)))


mm = subprocess.run(["mmcli", "-m", "any", "--location-get", "-K"], capture_output=True, text=True)
print("ModemManager: %s" % ("menjawab" if mm.returncode == 0 else "nggak megang modemnya, bagus"))
subprocess.run(["pkill", "-f", BAGIAN])
radio, loc = g.Service(g.DMS), g.Service(g.LOC)
print("Radio tadinya: %d" % radio.ask(0x2D, last=g.ANSWER)[1][0])
try:
    radio.ask(0x2E, g.field(1, "B", 0), g.ANSWER)
    loc.ask(0x3A, u32(1, 1))
    loc.ask(0x4A, u32(1, 4))
    print("Jam: %s" % (coba(g.give_time, loc) or "ok"))
    f = loc.ask(0x36)
    besar, most = struct.unpack_from("<II", f.get(0x10, bytes(8)))
    print("  isi jawabannya: %s" % {hex(k): len(v) for k, v in f.items()})
    print("Berkas satelit, paling besar %d, sepotong %d:" % (besar, most))
    urls, at, most = [], 1, min(most or 1024, 1024)
    for _ in range(f.get(0x11, b"\0")[0]):
        urls.append(f[0x11][at + 1:at + 1 + f[0x11][at]].decode())
        at += 1 + f[0x11][at]
    terima = None
    for url in urls + [g.ORBITS]:
        data = coba(lambda: urllib.request.urlopen(url, timeout=15).read())
        if isinstance(data, Exception):
            print("  %s: %s" % (url, data))
            continue
        for pesan in 0xA7, 0x35:
            hasil = orbit(loc, pesan, data, most)
            print("  %s, %d byte, 0x%02x: %s" % (url, len(data), pesan, hasil))
            terima = terima or (hasil.startswith("diterima") and (pesan, data))
    if terima:  # yang ditolak di tengah jalan bisa merusak yang sudah masuk
        print("  dimasukkan lagi yang pertama diterima: %s" % orbit(loc, *terima, most))
    v = coba(loc.ask, 0x37)
    if not isinstance(v, Exception) and 0x10 in v:
        mulai, jam = struct.unpack_from("<QH", v[0x10])
        print("  di modem: mulai %d, berlaku %d jam" % (mulai, jam))
    loc.ask(0x21, g.field(1, "Q", 3), g.ANSWER)
    radio.ask(0x2E, g.field(1, "B", 1), g.ANSWER)
    time.sleep(3)
    dengar(loc, "Radio mati", 40, 5)
    radio.ask(0x2E, g.field(1, "B", 0), g.ANSWER)
    dengar(loc, "Radio nyala", 90, 15)
finally:
    coba(radio.ask, 0x2E, g.field(1, "B", 1), g.ANSWER)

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
print("Terpasang. SEKARANG BUKA MAPS di HP-nya, Lokasi dinyalakan, layarnya jangan mati (ditunggu 4 menit)")
mulai, minta = time.time(), None
while time.time() - mulai < 240:
    time.sleep(1)
    if minta is None and umur("wanted") > mulai:
        minta = time.time()
        print("  Maps minta posisi")
    if minta and umur("nmea") > minta:
        print("  Maps dapat posisi sesudah %.0f detik" % (time.time() - minta))
        n, lama = 0, umur("nmea")
        for _ in range(20):
            time.sleep(1)
            n, lama = n + (umur("nmea") != lama), umur("nmea")
        print("  dalam 20 detik berikutnya: %d kali diperbarui" % n)
        break
else:
    print("  Maps %s" % ("nggak dapat posisi" if minta else "nggak pernah minta posisi"))
print("== selesai, kirim semuanya, dan bilang titiknya di peta bener atau nggak")
