#!/usr/bin/env python3
"""GPS Redmi 4A dari dalam rumah, sekitar 3 menit, jalankan sebagai root.

Yang dicek: penguat sinyal GPS (LNA) dapat listrik, dinyalakan modem, dan
kedengaran penerimanya; dan modem bisa menulis di memori GPS yang dipinjamkan
kernel. Caranya: penguatnya dimatikan dan dinyalakan sendiri selagi GPS jalan,
lalu dilihat penerimanya berubah atau tidak.

Tidak ada partisi yang ditulis, saklarnya dikembalikan di akhir. IMEI, nomor sel,
dan koordinat tidak dibaca: hasilnya aman dikirim ke orang lain."""
import collections, functools, glob, mmap, os, re, signal, struct, subprocess, sys, time, types, urllib.request

print = functools.partial(print, flush=True)
signal.signal(signal.SIGHUP, lambda *a: sys.exit())  # SSH putus: saklarnya tetap dikembalikan
# pembaca GPS lewat QMI, dari port xiaomi-nitrogen di repo Cheip OS (GPL-3.0)
CL = "https://raw.githubusercontent.com/cheipstudio-cmyk/cheip-os/41e52278a6a44c67e54a0a2155ab263276c2b843/devices/xiaomi-nitrogen/pmaports/device-xiaomi-nitrogen/cheip-location"
m = types.ModuleType("cheip_location")
exec(urllib.request.urlopen(CL, timeout=40).read(), m.__dict__)

LNA = 116  # kaki EXT_GPS_LNA_EN di keluarga MSM8937. Listrik penguatnya L4, bareng chip radio
REL = {"S%d" % (n + 1): 0x1400 + n * 0x300 for n in range(6)} | {"L%d" % (n + 1): 0x4000 + n * 0x100 for n in range(23)}
mem = os.open("/dev/mem", os.O_RDWR | os.O_SYNC)
if not os.path.isdir("/sys/kernel/debug/regmap"):
    subprocess.run(["mount", "-t", "debugfs", "none", "/sys/kernel/debug"])


def peta(awal, besar):
    return memoryview(mmap.mmap(mem, besar, offset=awal)).cast("I")


tlmm = peta(0x1000000, 134 * 4096)  # tiap kaki 4 KB: kata 0 setelannya, kata 1 keadaannya


def kaki():
    """[(fungsi, keluaran, seberapa sering tinggi)] tiap kaki, dilihat 4 detik"""
    lihat = []
    for _ in range(20):
        lihat.append([(tlmm[i * 1024], tlmm[i * 1024 + 1]) for i in range(134)])
        time.sleep(0.2)
    return [(s[-1][0] >> 2 & 15, s[-1][0] >> 9 & 1, sum(x[1] & 1 for x in s) / len(s)) for s in zip(*lihat)]


def listrik():
    """Jalur listrik PM8937 yang nyala, langsung dari chipnya"""
    f = os.open(glob.glob("/sys/kernel/debug/regmap/0-01*/registers")[0], os.O_RDONLY)
    try:
        return {n for n, a in REL.items() if os.pread(f, 9, (a + 0x46) * 9)[6:7] in (b"8", b"9", b"a", b"b", b"c", b"d", b"e", b"f")}
    finally:
        os.close(f)


def tanya(pesan, isi=b""):
    try:
        return loc.call(pesan, isi)
    except m.Fail as e:
        return str(e), {}


def dengar(detik):
    """(angka penerima, daftar satelit terakhir, jumlah tiap jenis kalimat)"""
    angka, sat, jenis, akhir = [], [], {}, time.monotonic() + detik
    while time.monotonic() < akhir:
        msg, f = loc.indication(0.5) or (None, {})
        if msg == m.NMEA:
            k = f.get(1, b"").decode("ascii", "replace").split("*")[0].split(",")
            jenis[k[0]] = jenis.get(k[0], 0) + 1
            if k[0] == "$PQWM1" and len(k) > 14:
                angka.append([float(k[i]) if re.fullmatch(r"-?[\d.]+", k[i]) else 0 for i in (9, 10, 12, 14)])
        elif msg == m.SV_INFO:
            d = f.get(0x10, b"\0")
            sat = [struct.unpack_from("<I", d, 12 + i * 28)[0] for i in range(d[0])]
    return angka, sat, jenis


def rata(angka):
    b = angka[len(angka) // 2:]  # separuh awal dibuang, penerimanya masih menyesuaikan
    return "gain %.1f, amplitudo %.0f, adc %.0f, gangguan %.0f" % tuple(sum(x) / len(b) for x in zip(*b)) if b else "tidak ada angka"


log = subprocess.run("dmesg; cat /var/log/dmesg /var/log/messages", shell=True, capture_output=True, text=True, errors="replace").stdout
print("== memori GPS di catatan kernel")
print("\n".join(dict.fromkeys(re.sub(r"^.*?(memshare|OF: reserved)", r"\1", x)[:150] for x in log.splitlines()
                              if re.search(r"memshare|reserved mem.*\bgps\b", x))) or "tidak ada")

loc, dms = m.Qmi(m.LOC), m.Qmi(m.DMS)
print("modem:", dms.request(0x23).get(1, b"?").decode("ascii", "replace")[:70])
print("radio awal:", m.MODES.get(m.num(dms.request(0x2D), 1, "B"), "mati total"))
dms.request(0x2E, m.tlv(1, b"\0"))
time.sleep(15)
print("kunci dibuka:", tanya(m.SET_LOCK, m.tlv(1, struct.pack("<I", 1)))[0])
lama = tanya(0x3F)[1].get(0x10)
print("kalimat debug (0 = diterima):", tanya(0x3E, m.tlv(1, struct.pack("<I", 0x3FFFF)))[0])
kaki0, rel0 = kaki(), listrik()
ses = m.Session(loc, lambda t: print("  " + t))
setelan, keadaan = tlmm[LNA * 1024], tlmm[LNA * 1024 + 1]
try:
    ses.start(True)
    angka, sat, jenis = dengar(40)
    kaki1, rel1 = kaki(), listrik()
    print("== listrik\nnyala: %s\nL4 (penguat GPS): %s\nberubah waktu GPS nyala: %s" % (
        " ".join(n for n in REL if n in rel1), "nyala" if "L4" in rel1 else "MATI", " ".join(sorted(rel0 ^ rel1)) or "tidak ada"))
    print("== kaki (fungsi, keluaran, sering tinggi): diam -> GPS nyala")
    for i, (a, b) in enumerate(zip(kaki0, kaki1)):
        if i == LNA or a[:2] != b[:2] or abs(a[2] - b[2]) > 0.4:
            print("%d: %d %d %.0f%% -> %d %d %.0f%%%s" % (i, *a[:2], a[2] * 100, *b[:2], b[2] * 100, "  <- saklar penguat GPS" if i == LNA else ""))
    print("== penerima\nsatelit di daftar %d, statusnya %s" % (len(sat), dict(collections.Counter(sat))))
    print("kalimat:", " ".join("%s %d" % x for x in sorted(jenis.items())) or "tidak ada")
    print("dipegang modem:", rata(angka))
    for v in (0, 1, 0, 1):
        tlmm[LNA * 1024 + 1] = v << 1
        tlmm[LNA * 1024] = setelan & ~0x3C | 0x200
        print("penguat %s:" % ("NYALA" if v else "MATI "), rata(dengar(14)[0]))
    tlmm[LNA * 1024], tlmm[LNA * 1024 + 1] = setelan, keadaan
    print("== modem menulis di memori GPS")
    g = re.search(r"(0x[0-9a-f]+)\.\.0x[0-9a-f]+ .*\bgps\b", log)
    if g:
        gps = peta(int(g[1], 16), 2 << 20)
        satu = gps.tolist()
        dengar(10)
        print("berisi %d kata, berubah %d dalam 10 detik" % (sum(map(bool, satu)), sum(a != b for a, b in zip(satu, gps.tolist()))))
    else:
        print("alamatnya sudah hilang dari catatan. Restart HP-nya, lalu jalankan lagi")
finally:
    tlmm[LNA * 1024], tlmm[LNA * 1024 + 1] = setelan, keadaan
    ses.stop()
    if lama:
        tanya(0x3E, m.tlv(1, lama))
    dms.request(0x2E, m.tlv(1, b"\1"))
print("== selesai, kirim semuanya")
